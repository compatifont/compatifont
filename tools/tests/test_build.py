import hashlib
import os
import threading
import time
import tomllib
from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTCollection, TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable

import build

FACES = {0x41: (100, 900, 0, 1400)}
FILES = {
    "Regular": "office.ttf",
    "Bold": "officeb.ttf",
    "Italic": "officei.ttf",
    "BoldItalic": "officez.ttf",
}


def office_faces(folder: Path, tables: tuple[str, ...], gpos: bool = True) -> dict[str, str]:
    """The four Office faces of a test recipe in `folder`, version 6.27, with empty tables
    `tables`, and an empty `GPOS` unless `gpos` is false."""
    folder.mkdir(exist_ok=True)
    for name in FILES.values():
        path = face(folder / name, 2048, FACES)
        font: Any = TTFont(path)
        font["name"].setName("Version 6.27", 5, 3, 1, 0x409)
        for tag in (*tables, "GPOS") if gpos else tables:
            table: Any = DefaultTable(tag)
            table.data = b"\0\0"
            font[tag] = table
        font.save(path)
    return FILES


def recipe(**extra: Any) -> dict[str, Any]:
    found = {
        "font": "Test CF",
        "office": "Test",
        "office_version": "6.27",
        "base": {
            "name": "Base",
            "release": "base 1",
            "folder": "bases/base",
            "files": {"Base-Regular.ttf": ""},
        },
        "office_faces": FILES,
    }
    found.update(extra)
    return found


class Steps:
    """A stand-in for `Build.run` that keeps each command and makes the step's output folder
    with one face and a list of one row, as the step would."""

    def __init__(self, root: Path) -> None:
        self.root, self.commands = str(root), []

    def __call__(self, *command: str) -> None:
        self.commands.append(command)
        for argument in command:
            if argument.startswith(self.root) and not os.path.exists(argument):
                os.makedirs(argument)
                Path(argument, "Test-Regular.ttf").write_text("face")
                ends = ("outlines", "borrowed", "thai", "hamza", "marks", "added", "math", "copies")
                for end in (*ends, "assembled", "math-gaps", "composed", "fitted"):
                    Path(argument, f"Test-Regular.ttf.{end}.tsv").write_text("# head\nrow\n")

    def scripts(self) -> list[str]:
        """Each command's script with its first argument when that is a mode."""
        found = []
        for command in self.commands:
            script = os.path.basename(command[3]).removesuffix(".py")
            mode = command[4] if command[4] in ("measure", "apply") else ""
            found.append(f"{script} {mode}".strip())
        return found


def run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tables: tuple[str, ...],
    measure: tuple[str, str] | None = None,
    gpos: bool = True,
    **extra: Any,
) -> tuple[list[str], list[str]]:
    """The steps of one test recipe's build and the files that it writes."""
    office = tmp_path / "office"
    office_faces(office, tables, gpos)
    work, out = tmp_path / "work", tmp_path / "out"
    out.mkdir()
    steps = Steps(work)
    monkeypatch.setattr(build.Build, "run", steps)
    folders = {"base": "bases/base", "arabic": "bases/arabic", "Lato": "bases/lato"}
    inputs = build.Inputs(
        {**folders, "Inter": "bases/i", "Signs": "bases/signs"},
        {style: (str(office / name), "Version 6.27", "") for style, name in FILES.items()},
    )
    written = build.build_font(
        str(tmp_path / "recipes" / "test" / "recipe.toml"),
        recipe(**extra),
        inputs,
        str(work),
        str(out),
        1,
        measure,
    )
    return steps.scripts(), written


DEVICE = ["advance_deltas apply", "own_ltsh", "own_hdmx", "own_vdmx"]
FINISH = ["office_values", "ink_overlap apply", "ink_overlap apply"]


def test_builds_a_font_whose_office_faces_have_device_tables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts, written = run(tmp_path, monkeypatch, ("LTSH", "hdmx", "VDMX"))
    assert scripts == [
        "open_draft",
        "own_outlines",
        "own_cmap",
        "unmapped",
        *DEVICE,
        *FINISH,
        "own_names",
    ]
    assert written == ["Test-Regular.ttf"]


def test_takes_the_office_joins_of_letters_and_marks_before_the_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts, _ = run(tmp_path, monkeypatch, ("LTSH", "hdmx", "VDMX"), joins="office")
    assert scripts == [
        "open_draft",
        "own_outlines",
        "own_cmap",
        "unmapped",
        *DEVICE,
        "mark_joins",
        *FINISH,
        "own_names",
    ]


def test_takes_the_plain_values_for_an_office_font_without_gpos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts, _ = run(tmp_path, monkeypatch, ("LTSH",), gpos=False)
    assert scripts == [
        "open_draft",
        "own_outlines",
        "own_cmap",
        "unmapped",
        "advance_deltas apply",
        "own_ltsh",
        "plain_values",
        *FINISH[1:],
        "own_names",
    ]


def test_builds_a_font_with_borrowed_glyphs_moves_and_no_device_tables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    borrowed = {
        "name": "Lato",
        "release": "lato 1",
        "folder": "bases/lato",
        "pattern": "Lato-{}.ttf",
        "files": {},
        "factors": {"Regular": 0.9, "Bold": 0.8, "Italic": 0.7, "BoldItalic": 0.6},
    }
    scripts, written = run(
        tmp_path,
        monkeypatch,
        (),
        borrowed=[borrowed],
        scripts=["arabic"],
        arabic={"regular": "A-Regular.ttf", "bold": "A-Bold.ttf"},
        moves=["hamza-up", "marks"],
    )
    assert scripts == [
        "open_draft",
        "own_outlines",
        "borrowed_glyphs",
        "arabic_observed",
        "own_cmap",
        "unmapped",
        "advance_deltas apply",
        *FINISH,
        "hamza_move",
        "vowel_marks",
        "own_names",
    ]
    assert written == [
        "Test-Regular.ttf",
        "outlines/Test-Regular.tsv",
        "borrowed/Test-Regular.tsv",
        "hamza/Test-Regular.tsv",
        "marks/Test-Regular.tsv",
    ]


SIGNS = {
    "name": "Signs",
    "release": "signs 1",
    "folder": "bases/signs",
    "pattern": "Signs-{}.ttf",
    "files": {},
    "factors": {"Regular": 0.9, "Bold": 0.8, "Italic": "none", "BoldItalic": "none"},
    "characters": ["U+066A", "U+06D4"],
    "after_arabic": True,
}


def test_borrows_the_signs_that_the_arabic_base_lacks_after_the_arabic_step(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lato = {
        "name": "Lato",
        "release": "lato 1",
        "folder": "bases/lato",
        "pattern": "Lato-{}.ttf",
        "files": {},
        "factors": {"Regular": 0.9, "Bold": 0.8, "Italic": 0.7, "BoldItalic": 0.6},
    }
    scripts, written = run(
        tmp_path,
        monkeypatch,
        (),
        borrowed=[lato, SIGNS],
        scripts=["arabic"],
        arabic={"regular": "A-Regular.ttf", "bold": "A-Bold.ttf"},
    )
    assert scripts[:6] == [
        "open_draft",
        "own_outlines",
        "borrowed_glyphs",
        "arabic_observed",
        "borrowed_glyphs",
        "own_cmap",
    ]
    steps: Any = build.Build.run
    first, later = (c for c in steps.commands if c[3].endswith("borrowed_glyphs.py"))
    # Step 2b takes the fonts without `after_arabic`, step 3b only those, on the Arabic's faces.
    assert "Lato" in first and "Signs" not in first
    assert later[4].endswith("3b-borrowed")
    assert later[6].endswith(os.path.join("3-arabic", "Test-Regular.ttf"))
    assert later[7:] == (
        "--font",
        "Signs",
        "bases/signs/Signs-{}.ttf",
        "0.9,0.8,none,none",
        "--only",
        "Signs",
        "U+066A,U+06D4",
    )
    # The two lists of borrowed glyphs of a face are one list, the earlier step's first.
    assert written == ["Test-Regular.ttf", "outlines/Test-Regular.tsv", "borrowed/Test-Regular.tsv"]
    listed = (tmp_path / "out" / "borrowed" / "Test-Regular.tsv").read_text()
    assert listed == "# head\nrow\n# head\nrow\n"


def test_draws_from_the_base_letters_again_after_the_moves_and_fits_glyphs_into_their_rooms(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts, written = run(
        tmp_path,
        monkeypatch,
        (),
        borrowed=[SIGNS],
        scripts=["arabic"],
        arabic={"regular": "A-Regular.ttf", "bold": "A-Bold.ttf"},
        composed=["U+FB00", "U+2160-U+217F"],
        fit=True,
    )
    assert scripts == [
        "open_draft",
        "own_outlines",
        "letter_parts",
        "borrowed_glyphs",
        "arabic_observed",
        "borrowed_glyphs",
        "own_cmap",
        "unmapped",
        "advance_deltas apply",
        *FINISH,
        "letter_parts",
        "room_fit",
        "own_names",
    ]
    steps: Any = build.Build.run
    composing, again = [c for c in steps.commands if c[3].endswith("letter_parts.py")]
    assert composing[4].endswith("2-composed")
    assert composing[5].endswith(os.path.join("2-outlines", "Test-Regular.ttf"))
    assert composing[6:] == ("--characters", "U+FB00,U+2160-U+217F")
    # After the moves of the overlap steps, the glyphs that step 2 listed, drawn again.
    assert again[4].endswith("12c-composed")
    assert again[5].endswith(os.path.join("12-overlap", "Test-Regular.ttf"))
    assert again[6] == "--again"
    assert again[7].endswith(os.path.join("2-composed", "Test-Regular.ttf.composed.tsv"))
    fitting = next(c for c in steps.commands if c[3].endswith("room_fit.py"))
    assert fitting[4].endswith("12d-fit")
    assert fitting[5].endswith("office.ttf")
    # The lists of the composed glyphs and of the borrowed glyphs of steps 2b and 3b.
    lists = [fitting[n + 1] for n in range(len(fitting)) if fitting[n] == "--list"]
    assert [os.path.relpath(path, tmp_path / "work" / "Test CF") for path in lists] == [
        os.path.join("12c-composed", "Test-Regular.ttf.composed.tsv"),
        os.path.join("2b-borrowed", "Test-Regular.ttf.borrowed.tsv"),
        os.path.join("3b-borrowed", "Test-Regular.ttf.borrowed.tsv"),
    ]
    assert written == [
        "Test-Regular.ttf",
        "outlines/Test-Regular.tsv",
        "composed/Test-Regular.tsv",
        "borrowed/Test-Regular.tsv",
        "fitted/Test-Regular.tsv",
    ]


def test_needs_the_arabic_step_for_a_font_borrowed_after_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(SystemExit, match='needs "arabic" in the scripts'):
        run(tmp_path, monkeypatch, (), borrowed=[SIGNS])


def test_runs_thai_forms_when_thai_is_in_scripts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    borrowed = {
        "name": "Lato",
        "release": "lato 1",
        "folder": "bases/lato",
        "pattern": "Lato-{}.ttf",
        "files": {},
        "factors": {"Regular": 0.9, "Bold": 0.8},
    }
    scripts, written = run(
        tmp_path,
        monkeypatch,
        (),
        borrowed=[borrowed],
        scripts=["thai"],
        thai={"font": "Lato"},
    )
    assert scripts[:4] == ["open_draft", "own_outlines", "borrowed_glyphs", "thai_forms"]
    assert "thai/Test-Regular.tsv" in written


def test_puts_the_glyphs_back_at_the_base_places_after_the_moves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts, _ = run(tmp_path, monkeypatch, ("LTSH",), places="base", moves=["marks"])
    assert scripts == [
        "open_draft",
        "own_outlines",
        "own_cmap",
        "unmapped",
        "advance_deltas apply",
        "own_ltsh",
        *FINISH,
        "base_places",
        "vowel_marks",
        "own_names",
    ]


def test_gives_the_office_faces_when_only_the_closer_places_go_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts, _ = run(tmp_path, monkeypatch, ("LTSH",), places="closer")
    assert scripts[-2:] == ["base_places", "own_names"]
    steps: Any = build.Build.run
    command = next(c for c in steps.commands if c[3].endswith("base_places.py"))
    moves = next(c for c in steps.commands if c[3].endswith("ink_overlap.py"))
    # The same Office face as the moves measure against.
    assert command[-2:] == ("--office", moves[6])


def test_slants_the_upright_faces_of_a_base_into_its_italic_styles(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = {
        **recipe()["base"],
        "styles": {"Regular": "base.ttf", "Bold": "baseb.ttf"},
        "slant": 9.0,
        "slanted": {"Italic": "Regular", "BoldItalic": "Bold"},
    }
    scripts, _ = run(tmp_path, monkeypatch, ("LTSH",), base=base)
    assert scripts[:2] == ["base_faces", "open_draft"]
    steps: Any = build.Build.run
    command = steps.commands[0]
    assert command[-6:] == (
        "Regular=base.ttf",
        "Bold=baseb.ttf",
        "--slant",
        "9.0",
        "Italic=Regular",
        "BoldItalic=Bold",
    )


def test_needs_the_files_of_the_styles_to_slant_a_base(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = {**recipe()["base"], "slant": 9.0, "slanted": {"Italic": "Regular"}}
    with pytest.raises(SystemExit, match="needs `styles`"):
        run(tmp_path, monkeypatch, ("LTSH",), base=base)


ADDED = {
    "name": "Inter",
    "release": "inter 1",
    "folder": "bases/i",
    "pattern": "Inter-{}.ttf",
    "files": {"Inter-Regular.ttf": ""},
    "characters": ["U+2713", "U+2756"],
}


def test_adds_the_characters_after_the_device_tables_and_the_moves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts, written = run(tmp_path, monkeypatch, ("LTSH",), added=[ADDED], moves=["marks"])
    assert scripts == [
        "open_draft",
        "own_outlines",
        "own_cmap",
        "unmapped",
        "advance_deltas apply",
        "own_ltsh",
        *FINISH,
        "vowel_marks",
        "added_glyphs",
        "own_names",
    ]
    assert written == ["Test-Regular.ttf", "marks/Test-Regular.tsv", "added/Test-Regular.tsv"]


def test_makes_the_math_table_last_from_the_borrowed_font_that_it_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stix = {
        "name": "Lato",
        "release": "lato 1",
        "folder": "bases/lato",
        "pattern": "Lato-{}.ttf",
        "files": {},
        "factors": {"Regular": 1.001, "Bold": 1.0, "Italic": 1.0, "BoldItalic": 1.0},
    }
    base = dict(recipe()["base"], open_draft="test-math")
    scripts, written = run(
        tmp_path, monkeypatch, (), borrowed=[stix], math={"font": "Lato"}, base=base
    )
    assert scripts == [
        "open_draft",
        "own_outlines",
        "borrowed_glyphs",
        "own_cmap",
        "unmapped",
        "advance_deltas apply",
        *FINISH,
        "math_table",
        "own_names",
    ]
    assert written == [
        "Test-Regular.ttf",
        "borrowed/Test-Regular.tsv",
        "math/Test-Regular.tsv",
        "copies/Test-Regular.tsv",
        "assembled/Test-Regular.tsv",
        "math-gaps/Test-Regular.tsv",
    ]


def test_squeezes_the_base_in_step_0_and_needs_its_styles_for_that(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    steps = Steps(tmp_path / "work")
    monkeypatch.setattr(build.Build, "run", steps)
    office_faces(tmp_path / "office", ())
    inputs = build.Inputs(
        {"base": "b"},
        {style: (str(tmp_path / "office" / name), "", "") for style, name in FILES.items()},
    )
    base = dict(recipe()["base"], styles={"Regular": "Base-R.ttf"}, squeeze=0.82)
    work = str(tmp_path / "work")
    font = build.prepared(str(tmp_path / "recipe.toml"), recipe(base=base), inputs, work, 1, None)
    build.outlines(font)
    assert steps.commands[0][4:] == (
        font.folder("0-base"),
        "b",
        "Base",
        "--squeeze",
        "0.82",
        "Regular=Base-R.ttf",
    )
    kept = dict(base, unsqueezed={"Regular": ["U+00B0", "U+2500"]})
    third = str(tmp_path / "third")
    font = build.prepared(str(tmp_path / "recipe.toml"), recipe(base=kept), inputs, third, 1, None)
    build.outlines(font)
    step_0 = [command for command in steps.commands if command[4] == font.folder("0-base")]
    assert step_0[0][7:11] == ("--squeeze", "0.82", "--unsqueezed", "Regular=U+00B0,U+2500")
    other_style = dict(kept, unsqueezed={"Bold": ["U+00B0"]})
    fifth = str(tmp_path / "fifth")
    font = build.prepared(
        str(tmp_path / "recipe.toml"), recipe(base=other_style), inputs, fifth, 1, None
    )
    with pytest.raises(SystemExit, match="names a style that the base lacks"):
        build.outlines(font)
    del kept["squeeze"]
    fourth = str(tmp_path / "fourth")
    font = build.prepared(str(tmp_path / "recipe.toml"), recipe(base=kept), inputs, fourth, 1, None)
    with pytest.raises(SystemExit, match="kept unsqueezed need a squeeze"):
        build.outlines(font)
    del base["styles"]
    other = str(tmp_path / "other")
    font = build.prepared(str(tmp_path / "recipe.toml"), recipe(base=base), inputs, other, 1, None)
    with pytest.raises(SystemExit, match="needs the base's styles"):
        build.outlines(font)


def test_gives_the_fonts_of_added_characters_their_files_and_characters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    steps = Steps(tmp_path / "work")
    monkeypatch.setattr(build.Build, "run", steps)
    office_faces(tmp_path / "office", ())
    inputs = build.Inputs(
        {"base": "b", "Inter": "bases/i"},
        {style: (str(tmp_path / "office" / name), "", "") for style, name in FILES.items()},
    )
    font = build.prepared(
        str(tmp_path / "recipe.toml"),
        recipe(added=[ADDED]),
        inputs,
        str(tmp_path / "work"),
        1,
        None,
    )
    Path(tmp_path / "last").mkdir()
    Path(tmp_path / "last" / "Test-Bold.ttf").write_text("face")
    build.added(font, str(tmp_path / "last"))
    assert steps.commands[0][5:] == (
        str(tmp_path / "last" / "Test-Bold.ttf"),
        "--font",
        "Inter",
        "bases/i/Inter-{}.ttf",
        "U+2713,U+2756",
    )


def test_gives_the_borrowed_fonts_their_files_and_factors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    borrowed = {
        "name": "Lato",
        "release": "lato 1",
        "folder": "bases/lato",
        "pattern": "Lato-{}.ttf",
        "files": {},
        "factors": {"Regular": 0.9, "Bold": 0.8, "Italic": 0.7, "BoldItalic": 0.6},
    }
    upright = {
        "name": "Mono",
        "release": "mono 1",
        "folder": "bases/mono",
        "pattern": "Mono-{}.ttf",
        "files": {},
        "factors": {"Regular": 0.5, "Bold": 0.4, "Italic": "none", "BoldItalic": "none"},
        "replaces": ["U+002B", "U+2211"],
        "characters": ["U+002B", "U+2211", "U+2212"],
    }
    steps = Steps(tmp_path / "work")
    monkeypatch.setattr(build.Build, "run", steps)
    office_faces(tmp_path / "office", ())
    inputs = build.Inputs(
        {"base": "b", "Lato": "bases/lato", "Mono": "bases/mono"},
        {style: (str(tmp_path / "office" / name), "", "") for style, name in FILES.items()},
    )
    font = build.prepared(
        str(tmp_path / "recipe.toml"),
        recipe(borrowed=[borrowed, upright]),
        inputs,
        str(tmp_path / "work"),
        1,
        None,
    )
    Path(tmp_path / "last").mkdir()
    Path(tmp_path / "last" / "Test-Bold.ttf").write_text("face")
    build.borrowed(font, str(tmp_path / "last"))
    assert steps.commands[0][5:] == (
        font.office_of["Bold"],
        str(tmp_path / "last" / "Test-Bold.ttf"),
        "--font",
        "Lato",
        "bases/lato/Lato-{}.ttf",
        "0.9,0.8,0.7,0.6",
        "--font",
        "Mono",
        "bases/mono/Mono-{}.ttf",
        "0.5,0.4,none,none",
        "--replace",
        "Mono",
        "U+002B,U+2211",
        "--only",
        "Mono",
        "U+002B,U+2211,U+2212",
    )


@pytest.mark.parametrize(
    ("own", "font_slant", "pairs"),
    [
        # The italic styles slanted by the font's one slant.
        ({}, {"slant": 9.5}, ["Italic=Regular", "BoldItalic=Bold"]),
        # Letters that the Office font slants in its upright faces too: the entry's own slant,
        # in a font without one, slants the upright styles as well.
        ({"slant": 9.5}, {}, ["Regular=Regular", "Bold=Bold", "Italic=Regular", "BoldItalic=Bold"]),
    ],
)
def test_slants_a_borrowed_font_without_italics_by_the_fonts_one_slant(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    own: dict[str, float],
    font_slant: dict[str, float],
    pairs: list[str],
) -> None:
    slanted_styles = dict(pair.split("=") for pair in pairs)
    upright = {
        "name": "Serif Script",
        "release": "script 1",
        "folder": "bases/script",
        "files": {},
        "styles": {"Regular": "Script-Regular.ttf", "Bold": "Script-Bold.ttf"},
        "slanted": slanted_styles,
        "factors": {"Regular": 0.9, "Bold": 0.9, "Italic": 0.9, "BoldItalic": 0.9},
        **own,
    }
    steps = Steps(tmp_path / "work")
    monkeypatch.setattr(build.Build, "run", steps)
    office_faces(tmp_path / "office", ())
    inputs = build.Inputs(
        {"base": "b", "Serif Script": "bases/script"},
        {style: (str(tmp_path / "office" / name), "", "") for style, name in FILES.items()},
    )
    font = build.prepared(
        str(tmp_path / "recipe.toml"),
        recipe(borrowed=[upright], **font_slant),
        inputs,
        str(tmp_path / "work"),
        1,
        None,
    )
    Path(tmp_path / "last").mkdir()
    Path(tmp_path / "last" / "Test-Bold.ttf").write_text("face")
    build.borrowed(font, str(tmp_path / "last"))
    slanted, glyphs = steps.commands
    assert os.path.basename(slanted[3]) == "base_faces.py"
    out = font.folder("2a-SerifScript")
    assert slanted[4:] == (
        out,
        "bases/script",
        "SerifScript",
        "Regular=Script-Regular.ttf",
        "Bold=Script-Bold.ttf",
        "--slant",
        "9.5",
        *pairs,
    )
    pattern = os.path.join(out, "SerifScript-{}.ttf")
    assert glyphs[-4:] == ("--font", "Serif Script", pattern, "0.9,0.9,0.9,0.9")


@pytest.mark.parametrize(
    ("base", "own", "found"),
    [({"slant": 12.0}, None, 12.0), ({}, 9.5, 9.5), ({"slant": 12.0}, 9.5, None), ({}, None, None)],
)
def test_takes_the_one_slant_of_the_base_or_of_the_recipe(
    base: dict[str, float], own: float | None, found: float | None
) -> None:
    font = recipe(base={**recipe()["base"], **base}, **({"slant": own} if own else {}))
    if found is None:
        with pytest.raises(SystemExit, match="needs one `slant`"):
            build.font_slant(font)
    else:
        assert build.font_slant(font) == found


@pytest.mark.parametrize(
    ("tables", "measured"),
    [
        (
            ("LTSH", "hdmx", "VDMX"),
            [
                "advance_deltas measure",
                "advance_deltas apply",
                "own_ltsh measure",
                "own_ltsh",
                "own_hdmx measure",
            ],
        ),
        (
            ("LTSH",),
            ["advance_deltas measure", "advance_deltas apply", "own_ltsh measure", "own_ltsh"],
        ),
        ((), ["advance_deltas measure", "advance_deltas apply"]),
    ],
)
def test_measures_the_device_data_of_the_tables_that_the_office_faces_have(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tables: tuple[str, ...], measured: list[str]
) -> None:
    scripts, written = run(tmp_path, monkeypatch, tables, ("xtask", "abc"))
    assert scripts == ["open_draft", "own_outlines", "own_cmap", "unmapped", *measured]
    assert written == []


def test_knows_the_style_of_a_face() -> None:
    assert [build.style_of(f"F-{style}.ttf") for style in build.STYLES] == list(build.STYLES)


def write_inputs(root: Path, extra: dict[str, Any]) -> dict[str, Any]:
    """A recipe with its base and borrowed files under `root`, by their SHA-256."""
    found = recipe(**extra)
    for entry in [found["base"], *found.get("borrowed", []), *found.get("added", [])]:
        folder = root / entry["folder"]
        folder.mkdir(parents=True)
        for name in list(entry["files"]):
            (folder / name).write_text(name)
            entry["files"][name] = hashlib.sha256(name.encode()).hexdigest()
    return found


def test_checks_the_files_and_the_office_version(tmp_path: Path) -> None:
    lato = {
        "name": "Lato",
        "release": "lato 1",
        "folder": "bases/lato",
        "files": {"Lato-Regular.ttf": ""},
    }
    found = write_inputs(
        tmp_path, {"borrowed": [lato], "added": [dict(ADDED, files={"I.ttf": ""})]}
    )
    office_faces(tmp_path / "office", ())
    inputs = build.checked(found, str(tmp_path), str(tmp_path / "office"))
    assert inputs.folders == {
        "base": str(tmp_path / "bases/base"),
        "Lato": str(tmp_path / "bases/lato"),
        "Inter": str(tmp_path / "bases/i"),
    }
    assert inputs.office["Regular"][1] == "Version 6.27"
    with pytest.raises(SystemExit, match="not 7"):
        build.checked(dict(found, office_version="7"), str(tmp_path), str(tmp_path / "office"))
    (tmp_path / "bases/lato/Lato-Regular.ttf").write_text("changed")
    with pytest.raises(SystemExit, match=r"Lato-Regular\.ttf has SHA-256"):
        build.checked(found, str(tmp_path), str(tmp_path / "office"))


def test_builds_and_records_a_draft(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(build.importlib.metadata, "version", lambda _name: "1.0")
    lato = {
        "name": "Lato",
        "release": "lato 1",
        "folder": "bases/lato",
        "pattern": "Lato-{}.ttf",
        "files": {"Lato-Regular.ttf": ""},
        "factors": {"Regular": 0.9, "Bold": 0.8, "Italic": 0.7, "BoldItalic": 0.6},
    }
    inter = dict(ADDED, files={"Inter-Regular.ttf": ""})
    found = write_inputs(tmp_path, {"borrowed": [lato], "added": [inter]})
    path = tmp_path / "recipe.toml"
    path.write_text(toml(found))
    office_faces(tmp_path / "office", ())
    steps = Steps(tmp_path / "work")
    monkeypatch.setattr(build.Build, "run", steps)
    build.main(
        [
            str(tmp_path / "out"),
            str(tmp_path / "work"),
            str(tmp_path / "office"),
            "7",
            "bases=abc,recipes=def",
            "fonts.py build",
            str(path),
        ]
    )
    with open(tmp_path / "out" / "BUILD.toml", "rb") as file:
        record = tomllib.load(file)
    assert record["inputs"] == {"bases": "abc", "recipes": "def"}
    assert record["epoch"] == 7
    assert record["fonts"][0]["borrowed"] == [{"release": "lato 1", "files": lato["files"]}]
    assert record["fonts"][0]["added"] == [{"release": "inter 1", "files": inter["files"]}]
    assert record["fonts"][0]["base"]["release"] == "base 1"
    assert record["fonts"][0]["office"]["Regular"]["version"] == "Version 6.27"
    assert set(record["files"]) == {
        "Test-Regular.ttf",
        "borrowed/Test-Regular.tsv",
        "added/Test-Regular.tsv",
    }
    sums = (tmp_path / "out" / "SHA256SUMS").read_text()
    assert sums == f"{record['files']['Test-Regular.ttf']}  Test-Regular.ttf\n"
    assert capsys.readouterr().out.splitlines()[-1].endswith("3 files and BUILD.toml")


def test_measures_without_a_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    found = write_inputs(tmp_path, {})
    path = tmp_path / "recipe.toml"
    path.write_text(toml(found))
    office_faces(tmp_path / "office", ())
    monkeypatch.setattr(build.Build, "run", Steps(tmp_path / "work"))
    build.main(
        [
            "--measure",
            "xtask",
            "abc",
            str(tmp_path / "out"),
            str(tmp_path / "work"),
            str(tmp_path / "office"),
            "7",
            "bases=abc",
            "fonts.py measure",
            str(path),
        ]
    )
    assert not (tmp_path / "out" / "BUILD.toml").exists()


def test_needs_its_arguments() -> None:
    with pytest.raises(SystemExit):
        build.main(["out"])


def test_runs_a_step_and_stops_at_a_failure(tmp_path: Path) -> None:
    steps = build.Build(str(tmp_path), 1, str(tmp_path / "log"))
    steps.run("true")
    with pytest.raises(SystemExit, match="step failed"):
        steps.run("false")
    assert (tmp_path / "log").read_text() == "$ true\n$ false\n"


def test_runs_the_faces_of_a_step_a_given_number_at_a_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    steps = build.Build(str(tmp_path), 1, str(tmp_path / "log"))
    lock, running, most = threading.Lock(), [0], [0]

    def run(*_: str) -> None:
        with lock:
            running[0] += 1
            most[0] = max(most[0], running[0])
        time.sleep(0.05)
        with lock:
            running[0] -= 1

    monkeypatch.setattr(steps, "run", run)
    steps.each(lambda face: (face,), ["a", "b", "c"], at_once=1)
    assert most[0] == 1
    steps.each(lambda face: (face,), ["a", "b", "c"])
    assert most[0] == 3


def toml(value: dict[str, Any]) -> str:
    """`value` as TOML, for the tables and lists of strings and numbers of a recipe."""

    def inline(item: Any) -> str:
        if isinstance(item, dict):
            return (
                "{ " + ", ".join(f'"{key}" = {inline(entry)}' for key, entry in item.items()) + " }"
            )
        if isinstance(item, list):
            return "[" + ", ".join(inline(entry) for entry in item) + "]"
        return f'"{item}"' if isinstance(item, str) else str(item)

    return "".join(f"{key} = {inline(entry)}\n" for key, entry in value.items())


STEP = """
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helper
out, source = sys.argv[1], sys.argv[2]
os.makedirs(out)
with open(source) as file:
    text = file.read()
with open(os.path.join(out, "result.txt"), "w") as file:
    file.write(text + helper.WORD + sys.argv[3])
with open(os.path.join(os.path.dirname(out), "runs.txt"), "a") as file:
    file.write("run")
print("made", flush=True)
"""


def test_takes_a_step_whose_inputs_did_not_change_from_the_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools = tmp_path / "tools"
    tools.mkdir()
    (tools / "step.py").write_text(STEP)
    (tools / "helper.py").write_text("WORD = 'one'\n")
    monkeypatch.setattr(build, "TOOLS", str(tools))
    source = tmp_path / "source.txt"
    source.write_text("a")
    cache = build.StepCache(str(tmp_path / "cache"), 1)

    def once(name: str, word: str = "!") -> tuple[str, bool, str]:
        work = tmp_path / name
        work.mkdir()
        steps = build.Build(str(work), 1, str(work / "log"), cache)
        steps.step("step.py", str(work / "out"), str(source), word, out=str(work / "out"))
        result = (work / "out" / "result.txt").read_text()
        return result, (work / "runs.txt").exists(), (work / "log").read_text()

    assert once("first")[:2] == ("aone!", True)
    result, ran, log = once("second")
    assert (result, ran) == ("aone!", False)
    assert "from the step cache" in log
    assert "made" in log
    source.write_text("b")
    assert once("input")[:2] == ("bone!", True)
    (tools / "helper.py").write_text("WORD = 'two'\n")
    assert once("module")[:2] == ("btwo!", True)
    assert once("argument", "?")[:2] == ("btwo?", True)
    assert once("again", "?")[:2] == ("btwo?", False)


def test_runs_every_step_without_a_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tools = tmp_path / "tools"
    tools.mkdir()
    (tools / "step.py").write_text(STEP)
    (tools / "helper.py").write_text("WORD = 'one'\n")
    monkeypatch.setattr(build, "TOOLS", str(tools))
    monkeypatch.setenv(build.CACHE_VARIABLE, str(tmp_path / "elsewhere"))
    source = tmp_path / "source.txt"
    source.write_text("a")
    for name in ("first", "second"):
        work = tmp_path / name
        work.mkdir()
        steps = build.Build(str(work), 1, str(work / "log"))
        assert build.CACHE_VARIABLE not in steps.environment
        steps.step("step.py", str(work / "out"), str(source), "!", out=str(work / "out"))
        assert (work / "runs.txt").exists()


def test_names_the_code_that_a_step_reaches() -> None:
    files = {
        os.path.basename(path)
        for path in build.code_files(os.path.join(build.TOOLS, "arabic_observed.py"))
    }
    assert {"arabic_observed.py", "arabic_forms.py", "own_vdmx.py"} <= files
    assert "ink_overlap.py" not in files


def test_reads_an_office_face_of_a_collection_and_a_version_per_style(tmp_path: Path) -> None:
    found = write_inputs(tmp_path, {})
    office = tmp_path / "office"
    office_faces(office, ())
    collection = TTCollection()
    collection.fonts = [TTFont(office / "office.ttf"), TTFont(office / "officeb.ttf")]
    collection.fonts[1]["name"].setName("Version 6.99", 5, 3, 1, 0x409)
    collection.save(office / "pair.ttc")
    versions = {"Regular": "6.27", "Bold": "6.99", "Italic": "6.27", "BoldItalic": "6.27"}
    faces = dict(FILES, Bold="pair.ttc#1")
    inputs = build.checked(
        dict(found, office_faces=faces, office_version=versions), str(tmp_path), str(office)
    )
    assert inputs.office["Bold"][1:] == (
        "Version 6.99",
        hashlib.sha256((office / "pair.ttc").read_bytes()).hexdigest(),
    )
    with pytest.raises(SystemExit, match=r"not 6\.27"):
        build.checked(dict(found, office_faces=faces), str(tmp_path), str(office))
    folder = tmp_path / "work"
    folder.mkdir()
    single = build.office_file(str(office / "pair.ttc#1"), str(folder))
    assert single == str(folder / "pair.ttf")
    assert TTFont(single)["name"].getDebugName(5) == "Version 6.99"
    link = build.office_file(str(office / "office.ttf"), str(folder))
    assert os.path.realpath(link) == str(office / "office.ttf")
    assert build.face_spec("office.ttf") == ("office.ttf", -1)


def test_takes_n_ary_glyphs_from_the_n_ary_fonts_and_no_other_glyph(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def entry(name: str, pattern: str, **more: Any) -> dict[str, Any]:
        factors = {"Regular": 0.9, "Bold": 0.9, "Italic": 0.9, "BoldItalic": 0.9}
        folder = f"bases/{name.lower()}"
        return (
            {"name": name, "release": "1", "folder": folder, "pattern": pattern}
            | {
                "files": {},
                "factors": factors,
            }
            | more
        )

    signs = entry("Signs", "Signs-{}.ttf", centered=["U+002B"])
    shown = entry("Shown", "Shown.ttc#1")
    del shown["factors"]
    steps = Steps(tmp_path / "work")
    monkeypatch.setattr(build.Build, "run", steps)
    office_faces(tmp_path / "office", ())
    inputs = build.Inputs(
        {"base": "b", "Signs": "bases/signs", "Shown": "bases/shown"},
        {style: (str(tmp_path / "office" / name), "", "") for style, name in FILES.items()},
    )
    math = {
        "font": "Signs",
        "nary": ["Signs", "Shown"],
        "weight": 0.1,
        "operators": ["U+2211", "U+222B"],
        "radicals": ["U+221A"],
    }
    font = build.prepared(
        str(tmp_path / "recipe.toml"),
        recipe(borrowed=[signs, shown], math=math),
        inputs,
        str(tmp_path / "work"),
        1,
        None,
    )
    Path(tmp_path / "last").mkdir()
    Path(tmp_path / "last" / "Test-Bold.ttf").write_text("face")
    build.borrowed(font, str(tmp_path / "last"))
    assert steps.commands[0][7:] == (
        "--font",
        "Signs",
        "bases/signs/Signs-{}.ttf",
        "0.9,0.9,0.9,0.9",
        "--center",
        "Signs",
        "U+002B",
    )
    build.math(font, str(tmp_path / "last"))
    assert steps.commands[1][7:] == (
        "--font",
        "Signs",
        "bases/signs/Signs-Bold.ttf",
        "0.9",
        "--nary",
        "Signs",
        "bases/signs/Signs-Bold.ttf",
        "--nary",
        "Shown",
        "bases/shown/Shown.ttc#1",
        "--weight",
        "0.1",
        "--operators",
        "U+2211,U+222B",
        "--radicals",
        "U+221A",
    )


def test_office_file_normalizes_small_upem_and_symlinks_2048(tmp_path: Path) -> None:
    from faces import face as make_face
    from fontTools.ttLib import TTFont

    small = Path(make_face(tmp_path / "small.ttf", 256, {0x41: (10, 100, 0, 180)}))
    normal = Path(make_face(tmp_path / "normal.ttf", 2048, {0x41: (80, 800, 0, 1440)}))
    out = tmp_path / "office"
    out.mkdir()
    scaled_path = Path(build.office_file(str(small), str(out)))
    linked_path = Path(build.office_file(str(normal), str(out)))
    assert not scaled_path.is_symlink()
    assert linked_path.is_symlink()
    scaled_font: Any = TTFont(scaled_path)
    assert scaled_font["head"].unitsPerEm == 2048
    assert scaled_font["glyf"]["u0041"].xMax == 800


def test_passes_base_and_borrowed_variable_axes_to_base_faces(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    steps = Steps(tmp_path / "work")
    monkeypatch.setattr(build.Build, "run", steps)
    office_faces(tmp_path / "office", ())
    ea_recipe = recipe(
        styles=["Regular"],
        borrowed=[
            {
                "name": "Noto Sans",
                "release": "2.015",
                "folder": "bases/noto-sans",
                "files": {},
                "styles": {"Regular": "NotoSans-VF.ttf"},
                "axes": {"Regular": {"wght": 309, "wdth": 97}},
                "factors": {"Regular": 1.05, "Bold": "-", "Italic": "-", "BoldItalic": "-"},
                "replaces": ["U+0021-U+007E"],
            }
        ],
    )
    ea_recipe["base"]["styles"] = {"Regular": "NotoSansCJKjp-VF.ttf"}
    ea_recipe["base"]["axes"] = {"Regular": {"wght": 280}}
    inputs = build.Inputs(
        folders={"base": "bases/noto-cjk", "Noto Sans": "bases/noto-sans"},
        office={"Regular": (str(tmp_path / "office" / FILES["Regular"]), "", "")},
    )
    font = build.prepared(
        str(tmp_path / "recipe.toml"), ea_recipe, inputs, str(tmp_path / "work"), 1, None
    )
    build.outlines(font)
    assert "--axes" in steps.commands[0]
    assert "Regular=wght:280" in steps.commands[0]
    borrowed_step = next(cmd for cmd in steps.commands if "2a-NotoSans" in " ".join(cmd))
    assert "Regular=wdth:97,wght:309" in borrowed_step
    bad = {"font": "bad", "base": {"name": "X", "axes": {"Regular": {"wght": 300}}}}
    with pytest.raises(SystemExit, match="needs `styles`"):
        build.validate_base_options(bad)
    bad_style = {
        "font": "bad",
        "base": {"name": "X", "styles": {"Regular": "a.ttf"}, "axes": {"Bold": {"wght": 700}}},
    }
    with pytest.raises(SystemExit, match="style that the base lacks"):
        build.validate_base_options(bad_style)


def test_passes_base_extrapolate_options_and_validates_conflicts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    steps = Steps(tmp_path / "work")
    monkeypatch.setattr(build.Build, "run", steps)
    office_faces(tmp_path / "office", ())
    ext_recipe = recipe(styles=["Regular"])
    ext_recipe["base"]["styles"] = {"Regular": "Arimo-VF.ttf"}
    ext_recipe["base"]["extrapolate"] = {
        "Regular": {
            "axis": "wght",
            "from": 400,
            "to": 700,
            "tx": 1.93,
            "ty": 2.05,
            "sx": 1.16,
            "sy": 1.04,
        }
    }
    inputs = build.Inputs(
        folders={"base": "bases/arimo-vf"},
        office={"Regular": (str(tmp_path / "office" / FILES["Regular"]), "", "")},
    )
    font = build.prepared(
        str(tmp_path / "recipe.toml"), ext_recipe, inputs, str(tmp_path / "work"), 1, None
    )
    build.outlines(font)
    assert "--extrapolate" in steps.commands[0]
    assert "Regular=wght:400:700:1.93:2.05:1.16:1.04" in steps.commands[0]
    overlap = {
        "font": "bad",
        "base": {
            "name": "X",
            "styles": {"Regular": "a.ttf"},
            "axes": {"Regular": {"wght": 700}},
            "extrapolate": {
                "Regular": {
                    "axis": "wght",
                    "from": 400,
                    "to": 700,
                    "tx": 2.0,
                    "ty": 2.0,
                    "sx": 1.1,
                    "sy": 1.0,
                }
            },
        },
    }
    with pytest.raises(SystemExit, match="overlap"):
        build.validate_base_options(overlap)

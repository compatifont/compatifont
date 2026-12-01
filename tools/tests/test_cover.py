import os
import shutil
from pathlib import Path

import pytest
from faces import face
from fontTools.ttLib import TTFont

import cover

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_each_cover_is_the_one_that_the_tool_draws() -> None:
    fonts = cover.fonts_of(ROOT)
    assert fonts
    assert cover.write(fonts, ROOT, check=True) == []


def test_draws_each_script_that_the_font_has_and_credits_its_bases() -> None:
    text = cover.cover("arimo-cf", ROOT)
    assert text.startswith('<svg xmlns="http://www.w3.org/2000/svg"')
    assert "<title>Arimo CF</title>" in text
    assert "<text" not in text
    face = cover.Face(cover.regular_face("arimo-cf", ROOT))
    assert [name for name, sample in cover.SCRIPTS if face.draws(sample)] == [
        "Greek",
        "Cyrillic",
        "Hebrew",
        "Arabic",
    ]


def test_east_asian_cover_includes_regional_characters() -> None:
    text = cover.cover("noto-serif-sc-cf", ROOT)
    assert "<title>Noto Serif SC CF</title>" in text
    rows = [line for line in text.splitlines() if line.startswith("<g transform=")]
    # Name + 2 Simplified Chinese lines + 4/5 Latin/punctuation lines + scripts + credit
    assert rows[1].count("<use ") == len("人人生而自由，在尊严和权利上一律平等。")  # noqa: RUF001
    assert rows[2].count("<use ") == len("天地玄黄，宇宙洪荒。日月盈昃，辰宿列张。")  # noqa: RUF001
    # Unmapped Hangul characters in Noto CJK designer names must not render as .notdef tofu.
    face_sc = cover.Face(
        cover.regular_face("noto-serif-sc-cf", ROOT, {"bucket": "osolmaz/compatifont"})
    )
    assert cover.printable(face_sc, "Sandoll 산돌, Park 박") == "Sandoll, Park"


def test_names_the_designer_and_the_maker_of_each_base() -> None:
    recipe = {
        "font": "Arimo CF",
        "base": {
            "name": "Arimo",
            "folder": "bases/arimo-22e482e2ce",
            "files": {"Arimo-Regular.ttf": ""},
        },
    }
    assert cover.credit(recipe, ROOT) == (
        "Arimo CF is drawn from Arimo (Steve Matteson, Monotype Imaging Inc.)."
    )


def test_names_a_maker_who_is_the_designer_once() -> None:
    recipe = {
        "font": "Caladea CF",
        "base": {
            "name": "Caladea",
            "folder": "bases/caladea-c45d50451d",
            "files": {"Caladea-Regular.otf": ""},
        },
    }
    assert cover.credit(recipe, ROOT) == (
        "Caladea CF is drawn from Caladea (Carolina Giovagnoli and Andres Torresi)."
    )


def test_wraps_the_credit_at_spaces() -> None:
    face = cover.Face(cover.regular_face("tinos-cf", ROOT))
    lines = cover.wrapped(face, " ".join(["word"] * 200), cover.CREDIT_SIZE)
    assert len(lines) > 1
    assert all(line.advance * line.size / face.upem <= cover.CREDIT_WIDTH for line in lines)
    assert cover.joined(face, [], cover.SMALL_SIZE).advance == 0


def copy(tmp_path: Path) -> str:
    faces = cover.FACES.format(font="arimo-cf")
    for part in (faces, "bases/arimo-22e482e2ce", "bases/mirza-1.0010g"):
        shutil.copytree(os.path.join(ROOT, part), tmp_path / part)
    recipe = os.path.join("fonts", "arimo-cf", "recipe.toml")
    shutil.copyfile(os.path.join(ROOT, recipe), tmp_path / recipe)
    return str(tmp_path)


def test_writes_a_cover_and_finds_one_that_differs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copy(tmp_path)
    monkeypatch.chdir(root)
    with pytest.raises(SystemExit, match="covers differ from the tool's: arimo-cf"):
        cover.main(["--check"])
    cover.main([])
    assert "arimo-cf: " in capsys.readouterr().out
    cover.main(["arimo-cf", "--check"])
    Path(cover.cover_path("arimo-cf", root)).write_text("<svg/>")
    with pytest.raises(SystemExit):
        cover.main(["--check"])


def test_needs_the_regular_face(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no Regular face"):
        cover.regular_face("missing-cf", str(tmp_path))


def test_a_face_without_its_name_shows_its_symbols_at_even_steps(tmp_path: Path) -> None:
    box = (10, 400, 0, 600)
    symbols = [0x2190 + index for index in range(cover.SYMBOL_ROWS * cover.SYMBOL_COUNT * 2)]
    path = face(
        tmp_path / "Symbols-Regular.ttf", 1000, {0x41: box, 0x31: box} | dict.fromkeys(symbols, box)
    )
    found = cover.Face(path)
    rows = found.symbols()
    assert len(rows) == cover.SYMBOL_ROWS
    assert rows[0].split(" ")[:2] == [chr(0x2190), chr(0x2192)]
    assert all(len(row.split(" ")) == cover.SYMBOL_COUNT for row in rows)
    small = cover.Face(face(tmp_path / "Few-Regular.ttf", 1000, {0x2190: box, 0x2713: box}))
    assert small.symbols() == [f"{chr(0x2190)} {chr(0x2713)}"]


def test_a_cover_of_symbols_has_a_headline_in_its_text_font(tmp_path: Path) -> None:
    box = (10, 400, 0, 600)
    files = tmp_path / cover.FACES.format(font="symbols-cf")
    files.mkdir(parents=True)
    face(files / "SymbolsCF-Regular.ttf", 1000, {0x2190: box, 0x2713: box})
    (tmp_path / "bases" / "text").mkdir(parents=True)
    letters = dict.fromkeys(range(0x20, 0x7F), box)
    face(tmp_path / "bases" / "text" / "Text-Regular.ttf", 1000, letters)
    recipe = tmp_path / "fonts" / "symbols-cf" / "recipe.toml"
    recipe.write_text(
        'font = "Symbols CF"\nstands_in_for = ["Alpha", "Beta", "Gamma"]\n'
        '[[merged]]\nname = "Text"\nfolder = "bases/text"\nfiles = { "Text-Regular.ttf" = "" }\n'
    )
    text = cover.cover("symbols-cf", str(tmp_path))
    assert "<title>Test</title>" in text
    rows = [line for line in text.splitlines() if line.startswith("<g transform=")]
    purpose = "for the symbols of Alpha, Beta and Gamma"
    credit = "Symbols CF is drawn from Text ()."
    assert [row.count("<use ") for row in rows] == [4, len(purpose), 3, len(credit)]
    recipe.write_text('font = "Symbols CF"\n')
    with pytest.raises(SystemExit, match="merges no font"):
        cover.cover("symbols-cf", str(tmp_path))


def test_a_line_clears_the_descender_of_the_line_above(tmp_path: Path) -> None:
    path = face(tmp_path / "Deep-Regular.ttf", 1000, {0x41: (10, 400, 0, 700)})
    deep = TTFont(path)
    deep["hhea"].ascent, deep["hhea"].descent = 1000, -300
    deep.save(path)
    font = cover.Face(path)
    name = cover.shaped(font, "A", 100)
    below = cover.shaped(font, "A", 20)
    assert cover.step(name, below) == pytest.approx(300 * 100 / 1000 + 1000 * 20 / 1000)
    assert cover.step(below, below) == pytest.approx(20 * cover.LEADING)


def test_lists_items_in_a_sentence() -> None:
    assert cover.listed(["A"]) == "A"
    assert cover.listed(["A", "B"]) == "A and B"
    assert cover.listed(["A", "B", "C"]) == "A, B and C"


def test_credits_each_merged_font() -> None:
    recipe = {
        "font": "Noto Symbols CF",
        "merged": [
            {
                "name": "Arimo",
                "folder": "bases/arimo-22e482e2ce",
                "files": {"Arimo-Regular.ttf": ""},
            }
        ],
    }
    assert cover.credit(recipe, ROOT) == (
        "Noto Symbols CF is drawn from Arimo (Steve Matteson, Monotype Imaging Inc.)."
    )


def test_leaves_out_a_maker_that_the_designer_already_names() -> None:
    recipe = {
        "font": "Intos CF",
        "base": {
            "name": "Intos",
            "folder": "bases/intos-fef9315c14",
            "files": {"Intos-Regular.ttf": ""},
        },
    }
    assert cover.credit(recipe, ROOT) == (
        "Intos CF is drawn from Intos (Rasmus Andersson (Inter); The Intos Project Authors)."
    )

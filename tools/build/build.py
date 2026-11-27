"""build.py [--measure XTASK SOURCE] OUT WORK OFFICE EPOCH INPUTS COMMAND RECIPE...: builds the
open fonts of the recipes into the draft folder OUT, the steps of `tools/fonts.py build`, which
calls it.

For each recipe (recipes/<font>/recipe.toml) it checks the SHA-256 of each file of the base, the
Arabic base and the borrowed fonts and the version of each Office face (the files of the recipe's
`office_faces` in OFFICE, the target's font folder), and runs the same ordered steps on its four
faces, each step's output in its own folder of WORK; the recipes build at the same time:

1. `open_draft.py --as-office --fill --share`: the base without its hinting, with the Office
   face's advances, kerning and face values and an empty glyph for each character that the base
   lacks;
2. `own_outlines.py`: each glyph with its base's outline, moved sideways to the Office left side
   bearing; with `[[borrowed]]` fonts in the recipe, `borrowed_glyphs.py`: each glyph that is
   still empty where the Office glyph has an outline drawn from the first borrowed font that has
   the character, at the font's factor for the style;
3. with "arabic" in the recipe's scripts, `arabic_observed.py`: the Arabic of the recipe's Arabic
   base at the Office face's places, raised by one amount per face;
4. `own_cmap.py` (and with `missing = "unmapped"` in the recipe `unmapped.py`, which leaves
   unmapped the characters whose glyph stays empty where the Office glyph has an outline),
   `advance_deltas.py apply`, `own_ltsh.py`, `own_hdmx.py`, `own_vdmx.py`, `office_values.py` and
   `own_names.py`: the Office face's character coverage, device widths and heights, values and the
   font's own names; the `LTSH`, `hdmx` and `VDMX` steps run only when every Office face of the
   recipe has that table, so that a draft has a device table only where its Office font has one;
5. `ink_overlap.py apply`, twice: each glyph outside Arabic moved sideways to its best overlap with
   the Office glyph;
6. with "hamza-up" in the recipe's moves, `hamza_move.py`; with "marks", `vowel_marks.py`.

The device widths of step 4 come from the recipe's folder `device`, which holds for each face the
advance deltas, the hinted sizes and the widths that a layout engine gave the draft, as data with
the SHA-256 of the face that it measured, so that a build needs no layout engine. With
--measure, the build runs the engine XTASK (whose commit SOURCE names) before each of those steps,
writes its results into `device` and stops after the last of them.

The steps see a folder of WORK that holds only the recipe's Office faces. Every step runs with
PYTHONHASHSEED=0 and SOURCE_DATE_EPOCH=EPOCH, so that the same inputs give the same bytes. OUT
gets the faces, SHA256SUMS, `outlines/` (what each Arabic glyph is drawn from), `borrowed/` (what
each borrowed glyph is drawn from), `hamza/` and `marks/` (the glyphs that the moves moved, for
faces with one), and BUILD.toml, the record: the command COMMAND, the Git object of each input
(INPUTS, PATH=HASH,...: the tree of each folder and the blob of each file that the build reads
from the repository, which a squash or a rebase keeps), EPOCH, the Python and package versions,
each recipe with its SHA-256, its base, Arabic base and borrowed fonts' files, each Office face by
file, version and SHA-256, and each file of OUT with its SHA-256. The record names the Office
faces only; nothing of them goes into OUT but the values that the steps copy into the faces.

`uv run -q --no-project --python 3.14.7 --with-requirements tools/requirements.txt python3 -I -B
tools/build/build.py ...`
"""

import concurrent.futures
import glob
import hashlib
import importlib.metadata
import os
import platform
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from fontTools.ttLib import TTFont

TOOLS = os.path.dirname(os.path.abspath(__file__))
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
PACKAGES = ("fonttools", "uharfbuzz", "freetype-py", "numpy", "pillow")
LISTS = (
    ("outlines", "3-arabic", ".ttf.outlines.tsv"),
    ("borrowed", "2b-borrowed", ".ttf.borrowed.tsv"),
    ("hamza", "13-hamza", ".ttf.hamza.tsv"),
    ("marks", "14-marks", ".ttf.marks.tsv"),
)
# The parts of a recipe whose files the build checks and records, with one table each or a list.
PARTS = ("base", "arabic")
Recipe = dict[str, Any]
# The command of a step for one face.
Command = Callable[[str], Sequence[str]]


def sha256(path: str) -> str:
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


def style_of(path: str) -> str:
    """The style of a face's file, from the end of its name."""
    stem = os.path.basename(path).removesuffix(".ttf")
    return next(
        style for style in ("BoldItalic", "Bold", "Italic", "Regular") if stem.endswith("-" + style)
    )


class Build:
    def __init__(self, work: str, epoch: int, log: str) -> None:
        self.work, self.log = work, log
        self.environment = dict(
            os.environ,
            PYTHONHASHSEED="0",
            SOURCE_DATE_EPOCH=str(epoch),
            TMPDIR=os.path.join(work, "tmp"),
        )
        os.makedirs(self.environment["TMPDIR"], exist_ok=True)

    def run(self, *command: str) -> None:
        with open(self.log, "a") as log:
            log.write("$ " + " ".join(command) + "\n")
            log.flush()
            done = subprocess.run(command, stdout=log, stderr=log, env=self.environment)
        if done.returncode != 0:
            raise SystemExit(
                f"step failed ({done.returncode}): {' '.join(command)}; see {self.log}"
            )

    def step(self, script: str, *arguments: str) -> None:
        self.run(sys.executable, "-I", "-B", os.path.join(TOOLS, script), *arguments)

    def each(self, command: Command, faces: list[str]) -> None:
        """`command(face)` for each face at once."""
        with concurrent.futures.ThreadPoolExecutor(len(faces)) as pool:
            list(pool.map(lambda face: self.run(*command(face)), faces))

    def each_step(
        self, script: str, arguments: Callable[[str], Sequence[str]], faces: list[str]
    ) -> None:
        """The step `script` for each face at once, with the face's arguments."""
        self.each(
            lambda face: (
                sys.executable,
                "-I",
                "-B",
                os.path.join(TOOLS, script),
                *arguments(face),
            ),
            faces,
        )


def faces(folder: str) -> list[str]:
    return sorted(glob.glob(os.path.join(folder, "*.ttf")))


def parts(recipe: Recipe) -> list[tuple[str, dict[str, Any]]]:
    """The recipe's base, Arabic base and borrowed fonts, each with its name in the record."""
    found = [(part, recipe[part]) for part in PARTS if part in recipe]
    return found + [("borrowed", borrowed) for borrowed in recipe.get("borrowed", [])]


@dataclass
class Inputs:
    """A recipe's checked inputs: the folders of its parts (the borrowed fonts' by their names)
    and its Office faces by style, each with its version and SHA-256."""

    folders: dict[str, str] = field(default_factory=dict)
    office: dict[str, tuple[str, str, str]] = field(default_factory=dict)


def checked(recipe: Recipe, root: str, office: str) -> Inputs:
    """The recipe's base files, Arabic base files, borrowed fonts and Office faces, after their
    checks."""
    found = Inputs()
    for part, entry in parts(recipe):
        folder = os.path.join(root, entry["folder"])
        for name, expected in entry["files"].items():
            digest = sha256(os.path.join(folder, name))
            if digest != expected:
                raise SystemExit(f"{recipe['font']}: {name} has SHA-256 {digest}, not {expected}")
        found.folders[entry["name"] if part == "borrowed" else part] = folder
    for style in STYLES:
        path = os.path.join(office, recipe["office_faces"][style])
        name: Any = TTFont(path, lazy=True)["name"]
        version = name.getDebugName(5) or ""
        if not version.removeprefix("Version ").startswith(recipe["office_version"]):
            raise SystemExit(
                f"{recipe['font']}: {path} has version {version!r}, not {recipe['office_version']}"
            )
        found.office[style] = (path, version, sha256(path))
    return found


@dataclass
class Font:
    """The build of one recipe's four faces in its folder of WORK."""

    recipe: Recipe
    inputs: Inputs
    root: str
    build: Build
    office: str
    office_of: dict[str, str]
    device: str
    measure: tuple[str, str] | None

    def folder(self, name: str) -> str:
        return os.path.join(self.root, name)

    def data(self, face: str, kind: str) -> str:
        return os.path.join(self.device, f"{style_of(face)}.{kind}.tsv")

    def office_has(self, tag: str) -> bool:
        """Whether every Office face of the recipe has the table `tag`."""
        return all(tag in TTFont(path, lazy=True) for path in self.office_of.values())


def prepared(
    path: str,
    recipe: Recipe,
    inputs: Inputs,
    work: str,
    epoch: int,
    measure: tuple[str, str] | None,
) -> Font:
    """The recipe's folder of WORK with links to its Office faces."""
    root = os.path.join(work, recipe["font"])
    office = os.path.join(root, "office")
    os.makedirs(office)
    office_of = {}
    for style, (face, _, _) in inputs.office.items():
        link = os.path.join(office, os.path.basename(face))
        os.symlink(os.path.realpath(face), link)
        office_of[style] = link
    build = Build(root, epoch, os.path.join(work, f"{recipe['font']}.log"))
    device = os.path.join(os.path.dirname(path), "device")
    return Font(recipe, inputs, root, build, office, office_of, device, measure)


def outlines(font: Font) -> str:
    """Steps 1 to 3: the faces with the base's outlines, the borrowed glyphs and the Arabic;
    returns the folder of the last."""
    base, build, recipe = font.inputs.folders["base"], font.build, font.recipe
    build.step(
        "open_draft.py",
        font.folder("1-open"),
        base,
        font.office,
        "--base",
        recipe["base"]["name"].lower(),
        "--draft",
        "1",
        "--as-office",
        "--fill",
        "--share",
    )
    build.step(
        "own_outlines.py",
        font.folder("2-outlines"),
        font.office,
        base,
        *faces(font.folder("1-open")),
    )
    last = font.folder("2-outlines")
    if recipe.get("borrowed"):
        last = borrowed(font, last)
    if "arabic" in recipe.get("scripts", []):
        bases = ",".join(
            os.path.join(font.inputs.folders["arabic"], recipe["arabic"][key])
            for key in ("regular", "bold")
        )
        out = font.folder("3-arabic")
        build.each_step(
            "arabic_observed.py", lambda face: (out, bases, font.office, "--why", face), faces(last)
        )
        last = out
    return last


def borrowed(font: Font, last: str) -> str:
    """Step 2b: the glyphs that the recipe's borrowed fonts give."""
    options: list[str] = []
    for entry in font.recipe["borrowed"]:
        factors = ",".join(str(entry["factors"][style]) for style in STYLES)
        pattern = os.path.join(font.inputs.folders[entry["name"]], entry["pattern"])
        options += ["--font", entry["name"], pattern, factors]
    out = font.folder("2b-borrowed")
    font.build.each_step(
        "borrowed_glyphs.py",
        lambda face: (out, font.office_of[style_of(face)], face, *options),
        faces(last),
    )
    return out


def coverage(font: Font, last: str) -> str:
    """Step 4's character coverage: the Office face's, less with `missing = "unmapped"` the
    characters that no base draws."""
    font.build.step("own_cmap.py", font.folder("4-cmap"), font.office, *faces(last))
    last = font.folder("4-cmap")
    if font.recipe.get("missing") == "unmapped":
        font.build.step("unmapped.py", font.folder("4b-unmapped"), font.office, *faces(last))
        last = font.folder("4b-unmapped")
    return last


def device_tables(font: Font, last: str) -> str | None:
    """Step 4's device data: the advance deltas, then `LTSH`, `hdmx` and `VDMX` where the Office
    faces have them; returns the folder of the last, or None after the last measurement."""
    last = deltas(font, last)
    if font.office_has("LTSH"):
        last = ltsh(font, last)
    if font.measure:
        if font.office_has("hdmx"):
            measure_hdmx(font, font.measure, last)
        return None
    if font.office_has("hdmx"):
        font.build.step(
            "own_hdmx.py",
            font.folder("7-hdmx"),
            font.device,
            font.office,
            "--office-widths",
            *faces(last),
        )
        last = font.folder("7-hdmx")
    if font.office_has("VDMX"):
        font.build.step(
            "own_vdmx.py",
            font.folder("8-vdmx"),
            "--office",
            font.office,
            "--office-heights",
            *faces(last),
        )
        last = font.folder("8-vdmx")
    return last


def deltas(font: Font, last: str) -> str:
    """The advance deltas of the recipe's device data, measured first with `measure`."""
    if font.measure:
        xtask, source = font.measure
        font.build.each_step(
            "advance_deltas.py",
            lambda face: ("measure", xtask, font.office, font.data(face, "deltas"), source, face),
            faces(last),
        )
    font.build.step(
        "advance_deltas.py", "apply", font.folder("5-deltas"), font.device, *faces(last)
    )
    return font.folder("5-deltas")


def ltsh(font: Font, last: str) -> str:
    """The hinted sizes of the recipe's device data, measured first with `measure`."""
    if font.measure:
        xtask, source = font.measure
        font.build.each_step(
            "own_ltsh.py",
            lambda face: ("measure", xtask, font.data(face, "ltsh"), source, face),
            faces(last),
        )
    font.build.step("own_ltsh.py", font.folder("6-ltsh"), font.device, *faces(last))
    return font.folder("6-ltsh")


def measure_hdmx(font: Font, measure: tuple[str, str], last: str) -> None:
    xtask, source = measure
    font.build.each_step(
        "own_hdmx.py",
        lambda face: (
            "measure",
            xtask,
            font.data(face, "hdmx"),
            source,
            font.office,
            face,
            "--office-widths",
        ),
        faces(last),
    )


def finished(font: Font, last: str) -> str:
    """Steps 4's values and names, 5 and 6; returns the folder of the last."""
    build = font.build
    out = font.folder("9-values")
    build.each_step("office_values.py", lambda face: (out, font.office, face), faces(last))
    build.step(
        "own_names.py", font.folder("10-names"), font.office, font.recipe["font"], *faces(out)
    )
    last = font.folder("10-names")
    for number in (11, 12):
        target = font.folder(f"{number}-overlap")
        build.each_step(
            "ink_overlap.py",
            lambda face, target=target: ("apply", target, font.office_of[style_of(face)], face),
            faces(last),
        )
        last = target
    for move, step, script in (
        ("hamza-up", "13-hamza", "hamza_move.py"),
        ("marks", "14-marks", "vowel_marks.py"),
    ):
        if move in font.recipe.get("moves", []):
            build.step(script, font.folder(step), font.office, *faces(last))
            last = font.folder(step)
    return last


def build_font(
    path: str,
    recipe: Recipe,
    inputs: Inputs,
    work: str,
    out: str,
    epoch: int,
    measure: tuple[str, str] | None,
) -> list[str]:
    """The four faces of one recipe, built in WORK/<font> and copied with their lists into OUT;
    with `measure` (the layout engine's command and its commit), the device data of the recipe
    measured again, and nothing built after it."""
    font = prepared(path, recipe, inputs, work, epoch, measure)
    last = device_tables(font, coverage(font, outlines(font)))
    if last is None:
        return []
    return written(font, finished(font, last), out)


def written(font: Font, last: str, out: str) -> list[str]:
    """Copies the faces of `last` and their lists into `out`; returns the files written."""
    found = []
    for face in faces(last):
        name = os.path.basename(face)
        shutil.copyfile(face, os.path.join(out, name))
        found.append(name)
        stem = name.removesuffix(".ttf")
        for kind, step, end in LISTS:
            for path in glob.glob(os.path.join(font.root, step, f"*-{style_of(face)}{end}")):
                if rows(path):
                    os.makedirs(os.path.join(out, kind), exist_ok=True)
                    shutil.copyfile(path, os.path.join(out, kind, stem + ".tsv"))
                    found.append(f"{kind}/{stem}.tsv")
    return found


def rows(path: str) -> bool:
    with open(path) as file:
        return any(line.strip() and not line.startswith("#") for line in file)


def quoted(text: object) -> str:
    return '"' + str(text).replace("\\", "\\\\").replace('"', '\\"') + '"'


def release(entry: dict[str, Any]) -> str:
    """A part's release and files as an inline table."""
    listed = ", ".join(
        f"{quoted(file)} = {quoted(digest)}" for file, digest in entry["files"].items()
    )
    return f"{{ release = {quoted(entry['release'])}, files = {{ {listed} }} }}"


def font_lines(path: str, recipe: Recipe, inputs: Inputs) -> list[str]:
    lines = [
        "[[fonts]]",
        f"font = {quoted(recipe['font'])}",
        f"recipe = {quoted(path)}",
        f"recipe_sha256 = {quoted(sha256(path))}",
    ]
    lines += [f"{part} = {release(recipe[part])}" for part in PARTS if part in recipe]
    if recipe.get("borrowed"):
        lines.append(
            "borrowed = [" + ", ".join(release(entry) for entry in recipe["borrowed"]) + "]"
        )
    faces_text = ", ".join(
        f"{style} = {{ file = {quoted(os.path.basename(face))}, version = {quoted(version)}, "
        f"sha256 = {quoted(digest)} }}"
        for style, (face, version, digest) in inputs.office.items()
    )
    return [*lines, "office = { " + faces_text + " }", ""]


def record(
    out: str,
    recipes: list[tuple[str, Recipe]],
    inputs: dict[str, Inputs],
    written: list[str],
    epoch: int,
    objects: str,
    command: str,
) -> None:
    pairs = (item.split("=", 1) for item in objects.split(","))
    lines = [
        "# The record of this draft: `python3 tools/fonts.py check --draft N` builds it again from",
        "# these inputs and fails when a file differs by one byte.",
        "",
        f"command = {quoted(command)}",
        "inputs = { "
        + ", ".join(f"{quoted(path)} = {quoted(value)}" for path, value in pairs)
        + " }",
        f"epoch = {epoch}",
        f"python = {quoted(platform.python_version())}",
        "packages = { "
        + ", ".join(
            f"{quoted(name)} = {quoted(importlib.metadata.version(name))}" for name in PACKAGES
        )
        + " }",
        "",
    ]
    for path, recipe in recipes:
        lines += font_lines(path, recipe, inputs[recipe["font"]])
    lines.append("[files]")
    lines += [
        f"{quoted(name)} = {quoted(sha256(os.path.join(out, name)))}" for name in sorted(written)
    ]
    with open(os.path.join(out, "BUILD.toml"), "w") as file:
        file.write("\n".join(lines) + "\n")
    with open(os.path.join(out, "SHA256SUMS"), "w") as file:
        for name in sorted(name for name in written if name.endswith(".ttf")):
            file.write(f"{sha256(os.path.join(out, name))}  {name}\n")


def main(argv: Sequence[str] | None = None) -> None:
    arguments, measure = list(sys.argv[1:] if argv is None else argv), None
    if "--measure" in arguments:
        at = arguments.index("--measure")
        measure = (arguments[at + 1], arguments[at + 2])
        del arguments[at : at + 3]
    if len(arguments) < 7:
        sys.exit(__doc__)
    out, work, office, epoch, objects, command = arguments[:6]
    recipes = []
    for path in arguments[6:]:
        with open(path, "rb") as file:
            recipes.append((path, tomllib.load(file)))
    inputs = {recipe["font"]: checked(recipe, os.getcwd(), office) for _, recipe in recipes}
    os.makedirs(out, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    written_files = []
    with concurrent.futures.ThreadPoolExecutor(len(recipes)) as pool:
        built = pool.map(
            lambda item: build_font(*item, inputs[item[1]["font"]], work, out, int(epoch), measure),
            recipes,
        )
        for (_, recipe), files in zip(recipes, built, strict=True):
            written_files += files
            print(f"{recipe['font']}: {'measured' if measure else 'built'}", flush=True)
    if measure:
        return
    record(out, recipes, inputs, written_files, int(epoch), objects, command)
    print(f"{out}: {len(written_files)} files and BUILD.toml", flush=True)


if __name__ == "__main__":
    main()

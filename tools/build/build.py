"""build.py [--measure XTASK SOURCE] [--cache DIR] OUT WORK OFFICE EPOCH INPUTS COMMAND RECIPE...:
builds the open fonts of the recipes into the draft folder OUT, the steps of `tools/fonts.py
build`, which calls it.

For each recipe (fonts/<font>/recipe.toml) it checks the SHA-256 of each file of the base, the
Arabic base, the borrowed fonts and the fonts of added characters and the version of each Office
face (the files of the recipe's `office_faces` in OFFICE, the target's font folder, each a file or
a face of a collection as `FILE#N`; `office_version` is one version or a table of one per style),
and runs the
same ordered steps on its faces, each step's output in its own folder of WORK: four faces, or the
recipe's `styles` when the Office font has fewer, such as Aptos Display without a Bold Italic;
the recipes build at the same time:

0. with `styles` in the recipe's base (the file of each style), `base_faces.py`: the base's
   faces as TrueType faces of 2048 units per em named BASE-STYLE.ttf, which the next steps read,
   with `squeeze` in the base squeezed across by that one factor (the exception of `AGENTS.md`)
   but for the glyphs of the characters that the base's `unsqueezed` lists for the face's style;
   with `slant` (degrees) and `slanted` (each italic style's upright style) in the base too, for a
   base without the Office font's italic styles, those styles as the upright faces slanted;
1. `open_draft.py --as-office --fill --share`: the base without its hinting, with the Office
   face's advances, kerning and face values and an empty glyph for each character that the base
   lacks;
2. `own_outlines.py`: each glyph with its base's outline, moved sideways to the Office left side
   bearing; with `composed` in the recipe (a list of characters), `letter_parts.py`: each of those
   characters that the base lacks drawn from the base's own letters that its compatibility
   decomposition names, such as U+FB00 from f and f, side by side at their advances with each
   joint closed by one amount to the Office advance; with `[[borrowed]]` fonts in the recipe,
   `borrowed_glyphs.py`: each glyph that is
   still empty where the Office glyph has an outline drawn from the first borrowed font that has
   the character, at the font's factor for the style (a font whose factor for a style is "none",
   since it has no face of that style, gives that style nothing; a font with `characters` gives
   those characters only); a borrowed font with `styles`
   (the file of each upright style) and `slanted` (each italic style's upright style), which lacks
   the italic styles of the Office font, gets its faces from `base_faces.py` first, the italic ones
   as the upright faces slanted by the font's one slant: its base's `slant`, or for a font whose
   base has italic faces the recipe's own `slant`; a borrowed font with a `slant` of its own, for
   letters that the Office font draws slanted in its upright faces too, takes that angle, and its
   `slanted` may name an upright style as its own upright style, which slants that face too; an
   entry's `replaces` characters take its glyphs where the base draws them too, and its
   `centered` characters are centered on the Office glyph's ink, across and up or down; an entry
   without `factors` (a font that only `[math]` names in `nary`) gives none here;
3. with "arabic" in the recipe's scripts, `arabic_observed.py`: the Arabic of the recipe's Arabic
   base at the Office face's places, raised by one amount per face, one face at a time; then, with
   `[[borrowed]]` fonts that have `after_arabic = true`, `borrowed_glyphs.py` again with only
   those fonts: the Arabic characters that the Arabic base draws without ink, such as signs that
   it maps to empty glyphs, which the Arabic step gives empty glyphs of its own with the Office
   face's shaping, take the borrowed outline there (such fonts give nothing in step 2);
4. `own_cmap.py` and `unmapped.py`, which leaves unmapped every character whose glyph stays empty
   where the Office glyph has an outline, so that a program draws it with another font rather
   than with an empty glyph; then
   `advance_deltas.py apply`, `own_ltsh.py`, `own_hdmx.py`, `own_vdmx.py` and `office_values.py`:
   the Office face's character coverage, device widths and heights and values; the `LTSH`, `hdmx`
   and `VDMX` steps run only when every Office face of the recipe has that table, so that a draft
   has a device table only where its Office font has one; for an Office font without `GPOS`,
   such as Arial Narrow, `plain_values.py` takes the place of `office_values.py`; with
   `joins = "office"` in the recipe, `mark_joins.py` before them: the Office face's joins of
   letters and marks in the `GSUB` that a base keeps of its own;
5. `ink_overlap.py apply`, twice: each glyph outside Arabic moved sideways to its best overlap with
   the Office glyph; with `places = "base"` in the recipe, then `base_places.py`: each glyph whose
   advance is its base glyph's back at the base glyph's place, for a base of another design than
   the Office font's, whose ink the moves toward the Office ink would take out of its advance; with
   `places = "closer"`, only each such glyph whose ink covers the Office glyph's better there;
   with `composed` in the recipe, then `letter_parts.py --again`: each glyph that step 2 composed
   drawn again in the same way from its letters at their places after these moves, so that it
   looks like its letters typed in a row; with `fit = true` in the recipe, then `room_fit.py`:
   each glyph that a borrowed font or the base's own letters drew, moved sideways into its room,
   its advance widened to the Office glyph's ink, and when its ink is wider than its room,
   squeezed across to its width first;
6. with "hamza-up" in the recipe's moves, `hamza_move.py`; with "marks", `vowel_marks.py`;
   with `[[added]]` fonts in the recipe, `added_glyphs.py`: the characters of each that the
   Office face lacks, each a new glyph with the font's outline and advance, not scaled (the font
   has the faces' units per em), after the device steps, so that their measured data stay valid;
   with `[math]` in the recipe, `math_table.py`: the Office face's `MATH` table as dimensions, its
   variants and parts that the base lacks from the borrowed font that `[math]` names (and the two
   glyphs that a layout draws of each of its n-ary `operators` from its `nary` fonts, each at a
   factor of its own within its stroke limit `weight`), and its script forms,
   flattened accents and dotless forms in a `GSUB`, after the device steps too;
7. `own_names.py`: the font's own names, last, so that a change of names runs no other step again.

The device widths of step 4 come from the recipe's folder `device`, which holds for each face the
advance deltas, the hinted sizes and the widths that a layout engine gave the draft, as data with
the SHA-256 of the face that it measured, so that a build needs no layout engine. With
--measure, the build runs the engine XTASK (whose commit SOURCE names) before each of those steps,
writes its results into `device` and stops after the last of them.

With --cache, each step but the measurements goes through a `StepCache` in DIR, which keeps each
step's output folder and log under the hash of everything that the step reads, and a step whose
inputs did not change takes them from there instead of running; the steps that keep caches of their
own find DIR in the environment variable COMPATIFONT_CACHE. The cache holds values measured from
the Office faces: it stays on the machine and is never committed. A build with the cache gives the
same bytes as one without it.

The steps see a folder of WORK that holds only the recipe's Office faces. Every step runs with
PYTHONHASHSEED=0 and SOURCE_DATE_EPOCH=EPOCH, so that the same inputs give the same bytes. OUT
gets the faces, SHA256SUMS, `outlines/` (what each Arabic glyph is drawn from), `borrowed/` (what
each borrowed glyph is drawn from), `added/` (what each added glyph is drawn from), `hamza/` and
`marks/` (the glyphs that the moves moved, for faces with one), and BUILD.toml, the record: the
command COMMAND, the Git object of each input (INPUTS, PATH=HASH,...: the tree of each folder and
the blob of each file that the build reads from the repository, which a squash or a rebase keeps),
EPOCH, the Python and package versions, each recipe with its SHA-256, its base, Arabic base,
borrowed fonts' and added characters' fonts' files, each Office face by file, version and
SHA-256, and each file of OUT with its SHA-256. The record names the Office
faces only; nothing of them goes into OUT but the values that the steps copy into the faces.

`uv run -q --no-project --python 3.14.7 --with-requirements tools/requirements.txt python3 -I -B
tools/build/build.py ...`
"""

import ast
import concurrent.futures
import glob
import hashlib
import importlib.metadata
import os
import platform
import shutil
import subprocess
import sys
import threading
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bucket
from extrapolate import Extrapolation
from face_file import face_spec

TOOLS = os.path.dirname(os.path.abspath(__file__))
UPEM = 2048
BITMAP_TABLES = ("EBDT", "EBLC", "EBSC", "CBDT", "CBLC")
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
PACKAGES = ("fonttools", "uharfbuzz", "freetype-py", "numpy", "pillow", "skia-pathops")
LISTS = (
    ("outlines", "3-arabic", ".ttf.outlines.tsv"),
    ("composed", "12c-composed", ".ttf.composed.tsv"),
    ("borrowed", "2b-borrowed", ".ttf.borrowed.tsv"),
    ("borrowed", "3b-borrowed", ".ttf.borrowed.tsv"),
    ("thai", "2c-thai", ".ttf.thai.tsv"),
    ("bars", "2d-bars", ".ttf.bars.tsv"),
    ("barred-i", "2e-barred-i", ".ttf.barred-i.tsv"),
    ("hamza", "13-hamza", ".ttf.hamza.tsv"),
    ("fitted", "12d-fit", ".ttf.fitted.tsv"),
    ("marks", "14-marks", ".ttf.marks.tsv"),
    ("added", "14b-added", ".ttf.added.tsv"),
    ("added", "1-merged", ".ttf.added.tsv"),
    ("math", "14c-math", ".ttf.math.tsv"),
    ("copies", "14c-math", ".ttf.copies.tsv"),
    ("assembled", "14c-math", ".ttf.assembled.tsv"),
    ("math-gaps", "14c-math", ".ttf.math-gaps.tsv"),
)
# The parts of a recipe whose files the build checks and records, with one table each or a list.
PARTS = ("base", "arabic")
LISTED = ("borrowed", "added", "merged")
# The variable that names the cache folder to the steps that keep caches of their own.
CACHE_VARIABLE = "COMPATIFONT_CACHE"
Recipe = dict[str, Any]
# The command of a step for one face.
Command = Callable[[str], Sequence[str]]


def normalize_office_upem(face: Any) -> bool:  # noqa: ANN401 - a fontTools face
    """Scales `face` to 2048 units per em when its em square differs (e.g. 256 or 1024 in legacy
    Windows CJK fonts), dropping embedded bitmap strikes first; returns whether it changed."""
    if face["head"].unitsPerEm == UPEM:
        return False
    for tag in BITMAP_TABLES:
        if tag in face:
            del face[tag]
    scale_upem(face, UPEM)
    return True


def office_file(spec: str, folder: str) -> str:
    """The Office face `spec` in `folder`, where the steps read it: a link to its file when it is
    already a single 2048-upem face, else a standalone 2048-upem copy in `folder`."""
    path, number = face_spec(spec)
    stem = os.path.splitext(os.path.basename(path))[0]
    probe: Any = TTFont(path, fontNumber=max(number, 0), lazy=True)
    needs_scale = probe["head"].unitsPerEm != UPEM
    if number < 0 and not needs_scale:
        link = os.path.join(folder, os.path.basename(path))
        os.symlink(os.path.realpath(path), link)
        return link
    single = os.path.join(folder, f"{stem}.ttf" if number >= 0 else os.path.basename(path))
    if number >= 0 and os.path.exists(single):
        single = os.path.join(folder, f"{stem}-{number}.ttf")
    face: Any = TTFont(path, fontNumber=max(number, 0), recalcBBoxes=False, recalcTimestamp=False)
    if normalize_office_upem(face):
        face.save(single)
    else:
        face.save(single, reorderTables=False)
    return single


def office_version(recipe: dict[str, Any], style: str) -> str:
    """The Office version that the recipe names for `style`: its `office_version`, one version for
    every style or a table of one per style."""
    version = recipe["office_version"]
    return version[style] if isinstance(version, dict) else version


def sha256(path: str) -> str:
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


def style_of(path: str) -> str:
    """The style of a face's file, from the end of its name."""
    stem = os.path.basename(path).removesuffix(".ttf")
    return next(
        style for style in ("BoldItalic", "Bold", "Italic", "Regular") if stem.endswith("-" + style)
    )


def code_files(script: str) -> list[str]:
    """The script and every file of the build's folder that it reaches: the modules that it
    imports, theirs in turn, and the data files that their text names."""
    found, waiting = [], [script]
    while waiting:
        path = waiting.pop()
        if path in found:
            continue
        found.append(path)
        with open(path) as file:
            tree = ast.parse(file.read())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                if os.path.isfile(os.path.join(TOOLS, node.value)):
                    waiting.append(os.path.join(TOOLS, node.value))
            waiting += [
                os.path.join(TOOLS, f"{name}.py")
                for name in names
                if os.path.isfile(os.path.join(TOOLS, f"{name}.py"))
            ]
    return sorted(found)


class StepCache:
    """The outputs of earlier runs of the build's steps under `root`, each kept under a key made
    of everything that the step reads: its code (`code_files`), each file and folder that its
    arguments name by content, the folders of WORK that it writes by name, the rest of its
    arguments, the Python and package versions and the build's time. A step whose key is kept is
    not run: its output folder and its log come from the cache. The cache holds values measured
    from the Office faces and stays on the machine that made it."""

    def __init__(self, root: str, epoch: int) -> None:
        self.root, self.contents = root, {}
        versions = [platform.python_version(), str(epoch)]
        versions += [f"{name}={importlib.metadata.version(name)}" for name in PACKAGES]
        self.identity = "\n".join(versions)

    def content(self, path: str) -> str:
        """The SHA-256 of a file's bytes, or of a folder's file names and their contents, links
        followed."""
        path = os.path.realpath(path)
        if os.path.isfile(path):
            stat = os.stat(path)
            known = (path, stat.st_size, stat.st_mtime_ns)
            if known not in self.contents:
                self.contents[known] = sha256(path)
            return self.contents[known]
        listed = []
        for parent, folders, names in os.walk(path, followlinks=True):
            folders[:] = sorted(folder for folder in folders if folder != "__pycache__")
            for name in sorted(names):
                child = os.path.join(parent, name)
                listed.append(f"{os.path.relpath(child, path)}\t{self.content(child)}")
        return hashlib.sha256("\n".join(listed).encode()).hexdigest()

    def part(self, argument: str, work: str) -> str:
        """What the key takes of one argument of a step that runs in the folder `work`."""
        if argument == sys.executable:
            return "python"
        if argument.endswith(".py") and os.path.dirname(argument) == TOOLS:
            code = "".join(
                f"{os.path.basename(path)}:{self.content(path)}" for path in code_files(argument)
            )
            return f"script {os.path.basename(argument)} {code}"
        if argument.startswith(work + os.sep):
            name = os.path.relpath(argument, work)
            if os.path.exists(argument):
                return f"work {name} {self.content(argument)}"
            return f"out {name}"
        found = []
        for piece in argument.split(","):
            if os.path.exists(piece):
                found.append(f"{os.path.basename(piece)} {self.content(piece)}")
            elif piece and os.path.isdir(os.path.dirname(piece)):
                found.append(f"{os.path.basename(piece)} in {self.content(os.path.dirname(piece))}")
            else:
                found.append(piece)
        return "text " + ",".join(found)

    def key(self, commands: Sequence[Sequence[str]], work: str) -> str:
        digest = hashlib.sha256(self.identity.encode())
        for command in commands:
            digest.update(b"\x01")
            for argument in command:
                digest.update(self.part(argument, work).encode() + b"\x00")
        return digest.hexdigest()

    def entry(self, key: str) -> str:
        return os.path.join(self.root, "steps", key[:2], key)

    def restore(self, key: str, out: str) -> str | None:
        """The kept log of the step `key` after its output folder is copied to `out`, or None when
        the cache does not keep it."""
        entry = self.entry(key)
        if not os.path.isfile(os.path.join(entry, "log")):
            return None
        shutil.copytree(os.path.join(entry, "out"), out, symlinks=True)
        with open(os.path.join(entry, "log")) as file:
            return file.read()

    def store(self, key: str, out: str, log: str) -> None:
        """Keeps the output folder `out` and the log of the step `key`."""
        entry = self.entry(key)
        if os.path.exists(entry):
            return
        os.makedirs(os.path.dirname(entry), exist_ok=True)
        waiting = f"{entry}.{os.getpid()}.{threading.get_ident()}"
        shutil.copytree(out, os.path.join(waiting, "out"), symlinks=True)
        with open(os.path.join(waiting, "log"), "w") as file:
            file.write(log)
        try:
            os.rename(waiting, entry)
        except OSError:
            shutil.rmtree(waiting)


class Build:
    def __init__(self, work: str, epoch: int, log: str, cache: StepCache | None = None) -> None:
        self.work, self.log, self.cache = work, log, cache
        self.environment = dict(
            os.environ,
            PYTHONHASHSEED="0",
            SOURCE_DATE_EPOCH=str(epoch),
            TMPDIR=os.path.join(work, "tmp"),
        )
        if cache is not None:
            self.environment[CACHE_VARIABLE] = cache.root
        else:
            self.environment.pop(CACHE_VARIABLE, None)
        os.makedirs(self.environment["TMPDIR"], exist_ok=True)

    def run(self, *command: str, log: str | None = None) -> None:
        log = log or self.log
        with open(log, "a") as file:
            file.write("$ " + " ".join(command) + "\n")
            file.flush()
            done = subprocess.run(command, stdout=file, stderr=file, env=self.environment)
        if done.returncode != 0:
            raise SystemExit(f"step failed ({done.returncode}): {' '.join(command)}; see {log}")

    def cached(self, out: str, commands: list[Sequence[str]], at_once: int | None) -> None:
        """Runs `commands`, `at_once` at a time (by default all at once), which write the folder
        `out`; with a cache, takes `out` and the log from it when it keeps their key, and keeps
        them after a run."""
        if self.cache is None:
            with concurrent.futures.ThreadPoolExecutor(at_once or len(commands)) as pool:
                list(pool.map(lambda command: self.run(*command), commands))
            return
        key = self.cache.key(commands, self.work)
        kept = self.cache.restore(key, out)
        if kept is not None:
            with open(self.log, "a") as file:
                file.write(f"# from the step cache, {key}:\n{kept}")
            return
        logs = [
            os.path.join(self.environment["TMPDIR"], f"{key}.{n}.log") for n in range(len(commands))
        ]
        with concurrent.futures.ThreadPoolExecutor(at_once or len(commands)) as pool:
            list(
                pool.map(
                    lambda pair: self.run(*pair[0], log=pair[1]), zip(commands, logs, strict=True)
                )
            )
        text = ""
        for path in logs:
            with open(path) as file:
                text += file.read()
            os.remove(path)
        with open(self.log, "a") as file:
            file.write(text)
        self.cache.store(key, out, text)

    def step(self, script: str, *arguments: str, out: str | None = None) -> None:
        """The step `script` with `arguments`; with `out`, the folder that it writes, through the
        cache."""
        command = (sys.executable, "-I", "-B", os.path.join(TOOLS, script), *arguments)
        if out is None:
            self.run(*command)
        else:
            self.cached(out, [command], None)

    def each(self, command: Command, faces: list[str], at_once: int | None = None) -> None:
        """`command(face)` for each face, `at_once` faces at a time (by default all at once)."""
        with concurrent.futures.ThreadPoolExecutor(at_once or len(faces)) as pool:
            list(pool.map(lambda face: self.run(*command(face)), faces))

    def each_step(
        self,
        script: str,
        arguments: Callable[[str], Sequence[str]],
        faces: list[str],
        at_once: int | None = None,
        out: str | None = None,
    ) -> None:
        """The step `script` for each face, with the face's arguments, `at_once` faces at a time
        (by default all at once); with `out`, the folder that they write, through the cache."""

        def command(face: str) -> Sequence[str]:
            return (sys.executable, "-I", "-B", os.path.join(TOOLS, script), *arguments(face))

        if out is None:
            self.each(command, faces, at_once)
        else:
            self.cached(out, [command(face) for face in faces], at_once)


def faces(folder: str) -> list[str]:
    return sorted(glob.glob(os.path.join(folder, "*.ttf")))


def parts(recipe: Recipe) -> list[tuple[str, dict[str, Any]]]:
    """The recipe's base, Arabic base, borrowed fonts and fonts of added characters, each with
    its name in the record."""
    found = [(part, recipe[part]) for part in PARTS if part in recipe]
    for listed in LISTED:
        found += [(listed, entry) for entry in recipe.get(listed, [])]
    return found


@dataclass
class Inputs:
    """A recipe's checked inputs: the folders of its parts (the borrowed fonts' by their names)
    and its Office faces by style, each with its version and SHA-256."""

    folders: dict[str, str] = field(default_factory=dict)
    office: dict[str, tuple[str, str, str]] = field(default_factory=dict)


def merging(recipe: Recipe) -> bool:
    """Whether the recipe is of kind "merge": a font that stands in for other fonts by a map of
    their characters, built from open fonts alone, with no Office face."""
    return recipe.get("kind") == "merge"


def checked(recipe: Recipe, root: str, office: str) -> Inputs:
    """The recipe's base files, Arabic base files, borrowed fonts and Office faces, after their
    checks."""
    found = Inputs()
    for part, entry in parts(recipe):
        folder = bucket.ensure_folder(root, entry)
        for name, expected in entry["files"].items():
            digest = sha256(os.path.join(folder, name))
            if digest != expected:
                raise SystemExit(f"{recipe['font']}: {name} has SHA-256 {digest}, not {expected}")
        found.folders[entry["name"] if part in LISTED else part] = folder
    for style in () if merging(recipe) else recipe.get("styles", STYLES):
        path = os.path.join(office, recipe["office_faces"][style])
        file, number = face_spec(path)
        name: Any = TTFont(file, lazy=True, fontNumber=number)["name"]
        version = name.getDebugName(5) or ""
        expected = office_version(recipe, style)
        if not version.removeprefix("Version ").startswith(expected):
            raise SystemExit(f"{recipe['font']}: {path} has version {version!r}, not {expected}")
        found.office[style] = (path, version, sha256(file))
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
    cache: StepCache | None = None,
) -> Font:
    """The recipe's folder of WORK with links to its Office faces."""
    root = os.path.join(work, recipe["font"])
    office = os.path.join(root, "office")
    os.makedirs(office)
    office_of = {}
    for style, (face, _, _) in inputs.office.items():
        office_of[style] = office_file(face, office)
    build = Build(root, epoch, os.path.join(work, f"{recipe['font']}.log"), cache)
    device = os.path.join(os.path.dirname(path), "device")
    return Font(recipe, inputs, root, build, office, office_of, device, measure)


def base_faces(font: Font) -> str:
    """The folder of the base's faces that the steps read: step 0's with `styles` in the recipe's
    base, else the base's own."""
    if "styles" in font.recipe["base"]:
        return font.folder("0-base")
    return font.inputs.folders["base"]


def slanted(base: dict[str, Any]) -> list[str]:
    """The options of `base_faces.py` for the base's slanted styles: none without `slant`."""
    if "slant" not in base:
        return []
    pairs = [f"{style}={upright}" for style, upright in base["slanted"].items()]
    return ["--slant", str(base["slant"]), *pairs]


def axis_options(entry: dict[str, Any]) -> list[str]:
    """The `--axes STYLE=TAG:VAL,...` options of `base_faces.py` for an entry's `axes`."""
    found: list[str] = []
    for style, coords in entry.get("axes", {}).items():
        spec = ",".join(f"{tag}:{value}" for tag, value in sorted(coords.items()))
        found += ["--axes", f"{style}={spec}"]
    return found


def extrapolate_options(recipe: Recipe, office_folder: str) -> list[str]:
    """The `--extrapolate` (and optional `--advances`) options for a recipe's `extrapolate`."""
    found: list[str] = []
    office_faces = recipe.get("office_faces", {})
    for style, table in recipe["base"].get("extrapolate", {}).items():
        spec = Extrapolation.from_table(table)
        found += ["--extrapolate", f"{style}={spec.format_spec()}"]
        if spec.advance_fit and style in office_faces:
            found += ["--advances", f"{style}={os.path.join(office_folder, office_faces[style])}"]
    return found


def _check_style_keys(recipe: Recipe, base: dict[str, Any], key: str) -> None:
    """Exits if `base[key]` names a style not present in `base['styles']`."""
    if set(base.get(key, {})) - set(base.get("styles", {})):
        raise SystemExit(f"{recipe['font']}: `{key}` names a style that the base lacks")


def validate_base_options(recipe: Recipe) -> None:
    """Checks that base options requiring `styles` or `squeeze` are consistent."""
    base = recipe["base"]
    if "squeeze" in base and "styles" not in base:
        raise SystemExit(f"{recipe['font']}: a squeeze of the base needs the base's styles")
    for key in ("slant", "axes", "extrapolate"):
        if key in base and "styles" not in base:
            raise SystemExit(f"{recipe['font']}: a base with `{key}` needs `styles`")
    if "unsqueezed" in base and "squeeze" not in base:
        raise SystemExit(f"{recipe['font']}: characters kept unsqueezed need a squeeze")
    for key in ("unsqueezed", "axes", "extrapolate"):
        _check_style_keys(recipe, base, key)
    overlap = set(base.get("axes", {})) & set(base.get("extrapolate", {}))
    if overlap:
        raise SystemExit(
            f"{recipe['font']}: `axes` and `extrapolate` overlap on {', '.join(sorted(overlap))}"
        )


def outlines(font: Font) -> str:
    """Steps 1 to 3: the faces with the base's outlines, the borrowed glyphs and the Arabic;
    returns the folder of the last."""
    build, recipe = font.build, font.recipe
    validate_base_options(recipe)
    if "styles" in recipe["base"]:
        styles = [f"{style}={name}" for style, name in recipe["base"]["styles"].items()]
        name = recipe["base"]["name"].replace(" ", "")
        squeeze = recipe["base"].get("squeeze")
        kept = recipe["base"].get("unsqueezed", {})
        build.step(
            "base_faces.py",
            font.folder("0-base"),
            font.inputs.folders["base"],
            name,
            *(() if squeeze is None else ("--squeeze", str(squeeze))),
            *(
                option
                for style, codes in kept.items()
                for option in ("--unsqueezed", f"{style}={','.join(codes)}")
            ),
            *axis_options(recipe["base"]),
            *extrapolate_options(recipe, font.office),
            *styles,
            *slanted(recipe["base"]),
            out=font.folder("0-base"),
        )
    base = base_faces(font)
    build.step(
        "open_draft.py",
        font.folder("1-open"),
        base,
        font.office,
        "--base",
        recipe["base"].get("open_draft", recipe["base"]["name"].lower().replace(" ", "-")),
        "--draft",
        "1",
        "--as-office",
        "--fill",
        "--share",
        *(("--prune",) if recipe["base"].get("prune") else ()),
        out=font.folder("1-open"),
    )
    build.step(
        "own_outlines.py",
        font.folder("2-outlines"),
        font.office,
        base,
        *faces(font.folder("1-open")),
        out=font.folder("2-outlines"),
    )
    last = composed(font, font.folder("2-outlines"))
    if recipe.get("borrowed"):
        last = borrowed(font, last)
    if recipe.get("bars"):
        out = font.folder("2d-bars")
        codes = ",".join(recipe["bars"])
        build.each_step(
            "rule_bars.py",
            lambda face: (out, font.office_of[style_of(face)], face, "--characters", codes),
            faces(last),
            out=out,
        )
        last = out
    if recipe.get("barred_i"):
        out = font.folder("2e-barred-i")
        codes = ",".join(recipe["barred_i"])
        build.each_step(
            "barred_i.py",
            lambda face: (out, font.office_of[style_of(face)], face, "--characters", codes),
            faces(last),
            out=out,
        )
        last = out
    if "thai" in recipe.get("scripts", []):
        last = thai(font, last)
    if "arabic" in recipe.get("scripts", []):
        last = arabic(font, last)
    elif after_arabic(recipe):
        raise SystemExit(f'{recipe["font"]}: `after_arabic` needs "arabic" in the scripts')
    return last


def composed(font: Font, last: str) -> str:
    """Step 2's characters of the recipe's `composed`, each drawn from the base's own letters
    that its compatibility decomposition names; returns the folder, `last` without them."""
    if not font.recipe.get("composed"):
        return last
    out = font.folder("2-composed")
    codes = ",".join(font.recipe["composed"])
    font.build.each_step(
        "letter_parts.py", lambda face: (out, face, "--characters", codes), faces(last), out=out
    )
    return out


def after_arabic(recipe: Recipe) -> list[dict[str, Any]]:
    """The recipe's borrowed fonts that give their glyphs after the Arabic step."""
    return [entry for entry in recipe.get("borrowed", []) if entry.get("after_arabic")]


def arabic(font: Font, last: str) -> str:
    """Step 3: the Arabic of the recipe's Arabic base at the Office face's places, then the
    glyphs of the borrowed fonts with `after_arabic`; returns the folder of the last."""
    recipe = font.recipe
    bases = ",".join(
        os.path.join(font.inputs.folders["arabic"], recipe["arabic"][key])
        for key in ("regular", "bold")
    )
    out = font.folder("3-arabic")
    # One face at a time: observing the Office face's Arabic takes more than 11 GB for one
    # face of Calibri, so two at once outgrow a job's memory on a shared machine.
    marks = ("--marks", recipe["arabic"].get("marks", "measured"))
    font.build.each_step(
        "arabic_observed.py",
        lambda face: (out, bases, font.office, "--why", *marks, face),
        faces(last),
        at_once=1,
        out=out,
    )
    if after_arabic(recipe):
        return borrowed(font, out, later=True)
    return out


def font_slant(recipe: Recipe) -> float:
    """The font's one slant in degrees, of the italic faces that the build slants: the base's
    `slant`, or for a base with italic faces the recipe's own; fails when it has none or both."""
    found = [value for value in (recipe["base"].get("slant"), recipe.get("slant")) if value]
    if len(found) != 1:
        raise SystemExit(f"{recipe['font']}: a slanted borrowed font needs one `slant`")
    return float(found[0])


def needs_borrowed_step(entry: dict[str, Any]) -> bool:
    """Whether a borrowed font entry runs `base_faces.py` in step 2a."""
    return (
        "slanted" in entry
        or "axes" in entry
        or bool(entry.get("wdth_fit"))
        or ("styles" in entry and "pattern" not in entry)
    )


def borrowed_pattern(font: Font, entry: dict[str, Any]) -> str:
    """The file of a borrowed font's faces with `{}` for the style: the font's own, or for a font
    prepared in step 2a the faces that `slanted_borrowed` writes."""
    if needs_borrowed_step(entry):
        family = entry["name"].replace(" ", "")
        return os.path.join(font.folder(f"2a-{family}"), f"{family}-{{}}.ttf")
    return os.path.join(font.inputs.folders[entry["name"]], entry["pattern"])


def _style_bound(entry: dict[str, Any], key: str, style: str) -> str:
    """Optional scalar or per-style numeric bound for `wdth_fit`, formatted or empty."""
    raw = entry.get(key)
    value = raw.get(style) if isinstance(raw, dict) else raw
    return "" if value is None else f"{float(value):g}"


def wdth_fit_options(font: Font, entry: dict[str, Any]) -> list[str]:
    """The `--wdth-fit STYLE[:WDTH_MAX[:WGHT_MIN[:lig]]],FACTOR,OFFICE_PATH` options."""
    if not entry.get("wdth_fit"):
        return []
    found: list[str] = []
    fit_ligs = bool(entry.get("wdth_fit_ligatures"))
    for style in entry["styles"]:
        factor = entry.get("factors", {}).get(style)
        if factor is None or factor == "none" or style not in font.office_of:
            continue
        wmax = _style_bound(entry, "wdth_max", style)
        gmin = _style_bound(entry, "wght_min", style)
        if fit_ligs:
            tag = f"{style}:{wmax}:{gmin}:lig"
        elif gmin:
            tag = f"{style}:{wmax}:{gmin}"
        elif wmax:
            tag = f"{style}:{wmax}"
        else:
            tag = style
        found += ["--wdth-fit", f"{tag},{factor},{font.office_of[style]}"]
    return found


def slanted_borrowed(font: Font, entry: dict[str, Any]) -> None:
    """Step 2a for a borrowed font that needs `base_faces.py`: instantiating variable axes,
    2-axis constant-stroke width fitting, converting/scaling styles, and optionally slanting italic
    styles."""
    family = entry["name"].replace(" ", "")
    out = font.folder(f"2a-{family}")
    slant_args: list[str] = []
    if "slanted" in entry:
        pairs = [f"{style}={upright}" for style, upright in entry["slanted"].items()]
        angle = str(entry["slant"] if "slant" in entry else font_slant(font.recipe))
        slant_args = ["--slant", angle, *pairs]
    font.build.step(
        "base_faces.py",
        out,
        font.inputs.folders[entry["name"]],
        family,
        *axis_options(entry),
        *wdth_fit_options(font, entry),
        *(f"{style}={name}" for style, name in entry["styles"].items()),
        *slant_args,
        out=out,
    )


def borrowed(font: Font, last: str, later: bool = False) -> str:
    """Step 2b: the glyphs that the recipe's borrowed fonts give, each of an entry with
    `characters` only those, those of the characters that an entry `replaces`, and its
    `centered` characters centered on the Office glyph's ink, across and up or down. An entry
    without `factors`, a font that only gives n-ary glyphs, gives no glyph here. With `later`,
    step 3b: the same for the entries with `after_arabic` only, which step 2b leaves out."""
    options: list[str] = []
    for entry in font.recipe["borrowed"]:
        if "factors" not in entry or bool(entry.get("after_arabic")) != later:
            continue
        if needs_borrowed_step(entry):
            slanted_borrowed(font, entry)
        factors = ",".join(str(entry["factors"].get(style, "-")) for style in STYLES)
        options += ["--font", entry["name"], borrowed_pattern(font, entry), factors]
        if entry.get("replaces"):
            options += ["--replace", entry["name"], ",".join(entry["replaces"])]
        if entry.get("characters"):
            options += ["--only", entry["name"], ",".join(entry["characters"])]
        if entry.get("centered"):
            options += ["--center", entry["name"], ",".join(entry["centered"])]
        if entry.get("rise"):
            options += ["--rise", entry["name"], str(entry["rise"])]
    out = font.folder("3b-borrowed" if later else "2b-borrowed")
    font.build.each_step(
        "borrowed_glyphs.py",
        lambda face: (out, font.office_of[style_of(face)], face, *options),
        faces(last),
        out=out,
    )
    return out


def thai(font: Font, last: str) -> str:
    """Step 2c: Thai contextual forms and alternate glyphs from the borrowed font that `[thai]`
    names, at that font's factor for each style."""
    name = font.recipe["thai"]["font"]
    entry = next(e for e in font.recipe["borrowed"] if e["name"] == name)
    factors = ",".join(str(entry["factors"].get(style, "-")) for style in STYLES)
    pattern = borrowed_pattern(font, entry)
    out = font.folder("2c-thai")
    font.build.each_step(
        "thai_forms.py",
        lambda face: (
            out,
            font.office_of[style_of(face)],
            face,
            "--font",
            name,
            pattern,
            factors,
        ),
        faces(last),
        out=out,
    )
    return out


def coverage(font: Font, last: str) -> str:
    """Step 4's character coverage: the Office face's, less the characters that no base draws."""
    cmap = font.folder("4-cmap")
    font.build.step("own_cmap.py", cmap, font.office, *faces(last), out=cmap)
    unmapped = font.folder("4b-unmapped")
    font.build.step("unmapped.py", unmapped, font.office, *faces(cmap), out=unmapped)
    return unmapped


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
            out=font.folder("7-hdmx"),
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
            out=font.folder("8-vdmx"),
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
    out = font.folder("5-deltas")
    font.build.step("advance_deltas.py", "apply", out, font.device, *faces(last), out=out)
    return out


def ltsh(font: Font, last: str) -> str:
    """The hinted sizes of the recipe's device data, measured first with `measure`."""
    if font.measure:
        xtask, source = font.measure
        font.build.each_step(
            "own_ltsh.py",
            lambda face: ("measure", xtask, font.data(face, "ltsh"), source, face),
            faces(last),
        )
    out = font.folder("6-ltsh")
    font.build.step("own_ltsh.py", out, font.device, *faces(last), out=out)
    return out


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
    """Step 4's values, steps 5 and 6, and last the names; returns the folder of the names."""
    build = font.build
    if font.recipe.get("joins") == "office":
        out = font.folder("8b-joins")
        build.each_step(
            "mark_joins.py", lambda face: (out, font.office, face), faces(last), out=out
        )
        last = out
    out = font.folder("9-values")
    values = "office_values.py" if font.office_has("GPOS") else "plain_values.py"
    build.each_step(values, lambda face: (out, font.office, face), faces(last), out=out)
    last = out
    for number in (11, 12):
        target = font.folder(f"{number}-overlap")
        build.each_step(
            "ink_overlap.py",
            lambda face, target=target: ("apply", target, font.office_of[style_of(face)], face),
            faces(last),
            out=target,
        )
        last = target
    places = font.recipe.get("places")
    if places in ("base", "closer", "balanced"):
        out = font.folder("12b-places")
        office = [font.office_of[style_of(face)] for face in faces(last)]
        options: tuple[str, ...] = (
            ("--office", *office)
            if places == "closer"
            else (("--balanced",) if places == "balanced" else ())
        )
        build.step("base_places.py", out, base_faces(font), *faces(last), *options, out=out)
        last = out
    last = fitted(font, composed_again(font, last))
    for move, step, script in (
        ("hamza-up", "13-hamza", "hamza_move.py"),
        ("marks", "14-marks", "vowel_marks.py"),
    ):
        if move in font.recipe.get("moves", []):
            build.step(script, font.folder(step), font.office, *faces(last), out=font.folder(step))
            last = font.folder(step)
    if font.recipe.get("added"):
        last = added(font, last)
    if font.recipe.get("math"):
        last = math(font, last)
    last = layout_sync(font, last)
    names = font.folder("15-names")
    build.step("own_names.py", names, font.office, font.recipe["font"], *faces(last), out=names)
    return names


def composed_again(font: Font, last: str) -> str:
    """Step 5's second drawing of the glyphs that step 2 composed, from their letters at their
    places after the moves; returns the folder, `last` without `composed` in the recipe."""
    if not font.recipe.get("composed"):
        return last
    out = font.folder("12c-composed")
    first = font.folder("2-composed")
    font.build.each_step(
        "letter_parts.py",
        lambda face: (
            out,
            face,
            "--again",
            os.path.join(first, os.path.basename(face) + ".composed.tsv"),
        ),
        faces(last),
        out=out,
    )
    return out


def fitted(font: Font, last: str) -> str:
    """Step 5's fit, with `fit` in the recipe: each glyph that the lists of the composed and
    borrowed glyphs name, moved into its room and squeezed across when its ink is wider; returns
    the folder, `last` without `fit`."""
    if not font.recipe.get("fit"):
        return last
    out = font.folder("12d-fit")

    def arguments(face: str) -> list[str]:
        found = [out, font.office_of[style_of(face)], face]
        for kind, step, end in LISTS:
            path = os.path.join(
                font.folder(step), os.path.basename(face).removesuffix(".ttf") + end
            )
            if kind in ("composed", "borrowed") and os.path.isfile(path):
                found += ["--list", path]
        return found

    font.build.each_step("room_fit.py", arguments, faces(last), out=out)
    return out


def _borrowed_script_args(
    font: Font, borrowed_scripts: Sequence[dict[str, Any]], style: str
) -> list[str]:
    """Arguments to `layout_sync.py` for every borrowed script entry active in `style`."""
    found: list[str] = []
    for entry in borrowed_scripts:
        factor = entry["factors"].get(style, "-")
        if factor in ("-", "none"):
            continue
        src_path = borrowed_pattern(font, entry).format(style)
        found += ["--borrowed-script", entry["script"], entry["name"], src_path, str(factor)]
        if entry.get("rise"):
            found += ["--script-rise", entry["script"], str(entry["rise"])]
    return found


def layout_sync(font: Font, last: str) -> str:
    """Step 6d: restores base GPOS positioning for `keep_scripts`, syncs unmapped GSUB variant
    advances, and merges OpenType shaping tables and unmapped glyphs for borrowed entries that
    name a `script`."""
    keep_scripts: list[str] = font.recipe.get("keep_scripts", [])
    borrowed_scripts = [entry for entry in font.recipe.get("borrowed", []) if "script" in entry]
    if not keep_scripts and not borrowed_scripts:
        return last
    base_by_style = {style_of(path): path for path in faces(base_faces(font))}

    def arguments(face: str) -> list[str]:
        style = style_of(face)
        found = [out, face]
        if borrowed_scripts and style in font.office_of:
            found += ["--office", font.office_of[style]]
        if keep_scripts:
            found += ["--base", base_by_style[style]]
            for tag in keep_scripts:
                found += ["--keep-script", tag]
        return found + _borrowed_script_args(font, borrowed_scripts, style)

    out = font.folder("14d-layout")
    font.build.each_step("layout_sync.py", arguments, faces(last), out=out)
    return out


def added(font: Font, last: str) -> str:
    """Step 6b: the characters that the Office faces lack, from the recipe's fonts of added
    characters, after the device tables, so that the measured device data stay the faces'."""
    options: list[str] = []
    for entry in font.recipe["added"]:
        pattern = os.path.join(font.inputs.folders[entry["name"]], entry["pattern"])
        options += ["--font", entry["name"], pattern, ",".join(entry["characters"])]
    out = font.folder("14b-added")
    font.build.each_step(
        "added_glyphs.py", lambda face: (out, face, *options), faces(last), out=out
    )
    return out


def math(font: Font, last: str) -> str:
    """Step 6c: the `MATH` table, its glyphs and the forms' `GSUB` from the Office face, with the
    glyphs that the base lacks from the borrowed font that the recipe's `[math]` names, at that
    font's factor for the style, after the device tables, as the added glyphs; and the glyphs
    of its n-ary `operators` from its `nary` fonts, in their order, within the stroke limit
    `weight`."""
    table = font.recipe["math"]
    entries = {entry["name"]: entry for entry in font.recipe["borrowed"]}

    def option(flag: str, name: str, style: str) -> list[str]:
        entry = entries[name]
        pattern = borrowed_pattern(font, entry)
        return [flag, name, pattern.format(style), str(entry["factors"][style])]

    def arguments(face: str) -> list[str]:
        style = style_of(face)
        found = [out, font.office_of[style], face, *option("--font", table["font"], style)]
        for name in table.get("nary", []):
            found += ["--nary", name, borrowed_pattern(font, entries[name]).format(style)]
        if table.get("nary"):
            found += ["--weight", str(table["weight"])]
        if table.get("operators"):
            found += ["--operators", ",".join(table["operators"])]
        if table.get("radicals"):
            found += ["--radicals", ",".join(table["radicals"])]
        return found

    out = font.folder("14c-math")
    font.build.each_step("math_table.py", arguments, faces(last), out=out)
    return out


def build_font(
    path: str,
    recipe: Recipe,
    inputs: Inputs,
    work: str,
    out: str,
    epoch: int,
    measure: tuple[str, str] | None,
    cache: StepCache | None = None,
) -> list[str]:
    """The four faces of one recipe, built in WORK/<font> and copied with their lists into OUT;
    with `measure` (the layout engine's command and its commit), the device data of the recipe
    measured again, and nothing built after it; with `cache`, each step through it."""
    font = prepared(path, recipe, inputs, work, epoch, measure, cache)
    if merging(recipe):
        return [] if measure else written(font, merged(font, path), out)
    last = device_tables(font, coverage(font, outlines(font)))
    if last is None:
        return []
    return written(font, finished(font, last), out)


def merged(font: Font, path: str) -> str:
    """The faces of a recipe of kind "merge", one for each of its styles: each character of its
    list from the first of its merged fonts that draws it (`merged_face.py`)."""
    recipe = font.recipe
    characters = os.path.join(os.path.dirname(path), recipe["characters"])

    def options(style: str) -> list[str]:
        found = []
        for entry in recipe["merged"]:
            folder = font.inputs.folders[entry["name"]]
            license_file = os.path.join(folder, os.path.basename(entry["license"]))
            found += ["--font", entry["name"], os.path.join(folder, entry["pattern"].format(style))]
            found.append(license_file)
        return found

    out = font.folder("1-merged")
    font.build.each_step(
        "merged_face.py",
        lambda style: (out, recipe["font"], style, recipe["version"], characters, *options(style)),
        list(recipe["styles"]),
        out=out,
    )
    return out


def written(font: Font, last: str, out: str) -> list[str]:
    """Copies the faces of `last` and their lists into `out`, the lists of one kind from two steps
    one after the other in one file; returns the files written."""
    found = []
    for face in faces(last):
        name = os.path.basename(face)
        shutil.copyfile(face, os.path.join(out, name))
        found.append(name)
        stem = name.removesuffix(".ttf")
        for kind, paths in face_lists(font, face).items():
            os.makedirs(os.path.join(out, kind), exist_ok=True)
            with open(os.path.join(out, kind, stem + ".tsv"), "wb") as file:
                for path in paths:
                    with open(path, "rb") as part:
                        file.write(part.read())
            found.append(f"{kind}/{stem}.tsv")
    return found


def face_lists(font: Font, face: str) -> dict[str, list[str]]:
    """The lists of the steps of `LISTS` for the style of `face` that hold rows, by kind."""
    found: dict[str, list[str]] = {}
    for kind, step, end in LISTS:
        for path in glob.glob(os.path.join(font.root, step, f"*-{style_of(face)}{end}")):
            if rows(path):
                found.setdefault(kind, []).append(path)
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
    for listed in LISTED:
        if recipe.get(listed):
            lines.append(
                f"{listed} = [" + ", ".join(release(entry) for entry in recipe[listed]) + "]"
            )
    faces_text = ", ".join(
        f"{style} = {{ file = {quoted(os.path.basename(face))}, version = {quoted(version)}, "
        f"sha256 = {quoted(digest)} }}"
        for style, (face, version, digest) in inputs.office.items()
    )
    office = ["office = { " + faces_text + " }"] if inputs.office else []
    return [*lines, *office, ""]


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
        "# The record of this draft: `python3 tools/fonts.py check FONT` builds it again from",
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
    arguments, measure, cache_root = list(sys.argv[1:] if argv is None else argv), None, None
    if "--measure" in arguments:
        at = arguments.index("--measure")
        measure = (arguments[at + 1], arguments[at + 2])
        del arguments[at : at + 3]
    if "--cache" in arguments:
        at = arguments.index("--cache")
        cache_root = os.path.abspath(arguments[at + 1])
        del arguments[at : at + 2]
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
    cache = StepCache(cache_root, int(epoch)) if cache_root else None
    written_files = []
    with concurrent.futures.ThreadPoolExecutor(len(recipes)) as pool:
        built = pool.map(
            lambda item: build_font(
                *item, inputs[item[1]["font"]], work, out, int(epoch), measure, cache
            ),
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

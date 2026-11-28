"""build.py [--measure XTASK SOURCE] OUT WORK OFFICE EPOCH INPUTS COMMAND RECIPE...: builds the
open fonts of the recipes into the draft folder OUT, the steps of `tools/fonts.py build`, which
calls it.

For each recipe (fonts/<font>/recipe.toml) it checks the SHA-256 of each base file and the
version of each Office face (the files of the recipe's `office_faces` in OFFICE, the target's font
folder), and runs the same ordered steps on its four faces, each step's output in its own folder
of WORK; the recipes build at the same time:

1. `open_draft.py --as-office --fill --share`: the base without its hinting, with the Office
   face's advances, kerning and face values and an empty glyph for each character that the base
   lacks;
2. `own_outlines.py`: each glyph with its base's outline, moved sideways to the Office left side
   bearing;
3. with "arabic" in the recipe's scripts, `arabic_observed.py`: the Arabic of the recipe's Arabic
   base at the Office face's places, raised by one amount per face;
4. `own_cmap.py`, `advance_deltas.py apply`, `own_ltsh.py`, `own_hdmx.py`, `own_vdmx.py`,
   `office_values.py` and `own_names.py`: the Office face's character coverage, device widths and
   heights, values and the font's own names;
5. `ink_overlap.py apply`, twice: each glyph outside Arabic moved sideways to its best overlap with
   the Office glyph;
6. with "hamza-up" in the recipe's moves, `hamza_move.py`; with "marks", `vowel_marks.py`.

The device widths of step 4 come from the recipe's folder `device`, which holds for each face the
advance deltas, the hinted sizes and the widths that a layout engine gave the draft, as data with
the SHA-256 of the face that it measured, so that a build needs no layout engine. With
--measure, the build runs the engine XTASK (whose commit SOURCE names) before each of those steps,
writes its results into `device` and stops after the widths.

The steps see a folder of WORK that holds only the recipe's Office faces. Every step runs with
PYTHONHASHSEED=0 and SOURCE_DATE_EPOCH=EPOCH, so that the same inputs give the same bytes. OUT
gets the faces, SHA256SUMS, `outlines/` (what each Arabic glyph is drawn from), `hamza/` and
`marks/` (the glyphs that the moves moved, for faces with one), and BUILD.toml, the record: the
command COMMAND, the Git object of each input (INPUTS, PATH=HASH,...: the tree of each folder and
the blob of each file that the build reads from the repository, which a squash or a rebase
keeps), EPOCH, the Python and package versions, each recipe with its SHA-256, its base and Arabic
base files, each Office face by file, version and SHA-256, and each file of OUT with its SHA-256.
The record names the Office faces only; nothing of them goes into OUT but the values that the
steps copy into the faces.

`uv run -q --no-project --python 3.14.7 --with-requirements tools/requirements.txt python3 -I -B tools/build/build.py ...`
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

from fontTools.ttLib import TTFont

TOOLS = os.path.dirname(os.path.abspath(__file__))
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
PACKAGES = ("fonttools", "uharfbuzz", "freetype-py", "numpy", "pillow")
LISTS = (("outlines", "3-arabic", ".ttf.outlines.tsv"), ("hamza", "13-hamza", ".ttf.hamza.tsv"),
         ("marks", "14-marks", ".ttf.marks.tsv"), ("added", "14b-added", ".ttf.added.tsv"))


def sha256(path):
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


def style_of(path):
    """The style of a face's file, from the end of its name."""
    stem = os.path.basename(path).removesuffix(".ttf")
    return next(style for style in ("BoldItalic", "Bold", "Italic", "Regular") if stem.endswith("-" + style))


class Build:
    def __init__(self, work, epoch, log):
        self.work, self.log = work, log
        self.environment = dict(os.environ, PYTHONHASHSEED="0", SOURCE_DATE_EPOCH=str(epoch),
                                TMPDIR=os.path.join(work, "tmp"))
        os.makedirs(self.environment["TMPDIR"], exist_ok=True)

    def run(self, *command):
        with open(self.log, "a") as log:
            log.write("$ " + " ".join(command) + "\n")
            log.flush()
            done = subprocess.run(command, stdout=log, stderr=log, env=self.environment)
        if done.returncode != 0:
            raise SystemExit(f"step failed ({done.returncode}): {' '.join(command)}; see {self.log}")

    def step(self, script, *arguments):
        self.run(sys.executable, "-I", "-B", os.path.join(TOOLS, script), *arguments)

    def each(self, command, faces):
        """`command(face)` for each face at once."""
        with concurrent.futures.ThreadPoolExecutor(len(faces)) as pool:
            list(pool.map(lambda face: self.run(*command(face)), faces))


def faces(folder):
    return sorted(glob.glob(os.path.join(folder, "*.ttf")))


def checked(recipe, root, office):
    """The recipe's base files, Arabic base files and Office faces, after their checks."""
    record = {}
    for part in ("base", "arabic"):
        if part not in recipe:
            continue
        folder = os.path.join(root, recipe[part]["folder"])
        for name, expected in recipe[part]["files"].items():
            found = sha256(os.path.join(folder, name))
            if found != expected:
                raise SystemExit(f"{recipe['font']}: {name} has SHA-256 {found}, not {expected}")
        record[part] = folder
    for entry in recipe.get("added", []):
        folder = os.path.join(root, entry["folder"])
        for name, expected in entry["files"].items():
            found = sha256(os.path.join(folder, name))
            if found != expected:
                raise SystemExit(f"{recipe['font']}: {name} has SHA-256 {found}, not {expected}")
        record[entry["name"]] = folder
    record["office"] = {}
    for style in STYLES:
        path = os.path.join(office, recipe["office_faces"][style])
        version = TTFont(path, lazy=True)["name"].getDebugName(5) or ""
        if not version.removeprefix("Version ").startswith(recipe["office_version"]):
            raise SystemExit(f"{recipe['font']}: {path} has version {version!r}, not {recipe['office_version']}")
        record["office"][style] = (path, version, sha256(path))
    return record


def build_font(path, recipe, inputs, work, out, epoch, measure):
    """The four faces of one recipe, built in WORK/<font> and copied with their lists into OUT;
    with `measure` (the layout engine's command and its commit), the device data of the recipe
    measured again, and nothing built after it."""
    font = recipe["font"]
    device = os.path.join(os.path.dirname(path), "device")
    root = os.path.join(work, font)
    build = Build(root, epoch, os.path.join(work, f"{font}.log"))
    office = os.path.join(root, "office")
    os.makedirs(office)
    office_of = {}
    for style, (path, _, _) in inputs["office"].items():
        link = os.path.join(office, os.path.basename(path))
        os.symlink(os.path.realpath(path), link)
        office_of[style] = link

    def folder(name):
        return os.path.join(root, name)

    base_key = recipe["base"]["name"].lower()
    build.step("open_draft.py", folder("1-open"), inputs["base"], office, "--base", base_key, "--draft", "1",
               "--as-office", "--fill", "--share")
    build.step("own_outlines.py", folder("2-outlines"), office, inputs["base"], *faces(folder("1-open")))
    arabic = folder("2-outlines")
    if "arabic" in recipe.get("scripts", []):
        arabic = folder("3-arabic")
        bases = ",".join(os.path.join(inputs["arabic"], recipe["arabic"][key]) for key in ("regular", "bold"))
        build.each(lambda face: (sys.executable, "-I", "-B", os.path.join(TOOLS, "arabic_observed.py"), arabic,
                                 bases, office, "--why", face), faces(folder("2-outlines")))
    build.step("own_cmap.py", folder("4-cmap"), office, *faces(arabic))
    def data(face, kind):
        return os.path.join(device, f"{style_of(face)}.{kind}.tsv")

    if measure:
        xtask, source = measure
        build.each(lambda face: (sys.executable, "-I", "-B", os.path.join(TOOLS, "advance_deltas.py"), "measure", xtask,
                                 office, data(face, "deltas"), source, face), faces(folder("4-cmap")))
    build.step("advance_deltas.py", "apply", folder("5-deltas"), device, *faces(folder("4-cmap")))
    if measure:
        build.each(lambda face: (sys.executable, "-I", "-B", os.path.join(TOOLS, "own_ltsh.py"), "measure", xtask,
                                 data(face, "ltsh"), source, face), faces(folder("5-deltas")))
    build.step("own_ltsh.py", folder("6-ltsh"), device, *faces(folder("5-deltas")))
    if measure:
        build.each(lambda face: (sys.executable, "-I", "-B", os.path.join(TOOLS, "own_hdmx.py"), "measure", xtask,
                                 data(face, "hdmx"), source, office, face, "--office-widths"), faces(folder("6-ltsh")))
        return []
    build.step("own_hdmx.py", folder("7-hdmx"), device, office, "--office-widths", *faces(folder("6-ltsh")))
    build.step("own_vdmx.py", folder("8-vdmx"), "--office", office, "--office-heights", *faces(folder("7-hdmx")))
    build.each(lambda face: (sys.executable, "-I", "-B", os.path.join(TOOLS, "office_values.py"), folder("9-values"),
                             office, face), faces(folder("8-vdmx")))
    build.step("own_names.py", folder("10-names"), office, font, *faces(folder("9-values")))
    last = folder("10-names")
    for number in (11, 12):
        target = folder(f"{number}-overlap")
        build.each(lambda face, target=target: (sys.executable, "-I", "-B", os.path.join(TOOLS, "ink_overlap.py"),
                                                "apply", target, office_of[style_of(face)], face), faces(last))
        last = target
    if "hamza-up" in recipe.get("moves", []):
        build.step("hamza_move.py", folder("13-hamza"), office, *faces(last))
        last = folder("13-hamza")
    if "marks" in recipe.get("moves", []):
        build.step("vowel_marks.py", folder("14-marks"), office, *faces(last))
        last = folder("14-marks")
    if recipe.get("added"):
        options = []
        for entry in recipe["added"]:
            pattern = os.path.join(inputs[entry["name"]], entry["pattern"])
            options += ["--font", entry["name"], pattern, ",".join(entry["characters"])]
        build.each(lambda face: (sys.executable, "-I", "-B", os.path.join(TOOLS, "added_glyphs.py"),
                                 folder("14b-added"), face, *options), faces(last))
        last = folder("14b-added")
    written = []
    for face in faces(last):
        name = os.path.basename(face)
        shutil.copyfile(face, os.path.join(out, name))
        written.append(name)
        stem = name.removesuffix(".ttf")
        for kind, step, end in LISTS:
            for path in glob.glob(os.path.join(root, step, f"*-{style_of(face)}{end}")):
                if rows(path):
                    os.makedirs(os.path.join(out, kind), exist_ok=True)
                    shutil.copyfile(path, os.path.join(out, kind, stem + ".tsv"))
                    written.append(f"{kind}/{stem}.tsv")
    return written


def rows(path):
    with open(path) as file:
        return any(line.strip() and not line.startswith("#") for line in file)


def record(out, recipes, inputs, written, epoch, objects, command):
    lines = ["# The record of this draft: `python3 tools/fonts.py check FONT` builds it again from",
             "# these inputs and fails when a file differs by one byte.", "",
             f"command = {quoted(command)}",
             "inputs = { " + ", ".join(f"{quoted(path)} = {quoted(value)}" for path, value in
                                       (item.split("=", 1) for item in objects.split(","))) + " }",
             f"epoch = {epoch}",
             f"python = {quoted(platform.python_version())}",
             "packages = { " + ", ".join(f"{quoted(name)} = {quoted(importlib.metadata.version(name))}"
                                         for name in PACKAGES) + " }", ""]
    for path, recipe in recipes:
        font = recipe["font"]
        lines += ["[[fonts]]", f"font = {quoted(font)}", f"recipe = {quoted(path)}",
                  f"recipe_sha256 = {quoted(sha256(path))}"]
        for part in ("base", "arabic"):
            if part in recipe:
                lines.append(f"{part} = {{ release = {quoted(recipe[part]['release'])}, files = {{ "
                             + ", ".join(f"{quoted(name)} = {quoted(value)}"
                                         for name, value in recipe[part]["files"].items()) + " } }")
        if recipe.get("added"):
            lines.append("added = [" + ", ".join(
                f"{{ release = {quoted(entry['release'])}, files = {{ "
                + ", ".join(f"{quoted(name)} = {quoted(value)}" for name, value in entry["files"].items())
                + " } }" for entry in recipe["added"]) + "]")
        lines.append("office = { " + ", ".join(
            f"{style} = {{ file = {quoted(os.path.basename(path))}, version = {quoted(version)}, sha256 = {quoted(digest)} }}"
            for style, (path, version, digest) in inputs[font]["office"].items()) + " }")
        lines.append("")
    lines.append("[files]")
    lines += [f"{quoted(name)} = {quoted(sha256(os.path.join(out, name)))}" for name in sorted(written)]
    with open(os.path.join(out, "BUILD.toml"), "w") as file:
        file.write("\n".join(lines) + "\n")
    with open(os.path.join(out, "SHA256SUMS"), "w") as file:
        for name in sorted(name for name in written if name.endswith(".ttf")):
            file.write(f"{sha256(os.path.join(out, name))}  {name}\n")


def quoted(text):
    return '"' + str(text).replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    arguments, measure = sys.argv[1:], None
    if "--measure" in arguments:
        at = arguments.index("--measure")
        measure = tuple(arguments[at + 1:at + 3])
        del arguments[at:at + 3]
    if len(arguments) < 7:
        sys.exit(__doc__)
    out, work, office, epoch, objects, command = arguments[:6]
    paths = arguments[6:]
    root = os.getcwd()
    recipes = []
    for path in paths:
        with open(path, "rb") as file:
            recipes.append((path, tomllib.load(file)))
    inputs = {recipe["font"]: checked(recipe, root, office) for _, recipe in recipes}
    os.makedirs(out, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    written = []
    with concurrent.futures.ThreadPoolExecutor(len(recipes)) as pool:
        built = pool.map(lambda item: build_font(*item, inputs[item[1]["font"]], work, out, int(epoch), measure),
                         recipes)
        for (_, recipe), files in zip(recipes, built):
            written += files
            print(f"{recipe['font']}: {'measured' if measure else 'built'}", flush=True)
    if measure:
        return
    record(out, recipes, inputs, written, int(epoch), objects, command)
    print(f"{out}: {len(written)} files and BUILD.toml", flush=True)


if __name__ == "__main__":
    main()

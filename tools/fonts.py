"""fonts.py: builds the open fonts of this repository from their recipes, with a record of what went
in, and puts a build into the fonts' crates.

- `build FONT... --draft N --office DIR [--epoch SECONDS]` builds draft N of the fonts (the
  folders of `recipes/`, such as arimo-cf) into `drafts/N`, with `tools/build/build.py` through
  `uv` on the Python version of `PYTHON` and the packages of `tools/requirements.txt`, the Office
  faces read from DIR. It refuses a draft that exists and inputs with uncommitted changes, so that
  the record `drafts/N/BUILD.toml` names each input by its Git object at `HEAD` (the tree of a
  folder, the blob of a file), which a squash or a rebase keeps.
- `measure FONT... --office DIR --xtask XTASK --source TEXT` measures the device data of each
  font again with the layout engine XTASK (F-Office's command, whose commit TEXT names) into
  `recipes/<font>/device/`: the advance deltas, the largest size of each hinted advance and the
  device widths of `hdmx`. A build reads them and needs no layout engine.
- `check --draft N --office DIR` takes the inputs of draft N's record out of Git, builds them
  again with the record's time, and fails when a file of the draft, its record or its list of
  SHA-256 values differs by one byte or is missing or new.
- `import --draft N` copies each font's faces of draft N into its crate's folder `fonts`, which
  Git ignores, with `files.rs`, the list that the crate compiles in.
- `size` prints the size of each font crate and fails above the 10 MiB of crates.io.

`python3 -I -B tools/fonts.py build|measure|check|import|size ...` from the repository's root.
"""
import argparse
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib

PYTHON = "3.14.7"
SCRIPT = "tools/build/build.py"
INPUTS = ("bases", "licenses", "recipes", "tools/build", "tools/requirements.txt")
RECORD_FILES = ("BUILD.toml", "SHA256SUMS")
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
PACKAGE_LIMIT = 10 * 1024 * 1024


def git(*arguments, binary=False):
    done = subprocess.run(["git", *arguments], capture_output=True, check=False)
    if done.returncode != 0:
        sys.exit(f"git {' '.join(arguments)}: {done.stderr.decode().strip()}")
    return done.stdout if binary else done.stdout.decode()


def recipe_paths(fonts):
    paths = [os.path.join("recipes", font, "recipe.toml") for font in fonts]
    for path in paths:
        if not os.path.exists(path):
            sys.exit(f"no recipe {path}")
    return paths


def run_build(root, out, work, office, epoch, inputs, command, recipes, measure=None):
    """Runs the build script of `root` on `recipes`."""
    if os.path.exists(work):
        shutil.rmtree(work)
    objects = ",".join(f"{path}={object_}" for path, object_ in sorted(inputs.items()))
    extra = ["--measure", *measure] if measure else []
    done = subprocess.run(
        ["uv", "run", "-q", "--no-project", "--python", PYTHON, "--with-requirements", "tools/requirements.txt",
         "python3", "-I", "-B", SCRIPT, *extra, os.path.abspath(out), os.path.abspath(work), os.path.abspath(office),
         str(epoch), objects, command, *recipes],
        cwd=root, stdin=subprocess.DEVNULL, check=False)
    if done.returncode != 0:
        sys.exit(f"the build failed: {done.returncode}")


def committed(paths):
    changed = git("status", "--porcelain", "--", *paths)
    if changed.strip():
        sys.exit(f"the inputs of the build have uncommitted changes:\n{changed}")


def build(arguments):
    draft = os.path.join("drafts", str(arguments.draft))
    if os.path.exists(draft):
        sys.exit(f"{draft} exists")
    committed(INPUTS)
    inputs = {path: git("rev-parse", f"HEAD:{path}").strip() for path in INPUTS}
    epoch = arguments.epoch if arguments.epoch is not None else int(time.time())
    command = f"python3 tools/fonts.py build {' '.join(arguments.fonts)} --draft {arguments.draft} --epoch {epoch}"
    work = os.path.join("target", "fonts", f"build-{arguments.draft}")
    run_build(".", draft, work, arguments.office, epoch, inputs, command, recipe_paths(arguments.fonts))
    shutil.rmtree(work)
    print(f"{draft}: built")


def measure(arguments):
    work = os.path.join("target", "fonts", "measure")
    with tempfile.TemporaryDirectory() as out:
        run_build(".", out, work, arguments.office, 0, {}, "measure", recipe_paths(arguments.fonts),
                  (os.path.abspath(arguments.xtask), arguments.source))
    shutil.rmtree(work)
    print(f"measured: {', '.join(arguments.fonts)}")


def extract(inputs, root):
    """The Git objects `inputs` written under `root`: a tree with every file under it, a blob as
    one file."""
    for path, object_ in inputs.items():
        if git("cat-file", "-t", object_).strip() == "blob":
            os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
            with open(os.path.join(root, path), "wb") as file:
                file.write(git("cat-file", "blob", object_, binary=True))
            continue
        archive = git("archive", "--format=tar", f"--prefix={path}/", object_, binary=True)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(root, filter="data")


def files_under(folder):
    found = []
    for parent, _, names in os.walk(folder):
        found += [os.path.relpath(os.path.join(parent, name), folder) for name in names]
    return sorted(found)


def check(arguments):
    draft = os.path.join("drafts", str(arguments.draft))
    with open(os.path.join(draft, "BUILD.toml"), "rb") as file:
        record = tomllib.load(file)
    folder = os.path.join("target", "fonts", f"check-{arguments.draft}")
    if os.path.exists(folder):
        shutil.rmtree(folder)
    root, rebuilt, work = (os.path.join(folder, name) for name in ("root", "out", "work"))
    os.makedirs(root)
    extract(record["inputs"], root)
    recipes = [font["recipe"] for font in record["fonts"]]
    run_build(root, rebuilt, work, arguments.office, record["epoch"], record["inputs"], record["command"], recipes)
    names = sorted(record["files"]) + list(RECORD_FILES)
    differ = []
    for name in names:
        ours = os.path.join(draft, name)
        theirs = os.path.join(rebuilt, name)
        if not os.path.exists(theirs) or not os.path.exists(ours) or read(ours) != read(theirs):
            differ.append(name)
    differ += [f"{name} (new)" for name in files_under(rebuilt) if name not in names]
    shutil.rmtree(folder)
    if differ:
        sys.exit(f"draft {arguments.draft}: {len(differ)} of {len(names)} files differ from the rebuild: {', '.join(differ)}")
    print(f"draft {arguments.draft}: {len(names)} files equal, rebuilt from its record")


def read(path):
    with open(path, "rb") as file:
        return file.read()


def crate_of(font):
    return os.path.join("crates", f"compatifont-{font}")


def import_draft(arguments):
    draft = os.path.join("drafts", str(arguments.draft))
    with open(os.path.join(draft, "BUILD.toml"), "rb") as file:
        record = tomllib.load(file)
    for font in record["fonts"]:
        key = os.path.basename(os.path.dirname(font["recipe"]))
        stem = font["font"].replace(" ", "")
        names = [f"{stem}-{style}.ttf" for style in STYLES]
        missing = [name for name in names if name not in record["files"]]
        if missing:
            sys.exit(f"{draft} lacks {', '.join(missing)}")
        fonts = os.path.join(crate_of(key), "fonts")
        if os.path.exists(fonts):
            shutil.rmtree(fonts)
        os.makedirs(fonts)
        size = 0
        for name in names:
            data = read(os.path.join(draft, name))
            if hashlib.sha256(data).hexdigest() != record["files"][name]:
                sys.exit(f"{draft}/{name} differs from its record")
            with open(os.path.join(fonts, name), "wb") as file:
                file.write(data)
            size += len(data)
        with open(os.path.join(fonts, "files.rs"), "w") as file:
            file.write(files_rs(version_of(os.path.join(draft, names[0])), names, record["files"]))
        print(f"{font['font']}: {len(names)} faces, {size} bytes, into {fonts}")


def version_of(path):
    """The version of a face from its unique name, such as 7.06.1."""
    return unique_name(path).split(";")[0]


def unique_name(path):
    """Name ID 3 of the face at `path`, read without a font library."""
    data = read(path)
    tables = int.from_bytes(data[4:6], "big")
    for at in range(12, 12 + 16 * tables, 16):
        if data[at:at + 4] == b"name":
            offset = int.from_bytes(data[at + 8:at + 12], "big")
            count = int.from_bytes(data[offset + 2:offset + 4], "big")
            strings = offset + int.from_bytes(data[offset + 4:offset + 6], "big")
            for record in range(offset + 6, offset + 6 + 12 * count, 12):
                platform, _, _, name_id, length, start = (
                    int.from_bytes(data[record + 2 * i:record + 2 * i + 2], "big") for i in range(6))
                if name_id == 3 and platform == 3:
                    return data[strings + start:strings + start + length].decode("utf-16-be")
    sys.exit(f"{path}: no unique name")


def files_rs(version, names, digests):
    lines = ["/// A font file of the family.", "#[derive(Clone, Copy, Debug)]", "pub struct FontFile {",
             "    /// The file's name in the folder `fonts`.", "    pub name: &'static str,",
             "    /// The file's bytes.", "    pub bytes: &'static [u8],",
             "    /// The SHA-256 of the bytes, in lowercase hexadecimal.", "    pub sha256: &'static str,", "}", "",
             "/// The version of the build.", f'pub const VERSION: &str = "{version}";', "",
             "/// The files of the build, one for each face.", "pub const FILES: &[FontFile] = &["]
    for name in names:
        lines += ["    FontFile {", f'        name: "{name}",', f'        bytes: include_bytes!("{name}"),',
                  f'        sha256: "{digests[name]}",', "    },"]
    lines.append("];")
    return "\n".join(lines) + "\n"


def size(_arguments):
    too_large = []
    for font in sorted(os.listdir("recipes")):
        folder = crate_of(font)
        if not os.path.isdir(folder):
            continue
        total = sum(os.path.getsize(os.path.join(folder, name)) for name in files_under(folder)
                    if not name.startswith("target" + os.sep))
        imported = os.path.isdir(os.path.join(folder, "fonts"))
        print(f"{folder}: {total} bytes{'' if imported else ', no build imported'}")
        if total > PACKAGE_LIMIT:
            too_large.append(font)
    if too_large:
        sys.exit(f"above the {PACKAGE_LIMIT} bytes of crates.io: {', '.join(too_large)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    built = commands.add_parser("build")
    built.add_argument("fonts", nargs="+")
    built.add_argument("--draft", type=int, required=True)
    built.add_argument("--office", required=True)
    built.add_argument("--epoch", type=int)
    measured = commands.add_parser("measure")
    measured.add_argument("fonts", nargs="+")
    measured.add_argument("--office", required=True)
    measured.add_argument("--xtask", required=True)
    measured.add_argument("--source", required=True)
    checked = commands.add_parser("check")
    checked.add_argument("--draft", type=int, required=True)
    checked.add_argument("--office", required=True)
    imported = commands.add_parser("import")
    imported.add_argument("--draft", type=int, required=True)
    commands.add_parser("size")
    arguments = parser.parse_args()
    {"build": build, "measure": measure, "check": check, "import": import_draft, "size": size}[arguments.command](arguments)


if __name__ == "__main__":
    main()

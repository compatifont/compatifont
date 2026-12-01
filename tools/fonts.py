"""fonts.py: builds the open fonts of this repository from their recipes into their folders, each of
which is the font's crate, with a record of what went in.

- `build FONT... --draft N --office DIR [--epoch SECONDS]` builds draft N of each font (a folder
  of `fonts/` with a `recipe.toml`, such as arimo-cf), the fonts at the same time, with
  `tools/build/build.py` through `uv` on the Python version of `PYTHON` and the packages of
  `tools/requirements.txt`, the Office faces read from DIR. It puts the faces into the font's
  `files/`, in place of the faces there, writes `src/files.rs`, the list that the crate compiles
  in, writes the record `BUILD.toml` and the list of SHA-256 values `SHA256SUMS` next to them,
  and draws the cover `cover.svg` again with `tools/cover.py`. It refuses inputs with uncommitted
  changes, so that the record names each input by its Git object at `HEAD` (the tree of a
  folder, the blob of a file), which a squash or a rebase keeps: the bases, the build scripts
  and, of every font, its recipe and its device data.
- `measure FONT... --office DIR --xtask XTASK --source TEXT [--epoch SECONDS]` measures the
  device data of each font again with the outside layout engine XTASK (TEXT names the engine
  and its version) into `fonts/<font>/device/`: the advance deltas, the largest size of each
  hinted advance and the device widths of `hdmx`. A build reads them and needs no layout engine. The
  data name the SHA-256 of the faces that they measured, whose `head` dates come from the time
  SECONDS (by default 0), so a build reads them only with the same `--epoch`.
- `build` and `measure` keep the output of each step in a step cache (`--cache DIR`, else the
  folder of the environment variable COMPATIFONT_CACHE, else `target/cache`) and take a step whose
  inputs did not change from it; `--no-cache` runs every step. The cache holds values measured from
  the Office faces and is never committed; a build gives the same bytes with and without it.
- `check FONT... --office DIR` takes the inputs of each font's record out of Git, builds them
  again with the record's time and without the step cache, and fails when a rebuilt file's
  SHA-256 differs from the record, when a face of `files/` differs from it, when the record or its
  list of SHA-256 values differs by one byte, or when a file is missing or new.
- `size` prints the size of each font crate and fails above the 10 MiB of crates.io.

`python3 -I -B tools/fonts.py build|measure|check|size ...` from the repository's root.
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
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

# `python3 -I` leaves the script's folder off the path that imports search; `names` imports only
# the standard library.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
import names

PYTHON = "3.14.7"
# The command that runs the build script: the pinned Python with the pinned packages.
PYTHON_COMMAND = [
    "uv", "run", "-q", "--no-project", "--python", PYTHON,
    "--with-requirements", "tools/requirements.txt", "python3", "-I", "-B",
]  # fmt: skip
SCRIPT = "tools/build/build.py"
COVER = "tools/cover.py"
INPUTS = ("bases", "tools/build", "tools/requirements.txt")
FONTS = "fonts"
FILES = "files"
RECORD_FILES = ("BUILD.toml", "SHA256SUMS")
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
PACKAGE_LIMIT = 10 * 1024 * 1024
UNIQUE_NAME = 3
WINDOWS = 3


@dataclass(frozen=True)
class Build:
    """One run of the build script: where it runs and writes, and what its record names."""

    root: str
    out: str
    work: str
    office: str
    epoch: int
    inputs: dict[str, str]
    command: str
    recipes: list[str]
    cache: str | None = None


def git(*arguments: str) -> bytes:
    """The output of `git ARGUMENTS`; exits with Git's message when it fails."""
    done = subprocess.run(["git", *arguments], capture_output=True, check=False)
    if done.returncode != 0:
        sys.exit(f"git {' '.join(arguments)}: {done.stderr.decode().strip()}")
    return done.stdout


def git_text(*arguments: str) -> str:
    """The output of `git ARGUMENTS` as text, without the line end."""
    return git(*arguments).decode().strip()


def built_fonts() -> list[str]:
    """The folders of `fonts/` that hold a recipe."""
    found = os.listdir(FONTS) if os.path.isdir(FONTS) else []
    return sorted(key for key in found if os.path.exists(os.path.join(FONTS, key, "recipe.toml")))


def recipe_of(font: str) -> dict[str, Any]:
    with open(os.path.join(FONTS, font, "recipe.toml"), "rb") as file:
        return tomllib.load(file)


def inputs_of() -> list[str]:
    """The inputs of a build: `INPUTS` and, of every font, its recipe, its list of characters
    when it names one and its device data."""
    paths = list(INPUTS)
    for key in built_fonts():
        paths.append(os.path.join(FONTS, key, "recipe.toml"))
        characters = recipe_of(key).get("characters")
        if characters:
            paths.append(os.path.join(FONTS, key, characters))
        if os.path.isdir(os.path.join(FONTS, key, "device")):
            paths.append(os.path.join(FONTS, key, "device"))
    return paths


def recipe_paths(fonts: Sequence[str]) -> list[str]:
    """The recipe of each font, which must exist."""
    paths = [os.path.join(FONTS, font, "recipe.toml") for font in fonts]
    for path in paths:
        if not os.path.exists(path):
            sys.exit(f"no recipe {path}")
    return paths


def run_build(build: Build, measure: Sequence[str] = ()) -> None:
    """Runs the build script of `build.root`; with `measure`, its measuring mode."""
    if os.path.exists(build.work):
        shutil.rmtree(build.work)
    objects = ",".join(f"{path}={object_}" for path, object_ in sorted(build.inputs.items()))
    extra = ["--measure", *measure] if measure else []
    if build.cache:
        extra += ["--cache", os.path.abspath(build.cache)]
    folders = [os.path.abspath(path) for path in (build.out, build.work, build.office)]
    done = subprocess.run(
        [*PYTHON_COMMAND, SCRIPT, *extra, *folders, str(build.epoch), objects, build.command,
         *build.recipes],
        cwd=build.root, stdin=subprocess.DEVNULL, check=False,
    )  # fmt: skip
    if done.returncode != 0:
        sys.exit(f"the build failed: {done.returncode}")


def committed(paths: Sequence[str]) -> None:
    """Exits when a file under `paths` has uncommitted changes."""
    changed = git_text("status", "--porcelain", "--", *paths)
    if changed:
        sys.exit(f"the inputs of the build have uncommitted changes:\n{changed}")


def faces_of(font: str) -> list[str]:
    """The file names of the faces of the font of `fonts/<font>`, from its recipe: its `styles`,
    else the four."""
    recipe = recipe_of(font)
    stem = names.plain(recipe["font"])
    return [f"{stem}-{style}.ttf" for style in recipe.get("styles", STYLES)]


def place(font: str, out: str) -> None:
    """Puts the build `out` of `font` into its folder: the faces into `files/` (or into
    `target/bucket-files/<font>/files` when the recipe declares a `bucket`), the record and its
    list of SHA-256 values into `fonts/<font>/`, and `src/files.rs` for crate-packaged fonts."""
    record = read_record(out)
    recipe = recipe_of(font)
    face_names = faces_of(font)
    missing = [name for name in face_names if name not in record["files"]]
    if missing:
        sys.exit(f"the build of {font} lacks {', '.join(missing)}")
    folder = os.path.join(FONTS, font)
    bucket_id = recipe.get("bucket")
    files = (
        os.path.join("target", "bucket-files", font, FILES)
        if bucket_id
        else os.path.join(folder, FILES)
    )
    if os.path.exists(files):
        shutil.rmtree(files)
    os.makedirs(files)
    for name in face_names:
        shutil.copyfile(os.path.join(out, name), os.path.join(files, name))
    for name in RECORD_FILES:
        shutil.copyfile(os.path.join(out, name), os.path.join(folder, name))
    if not bucket_id:
        os.makedirs(os.path.join(folder, "src"), exist_ok=True)
        with open(os.path.join(folder, "src", "files.rs"), "w") as file:
            file.write(
                files_rs(
                    version_of(os.path.join(files, face_names[0])), face_names, record["files"]
                )
            )
    size = sum(os.path.getsize(os.path.join(files, name)) for name in face_names)
    print(f"{font}: {len(face_names)} faces, {size} bytes, into {files}")
    if bucket_id:
        print(f"upload: hf buckets sync {files} hf://buckets/{bucket_id}/fonts/{font}/files")


def build_one(font: str, arguments: argparse.Namespace, inputs: dict[str, str], epoch: int) -> str:
    """Builds `font` into a folder under `target/fonts` and returns that folder."""
    folder = os.path.join("target", "fonts", f"build-{font}")
    out, work = os.path.join(folder, "out"), os.path.join(folder, "work")
    if os.path.exists(out):
        shutil.rmtree(out)
    command = f"python3 tools/fonts.py build {font} --draft {arguments.draft} --epoch {epoch}"
    recipes = recipe_paths([font])
    cache = cache_of(arguments)
    run_build(Build(".", out, work, arguments.office, epoch, inputs, command, recipes, cache))
    shutil.rmtree(work)
    return out


def cache_of(arguments: argparse.Namespace) -> str | None:
    """The step cache of a build or a measurement: `--cache`, else the folder that the
    environment variable COMPATIFONT_CACHE names, else `target/cache`; none with `--no-cache`."""
    if arguments.no_cache:
        return None
    return arguments.cache or os.environ.get("COMPATIFONT_CACHE") or os.path.join("target", "cache")


def build(arguments: argparse.Namespace) -> None:
    recipe_paths(arguments.fonts)
    paths = inputs_of()
    committed(paths)
    inputs = {path: git_text("rev-parse", f"HEAD:{path}") for path in paths}
    epoch = arguments.epoch if arguments.epoch is not None else int(time.time())
    with ThreadPoolExecutor() as pool:
        outs = list(
            pool.map(lambda font: build_one(font, arguments, inputs, epoch), arguments.fonts)
        )
    for font, out in zip(arguments.fonts, outs, strict=True):
        place(font, out)
        shutil.rmtree(os.path.dirname(out))
    subprocess.run([*PYTHON_COMMAND, COVER, *arguments.fonts], check=True)
    print(f"draft {arguments.draft}: {', '.join(arguments.fonts)}")


def measure(arguments: argparse.Namespace) -> None:
    work = os.path.join("target", "fonts", "measure")
    recipes = recipe_paths(arguments.fonts)
    with tempfile.TemporaryDirectory() as out:
        run = Build(
            ".", out, work, arguments.office, arguments.epoch, {}, "measure", recipes,
            cache_of(arguments),
        )  # fmt: skip
        run_build(run, (os.path.abspath(arguments.xtask), arguments.source))
    shutil.rmtree(work)
    print(f"measured: {', '.join(arguments.fonts)}")


def extract(inputs: dict[str, str], root: str) -> None:
    """The Git objects `inputs` written under `root`: a tree with every file under it, a blob as
    one file."""
    for path, object_ in inputs.items():
        if git_text("cat-file", "-t", object_) == "blob":
            os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
            with open(os.path.join(root, path), "wb") as file:
                file.write(git("cat-file", "blob", object_))
            continue
        archive = git("archive", "--format=tar", f"--prefix={path}/", object_)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(root, filter="data")


def files_under(folder: str) -> list[str]:
    """Every file under `folder`, by its path from it."""
    found = []
    for parent, _, files in os.walk(folder):
        found += [os.path.relpath(os.path.join(parent, name), folder) for name in files]
    return sorted(found)


def read(path: str) -> bytes:
    with open(path, "rb") as file:
        return file.read()


def read_record(draft: str) -> dict[str, Any]:
    with open(os.path.join(draft, "BUILD.toml"), "rb") as file:
        return tomllib.load(file)


def differences(folder: str, rebuilt: str, digests: dict[str, str]) -> list[str]:
    """The files of the record `digests` that `rebuilt` lacks or whose SHA-256 differs, the faces
    of `folder/files` that differ from the record, the record's own files that differ between
    `folder` and `rebuilt`, and the files that only `rebuilt` has."""
    differ = []
    for name, digest in sorted(digests.items()):
        path = os.path.join(rebuilt, name)
        if not os.path.exists(path) or hashlib.sha256(read(path)).hexdigest() != digest:
            differ.append(name)
    files = os.path.join(folder, FILES)
    for name in files_under(files) if os.path.isdir(files) else []:
        if hashlib.sha256(read(os.path.join(files, name))).hexdigest() != digests.get(name):
            differ.append(f"{FILES}/{name}")
    for name in RECORD_FILES:
        ours, theirs = os.path.join(folder, name), os.path.join(rebuilt, name)
        if not (os.path.exists(ours) and os.path.exists(theirs)) or read(ours) != read(theirs):
            differ.append(name)
    names = set(digests) | set(RECORD_FILES)
    return differ + [f"{name} (new)" for name in files_under(rebuilt) if name not in names]


def check_one(font: str, office: str) -> list[str]:
    """Rebuilds `font` from its record; the files that differ."""
    record = read_record(os.path.join(FONTS, font))
    folder = os.path.join("target", "fonts", f"check-{font}")
    if os.path.exists(folder):
        shutil.rmtree(folder)
    root, rebuilt, work = (os.path.join(folder, name) for name in ("root", "out", "work"))
    os.makedirs(root)
    extract(record["inputs"], root)
    recipes = [entry["recipe"] for entry in record["fonts"]]
    inputs, command = record["inputs"], record["command"]
    run_build(Build(root, rebuilt, work, office, record["epoch"], inputs, command, recipes))
    differ = differences(os.path.join(FONTS, font), rebuilt, record["files"])
    shutil.rmtree(folder)
    return differ


def check(arguments: argparse.Namespace) -> None:
    with ThreadPoolExecutor() as pool:
        found = list(pool.map(lambda font: check_one(font, arguments.office), arguments.fonts))
    failed = False
    for font, differ in zip(arguments.fonts, found, strict=True):
        record = read_record(os.path.join(FONTS, font))
        names = len(record["files"]) + len(RECORD_FILES)
        if differ:
            failed = True
            print(f"{font}: {len(differ)} of {names} files differ: {', '.join(differ)}")
        else:
            print(f"{font}: {names} files equal, rebuilt from its record")
    if failed:
        sys.exit("the check failed")


def version_of(path: str) -> str:
    """The version of a face from its unique name, such as 7.06.1."""
    return unique_name(read(path), path).split(";")[0]


def number(data: bytes, at: int, size: int = 2) -> int:
    return int.from_bytes(data[at : at + size], "big")


def table_offset(data: bytes, tag: bytes) -> int | None:
    """Where the table `tag` of the font `data` starts, or None."""
    for at in range(12, 12 + 16 * number(data, 4), 16):
        if data[at : at + 4] == tag:
            return number(data, at + 8, 4)
    return None


def unique_name(data: bytes, path: str) -> str:
    """The Windows name ID 3 of the face `data`, read without a font library; `path` names the
    face when it has none."""
    offset = table_offset(data, b"name")
    if offset is not None:
        strings = offset + number(data, offset + 4)
        for record in range(offset + 6, offset + 6 + 12 * number(data, offset + 2), 12):
            platform, _, _, name_id, length, start = (
                number(data, record + 2 * field) for field in range(6)
            )
            if name_id == UNIQUE_NAME and platform == WINDOWS:
                return data[strings + start : strings + start + length].decode("utf-16-be")
    sys.exit(f"{path}: no unique name")


def files_rs(version: str, names: list[str], digests: dict[str, str]) -> str:
    """The text of a crate's `src/files.rs` for the build of `version` with the files `names`:
    plain constants with no type of their own, which `compatifont-fonts` reads, so that the font
    crates do not each repeat a type."""
    lines = [
        "/// The version of the build.",
        f'pub const VERSION: &str = "{version}";',
        "",
        "/// The files of the build, one for each face: the file's name in the crate's folder, its",
        "/// bytes and their SHA-256 in lowercase hexadecimal.",
        "pub const FILES: &[(&str, &[u8], &str)] = &[",
    ]
    for name in names:
        lines += [
            "    (",
            f'        "{name}",',
            f'        include_bytes!("../{FILES}/{name}"),',
            f'        "{digests[name]}",',
            "    ),",
        ]
    lines.append("];")
    return "\n".join(lines) + "\n"


def crate_size(folder: str) -> int:
    """The bytes of the files of the crate `folder` that its package holds: without its build
    folder, its recipe, its device data, its checks and its record."""
    folders = tuple(name + os.sep for name in ("target", "device", "checks"))
    left_out = (*folders, "recipe.toml", *RECORD_FILES)
    names = [name for name in files_under(folder) if not name.startswith(left_out)]
    return sum(os.path.getsize(os.path.join(folder, name)) for name in names)


def size(_arguments: argparse.Namespace) -> None:
    too_large = []
    for font in built_fonts():
        folder = os.path.join(FONTS, font)
        if not os.path.exists(os.path.join(folder, "Cargo.toml")):
            continue
        total = crate_size(folder)
        built = os.path.exists(os.path.join(folder, "BUILD.toml"))
        print(f"{folder}: {total} bytes{'' if built else ', not built'}")
        if total > PACKAGE_LIMIT:
            too_large.append(font)
    if too_large:
        sys.exit(f"above the {PACKAGE_LIMIT} bytes of crates.io: {', '.join(too_large)}")


COMMANDS: dict[str, Callable[[argparse.Namespace], None]] = {
    "build": build,
    "measure": measure,
    "check": check,
    "size": size,
}


def parser() -> argparse.ArgumentParser:
    found = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    commands = found.add_subparsers(dest="command", required=True)
    built = commands.add_parser("build")
    built.add_argument("fonts", nargs="+")
    built.add_argument("--draft", type=int, required=True)
    built.add_argument("--office", required=True)
    built.add_argument("--epoch", type=int)
    measured = commands.add_parser("measure")
    measured.add_argument("fonts", nargs="+")
    for flag in ("--office", "--xtask", "--source"):
        measured.add_argument(flag, required=True)
    measured.add_argument("--epoch", type=int, default=0)
    for cached in (built, measured):
        cached.add_argument("--cache")
        cached.add_argument("--no-cache", action="store_true")
    checked = commands.add_parser("check")
    checked.add_argument("fonts", nargs="+")
    checked.add_argument("--office", required=True)
    commands.add_parser("size")
    return found


def main(argv: Sequence[str] | None = None) -> None:
    arguments = parser().parse_args(argv)
    COMMANDS[arguments.command](arguments)


if __name__ == "__main__":
    main()

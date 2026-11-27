"""fonts.py: builds the open fonts of this repository from their recipes, with a record of what
went in, and puts a build into the fonts' crates.

- `build FONT... --draft N --office DIR [--epoch SECONDS]` builds draft N of the fonts (the
  folders of `recipes/`, such as arimo-cf) into `drafts/N`, with `tools/build/build.py` through
  `uv` on the Python version of `PYTHON` and the packages of `tools/requirements.txt`, the Office
  faces read from DIR. It refuses a draft that exists and inputs with uncommitted changes, so that
  the record `drafts/N/BUILD.toml` names each input by its Git object at `HEAD` (the tree of a
  folder, the blob of a file), which a squash or a rebase keeps.
- `measure FONT... --office DIR --xtask XTASK --source TEXT [--epoch SECONDS]` measures the
  device data of each font again with the outside layout engine XTASK (TEXT names the engine
  and its version) into `recipes/<font>/device/`: the advance deltas, the largest size of each
  hinted advance and the device widths of `hdmx`. A build reads them and needs no layout engine. The
  data name the SHA-256 of the faces that they measured, whose `head` dates come from the time
  SECONDS (by default 0), so a build reads them only with the same `--epoch`.
- `check --draft N --office DIR` takes the inputs of draft N's record out of Git, builds them
  again with the record's time, and fails when a file of the draft, its record or its list of
  SHA-256 values differs by one byte or is missing or new.
- `import --draft N` copies each font's faces of draft N into its crate's folder `fonts`, with
  `files.rs`, the list that the crate compiles in; the folder is committed, so that a build from
  a pinned commit has the faces, and each later draft replaces it in a commit of its own. It
  then draws each font's cover `fonts/<font>/cover.svg` again with `tools/cover.py`.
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
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

PYTHON = "3.14.7"
# The command that runs the build script: the pinned Python with the pinned packages.
PYTHON_COMMAND = [
    "uv", "run", "-q", "--no-project", "--python", PYTHON,
    "--with-requirements", "tools/requirements.txt", "python3", "-I", "-B",
]  # fmt: skip
SCRIPT = "tools/build/build.py"
COVER = "tools/cover.py"
INPUTS = ("bases", "licenses", "recipes", "tools/build", "tools/requirements.txt")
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


def git(*arguments: str) -> bytes:
    """The output of `git ARGUMENTS`; exits with Git's message when it fails."""
    done = subprocess.run(["git", *arguments], capture_output=True, check=False)
    if done.returncode != 0:
        sys.exit(f"git {' '.join(arguments)}: {done.stderr.decode().strip()}")
    return done.stdout


def git_text(*arguments: str) -> str:
    """The output of `git ARGUMENTS` as text, without the line end."""
    return git(*arguments).decode().strip()


def recipe_paths(fonts: Sequence[str]) -> list[str]:
    """The recipe of each font, which must exist."""
    paths = [os.path.join("recipes", font, "recipe.toml") for font in fonts]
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


def draft_folder(number: int) -> str:
    return os.path.join("drafts", str(number))


def build(arguments: argparse.Namespace) -> None:
    draft = draft_folder(arguments.draft)
    if os.path.exists(draft):
        sys.exit(f"{draft} exists")
    committed(INPUTS)
    inputs = {path: git_text("rev-parse", f"HEAD:{path}") for path in INPUTS}
    epoch = arguments.epoch if arguments.epoch is not None else int(time.time())
    fonts = " ".join(arguments.fonts)
    command = f"python3 tools/fonts.py build {fonts} --draft {arguments.draft} --epoch {epoch}"
    work = os.path.join("target", "fonts", f"build-{arguments.draft}")
    recipes = recipe_paths(arguments.fonts)
    run_build(Build(".", draft, work, arguments.office, epoch, inputs, command, recipes))
    shutil.rmtree(work)
    print(f"{draft}: built")


def measure(arguments: argparse.Namespace) -> None:
    work = os.path.join("target", "fonts", "measure")
    recipes = recipe_paths(arguments.fonts)
    with tempfile.TemporaryDirectory() as out:
        run = Build(".", out, work, arguments.office, arguments.epoch, {}, "measure", recipes)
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
    for parent, _, names in os.walk(folder):
        found += [os.path.relpath(os.path.join(parent, name), folder) for name in names]
    return sorted(found)


def read(path: str) -> bytes:
    with open(path, "rb") as file:
        return file.read()


def read_record(draft: str) -> dict[str, Any]:
    with open(os.path.join(draft, "BUILD.toml"), "rb") as file:
        return tomllib.load(file)


def differences(draft: str, rebuilt: str, names: list[str]) -> list[str]:
    """The files of `names` that differ between `draft` and `rebuilt` or that one lacks, and the
    files that only `rebuilt` has."""
    differ = []
    for name in names:
        ours, theirs = os.path.join(draft, name), os.path.join(rebuilt, name)
        if not (os.path.exists(ours) and os.path.exists(theirs)) or read(ours) != read(theirs):
            differ.append(name)
    return differ + [f"{name} (new)" for name in files_under(rebuilt) if name not in names]


def check(arguments: argparse.Namespace) -> None:
    draft = draft_folder(arguments.draft)
    record = read_record(draft)
    folder = os.path.join("target", "fonts", f"check-{arguments.draft}")
    if os.path.exists(folder):
        shutil.rmtree(folder)
    root, rebuilt, work = (os.path.join(folder, name) for name in ("root", "out", "work"))
    os.makedirs(root)
    extract(record["inputs"], root)
    recipes = [font["recipe"] for font in record["fonts"]]
    inputs, command = record["inputs"], record["command"]
    run_build(
        Build(root, rebuilt, work, arguments.office, record["epoch"], inputs, command, recipes)
    )
    names = sorted(record["files"]) + list(RECORD_FILES)
    differ = differences(draft, rebuilt, names)
    shutil.rmtree(folder)
    if differ:
        listed = ", ".join(differ)
        sys.exit(f"draft {arguments.draft}: {len(differ)} of {len(names)} files differ: {listed}")
    print(f"draft {arguments.draft}: {len(names)} files equal, rebuilt from its record")


def crate_of(font: str) -> str:
    return os.path.join("crates", f"compatifont-{font}")


def import_font(draft: str, font: dict[str, str], digests: dict[str, str]) -> None:
    """Copies the four faces of `font` from `draft` into its crate's folder `fonts`."""
    key = os.path.basename(os.path.dirname(font["recipe"]))
    stem = font["font"].replace(" ", "")
    names = [f"{stem}-{style}.ttf" for style in STYLES]
    missing = [name for name in names if name not in digests]
    if missing:
        sys.exit(f"{draft} lacks {', '.join(missing)}")
    fonts = os.path.join(crate_of(key), "fonts")
    if os.path.exists(fonts):
        shutil.rmtree(fonts)
    os.makedirs(fonts)
    size = 0
    for name in names:
        data = read(os.path.join(draft, name))
        if hashlib.sha256(data).hexdigest() != digests[name]:
            sys.exit(f"{draft}/{name} differs from its record")
        with open(os.path.join(fonts, name), "wb") as file:
            file.write(data)
        size += len(data)
    with open(os.path.join(fonts, "files.rs"), "w") as file:
        file.write(files_rs(version_of(os.path.join(draft, names[0])), names, digests))
    print(f"{font['font']}: {len(names)} faces, {size} bytes, into {fonts}")


def import_draft(arguments: argparse.Namespace) -> None:
    draft = draft_folder(arguments.draft)
    record = read_record(draft)
    for font in record["fonts"]:
        import_font(draft, font, record["files"])
    keys = [os.path.basename(os.path.dirname(font["recipe"])) for font in record["fonts"]]
    subprocess.run([*PYTHON_COMMAND, COVER, *keys], check=True)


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


FONT_FILE = """/// A font file of the family.
#[derive(Clone, Copy, Debug)]
pub struct FontFile {
    /// The file's name in the folder `fonts`.
    pub name: &'static str,
    /// The file's bytes.
    pub bytes: &'static [u8],
    /// The SHA-256 of the bytes, in lowercase hexadecimal.
    pub sha256: &'static str,
}
"""


def files_rs(version: str, names: list[str], digests: dict[str, str]) -> str:
    """The text of a crate's `fonts/files.rs` for the build of `version` with the files `names`."""
    lines = [
        FONT_FILE,
        "/// The version of the build.",
        f'pub const VERSION: &str = "{version}";',
        "",
        "/// The files of the build, one for each face.",
        "pub const FILES: &[FontFile] = &[",
    ]
    for name in names:
        lines += [
            "    FontFile {",
            f'        name: "{name}",',
            f'        bytes: include_bytes!("{name}"),',
            f'        sha256: "{digests[name]}",',
            "    },",
        ]
    lines.append("];")
    return "\n".join(lines) + "\n"


def crate_size(folder: str) -> int:
    """The bytes of the files of the crate `folder`, without its build folder."""
    names = [name for name in files_under(folder) if not name.startswith("target" + os.sep)]
    return sum(os.path.getsize(os.path.join(folder, name)) for name in names)


def size(_arguments: argparse.Namespace) -> None:
    too_large = []
    for font in sorted(os.listdir("recipes")):
        folder = crate_of(font)
        if not os.path.isdir(folder):
            continue
        total = crate_size(folder)
        imported = os.path.isdir(os.path.join(folder, "fonts"))
        print(f"{folder}: {total} bytes{'' if imported else ', no build imported'}")
        if total > PACKAGE_LIMIT:
            too_large.append(font)
    if too_large:
        sys.exit(f"above the {PACKAGE_LIMIT} bytes of crates.io: {', '.join(too_large)}")


COMMANDS: dict[str, Callable[[argparse.Namespace], None]] = {
    "build": build,
    "measure": measure,
    "check": check,
    "import": import_draft,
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
    checked = commands.add_parser("check")
    checked.add_argument("--draft", type=int, required=True)
    checked.add_argument("--office", required=True)
    imported = commands.add_parser("import")
    imported.add_argument("--draft", type=int, required=True)
    commands.add_parser("size")
    return found


def main(argv: Sequence[str] | None = None) -> None:
    arguments = parser().parse_args(argv)
    COMMANDS[arguments.command](arguments)


if __name__ == "__main__":
    main()

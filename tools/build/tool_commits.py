"""tool_commits.py WORK FACE BASES OFFICE COMMIT...: which commit of the build tools changes
the Arabic that `arabic_observed.py` gives one face. For each COMMIT, takes that commit's
`tools/build` into WORK, runs its `arabic_observed.py` on FACE (a face of step 2 of a build) with
BASES (the recipe's Arabic bases, REGULAR,BOLD) and OFFICE (the folder of the Office faces), as
that commit's `build.py` calls it (`--marks measured` where the step takes `--marks`), with
PYTHONHASHSEED=0, SOURCE_DATE_EPOCH=1 and no step cache, and compares the result with the
previous commit's by `draft_compare.py` (the code points and reached glyphs that draw otherwise)
and `shaping_compare.py` (the shaping samples that differ) of the checkout that runs it. A commit
whose Arabic step files (`arabic_observed.py` and the modules of this folder that it imports)
equal the previous commit's is not run. Prints one line for each commit: its subject, the run's
exit status and time, and the differences from the previous commit.

`uv run -q --no-project --python 3.14.7 --with-requirements tools/requirements.txt python3 -I -B
tools/build/tool_commits.py WORK FACE BASES OFFICE COMMIT...`
"""

import argparse
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
import time
from collections.abc import Sequence
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
STEP_FILES = (
    "arabic_observed.py",
    "arabic_dimensions.py",
    "arabic_ranges.py",
    "arabic_forms.py",
    "arabic_layout.py",
    "own_vdmx.py",
)
DRAWN = re.compile(r"differ (\d+),.*reached glyphs in both (\d+), differ (\d+)")
SHAPED = re.compile(r": (\d+) samples, (\d+) differ")


def tools_of(commit: str, work: str) -> str:
    """The folder of `commit`'s `tools/build` under WORK, extracted once."""
    folder = os.path.join(work, f"tools-{commit}")
    if not os.path.isdir(folder):
        archive = subprocess.run(
            ["git", "archive", commit, "tools/build"], check=True, capture_output=True
        ).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(folder, filter="data")
    return os.path.join(folder, "tools", "build")


def step_hash(tools: str) -> str:
    """The SHA-256 of a commit's Arabic step files."""
    digest = hashlib.sha256()
    for name in STEP_FILES:
        path = Path(tools, name)
        digest.update(name.encode() + (path.read_bytes() if path.exists() else b""))
    return digest.hexdigest()


def run_step(tools: str, out: str, face: str, bases: str, office: str) -> tuple[int, float]:
    """Runs one commit's Arabic step on FACE into OUT; returns the exit status and the time."""
    os.makedirs(out, exist_ok=True)
    script = os.path.join(tools, "arabic_observed.py")
    marks = ["--marks", "measured"] if '"--marks"' in Path(script).read_text() else []
    environment = {**os.environ, "PYTHONHASHSEED": "0", "SOURCE_DATE_EPOCH": "1"}
    environment.pop("COMPATIFONT_CACHE", None)
    start = time.monotonic()
    with open(os.path.join(out, "step.log"), "w") as log:
        done = subprocess.run(
            [sys.executable, "-I", "-B", script, out, bases, office, "--why", *marks, face],
            env=environment,
            stdout=subprocess.DEVNULL,
            stderr=log,
            check=False,
        )
    return done.returncode, time.monotonic() - start


def compared(script: str, old: str, new: str) -> str:
    """The standard output of a comparison script of this folder on OLD and NEW."""
    return subprocess.run(
        [sys.executable, "-I", "-B", os.path.join(HERE, script), old, new],
        capture_output=True,
        text=True,
        check=False,
    ).stdout


def drawn(old: str, new: str) -> str:
    """The code points and reached glyphs that differ between the faces of OLD and NEW."""
    output = compared("draft_compare.py", old, new)
    found = DRAWN.search(output)
    if not found:
        return output.strip()[-120:]
    return f"code points {found.group(1)}, reached glyphs {found.group(3)} of {found.group(2)}"


def shaped(old: str, new: str) -> str:
    """The shaping samples that differ between the faces of OLD and NEW."""
    output = compared("shaping_compare.py", old, new)
    found = SHAPED.findall(output)
    if not found:
        return output.strip()[-120:]
    return ", ".join(f"{differ} of {samples}" for samples, differ in found)


def subject_of(commit: str) -> str:
    """The subject line of a commit."""
    return subprocess.run(
        ["git", "log", "-1", "--format=%s", commit], capture_output=True, text=True, check=True
    ).stdout.strip()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("work")
    parser.add_argument("face")
    parser.add_argument("bases")
    parser.add_argument("office")
    parser.add_argument("commits", nargs="+")
    args = parser.parse_args(argv)
    face, bases, office = (os.path.abspath(path) for path in (args.face, args.bases, args.office))
    previous, previous_hash = None, None
    for commit in args.commits:
        tools = tools_of(commit, args.work)
        if step_hash(tools) == previous_hash:
            print(
                f"{commit} the Arabic step files are the previous commit's | {subject_of(commit)}"
            )
            continue
        out = os.path.join(args.work, f"out-{commit}")
        status, seconds = run_step(tools, out, face, bases, office)
        line = f"{commit} exit {status} {seconds:.0f} s"
        if status == 0 and previous is not None:
            line += f" | {drawn(previous, out)} | samples {shaped(previous, out)}"
        print(f"{line} | {subject_of(commit)}", flush=True)
        if status == 0:
            previous, previous_hash = out, step_hash(tools)
    return 0


if __name__ == "__main__":
    sys.exit(main())

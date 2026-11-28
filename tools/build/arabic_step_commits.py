"""arabic_step_commits.py WORK FACE BASES OFFICE COMMIT...: which commit of the build tools changes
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
tools/build/arabic_step_commits.py WORK FACE BASES OFFICE COMMIT...`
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

HERE = os.path.dirname(os.path.abspath(__file__))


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


STEP_FILES = (
    "arabic_observed.py",
    "arabic_dimensions.py",
    "arabic_ranges.py",
    "arabic_forms.py",
    "arabic_layout.py",
    "own_vdmx.py",
)


def step_hash(tools: str) -> str:
    """The SHA-256 of a commit's Arabic step files."""
    digest = hashlib.sha256()
    for name in STEP_FILES:
        path = os.path.join(tools, name)
        digest.update(name.encode() + (open(path, "rb").read() if os.path.exists(path) else b""))
    return digest.hexdigest()


def drawn(old: str, new: str) -> str:
    """The code points and reached glyphs that differ between the faces of OLD and NEW, by
    `draft_compare.py`."""
    done = subprocess.run(
        [sys.executable, "-I", "-B", os.path.join(HERE, "draft_compare.py"), old, new],
        capture_output=True,
        text=True,
        check=False,
    )
    found = re.search(r"differ (\d+),.*reached glyphs in both (\d+), differ (\d+)", done.stdout)
    if not found:
        return done.stdout.strip()[-120:]
    return f"code points {found.group(1)}, reached glyphs {found.group(3)} of {found.group(2)}"


def run_step(tools: str, out: str, face: str, bases: str, office: str) -> tuple[int, float]:
    """Runs one commit's Arabic step on FACE into OUT; returns the exit status and the time."""
    os.makedirs(out, exist_ok=True)
    script = os.path.join(tools, "arabic_observed.py")
    with open(script, encoding="utf-8") as file:
        marks = ["--marks", "measured"] if '"--marks"' in file.read() else []
    environment = {**os.environ, "PYTHONHASHSEED": "0", "SOURCE_DATE_EPOCH": "1"}
    environment.pop("COMPATIFONT_CACHE", None)
    start = time.monotonic()
    done = subprocess.run(
        [sys.executable, "-I", "-B", script, out, bases, office, "--why", *marks, face],
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=open(os.path.join(out, "step.log"), "w"),
        check=False,
    )
    return done.returncode, time.monotonic() - start


def differing(old: str, new: str) -> str:
    """The samples that differ between the faces of OLD and NEW, by `shaping_compare.py`."""
    done = subprocess.run(
        [sys.executable, "-I", "-B", os.path.join(HERE, "shaping_compare.py"), old, new],
        capture_output=True,
        text=True,
        check=False,
    )
    found = re.findall(r": (\d+) samples, (\d+) differ", done.stdout)
    return ", ".join(f"{b} of {a}" for a, b in found) if found else done.stdout.strip()[-120:]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("work")
    parser.add_argument("face")
    parser.add_argument("bases")
    parser.add_argument("office")
    parser.add_argument("commits", nargs="+")
    args = parser.parse_args(argv)
    face, bases, office = (os.path.abspath(p) for p in (args.face, args.bases, args.office))
    previous, previous_hash = None, None
    for commit in args.commits:
        subject = subprocess.run(
            ["git", "log", "-1", "--format=%s", commit], capture_output=True, text=True, check=True
        ).stdout.strip()
        tools = tools_of(commit, args.work)
        if step_hash(tools) == previous_hash:
            print(f"{commit} the Arabic step files are the previous commit's | {subject}", flush=True)
            continue
        out = os.path.join(args.work, f"out-{commit}")
        status, seconds = run_step(tools, out, face, bases, office)
        line = f"{commit} exit {status} {seconds:.0f} s"
        if status == 0 and previous is not None:
            line += f" | {drawn(previous, out)} | samples {differing(previous, out)}"
        print(f"{line} | {subject}", flush=True)
        if status == 0:
            previous, previous_hash = out, step_hash(tools)
    return 0


if __name__ == "__main__":
    sys.exit(main())

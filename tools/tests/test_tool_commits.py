import subprocess
from pathlib import Path

import pytest

import tool_commits

# A stand-in for a commit's Arabic step: it writes its arguments and fails when the face says so.
STEP = """import sys
from pathlib import Path
Path(sys.argv[1], "arguments.txt").write_text(" ".join(sys.argv[2:]))
sys.exit(3 if sys.argv[-1].endswith("bad.ttf") else 0)
"""


def git(folder: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(folder), *arguments], capture_output=True, text=True, check=True
    ).stdout.strip()


def test_takes_a_commits_build_tools_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repository, work = tmp_path / "repository", tmp_path / "work"
    (repository / "tools" / "build").mkdir(parents=True)
    (repository / "tools" / "build" / "arabic_observed.py").write_text("first\n")
    git(tmp_path, "init", "-q", str(repository))
    git(repository, "add", ".")
    git(repository, "-c", "user.name=a", "-c", "user.email=a@a", "commit", "-q", "-m", "feat: one")
    commit = git(repository, "rev-parse", "--short", "HEAD")
    monkeypatch.chdir(repository)
    tools = tool_commits.tools_of(commit, str(work))
    assert Path(tools, "arabic_observed.py").read_text() == "first\n"
    Path(tools, "arabic_observed.py").write_text("changed\n")
    assert Path(tool_commits.tools_of(commit, str(work)), "arabic_observed.py").read_text() == (
        "changed\n"
    )
    assert tool_commits.subject_of(commit) == "feat: one"


def test_the_step_hash_follows_the_step_files_only(tmp_path: Path) -> None:
    (tmp_path / "arabic_observed.py").write_text("one")
    first = tool_commits.step_hash(str(tmp_path))
    (tmp_path / "glyph_sheet.py").write_text("not a step file")
    assert tool_commits.step_hash(str(tmp_path)) == first
    (tmp_path / "arabic_forms.py").write_text("two")
    assert tool_commits.step_hash(str(tmp_path)) != first


@pytest.mark.parametrize(
    ("source", "marks"), [('parser.add_argument("--marks")\n', " --marks measured"), ("", "")]
)
def test_runs_the_step_as_the_commits_build_calls_it(
    tmp_path: Path, source: str, marks: str
) -> None:
    (tmp_path / "arabic_observed.py").write_text(STEP + "# " + source)
    out = tmp_path / "out"
    status, seconds = tool_commits.run_step(str(tmp_path), str(out), "face.ttf", "R,B", "office")
    assert (status, seconds >= 0) == (0, True)
    assert (out / "arguments.txt").read_text() == f"R,B office --why{marks} face.ttf"
    assert tool_commits.run_step(str(tmp_path), str(out), "bad.ttf", "R,B", "office")[0] == 3


def test_reads_the_counts_of_the_comparisons(monkeypatch: pytest.MonkeyPatch) -> None:
    outputs = {
        "draft_compare.py": "A.ttf: mapped 9 in both, equal 7, differ 2, only old 0, only new 0;"
        " reached glyphs in both 12, differ 5, only old 0\n",
        "shaping_compare.py": "A.ttf: 40 samples, 4 differ\nB.ttf: 30 samples, 0 differ\n",
    }
    monkeypatch.setattr(tool_commits, "compared", lambda script, old, new: outputs[script])
    assert tool_commits.drawn("old", "new") == "code points 2, reached glyphs 5 of 12"
    assert tool_commits.shaped("old", "new") == "4 of 40, 0 of 30"
    monkeypatch.setattr(tool_commits, "compared", lambda script, old, new: "no face\n")
    assert (tool_commits.drawn("old", "new"), tool_commits.shaped("old", "new")) == (
        "no face",
        "no face",
    )


def test_runs_a_comparison_script_of_its_folder(tmp_path: Path) -> None:
    for name in ("old", "new"):
        (tmp_path / name).mkdir()
    assert (
        tool_commits.compared("draft_compare.py", str(tmp_path / "old"), str(tmp_path / "new"))
        == ""
    )


def test_compares_each_run_with_the_previous_one_and_skips_unchanged_steps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    hashes = {"a": "1", "b": "1", "c": "2", "d": "3", "e": "4"}
    monkeypatch.setattr(tool_commits, "tools_of", lambda commit, work: commit)
    monkeypatch.setattr(tool_commits, "step_hash", lambda tools: hashes[tools])
    monkeypatch.setattr(
        tool_commits, "run_step", lambda tools, out, *_: (1 if tools == "d" else 0, 2.0)
    )
    monkeypatch.setattr(tool_commits, "drawn", lambda old, new: f"drawn {Path(old).name}")
    monkeypatch.setattr(tool_commits, "shaped", lambda old, new: f"shaped {Path(new).name}")
    monkeypatch.setattr(tool_commits, "subject_of", lambda commit: f"subject {commit}")
    tool_commits.main([str(tmp_path), "face.ttf", "R,B", "office", "a", "b", "c", "d", "e"])
    assert capsys.readouterr().out.splitlines() == [
        "a exit 0 2 s | subject a",
        "b the Arabic step files are the previous commit's | subject b",
        "c exit 0 2 s | drawn out-a | samples shaped out-c | subject c",
        "d exit 1 2 s | subject d",
        "e exit 0 2 s | drawn out-c | samples shaped out-e | subject e",
    ]

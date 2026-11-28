"""Tests of tools/fonts.py in a temporary Git repository, with a stand-in build script that
writes small faces with only a `name` table, so that no test reads a font file."""

import hashlib
import os
import re
import subprocess
import sys
import textwrap

import pytest

import fonts

STAND_IN = textwrap.dedent("""
    import hashlib, os, sys, tomllib

    def face(unique):
        text = unique.encode("utf-16-be")
        name = (0).to_bytes(2, "big") + (1).to_bytes(2, "big") + (18).to_bytes(2, "big")
        for value in (3, 1, 0x409, 3, len(text), 0):
            name += value.to_bytes(2, "big")
        name += text
        head = (0x10000).to_bytes(4, "big") + (1).to_bytes(2, "big") + bytes(6)
        entry = b"name" + bytes(4) + (28).to_bytes(4, "big") + len(name).to_bytes(4, "big")
        return head + entry + name

    args = sys.argv[1:]
    if "--cache" in args:
        at = args.index("--cache")
        os.makedirs(args[at + 1], exist_ok=True)
        open(os.path.join(args[at + 1], "used"), "w").close()
        del args[at : at + 2]
    if args[0] == "--measure":
        xtask, source, args = args[1], args[2], args[3:]
        os.makedirs(args[1])
        for recipe in args[6:]:
            device = os.path.join(os.path.dirname(recipe), "device")
            os.makedirs(device, exist_ok=True)
            with open(os.path.join(device, "Regular.deltas.tsv"), "w") as file:
                file.write(f"# source {source}\\n# epoch {args[3]}\\n")
        sys.exit(0)
    out, work, office, epoch, inputs, command, *recipes = args
    os.makedirs(out)
    os.makedirs(work)
    files, fonts = {}, []
    for recipe in recipes:
        with open(recipe, "rb") as file:
            font = tomllib.load(file)["font"]
        fonts.append((recipe, font))
        for style in ("Regular", "Bold", "Italic", "BoldItalic"):
            name = f"{font.replace(' ', '')}-{style}.ttf"
            data = face(f"7.06.1;{name}")
            with open(os.path.join(out, name), "wb") as file:
                file.write(data)
            files[name] = hashlib.sha256(data).hexdigest()
    lines = [f'epoch = {epoch}', f'command = "{command}"', "", "[inputs]"]
    lines += [f'"{p}" = "{o}"' for p, o in (pair.split("=") for pair in inputs.split(","))]
    lines += ["", "[files]"] + [f'"{name}" = "{sha}"' for name, sha in sorted(files.items())]
    for recipe, font in fonts:
        lines += ["", "[[fonts]]", f'recipe = "{recipe}"', f'font = "{font}"']
    with open(os.path.join(out, "BUILD.toml"), "w") as file:
        file.write("\\n".join(lines) + "\\n")
    with open(os.path.join(out, "SHA256SUMS"), "w") as file:
        file.write("".join(f"{sha}  {name}\\n" for name, sha in sorted(files.items())))
""")
# A stand-in of tools/cover.py: a cover that names its font.
COVER = textwrap.dedent("""
    import os, sys

    for font in sys.argv[1:]:
        os.makedirs(os.path.join("fonts", font), exist_ok=True)
        with open(os.path.join("fonts", font, "cover.svg"), "w") as file:
            file.write(f"<svg>{font}</svg>\\n")
""")
MEASURE = ["measure", "test-cf", "--office", "office", "--xtask", "xtask", "--source", "S 1"]


def git(*arguments: str) -> None:
    subprocess.run(["git", *arguments], check=True, capture_output=True)


@pytest.fixture
def repository(tmp_path, monkeypatch):
    """A repository with one recipe, the stand-in build script and its other inputs, committed."""
    monkeypatch.chdir(tmp_path)
    for variable, value in (("NAME", "Test"), ("EMAIL", "test@example.com")):
        monkeypatch.setenv(f"GIT_AUTHOR_{variable}", value)
        monkeypatch.setenv(f"GIT_COMMITTER_{variable}", value)
    monkeypatch.setattr(fonts, "PYTHON_COMMAND", [sys.executable, "-I", "-B"])
    files = {
        "bases/base/Base-Regular.ttf": "base",
        "bases/base/OFL.txt": "license",
        "fonts/test-cf/recipe.toml": 'font = "Test CF"\n',
        "tools/build/build.py": STAND_IN,
        "tools/cover.py": COVER,
        "tools/requirements.txt": "",
    }
    for path, text in files.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as file:
            file.write(text)
    os.makedirs("office")
    git("init", "-q")
    git("add", ".")
    git("commit", "-q", "-m", "inputs")
    return tmp_path


FOLDER = "fonts/test-cf"


def build(draft: int = 1) -> None:
    arguments = ["build", "test-cf", "--draft", str(draft), "--office", "office", "--epoch", "5"]
    fonts.main(arguments)


def test_builds_a_draft_into_the_fonts_folder_with_a_record_of_its_inputs(repository, capsys):
    os.makedirs(f"{FOLDER}/files")
    with open(f"{FOLDER}/files/TestCF-Old.ttf", "w") as file:
        file.write("old")
    build()
    record = fonts.read_record(FOLDER)
    assert record["epoch"] == 5
    assert record["command"] == "python3 tools/fonts.py build test-cf --draft 1 --epoch 5"
    assert set(record["inputs"]) == {*fonts.INPUTS, "fonts/test-cf/recipe.toml"}
    assert len(record["files"]) == 4
    assert sorted(os.listdir(FOLDER)) == [
        "BUILD.toml", "SHA256SUMS", "cover.svg", "files", "recipe.toml", "src"
    ]  # fmt: skip
    assert sorted(os.listdir(f"{FOLDER}/files")) == sorted(
        f"TestCF-{style}.ttf" for style in fonts.STYLES
    )
    with open(f"{FOLDER}/src/files.rs") as file:
        text = file.read()
    assert 'pub const VERSION: &str = "7.06.1";' in text
    assert 'include_bytes!("../files/TestCF-Regular.ttf")' in text
    with open(f"{FOLDER}/cover.svg") as file:
        assert file.read() == "<svg>test-cf</svg>\n"
    assert not os.path.exists("target/fonts/build-test-cf")
    out = capsys.readouterr().out
    assert "test-cf: 4 faces" in out
    assert "draft 1: test-cf" in out


def test_takes_the_time_of_the_build_when_no_epoch_is_given(repository):
    fonts.main(["build", "test-cf", "--draft", "1", "--office", "office"])
    assert fonts.read_record(FOLDER)["epoch"] > 0


def test_refuses_inputs_with_uncommitted_changes(repository):
    with open("fonts/test-cf/recipe.toml", "a") as file:
        file.write("# changed\n")
    with pytest.raises(SystemExit, match="uncommitted"):
        build()


def test_refuses_a_font_without_a_recipe(repository):
    with pytest.raises(SystemExit, match="no recipe"):
        fonts.main(["build", "other", "--draft", "1", "--office", "office"])


def test_stops_when_the_build_fails(repository, monkeypatch):
    monkeypatch.setattr(fonts, "PYTHON_COMMAND", [sys.executable, "-c", "raise SystemExit(3)"])
    with pytest.raises(SystemExit, match="the build failed: 3"):
        build()


def test_stops_with_gits_message_when_git_fails(repository):
    with pytest.raises(SystemExit, match="git rev-parse"):
        fonts.git("rev-parse", "HEAD:missing")


def test_measures_the_device_data_into_the_recipe_folder(repository, capsys):
    fonts.main(MEASURE)
    with open("fonts/test-cf/device/Regular.deltas.tsv") as file:
        assert file.read() == "# source S 1\n# epoch 0\n"
    assert "measured: test-cf" in capsys.readouterr().out


def test_measures_with_the_time_of_the_build_that_reads_the_data(repository):
    fonts.main([*MEASURE, "--epoch", "7"])
    with open("fonts/test-cf/device/Regular.deltas.tsv") as file:
        assert file.read() == "# source S 1\n# epoch 7\n"


def test_checks_a_font_by_building_it_again_from_its_record(repository, capsys):
    build()
    with open("fonts/test-cf/recipe.toml", "w") as file:
        file.write('font = "Changed CF"\n')
    fonts.main(["check", "test-cf", "--office", "office"])
    assert "test-cf: 6 files equal" in capsys.readouterr().out


def test_fails_the_check_of_a_font_whose_record_differs(repository, capsys):
    build()
    with open(f"{FOLDER}/SHA256SUMS", "a") as file:
        file.write("\n")
    os.makedirs("target/fonts/check-test-cf")
    with pytest.raises(SystemExit, match="the check failed"):
        fonts.main(["check", "test-cf", "--office", "office"])
    assert "test-cf: 1 of 6 files differ: SHA256SUMS" in capsys.readouterr().out


def test_fails_the_check_of_a_face_that_differs_from_its_record(repository, capsys):
    build()
    with open(f"{FOLDER}/files/TestCF-Regular.ttf", "ab") as file:
        file.write(b"\0")
    with pytest.raises(SystemExit, match="the check failed"):
        fonts.main(["check", "test-cf", "--office", "office"])
    assert "files/TestCF-Regular.ttf" in capsys.readouterr().out


def test_takes_the_device_data_of_every_font_as_inputs(repository):
    os.makedirs("fonts/test-cf/device")
    os.makedirs("fonts/no-recipe")
    with open("fonts/test-cf/device/Regular.deltas.tsv", "w") as file:
        file.write("data\n")
    git("add", ".")
    git("commit", "-q", "-m", "device")
    build()
    assert "fonts/test-cf/device" in fonts.read_record(FOLDER)["inputs"]


def test_finds_files_that_differ_from_the_record_or_that_only_the_rebuild_has(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "a").write_text("a")
    (tmp_path / "out" / "extra").write_text("x")
    digests = {"a": hashlib.sha256(b"b").hexdigest(), "gone": "0"}
    found = fonts.differences(str(tmp_path / "font"), str(tmp_path / "out"), digests)
    assert found == ["a", "gone", "BUILD.toml", "SHA256SUMS", "extra (new)"]


def test_refuses_to_place_a_build_that_lacks_a_face(repository, monkeypatch):
    monkeypatch.setattr(fonts, "STYLES", (*fonts.STYLES, "Black"))
    with pytest.raises(SystemExit, match=re.escape("lacks TestCF-Black.ttf")):
        build()


def test_reads_no_unique_name_from_a_face_without_one():
    face = (0x10000).to_bytes(4, "big") + bytes(8)
    with pytest.raises(SystemExit, match=re.escape("face.ttf: no unique name")):
        fonts.unique_name(face, "face.ttf")


def test_prints_the_size_of_each_font_crate(repository, capsys, monkeypatch):
    os.makedirs("fonts/other-cf")
    with open("fonts/other-cf/recipe.toml", "w") as file:
        file.write("")
    os.makedirs("fonts/test-cf/target/debug")
    os.makedirs("fonts/test-cf/device")
    with open("fonts/test-cf/Cargo.toml", "w") as file:
        file.write("x" * 10)
    for big in ("target/debug/big", "device/Regular.deltas.tsv"):
        with open(f"fonts/test-cf/{big}", "w") as file:
            file.write("x" * 100)
    fonts.main(["size"])
    assert "fonts/test-cf: 10 bytes, not built" in capsys.readouterr().out
    monkeypatch.setattr(fonts, "PACKAGE_LIMIT", 5)
    with pytest.raises(SystemExit, match=re.escape("above the 5 bytes of crates.io: test-cf")):
        fonts.main(["size"])


def test_lists_the_files_of_a_build_with_their_checksums():
    digest = hashlib.sha256(b"").hexdigest()
    text = fonts.files_rs("1.0", ["A-Regular.ttf"], {"A-Regular.ttf": digest})
    assert f'        "{digest}",' in text
    assert "pub const FILES: &[(&str, &[u8], &str)] = &[" in text
    assert "struct" not in text
    assert text.endswith("];\n")


def test_builds_and_measures_through_the_step_cache_of_target_by_default(repository, monkeypatch):
    monkeypatch.delenv("COMPATIFONT_CACHE", raising=False)
    build()
    assert os.path.exists("target/cache/used")
    os.remove("target/cache/used")
    fonts.main(MEASURE)
    assert os.path.exists("target/cache/used")


def test_takes_the_cache_from_the_option_or_the_environment(repository, monkeypatch):
    monkeypatch.setenv("COMPATIFONT_CACHE", "elsewhere")
    build()
    assert os.path.exists("elsewhere/used")
    fonts.main(["build", "test-cf", "--draft", "2", "--office", "office", "--cache", "chosen"])
    assert os.path.exists("chosen/used")


def test_builds_without_a_cache_with_no_cache_and_checks_without_one(repository, monkeypatch):
    monkeypatch.delenv("COMPATIFONT_CACHE", raising=False)
    fonts.main(["build", "test-cf", "--draft", "1", "--office", "office", "--no-cache"])
    fonts.main(["check", "test-cf", "--office", "office"])
    assert not os.path.exists("target/cache")

import os
import shutil
from pathlib import Path

import pytest

import cover

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_each_cover_is_the_one_that_the_tool_draws() -> None:
    fonts = cover.fonts_of(ROOT)
    assert fonts
    assert cover.write(fonts, ROOT, check=True) == []


def test_draws_each_script_that_the_font_has_and_credits_its_bases() -> None:
    text = cover.cover("arimo-cf", ROOT)
    assert text.startswith('<svg xmlns="http://www.w3.org/2000/svg"')
    assert "<title>Arimo CF</title>" in text
    assert "<text" not in text
    face = cover.Face(cover.regular_face("arimo-cf", ROOT))
    assert [name for name, sample in cover.SCRIPTS if face.draws(sample)] == [
        "Greek",
        "Cyrillic",
        "Hebrew",
        "Arabic",
    ]


def test_names_the_designer_and_the_maker_of_each_base() -> None:
    recipe = {
        "font": "Arimo CF",
        "base": {
            "name": "Arimo",
            "folder": "bases/arimo-22e482e2ce",
            "files": {"Arimo-Regular.ttf": ""},
        },
    }
    assert cover.credit(recipe, ROOT) == (
        "Arimo CF is drawn from Arimo (Steve Matteson, Monotype Imaging Inc.)."
    )


def test_wraps_the_credit_at_spaces() -> None:
    face = cover.Face(cover.regular_face("tinos-cf", ROOT))
    lines = cover.wrapped(face, " ".join(["word"] * 200), cover.CREDIT_SIZE)
    assert len(lines) > 1
    assert all(line.advance * line.size / face.upem <= cover.CREDIT_WIDTH for line in lines)
    assert cover.joined(face, [], cover.SMALL_SIZE).advance == 0


def copy(tmp_path: Path) -> str:
    faces = cover.FACES.format(font="arimo-cf")
    for part in (faces, "bases/arimo-22e482e2ce", "bases/mirza-1.0010g"):
        shutil.copytree(os.path.join(ROOT, part), tmp_path / part)
    recipe = os.path.join("fonts", "arimo-cf", "recipe.toml")
    shutil.copyfile(os.path.join(ROOT, recipe), tmp_path / recipe)
    return str(tmp_path)


def test_writes_a_cover_and_finds_one_that_differs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copy(tmp_path)
    monkeypatch.chdir(root)
    with pytest.raises(SystemExit, match="covers differ from the tool's: arimo-cf"):
        cover.main(["--check"])
    cover.main([])
    assert "arimo-cf: " in capsys.readouterr().out
    cover.main(["arimo-cf", "--check"])
    Path(cover.cover_path("arimo-cf", root)).write_text("<svg/>")
    with pytest.raises(SystemExit):
        cover.main(["--check"])


def test_needs_the_regular_face(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no Regular face"):
        cover.regular_face("missing-cf", str(tmp_path))

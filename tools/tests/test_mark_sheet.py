from pathlib import Path

import pytest
from faces import face
from PIL import Image

import mark_sheet


def colors_of(image: Image.Image) -> set[object]:
    return {color for _, color in image.getcolors(1 << 24) or []}


def test_draws_each_text_in_each_face_and_the_first_two_over_each_other(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = face(tmp_path / "first.ttf", 1000, {0x41: (100, 400, 0, 700), 0x42: None})
    second = face(tmp_path / "second.ttf", 1000, {0x41: (200, 500, 0, 700), 0x42: None})
    out = tmp_path / "sheet.png"
    mark_sheet.main([str(out), first, second, "--texts", "41", "41+42"])
    assert "2 texts in 2 faces" in capsys.readouterr().out
    image = Image.open(out).convert("RGB")
    colors = colors_of(image)
    assert image.size[1] == mark_sheet.TITLE + 2 * mark_sheet.HEIGHT
    assert {(255, 0, 0), (0, 0, 255), (0, 0, 0)} <= colors


def test_draws_one_face_without_an_overlay(tmp_path: Path) -> None:
    only = mark_sheet.Face(face(tmp_path / "only.ttf", 1000, {0x41: (100, 400, 0, 700)}))
    image = mark_sheet.sheet([only], ["41"])
    assert (255, 0, 0) not in colors_of(image)

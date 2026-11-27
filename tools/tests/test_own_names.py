from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTFont

import own_names


def test_maps_each_office_family_to_its_open_family_from_the_recipes(tmp_path: Path) -> None:
    for key, font, office in (("one", "One CF", "Office One"), ("two", "Two CF", "Office Two")):
        (tmp_path / key).mkdir()
        (tmp_path / key / "recipe.toml").write_text(f'font = "{font}"\noffice = "{office}"\n')
    (tmp_path / "plan").mkdir()
    (tmp_path / "plan" / "README.md").write_text("a font without a recipe yet\n")
    assert own_names.own_families(str(tmp_path)) == {"office one": "One CF", "office two": "Two CF"}


def test_reads_the_recipes_of_the_repository() -> None:
    assert own_names.OWN == {
        "arial": "Arimo CF",
        "calibri": "Celeborn CF",
        "times new roman": "Tinos CF",
    }


def test_needs_a_face() -> None:
    with pytest.raises(SystemExit):
        own_names.main(["own_names.py", "out", "office", "Arimo CF"])


def test_gives_a_face_the_open_family_and_the_office_version(tmp_path: Path, capsys: Any) -> None:
    office = tmp_path / "office"
    office.mkdir()
    face(office / "office.ttf", 2048, {0x41: (0, 10, 0, 10)})
    draft = face(tmp_path / "draft.ttf", 2048, {0x41: (0, 10, 0, 10)})
    own_names.main(["own_names.py", str(tmp_path / "out"), str(office), "Open Font", draft])
    font: Any = TTFont(tmp_path / "out" / "OpenFont-Regular.ttf")
    assert font["name"].getDebugName(1) == "Open Font"
    assert font["name"].getDebugName(6) == "OpenFont-Regular"
    assert capsys.readouterr().out.startswith("draft.ttf: Open Font Regular, OpenFont-Regular, ")


def test_needs_the_office_face_of_its_family_and_style(tmp_path: Path) -> None:
    draft = face(tmp_path / "draft.ttf", 2048, {0x41: (0, 10, 0, 10)})
    with pytest.raises(SystemExit, match="no Office face"):
        own_names.main(["own_names.py", str(tmp_path / "out"), str(tmp_path / "out"), "X", draft])

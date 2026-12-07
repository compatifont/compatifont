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
        "aptos": "Intos CF",
        "aptos display": "Intos Display CF",
        "arial": "Arimo CF",
        "arial black": "Arimo Black CF",
        "arial narrow": "Arimo Narrow CF",
        "calibri": "Celeborn CF",
        "cambria": "Caladea CF",
        "cambria math": "Caladea Math CF",
        "comic sans ms": "Comic Relief CF",
        "courier new": "Curunír CF",
        "dengxian": "Noto Clean SC CF",
        "georgia": "Gelasio CF",
        "leelawadee ui": "Plumeria CF",
        "malgun gothic": "Noto Sans KR CF",
        "microsoft jhenghei": "Noto Sans TC CF",
        "microsoft yahei": "Noto Sans SC CF",
        "ms gothic": "Noto Gothic JP CF",
        "ms mincho": "Noto Serif JP CF",
        "nirmala ui": "Noto Indic CF",
        "pmingliu": "Noto Serif TC CF",
        "segoe ui": "Sindar CF",
        "simhei": "Noto Hei SC CF",
        "simsun": "Noto Serif SC CF",
        "tahoma": "Tulkas CF",
        "times new roman": "Tinos CF",
        "yu gothic": "Noto Sans JP CF",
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


def test_gives_every_face_the_highest_version_of_its_office_family(tmp_path: Path) -> None:
    office = tmp_path / "office"
    office.mkdir()
    for name, style, version in (("r.ttf", "Regular", "6.99"), ("b.ttf", "Bold", "6.98")):
        path = face(office / name, 2048, {0x41: (0, 10, 0, 10)})
        font: Any = TTFont(path)
        font["name"].setName(style, 2, 3, 1, 0x409)
        font["name"].setName(f"Version {version}", 5, 3, 1, 0x409)
        font.save(path)
    found = own_names.family_versions(own_names.own_vdmx.office_faces(str(office)))
    assert found == {next(iter(found)): "6.99"}

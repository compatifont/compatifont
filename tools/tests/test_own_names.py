from pathlib import Path

import pytest

import own_names


def test_maps_each_office_family_to_its_open_family_from_the_recipes(tmp_path: Path) -> None:
    for key, font, office in (("one", "One CF", "Office One"), ("two", "Two CF", "Office Two")):
        (tmp_path / key).mkdir()
        (tmp_path / key / "recipe.toml").write_text(f'font = "{font}"\noffice = "{office}"\n')
    (tmp_path / "plan").mkdir()
    (tmp_path / "plan" / "README.md").write_text("a font without a recipe yet\n")
    assert own_names.own_families(str(tmp_path)) == {"office one": "One CF", "office two": "Two CF"}


def test_reads_the_recipes_of_the_repository() -> None:
    assert own_names.OWN == {"arial": "Arimo CF", "times new roman": "Tinos CF"}


def test_needs_a_face() -> None:
    with pytest.raises(SystemExit):
        own_names.main(["own_names.py", "out", "office", "Arimo CF"])

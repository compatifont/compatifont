from pathlib import Path

import pytest
from faces import face, variable_face

import stroke_weight


def test_solves_wght_from_geometric_stroke_thickness(tmp_path: Path) -> None:
    # Variable bar grows linearly from width 40 (wght=100) to 240 (wght=900).
    # Target bar has width 140 -> exact geometric stroke-thickness match is wght=500.
    vf = variable_face(tmp_path / "var.ttf", em=1000, thin=40, bold=240)
    target = face(tmp_path / "target.ttf", 1000, {0x41: (100, 240, 0, 700)})
    best, target_sw, matched_sw = stroke_weight.solve_weight(target, vf, "A", size=120)
    assert 485 <= best <= 515
    assert abs(matched_sw - target_sw) / target_sw < 0.05


def test_clamps_to_axis_bounds_and_handles_cli(tmp_path: Path) -> None:
    vf = variable_face(tmp_path / "var.ttf", em=1000, thin=40, bold=240)
    very_thin = face(tmp_path / "thin.ttf", 1000, {0x41: (100, 115, 0, 700)})
    very_thick = face(tmp_path / "thick.ttf", 1000, {0x41: (100, 450, 0, 700)})
    assert stroke_weight.solve_weight(very_thin, vf, "A", size=100)[0] == 100
    assert stroke_weight.solve_weight(very_thick, vf, "A", size=100)[0] == 900

    lines: list[str] = []
    rc = stroke_weight.main(
        [very_thin, vf, "--text", "A", "--axis", "wdth=100", "--scale", "1.0", "--size", "100"],
        write=lines.append,
    )
    assert rc == 0
    assert lines[0].startswith("wght=100\t")


def test_rejects_bad_axis_arguments_and_variable_fonts_without_wght(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="expected TAG=VAL"):
        stroke_weight.parse_fixed_axes(["bad"])
    with pytest.raises(SystemExit, match="invalid number"):
        stroke_weight.parse_fixed_axes(["wdth=abc"])
    with pytest.raises(SystemExit, match="no `fvar` table"):
        stroke_weight.wght_bounds(Path(face(tmp_path / "static.ttf", 1000, {})).read_bytes())


def test_gives_the_stroke_of_a_static_face(tmp_path: Path) -> None:
    # A static bar as wide as the target's gives the target's stroke, with its weight class.
    target = face(tmp_path / "target.ttf", 1000, {0x41: (100, 240, 0, 700)})
    static = face(tmp_path / "static.ttf", 1000, {0x41: (100, 240, 0, 700)})
    weight, target_sw, matched_sw = stroke_weight.solve_weight(target, static, "A", size=100)
    assert weight == 400
    assert abs(matched_sw - target_sw) / target_sw < 0.01

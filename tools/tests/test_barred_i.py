"""Tests for `tools/build/barred_i.py` and `--barred-i` in `tools/build/outline_check.py`."""

from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTFont

import barred_i
import outline_check


def _write_test_font(
    path: Path, italic_angle: float = 0.0, slant_run: int = 0, weight: int = 400
) -> Path:
    face(
        path,
        2048,
        {
            0x0049: (200, 400, 0, 1500),  # barless I stem (w=200, h=1500)
            0x0054: (0, 1200, 0, 1500),  # T (replaced below with proper T contour)
            0x0130: (200, 400, 0, 1500),  # İ (stem + dot above)
            0x038A: (500, 700, 0, 1500),  # Ί (stem + tonos on left overlapping top bar)
            0x0132: (200, 400, 0, 1500),  # Ĳ (stem + J on right)
            0x0041: (100, 900, 0, 1500),  # untouched letter
        },
    )
    font: Any = TTFont(path)
    font["post"].italicAngle = italic_angle
    if "OS/2" in font:
        font["OS/2"].usWeightClass = weight
    glyf = font["glyf"]
    cmap = font.getBestCmap()

    def stem(x0: int, x1: int) -> list[tuple[int, int, int]]:
        return [
            (x0, 0, 1),
            (x0 + slant_run, 1500, 1),
            (x1 + slant_run, 1500, 1),
            (x1, 0, 1),
        ]

    # T with horizontal bar thickness 180 (1500 - 1320)
    t_contour = [
        (0, 1500, 1),
        (1200, 1500, 1),
        (1200, 1320, 1),
        (700, 1320, 1),
        (700, 0, 1),
        (500, 0, 1),
        (500, 1320, 1),
        (0, 1320, 1),
    ]
    glyf[cmap[0x0054]] = barred_i.glyph_from_contours([t_contour])
    glyf[cmap[0x0049]] = barred_i.glyph_from_contours([stem(200, 400)])
    dot = [(220, 1650, 1), (220, 1850, 1), (380, 1850, 1), (380, 1650, 1)]
    glyf[cmap[0x0130]] = barred_i.glyph_from_contours([stem(200, 400), dot])
    tonos = [(250, 1280, 1), (250, 1620, 1), (450, 1620, 1), (450, 1280, 1)]
    glyf[cmap[0x038A]] = barred_i.glyph_from_contours([tonos, stem(500, 700)])
    j_bar = [(550, 0, 1), (550, 1500, 1), (950, 1500, 1), (950, 0, 1)]
    glyf[cmap[0x0132]] = barred_i.glyph_from_contours([stem(200, 400), j_bar])
    for name in glyf.keys():
        glyf[name].recalcBounds(glyf)
    font.save(path)
    return path


def test_barred_i_upright_and_outline_check(tmp_path: Path) -> None:
    office_path = tmp_path / "office.ttf"
    face(office_path, 2048, {0x0049: (100, 700, 0, 1500)})  # crossbar width 600
    draft_path = _write_test_font(tmp_path / "Draft-Regular.ttf")

    out_dir = tmp_path / "out"
    barred_i.main(
        [
            str(out_dir),
            str(office_path),
            str(draft_path),
            "--characters",
            "U+0049,U+0130,U+038A,U+0132,U+0406",
        ]
    )
    out_face = out_dir / "Draft-Regular.ttf"
    tsv = out_dir / "Draft-Regular.ttf.barred-i.tsv"
    built: Any = TTFont(out_face)
    cmap = built.getBestCmap()

    # Plain I becomes a 12-point barred I-beam spanning x=0..600 with bar_h=150 (0.75 * 200)
    i_contours = outline_check.drawn(built, cmap[0x0049])
    assert len(i_contours) == 1 and len(i_contours[0]) == 12
    xs = [p[0] for p in i_contours[0]]
    ys = sorted({p[1] for p in i_contours[0]})
    assert (min(xs), max(xs)) == (0, 600)
    assert ys == [0, 150, 1350, 1500]

    # Dot above on İ stays untouched; tonos on Ί shifted left to clear top bar; J on Ĳ shifted right
    idot_contours = outline_check.drawn(built, cmap[0x0130])
    assert len(idot_contours) == 2 and idot_contours[1] == [
        (220, 1650, 1),
        (220, 1850, 1),
        (380, 1850, 1),
        (380, 1650, 1),
    ]
    iotatonos = outline_check.drawn(built, cmap[0x038A])
    tonos_xmax = max(p[0] for p in iotatonos[0])
    bar_xmin = min(p[0] for p in iotatonos[1])
    assert tonos_xmax < bar_xmin  # tonos clears top crossbar on the left

    ij_contours = outline_check.drawn(built, cmap[0x0132])
    bar_xmax = max(p[0] for p in ij_contours[0])
    j_xmin = min(p[0] for p in ij_contours[1])
    assert j_xmin > bar_xmax  # J clears crossbars on the right

    # outline_check --barred-i passes cleanly
    lines: list[str] = []
    with pytest.raises(SystemExit) as ok_exit:
        outline_check.main(
            [str(out_face), str(draft_path), "--barred-i", str(tsv)], write=lines.append
        )
    assert ok_exit.value.code == 0
    assert "'barred capital I passes': 4" in lines[0]

    # Tamper with one corner -> outline_check --barred-i fails
    tampered = tmp_path / "Tampered.ttf"
    built["glyf"][cmap[0x0049]].coordinates[0] = (-50, 0)
    built.save(tampered)
    fail_lines: list[str] = []
    with pytest.raises(SystemExit) as fail_exit:
        outline_check.main(
            [str(tampered), str(draft_path), "--barred-i", str(tsv)], write=fail_lines.append
        )
    assert fail_exit.value.code == 1


def test_barred_i_italic_slant(tmp_path: Path) -> None:
    office_path = tmp_path / "office-Italic.ttf"
    face(office_path, 2048, {0x0049: (0, 946, 0, 1500)})
    of: Any = TTFont(office_path)
    of["post"].italicAngle = -13.0
    of.save(office_path)

    draft_path = _write_test_font(tmp_path / "Draft-Italic.ttf", italic_angle=-11.0, slant_run=291)
    out_dir = tmp_path / "out"
    barred_i.main([str(out_dir), str(office_path), str(draft_path), "--characters", "U+0049"])
    built: Any = TTFont(out_dir / "Draft-Italic.ttf")
    cmap = built.getBestCmap()
    pts = outline_check.drawn(built, cmap[0x0049])[0]
    assert len(pts) == 12
    # Top-left x exceeds bottom-left x by slant_run (291); italic bar_h = round(200 * 0.72) = 144
    assert pts[5][0] - pts[0][0] == 291
    assert sorted({p[1] for p in pts}) == [0, 144, 1356, 1500]

    # Bold uses 0.69 * stem_w = 138
    bold_path = _write_test_font(tmp_path / "Draft-Bold.ttf", weight=700)
    barred_i.main([str(out_dir), str(office_path), str(bold_path), "--characters", "U+0049"])
    bold_built: Any = TTFont(out_dir / "Draft-Bold.ttf")
    bold_pts = outline_check.drawn(bold_built, bold_built.getBestCmap()[0x0049])[0]
    assert sorted({p[1] for p in bold_pts}) == [0, 138, 1362, 1500]

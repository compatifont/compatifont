"""Tests for `tools/build/rule_bars.py` and `--bars` in `tools/build/outline_check.py`."""

import math
from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTFont

import outline_check
import rule_bars


def _make_font(
    path: Path,
    characters: dict[int, tuple[int, int, int, int] | None],
    italic_angle: float = 0.0,
    shared_pair: tuple[int, int] | None = None,
) -> Path:
    face(path, 2048, characters)
    font: Any = TTFont(path)
    font["post"].italicAngle = italic_angle
    if shared_pair is not None:
        src, dst = shared_pair
        cmap = font.getBestCmap()
        for subtable in font["cmap"].tables:
            if subtable.isUnicode() and src in subtable.cmap:
                subtable.cmap[dst] = cmap[src]
    font.save(path)
    return path


def test_apply_bars_upright_italic_math_and_shared_glyph(tmp_path: Path) -> None:
    office_path = _make_font(
        tmp_path / "office-Italic.ttf",
        {
            0x005F: (-202, 1136, -300, -180),
            0x2013: (157, 1189, 572, 732),
            0x2212: (263, 1499, 572, 732),
            0x2014: None,
        },
        italic_angle=-13.0,
    )
    # In the draft face, U+2013 and U+2212 share one glyph so cloning is exercised.
    draft_path = _make_font(
        tmp_path / "Draft-Italic.ttf",
        {
            0x005F: (-20, 1044, -483, -340),
            0x2013: (100, 924, 489, 633),
            0x0041: (10, 400, 0, 700),
        },
        italic_angle=-13.0,
        shared_pair=(0x2013, 0x2212),
    )

    out_dir = tmp_path / "out"
    rule_bars.main(
        [
            str(out_dir),
            str(office_path),
            str(draft_path),
            "--characters",
            "U+005F,U+2013-U+2014,U+2212,U+2015",
        ]
    )
    out_face = out_dir / "Draft-Italic.ttf"
    bars_tsv = out_dir / "Draft-Italic.ttf.bars.tsv"
    assert out_face.is_file()
    assert bars_tsv.is_file()

    built: Any = TTFont(out_face)
    cmap = built.getBestCmap()
    assert cmap is not None
    assert cmap[0x2013] != cmap[0x2212]  # shared glyph cloned before replacing

    # Underscore is sheared by 13 degrees: round(120 * tan(13°)) = 28
    dx_under = round(120 * math.tan(math.radians(13.0)))
    assert dx_under == 28
    assert outline_check.drawn(built, cmap[0x005F]) == [
        [(-202, -300, 1), (-174, -180, 1), (1136, -180, 1), (1108, -300, 1)]
    ]
    assert built["hmtx"][cmap[0x005F]][1] == -202

    # Math minus (category Sm) stays upright (dx = 0) even on italic faces
    assert outline_check.drawn(built, cmap[0x2212]) == [
        [(263, 572, 1), (263, 732, 1), (1499, 732, 1), (1499, 572, 1)]
    ]

    # Unlisted letter stays untouched
    assert outline_check.drawn(built, cmap[0x0041]) == [
        [(10, 0, 1), (10, 700, 1), (400, 700, 1), (400, 0, 1)]
    ]

    # outline_check --bars passes cleanly on the built face
    lines: list[str] = []
    with pytest.raises(SystemExit) as ok_exit:
        outline_check.main(
            [str(out_face), str(draft_path), "--bars", str(bars_tsv)], write=lines.append
        )
    assert ok_exit.value.code == 0
    assert "pure geometric bar passes': 3" in lines[0]

    # Tamper with one bar corner -> outline_check --bars must fail!
    tampered_path = tmp_path / "Tampered-Italic.ttf"
    built["glyf"][cmap[0x005F]].coordinates[1] = (-160, -180)
    built.save(tampered_path)
    fail_lines: list[str] = []
    with pytest.raises(SystemExit) as fail_exit:
        outline_check.main(
            [str(tampered_path), str(draft_path), "--bars", str(bars_tsv)], write=fail_lines.append
        )
    assert fail_exit.value.code == 1
    assert any(f"fails: {cmap[0x005F]}" in ln for ln in fail_lines)


def test_upright_bars_and_narrow_clamp() -> None:
    assert rule_bars.slant_dx(0x005F, width=1000, height=120, italic_angle=0.0) == 0
    assert rule_bars.slant_dx(0x2212, width=1000, height=160, italic_angle=-13.0) == 0
    assert rule_bars.slant_dx(0x005F, width=10, height=120, italic_angle=-13.0) == 0
    assert rule_bars.bar_contour(0, 10, 100, 20, 0) == [
        (0, 10, 1),
        (0, 20, 1),
        (100, 20, 1),
        (100, 10, 1),
    ]

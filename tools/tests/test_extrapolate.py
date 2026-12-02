"""Tests for `tools/build/extrapolate.py`."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pathops
import pytest
from faces import face, variable_face
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphComponent
from fontTools.varLib import build as build_var

import extrapolate


def _box_contours(pen: TTGlyphPen, x0: int, x1: int, y0: int, y1: int, ccw: bool = False) -> None:
    pts = (
        [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if ccw
        else [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    )
    pen.moveTo(pts[0])
    for pt in pts[1:]:
        pen.lineTo(pt)
    pen.closePath()


def _curve_glyph(x0: int, x1: int, y0: int, y1: int) -> Any:
    """A simple glyph with quadratic off-curve points (including consecutive off-curves)."""
    pen = TTGlyphPen(None)
    mx = (x0 + x1) // 2
    pen.moveTo((mx, y0))
    pen.qCurveTo((x0, y0), (x0, y1), (mx, y1))
    pen.qCurveTo((x1, y1), (x1, y0), (mx, y0))
    pen.closePath()
    return pen.glyph()


def _make_master(
    path: Path,
    glyph_builders: dict[str, Any],
    advances: dict[str, int],
    composites: dict[str, list[tuple[str, int, int]]] | None = None,
) -> Path:
    order = [".notdef", *glyph_builders.keys(), *(composites or {}).keys()]
    fb = FontBuilder(2048, isTTF=True)
    fb.setupGlyphOrder(order)
    cmap = {0x41 + i: name for i, name in enumerate(order[1:])}
    fb.setupCharacterMap(cmap)
    glyf: dict[str, Any] = {".notdef": TTGlyphPen(None).glyph(), **glyph_builders}
    for name, parts in (composites or {}).items():
        comp_glyph = TTGlyphPen(None).glyph()
        comp_glyph.numberOfContours = -1
        comp_glyph.components = []
        for gname, dx, dy in parts:
            c = GlyphComponent()
            c.glyphName, c.x, c.y, c.flags = gname, dx, dy, 0x0002
            comp_glyph.components.append(c)
        glyf[name] = comp_glyph
    fb.setupGlyf(glyf)
    metrics = {".notdef": (600, 0), **{n: (advances.get(n, 1000), 0) for n in order[1:]}}
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1800, descent=-400)
    fb.setupNameTable({"familyName": "Syn", "styleName": "Regular"})
    fb.setupOS2(
        sTypoAscender=1600,
        sTypoDescender=-400,
        sTypoLineGap=100,
        usWinAscent=1800,
        usWinDescent=400,
    )
    fb.setupPost()
    fb.font.save(path)
    return path


def _build_two_master_vf(
    tmp_path: Path,
    m400: dict[str, Any],
    m700: dict[str, Any],
    adv400: dict[str, int],
    adv700: dict[str, int],
    composites: dict[str, list[tuple[str, int, int]]] | None = None,
) -> Path:
    from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor

    p400 = _make_master(tmp_path / "m400.ttf", m400, adv400, composites)
    p700 = _make_master(tmp_path / "m700.ttf", m700, adv700, composites)
    doc = DesignSpaceDocument()
    doc.addAxis(AxisDescriptor(tag="wght", name="Weight", minimum=400, default=400, maximum=700))
    doc.addSource(SourceDescriptor(path=str(p400), location={"Weight": 400}))
    doc.addSource(SourceDescriptor(path=str(p700), location={"Weight": 700}))
    vf, _, _ = build_var(doc)
    out = tmp_path / "Syn-VF.ttf"
    vf.save(out)
    return out


def test_parses_formats_and_validates_extrapolation_spec() -> None:
    spec = extrapolate.Extrapolation.parse("wght:400:700:1.93:2.05:1.16:1.04")
    assert spec == extrapolate.Extrapolation("wght", 400, 700, 1.93, 2.05, 1.16, 1.04)
    assert spec.format_spec() == "wght:400:700:1.93:2.05:1.16:1.04"
    assert spec.reference_t == 1.0
    from_tbl = extrapolate.Extrapolation.from_table(
        {"axis": "wght", "from": 400, "to": 700, "tx": -0.5, "ty": -0.4, "sx": 1.0, "sy": 1.0}
    )
    assert from_tbl.reference_t == 0.0
    for bad in (
        "wght:400:700",
        "wg:400:700:2:2:1:1",
        "wght:abc:700:2:2:1:1",
        "wght:400:400:2:2:1:1",
        "wght:400:700:2:2:0:1",
        "wght:400:700:2:2:1:-1",
    ):
        with pytest.raises(SystemExit, match="--extrapolate"):
            extrapolate.Extrapolation.parse(bad)


def test_extrapolates_heavier_and_lighter_with_composites_and_curves(tmp_path: Path) -> None:
    def rect(x0: int, x1: int, y0: int, y1: int) -> Any:
        pen = TTGlyphPen(None)
        _box_contours(pen, x0, x1, y0, y1)
        return pen.glyph()

    vf_path = _build_two_master_vf(
        tmp_path,
        m400={"stem": rect(100, 300, 0, 1400), "oval": _curve_glyph(100, 900, 0, 1000)},
        m700={"stem": rect(50, 350, 0, 1400), "oval": _curve_glyph(50, 950, 0, 1000)},
        adv400={"stem": 400, "oval": 1000, "comp": 1000},
        adv700={"stem": 400, "oval": 1000, "comp": 1000},
        composites={"comp": [("stem", 100, 50)]},
    )
    # Push heavier: width 200->300; at tx=2.0 width=400, sx=1.2 -> 480; sy=1.05 -> 1470.
    heavy, guarded = extrapolate.extrapolate_font(
        TTFont(vf_path), extrapolate.Extrapolation("wght", 400, 700, 2.0, 2.0, 1.2, 1.05)
    )
    assert guarded == []
    stem = heavy["glyf"]["stem"]
    assert stem.xMax - stem.xMin == 480
    assert stem.yMax == 1470
    assert heavy["hmtx"]["stem"][0] == 480
    comp = heavy["glyf"]["comp"].components[0]
    assert (comp.x, comp.y) == (120, 53)
    assert heavy["hhea"].ascent == round(1800 * 1.05)

    # Push lighter: tx=-0.5 shrinks stem width from 200 to 150.
    light, guarded_light = extrapolate.extrapolate_font(
        TTFont(vf_path), extrapolate.Extrapolation("wght", 400, 700, -0.5, -0.5, 1.0, 1.0)
    )
    assert guarded_light == []
    assert light["glyf"]["stem"].xMax - light["glyf"]["stem"].xMin == 150


def test_topology_guard_prevents_closed_hole_and_fused_gap(tmp_path: Path) -> None:
    # Glyph 1 ("ring"): outer box + inner hole that shrinks from 200 wide (400) to 100 wide (700).
    # At tx=2.5 the hole width would become -50 (closed!).
    def ring(inset_x: int) -> Any:
        pen = TTGlyphPen(None)
        _box_contours(pen, 100, 900, 0, 1000, ccw=False)
        _box_contours(pen, inset_x, 1000 - inset_x, 300, 700, ccw=True)
        return pen.glyph()

    # Glyph 2 ("hook"): C-like open ring with a right gap of 200 (400) shrinking to 100 (700).
    # At tx=2.5 the arms collide across the gap, turning 1 contour into 2 (fused gap).
    def c_shape(gap_half: int) -> Any:
        pen = TTGlyphPen(None)
        pts = [
            (100, 0),
            (100, 1000),
            (900, 1000),
            (900, 500 + gap_half),
            (700, 500 + gap_half),
            (700, 800),
            (300, 800),
            (300, 200),
            (700, 200),
            (700, 500 - gap_half),
            (900, 500 - gap_half),
            (900, 0),
        ]
        pen.moveTo(pts[0])
        for pt in pts[1:]:
            pen.lineTo(pt)
        pen.closePath()
        return pen.glyph()

    vf_path = _build_two_master_vf(
        tmp_path,
        m400={"ring": ring(400), "hook": c_shape(100)},
        m700={"ring": ring(450), "hook": c_shape(50)},
        adv400={"ring": 1000, "hook": 1000},
        adv700={"ring": 1000, "hook": 1000},
    )
    out, guarded = extrapolate.extrapolate_font(
        TTFont(vf_path), extrapolate.Extrapolation("wght", 400, 700, 2.5, 2.5, 1.0, 1.0)
    )
    assert set(guarded) == {"ring", "hook"}
    assert out["glyf"]["ring"].numberOfContours == 2
    assert out["glyf"]["hook"].numberOfContours == 1


def test_area_inversion_guard_prevents_backwards_master_thinning(tmp_path: Path) -> None:
    def bar(height: int) -> Any:
        pen = TTGlyphPen(None)
        _box_contours(pen, 0, 1000, -height, 0)
        return pen.glyph()

    # Like Arimo's underscore: bold master (80) is thinner than regular (130).
    vf_path = _build_two_master_vf(
        tmp_path,
        m400={"underscore": bar(130)},
        m700={"underscore": bar(80)},
        adv400={"underscore": 1000},
        adv700={"underscore": 1000},
    )
    out, guarded = extrapolate.extrapolate_font(
        TTFont(vf_path), extrapolate.Extrapolation("wght", 400, 700, 2.0, 2.0, 1.0, 1.0)
    )
    assert guarded == ["underscore"]
    g = out["glyf"]["underscore"]
    assert g.yMax - g.yMin >= 76


def test_strips_dust_contours_and_handles_all_offcurve_start() -> None:
    # All off-curve contour (TrueType implied start midpoint)
    pts = np.array([[0, 0], [0, 200], [200, 200], [200, 0]], dtype=np.float64)
    path = extrapolate.coords_to_path(pts, [3], [0, 0, 0, 0])
    assert len(list(path.contours)) == 1
    # Last point on-curve, first off-curve
    path2 = extrapolate.coords_to_path(pts, [3], [0, 1, 0, 1])
    assert len(list(path2.contours)) == 1
    # Dust stripping keeps big contour and removes tiny 4x4 speck
    dirty = pathops.Path()
    dirty.moveTo(0, 0)
    dirty.lineTo(0, 500)
    dirty.lineTo(500, 500)
    dirty.lineTo(500, 0)
    dirty.close()
    dirty.moveTo(600, 0)
    dirty.lineTo(600, 4)
    dirty.lineTo(604, 4)
    dirty.lineTo(604, 0)
    dirty.close()
    clean, count = extrapolate._strip_dust(dirty, 500.0)
    assert count == 1
    assert len(list(clean.contours)) == 1


def test_wide_glyph_width_normalization_prevents_over_expansion(tmp_path: Path) -> None:
    def box_glyph(x0: int, x1: int) -> Any:
        pen = TTGlyphPen(None)
        _box_contours(pen, x0, x1, 0, 1000)
        return pen.glyph()

    # Wide glyph grows +200u between masters; single stem grows +100u.
    vf_path = _build_two_master_vf(
        tmp_path,
        m400={"wide": box_glyph(100, 1100), "stem": box_glyph(100, 290)},
        m700={"wide": box_glyph(100, 1300), "stem": box_glyph(100, 390)},
        adv400={"wide": 1200, "stem": 500},
        adv700={"wide": 1400, "stem": 500},
    )
    out, _ = extrapolate.extrapolate_font(
        TTFont(vf_path), extrapolate.Extrapolation("wght", 400, 700, 2.0, 2.0, 1.0, 1.0)
    )
    wide = out["glyf"]["wide"]
    stem = out["glyf"]["stem"]
    # Wide glyph caps growth to MAX_WIDTH_GROWTH_EM_RATIO (~31u) instead of +200u, centered at 700.
    assert 1225 <= wide.xMax - wide.xMin <= 1235
    assert abs((wide.xMin + wide.xMax) / 2 - 700) <= 1
    # Single-stem glyph keeps full extrapolation (190 + 2.0 * 100 = 390) centered at bold's center.
    assert stem.xMax - stem.xMin == 390


def test_preserves_contour_edge_monotonicity() -> None:
    # Models Arimo's `2` inner arch: x increases along pt 0..2 and stays vertically tangent across
    # pt 2..4 in the reference master, while extrapolation overshoots pt 0..1 past pt 2..4 in x
    # and flips pt 2 past pt 3 in y.
    ref = np.array(
        [[690.0, 869.0], [720.0, 908.0], [750.0, 985.0], [750.0, 1022.0], [750.0, 1114.0]],
        dtype=np.float64,
    )
    ext = np.array(
        [[767.0, 1030.0], [758.0, 1045.0], [730.0, 1061.0], [730.0, 1046.0], [730.0, 1115.0]],
        dtype=np.float64,
    )
    flags = [1, 0, 0, 1, 0]
    extrapolate._preserve_monotonicity(ext, ref, [4], flags)
    # Monotonic order along x and y is restored AND the vertical tangent pt 2..4 stays aligned.
    assert ext[0, 0] <= ext[1, 0] + 1e-6 <= ext[2, 0] + 2e-6
    assert abs(ext[2, 0] - ext[3, 0]) <= 1e-4
    assert abs(ext[3, 0] - ext[4, 0]) <= 1e-4
    assert ext[2, 1] <= ext[3, 1] + 1e-6


def test_per_codepoint_keep_and_scale_x_overrides(tmp_path: Path) -> None:
    def box(x0: int, x1: int, y0: int = 0, y1: int = 1000) -> Any:
        pen = TTGlyphPen(None)
        _box_contours(pen, x0, x1, y0, y1)
        return pen.glyph()

    # Order puts A=0x41, B=0x42, C=0x43 via _make_master's cmap assignment.
    vf_path = _build_two_master_vf(
        tmp_path,
        m400={"A": box(100, 300), "B": box(100, 300), "C": box(100, 500)},
        m700={"A": box(50, 350), "B": box(50, 350), "C": box(50, 550)},
        adv400={"A": 400, "B": 400, "C": 600},
        adv700={"A": 400, "B": 400, "C": 600},
    )
    table = {
        "axis": "wght",
        "from": 400,
        "to": 700,
        "tx": 2.0,
        "ty": 2.0,
        "sx": 1.1,
        "sy": 1.0,
        "keep_start": ["U+0041"],
        "keep_end": ["U+0042"],
        "scale_x": {"U+0043": 0.5},
    }
    spec = extrapolate.Extrapolation.from_table(table)
    roundtripped = extrapolate.Extrapolation.parse(spec.format_spec())
    assert roundtripped == spec
    out, _ = extrapolate.extrapolate_font(TTFont(vf_path), roundtripped)
    # A kept at start (width 200, unscaled horizontally), B kept at end (width 300 * 1.1 = 330),
    # C extrapolated (400 -> 500 -> 600, * 1.1 = 660) then scaled by 0.5 -> 330.
    assert out["glyf"]["A"].xMax - out["glyf"]["A"].xMin == 200
    assert out["glyf"]["B"].xMax - out["glyf"]["B"].xMin == 330
    assert out["glyf"]["C"].xMax - out["glyf"]["C"].xMin == 330
    for bad in (
        "wght:400:700:2:2:1:1;badclause",
        "wght:400:700:2:2:1:1;unknown=0041",
        "wght:400:700:2:2:1:1;keep_start=ZZZZ",
        "wght:400:700:2:2:1:1;scale_x=0041",
        "wght:400:700:2:2:1:1;scale_x=0041*-1",
    ):
        with pytest.raises(SystemExit, match="--extrapolate"):
            extrapolate.Extrapolation.parse(bad)


def test_advance_fit_scales_wide_glyphs_and_reads_advances(tmp_path: Path) -> None:
    def box(x0: int, x1: int, y0: int = 0, y1: int = 1000) -> Any:
        pen = TTGlyphPen(None)
        _box_contours(pen, x0, x1, y0, y1)
        return pen.glyph()

    # A=0x41 (wide, shrinks for target_adv < ref_adv), B=0x42 (uncapped), C=0x43 (keep_start).
    vf_path = _build_two_master_vf(
        tmp_path,
        m400={"A": box(100, 1100), "B": box(100, 600), "C": box(100, 900)},
        m700={"A": box(100, 1120), "B": box(100, 720), "C": box(100, 920)},
        adv400={"A": 1200, "B": 700, "C": 1000},
        adv700={"A": 1200, "B": 800, "C": 1000},
    )
    adv_face = face(
        tmp_path / "office.ttf",
        2048,
        {0x41: (0, 800, 0, 1000), 0x42: (0, 800, 0, 1000), 0x43: (0, 600, 0, 1000)},
    )
    font_adv: Any = TTFont(adv_face)
    font_adv["hmtx"]["u0041"] = (900, 0)
    font_adv["hmtx"]["u0042"] = (900, 0)
    font_adv["hmtx"]["u0043"] = (600, 0)
    font_adv.save(adv_face)
    advs = extrapolate.read_advances(adv_face)
    assert advs[0x41] == 900 and advs[0x43] == 600
    spec = extrapolate.Extrapolation.from_table(
        {
            "axis": "wght",
            "from": 400,
            "to": 700,
            "tx": 2.0,
            "ty": 2.0,
            "sx": 1.1,
            "sy": 1.0,
            "advance_fit": True,
            "keep_start": ["U+0043"],
            "uncapped_width": ["U+0042"],
        }
    )
    assert extrapolate.Extrapolation.parse(spec.format_spec()) == spec
    out, _ = extrapolate.extrapolate_font(TTFont(vf_path), spec, advs)
    # A shrinks to fit 900 advance; B keeps uncapped growth (500 + 2*120 = 740, *1.1 = 814);
    # C (keep_start, width 800) fits into 600 advance.
    assert out["glyf"]["A"].xMax - out["glyf"]["A"].xMin < 900
    assert out["glyf"]["B"].xMax - out["glyf"]["B"].xMin >= 800
    assert out["glyf"]["C"].xMax - out["glyf"]["C"].xMin <= 605


def test_refuses_non_variable_font(tmp_path: Path) -> None:
    static = face(tmp_path / "static.ttf", 2048, {0x41: (0, 100, 0, 700)})
    spec = extrapolate.Extrapolation("wght", 400, 700, 2.0, 2.0, 1.1, 1.0)
    with pytest.raises(SystemExit, match="not a variable font"):
        extrapolate.extrapolate_font(TTFont(static), spec)
    vf = variable_face(tmp_path / "var.ttf", em=1000, thin=40, bold=240)
    font = TTFont(vf)
    extrapolated, _ = extrapolate.extrapolate_font(
        font, extrapolate.Extrapolation("wght", 100, 900, 1.25, 1.25, 1.0, 1.0)
    )
    assert "STAT" not in extrapolated
    assert extrapolated["glyf"]["u0041"].xMax > 340

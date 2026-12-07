"""Tests for `tools/build/wdth_fit.py` and `--wdth-fit` in `base_faces.py` / `outline_check.py`."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphComponent
from fontTools.varLib import build as build_var

import base_faces
import outline_check
import wdth_fit


def _hollow_bar(x0: int, x1: int, y0: int, y1: int, stroke: int) -> Any:
    """Simple hollow rectangle glyph (outer CW, inner CCW) with controlled width and stroke."""
    pen = TTGlyphPen(None)
    outer = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    pen.moveTo(outer[0])
    for pt in outer[1:]:
        pen.lineTo(pt)
    pen.closePath()
    ix0, ix1 = x0 + stroke, x1 - stroke
    iy0, iy1 = y0 + stroke, y1 - stroke
    if ix1 > ix0 and iy1 > iy0:
        inner = [(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)]
        pen.moveTo(inner[0])
        for pt in inner[1:]:
            pen.lineTo(pt)
        pen.closePath()
    return pen.glyph()


def _build_master(
    path: Path,
    wdth: float,
    wght: float,
    include_gsub: bool = True,
) -> Path:
    """Synthetic 1000-UPEM master whose glyph widths scale with `wdth` and strokes with `wght`."""
    w_scale = wdth / 100.0
    stroke = round((45 + (wght - 400.0) * 0.12) * (0.7 + 0.3 * w_scale))
    glyphs: dict[str, Any] = {
        ".notdef": TTGlyphPen(None).glyph(),
        "A": _hollow_bar(40, round(40 + 480 * w_scale), 0, 700, stroke),
        "B": _hollow_bar(40, round(40 + 620 * w_scale), 0, 700, stroke),
        "C": _hollow_bar(40, round(40 + 500 * w_scale), 0, 700, stroke),
        "A.alt": _hollow_bar(40, round(40 + 480 * w_scale), 100, 700, stroke),
        "mark": _hollow_bar(100, 260, 760, 860, max(20, stroke // 2)),
    }
    comp = TTGlyphPen(None).glyph()
    comp.numberOfContours = -1
    c1, c2 = GlyphComponent(), GlyphComponent()
    c1.glyphName, c1.x, c1.y, c1.flags = "A", 0, 0, 0x0002
    c2.glyphName, c2.x, c2.y, c2.flags = "A", round(520 * w_scale), 0, 0x0002
    comp.components = [c1, c2]
    glyphs["AA"] = comp

    order = [".notdef", "A", "B", "C", "A.alt", "mark", "AA"]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({0x0041: "A", 0x0042: "B", 0x0043: "C", 0x0301: "mark", 0x0044: "AA"})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({name: (600, 0) for name in order})
    fb.setupHorizontalHeader(ascent=900, descent=-200)
    fb.setupNameTable({"familyName": "SynVar", "styleName": "Regular"})
    fb.setupOS2(
        sTypoAscender=800, sTypoDescender=-200, sTypoLineGap=0, usWinAscent=900, usWinDescent=200
    )
    fb.setupPost()
    if include_gsub:
        addOpenTypeFeaturesFromString(fb.font, "feature ccmp { sub A by A.alt; } ccmp;")
    fb.font.save(path)
    return path


def _build_two_axis_vf(tmp_path: Path) -> Path:
    """Builds a 2-axis (`wdth` 62.5..100, `wght` 400..700) TrueType variable font."""
    m_reg = _build_master(tmp_path / "m_100_400.ttf", 100.0, 400.0)
    m_nar = _build_master(tmp_path / "m_62_400.ttf", 62.5, 400.0)
    m_bld = _build_master(tmp_path / "m_100_700.ttf", 100.0, 700.0)
    m_nb = _build_master(tmp_path / "m_62_700.ttf", 62.5, 700.0)

    ds = DesignSpaceDocument()
    for tag, name, lo, default, hi in (
        ("wdth", "Width", 62.5, 100.0, 100.0),
        ("wght", "Weight", 400.0, 400.0, 700.0),
    ):
        ax = AxisDescriptor()
        ax.tag, ax.name, ax.minimum, ax.default, ax.maximum = tag, name, lo, default, hi
        ds.addAxis(ax)
    for path, wdth, wght in (
        (m_reg, 100.0, 400.0),
        (m_nar, 62.5, 400.0),
        (m_bld, 100.0, 700.0),
        (m_nb, 62.5, 700.0),
    ):
        src = SourceDescriptor()
        src.path = str(path)
        src.location = {"Width": wdth, "Weight": wght}
        ds.addSource(src)
    vf, _, _ = build_var(ds)
    out = tmp_path / "SynVar[wdth,wght].ttf"
    vf.save(out)
    return out


def _build_office(tmp_path: Path) -> Path:
    """Synthetic 2048-UPEM Office reference: A is wider (+20%), B is narrower (-18%), C matches."""
    fb = FontBuilder(2048, isTTF=True)
    order = [".notdef", "A", "B", "C", "mark", "AA"]
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({0x0041: "A", 0x0042: "B", 0x0043: "C", 0x0301: "mark", 0x0044: "AA"})
    glyphs: dict[str, Any] = {
        ".notdef": TTGlyphPen(None).glyph(),
        "A": _hollow_bar(80, 80 + round(480 * 2.048 * 1.20), 0, 1400, 110),
        "B": _hollow_bar(80, 80 + round(620 * 2.048 * 0.82), 0, 1400, 110),
        "C": _hollow_bar(80, 80 + round(500 * 2.048), 0, 1400, 110),
        "mark": _hollow_bar(100, 500, 1500, 1700, 60),
        "AA": _hollow_bar(80, 2000, 0, 1400, 110),
    }
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({name: (1200, 0) for name in order})
    fb.setupHorizontalHeader(ascent=1800, descent=-400)
    fb.setupNameTable({"familyName": "Office", "styleName": "Regular"})
    fb.setupOS2(
        sTypoAscender=1600, sTypoDescender=-400, sTypoLineGap=0, usWinAscent=1800, usWinDescent=400
    )
    fb.setupPost()
    out = tmp_path / "office.ttf"
    fb.font.save(out)
    return out


def test_fit_basis_header_round_trip() -> None:
    basis = wdth_fit.FitBasis(w0=100.0, w_narrow=62.5, g0=480.0, g_step=580.0)
    assert wdth_fit.FitBasis.parse_header(basis.header()) == basis
    with pytest.raises(ValueError, match="bad basis token"):
        wdth_fit.FitBasis.parse_header("# basis broken")


def test_fit_font_widens_slims_skips_marks_propagates_alts_and_replays(tmp_path: Path) -> None:
    vf_path = _build_two_axis_vf(tmp_path)
    office_path = _build_office(tmp_path)

    fitted, lines = wdth_fit.fit_font(
        str(vf_path), str(office_path), 1.0, {"wdth": 100, "wght": 480}
    )
    record_path = tmp_path / "fit.wdth-fit.tsv"
    record_path.write_text("\n".join(lines) + "\n")

    basis, entries = wdth_fit.read_fit_record(str(record_path))
    assert basis.w0 == 100.0
    assert basis.g0 == 480.0
    assert "A" in entries and entries["A"][0] > 100.0  # widened
    assert entries["A"][1] < 480.0  # weight reduced to hold stroke thickness flat
    assert "B" in entries and entries["B"][0] < 100.0  # slimmed
    assert entries["B"][1] > 480.0  # weight boosted to hold stroke thickness flat
    assert "C" not in entries  # within 4% tolerance -> untouched
    assert "mark" not in entries  # combining mark -> untouched
    assert entries["A.alt"] == entries["A"]  # GSUB single-subst alternate propagated

    # Replay reproduces exact saved coordinates at UPEM 1000
    saved_path = tmp_path / "fitted.ttf"
    fitted.save(saved_path)
    saved = TTFont(saved_path)
    replayed = wdth_fit.replay_font(str(vf_path), str(record_path), target_upem=1000)
    for gname in ("A", "B", "C", "A.alt", "mark"):
        assert list(saved["glyf"][gname].coordinates) == list(replayed["glyf"][gname].coordinates)
    # Composite AA x-offset was updated identically
    assert fitted["glyf"]["AA"].components[1].x == replayed["glyf"]["AA"].components[1].x


def test_base_faces_and_outline_check_wdth_fit(tmp_path: Path) -> None:
    vf_path = _build_two_axis_vf(tmp_path)
    office_path = _build_office(tmp_path)
    out_dir = tmp_path / "prepared"

    rc = base_faces.main(
        [
            str(out_dir),
            str(tmp_path),
            "SynVar",
            "--axes",
            "Regular=wdth:100,wght:480",
            "--wdth-fit",
            f"Regular,1.0,{office_path}",
            f"Regular={vf_path.name}",
        ]
    )
    assert rc == 0
    face_path = out_dir / "SynVar-Regular.ttf"
    tsv_path = out_dir / "SynVar-Regular.ttf.wdth-fit.tsv"
    assert face_path.is_file() and tsv_path.is_file()

    # Build a minimal draft borrowing A, B, A.alt from face_path and check with outline_check
    draft_path = tmp_path / "draft.ttf"
    base_path = tmp_path / "base.ttf"
    face_font: Any = TTFont(face_path)
    face_font.save(base_path)
    face_font["glyf"]["A"].coordinates.translate((30, 0))
    face_font["glyf"]["A"].recalcBounds(face_font["glyf"])
    face_font.save(draft_path)

    borrowed_tsv = tmp_path / "borrowed.tsv"
    borrowed_tsv.write_text("A\t0041\tSynVar\tA\t1.0\t30\nB\t0042\tSynVar\tB\t1.0\t0\n")

    lines: list[str] = []
    with pytest.raises(SystemExit) as exc:
        outline_check.main(
            [
                str(draft_path),
                str(base_path),
                "--borrowed",
                str(borrowed_tsv),
                "--font",
                "SynVar",
                str(vf_path),
                "1.0",
                "--wdth-fit",
                "SynVar",
                str(tsv_path),
            ],
            write=lines.append,
        )
    assert exc.value.code == 0

    # Tamper with one coordinate of A -> outline_check must fail!
    tampered: Any = TTFont(draft_path)
    x0, y0 = tampered["glyf"]["A"].coordinates[0]
    tampered["glyf"]["A"].coordinates[0] = (x0 + 25, y0)
    tampered.save(draft_path)
    with pytest.raises(SystemExit) as exc2:
        outline_check.main(
            [
                str(draft_path),
                str(base_path),
                "--borrowed",
                str(borrowed_tsv),
                "--font",
                "SynVar",
                str(vf_path),
                "1.0",
                "--wdth-fit",
                "SynVar",
                str(tsv_path),
            ],
            write=lambda _: None,
        )
    assert exc2.value.code == 1


def test_topology_guard_rejects_inverted_contour() -> None:
    base_g = _hollow_bar(0, 400, 0, 500, 40)
    inverted = _hollow_bar(0, 400, 0, 500, 40)
    # Flip outer contour orientation (CW -> CCW)
    pts = list(inverted.coordinates)
    pts[:4] = list(reversed(pts[:4]))
    for i, pt in enumerate(pts):
        inverted.coordinates[i] = pt
    assert wdth_fit._topology_ok(base_g, base_g)
    assert not wdth_fit._topology_ok(base_g, inverted)


def test_parse_wdth_fit_and_missing_fvar_errors(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        base_faces.parse_wdth_fit("BadStyle,1.0,/tmp/x")
    with pytest.raises(SystemExit):
        base_faces.parse_wdth_fit("Regular:bad,1.0,/tmp/x")
    with pytest.raises(SystemExit):
        base_faces.parse_wdth_fit("Regular,notanumber,/tmp/x")
    style, (factor, path, bounds) = base_faces.parse_wdth_fit("Bold:260:490:lig,0.967,/tmp/x")
    assert style == "Bold"
    assert factor == pytest.approx(0.967)
    assert path == "/tmp/x"
    assert bounds == wdth_fit.FitBounds(wdth_max=260.0, wght_min=490.0, fit_ligatures=True)
    with pytest.raises(SystemExit):
        base_faces.parse_wdth_fit("Bold:260:490:bogus,0.967,/tmp/x")
    office_path = _build_office(tmp_path)
    with pytest.raises(SystemExit, match="no fvar"):
        wdth_fit.fit_font(str(office_path), str(office_path), 1.0, {"wdth": 100, "wght": 400})
    bad_tsv = tmp_path / "empty.tsv"
    bad_tsv.write_text("")
    with pytest.raises(ValueError, match="missing"):
        wdth_fit.read_fit_record(str(bad_tsv))


def test_fit_font_respects_custom_wdth_max_and_wght_min(tmp_path: Path) -> None:
    vf_path = _build_two_axis_vf(tmp_path)
    office_path = _build_office(tmp_path)
    _, default_lines = wdth_fit.fit_font(
        str(vf_path), str(office_path), 1.0, {"wdth": 100, "wght": 480}
    )
    _, tight_lines = wdth_fit.fit_font(
        str(vf_path),
        str(office_path),
        1.0,
        {"wdth": 100, "wght": 480},
        bounds=wdth_fit.FitBounds(wdth_max=110.0, wght_min=475.0),
    )
    def_map = {
        ln.split("\t")[0]: (float(ln.split("\t")[2]), float(ln.split("\t")[3]))
        for ln in default_lines[1:]
    }
    tight_map = {
        ln.split("\t")[0]: (float(ln.split("\t")[2]), float(ln.split("\t")[3]))
        for ln in tight_lines[1:]
    }
    assert def_map["A"][0] > tight_map["A"][0]
    assert tight_map["A"][0] <= 110.0
    assert tight_map["A"][1] >= 475.0


def test_fit_font_fits_gsub_ligatures(tmp_path: Path) -> None:
    def make_master(path: Path, wdth: float, wght: float) -> Path:
        w_scale = wdth / 100.0
        stroke = round((45 + (wght - 400.0) * 0.12) * (0.7 + 0.3 * w_scale))
        glyphs = {
            ".notdef": TTGlyphPen(None).glyph(),
            "A": _hollow_bar(40, round(40 + 480 * w_scale), 0, 700, stroke),
            "B": _hollow_bar(40, round(40 + 480 * w_scale), 0, 700, stroke),
            "AB": _hollow_bar(40, round(40 + 600 * w_scale), 0, 700, stroke),
        }
        order = [".notdef", "A", "B", "AB"]
        fb = FontBuilder(1000, isTTF=True)
        fb.setupGlyphOrder(order)
        fb.setupCharacterMap({0x0041: "A", 0x0042: "B"})
        fb.setupGlyf(glyphs)
        fb.setupHorizontalMetrics({n: (700, 0) for n in order})
        fb.setupHorizontalHeader(ascent=900, descent=-200)
        fb.setupNameTable({"familyName": "LigVar", "styleName": "Regular"})
        fb.setupOS2(
            sTypoAscender=800,
            sTypoDescender=-200,
            sTypoLineGap=0,
            usWinAscent=900,
            usWinDescent=200,
        )
        fb.setupPost()
        addOpenTypeFeaturesFromString(fb.font, "feature liga { sub A B by AB; } liga;")
        fb.font.save(path)
        return path

    ds = DesignSpaceDocument()
    for tag, name, lo, default, hi in (
        ("wdth", "Width", 62.5, 100.0, 100.0),
        ("wght", "Weight", 400.0, 400.0, 700.0),
    ):
        axis = AxisDescriptor()
        axis.tag, axis.name, axis.minimum, axis.default, axis.maximum = tag, name, lo, default, hi
        ds.addAxis(axis)
    for w, g, nm in ((100, 400, "r"), (62.5, 400, "n"), (100, 700, "b"), (62.5, 700, "nb")):
        src = SourceDescriptor()
        src.path = str(make_master(tmp_path / f"lm_{nm}.ttf", w, g))
        src.location = {"Width": w, "Weight": g}
        ds.addSource(src)
    vf_path = tmp_path / "lig_vf.ttf"
    vf, _, _ = build_var(ds)
    vf.save(vf_path)

    off_path = tmp_path / "lig_office.ttf"
    off_fb = FontBuilder(1000, isTTF=True)
    off_fb.setupGlyphOrder([".notdef", "A", "B", "AB"])
    off_fb.setupCharacterMap({0x0041: "A", 0x0042: "B"})
    off_fb.setupGlyf(
        {
            ".notdef": TTGlyphPen(None).glyph(),
            "A": _hollow_bar(40, 520, 0, 700, 45),
            "B": _hollow_bar(40, 520, 0, 700, 45),
            "AB": _hollow_bar(40, 940, 0, 700, 45),
        }
    )
    off_fb.setupHorizontalMetrics({n: (980, 0) for n in (".notdef", "A", "B", "AB")})
    off_fb.setupHorizontalHeader(ascent=900, descent=-200)
    off_fb.setupNameTable({"familyName": "LigOff", "styleName": "Regular"})
    off_fb.setupOS2(
        sTypoAscender=800, sTypoDescender=-200, sTypoLineGap=0, usWinAscent=900, usWinDescent=200
    )
    off_fb.setupPost()
    addOpenTypeFeaturesFromString(off_fb.font, "feature liga { sub A B by AB; } liga;")
    off_fb.font.save(off_path)

    _, lines = wdth_fit.fit_font(
        str(vf_path),
        str(off_path),
        1.0,
        {"wdth": 100, "wght": 480},
        bounds=wdth_fit.FitBounds(wdth_max=200.0, fit_ligatures=True),
    )
    rec = {ln.split("\t")[0]: float(ln.split("\t")[2]) for ln in lines[1:]}
    assert "AB" in rec and rec["AB"] > 130.0

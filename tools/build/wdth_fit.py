"""wdth_fit.py: 2-axis (`wdth`, `wght`) constant-stroke per-glyph width fitting for borrowed
variable fonts.

For a variable font with both `wdth` and `wght` axes (such as `NotoSansThaiLooped[wdth,wght].ttf`),
adjusting `wdth` alone changes stroke thickness (narrowing thins strokes; widening thickens them).
Using three linear basis masters instantiated from the variable font — `M_base(w0, g0)`,
`M_narrow(w_min, g0)` and `M_weight(w0, g_step)` — this module measures the unhinted stroke
thickness sensitivities `dS/dwdth` and `dS/dwght`, derives the constant-stroke compensation slope
`alpha = -(dS/dwdth) / (dS/dwght)`, and solves `(wdth, wght)` per base non-combining glyph whose
scaled ink width differs from the Office glyph's ink width by more than `WIDTH_TOLERANCE` (4%).

Every fitted glyph's outline is the exact linear combination of the three basis masters at its
recorded `(wdth, wght)`, clamped to safe axis bounds (`WDTH_BOUNDS`, `WGHT_BOUNDS`), with a
contour-topology guard that eases back toward `(w0, g0)` if a contour collapses or inverts. Fitted
coordinates are propagated to GSUB single-substitution alternates (such as Thai tail-less `.less`
forms) and recorded in a `.wdth-fit.tsv` sidecar so `outline_check.py --wdth-fit` replays the exact
linear basis from the variable font and verifies every glyph.
"""

from __future__ import annotations

import copy
import io
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import uharfbuzz as hb
from fontTools.misc.roundTools import otRound
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

DROPPED_TABLES = (
    "GPOS",
    "GSUB",
    "GDEF",
    "kern",
    "vhea",
    "vmtx",
    "hdmx",
    "LTSH",
    "VDMX",
    "fpgm",
    "prep",
    "cvt ",
)
DEFAULT_SIZE = 220
WIDTH_TOLERANCE = 0.04
WDTH_BOUNDS = (70.0, 136.0)
WGHT_BOUNDS = (250.0, 850.0)
WGHT_STEP = 100.0
MIN_CONTOUR_AREA = 100.0
GUARD_STEPS = 8
MAX_SAMPLE_LETTERS = 48
UPEM = 2048


def stroke_thickness(
    font_bytes: bytes, text: str, size: int = DEFAULT_SIZE, scale: float = 1.0
) -> float:
    """Mean geometric stroke thickness (`2 * area / perimeter`) across the unique glyphs of `text`
    rendered isolated on an unhinted raster at `size * scale` pixels per em."""
    render_size = max(16, round(size * scale))
    face = ImageFont.truetype(io.BytesIO(font_bytes), render_size)
    cell = int(size * 1.4)
    origin = (int(size * 0.2), int(size * 0.15))
    area = 0.0
    perimeter = 0.0
    for char in dict.fromkeys(text):
        image = Image.new("L", (cell, cell), 255)
        ImageDraw.Draw(image).text(origin, char, font=face, fill=0)
        ink = (255 - np.array(image, dtype=np.uint8)) > 127
        pixels = int(ink.sum())
        if pixels == 0:
            continue
        inner = ink[1:-1, 1:-1]
        eroded = inner & ink[:-2, 1:-1] & ink[2:, 1:-1] & ink[1:-1, :-2] & ink[1:-1, 2:]
        area += pixels
        perimeter += int(inner.sum() - eroded.sum())
    return 2.0 * area / max(perimeter, 1.0)


@dataclass(frozen=True)
class FitBounds:
    """Axis clamp bounds for 2-axis `(wdth, wght)` fitting."""

    wdth_min: float = WDTH_BOUNDS[0]
    wdth_max: float = WDTH_BOUNDS[1]
    wght_min: float = WGHT_BOUNDS[0]
    wght_max: float = WGHT_BOUNDS[1]
    fit_ligatures: bool = False


@dataclass(frozen=True)
class FitBasis:
    """Axis coordinates of the three linear basis masters used for 2-axis fitting."""

    w0: float
    w_narrow: float
    g0: float
    g_step: float

    def header(self) -> str:
        """Formats the `# basis ...` header line of a `.wdth-fit.tsv` record."""
        return (
            f"# basis w0={self.w0:.4f} w_narrow={self.w_narrow:.4f} "
            f"g0={self.g0:.4f} g_step={self.g_step:.4f}"
        )

    @classmethod
    def parse_header(cls, line: str) -> FitBasis:
        """Parses a `# basis ...` header line back into a `FitBasis`."""
        tokens = line.removeprefix("# basis ").split()
        values: dict[str, float] = {}
        for token in tokens:
            key, sep, raw = token.partition("=")
            if not sep:
                raise ValueError(f"bad basis token {token!r}")
            values[key] = float(raw)
        return cls(
            w0=values["w0"],
            w_narrow=values["w_narrow"],
            g0=values["g0"],
            g_step=values["g_step"],
        )


def _axis_range(font: Any, tag: str) -> tuple[float, float]:  # noqa: ANN401
    """Returns `(minValue, maxValue)` for `tag` in `font['fvar']`, or exits if missing."""
    if "fvar" not in font:
        raise SystemExit(f"wdth_fit: font has no fvar table (needs {tag} axis)")
    for axis in font["fvar"].axes:
        if axis.axisTag == tag:
            return float(axis.minValue), float(axis.maxValue)
    raise SystemExit(f"wdth_fit: variable font lacks {tag!r} axis")


def _instantiate(vf_bytes: bytes, wdth: float, wght: float) -> Any:  # noqa: ANN401
    """Instantiates `vf_bytes` at `(wdth, wght)` as a static TTFont."""
    font: Any = TTFont(io.BytesIO(vf_bytes))
    return instantiateVariableFont(font, {"wdth": wdth, "wght": wght}, inplace=True)


def _ink_width(font: Any, glyph_name: str) -> float:  # noqa: ANN401
    """Ink bounding-box width of `glyph_name` in font units, or 0 without ink."""
    pen = BoundsPen(font.getGlyphSet())
    font.getGlyphSet()[glyph_name].draw(pen)
    if pen.bounds is None:
        return 0.0
    return float(pen.bounds[2] - pen.bounds[0])


def _stroke_of(font: Any, text: str, scale: float) -> float:  # noqa: ANN401
    """Unhinted mean stroke thickness of `font` on `text` at `scale`."""
    stripped: Any = copy.deepcopy(font)
    for tag in DROPPED_TABLES:
        if tag in stripped:
            del stripped[tag]
    buf = io.BytesIO()
    stripped.save(buf)
    return stroke_thickness(buf.getvalue(), text, scale=scale)


def _contour_areas(glyph: Any) -> list[float]:  # noqa: ANN401
    """Signed shoelace area of each contour in a simple `glyf` glyph."""
    if glyph.numberOfContours <= 0:
        return []
    coords = glyph.coordinates
    areas: list[float] = []
    start = 0
    for end in glyph.endPtsOfContours:
        pts = [coords[i] for i in range(start, end + 1)]
        total = 0.0
        count = len(pts)
        for i in range(count):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % count]
            total += x0 * y1 - x1 * y0
        areas.append(0.5 * total)
        start = end + 1
    return areas


def _topology_ok(base_glyph: Any, candidate: Any) -> bool:  # noqa: ANN401
    """Checks that significant contours keep their count and orientation."""
    base_areas = _contour_areas(base_glyph)
    cand_areas = _contour_areas(candidate)
    if len(base_areas) != len(cand_areas):
        return False
    for a0, a1 in zip(base_areas, cand_areas, strict=True):
        if abs(a0) < MIN_CONTOUR_AREA:
            continue
        if abs(a1) < MIN_CONTOUR_AREA or (a0 > 0) != (a1 > 0):
            return False
    return True


def _blend_simple(
    base_glyph: Any,  # noqa: ANN401
    narrow_glyph: Any,  # noqa: ANN401
    weight_glyph: Any,  # noqa: ANN401
    uw: float,
    ug: float,
) -> Any:  # noqa: ANN401
    """Linearly combines three point-compatible simple glyphs at `(uw, ug)`."""
    glyph: Any = copy.deepcopy(base_glyph)
    coords = glyph.coordinates
    b_coords, n_coords, w_coords = (
        base_glyph.coordinates,
        narrow_glyph.coordinates,
        weight_glyph.coordinates,
    )
    for i in range(len(coords)):
        bx, by = b_coords[i]
        nx, ny = n_coords[i]
        wx, wy = w_coords[i]
        coords[i] = (
            otRound(bx + uw * (nx - bx) + ug * (wx - bx)),
            otRound(by + uw * (ny - by) + ug * (wy - by)),
        )
    return glyph


def _compatible_simple(gb: Any, gn: Any, gw: Any) -> bool:  # noqa: ANN401
    """Whether all three master glyphs are point-compatible simple glyphs."""
    return (
        not gb.isComposite()
        and not gn.isComposite()
        and not gw.isComposite()
        and gb.numberOfContours > 0
        and len(gb.coordinates) == len(gn.coordinates) == len(gw.coordinates)
    )


def _single_subst_alternates(font: Any) -> dict[str, list[str]]:  # noqa: ANN401
    """Maps each glyph name to any GSUB SingleSubst alternate glyph names."""
    alts: dict[str, list[str]] = {}
    if "GSUB" not in font or font["GSUB"].table.LookupList is None:
        return alts
    for lookup in font["GSUB"].table.LookupList.Lookup:
        if lookup.LookupType != 1:
            continue
        for subtable in lookup.SubTable:
            for src, dst in subtable.mapping.items():
                if dst != src and dst not in alts.setdefault(src, []):
                    alts[src].append(dst)
    return alts


def _mark_glyphs(font: Any) -> set[str]:  # noqa: ANN401
    """Glyph names marked as class 3 (mark) in `GDEF`."""
    if "GDEF" not in font or font["GDEF"].table.GlyphClassDef is None:
        return set()
    return {name for name, cls in font["GDEF"].table.GlyphClassDef.classDefs.items() if cls == 3}


def _sample_letters(v_cmap: Mapping[int, str], t_cmap: Mapping[int, str], marks: set[str]) -> str:
    """Deterministic representative base letters shared between variable font and Office face."""
    letters = [
        chr(cp)
        for cp, gname in sorted(v_cmap.items())
        if cp in t_cmap
        and gname not in marks
        and unicodedata.combining(chr(cp)) == 0
        and unicodedata.category(chr(cp)).startswith("L")
    ]
    return "".join(letters[:MAX_SAMPLE_LETTERS])


def _apply_guarded(
    basis: FitBasis,
    masters: tuple[Any, Any, Any],
    gname: str,
    wdth: float,
    wght: float,
) -> tuple[Any, float, float] | None:
    """Applies `(wdth, wght)` with topology ease-back; returns `(glyph, wdth, wght)` or `None`."""
    gb, gn, gw = (m["glyf"][gname] for m in masters)
    if not _compatible_simple(gb, gn, gw):
        return None
    for step in range(GUARD_STEPS + 1):
        scale = 1.0 if step == 0 else (GUARD_STEPS - step) / GUARD_STEPS
        cand_w = round(basis.w0 + scale * (wdth - basis.w0), 4)
        cand_g = round(basis.g0 + scale * (wght - basis.g0), 4)
        if cand_w == round(basis.w0, 4) and cand_g == round(basis.g0, 4):
            return None
        uw = (cand_w - basis.w0) / (basis.w_narrow - basis.w0)
        ug = (cand_g - basis.g0) / (basis.g_step - basis.g0)
        cand = _blend_simple(gb, gn, gw, uw, ug)
        if _topology_ok(gb, cand):
            return cand, cand_w, cand_g
    return None


def _update_composites(
    fitted: Any,  # noqa: ANN401
    m_base: Any,  # noqa: ANN401
    width_ratios: Mapping[str, float],
) -> None:
    """Scales component x-offsets in composite glyphs whose components were width-fitted."""
    f_glyf = fitted["glyf"]
    b_glyf = m_base["glyf"]
    for gname in fitted.getGlyphOrder():
        glyph = f_glyf[gname]
        if not glyph.isComposite():
            continue
        ratios = [
            width_ratios[c.glyphName] for c in glyph.components if c.glyphName in width_ratios
        ]
        if not ratios:
            continue
        ratio = sum(ratios) / len(ratios)
        base_comp = b_glyf[gname].components
        for comp, orig in zip(glyph.components, base_comp, strict=True):
            if hasattr(orig, "x") and orig.x:
                comp.x = otRound(orig.x * ratio)
        glyph.recalcBounds(f_glyf)


def _solve_glyph_axes(
    basis: FitBasis,
    masters: tuple[Any, Any, Any],
    gname: str,
    target_w: float,
    factor: float,
    alpha: float,
    bounds: FitBounds = FitBounds(),
) -> tuple[float, float] | None:
    """Solves clamped `(wdth, wght)` for `gname` if its scaled width differs from `target_w`."""
    m_base, m_narrow, m_weight = masters
    v_upem = m_base["head"].unitsPerEm
    bw = _ink_width(m_base, gname) * factor / v_upem
    if target_w <= 0 or bw <= 0 or abs(bw - target_w) / target_w <= WIDTH_TOLERANCE:
        return None
    nw = _ink_width(m_narrow, gname) * factor / v_upem
    gw = _ink_width(m_weight, gname) * factor / v_upem
    eff = (nw - bw) / (basis.w_narrow - basis.w0) + alpha * (gw - bw) / (basis.g_step - basis.g0)
    if abs(eff) < 1e-6:
        return None
    wdth = max(bounds.wdth_min, min(bounds.wdth_max, basis.w0 + (target_w - bw) / eff))
    wght = max(bounds.wght_min, min(bounds.wght_max, basis.g0 + alpha * (wdth - basis.w0)))
    return wdth, wght


def _store_glyph(fitted: Any, gname: str, glyph: Any) -> None:  # noqa: ANN401
    """Stores `glyph` into `fitted['glyf']` and updates its left side bearing in `hmtx`."""
    f_glyf = fitted["glyf"]
    glyph.recalcBounds(f_glyf)
    f_glyf[gname] = glyph
    f_hmtx = fitted["hmtx"].metrics
    f_hmtx[gname] = (f_hmtx[gname][0], glyph.xMin if glyph.numberOfContours else 0)


def _gsub_subtables(font: Any, lookup_type: int) -> list[Any]:  # noqa: ANN401
    """All GSUB subtables of `lookup_type` in `font`."""
    if "GSUB" not in font or font["GSUB"].table.LookupList is None:
        return []
    return [
        st
        for lookup in font["GSUB"].table.LookupList.Lookup
        if lookup.LookupType == lookup_type
        for st in lookup.SubTable
    ]


def _glyph_to_cp(font: Any) -> dict[str, int]:  # noqa: ANN401
    """Maps base glyphs and SingleSubst/MultipleSubst right-part alternates to code points."""
    g2cp: dict[str, int] = {}
    for cp, gname in sorted((font.getBestCmap() or {}).items()):
        g2cp.setdefault(gname, cp)
    for st in _gsub_subtables(font, 1):
        for src, dst in st.mapping.items():
            if src in g2cp:
                g2cp.setdefault(dst, g2cp[src])
    for st in _gsub_subtables(font, 2):
        for src, dsts in st.mapping.items():
            if src in g2cp and dsts:
                g2cp.setdefault(dsts[-1], g2cp[src])
    return g2cp


def _shaped_ligature_target(
    office: Any,  # noqa: ANN401
    off_hb: Any,  # noqa: ANN401
    v_hb: Any,  # noqa: ANN401
    v_font: Any,  # noqa: ANN401
    seq: str,
    lig_gname: str,
) -> float:
    """Target ink width (in ems) of `office`'s shaped glyph matching `lig_gname` for `seq`."""
    v_buf = hb.Buffer()
    v_buf.add_str(seq)
    v_buf.guess_segment_properties()
    hb.shape(v_hb, v_buf)
    v_names = [v_font.getGlyphName(info.codepoint) for info in v_buf.glyph_infos]
    if lig_gname not in v_names:
        return 0.0
    o_buf = hb.Buffer()
    o_buf.add_str(seq)
    o_buf.guess_segment_properties()
    hb.shape(off_hb, o_buf)
    o_names = [office.getGlyphName(info.codepoint) for info in o_buf.glyph_infos]
    idx = v_names.index(lig_gname)
    if len(o_names) != len(v_names):
        return 0.0
    return _ink_width(office, o_names[idx]) / office["head"].unitsPerEm


def _iter_ligature_seqs(font: Any, marks: set[str]) -> list[tuple[str, int, str]]:  # noqa: ANN401
    """Collects `(lig_glyph, first_cp, unicode_seq)` for non-mark GSUB LookupType 4 ligatures."""
    g2cp = _glyph_to_cp(font)
    seen: set[str] = set()
    found: list[tuple[str, int, str]] = []
    for st in _gsub_subtables(font, 4):
        for first, lig_list in st.ligatures.items():
            if first not in g2cp or first in marks:
                continue
            for lig in lig_list:
                gname = lig.LigGlyph
                if gname in seen or gname in marks or not all(c in g2cp for c in lig.Component):
                    continue
                seen.add(gname)
                seq = chr(g2cp[first]) + "".join(chr(g2cp[c]) for c in lig.Component)
                found.append((gname, g2cp[first], seq))
    return found


def _fit_ligatures(
    fitted: Any,  # noqa: ANN401
    office: Any,  # noqa: ANN401
    office_path: str,
    basis: FitBasis,
    masters: tuple[Any, Any, Any],
    factor: float,
    alpha: float,
    bounds: FitBounds,
    marks: set[str],
    fitted_params: dict[str, tuple[int, float, float]],
    width_ratios: dict[str, float],
) -> None:
    """Fits non-mark GSUB LookupType 4 ligatures (such as Khmer `C+ា`/`C+ៅ`) against Office's
    shaped ligature ink width."""
    m_base = masters[0]
    candidates = _iter_ligature_seqs(m_base, marks) if bounds.fit_ligatures else []
    if not candidates:
        return
    v_buf = io.BytesIO()
    m_base.save(v_buf)
    v_hb = hb.Font(hb.Face(hb.Blob(v_buf.getvalue())))
    off_hb = hb.Font(hb.Face(hb.Blob.from_file_path(office_path)))
    for gname, first_cp, seq in candidates:
        if gname in fitted_params:
            continue
        target_w = _shaped_ligature_target(office, off_hb, v_hb, m_base, seq, gname)
        solved = _solve_glyph_axes(basis, masters, gname, target_w, factor, alpha, bounds)
        if solved is None:
            continue
        applied = _apply_guarded(basis, masters, gname, solved[0], solved[1])
        if applied is None:
            continue
        cand, final_w, final_g = applied
        bw = _ink_width(m_base, gname)
        _store_glyph(fitted, gname, cand)
        fitted_params[gname] = (first_cp, final_w, final_g)
        nw = _ink_width(fitted, gname)
        if bw > 0 and nw > 0:
            width_ratios[gname] = nw / bw


def _propagate_alternates(
    fitted: Any,  # noqa: ANN401
    basis: FitBasis,
    masters: tuple[Any, Any, Any],
    alts: Sequence[str],
    marks: set[str],
    cp: int,
    params: tuple[float, float],
    fitted_params: dict[str, tuple[int, float, float]],
) -> None:
    """Propagates `(wdth, wght)` to GSUB single-substitution alternates of a fitted glyph."""
    wdth, wght = params
    for alt in alts:
        if alt in fitted_params or alt in marks:
            continue
        applied = _apply_guarded(basis, masters, alt, wdth, wght)
        if applied is None:
            continue
        alt_cand, alt_w, alt_g = applied
        _store_glyph(fitted, alt, alt_cand)
        fitted_params[alt] = (cp, alt_w, alt_g)


def _stroke_alpha(
    basis: FitBasis, masters: tuple[Any, Any, Any], sample: str, factor: float
) -> float:
    """Computes constant-stroke slope `alpha = -(dS/dwdth) / (dS/dwght)` on `sample`."""
    m_base, m_narrow, m_weight = masters
    s0 = _stroke_of(m_base, sample, factor)
    sn = _stroke_of(m_narrow, sample, factor)
    sg = _stroke_of(m_weight, sample, factor)
    ds_dwdth = (sn - s0) / (basis.w_narrow - basis.w0)
    ds_dwght = (sg - s0) / (basis.g_step - basis.g0)
    return 0.0 if abs(ds_dwght) < 1e-9 else -ds_dwdth / ds_dwght


def fit_font(
    vf_path: str,
    office_path: str,
    factor: float,
    axes: Mapping[str, float],
    bounds: FitBounds = FitBounds(),
) -> tuple[Any, list[str]]:
    """Fits `vf_path` at base `axes` to `office_path`'s ink widths (at `factor`) while preserving
    constant stroke thickness; returns `(fitted_font, tsv_lines)`."""
    with open(vf_path, "rb") as handle:
        vf_bytes = handle.read()
    probe: Any = TTFont(io.BytesIO(vf_bytes), lazy=True)
    w_min, _ = _axis_range(probe, "wdth")
    g_min, g_max = _axis_range(probe, "wght")
    w0 = float(axes.get("wdth", 100.0))
    g0 = float(axes["wght"])
    g_step = max(g_min, g0 - WGHT_STEP) if g0 >= 600.0 else min(g_max, g0 + WGHT_STEP)
    basis = FitBasis(w0=w0, w_narrow=w_min, g0=g0, g_step=g_step)

    m_base = _instantiate(vf_bytes, basis.w0, basis.g0)
    m_narrow = _instantiate(vf_bytes, basis.w_narrow, basis.g0)
    m_weight = _instantiate(vf_bytes, basis.w0, basis.g_step)
    masters = (m_base, m_narrow, m_weight)

    office: Any = TTFont(office_path)
    t_upem, t_cmap = office["head"].unitsPerEm, office.getBestCmap() or {}
    v_cmap = m_base.getBestCmap() or {}
    marks = _mark_glyphs(m_base)
    sample = _sample_letters(v_cmap, t_cmap, marks)
    if not sample:
        return m_base, [basis.header()]

    alpha = _stroke_alpha(basis, masters, sample, factor)
    fitted: Any = copy.deepcopy(m_base)
    alts = _single_subst_alternates(m_base)
    fitted_params: dict[str, tuple[int, float, float]] = {}
    width_ratios: dict[str, float] = {}

    for cp, gname in sorted(v_cmap.items()):
        if (
            cp not in t_cmap
            or gname in marks
            or gname in fitted_params
            or unicodedata.combining(chr(cp)) != 0
        ):
            continue
        solved = _solve_glyph_axes(
            basis, masters, gname, _ink_width(office, t_cmap[cp]) / t_upem, factor, alpha, bounds
        )
        if solved is None:
            continue
        applied = _apply_guarded(basis, masters, gname, solved[0], solved[1])
        if applied is None:
            continue
        cand, final_w, final_g = applied
        bw = _ink_width(m_base, gname)
        _store_glyph(fitted, gname, cand)
        fitted_params[gname] = (cp, final_w, final_g)
        nw = _ink_width(fitted, gname)
        if bw > 0 and nw > 0:
            width_ratios[gname] = nw / bw
        _propagate_alternates(
            fitted,
            basis,
            masters,
            alts.get(gname, ()),
            marks,
            cp,
            (final_w, final_g),
            fitted_params,
        )

    _fit_ligatures(
        fitted,
        office,
        office_path,
        basis,
        masters,
        factor,
        alpha,
        bounds,
        marks,
        fitted_params,
        width_ratios,
    )

    _update_composites(fitted, m_base, width_ratios)
    lines = [basis.header()]
    for gname, (cp, wdth, wght) in sorted(fitted_params.items()):
        lines.append(f"{gname}\t{cp:04X}\t{wdth:.4f}\t{wght:.4f}")
    return fitted, lines


def read_fit_record(path: str) -> tuple[FitBasis, dict[str, tuple[float, float]]]:
    """Reads a `.wdth-fit.tsv` record into `(FitBasis, {glyph_name: (wdth, wght)})`."""
    with open(path) as handle:
        raw_lines = [line.rstrip("\n") for line in handle if line.strip()]
    if not raw_lines or not raw_lines[0].startswith("# basis "):
        raise ValueError(f"{path}: missing '# basis' header")
    basis = FitBasis.parse_header(raw_lines[0])
    entries: dict[str, tuple[float, float]] = {}
    for line in raw_lines[1:]:
        if line.startswith("#"):
            continue
        gname, _cp, wdth_s, wght_s = line.split("\t")
        entries[gname] = (float(wdth_s), float(wght_s))
    return basis, entries


def replay_font(vf_path: str, record_path: str, target_upem: int = UPEM) -> Any:  # noqa: ANN401
    """Replays exact 3-master `(wdth, wght)` outlines from `vf_path` and `record_path`, scaled to
    `target_upem`, for `outline_check.py --wdth-fit` verification."""
    basis, entries = read_fit_record(record_path)
    with open(vf_path, "rb") as handle:
        vf_bytes = handle.read()
    m_base = _instantiate(vf_bytes, basis.w0, basis.g0)
    m_narrow = _instantiate(vf_bytes, basis.w_narrow, basis.g0)
    m_weight = _instantiate(vf_bytes, basis.w0, basis.g_step)
    fitted: Any = copy.deepcopy(m_base)
    f_glyf = fitted["glyf"]
    f_hmtx = fitted["hmtx"].metrics
    width_ratios: dict[str, float] = {}

    for gname, (wdth, wght) in entries.items():
        uw = (wdth - basis.w0) / (basis.w_narrow - basis.w0)
        ug = (wght - basis.g0) / (basis.g_step - basis.g0)
        gb, gn, gw = m_base["glyf"][gname], m_narrow["glyf"][gname], m_weight["glyf"][gname]
        if not _compatible_simple(gb, gn, gw):
            raise ValueError(f"{record_path}: {gname} is not a point-compatible simple glyph")
        cand = _blend_simple(gb, gn, gw, uw, ug)
        cand.recalcBounds(f_glyf)
        bw = _ink_width(m_base, gname)
        f_glyf[gname] = cand
        f_hmtx[gname] = (f_hmtx[gname][0], cand.xMin if cand.numberOfContours else 0)
        nw = _ink_width(fitted, gname)
        if bw > 0 and nw > 0:
            width_ratios[gname] = nw / bw

    _update_composites(fitted, m_base, width_ratios)
    if target_upem and fitted["head"].unitsPerEm != target_upem:
        scale_upem(fitted, target_upem)
    # Round-trip through fontTools' writer so `glyf` side-bearing normalization after `scale_upem`
    # matches the face saved by `base_faces.py`.
    out_buf = io.BytesIO()
    fitted.save(out_buf)
    out_buf.seek(0)
    return TTFont(out_buf)

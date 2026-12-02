"""extrapolate.py: anisotropic variable-font master extrapolation with topology preservation.

Extrapolates a static TrueType face beyond a variable font's designspace along one axis (for
example, pushing `Arimo[wght].ttf` past `700` to synthesize a Black weight, or below `400` for a
Light weight). Uses Tim Ahrens' widen-then-extrapolate approach: scale horizontally/vertically
by uniform factors `(sx, sy)` while extrapolating X and Y independently by `(tx, ty)` along the
`start -> end` master vector, simplify overlapping contours with `skia-pathops`, strip tiny
degenerate dust contours, and automatically ease `(tx, ty)` back toward the nearest master via
binary search for any glyph whose significant contour count changes (closing a hole or fusing an
open gap).
"""

from __future__ import annotations

import copy
import sys
from dataclasses import dataclass
from typing import Any

import numpy as np
import pathops
from fontTools.misc.roundTools import otRound
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.varLib.instancer import instantiateVariableFont

MIN_CONTOUR_AREA = 500.0
AREA_TOLERANCE = 0.05
GUARD_STEPS = 9
CU2QU_MAX_ERR = 1.0


@dataclass(frozen=True)
class Extrapolation:
    """Uniform anisotropic extrapolation parameters along one variable-font axis."""

    axis: str
    start: float
    end: float
    tx: float
    ty: float
    sx: float
    sy: float
    min_contour_area: float = MIN_CONTOUR_AREA

    @property
    def reference_t(self) -> float:
        """The nearest master coordinate in `[0, 1]` toward which the topology guard eases."""
        return 1.0 if (self.tx + self.ty) >= 1.0 else 0.0

    def format_spec(self) -> str:
        """Compact CLI representation `AXIS:START:END:TX:TY:SX:SY`."""
        values = (self.start, self.end, self.tx, self.ty, self.sx, self.sy)
        return ":".join([self.axis, *(f"{value:g}" for value in values)])

    @classmethod
    def parse(cls, spec: str) -> Extrapolation:
        """Parses `AXIS:START:END:TX:TY:SX:SY` into an `Extrapolation`."""
        parts = spec.split(":")
        if len(parts) != 7 or len(parts[0]) != 4:
            sys.exit(f"--extrapolate {spec}: expected AXIS:START:END:TX:TY:SX:SY")
        try:
            start, end, tx, ty, sx, sy = (float(part) for part in parts[1:])
        except ValueError:
            sys.exit(f"--extrapolate {spec}: non-numeric parameter")
        if start == end or sx <= 0 or sy <= 0:
            sys.exit(f"--extrapolate {spec}: start and end must differ and sx, sy must be positive")
        return cls(axis=parts[0], start=start, end=end, tx=tx, ty=ty, sx=sx, sy=sy)

    @classmethod
    def from_table(cls, table: dict[str, Any]) -> Extrapolation:
        """Builds an `Extrapolation` from a recipe's `[base.extrapolate.<Style>]` table."""
        return cls(
            axis=str(table["axis"]),
            start=float(table["from"]),
            end=float(table["to"]),
            tx=float(table["tx"]),
            ty=float(table["ty"]),
            sx=float(table["sx"]),
            sy=float(table["sy"]),
            min_contour_area=float(table.get("min_contour_area", MIN_CONTOUR_AREA)),
        )


def _contour_start(points: np.ndarray, on_curve: list[bool]) -> tuple[np.ndarray, list[int]]:
    """Returns `(start_point, index_sequence)` for one closed TrueType contour."""
    count = len(points)
    if on_curve[0]:
        return points[0], [*range(1, count), 0]
    if on_curve[-1]:
        return points[-1], list(range(count))
    return 0.5 * (points[-1] + points[0]), list(range(count))


def _emit_contour(path: pathops.Path, points: np.ndarray, on_curve: list[bool]) -> None:
    """Appends one closed TrueType quadratic contour to `path`."""
    start, order = _contour_start(points, on_curve)
    path.moveTo(float(start[0]), float(start[1]))
    pos, total = 0, len(order)
    while pos < total:
        idx = order[pos]
        pt = points[idx]
        if on_curve[idx]:
            path.lineTo(float(pt[0]), float(pt[1]))
            pos += 1
        elif pos + 1 < total and on_curve[order[pos + 1]]:
            end = points[order[pos + 1]]
            path.quadTo(float(pt[0]), float(pt[1]), float(end[0]), float(end[1]))
            pos += 2
        else:
            nxt = points[order[pos + 1]] if pos + 1 < total else start
            mid = 0.5 * (pt + nxt) if pos + 1 < total else start
            path.quadTo(float(pt[0]), float(pt[1]), float(mid[0]), float(mid[1]))
            pos += 1
    path.close()


def coords_to_path(coords: np.ndarray, end_pts: list[int], flags: list[int]) -> pathops.Path:
    """Converts TrueType quadratic contour coordinates into a `pathops.Path`."""
    path = pathops.Path()
    start = 0
    for end in end_pts:
        pts = coords[start : end + 1]
        if len(pts) > 0:
            _emit_contour(path, pts, [bool(flag & 1) for flag in flags[start : end + 1]])
        start = end + 1
    return path


def _strip_dust(path: pathops.Path, min_area: float) -> tuple[pathops.Path, int]:
    """Removes degenerate micro-contours below `min_area` and returns `(clean_path, count)`."""
    kept = [contour for contour in path.contours if abs(contour.area) >= min_area]
    if len(kept) == len(list(path.contours)):
        return path, len(kept)
    clean = pathops.Path()
    for contour in kept:
        clean.addPath(contour)
    return clean, len(kept)


MONOTONE_PASSES = 64
MONOTONE_EPS = 1e-6


def _axis_monotonic_project(
    ref_axis: np.ndarray, ext_axis: np.ndarray, on_curve: list[bool]
) -> None:
    """Projects curve edges of one closed contour onto the reference master's monotonicity."""
    count = len(ref_axis)
    curve_edge = [not (on_curve[i] and on_curve[(i + 1) % count]) for i in range(count)]
    aligned = [
        curve_edge[i]
        and abs(float(ref_axis[(i + 1) % count] - ref_axis[i])) <= MONOTONE_EPS
        and abs(float(ext_axis[(i + 1) % count] - ext_axis[i])) <= MONOTONE_EPS
        for i in range(count)
    ]
    for _ in range(MONOTONE_PASSES):
        changed = False
        for i in range(count):
            if not curve_edge[i]:
                continue
            j = (i + 1) % count
            dr = float(ref_axis[j] - ref_axis[i])
            de = float(ext_axis[j] - ext_axis[i])
            violated = (
                (dr > MONOTONE_EPS and de < 0.0)
                or (dr < -MONOTONE_EPS and de > 0.0)
                or (aligned[i] and abs(de) > MONOTONE_EPS)
            )
            if violated:
                mid = 0.5 * (ext_axis[i] + ext_axis[j])
                ext_axis[i] = mid
                ext_axis[j] = mid
                changed = True
        if not changed:
            break


def _preserve_monotonicity(
    coords: np.ndarray,
    ref_coords: np.ndarray,
    ends: list[int],
    flags: list[int],
) -> None:
    """Projects curve edges of each contour onto the reference master's per-axis monotonicity.

    When extrapolation pushes a curve control point or its adjacent anchor past a neighbor along
    either axis (for example, the inner arch cusp on `2` or the kinks on `к`, `~`, `r`, `u`),
    cyclic isotonic projection removes the reversal while preserving vertical/horizontal tangents
    and leaves straight-line edges and non-reversing curves untouched.
    """
    start = 0
    for end in ends:
        on_curve = [bool(flag & 1) for flag in flags[start : end + 1]]
        for axis in (0, 1):
            _axis_monotonic_project(
                ref_coords[start : end + 1, axis], coords[start : end + 1, axis], on_curve
            )
        start = end + 1


def _extrapolated_path(
    start_pts: np.ndarray,
    end_pts_coords: np.ndarray,
    ends: list[int],
    flags: list[int],
    spec: Extrapolation,
    tx: float,
    ty: float,
) -> tuple[pathops.Path, int]:
    """Extrapolates contours, restores edge monotonicity, simplifies overlaps, and strips dust."""
    coords = start_pts.copy()
    coords[:, 0] = (start_pts[:, 0] + tx * (end_pts_coords[:, 0] - start_pts[:, 0])) * spec.sx
    coords[:, 1] = (start_pts[:, 1] + ty * (end_pts_coords[:, 1] - start_pts[:, 1])) * spec.sy
    ref_src = end_pts_coords if spec.reference_t == 1.0 else start_pts
    ref_coords = ref_src.copy()
    ref_coords[:, 0] *= spec.sx
    ref_coords[:, 1] *= spec.sy
    _preserve_monotonicity(coords, ref_coords, ends, flags)
    simplified = pathops.simplify(
        coords_to_path(coords, ends, flags), fix_winding=True, clockwise=True
    )
    return _strip_dust(simplified, spec.min_contour_area)


def _area_valid(area: float, ref_area: float, ref_t: float) -> bool:
    """Checks that ink area did not invert relative to the nearest master."""
    if ref_area <= 0:
        return True
    if ref_t == 1.0:
        return area >= ref_area * (1.0 - AREA_TOLERANCE)
    return 0 < area <= ref_area * (1.0 + AREA_TOLERANCE)


def _guard_topology(
    start_pts: np.ndarray,
    end_pts_coords: np.ndarray,
    ends: list[int],
    flags: list[int],
    spec: Extrapolation,
    ref_contours: int,
    ref_area: float,
) -> tuple[pathops.Path, bool]:
    """Extrapolates a glyph, easing `(tx, ty)` toward `spec.reference_t` if contour topology or
    ink area inverts."""
    ref_t = spec.reference_t
    path, count = _extrapolated_path(start_pts, end_pts_coords, ends, flags, spec, spec.tx, spec.ty)
    if count == ref_contours and _area_valid(abs(path.area), ref_area, ref_t):
        return path, False
    best_path, _ = _extrapolated_path(start_pts, end_pts_coords, ends, flags, spec, ref_t, ref_t)
    low, high = 0.0, 1.0
    for _ in range(GUARD_STEPS):
        mid = 0.5 * (low + high)
        cand_tx = ref_t + (spec.tx - ref_t) * mid
        cand_ty = ref_t + (spec.ty - ref_t) * mid
        cand, cand_count = _extrapolated_path(
            start_pts, end_pts_coords, ends, flags, spec, cand_tx, cand_ty
        )
        if cand_count == ref_contours and _area_valid(abs(cand.area), ref_area, ref_t):
            best_path, low = cand, mid
        else:
            high = mid
    return best_path, True


def _path_to_glyph(path: pathops.Path, glyf: Any) -> Any:  # noqa: ANN401 - fontTools glyf/glyph
    """Converts a `pathops.Path` back to a normalized TrueType quadratic glyph."""
    first = TTGlyphPen(glyf)
    path.draw(Cu2QuPen(first, max_err=CU2QU_MAX_ERR, reverse_direction=False))
    raw = first.glyph()
    recording = RecordingPen()
    raw.draw(recording, glyf)
    clean = TTGlyphPen(glyf)
    recording.replay(clean)
    glyph = clean.glyph()
    glyph.recalcBounds(glyf)
    return glyph


def _scale_composite(glyph: Any, sx: float, sy: float) -> Any:  # noqa: ANN401 - fontTools glyph
    """Scales composite component offsets by `(sx, sy)`."""
    copied = copy.deepcopy(glyph)
    for component in copied.components:
        if hasattr(component, "x"):
            component.x = otRound(component.x * sx)
            component.y = otRound(component.y * sy)
    return copied


def _scaled_advance(a_start: int, a_end: int, spec: Extrapolation) -> int:
    """Computes the extrapolated horizontal advance width from the reference master."""
    ref_adv = a_end if spec.reference_t == 1.0 else a_start
    return otRound(ref_adv * spec.sx)


# Minimum opposite-master ink width (as a share of units per em) above which outer-width growth
# between masters is capped before extrapolating, so single-stem glyphs (`I`, `i`, `l`) keep
# their full stem thickening while wide glyphs cap excessive master jumps (`B`, `L`, `π`, `Ф`)
# without stripping the modest outward growth (`MAX_WIDTH_GROWTH_EM_RATIO`) of normal lowercase.
WIDE_GLYPH_EM_RATIO = 0.2
MAX_WIDTH_GROWTH_EM_RATIO = 0.015


def _normalize_master_x(
    a1: np.ndarray, a2: np.ndarray, ref_t: float, min_width: float, max_growth: float
) -> None:
    """Aligns the opposite master's x center and caps excessive wide-glyph width growth."""
    opp, ref = (a1, a2) if ref_t == 1.0 else (a2, a1)
    c_opp = 0.5 * float(opp[:, 0].min() + opp[:, 0].max())
    c_ref = 0.5 * float(ref[:, 0].min() + ref[:, 0].max())
    w_opp = float(opp[:, 0].max() - opp[:, 0].min())
    w_ref = float(ref[:, 0].max() - ref[:, 0].min())
    scale = (
        ((w_ref - max_growth) / w_opp) if w_opp >= min_width and w_ref > w_opp + max_growth else 1.0
    )
    opp[:, 0] = c_ref + (opp[:, 0] - c_opp) * scale


def _extrapolate_simple(
    glyf_start: Any,  # noqa: ANN401 - fontTools glyf
    glyf_end: Any,  # noqa: ANN401 - fontTools glyf
    out_glyf: Any,  # noqa: ANN401 - fontTools glyf
    name: str,
    spec: Extrapolation,
    upem: int = 2048,
) -> tuple[Any, bool]:
    """Extrapolates one simple glyph with point-compatible masters.

    Caps excessive wide-glyph outer-width growth between masters before extrapolating so outlier
    jumps are not multiplied by `tx` while modest outward thickening is preserved.
    """
    c1, e1, fl1 = glyf_start[name].getCoordinates(glyf_start)
    c2, e2, _fl2 = glyf_end[name].getCoordinates(glyf_end)
    if len(c1) != len(c2) or list(e1) != list(e2):
        sys.exit(f"--extrapolate: {name} has incompatible contour points across masters")
    a1 = np.array(list(c1), dtype=np.float64)
    a2 = np.array(list(c2), dtype=np.float64)
    ref_t = spec.reference_t
    _normalize_master_x(a1, a2, ref_t, WIDE_GLYPH_EM_RATIO * upem, MAX_WIDTH_GROWTH_EM_RATIO * upem)
    ref_path, ref_count = _extrapolated_path(a1, a2, list(e1), list(fl1), spec, ref_t, ref_t)
    path, guarded = _guard_topology(
        a1, a2, list(e1), list(fl1), spec, ref_count, abs(ref_path.area)
    )
    return _path_to_glyph(path, out_glyf), guarded


def _scale_vertical_metrics(font: Any, sy: float) -> None:  # noqa: ANN401 - fontTools face
    """Scales `hhea` and `OS/2` vertical metrics by `sy` and strips stale `STAT`."""
    if "STAT" in font:
        del font["STAT"]
    hhea, os2 = font["hhea"], font["OS/2"]
    hhea.ascent = otRound(hhea.ascent * sy)
    hhea.descent = otRound(hhea.descent * sy)
    hhea.lineGap = otRound(hhea.lineGap * sy)
    os2.usWinAscent = otRound(os2.usWinAscent * sy)
    os2.usWinDescent = otRound(os2.usWinDescent * sy)
    os2.sTypoAscender = otRound(os2.sTypoAscender * sy)
    os2.sTypoDescender = otRound(os2.sTypoDescender * sy)
    os2.sTypoLineGap = otRound(os2.sTypoLineGap * sy)


def extrapolate_font(
    font: Any,  # noqa: ANN401 - fontTools face
    spec: Extrapolation,
) -> tuple[Any, list[str]]:
    """Extrapolates a static TrueType face from variable `font` using `spec`.

    Returns `(static_font, guarded_glyph_names)`.
    """
    if "fvar" not in font:
        sys.exit("--extrapolate: the base face is not a variable font")
    defaults = {axis.axisTag: axis.defaultValue for axis in font["fvar"].axes}
    start_font: Any = instantiateVariableFont(
        font, {**defaults, spec.axis: spec.start}, inplace=False
    )
    end_font: Any = instantiateVariableFont(font, {**defaults, spec.axis: spec.end}, inplace=False)
    out_font: Any = copy.deepcopy(end_font if spec.reference_t == 1.0 else start_font)
    g1, g2, out_g = start_font["glyf"], end_font["glyf"], out_font["glyf"]
    h1, h2, out_h = start_font["hmtx"].metrics, end_font["hmtx"].metrics, out_font["hmtx"].metrics
    upem = int(out_font["head"].unitsPerEm)
    guarded: list[str] = []
    for name in out_font.getGlyphOrder():
        adv = _scaled_advance(h1[name][0], h2[name][0], spec)
        gl1, gl2 = g1[name], g2[name]
        if gl1.numberOfContours > 0 and gl2.numberOfContours > 0:
            glyph, was_guarded = _extrapolate_simple(g1, g2, out_g, name, spec, upem)
            out_g[name] = glyph
            if was_guarded:
                guarded.append(name)
        elif out_g[name].isComposite():
            out_g[name] = _scale_composite(out_g[name], spec.sx, spec.sy)
        out_h[name] = (adv, out_g[name].xMin if out_g[name].numberOfContours > 0 else 0)
    for name in out_font.getGlyphOrder():
        if out_g[name].isComposite():
            out_g[name].recalcBounds(out_g)
            out_h[name] = (out_h[name][0], out_g[name].xMin)
    _scale_vertical_metrics(out_font, spec.sy)
    return out_font, guarded

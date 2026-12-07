"""`barred_i.py OUT OFFICE FACE --characters U+XXXX[,...]`:
adds horizontal top and bottom crossbars to barless capital-I glyphs (Latin U+0049 and its accented
forms, Greek U+038A/U+0399/U+03AA, Cyrillic U+0406/U+0407, and U+0132) using the face's own
vertical stem width, cap height, oblique slant, and optically balanced serif bar thickness
(proportioned to the stem and capped at capital T's bar thickness), spanning the horizontal
crossbar width of OFFICE's capital I (`U+0049`).

Reads only the matched capital I's bounding box and face `post.italicAngle`, never closed outline
coordinates. Side-adjacent contours (such as Greek tonos on U+038A or J on U+0132) shift sideways
just enough to clear the crossbars; accents strictly above cap height or below baseline stay put.
Writes the modified face to OUT and beside it `FACE.barred-i.tsv` for `outline_check.py --barred-i`.
"""

import argparse
import array
import math
import os
import sys
from collections.abc import Sequence
from typing import Any

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borrowed_glyphs import parse_codes, units_per_em

Point = tuple[int, int, int]
Contour = list[Point]


def contours_of(glyph: Any) -> list[Contour]:  # noqa: ANN401 - fontTools glyph
    """Simple contours of `glyph` as lists of `(x, y, on_curve)` tuples."""
    if glyph.numberOfContours <= 0:
        return []
    found: list[Contour] = []
    start = 0
    for end in glyph.endPtsOfContours:
        pts = [
            (int(x), int(y), int(flag) & 1)
            for (x, y), flag in zip(
                glyph.coordinates[start : end + 1], glyph.flags[start : end + 1], strict=True
            )
        ]
        if len(pts) > 1:
            found.append(pts)
        start = end + 1
    return found


def glyph_from_contours(contours: Sequence[Contour]) -> Glyph:
    """Builds a simple TrueType `Glyph` from `contours`."""
    glyph = Glyph()
    glyph.numberOfContours = len(contours)
    coords: list[tuple[int, int]] = []
    flags: list[int] = []
    ends: list[int] = []
    for contour in contours:
        for x, y, flag in contour:
            coords.append((int(x), int(y)))
            flags.append(int(flag) & 1)
        ends.append(len(coords) - 1)
    glyph.coordinates = GlyphCoordinates(coords)
    glyph.flags = array.array("B", flags)
    glyph.endPtsOfContours = ends
    glyph.program = Program()
    return glyph


def stem_geometry(contour: Contour) -> tuple[int, int, int, int, int] | None:
    """For a 4-point capital-I stem contour, returns `(x_bl, x_br, y0, y1, slant_run)`."""
    if len(contour) != 4 or any(flag != 1 for _, _, flag in contour):
        return None
    ys = sorted({y for _, y, _ in contour})
    if len(ys) != 2:
        return None
    y0, y1 = ys
    bot = sorted(x for x, y, _ in contour if y == y0)
    top = sorted(x for x, y, _ in contour if y == y1)
    if len(bot) != 2 or len(top) != 2 or bot[1] <= bot[0]:
        return None
    return bot[0], bot[1], y0, y1, top[0] - bot[0]


def face_bar_height(face: TTFont) -> int:
    """Horizontal bar thickness of `face` measured from capital T (`U+0054`)."""
    cmap = face.getBestCmap() or {}
    t_name = cmap.get(0x0054)
    if t_name is None:
        raise SystemExit("barred_i.py: face lacks U+0054 (T) to measure bar thickness")
    ys = sorted({y for c in contours_of(face["glyf"][t_name]) for _, y, _ in c})
    if len(ys) < 2:
        raise SystemExit("barred_i.py: U+0054 has fewer than two y levels")
    return ys[-1] - ys[-2]


def serif_bar_height(face: TTFont, stem_w: int) -> int:
    """Optically balanced crossbar thickness for a barred capital I, derived from `face`'s own
    stem width, weight class, and italic angle, and capped at capital T's bar thickness."""
    weight = int(getattr(face["OS/2"], "usWeightClass", 400)) if "OS/2" in face else 400
    italic = bool(float(getattr(face["post"], "italicAngle", 0.0)))
    if weight >= 600:
        ratio = 0.69
    elif italic:
        ratio = 0.72
    else:
        ratio = 0.75
    return min(round(stem_w * ratio), face_bar_height(face))


def office_bar_width(office: TTFont, upem: int) -> int:
    """Horizontal crossbar width of OFFICE's capital I (`U+0049`), scaled to `upem`."""
    cmap = office.getBestCmap() or {}
    i_name = cmap.get(0x0049)
    if i_name is None:
        raise SystemExit("barred_i.py: office face lacks U+0049 (I)")
    glyf: Any = office["glyf"]
    glyph = glyf[i_name]
    glyph.recalcBounds(glyf)
    scale = upem / units_per_em(office)
    total_w = (glyph.xMax - glyph.xMin) * scale
    height = (glyph.yMax - glyph.yMin) * scale
    angle = abs(float(getattr(office["post"], "italicAngle", 0.0)))
    slant_dx = height * math.tan(math.radians(angle)) if angle else 0.0
    return round(total_w - slant_dx)


def barred_i_contour(
    x_bl: int, x_br: int, y0: int, y1: int, slant_run: int, bar_w: int, bar_h: int
) -> Contour:
    """Clockwise 12-point barred I-beam contour using the stem's own width, height, and slant."""
    stem_w = x_br - x_bl
    width = max(bar_w, stem_w + 2)
    over_l = (width - stem_w) // 2
    over_r = (width - stem_w) - over_l
    xl, xr = x_bl - over_l, x_br + over_r
    yb, yt = y0 + bar_h, y1 - bar_h
    shear = slant_run / (y1 - y0)

    def sx(x_base: int, y: int) -> int:
        return x_base + round((y - y0) * shear)

    return [
        (sx(xl, y0), y0, 1),
        (sx(xl, yb), yb, 1),
        (sx(x_bl, yb), yb, 1),
        (sx(x_bl, yt), yt, 1),
        (sx(xl, yt), yt, 1),
        (sx(xl, y1), y1, 1),
        (sx(xr, y1), y1, 1),
        (sx(xr, yt), yt, 1),
        (sx(x_br, yt), yt, 1),
        (sx(x_br, yb), yb, 1),
        (sx(xr, yb), yb, 1),
        (sx(xr, y0), y0, 1),
    ]


def find_stem_index(
    contours: Sequence[Contour], ref_y0: int, ref_y1: int, ref_stem_w: int
) -> int | None:
    """Index of the 4-point capital-I stem contour in `contours`, or None if none matches."""
    for idx, contour in enumerate(contours):
        geom = stem_geometry(contour)
        if geom is None:
            continue
        x_bl, x_br, y0, y1, _ = geom
        if y0 == ref_y0 and y1 == ref_y1 and abs((x_br - x_bl) - ref_stem_w) <= 2:
            return idx
    return None


def side_shift(
    contour: Contour, x_bl: int, x_br: int, y0: int, y1: int, slant_run: int, bar_w: int, bar_h: int
) -> int:
    """Sideways shift for a non-stem contour that overlaps the top or bottom crossbar vertically."""
    xs = [x for x, _, _ in contour]
    ys = [y for _, y, _ in contour]
    c_ymin, c_ymax = min(ys), max(ys)
    overlaps_top = c_ymax > y1 - bar_h and c_ymin < y1
    overlaps_bot = c_ymax > y0 and c_ymin < y0 + bar_h
    if not (overlaps_top or overlaps_bot):
        return 0
    stem_w = x_br - x_bl
    over_l = (max(bar_w, stem_w + 2) - stem_w) // 2
    over_r = max(bar_w, stem_w + 2) - stem_w - over_l
    shear = slant_run / (y1 - y0)
    y_ref = y1 if overlaps_top else y0
    shift_ref = round((y_ref - y0) * shear)
    bar_l = x_bl - over_l + shift_ref
    bar_r = x_br + over_r + shift_ref
    stem_mid = (x_bl + x_br) / 2 + shift_ref
    gap = round(stem_w * 0.45)
    c_mid = (min(xs) + max(xs)) / 2
    if c_mid < stem_mid:
        limit = bar_l - gap
        return limit - max(xs) if max(xs) > limit else 0
    limit = bar_r + gap
    return limit - min(xs) if min(xs) < limit else 0


def shifted_contour(contour: Contour, dx: int) -> Contour:
    return [(x + dx, y, flag) for x, y, flag in contour] if dx else contour


def _rebuild_glyph(
    contours: Sequence[Contour], stem_idx: int, bar_w: int, bar_h: int
) -> tuple[Glyph, str]:
    """Replaces contour `stem_idx` with a barred I-beam and returns `(glyph, moves_str)`."""
    geom = stem_geometry(contours[stem_idx])
    assert geom is not None
    x_bl, x_br, y0, y1, slant_run = geom
    new_contours: list[Contour] = []
    moves: list[str] = []
    for idx, contour in enumerate(contours):
        if idx == stem_idx:
            new_contours.append(barred_i_contour(x_bl, x_br, y0, y1, slant_run, bar_w, bar_h))
        else:
            dx = side_shift(contour, x_bl, x_br, y0, y1, slant_run, bar_w, bar_h)
            new_contours.append(shifted_contour(contour, dx))
            if dx:
                moves.append(f"{idx}:{dx}")
    return glyph_from_contours(new_contours), (",".join(moves) if moves else "-")


def _reference_stem(face: TTFont) -> tuple[int, int, int]:
    """Returns `(y0, y1, stem_w)` from the face's plain capital I (`U+0049`)."""
    i_name = (face.getBestCmap() or {}).get(0x0049)
    if i_name is None:
        raise SystemExit("barred_i.py: face lacks U+0049 (I)")
    i_contours = contours_of(face["glyf"][i_name])
    ref = stem_geometry(i_contours[0]) if len(i_contours) == 1 else None
    if ref is None:
        raise SystemExit("barred_i.py: U+0049 is not a single 4-point stem")
    return ref[2], ref[3], ref[1] - ref[0]


def apply_barred_i(face: TTFont, office: TTFont, characters: frozenset[int]) -> list[str]:
    """Replaces the capital-I stem in every listed character with a 12-point barred I-beam."""
    cmap = face.getBestCmap() or {}
    ref_y0, ref_y1, ref_stem_w = _reference_stem(face)
    bar_h = serif_bar_height(face, ref_stem_w)
    bar_w = office_bar_width(office, units_per_em(face))
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    lines: list[str] = []
    seen: set[str] = set()
    for code in sorted(characters):
        name = cmap.get(code)
        if name is None or name in seen:
            continue
        contours = contours_of(glyf[name])
        stem_idx = find_stem_index(contours, ref_y0, ref_y1, ref_stem_w)
        if stem_idx is None:
            continue
        glyph, moves_str = _rebuild_glyph(contours, stem_idx, bar_w, bar_h)
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx.metrics[name] = (hmtx.metrics[name][0], glyph.xMin)
        seen.add(name)
        lines.append(f"{name}\t{code:04X}\t{stem_idx}\t{bar_w}\t{bar_h}\t{moves_str}")
    return lines


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="barred_i.py")
    parser.add_argument("out")
    parser.add_argument("office")
    parser.add_argument("face")
    parser.add_argument("--characters", required=True, metavar="CODES")
    arguments = parser.parse_args(argv)
    face, office = TTFont(arguments.face), TTFont(arguments.office)
    lines = apply_barred_i(face, office, parse_codes(arguments.characters))
    os.makedirs(arguments.out, exist_ok=True)
    target = os.path.join(arguments.out, os.path.basename(arguments.face))
    face.save(target)
    with open(target + ".barred-i.tsv", "w") as file:
        file.write("".join(line + "\n" for line in lines))
    print(f"{os.path.basename(target)}: {len(lines)} barred capital I glyphs")


if __name__ == "__main__":
    main()

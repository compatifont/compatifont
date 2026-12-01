"""stroke_weight.py TARGET VARIABLE [--sample sc|tc|jp|kr|latin | --text CHARS]
[--axis TAG=VAL ...] [--scale FACTOR] [--size PX]: finds the variable-font `wght` coordinate of
VARIABLE whose unhinted geometric stroke thickness (`2 * ink_area / ink_perimeter`) matches
TARGET (which may name a face of a collection as `FILE#N`).

Matching stroke thickness rather than total black pixel count avoids shrinking strokes when the
open base draws slightly larger ideograph boxes (longer strokes) than the target face. Both faces
have hinting and embedded bitmaps stripped before rendering isolated characters at high resolution
(220 px/em by default). Pass `--scale` (the uniform cap-height factor from `borrowed_scale.py`)
when matching a borrowed Latin font so the solved `wght` compensates for uniform height scaling.

`uv run -q --with fonttools --with numpy --with pillow python3 -I -B tools/stroke_weight.py
TARGET VARIABLE --sample sc`
"""

import argparse
import io
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from typing import Any

import numpy as np
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

# `python3 -I` leaves `tools/build` off the path that imports search.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
from face_file import face_spec
from open_draft import unhint

SAMPLES: dict[str, str] = {
    "sc": (
        "人人生而自由在尊严和权利上一律平等他们赋有理性和良心"
        "报告页直骨海令门关读国永水木火土金日月山川天地"
    ),
    "tc": (
        "人人生而自由在尊嚴和權利上一律平等他們賦有理性和良心"
        "報告頁直骨海令門關讀國永水木火土金日月山川天地"
    ),
    "jp": (
        "すべての人間は生れながらにして自由であり尊厳と権利について平等である"
        "報告書頁直骨海令門関読国永水木火"
    ),
    "kr": (
        "모든인간은태어날때부터자유로우며그존엄과권리에있어동등하다"
        "보고서쪽직골해령가나다라마바사아자차카타파하"
    ),
    "latin": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
}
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
BITMAP_TABLES = ("EBDT", "EBLC", "EBSC", "CBDT", "CBLC")
DEFAULT_SIZE = 220
SEARCH_STEPS = 9


def unhinted_subset(spec: str, text: str) -> bytes:
    """The face `spec` (`FILE` or `FILE#N`) subset to `text` with hinting and bitmaps removed."""
    path, number = face_spec(spec)
    font: Any = TTFont(path, fontNumber=max(number, 0))
    for tag in BITMAP_TABLES:
        if tag in font:
            del font[tag]
    options = Options()
    options.hinting = False
    options.layout_features = []
    options.drop_tables += list(DROPPED_TABLES)
    subsetter = Subsetter(options)
    subsetter.populate(text=text)
    subsetter.subset(font)
    unhint(font)
    buffer = io.BytesIO()
    font.save(buffer)
    return buffer.getvalue()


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


def wght_bounds(font_bytes: bytes) -> tuple[float, float]:
    """The `(min, max)` bounds of the `wght` axis of a variable font."""
    font: Any = TTFont(io.BytesIO(font_bytes))
    if "fvar" not in font:
        raise SystemExit("variable font has no `fvar` table")
    for axis in font["fvar"].axes:
        if axis.axisTag == "wght":
            return float(axis.minValue), float(axis.maxValue)
    raise SystemExit("variable font has no `wght` axis")


def instantiated_thickness(
    vf_bytes: bytes,
    wght: float,
    text: str,
    fixed_axes: Mapping[str, float],
    size: int,
    scale: float,
) -> float:
    """Stroke thickness of `vf_bytes` instantiated at `wght` plus `fixed_axes`."""
    coords = dict(fixed_axes)
    coords["wght"] = wght
    static = instantiateVariableFont(TTFont(io.BytesIO(vf_bytes)), coords)
    out = io.BytesIO()
    static.save(out)
    return stroke_thickness(out.getvalue(), text, size=size, scale=scale)


def solve_weight(
    target_spec: str,
    variable_path: str,
    text: str,
    fixed_axes: Mapping[str, float] = {},
    size: int = DEFAULT_SIZE,
    scale: float = 1.0,
) -> tuple[int, float, float]:
    """Binary-searches `wght` on `variable_path` to match `target_spec`'s stroke thickness;
    returns `(best_wght, target_thickness, matched_thickness)`."""
    target_bytes = unhinted_subset(target_spec, text)
    vf_bytes = unhinted_subset(variable_path, text)
    target_sw = stroke_thickness(target_bytes, text, size=size, scale=1.0)
    lo, hi = wght_bounds(vf_bytes)
    sw_lo = instantiated_thickness(vf_bytes, lo, text, fixed_axes, size, scale)
    if target_sw <= sw_lo:
        return round(lo), target_sw, sw_lo
    sw_hi = instantiated_thickness(vf_bytes, hi, text, fixed_axes, size, scale)
    if target_sw >= sw_hi:
        return round(hi), target_sw, sw_hi
    for _ in range(SEARCH_STEPS):
        mid = 0.5 * (lo + hi)
        if instantiated_thickness(vf_bytes, mid, text, fixed_axes, size, scale) < target_sw:
            lo = mid
        else:
            hi = mid
    best = round(0.5 * (lo + hi))
    matched_sw = instantiated_thickness(vf_bytes, float(best), text, fixed_axes, size, scale)
    return best, target_sw, matched_sw


def parse_fixed_axes(items: Sequence[str]) -> dict[str, float]:
    """Parses `--axis TAG=VAL` entries into `{tag: value}`."""
    coords: dict[str, float] = {}
    for item in items:
        tag, sep, raw = item.partition("=")
        if not sep or len(tag) != 4:
            raise SystemExit(f"--axis {item}: expected TAG=VAL with 4-letter tag")
        try:
            coords[tag] = float(raw)
        except ValueError as err:
            raise SystemExit(f"--axis {item}: invalid number {raw!r}") from err
    return coords


def parsed(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="stroke_weight.py")
    parser.add_argument("target")
    parser.add_argument("variable")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sample", choices=sorted(SAMPLES))
    group.add_argument("--text")
    parser.add_argument("--axis", action="append", default=[], metavar="TAG=VAL")
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--size", type=int, default=DEFAULT_SIZE)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None, write: Callable[[str], None] = print) -> int:
    args = parsed(argv)
    text = args.text if args.text is not None else SAMPLES[args.sample]
    fixed = parse_fixed_axes(args.axis)
    best, target_sw, matched_sw = solve_weight(
        args.target, args.variable, text, fixed_axes=fixed, size=args.size, scale=args.scale
    )
    diff = (matched_sw / target_sw - 1.0) * 100.0 if target_sw else 0.0
    write(f"wght={best}\ttarget={target_sw:.2f}px\tmatched={matched_sw:.2f}px\tdiff={diff:+.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())

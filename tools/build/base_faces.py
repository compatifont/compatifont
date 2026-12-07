"""base_faces.py OUT BASE FAMILY [--squeeze FACTOR] STYLE=FILE... [--slant DEGREES STYLE=UPRIGHT]:
the faces of an open base in the form that the later steps of the build read, for a base whose
faces are not TrueType faces of 2048 units per em named FAMILY-STYLE.ttf, or whose outlines a
recipe squeezes across or slants. For each STYLE (Regular, Bold, Italic, BoldItalic), the file FILE
of the base folder BASE is written to OUT as FAMILY-STYLE.ttf:

- a face of another units per em takes 2048 in one change of units: every coordinate and value
  times 2048 over its units per em (fontTools' `scale_upem`), which keeps each outline's shape
  and its size in the em;
- a face with `CFF ` outlines takes TrueType outlines (`glyf`), each cubic curve drawn as
  quadratic curves within one unit of the 2048 (fontTools' `cu2qu`), with the outer contours
  turned clockwise as TrueType draws them, and each left side bearing the outline's left edge, as
  a CFF renderer places it (a TrueType renderer places the outline by the side bearing, which a
  CFF face may hold otherwise); the glyph names stay, stored as `post` format 2;
- a face without a `GDEF` table takes an empty one (version 1.2, an empty glyph class definition
  and no mark glyph sets), to which the later steps add the Office face's classes and their mark
  glyph sets;
- with --squeeze, every x coordinate of each outline, each component's x offset and each advance
  is FACTOR times its own, rounded to a unit, and each left side bearing is the outline's new left
  edge: the one squeeze of a font whose closed font is another closed font squeezed across, as
  Arial Narrow is Arial at 0.82 (the exception of `AGENTS.md`); nothing moves up or down. The
  slant goes with the outlines: `post.italicAngle` becomes the angle whose tangent is FACTOR times
  its own, and the run and offset of the caret FACTOR times their own. A component that is turned
  or slanted, or placed by its points rather than by an offset, would change its shape under the
  squeeze, and the step fails on it. With --unsqueezed STYLE=CHARACTERS, one option for each
  style that keeps glyphs, the glyph of each listed character (such as U+2500) keeps its outline
  and advance in that style's face, as the closed font keeps the other closed font's glyph for
  that character; a squeezed composite that uses a kept glyph is written out as one outline and
  squeezed, so that the kept glyph stays whole.

With --slant, for a base that lacks the italic styles of its Office font (AGENTS.md, the exception
for a base without italic styles), each STYLE is then written as the face of the style UPRIGHT
written above, slanted to the right by DEGREES: each glyph, components decomposed, with each point
(x, y) at (x + y tan DEGREES, y), rounded, and its left side bearing its new left edge, and the
face's angle as its own: `post.italicAngle` -DEGREES and the caret of `hhea` at DEGREES (a rise of
the units per em and a run of the rise times tan DEGREES, rounded); the advances and every other
value stay. A STYLE may be its own UPRIGHT, for a borrowed font whose letters the Office font
draws slanted in its upright faces too: that face is slanted in place, after every other STYLE
took it upright. `outline_check.py --slant` checks a draft against the upright base in the same
way.

Prints each file with its units per em before and after, its count of converted glyphs and, with
--squeeze, the factor, and each slanted file with its upright file, the angle and its count of
glyphs.

`uv run -q --with fonttools python3 -I -B tools/build/base_faces.py OUT BASE FAMILY [--squeeze
FACTOR [--unsqueezed STYLE=U+XXXX,...]...] STYLE=FILE... [--slant DEGREES STYLE=UPRIGHT...]`
"""

import io
import math
import os
import sys
from array import array
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any

from fontTools.misc.roundTools import otRound
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables import otTables, ttProgram
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.varLib.instancer import instantiateVariableFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extrapolate import Extrapolation, extrapolate_font, read_advances
from wdth_fit import FitBounds, fit_font

UPEM = 2048
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
# The largest distance, in units of the 2048, between a cubic curve and its quadratic curves.
MAX_ERROR = 1.0


def truetype(font: Any) -> int:  # noqa: ANN401 - a fontTools face
    """Replaces the `CFF ` outlines of `font` with TrueType outlines; returns the glyphs."""
    order = font.getGlyphOrder()
    glyphs = font.getGlyphSet()
    glyf: Any = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = {}
    hmtx = font["hmtx"].metrics
    for name in order:
        pen = TTGlyphPen(None)
        glyphs[name].draw(Cu2QuPen(pen, MAX_ERROR, reverse_direction=True))
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf.glyphs[name] = glyph
        hmtx[name] = (hmtx[name][0], glyph.xMin if glyph.numberOfContours else 0)
    font["glyf"] = glyf
    font["loca"] = newTable("loca")
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    font["head"].glyphDataFormat = 0
    post = font["post"]
    post.formatType = 2.0
    post.extraNames = []
    post.mapping = {}
    post.glyphOrder = order
    maxp: Any = newTable("maxp")
    maxp.tableVersion = 0x00010000
    for field in (
        "maxZones",
        "maxTwilightPoints",
        "maxStorage",
        "maxFunctionDefs",
        "maxInstructionDefs",
        "maxStackElements",
        "maxSizeOfInstructions",
        "maxComponentElements",
    ):
        setattr(maxp, field, 0)
    maxp.maxZones = 1
    font["maxp"] = maxp
    font.sfntVersion = "\x00\x01\x00\x00"
    return len(order)


def empty_gdef() -> Any:  # noqa: ANN401 - a fontTools table
    """A `GDEF` table of version 1.2 with nothing in it."""
    gdef: Any = otTables.GDEF()
    gdef.Version = 0x00010002
    for field in ("AttachList", "LigCaretList", "MarkAttachClassDef"):
        setattr(gdef, field, None)
    gdef.GlyphClassDef = otTables.GlyphClassDef()
    gdef.GlyphClassDef.classDefs = {}
    gdef.MarkGlyphSetsDef = otTables.MarkGlyphSetsDef()
    gdef.MarkGlyphSetsDef.MarkSetTableFormat = 1
    gdef.MarkGlyphSetsDef.Coverage = []
    table: Any = newTable("GDEF")
    table.table = gdef
    return table


def kept_glyphs(font: Any, characters: Iterable[int]) -> set[str]:  # noqa: ANN401 - a fontTools face
    """The glyphs of `characters` in `font`, each a glyph with contours of its own."""
    cmap, glyf = font.getBestCmap(), font["glyf"]
    kept = set()
    for code in characters:
        if code not in cmap:
            sys.exit(f"U+{code:04X}: kept unsqueezed, but the base does not map it")
        if glyf[cmap[code]].isComposite():
            sys.exit(f"U+{code:04X}: kept unsqueezed, but its glyph {cmap[code]} is a composite")
        kept.add(cmap[code])
    return kept


def uses(glyf: Any, name: str, kept: set[str]) -> bool:  # noqa: ANN401 - a fontTools table
    """Whether the glyph `name` is a composite with one of `kept` among its components, at any
    depth."""
    glyph = glyf[name]
    return glyph.isComposite() and any(
        part.glyphName in kept or uses(glyf, part.glyphName, kept) for part in glyph.components
    )


def written_out(glyph: Any, glyf: Any) -> Glyph:  # noqa: ANN401 - fontTools glyphs
    """The composite `glyph` as one glyph of the points of its components, in place."""
    coordinates, ends, flags = glyph.getCoordinates(glyf)
    simple = Glyph()
    simple.numberOfContours = len(ends)
    simple.coordinates = GlyphCoordinates(coordinates)
    simple.endPtsOfContours = list(ends)
    simple.flags = array("B", [flag & 1 for flag in flags])
    simple.program = ttProgram.Program()
    simple.program.fromBytecode(b"")
    return simple


def squeeze_glyph(name: str, glyph: Any, factor: float) -> None:  # noqa: ANN401 - a fontTools glyph
    """Each x coordinate of the outline of `glyph`, or each x offset of its components, times
    `factor`, rounded."""
    if glyph.isComposite():
        for component in glyph.components:
            turned = getattr(component, "transform", ((1, 0), (0, 1)))
            if turned[0][1] or turned[1][0] or not hasattr(component, "x"):
                sys.exit(f"{name}: the component {component.glyphName} is turned or slanted")
            component.x = otRound(component.x * factor)
    elif glyph.numberOfContours > 0:
        glyph.coordinates = GlyphCoordinates(
            [(otRound(x * factor), y) for x, y in glyph.coordinates]
        )


def squeeze(font: Any, factor: float, characters: Iterable[int] = ()) -> None:  # noqa: ANN401
    """Every x coordinate of the outlines of `font`, each component's x offset and each advance
    times `factor`, rounded, with each left side bearing the outline's new left edge, and the
    slant of `post` and the caret of `hhea` squeezed with them; the glyphs of `characters` keep
    their outlines and advances, and a composite that uses one is written out first."""
    glyf, hmtx = font["glyf"], font["hmtx"].metrics
    order = font.getGlyphOrder()
    kept = kept_glyphs(font, characters)
    for name in order:
        if name not in kept and uses(glyf, name, kept):
            glyf[name] = written_out(glyf[name], glyf)
    for name in order:
        if name not in kept:
            squeeze_glyph(name, glyf[name], factor)
    for name in order:
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        advance = hmtx[name][0] if name in kept else otRound(hmtx[name][0] * factor)
        hmtx[name] = (advance, glyph.xMin if glyph.numberOfContours else 0)
    post, hhea = font["post"], font["hhea"]
    post.italicAngle = math.degrees(math.atan(factor * math.tan(math.radians(post.italicAngle))))
    hhea.caretSlopeRun = otRound(hhea.caretSlopeRun * factor)
    hhea.caretOffset = otRound(hhea.caretOffset * factor)


def instantiate(font: Any, coords: Mapping[str, float]) -> Any:  # noqa: ANN401 - a fontTools face
    """A static face from the variable `font` at the axis coordinates `coords`."""
    if "fvar" not in font:
        sys.exit("--axes: the base face is not a variable font")
    static = instantiateVariableFont(font, dict(coords))
    if "vmtx" in static:
        _ = static["vmtx"].metrics
    if "STAT" in static:
        del static["STAT"]
    return static


def _resolve_vf(
    path: str,
    font: Any,  # noqa: ANN401
    axes: Mapping[str, float] | None,
    extrapolation: Extrapolation | None,
    advances: dict[int, int] | None,
    wdth_fit: tuple[float, str, FitBounds] | None,
) -> tuple[Any, list[str], list[str] | None]:
    """Resolves variable-font fitting, extrapolation, or static instantiation and drops `STAT`."""
    guarded: list[str] = []
    fit_lines: list[str] | None = None
    if wdth_fit is not None and axes:
        font, fit_lines = fit_font(path, wdth_fit[1], wdth_fit[0], axes, wdth_fit[2])
    elif extrapolation is not None:
        font, guarded = extrapolate_font(font, extrapolation, advances)
    elif axes:
        font = instantiate(font, axes)
    else:
        return font, guarded, fit_lines
    if "STAT" in font:
        del font["STAT"]
    return font, guarded, fit_lines


def prepared(
    path: str,
    out: str,
    factor: float | None = None,
    characters: Sequence[int] = (),
    axes: Mapping[str, float] | None = None,
    extrapolation: Extrapolation | None = None,
    advances: dict[int, int] | None = None,
    wdth_fit: tuple[float, str, FitBounds] | None = None,
) -> str:
    """The face at `path` written to `out` at 2048 units per em with TrueType outlines, optionally
    instantiated at variable-font `axes` (with optional 2-axis constant-stroke `wdth_fit`) or
    extrapolated by `extrapolation` and with `factor` squeezed across but for the glyphs of
    `characters`; returns its line of the output."""
    font, guarded, fit_lines = _resolve_vf(
        path, TTFont(path), axes, extrapolation, advances, wdth_fit
    )
    units = font["head"].unitsPerEm
    if units != UPEM:
        scale_upem(font, UPEM)
    converted = truetype(font) if "CFF " in font else 0
    if "GDEF" not in font:
        font["GDEF"] = empty_gdef()
    if factor is not None:
        squeeze(font, factor, characters)
    font.save(out)
    if fit_lines is not None:
        with open(out + ".wdth-fit.tsv", "w") as handle:
            handle.write("".join(line + "\n" for line in fit_lines))
    return _format_prepared(out, units, converted, axes, extrapolation, guarded, factor, characters)


def _format_prepared(
    out: str,
    units: int,
    converted: int,
    axes: Mapping[str, float] | None,
    extrapolation: Extrapolation | None,
    guarded: Sequence[str],
    factor: float | None,
    characters: Sequence[int],
) -> str:
    """Formats the summary line for one prepared face."""
    line = f"{os.path.basename(out)}\t{units} to {UPEM} units per em\t{converted} glyphs converted"
    if extrapolation is not None:
        line = f"{line}\textrapolated {extrapolation.format_spec()} ({len(guarded)} guarded)"
    elif axes:
        shown = ",".join(f"{tag}={value:g}" for tag, value in sorted(axes.items()))
        line = f"{line}\tinstantiated {shown}"
    if factor is None:
        return line
    kept = f", {len(characters)} characters kept" if characters else ""
    return f"{line}\tsqueezed to {factor} across{kept}"


def parse_extrapolate(spec: str) -> tuple[str, Extrapolation]:
    """Parses `STYLE=AXIS:START:END:TX:TY:SX:SY` for `--extrapolate`."""
    style, _, raw = spec.partition("=")
    if style not in STYLES or not raw:
        sys.exit(f"--extrapolate {spec}: not STYLE=AXIS:START:END:TX:TY:SX:SY for one style once")
    return style, Extrapolation.parse(raw)


def parse_axes(spec: str) -> tuple[str, dict[str, float]]:
    """Parses `STYLE=TAG:VAL[,TAG:VAL]...` for `--axes`."""
    style, _, coords_text = spec.partition("=")
    if style not in STYLES or not coords_text:
        sys.exit(f"--axes {spec}: not STYLE=TAG:VAL[,TAG:VAL]... for one style once")
    coords: dict[str, float] = {}
    for item in coords_text.split(","):
        tag, sep, raw = item.partition(":")
        if not sep or len(tag) != 4:
            sys.exit(f"--axes {spec}: bad axis coordinate {item!r}")
        try:
            coords[tag] = float(raw)
        except ValueError:
            sys.exit(f"--axes {spec}: bad axis value {raw!r}")
    return style, coords


def parse_unsqueezed(spec: str) -> tuple[str, list[int]]:
    """Parses `STYLE=U+XXXX,...` for `--unsqueezed`."""
    style, _, codes = spec.partition("=")
    if style not in STYLES or not codes:
        sys.exit(f"--unsqueezed {spec}: not STYLE=U+XXXX,... for one style once")
    return style, [int(code.removeprefix("U+"), 16) for code in codes.split(",")]


def _parse_fit_style(token: str, spec: str) -> tuple[str, FitBounds]:
    """Parses `STYLE[:WDTH_MAX[:WGHT_MIN[:lig]]]` into `(style, FitBounds)`."""
    fields = token.split(":")
    if len(fields) > 4 or fields[0] not in STYLES:
        sys.exit(f"--wdth-fit {spec}: bad style/bounds {token!r}")
    defaults = FitBounds()
    fit_ligatures = False
    if len(fields) == 4:
        if fields[3] != "lig":
            sys.exit(f"--wdth-fit {spec}: bad flag {fields[3]!r}")
        fit_ligatures = True
    try:
        wdth_max = float(fields[1]) if len(fields) >= 2 and fields[1] else defaults.wdth_max
        wght_min = float(fields[2]) if len(fields) >= 3 and fields[2] else defaults.wght_min
    except ValueError:
        sys.exit(f"--wdth-fit {spec}: bad bounds in {token!r}")
    return fields[0], FitBounds(wdth_max=wdth_max, wght_min=wght_min, fit_ligatures=fit_ligatures)


def parse_wdth_fit(spec: str) -> tuple[str, tuple[float, str, FitBounds]]:
    """Parses `STYLE[:WDTH_MAX[:WGHT_MIN]],FACTOR,OFFICE_PATH` for `--wdth-fit`."""
    parts = spec.split(",", 2)
    if len(parts) != 3 or not parts[2]:
        sys.exit(f"--wdth-fit {spec}: not STYLE,FACTOR,OFFICE_PATH for one style once")
    style, bounds = _parse_fit_style(parts[0], spec)
    try:
        factor = float(parts[1])
    except ValueError:
        sys.exit(f"--wdth-fit {spec}: bad factor {parts[1]!r}")
    return style, (factor, parts[2], bounds)


@dataclass
class BaseOptions:
    """Parsed leading options of `base_faces.py` before `STYLE=FILE...`."""

    factor: float | None = None
    kept: dict[str, list[int]] = dataclass_field(default_factory=dict)
    axes: dict[str, dict[str, float]] = dataclass_field(default_factory=dict)
    extrapolations: dict[str, Extrapolation] = dataclass_field(default_factory=dict)
    advances: dict[str, str] = dataclass_field(default_factory=dict)
    wdth_fits: dict[str, tuple[float, str, FitBounds]] = dataclass_field(default_factory=dict)


def _record_unique(table: dict[str, Any], style: str, value: Any, flag: str, spec: str) -> None:  # noqa: ANN401
    """Stores `value` under `style` or exits if `style` was already given for `flag`."""
    if style in table:
        sys.exit(f"{flag} {spec}: for one style once")
    table[style] = value


def _apply_option(parsed: BaseOptions, flag: str, value: str) -> None:
    """Applies one `--flag VALUE` pair into `parsed`."""
    if flag == "--squeeze":
        parsed.factor = float(value)
    elif flag == "--unsqueezed" and parsed.factor is not None:
        style, codes = parse_unsqueezed(value)
        _record_unique(parsed.kept, style, codes, flag, value)
    elif flag == "--axes":
        style, coords = parse_axes(value)
        _record_unique(parsed.axes, style, coords, flag, value)
    elif flag == "--extrapolate":
        style, extrap = parse_extrapolate(value)
        _record_unique(parsed.extrapolations, style, extrap, flag, value)
    elif flag == "--advances":
        style, _, adv_path = value.partition("=")
        if style not in STYLES or not adv_path:
            sys.exit(f"--advances {value}: not STYLE=PATH for one style once")
        _record_unique(parsed.advances, style, adv_path, flag, value)
    elif flag == "--wdth-fit":
        style, fit_spec = parse_wdth_fit(value)
        _record_unique(parsed.wdth_fits, style, fit_spec, flag, value)
    else:
        sys.exit(__doc__)


def options(pairs: list[str]) -> tuple[BaseOptions, list[str]]:
    """Parses leading flags (`--squeeze`, `--unsqueezed`, `--axes`, `--extrapolate`) and returns
    `(BaseOptions, remaining_pairs)`."""
    parsed = BaseOptions()
    while pairs and pairs[0].startswith("--"):
        if len(pairs) < 3:
            sys.exit(__doc__)
        _apply_option(parsed, pairs[0], pairs[1])
        pairs = pairs[2:]
    overlap = set(parsed.axes) & set(parsed.extrapolations)
    if overlap:
        sys.exit(f"--extrapolate conflicts with --axes on {', '.join(sorted(overlap))}")
    return parsed, pairs


def slant(degrees: float) -> tuple[float, float, float, float, float, float]:
    """The shear that slants an outline to the right by `degrees`, as an affine transform."""
    return (1, 0, math.tan(math.radians(degrees)), 1, 0, 0)


def slanted(path: str, out: str, degrees: float) -> str:
    """The face at `path` written to `out`, which may be `path` itself, with each glyph slanted
    to the right by `degrees`; returns its line of the output."""
    with open(path, "rb") as file:
        font: Any = TTFont(io.BytesIO(file.read()))
    glyphs = font.getGlyphSet()
    drawn = {}
    for name in font.getGlyphOrder():
        recording = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(recording)
        pen = TTGlyphPen(None)
        recording.replay(TransformPen(pen, slant(degrees)))
        drawn[name] = pen.glyph()
    glyf, hmtx = font["glyf"], font["hmtx"].metrics
    for name, glyph in drawn.items():
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx[name] = (hmtx[name][0], glyph.xMin if glyph.numberOfContours else 0)
    font["post"].italicAngle = -degrees
    hhea = font["hhea"]
    hhea.caretSlopeRise = font["head"].unitsPerEm
    hhea.caretSlopeRun = round(hhea.caretSlopeRise * slant(degrees)[2])
    font.save(out)
    upright, name = os.path.basename(path), os.path.basename(out)
    return f"{name}\t{upright} slanted by {degrees:g} degrees\t{len(drawn)} glyphs"


def write_slanted(out: str, family: str, written: set[str], arguments: Sequence[str]) -> None:
    """The styles of `--slant DEGREES STYLE=UPRIGHT...`, each from a style in `written`, a style
    that is its own UPRIGHT last, so that the others take it upright."""
    if len(arguments) < 2:
        sys.exit("--slant needs DEGREES and at least one STYLE=UPRIGHT")
    try:
        degrees = float(arguments[0])
    except ValueError:
        sys.exit(f"--slant {arguments[0]}: not a number of degrees")
    pairs: list[tuple[str, str]] = []
    for pair in arguments[1:]:
        style, _, upright = pair.partition("=")
        own = style == upright
        named = style in (slanted_style for slanted_style, _ in pairs)
        if style not in STYLES or named or upright not in written or (style in written) != own:
            sys.exit(f"{pair}: not STYLE=UPRIGHT, UPRIGHT a style written above")
        pairs.append((style, upright))
        written.add(style)
    face = os.path.join(out, f"{family}-{{}}.ttf")
    for style, upright in sorted(pairs, key=lambda pair: pair[0] == pair[1]):
        print(slanted(face.format(upright), face.format(style), degrees))


def _check_written_styles(opts: BaseOptions, written: set[str]) -> None:
    """Exits if any style-scoped option names a style not written."""
    for flag, mapping in (
        ("--unsqueezed", opts.kept),
        ("--axes", opts.axes),
        ("--extrapolate", opts.extrapolations),
        ("--advances", opts.advances),
        ("--wdth-fit", opts.wdth_fits),
    ):
        missing = set(mapping) - written
        if missing:
            sys.exit(f"{flag} {', '.join(sorted(missing))}: a style not written")


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    slants: list[str] | None = None
    if "--slant" in arguments:
        at = arguments.index("--slant")
        arguments, slants = arguments[:at], arguments[at + 1 :]
    if len(arguments) < 4:
        sys.exit(__doc__)
    out, base, family = arguments[0], arguments[1], arguments[2]
    opts, pairs = options(arguments[3:])
    os.makedirs(out, exist_ok=True)
    written = set()
    for pair in pairs:
        style, _, name = pair.partition("=")
        if style not in STYLES or not name:
            sys.exit(f"{pair}: not STYLE=FILE with STYLE one of {', '.join(STYLES)}")
        path = os.path.join(out, f"{family}-{style}.ttf")
        adv_path = opts.advances.get(style)
        print(
            prepared(
                os.path.join(base, name),
                path,
                opts.factor,
                opts.kept.get(style, []),
                opts.axes.get(style),
                opts.extrapolations.get(style),
                read_advances(adv_path) if adv_path else None,
                opts.wdth_fits.get(style),
            )
        )
        written.add(style)
    _check_written_styles(opts, written)
    if slants is not None:
        write_slanted(out, family, written, slants)
    return 0


if __name__ == "__main__":
    sys.exit(main())

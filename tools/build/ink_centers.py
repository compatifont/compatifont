"""ink_centers.py OFFICE DRAFT [OFFICE DRAFT...] [--top N] [--show CHARS] [--apply OUT]: where the
ink of each draft glyph sits across its advance, against the Office face's glyph of the same
character: the horizontal center of the ink box (the middle of its left and right edges), draft
less Office, in em.

The glyphs compared are those of the characters that both faces map, whose glyphs both have ink.
Per face it prints the glyphs compared and those more than 0.01 em off, by script (Latin first),
the N largest differences, and the characters of --show (default "f"). Arabic glyphs, with the
common characters that the Arabic script uses (such as the Arabic comma and tatweel) and every
glyph of the build's Arabic part (named `ar` and the code point), are counted but never moved: a joining letter's ink is placed by its joining edges,
which must stay at the advance's edges.

With --apply, each glyph outside Arabic is moved sideways so that its ink center is the Office
glyph's, to the nearest unit: a simple glyph's points, a composite glyph's components by one
offset (after the glyphs that it uses moved, so that its own center lands on the Office center),
and its left side bearing in `hmtx` with it; nothing moves up or down, and no advance, kerning or
place changes. Each face is written to OUT under its own file name.

`uv run -q --with fonttools python3 -I -B ink_centers.py OFFICE DRAFT ... [--apply OUT]`
"""
import argparse
import os
import re
import unicodedata

from fontTools import unicodedata as ucd
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

LIMIT = 0.01
# The names that the build gives the glyphs of its Arabic part, which come from the Arabic base.
ARABIC_PART = re.compile(r"ar[0-9A-F]{4,5}(\.|$)")


def bounds(font, name):
    """The ink box of glyph `name` (components drawn), or None for a glyph without ink."""
    pen = BoundsPen(font.getGlyphSet())
    font.getGlyphSet()[name].draw(pen)
    return pen.bounds


def center(box):
    return (box[0] + box[2]) / 2


def script_of(code):
    """The script of a character, `Arab` also for a common one that the Arabic script uses."""
    return "Arab" if "Arab" in ucd.script_extension(chr(code)) else ucd.script(chr(code))


def compared(office, draft):
    """(character, draft glyph, center difference in units, script) of each shared character."""
    o_cmap, d_cmap = office.getBestCmap(), draft.getBestCmap()
    scale = draft["head"].unitsPerEm / office["head"].unitsPerEm
    rows = []
    for code, name in sorted(d_cmap.items()):
        if code not in o_cmap:
            continue
        ours, theirs = bounds(office, o_cmap[code]), bounds(draft, name)
        if ours is None or theirs is None:
            continue
        script = "Arab" if ARABIC_PART.match(name) else script_of(code)
        rows.append((code, name, center(theirs) - center(ours) * scale, script))
    return rows


def label(code):
    return f"U+{code:04X} {chr(code)!s} {unicodedata.name(chr(code), '?').lower()}"


def report(path, rows, upem, top, show):
    print(os.path.basename(path))
    by_script = {}
    for code, _, difference, script in rows:
        total, off = by_script.get(script, (0, 0))
        by_script[script] = (total + 1, off + (abs(difference) / upem > LIMIT))
    order = sorted(by_script, key=lambda s: (s != "Latn", -by_script[s][0]))
    print("  more than 0.01 em off, by script: " + ", ".join(
        f"{s} {by_script[s][1]} of {by_script[s][0]}" for s in order))
    off = sum(v[1] for v in by_script.values())
    print(f"  all: {off} of {len(rows)}")
    outside = [r for r in rows if r[3] != "Arab"]
    for code, _, difference, script in sorted(outside, key=lambda r: -abs(r[2]))[:top]:
        print(f"    {difference / upem:+.3f} em  {script}  {label(code)}")
    for code, _, difference, _ in rows:
        if chr(code) in show:
            print(f"  shown: {difference / upem:+.3f} em  {label(code)}")


def shift_glyph(font, name, dx):
    """Moves glyph `name` by `dx` units across, with its left side bearing."""
    glyph = font["glyf"][name]
    if glyph.isComposite():
        for component in glyph.components:
            component.x += dx
    elif glyph.numberOfContours > 0:
        coordinates = glyph.coordinates
        for index in range(len(coordinates)):
            x, y = coordinates[index]
            coordinates[index] = (x + dx, y)
    glyph.recalcBounds(font["glyf"])
    advance, _ = font["hmtx"][name]
    font["hmtx"][name] = (advance, glyph.xMin if hasattr(glyph, "xMin") else 0)


def apply(office, draft, rows):
    """Moves each glyph outside Arabic to the Office ink center: simple glyphs first, then each
    composite by what its own center still needs. The glyphs moved."""
    glyf = draft["glyf"]
    upem_scale = draft["head"].unitsPerEm / office["head"].unitsPerEm
    o_cmap = office.getBestCmap()
    targets = {name: center(bounds(office, o_cmap[code])) * upem_scale
               for code, name, _, script in rows if script != "Arab"}
    moved = 0
    for name in sorted(targets, key=lambda n: glyf[n].isComposite()):
        dx = round(targets[name] - center(bounds(draft, name)))
        if dx:
            shift_glyph(draft, name, dx)
            moved += 1
    return moved


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("faces", nargs="+")
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument("--show", default="f")
    parser.add_argument("--apply")
    args = parser.parse_args()
    if len(args.faces) % 2:
        raise SystemExit("give the faces in pairs: OFFICE DRAFT")
    for office_path, draft_path in zip(args.faces[::2], args.faces[1::2]):
        office, draft = TTFont(office_path), TTFont(draft_path)
        upem = draft["head"].unitsPerEm
        rows = compared(office, draft)
        report(draft_path, rows, upem, args.top, args.show)
        if args.apply:
            moved = apply(office, draft, rows)
            os.makedirs(args.apply, exist_ok=True)
            draft.save(os.path.join(args.apply, os.path.basename(draft_path)))
            after = compared(office, draft)
            off = sum(1 for r in after if r[3] != "Arab" and abs(r[2]) / upem > LIMIT)
            print(f"  applied: {moved} glyphs moved; outside Arabic, more than 0.01 em off now {off} of "
                  f"{sum(1 for r in after if r[3] != 'Arab')}")


if __name__ == "__main__":
    main()

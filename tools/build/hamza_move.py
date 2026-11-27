"""hamza_move.py OUT OFFICE DRAFT...: moves the hamza contour of each form of an Arabic letter with
hamza above in the faces of a draft up to the top of the Office face's hamza in the same form, one
measured amount per glyph, and nothing else.

The letters with hamza above are the code points whose Unicode name has `HAMZA ABOVE` (with the
wavy hamza, the presentation forms and the yeh-hamza ligatures). Each is shaped with HarfBuzz
alone, after a joiner, before one, between two, and after a lam, in the draft face and in the
Office face of its family and style in OFFICE (name IDs 1 and 2, the draft's family taken back to
the Office family by `own_names.OWN`); each draft glyph so reached pairs with the Office glyph of
the same text. In each glyph, of both faces, the hamza is the contours that the same form of the
letter without the hamza (the code point whose name lacks `WITH HAMZA ABOVE`, shaped in the same
text) does not have, compared by shape at any place; where no such letter exists, the contours
whose shape is one that the hamza has in another glyph of that face, or else the one contour of
the nearest size to such a hamza. The amount is the Office
hamza's ink top less the draft hamza's, in the draft's units, which equal the Office face's; a
glyph that the texts pair with Office glyphs whose hamza tops differ takes the amount of its first
text, and is counted.

Writes each face to OUT (a face without a moved glyph as it was) with the list FACE.hamza.tsv of the moved glyphs (name, the indices of
its moved contours, the amount, and the text that paired it, as code points), which
`outline_check.py --hamza` reads. Prints per face the counts and the amounts, never a value of the
Office face.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B hamza_move.py OUT OFFICE DRAFT... [--sheet]`

--sheet also draws OUT/FACE.hamza.png: per paired glyph the draft's glyph before and after the
move and the Office glyph, the hamza's contours in red; for reading in the scratch folder only.
"""
import collections
import os
import shutil
import sys
import unicodedata

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import own_names  # noqa: E402
import own_vdmx  # noqa: E402

ZWJ, LAM = "\u200d", "\u0644"
CONTEXTS = ("{}", ZWJ + "{}", "{}" + ZWJ, ZWJ + "{}" + ZWJ, LAM + "{}", ZWJ + LAM + "{}")
TOLERANCE = 3
SIZE_LIMIT = 0.15
HAMZA_PHRASES = (" WITH WAVY HAMZA ABOVE", " WITH HAMZA ABOVE", " AND HAMZA ABOVE")


def hamza_letters():
    """{code: the code of the same letter without the hamza, or None} of the letters with hamza above."""
    found = {}
    for code in [*range(0x0600, 0x0900), *range(0xFB50, 0xFF00)]:
        name = unicodedata.name(chr(code), "")
        if "HAMZA ABOVE" not in name or not unicodedata.category(chr(code)).startswith("L"):
            continue
        plain = name
        for phrase in HAMZA_PHRASES:
            plain = plain.replace(phrase, "")
        try:
            found[code] = ord(unicodedata.lookup(plain)) if plain != name else None
        except KeyError:
            found[code] = None
    return found


class Face:
    def __init__(self, path):
        self.font = TTFont(path)
        self.order = self.font.getGlyphOrder()
        self.glyph_set = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.hb = hb.Font(hb.Face(open(path, "rb").read()))

    def glyph(self, text, position):
        """The glyph that draws the character at `position` of `text`: the one glyph of the cluster
        that holds it (a ligature's cluster starts before it), or None."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.hb, buffer)
        clusters = sorted({info.cluster for info in buffer.glyph_infos})
        holding = max((cluster for cluster in clusters if cluster <= position), default=None)
        hidden = {self.cmap.get(ord(ZWJ)), self.cmap.get(0x20)}
        names = [self.order[info.codepoint] for info in buffer.glyph_infos if info.cluster == holding]
        names = [name for name in names if name not in hidden]
        return names[0] if len(names) == 1 and names[0] != ".notdef" else None

    def contours(self, name):
        """The glyph's contours, components decomposed, each as a list of (x, y, on curve)."""
        recording = DecomposingRecordingPen(self.glyph_set)
        self.glyph_set[name].draw(recording)
        pen = TTGlyphPen(None)
        recording.replay(pen)
        glyph = pen.glyph()
        if glyph.numberOfContours <= 0:
            return []
        found, start = [], 0
        for end in glyph.endPtsOfContours:
            found.append([(x, y, flag & 1) for (x, y), flag in zip(glyph.coordinates[start:end + 1], glyph.flags[start:end + 1])])
            start = end + 1
        return found


def same_shape(a, b):
    """Whether contours `a` and `b` have one shape at any place: the same points, each within
    `TOLERANCE` of the same move, as the rounding of a scaled outline leaves them."""
    if len(a) != len(b) or any(p[2] != q[2] for p, q in zip(a, b)):
        return False
    dx = sum(p[0] - q[0] for p, q in zip(a, b)) / len(a)
    dy = sum(p[1] - q[1] for p, q in zip(a, b)) / len(a)
    return all(abs(p[0] - q[0] - dx) <= TOLERANCE and abs(p[1] - q[1] - dy) <= TOLERANCE for p, q in zip(a, b))


def box_size(contour):
    xs, ys = [x for x, _, _ in contour], [y for _, y, _ in contour]
    return max(xs) - min(xs), max(ys) - min(ys)


def top(contours):
    """The ink top of `contours`, their curves' extremes, not their off-curve points."""
    pen = BoundsPen(None)
    for contour in contours:
        draw_contour(pen, [(x, y) for x, y, _ in contour], [on for _, _, on in contour])
    return pen.bounds[3] if pen.bounds else None


def draw_contour(pen, points, flags):
    """Draws one TrueType contour (quadratic, with implied on-curve points) with `pen`."""
    count = len(points)
    start = next((i for i in range(count) if flags[i]), None)
    if start is None:
        pen.qCurveTo(*points, None)
        return
    pen.moveTo(points[start])
    offs = []
    for step in range(1, count + 1):
        index = (start + step) % count
        if flags[index]:
            if offs:
                pen.qCurveTo(*offs, points[index])
                offs = []
            else:
                pen.lineTo(points[index])
        else:
            offs.append(points[index])
    pen.closePath()


def hamza_indices(contours, plain_contours, shapes):
    """The indices of the hamza's contours and how they were found: those that the plain letter
    lacks; or those of a shape that the hamza has in another glyph; or, failing both, the one
    contour whose box is nearest in size to such a hamza's, within `SIZE_LIMIT` of its width plus
    its height (a ligature's hamza may have other points)."""
    if plain_contours is not None:
        left = list(plain_contours)
        found = []
        for index, contour in enumerate(contours):
            match = next((other for other in left if same_shape(contour, other)), None)
            if match is None:
                found.append(index)
            else:
                left.remove(match)
        if found and len(found) < len(contours):
            return found, "plain"
    found = [index for index, contour in enumerate(contours) if any(same_shape(contour, other) for other in shapes)]
    if found and len(found) < len(contours):
        return found, "shape"
    if len(contours) < 2 or not shapes:
        return [], "none"
    sizes = [box_size(other) for other in shapes]

    def distance(contour):
        width, height = box_size(contour)
        return min(abs(width - w) / w + abs(height - h) / h for w, h in sizes)

    nearest = min(range(len(contours)), key=lambda index: distance(contours[index]))
    return ([nearest], "size") if distance(contours[nearest]) <= SIZE_LIMIT else ([], "none")


def pairs(draft, office, letters):
    """[(draft glyph, Office glyph, text, plain text, the letter's position)] of the texts in which
    each face draws the letter with one glyph."""
    found = []
    for code, plain in letters.items():
        if code not in draft.cmap or code not in office.cmap:
            continue
        for context in CONTEXTS:
            text, position = context.format(chr(code)), context.index("{}")
            ours, theirs = draft.glyph(text, position), office.glyph(text, position)
            if ours is None or theirs is None:
                continue
            plain_text = context.format(chr(plain)) if plain is not None and plain in draft.cmap and plain in office.cmap else None
            found.append((ours, theirs, text, plain_text, position))
    return found


def hamzas(face, found, which):
    """{glyph: (hamza contour indices, how found)} of the glyphs of `face` (`which` 0 for the draft,
    1 for the Office face) in `found`, with the hamza shapes learned from the glyphs with a plain
    letter."""
    result, shapes = {}, []
    for entry in found:
        name, plain_text, position = entry[which], entry[3], entry[4]
        if plain_text is None or name in result:
            continue
        plain = face.glyph(plain_text, position)
        if plain is None:
            continue
        contours = face.contours(name)
        indices, how = hamza_indices(contours, face.contours(plain), [])
        if how == "plain":
            result[name] = (indices, how)
            shapes.extend(contours[index] for index in indices)
    for entry in found:
        name = entry[which]
        if name not in result:
            result[name] = hamza_indices(face.contours(name), None, shapes)
    return {name: value for name, value in result.items() if value[0]}


def flattened(contour, steps=8):
    """The contour as a closed polygon, its quadratic curves cut into `steps` lines each."""
    count = len(contour)
    start = next((i for i in range(count) if contour[i][2]), 0)
    ring = [contour[(start + i) % count] for i in range(1, count + 1)]
    current = contour[start][:2]
    points = [current]
    for index, (x, y, on) in enumerate(ring):
        if on:
            current = (x, y)
            points.append(current)
            continue
        nx, ny, next_on = ring[(index + 1) % count]
        end = (nx, ny) if next_on else ((x + nx) / 2, (y + ny) / 2)
        for step in range(1, steps + 1):
            t = step / steps
            points.append(((1 - t) ** 2 * current[0] + 2 * (1 - t) * t * x + t * t * end[0], (1 - t) ** 2 * current[1] + 2 * (1 - t) * t * y + t * t * end[1]))
        current = end
    return points


def sheet(path, cells):
    """Draws rows of glyph cells (label, [(contours, red indices)] per column) to the PNG `path`,
    the hamza's contours in red, the rest in black, on one baseline per row, at one scale that fits
    the highest and lowest point of every cell."""
    from PIL import Image, ImageDraw

    ys = [y for _, columns in cells for contours, _ in columns for contour in contours for _, y, _ in contour]
    low, high = min(ys, default=-600), max(ys, default=2300)
    size = 220
    scale = (size - 20) / (high - low)
    baseline = 10 + round(high * scale)
    image = Image.new("RGB", (size * 3 + 160, size * len(cells)), "white")
    draw = ImageDraw.Draw(image)
    for row, (label, columns) in enumerate(cells):
        top_y = row * size
        draw.text((4, top_y + 8), label, fill="black")
        draw.line([(0, top_y), (image.width, top_y)], fill=(200, 200, 200))
        for column, (contours, red) in enumerate(columns):
            left = 160 + column * size + 20
            draw.line([(left, top_y + baseline), (left + size - 40, top_y + baseline)], fill=(170, 200, 255))
            for index, contour in enumerate(contours):
                polygon = [(left + x * scale, top_y + baseline - y * scale) for x, y in flattened(contour)]
                draw.line(polygon + polygon[:1], fill=(220, 0, 0) if index in red else "black", width=2)
    image.save(path)


def move(font, name, indices, amount):
    """Moves the contours `indices` of glyph `name` up by `amount`, components decomposed first."""
    glyf = font["glyf"]
    glyph = glyf[name]
    if glyph.isComposite():
        recording = DecomposingRecordingPen(font.getGlyphSet())
        font.getGlyphSet()[name].draw(recording)
        pen = TTGlyphPen(None)
        recording.replay(pen)
        glyph = glyf[name] = pen.glyph()
    start = 0
    coordinates = glyph.coordinates
    for index, end in enumerate(glyph.endPtsOfContours):
        if index in indices:
            for point in range(start, end + 1):
                x, y = coordinates[point]
                coordinates[point] = (x, y + amount)
        start = end + 1
    glyph.recalcBounds(glyf)


def main():
    arguments = [argument for argument in sys.argv[1:] if argument != "--sheet"]
    if len(arguments) < 3:
        sys.exit(__doc__)
    out, office_dir, paths = arguments[0], arguments[1], arguments[2:]
    os.makedirs(out, exist_ok=True)
    office_faces = own_vdmx.office_faces(office_dir)
    family_of = {own.lower(): family for family, own in own_names.OWN.items()}
    letters = hamza_letters()
    for path in paths:
        draft = Face(path)
        family, style = own_vdmx.names(draft.font)
        office_face = office_faces.get((family_of.get(family, family), style))
        base = os.path.basename(path)
        if office_face is None:
            print(f"{base}: no Office face of its family and style", flush=True)
            continue
        office = Face(office_face.path)
        found = pairs(draft, office, letters)
        ours, theirs = hamzas(draft, found, 0), hamzas(office, found, 1)
        amounts, rows, conflicts, missing, office_of = {}, {}, set(), set(), {}
        for draft_name, office_name, text, _, _ in found:
            if draft_name not in ours or office_name not in theirs:
                missing.add(draft_name)
                continue
            contours, office_contours = draft.contours(draft_name), office.contours(office_name)
            draft_top = top([contours[index] for index in ours[draft_name][0]])
            amount = round(top([office_contours[index] for index in theirs[office_name][0]]) - draft_top)
            if draft_name in amounts:
                conflicts.update([draft_name] if amounts[draft_name] != amount else [])
                continue
            amounts[draft_name], office_of[draft_name] = amount, office_name
            codes = " ".join(f"{ord(char):04X}" for char in text)
            rows[draft_name] = (",".join(str(index) for index in ours[draft_name][0]), amount, codes, ours[draft_name][1], theirs[office_name][1])
        missing -= set(amounts)
        empty = {name for name in missing if not draft.contours(name)}
        missing -= empty
        moved = {name: amount for name, amount in amounts.items() if amount > 0}
        lower = {name: amount for name, amount in amounts.items() if amount < 0}
        with open(os.path.join(out, f"{base}.hamza.tsv"), "w") as listing:
            for name in sorted(moved):
                listing.write("\t".join(str(value) for value in (name, *rows[name][:3])) + "\n")
        with open(os.path.join(out, f"{base}.hamza-all.tsv"), "w") as listing:
            listing.write("glyph\tcontours\tamount\ttext\tfound in the draft\tfound in the Office face\tmoved\n")
            for name in sorted(rows):
                listing.write("\t".join(str(value) for value in (name, *rows[name], "yes" if name in moved else "no")) + "\n")
        before = {name: draft.contours(name) for name in rows}
        for name, amount in moved.items():
            move(draft.font, name, set(ours[name][0]), amount)
        if moved:
            draft.font.save(os.path.join(out, base))
        else:
            shutil.copyfile(path, os.path.join(out, base))
        if "--sheet" in sys.argv and rows:
            moved_face = Face(os.path.join(out, base))
            sheet(os.path.join(out, f"{base}.hamza.png"), [
                (f"{name}\n{rows[name][1]:+d}{' moved' if name in moved else ''}\n{rows[name][3]}/{rows[name][4]}",
                 [(before[name], set(ours[name][0])), (moved_face.contours(name), set(ours[name][0])),
                  (office.contours(office_of[name]), set(theirs[office_of[name]][0]))])
                for name in sorted(rows)
            ])
        values = sorted(moved.values())
        spread = f" ({values[0]} to {values[-1]} units, median {values[len(values) // 2]})" if values else ""
        ways = collections.Counter(f"{row[3]}/{row[4]}" for row in rows.values())
        print(
            f"{base}: {len(amounts)} hamza glyphs paired (found in the draft/Office face by {dict(sorted(ways.items()))}), "
            f"{len(moved)} moved up{spread}, {len(amounts) - len(moved) - len(lower)} at the Office top, "
            f"{len(lower)} left where the Office hamza is lower ({min(lower.values(), default=0)} to {max(lower.values(), default=0)} units), "
            f"{len(conflicts)} with differing Office tops, {len(empty)} empty in the draft, "
            f"{len(missing)} without a hamza found{': ' if missing else ''}{' '.join(sorted(missing))}",
            flush=True,
        )

if __name__ == "__main__":
    main()

"""vowel_marks.py OUT OFFICE DRAFT... [--sheet]: moves the outline of each Arabic vowel mark glyph
of a draft's faces up or down by one measured amount per glyph, so that its ink lands where the
Office mark's ink lands; the anchors and `GPOS` stay as they are, so the marks' places stay the
Office face's.

The vowel marks are the Arabic combining marks whose Unicode name has FATHA, DAMMA, KASRA,
SHADDA, SUKUN, SUPERSCRIPT ALEF or SUBSCRIPT ALEF, with maddah and the hamza marks (U+0653 to
U+0655, U+065F). Each is shaped with HarfBuzz on each Arabic
letter that both faces map, alone and after a shadda, in the draft face and in the Office face of
its family and style in OFFICE (name IDs 1 and 2, the draft's family taken back to the Office
family by `own_names.OWN`). Where both faces give the letter's cluster one mark glyph (a shadda
and a vowel that both faces join into one glyph count), that glyph draws the mark, and the
draft's pairs with the Office's. For each pair the amount is
the Office ink's edge that faces the letter less the draft ink's, at their shaped places: the
bottom of a mark whose Office ink lies above the baseline in the middle, the top of one below. A
glyph takes the median of its texts' amounts; the spread is printed.

Writes each face to OUT (a face without a moved glyph as it was), the list FACE.marks.tsv of the
moved glyphs (name, amount, the texts measured, the spread), which `outline_check.py --marks`
reads, and with --sheet OUT/FACE.marks.png, per glyph a letter with the mark before and after the
move beside the Office face's, for the scratch folder only. Prints per face the counts and the
amounts, never a value of the Office face.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py [--with pillow] python3 -I -B vowel_marks.py OUT OFFICE DRAFT... [--sheet]`
"""
import collections
import os
import shutil
import statistics
import sys
import unicodedata

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hamza_move  # noqa: E402
import own_names  # noqa: E402
import own_vdmx  # noqa: E402

VOWEL_WORDS = ("FATHA", "DAMMA", "KASRA", "SHADDA", "SUKUN", "SUPERSCRIPT ALEF", "SUBSCRIPT ALEF")
MADDAH_AND_HAMZA = (0x0653, 0x0654, 0x0655, 0x065F)
SHADDA = 0x0651
LETTERS = [*range(0x0620, 0x064B), *range(0x066E, 0x06D4), *range(0x06EE, 0x0700), *range(0x0750, 0x0780)]
MARK = 3


def vowel_marks():
    found = []
    for code in [*range(0x0610, 0x0700), *range(0x0750, 0x0780), *range(0x08D3, 0x0900)]:
        name = unicodedata.name(chr(code), "")
        if unicodedata.category(chr(code)) == "Mn" and (any(word in name for word in VOWEL_WORDS) or code in MADDAH_AND_HAMZA):
            found.append(code)
    return found


class Face(hamza_move.Face):
    def __init__(self, path):
        super().__init__(path)
        gdef = self.font["GDEF"].table if "GDEF" in self.font else None
        self.classes = gdef.GlyphClassDef.classDefs if gdef and gdef.GlyphClassDef else {}

    def cluster(self, text):
        """([(mark glyph, x, y)] in logical order, [(glyph, x, y)] of all) of the first letter's
        cluster, at their shaped places, or None when the text does not stay one cluster."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.hb, buffer)
        if len({info.cluster for info in buffer.glyph_infos}) != 1:
            return None
        pen, glyphs = 0, []
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            glyphs.append((self.order[info.codepoint], pen + position.x_offset, position.y_offset))
            pen += position.x_advance
        return [glyph for glyph in reversed(glyphs) if self.classes.get(glyph[0]) == MARK], glyphs

    def drawn(self, glyphs, moved=None):
        """The contours of `glyphs` [(glyph, x, y)] at their places, and the indices of the marks'."""
        contours, marks = [], set()
        for name, x, y in glyphs:
            own = (moved or {}).get(name) or self.contours(name)
            if self.classes.get(name) == MARK:
                marks.update(range(len(contours), len(contours) + len(own)))
            contours.extend([[(px + x, py + y, on) for px, py, on in contour] for contour in own])
        return contours, marks

    def box(self, name):
        pen = BoundsPen(None)
        for contour in self.contours(name):
            hamza_move.draw_contour(pen, [(x, y) for x, y, _ in contour], [on for _, _, on in contour])
        return pen.bounds


def measure(draft, office, vowels):
    """{draft glyph: ([amounts], [texts], Office glyph, (draft glyphs, Office glyphs) of its first
    text at their places)} of the draft's vowel mark glyphs."""
    found = collections.defaultdict(lambda: ([], [], None, None))
    boxes = {}

    def box(face, name):
        key = (id(face), name)
        if key not in boxes:
            boxes[key] = face.box(name)
        return boxes[key]

    letters = [code for code in LETTERS if code in draft.cmap and code in office.cmap]
    for vowel in vowels:
        for letter in letters:
            for marks in ([vowel], [SHADDA, vowel]) if vowel != SHADDA else ([vowel],):
                text = chr(letter) + "".join(map(chr, marks))
                ours, theirs = draft.cluster(text), office.cluster(text)
                if not ours or not theirs or len(ours[0]) != 1 or len(theirs[0]) != 1:
                    continue
                for (name, _, dy), (office_name, _, office_dy) in zip(ours[0], theirs[0]):
                    ours_box, theirs_box = box(draft, name), box(office, office_name)
                    if ours_box is None or theirs_box is None:
                        continue
                    above = theirs_box[1] + theirs_box[3] + 2 * office_dy > 0
                    edge = (lambda b, d: b[1] + d) if above else (lambda b, d: b[3] + d)
                    amounts, texts, _, _ = found[name]
                    amounts.append(round(edge(theirs_box, office_dy) - edge(ours_box, dy)))
                    texts.append(text)
                    found[name] = (amounts, texts, office_name, (ours[1], theirs[1]) if found[name][3] is None else found[name][3])
    return found


def main():
    arguments = [argument for argument in sys.argv[1:] if argument != "--sheet"]
    if len(arguments) < 3:
        sys.exit(__doc__)
    out, office_dir, paths = arguments[0], arguments[1], arguments[2:]
    os.makedirs(out, exist_ok=True)
    office_faces = own_vdmx.office_faces(office_dir)
    family_of = {own.lower(): family for family, own in own_names.OWN.items()}
    vowels = vowel_marks()
    for path in paths:
        draft = Face(path)
        family, style = own_vdmx.names(draft.font)
        office_face = office_faces.get((family_of.get(family, family), style))
        base = os.path.basename(path)
        if office_face is None:
            print(f"{base}: no Office face of its family and style", flush=True)
            continue
        office = Face(office_face.path)
        found = measure(draft, office, vowels)
        amounts = {name: round(statistics.median(values[0])) for name, values in found.items()}
        spreads = {name: max(values[0]) - min(values[0]) for name, values in found.items()}
        moved = {name: amount for name, amount in amounts.items() if amount != 0}
        with open(os.path.join(out, f"{base}.marks.tsv"), "w") as listing:
            for name in sorted(moved):
                listing.write(f"{name}\t{moved[name]}\t{len(found[name][1])}\t{spreads[name]}\n")
        before = {name: draft.contours(name) for name in moved}
        for name, amount in moved.items():
            hamza_move.move(draft.font, name, set(range(len(before[name]))), amount)
        if moved:
            draft.font.save(os.path.join(out, base))
        else:
            shutil.copyfile(path, os.path.join(out, base))
        if "--sheet" in sys.argv and moved:
            after = Face(os.path.join(out, base))
            cells = []
            for name in sorted(moved, key=lambda n: -abs(moved[n])):
                _, texts, _, (ours, theirs) = found[name]
                cells.append((f"{name}\n{moved[name]:+d}, spread {spreads[name]}\n{texts[0].encode('unicode_escape').decode()}", [
                    draft.drawn(ours, {name: before[name]}), after.drawn(ours), office.drawn(theirs)]))
            hamza_move.sheet(os.path.join(out, f"{base}.marks.png"), cells)
        values = sorted(moved.values())
        spread = f" ({values[0]} to {values[-1]} units, median {values[len(values) // 2]})" if values else ""
        print(
            f"{base}: {len(found)} vowel mark glyphs measured, {len(moved)} moved{spread}, "
            f"{len(found) - len(moved)} at the Office ink, {sum(1 for s in spreads.values() if s > 2)} with texts "
            f"that differ by more than 2 units (largest {max(spreads.values(), default=0)})",
            flush=True,
        )


if __name__ == "__main__":
    main()

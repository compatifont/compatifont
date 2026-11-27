"""How close the Arabic of candidate faces comes to an Office face's widths, to choose the base of
the open fonts' Arabic, whose outlines may not be scaled.

Shapes each word of SAMPLE (text written for this, one line per sentence) with HarfBuzz in OFFICE
and in each FACE, and each Arabic letter of SAMPLE in its four forms (between tatweels as the
form needs), and prints per face, nearest to Office first: the median of the word widths over
Office's, the words within 5 % and 10 % of Office's, and the letter forms within 10 % of Office's
advance (a form much wider than Office's reaches over its neighbours in a draft; a much narrower
one leaves a gap). A FACE may name the instance of a variable face as FILE@AXIS=VALUE,...

With --single LINES OUT_PNG, also draws the lines of LINES (text with marks above and below) in
Office and in each FACE at single spacing (each face's Windows ascent plus descent), the lines in
turn red and blue, and prints per face the pixels where the ink of two neighbouring lines meets.

With --touch, also prints per face the spaces of SAMPLE where the ink of the words on the two sides
meets or comes within 0.1 em (so that the two words read as one), and marks them on the sheet.

With --sheet OUT_PNG, also draws each line of SAMPLE in Office and below it in each face of
--sheet-faces (by default the 6 nearest), each with its own widths, at the same size.

`uv run -q --with uharfbuzz --with freetype-py --with pillow python3 -I -B arabic_widths.py OFFICE SAMPLE FACE... [--sheet OUT_PNG] [--sheet-faces N] [--size PX] [--touch] [--single LINES OUT_PNG]`
"""
import argparse
import os
import statistics
import sys

import uharfbuzz as hb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arabic_forms import FORMS  # noqa: E402

TATWEEL = 0x0640


def arabic_letter(code):
    return 0x0620 <= code <= 0x064A or 0x0671 <= code <= 0x06D3


class Face:
    def __init__(self, spec):
        path, _, axes = spec.partition("@")
        self.path, self.label = path, os.path.basename(path) + (f"@{axes}" if axes else "")
        self.variations = {k: float(v) for k, v in (part.split("=") for part in axes.split(","))} if axes else {}
        self.face = hb.Face(open(path, "rb").read())
        self.font = hb.Font(self.face)
        if self.variations:
            self.font.set_variations(self.variations)
        self.upem = self.face.upem

    def shape(self, codes):
        buffer = hb.Buffer()
        buffer.add_codepoints(codes)
        buffer.guess_segment_properties()
        hb.shape(self.font, buffer, {})
        return buffer

    def width(self, codes):
        return sum(p.x_advance for p in self.shape(codes).glyph_positions) / self.upem

    def form_width(self, code, form):
        before, after = FORMS[form]
        buffer = self.shape(before + [code] + after)
        at = len(before)
        return sum(p.x_advance for i, p in zip(buffer.glyph_infos, buffer.glyph_positions) if i.cluster == at) / self.upem


def measure(office, face, words, letters):
    ratios = [face.width(w) / office.width(w) for w in words if office.width(w)]
    forms = []
    for code in letters:
        for form in FORMS:
            ours, theirs = face.form_width(code, form), office.form_width(code, form)
            if theirs:
                forms.append(ours / theirs)
    return {
        "median": statistics.median(ratios),
        "within 5 %": sum(abs(r - 1) <= 0.05 for r in ratios),
        "within 10 %": sum(abs(r - 1) <= 0.10 for r in ratios),
        "forms within 10 %": sum(abs(r - 1) <= 0.10 for r in forms),
        "forms": len(forms),
    }


def loaded_face(face, size):
    import freetype

    ft = freetype.Face(face.path)
    if face.variations:
        axes = {a.tag: a for a in ft.get_variation_info().axes}
        ft.set_var_design_coords([face.variations.get(tag, a.default) for tag, a in axes.items()])
    ft.set_char_size(size * 64)
    return ft


def inks(face, ft, line, size):
    """The ink of `line` shaped in `face`: [(L image, left, top, character index)] in pixels from the
    line's start on its baseline."""
    import freetype
    from PIL import Image

    buffer = face.shape(list(map(ord, line)))
    x, found = 0.0, []
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        ft.load_glyph(info.codepoint, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER)
        slot = ft.glyph
        if slot.bitmap.width:
            ink = Image.frombytes("L", (slot.bitmap.width, slot.bitmap.rows), bytes(slot.bitmap.buffer))
            found.append((ink, round(x + position.x_offset * size / face.upem) + slot.bitmap_left,
                          -round(position.y_offset * size / face.upem) - slot.bitmap_top, info.cluster))
        x += position.x_advance * size / face.upem
    return found


NEAR = 0.1


def word_gaps(face, ft, line, size):
    """For each space of `line` in order, the pixels of clear space between the ink of the word
    before it and of the word after it (negative where their ink reaches across each other), and
    the x of the middle of that space; None where a word has no ink."""
    word_of, word = {}, 0
    for index, char in enumerate(line):
        if char == " ":
            word += 1
        word_of[index] = word
    spans = {}
    for ink, left, top, cluster in inks(face, ft, line, size):
        box = ink.getbbox()
        if box is None:
            continue
        index = word_of[cluster]
        low, high = left + box[0], left + box[2]
        spans[index] = (min(low, spans.get(index, (low, high))[0]), max(high, spans.get(index, (low, high))[1]))
    gaps = []
    for index in range(word):
        before, after = spans.get(index), spans.get(index + 1)
        if before is None or after is None:
            gaps.append(None)
        else:
            gaps.append((before[0] - after[1], (before[0] + after[1]) / 2))
    return gaps


def touching_words(face, ft, line, size):
    """The spaces of `line` whose words' inks meet or come within NEAR em: [(gap, x)]."""
    return [g for g in word_gaps(face, ft, line, size) if g is not None and g[0] < NEAR * size]


def sheet(path, office, faces, lines, size=36, touch=False):
    from PIL import Image, ImageDraw, ImageFont

    label_font = ImageFont.load_default(size=13)
    rows = [(face, line) for line in lines for face in [office] + faces]
    gap = round(size * 1.9)
    image = Image.new("RGB", (round(size * 26) + 260, gap * len(rows) + len(lines) * size // 2), (255, 255, 255))
    pen = ImageDraw.Draw(image)
    loaded = {}
    y = 0
    for index, (face, line) in enumerate(rows):
        if face is office and index:
            y += size // 2
            pen.line((0, y, image.width, y), fill=170)
        if face.label not in loaded:
            loaded[face.label] = loaded_face(face, size)
        baseline = y + round(gap * 0.68)
        pen.text((4, y + 4), face.label[:34], fill=0, font=label_font)
        for ink, left, top, _ in inks(face, loaded[face.label], line, size):
            image.paste((0, 0, 0), (260 + left, baseline + top), ink)
        if touch:
            for width, x in touching_words(face, loaded[face.label], line, size):
                half = max(abs(width), 4) / 2 + 3
                pen.rectangle((260 + x - half, y + 6, 260 + x + half, y + gap - 6), outline=(220, 30, 30), width=3)
        y += gap
    image.save(path)


def single_spaced(path, faces, lines, size=36):
    """Each face's block of `lines` at single spacing (the face's Windows ascent plus descent), the
    lines in turn red and blue so that ink of one line on another shows dark; returns per face the
    count of pixels where the ink of two neighbouring lines meets."""
    from fontTools.ttLib import TTFont
    from PIL import Image, ImageChops, ImageDraw, ImageFont

    label_font = ImageFont.load_default(size=13)
    width = round(size * 26) + 260
    blocks, touching = [], {}
    for face in faces:
        os2 = TTFont(face.path, lazy=True)["OS/2"]
        step = (os2.usWinAscent + os2.usWinDescent) * size / face.upem
        ascent = os2.usWinAscent * size / face.upem
        height = round(step * len(lines) + size)
        block = Image.new("RGB", (width, height), (255, 255, 255))
        ImageDraw.Draw(block).text((4, 4), face.label[:34], fill=(0, 0, 0), font=label_font)
        ft = loaded_face(face, size)
        masks = []
        for index, line in enumerate(lines):
            mask = Image.new("L", (width, height), 0)
            baseline = round(size / 2 + ascent + index * step)
            for ink, left, top, _ in inks(face, ft, line, size):
                mask.paste(ImageChops.lighter(mask.crop((260 + left, baseline + top, 260 + left + ink.width, baseline + top + ink.height)), ink), (260 + left, baseline + top))
            colour = (220, 30, 30) if index % 2 else (30, 60, 220)
            layer = Image.new("RGB", (width, height), (255, 255, 255))
            layer.paste(Image.new("RGB", (width, height), colour), (0, 0), mask)
            block = ImageChops.multiply(block, layer)
            masks.append(mask.point(lambda v: 255 if v > 96 else 0))
        touching[face.label] = sum(ImageChops.multiply(a, b).histogram()[255] for a, b in zip(masks, masks[1:]))
        blocks.append(block)
    image = Image.new("RGB", (width, sum(b.height for b in blocks)), (255, 255, 255))
    y = 0
    for block in blocks:
        image.paste(block, (0, y))
        ImageDraw.Draw(image).line((0, y, width, y), fill=(150, 150, 150))
        y += block.height
    image.save(path)
    return touching


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("office")
    parser.add_argument("sample")
    parser.add_argument("faces", nargs="+")
    parser.add_argument("--sheet")
    parser.add_argument("--sheet-faces", type=int, default=6)
    parser.add_argument("--single", nargs=2, metavar=("LINES", "OUT_PNG"))
    parser.add_argument("--size", type=int, default=36)
    parser.add_argument("--touch", action="store_true")
    arguments = parser.parse_args()
    lines = [line.strip() for line in open(arguments.sample, encoding="utf-8") if line.strip()]
    words = sorted({word for line in lines for word in line.split()})
    word_codes = [list(map(ord, word)) for word in words]
    letters = sorted({ord(c) for c in "".join(words) if arabic_letter(ord(c))})
    office = Face(arguments.office)
    results = []
    for spec in arguments.faces:
        face = Face(spec)
        results.append((face, measure(office, face, word_codes, letters)))
    results.sort(key=lambda item: abs(item[1]["median"] - 1))
    print(f"{len(words)} words, {len(letters)} letters, against {office.label}")
    for face, result in results:
        print(f"{face.label}: median {result['median']:.2f}, words within 5 % {result['within 5 %']}, "
              f"within 10 % {result['within 10 %']}, forms within 10 % {result['forms within 10 %']} of {result['forms']}")
    if arguments.sheet:
        sheet(arguments.sheet, office, [face for face, _ in results[:arguments.sheet_faces]], lines[:8], arguments.size, arguments.touch)
        print(f"sheet: {arguments.sheet}")
    if arguments.touch:
        for face in [office] + [face for face, _ in results]:
            ft = loaded_face(face, arguments.size)
            found = [touching_words(face, ft, line, arguments.size) for line in lines]
            spaces = sum(line.count(" ") for line in lines)
            print(f"{face.label}: words touching or within {NEAR} em {sum(map(len, found))} of {spaces} spaces, "
                  f"ink reaching across {sum(g < 0 for f in found for g, _ in f)}, in lines {[i + 1 for i, f in enumerate(found) if f]}")
    if arguments.single:
        single = [line.strip() for line in open(arguments.single[0], encoding="utf-8") if line.strip()]
        touching = single_spaced(arguments.single[1], [office] + [Face(spec) for spec in arguments.faces], single)
        print(f"single spacing: {arguments.single[1]}; pixels where neighbouring lines' ink meets: {touching}")


if __name__ == "__main__":
    main()

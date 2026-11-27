"""An image that lays a draft's Arabic over the Office face's on one baseline, to see where the
draft's Arabic sits up and down against Office's: each line of TEXT is shaped by HarfBuzz with the
Office face and with each DRAFT, and drawn by FreeType at SIZE pixels per em, the Office face in
red and the draft in blue on the same baseline (grey), where both ink is dark; one band of lines
per draft, with its label (DRAFT may be LABEL=PATH) or its file name above it.

`uv run -q --with uharfbuzz --with freetype-py --with pillow python3 -I -B arabic_overlay.py OUT.png SIZE OFFICE TEXT [LABEL=]DRAFT...`
"""
import os
import sys

import freetype
import uharfbuzz as hb
from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arabic_view import set_row  # noqa: E402


def drawn(path, codes, size, width, height, baseline):
    """A grey image, white with the line's ink in black."""
    image = Image.new("L", (width, height), 255)
    face = freetype.Face(path)
    face.set_pixel_sizes(0, size)
    glyphs, advance = set_row(path, codes, size)
    origin = width - size - advance
    for glyph, x, y in glyphs:
        face.load_glyph(glyph, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        bitmap = face.glyph.bitmap
        if bitmap.width == 0:
            continue
        ink = Image.frombytes("L", (bitmap.width, bitmap.rows), bytes(bitmap.buffer))
        image.paste(0, (int(origin + x + face.glyph.bitmap_left), int(baseline - y - face.glyph.bitmap_top)), ink)
    return image


def main():
    out, size, office, text, drafts = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]
    lines = [[ord(c) for c in line.strip()] for line in open(text, encoding="utf-8") if line.strip()]
    width = int(max(set_row(office, codes, size)[1] for codes in lines)) + 2 * size
    height, label = int(size * 2.2), size // 2
    bands = []
    for draft in drafts:
        name, _, path = draft.rpartition("=")
        draft = path
        band = Image.new("RGB", (width, label + height * len(lines)), "white")
        ImageDraw.Draw(band).text((4, 2), (name or os.path.basename(path)) + ": Office red, draft blue, both black", fill="black")
        for row, codes in enumerate(lines):
            baseline = int(size * 1.5)
            theirs = drawn(office, codes, size, width, height, baseline)
            ours = drawn(draft, codes, size, width, height, baseline)
            red = Image.merge("RGB", (Image.new("L", (width, height), 255), theirs, theirs))
            blue = Image.merge("RGB", (ours, ours, Image.new("L", (width, height), 255)))
            line = ImageChops.multiply(red, blue)
            ImageDraw.Draw(line).line([(0, baseline), (width, baseline)], fill=(170, 170, 170))
            band.paste(line, (0, label + row * height))
        bands.append(band)
    sheet = Image.new("RGB", (width, sum(band.height for band in bands)), "white")
    top = 0
    for band in bands:
        sheet.paste(band, (0, top))
        top += band.height
    sheet.save(out)


if __name__ == "__main__":
    main()

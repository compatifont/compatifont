"""An image of generated Arabic sequences set in each FACE, one band of rows per face, to look at
the glyphs of a draft's Arabic part: each basic letter alone and in its first, middle and last
forms (joined to tatweel), lam with each alef, and each letter with a fatha, shaped by HarfBuzz and
drawn by FreeType at SIZE pixels per em, with the baseline drawn in grey. Only generated
sequences are set.

`uv run -q --with uharfbuzz --with freetype-py --with pillow python3 -I -B arabic_view.py OUT.png SIZE FACE...`
"""
import sys

import freetype
import uharfbuzz as hb
from PIL import Image, ImageDraw

LETTERS = list(range(0x0621, 0x063B)) + list(range(0x0641, 0x064B))
TATWEEL = 0x0640


def sequences():
    """Rows of generated sequences, each a list of code points."""
    rows = []
    for start in range(0, len(LETTERS), 8):
        row = []
        for letter in LETTERS[start:start + 8]:
            for form in ([letter], [letter, TATWEEL], [TATWEEL, letter, TATWEEL], [TATWEEL, letter], [letter, 0x064E]):
                row += form + [0x20]
        rows.append(row)
    rows.append([code for alef in (0x0622, 0x0623, 0x0625, 0x0627) for code in (0x0644, alef, 0x20, TATWEEL, 0x0644, alef, 0x20)])
    return rows


def set_row(path, codes, size):
    """The glyphs of a shaped row as (glyph id, x, y) in pixels, and its width."""
    font = hb.Font(hb.Face(open(path, "rb").read()))
    scale = size / font.face.upem
    buffer = hb.Buffer()
    buffer.add_codepoints(codes)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {})
    pen, glyphs = 0, []
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        glyphs.append((info.codepoint, (pen + position.x_offset) * scale, position.y_offset * scale))
        pen += position.x_advance
    return glyphs, pen * scale


def main():
    out, size, faces = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    rows = sequences()
    line = int(size * 1.8)
    width = int(max(set_row(faces[0], row, size)[1] for row in rows)) + 2 * size
    image = Image.new("L", (width, line * len(rows) * len(faces) + size), 255)
    draw = ImageDraw.Draw(image)
    top = 0
    for path in faces:
        face = freetype.Face(path)
        face.set_pixel_sizes(0, size)
        for row in rows:
            baseline = top + int(size * 1.2)
            draw.line([(0, baseline), (width, baseline)], fill=200)
            glyphs, _ = set_row(path, row, size)
            for glyph, x, y in glyphs:
                face.load_glyph(glyph, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
                bitmap = face.glyph.bitmap
                if bitmap.width == 0:
                    continue
                ink = Image.frombytes("L", (bitmap.width, bitmap.rows), bytes(bitmap.buffer))
                left = int(size + x + face.glyph.bitmap_left)
                up = int(baseline - y - face.glyph.bitmap_top)
                image.paste(0, (left, up), ink)
            top += line
        top += size // 2
        draw.line([(0, top - size // 4), (width, top - size // 4)], fill=0)
    image.save(out)


if __name__ == "__main__":
    main()

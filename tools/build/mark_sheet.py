"""mark_sheet.py OUT FACE... --texts TEXT...: a picture of each text shaped by HarfBuzz in each
face, one row per text and one column per face, with a last column where the first two faces lie
over each other, red where only the first draws and blue where only the second does, at one size
per em, to look at the joins and places of letters and marks. A text is its code points in
hexadecimal joined by `+`, such as `69+301` for i with an acute.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py --with pillow python3 -I -B
mark_sheet.py OUT FACE... --texts TEXT...`
"""

import argparse
import importlib
import os
from collections.abc import Sequence
from typing import Any

from PIL import Image, ImageChops, ImageDraw

# uharfbuzz and freetype-py are compiled modules without type stubs.
hb: Any = importlib.import_module("uharfbuzz")
freetype: Any = importlib.import_module("freetype")

EM = 96
HEIGHT, BASELINE = 5 * EM // 2, 8 * EM // 5
MARGIN = EM // 2
LABEL = 120
TITLE = 24


class Face:
    """One face as a shaper and a rasterizer at `EM` pixels per em."""

    def __init__(self, path: str) -> None:
        with open(path, "rb") as file:
            self.shaper = hb.Font(hb.Face(file.read()))
        self.ft = freetype.Face(path)
        self.ft.set_char_size(EM * 64)
        self.units: int = self.ft.units_per_EM
        self.name = os.path.basename(path)

    def pixels(self, units: float) -> int:
        return round(units * EM / self.units)

    def draw(self, text: Sequence[int], width: int) -> Image.Image:
        """The text's ink, 255 on 0, in an image `width` pixels wide."""
        buffer = hb.Buffer()
        buffer.add_codepoints(list(text))
        buffer.guess_segment_properties()
        hb.shape(self.shaper, buffer, {})
        image = Image.new("L", (width, HEIGHT), 0)
        pen = 0
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
            self.ft.load_glyph(
                info.codepoint, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER
            )
            slot = self.ft.glyph
            if slot.bitmap.width:
                size = (slot.bitmap.width, slot.bitmap.rows)
                ink = Image.frombytes("L", size, bytes(slot.bitmap.buffer))
                left = MARGIN + self.pixels(pen + position.x_offset) + slot.bitmap_left
                top = BASELINE - self.pixels(position.y_offset) - slot.bitmap_top
                image.paste(255, (left, top), ink)
            pen += position.x_advance
        return image


def text_of(spec: str) -> list[int]:
    return [int(part, 16) for part in spec.split("+")]


def black(ink: Image.Image) -> Image.Image:
    plain = ImageChops.invert(ink)
    return Image.merge("RGB", (plain, plain, plain))


def over(first: Image.Image, second: Image.Image) -> Image.Image:
    """Red where only `first` draws, blue where only `second` does, black where both do."""
    both = ImageChops.lighter(first, second)
    return Image.merge(
        "RGB", (ImageChops.invert(second), ImageChops.invert(both), ImageChops.invert(first))
    )


def sheet(faces: Sequence[Face], texts: Sequence[str]) -> Image.Image:
    width = 2 * MARGIN + EM * max(len(text_of(text)) for text in texts) * 3 // 2
    columns = len(faces) + (1 if len(faces) > 1 else 0)
    image = Image.new("RGB", (LABEL + columns * width, TITLE + len(texts) * HEIGHT), "white")
    pen = ImageDraw.Draw(image)
    for column, face in enumerate(faces):
        pen.text((LABEL + column * width + 4, 4), face.name, fill="black")
    if len(faces) > 1:
        pen.text((LABEL + len(faces) * width + 4, 4), "first over second", fill="black")
    for row, text in enumerate(texts):
        top = TITLE + row * HEIGHT
        pen.text((4, top + BASELINE), text, fill="black")
        inks = [face.draw(text_of(text), width) for face in faces]
        for column, ink in enumerate(inks):
            image.paste(black(ink), (LABEL + column * width, top))
        if len(inks) > 1:
            image.paste(over(inks[0], inks[1]), (LABEL + len(inks) * width, top))
        pen.line((LABEL, top + BASELINE, image.width, top + BASELINE), fill=(200, 200, 200))
    return image


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("out")
    parser.add_argument("faces", nargs="+")
    parser.add_argument("--texts", nargs="+", required=True)
    options = parser.parse_args(arguments)
    sheet([Face(path) for path in options.faces], options.texts).save(options.out)
    print(f"{options.out}: {len(options.texts)} texts in {len(options.faces)} faces")


if __name__ == "__main__":
    main()

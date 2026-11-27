"""shaping_compare.py OLD NEW [--show N]: whether two builds of the same faces shape the same, for a
new build route: for each face of OLD with a face of the same file name in NEW, shapes with
HarfBuzz each mapped character alone and three times in a row, each ordered pair of the letters of
Arabic and of Hebrew, and each of those letters with each mark of its script, alone, in its first,
middle and last form, and with each ordered pair of the marks, and counts the
samples whose glyphs (by name), clusters, advances or offsets differ; with --show, prints the first
N of them as code points with both shapings. Exits 1 when a sample differs.

`uv run -q --with fonttools --with uharfbuzz python3 -I -B shaping_compare.py OLD NEW [--show N]`
"""
import argparse
import os
import sys
import unicodedata

import uharfbuzz as hb
from fontTools.ttLib import TTFont

SCRIPTS = {
    "arab": ((0x0600, 0x06FF), (0x0750, 0x077F), (0x0870, 0x08FF)),
    "hebr": ((0x0590, 0x05FF),),
}


def script_of(code):
    return next((name for name, ranges in SCRIPTS.items() if any(a <= code <= b for a, b in ranges)), None)


class Shaper:
    def __init__(self, path):
        with open(path, "rb") as file:
            self.font = hb.Font(hb.Face(file.read()))
        self.names = TTFont(path, lazy=True).getGlyphOrder()

    def shape(self, text):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.font, buffer)
        return tuple((self.names[info.codepoint], info.cluster, pos.x_advance, pos.y_advance, pos.x_offset,
                      pos.y_offset) for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions))


def samples(codes):
    texts = []
    letters, marks = {}, {}
    for code in codes:
        c = chr(code)
        texts += [c, c * 3]
        script = script_of(code)
        if script:
            (marks if unicodedata.category(c) == "Mn" else letters).setdefault(script, []).append(c)
    for script, group in letters.items():
        texts += [a + b for a in group for b in group]
        for a in group:
            for m in marks.get(script, []):
                texts += [a + m, a + m + a, a + a + m + a, a + a + m]
                texts += [a + m + n for n in marks.get(script, [])]
    return texts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--show", type=int, default=0)
    args = parser.parse_args()
    failed = False
    for name in sorted(os.listdir(args.old)):
        new_path = os.path.join(args.new, name)
        if not name.endswith(".ttf") or not os.path.exists(new_path):
            continue
        old, new = Shaper(os.path.join(args.old, name)), Shaper(new_path)
        codes = sorted(set(TTFont(new_path, lazy=True).getBestCmap()) & set(TTFont(os.path.join(args.old, name), lazy=True).getBestCmap()))
        texts = samples(codes)
        differing = [text for text in texts if old.shape(text) != new.shape(text)]
        failed |= bool(differing)
        print(f"{name}: {len(texts)} samples, {len(differing)} differ")
        for text in differing[:args.show]:
            print("  " + " ".join(f"U+{ord(c):04X}" for c in text))
            print(f"    old {old.shape(text)}")
            print(f"    new {new.shape(text)}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

"""face_heights.py FACE OTHER : the cap height and x-height of the TrueType face FACE, from OS/2
and from the outlines of H and x, and the ink width of a few letters, each in em, with the
difference from the face OTHER in percent. Prints FACE's values and the differences only, so that
OTHER may be a face whose values stay out of every note and message, such as the target's Arial.
Needs fontTools (`uv run -q --with fonttools python3 -I -B face_heights.py FACE OTHER`).
"""
import sys

from fontTools.ttLib import TTFont

LETTERS = "xonmeaH"


def measures(path):
    font = TTFont(path)
    units, cmap, glyf, os2 = font["head"].unitsPerEm, font.getBestCmap(), font["glyf"], font["OS/2"]

    def glyph(character):
        outline = glyf[cmap[ord(character)]]
        outline.recalcBounds(glyf)
        return outline

    values = {
        "cap height (OS/2)": os2.sCapHeight / units,
        "x-height (OS/2)": os2.sxHeight / units,
        "cap height (H)": glyph("H").yMax / units,
        "x-height (x)": glyph("x").yMax / units,
    }
    for letter in LETTERS:
        outline = glyph(letter)
        values[f"ink width {letter}"] = (outline.xMax - outline.xMin) / units
    return values


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    face, other = measures(argv[1]), measures(argv[2])
    for key, value in face.items():
        print(f"{key}\t{value:.4f} em\t{100 * (value / other[key] - 1):+.1f} %")


if __name__ == "__main__":
    main(sys.argv)

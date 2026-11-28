"""cover.py [FONT...] [--check]: the cover picture of each open font, `fonts/<font>/cover.svg`,
in the manner of a type specimen: the family name large, the alphabet in capitals and in small
letters, the digits, a line of punctuation and symbols, a line of accented Latin, a line of the
font's other scripts (Greek, Cyrillic, Hebrew and Arabic, each that the font draws), and under
them a credit line of the designers and makers of the font's bases. A font that does not draw its
own name, such as a font of symbols alone, shows rows of its symbols instead: SYMBOL_ROWS rows of
SYMBOL_COUNT characters of the categories Sm and So, taken at even steps through the characters
that it maps, with no name and no credit, since it cannot draw them.

Every line is shaped with HarfBuzz in the open font's own Regular face and drawn from its own
outlines as SVG paths, so the picture needs no installed font and shows only the open font. The
credit line takes the designer (name ID 9) and the maker (name ID 8) of each base of the recipe
(its `base`, `arabic` and each of its `merged` fonts) from the base's own name table. FONT is a
folder of `fonts/` with a recipe (default: every one); `--check` writes nothing and fails when a
cover differs from what the tool makes.
`tools/fonts.py build` makes the covers again with the faces.

`uv run -q --no-project --python 3.14.7 --with-requirements tools/requirements.txt python3 -I -B
tools/cover.py`
"""

import argparse
import glob
import importlib
import os
import sys
import tomllib
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

# uharfbuzz is a compiled module without type stubs.
hb: Any = importlib.import_module("uharfbuzz")

NAME_SIZE, LINE_SIZE, SMALL_SIZE, CREDIT_SIZE = 96, 40, 30, 15
MARGIN = 32
LEADING = 1.3
SCRIPTS = (
    ("Greek", "ΑΒΓΔΕΖΗΘ αβγδεζηθ"),
    ("Cyrillic", "АБВГДЕЖЗ абвгдежз"),
    ("Hebrew", "אבגד הוזח"),
    ("Arabic", "أبجد هوز حطي"),
)
LINES = (
    ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", LINE_SIZE),
    ("abcdefghijklmnopqrstuvwxyz", LINE_SIZE),
    ("0123456789", LINE_SIZE),
    ("!?&@#$%€£¥§©®¶†«»()[]{}*+=<>/|~", SMALL_SIZE),
    ("ÀÁÂÄÅÆÇÉÊËÍÎÑÓÔÖØŒÚÜßàáâäåæçéêëíîñóôöøœúüÿ", SMALL_SIZE),
)
# The folder of a font's faces, from the repository's root.
FACES = "fonts/{font}/files"
# The widest line of the credit, in pixels, before it wraps.
CREDIT_WIDTH = 900
# The rows of a cover of symbols, and the characters in each row.
SYMBOL_ROWS, SYMBOL_COUNT = 5, 20


@dataclass(frozen=True)
class Placed:
    """A glyph at its place on a line, in font units from the line's start."""

    glyph: str
    x: int
    y: int


class Face:
    """The open font's Regular face: its outlines and its shaping."""

    def __init__(self, path: str) -> None:
        self.font: Any = TTFont(path)
        self.order: list[str] = self.font.getGlyphOrder()
        self.upem: int = self.font["head"].unitsPerEm
        self.cmap: dict[int, str] = self.font.getBestCmap() or {}
        with open(path, "rb") as file:
            self.shaper = hb.Font(hb.Face(file.read()))

    def family(self) -> str:
        return str(self.font["name"].getDebugName(1))

    def draws(self, text: str) -> bool:
        return all(char == " " or ord(char) in self.cmap for char in text)

    def symbols(self) -> list[str]:
        """SYMBOL_ROWS rows of SYMBOL_COUNT of the face's symbols, at even steps through them."""
        found = [chr(code) for code in sorted(self.cmap)]
        found = [char for char in found if unicodedata.category(char) in ("Sm", "So")]
        count = SYMBOL_ROWS * SYMBOL_COUNT
        if len(found) > count:
            found = [found[index * len(found) // count] for index in range(count)]
        return [
            " ".join(found[start : start + SYMBOL_COUNT])
            for start in range(0, len(found), SYMBOL_COUNT)
        ]

    def shape(self, text: str) -> tuple[list[Placed], int]:
        """The glyphs of `text` in the order they stand from left to right, and its advance."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.shaper, buffer)
        placed, x = [], 0
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
            glyph = self.order[info.codepoint]
            placed.append(Placed(glyph, x + position.x_offset, position.y_offset))
            x += position.x_advance
        return placed, x

    def path(self, glyph: str) -> str:
        pen = SVGPathPen(self.font.getGlyphSet(), ntos=str)
        self.font.getGlyphSet()[glyph].draw(pen)
        return pen.getCommands()


@dataclass(frozen=True)
class Line:
    """A shaped line at `size` pixels per em, `gap` pixels below the line before it."""

    glyphs: list[Placed]
    advance: int
    size: int
    gap: float = 0


def shaped(face: Face, text: str, size: int) -> Line:
    glyphs, advance = face.shape(text)
    return Line(glyphs, advance, size)


def joined(face: Face, parts: Sequence[str], size: int) -> Line:
    """The parts on one line, each shaped alone in its own direction, a space apart."""
    glyphs: list[Placed] = []
    x = 0
    space = face.shape(" ")[1] * 2
    for part in parts:
        placed, advance = face.shape(part)
        glyphs += [Placed(p.glyph, p.x + x, p.y) for p in placed]
        x += advance + space
    return Line(glyphs, x - space if parts else 0, size)


def wrapped(face: Face, text: str, size: int) -> list[Line]:
    """`text` in lines no wider than CREDIT_WIDTH, broken at spaces."""
    lines: list[Line] = []
    words = text.split(" ")
    current: list[str] = []
    for word in words:
        trial = shaped(face, " ".join([*current, word]), size)
        if current and trial.advance * size / face.upem > CREDIT_WIDTH:
            lines.append(shaped(face, " ".join(current), size))
            current = [word]
        else:
            current.append(word)
    lines.append(shaped(face, " ".join(current), size))
    return lines


def credit(recipe: dict[str, Any], root: str) -> str:
    """Who designed and made each base of the recipe, from the bases' own name tables."""
    parts = []
    bases = [recipe[part] for part in ("base", "arabic") if part in recipe]
    for base in [*bases, *recipe.get("merged", [])]:
        folder = os.path.join(root, base["folder"])
        name = next(iter(base["files"]))
        names = TTFont(os.path.join(folder, name), lazy=True)["name"]
        who = [str(names.getDebugName(i)) for i in (9, 8) if names.getDebugName(i)]
        parts.append(f"{base['name']} ({', '.join(who)})")
    return f"{recipe['font']} is drawn from {' and '.join(parts)}."


def fmt(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def svg(face: Face, lines: list[Line]) -> str:
    """The picture: each glyph's outline once in `defs`, each line a row of uses of them."""
    width = max(line.advance * line.size / face.upem for line in lines) + 2 * MARGIN
    rows, y = [], MARGIN
    used: dict[str, str] = {}
    for line in lines:
        y += line.gap + (line.size * LEADING if rows else line.size)
        scale = fmt(line.size / face.upem)
        uses = []
        for placed in line.glyphs:
            if placed.glyph not in used:
                used[placed.glyph] = f"g{len(used)}"
            uses.append(f'<use href="#{used[placed.glyph]}" x="{placed.x}" y="{-placed.y}"/>')
        transform = f"translate({MARGIN} {fmt(y)}) scale({scale})"
        rows.append(f'<g transform="{transform}">{"".join(uses)}</g>')
    height = y + lines[-1].size * (LEADING - 1) + MARGIN
    defs = "".join(
        f'<path id="{key}" transform="scale(1 -1)" d="{face.path(glyph)}"/>'
        for glyph, key in used.items()
    )
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(width)} {fmt(height)}" '
            f'width="{fmt(width)}" height="{fmt(height)}">',
            f"<title>{face.family()}</title>",
            f'<rect width="{fmt(width)}" height="{fmt(height)}" fill="#fff"/>',
            f"<defs>{defs}</defs>",
            '<g fill="#000">',
            *rows,
            "</g>",
            "</svg>",
            "",
        ]
    )


def regular_face(font: str, root: str) -> str:
    found = sorted(glob.glob(os.path.join(root, FACES.format(font=font), "*-Regular.ttf")))
    if not found:
        raise SystemExit(f"{font}: no Regular face in {FACES.format(font=font)}")
    return found[0]


def cover(font: str, root: str) -> str:
    """The SVG text of the cover of the open font of `fonts/<font>`."""
    with open(os.path.join(root, "fonts", font, "recipe.toml"), "rb") as file:
        recipe = tomllib.load(file)
    face = Face(regular_face(font, root))
    if not face.draws(face.family()):
        return svg(face, [shaped(face, row, LINE_SIZE) for row in face.symbols()])
    lines = [shaped(face, face.family(), NAME_SIZE)]
    lines += [shaped(face, text, size) for text, size in LINES if face.draws(text)]
    scripts = [text for _, text in SCRIPTS if face.draws(text)]
    if scripts:
        lines.append(joined(face, scripts, SMALL_SIZE))
    first, *rest = wrapped(face, credit(recipe, root), CREDIT_SIZE)
    lines += [Line(first.glyphs, first.advance, first.size, CREDIT_SIZE), *rest]
    return svg(face, lines)


def cover_path(font: str, root: str) -> str:
    return os.path.join(root, "fonts", font, "cover.svg")


def fonts_of(root: str) -> list[str]:
    return sorted(
        os.path.basename(os.path.dirname(path))
        for path in glob.glob(os.path.join(root, "fonts", "*", "recipe.toml"))
    )


def write(fonts: Sequence[str], root: str, *, check: bool) -> list[str]:
    """Writes each font's cover, or with `check` the fonts whose cover differs."""
    differ = []
    for font in fonts:
        text, path = cover(font, root), cover_path(font, root)
        if check:
            if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
                differ.append(font)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        print(f"{font}: {path}")
    return differ


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("fonts", nargs="*")
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args(argv)
    root = os.getcwd()
    differ = write(arguments.fonts or fonts_of(root), root, check=arguments.check)
    if differ:
        sys.exit(f"covers differ from the tool's: {', '.join(differ)}")


if __name__ == "__main__":
    main()

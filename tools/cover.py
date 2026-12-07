"""cover.py [FONT...] [--check]: the cover picture of each open font, `fonts/<font>/cover.svg`,
in the manner of a type specimen: the family name large, the alphabet in capitals and in small
letters, the digits, a line of punctuation and symbols, a line of accented Latin, a line of the
font's other scripts (Greek, Cyrillic, Hebrew and Arabic, each that the font draws), and under
them a credit line of the designers and makers of the font's bases.

A font that does not draw its own name, a font of symbols alone that a recipe of kind "merge"
builds, shows the family name large, a line that names the fonts whose symbols it draws (the
recipe's `stands_in_for`), SYMBOL_ROWS rows of SYMBOL_COUNT of its characters of the categories Sm
and So, taken at even steps through the characters that it maps, and the credit line. Its name,
that line and the credit are drawn with the last of its merged fonts, the text font that the
merge falls back to last, which the font's license and credits already name.

Each line's baseline lies LEADING times its size below the one before, or lower when the
descender of the line before and the line's own ascender, from the `hhea` tables of their faces
at their sizes, need more room, so that a large name with a descender clears the smaller line
under it.

Every line is shaped with HarfBuzz in its face and drawn from that face's outlines as SVG paths,
so the picture needs no installed font: the open font's own Regular face, or a merged font's
face for the text of a font of symbols. The credit line takes the designer (name ID 9) and the
maker (name ID 8) of each base of the recipe (its `base`, `arabic` and each of its `merged` fonts)
from the base's own name table, the maker only when it names other people than the designer
("&" read as "and"), and not when the designer's field already holds it. FONT is a folder of
`fonts/` with a recipe (default: every one);
`--check` writes nothing and fails when a cover differs from what the tool makes.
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
from dataclasses import dataclass, replace
from typing import Any

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

# `python3 -I` leaves `tools/build` off the path that imports search.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
import bucket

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
    ("Thai", "กขคงจฉชซ ภาษาไทย"),
    ("Lao", "ກຂຄງຈສຊ ພາສາລາວ"),
    ("Khmer", "កខគឃង ភាសាខ្មែរ"),
)
# Regional East Asian specimen lines shown prominently on each East Asian font's cover,
# matched by regional slug suffix so each font displays its own writing system and glyph forms.
EAST_ASIAN_LINES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "-sc-cf",
        (
            "人人生而自由\uff0c在尊严和权利上一律平等。",
            "天地玄黄\uff0c宇宙洪荒。日月盈昃\uff0c辰宿列张。",
        ),
    ),
    (
        "-tc-cf",
        (
            "人人生而自由\uff0c在尊嚴和權利上一律平等。",
            "天地玄黃\uff0c宇宙洪荒。日月盈昃\uff0c辰宿列張。",
        ),
    ),
    (
        "-jp-cf",
        (
            "あいうえおかきくけこ アイウエオカキクケコ",
            "すべての人間は、生れながらにして自由であり平等。",
        ),
    ),
    (
        "-kr-cf",
        (
            "가나다라마바사아자차카타파하 한글 漢字",
            "모든 인간은 태어날 때부터 자유로우며 동등하다.",
        ),
    ),
    (
        "-indic-cf",
        (
            "हिन्दी বাংলা ગુજરાતી ਪੰਜਾਬੀ ଓଡ଼ିଆ",
            "தமிழ் తెలుగు ಕನ್ನಡ മലയാളം සිංහල",
        ),
    ),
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
        self.ascender: int = self.font["hhea"].ascent
        self.descender: int = -self.font["hhea"].descent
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
    """A line shaped in `face` at `size` pixels per em, `gap` pixels below the line before it."""

    face: Face
    glyphs: list[Placed]
    advance: int
    size: int
    gap: float = 0


def shaped(face: Face, text: str, size: int) -> Line:
    glyphs, advance = face.shape(text)
    return Line(face, glyphs, advance, size)


def joined(face: Face, parts: Sequence[str], size: int) -> Line:
    """The parts on one line, each shaped alone in its own direction, a space apart."""
    glyphs: list[Placed] = []
    x = 0
    space = face.shape(" ")[1] * 2
    for part in parts:
        placed, advance = face.shape(part)
        glyphs += [Placed(p.glyph, p.x + x, p.y) for p in placed]
        x += advance + space
    return Line(face, glyphs, x - space if parts else 0, size)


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


def listed(items: Sequence[str]) -> str:
    """`items` as a list in a sentence: "A", "A and B", "A, B and C"."""
    return " and ".join([", ".join(items[:-1]), items[-1]] if len(items) > 1 else items)


def same(name: str) -> str:
    """`name` in the form in which two spellings of the same people are equal."""
    return " ".join(name.replace("&", " and ").casefold().split())


def printable(face: Face, text: str) -> str:
    """`text` without characters `face` does not map (avoids .notdef tofu in credit lines)."""
    kept = "".join(char for char in text if char == " " or ord(char) in face.cmap)
    return " ".join(kept.split()).replace(" ,", ",").replace(" )", ")").replace("( ", "(")


def credit(recipe: dict[str, Any], root: str) -> str:
    """Who designed and made each base of the recipe, from the bases' own name tables."""
    parts = []
    bases = [recipe[part] for part in ("base", "arabic") if part in recipe]
    for base in [*bases, *recipe.get("merged", [])]:
        folder = bucket.ensure_folder(root, base)
        name = next(iter(base["files"]))
        names = TTFont(os.path.join(folder, name), lazy=True)["name"]
        who: list[str] = []
        for name in (str(names.getDebugName(i) or "") for i in (9, 8)):
            if name and not any(same(name) in same(each) for each in who):
                who.append(name)
        parts.append(f"{base['name']} ({', '.join(who)})")
    return f"{recipe['font']} is drawn from {listed(parts)}."


def step(above: Line, line: Line) -> float:
    """The distance in pixels from the baseline of `above` to that of `line`: LEADING times the
    line's size, or the descender of `above` and the ascender of `line` when they need more."""
    depth = above.face.descender * above.size / above.face.upem
    height = line.face.ascender * line.size / line.face.upem
    return max(line.size * LEADING, depth + height)


def fmt(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def svg(title: str, lines: list[Line]) -> str:
    """The picture: each glyph's outline once in `defs`, each line a row of uses of them."""
    width = max(line.advance * line.size / line.face.upem for line in lines) + 2 * MARGIN
    rows, y = [], MARGIN
    faces: list[Face] = []
    used: dict[tuple[int, str], str] = {}
    for at, line in enumerate(lines):
        if line.face not in faces:
            faces.append(line.face)
        y += line.gap + (step(lines[at - 1], line) if at else line.size)
        scale = fmt(line.size / line.face.upem)
        uses = []
        for placed in line.glyphs:
            key = (faces.index(line.face), placed.glyph)
            if key not in used:
                used[key] = f"g{len(used)}"
            uses.append(f'<use href="#{used[key]}" x="{placed.x}" y="{-placed.y}"/>')
        transform = f"translate({MARGIN} {fmt(y)}) scale({scale})"
        rows.append(f'<g transform="{transform}">{"".join(uses)}</g>')
    height = y + lines[-1].size * (LEADING - 1) + MARGIN
    defs = "".join(
        f'<path id="{key}" transform="scale(1 -1)" d="{faces[index].path(glyph)}"/>'
        for (index, glyph), key in used.items()
    )
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(width)} {fmt(height)}" '
            f'width="{fmt(width)}" height="{fmt(height)}">',
            f"<title>{title}</title>",
            f'<rect width="{fmt(width)}" height="{fmt(height)}" fill="#fff"/>',
            f"<defs>{defs}</defs>",
            '<g fill="#000">',
            *rows,
            "</g>",
            "</svg>",
            "",
        ]
    )


def regular_from_bucket(font: str, root: str, bucket_id: str) -> str | None:
    """Resolves the Regular `.ttf` face of a bucket-hosted font from local staging or the bucket."""
    staged = sorted(
        glob.glob(os.path.join(root, "target", "bucket-files", font, "files", "*-Regular.ttf"))
    )
    if staged:
        return staged[0]
    sums_path = os.path.join(root, "fonts", font, "SHA256SUMS")
    if not os.path.isfile(sums_path):
        return None
    with open(sums_path, encoding="utf-8") as file:
        for line in file:
            digest, _, filename = line.strip().partition("  ")
            if filename.endswith("-Regular.ttf"):
                return bucket.ensure_file(root, bucket_id, f"fonts/{font}/files/{filename}", digest)
    return None


def regular_face(font: str, root: str, recipe: dict[str, Any] | None = None) -> str:
    found = sorted(glob.glob(os.path.join(root, FACES.format(font=font), "*-Regular.ttf")))
    if found:
        return found[0]
    bucket_id = (recipe or {}).get("bucket")
    if bucket_id and (resolved := regular_from_bucket(font, root, bucket_id)) is not None:
        return resolved
    raise SystemExit(f"{font}: no Regular face in {FACES.format(font=font)}")


def cover(font: str, root: str) -> str:
    """The SVG text of the cover of the open font of `fonts/<font>`."""
    with open(os.path.join(root, "fonts", font, "recipe.toml"), "rb") as file:
        recipe = tomllib.load(file)
    face = Face(regular_face(font, root, recipe))
    family = face.family()
    if face.draws(family):
        text = face
        lines = [shaped(face, family, NAME_SIZE)]
        for suffix, ea_samples in EAST_ASIAN_LINES:
            if font.endswith(suffix):
                lines += [
                    shaped(face, sample, LINE_SIZE) for sample in ea_samples if face.draws(sample)
                ]
                break
        lines += [shaped(face, sample, size) for sample, size in LINES if face.draws(sample)]
        scripts = [sample for _, sample in SCRIPTS if face.draws(sample)]
        if scripts:
            lines.append(joined(face, scripts, SMALL_SIZE))
    else:
        text = text_face(recipe, root)
        purpose = f"for the symbols of {listed(recipe['stands_in_for'])}"
        lines = [shaped(text, family, NAME_SIZE), shaped(text, purpose, SMALL_SIZE)]
        lines += [shaped(face, row, LINE_SIZE) for row in face.symbols()]
    first, *rest = wrapped(text, printable(text, credit(recipe, root)), CREDIT_SIZE)
    lines += [replace(first, gap=CREDIT_SIZE), *rest]
    return svg(family, lines)


def text_face(recipe: dict[str, Any], root: str) -> Face:
    """The Regular face of the last of the recipe's merged fonts, which draws the text of the
    cover of a font that cannot draw it."""
    merged = recipe.get("merged")
    if not merged:
        raise SystemExit(f"{recipe['font']}: draws not its own name and merges no font")
    last = merged[-1]
    name = next(name for name in last["files"] if name.endswith("-Regular.ttf"))
    return Face(os.path.join(root, last["folder"], name))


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

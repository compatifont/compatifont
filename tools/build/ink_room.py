"""ink_room.py DRAFT OFFICE [--sample FILE] [--limit UNITS]: the Arabic letter pairs and sample
words whose ink, in a draft, passes the room that the closed font gives them by more than the
closed font's own ink does.

Each pair of Arabic letters that both faces map is shaped by HarfBuzz in its four joined
positions (alone as a word, and with a tatweel before, after, or on both sides), and each word of
the sample file as it stands. For each shaped run the ink box of its glyphs is compared with the
run's advance box: the ink past the right edge (the run's start) and past the left edge (its
end). A run is listed when the draft's ink passes an edge by more than LIMIT font units (10 by
default) beyond what the closed font's ink passes there. The list gives the pair's code points,
the position, the edge and both overhangs, in font units of the draft, worst first; the sample
words are listed by their number in the file and the edge, never by their text.

Needs fontTools and uharfbuzz
(`uv run -q --no-project --with-requirements tools/requirements.txt python3 -I -B
tools/build/ink_room.py DRAFT OFFICE`).
"""

import argparse
import sys
import unicodedata
from collections.abc import Iterable, Sequence
from typing import Protocol

import uharfbuzz as hb
from fontTools.ttLib import TTFont

TATWEEL = "ـ"
POSITIONS = {
    "alone": ("", ""),
    "start": ("", TATWEEL),
    "end": (TATWEEL, ""),
    "middle": (TATWEEL, TATWEEL),
}
Box = tuple[int, int] | None


def overhangs(placed: Iterable[tuple[Box, int, int]]) -> tuple[int, int]:
    """The ink past the right and the left edge of a run's advance box, from each glyph's ink box
    (x min, x max, or None without ink), offset and advance in visual order."""
    pen = 0
    low, high = None, None
    for box, offset, advance in placed:
        if box is not None:
            left, right = pen + offset + box[0], pen + offset + box[1]
            low = left if low is None else min(low, left)
            high = right if high is None else max(high, right)
        pen += advance
    if low is None or high is None:
        return 0, 0
    return high - pen, -low


def excesses(
    mine: tuple[int, int], theirs: tuple[int, int], limit: int
) -> list[tuple[int, str, int, int]]:
    """The edges where the draft's overhang passes the closed face's (or 0) by more than
    `limit`: (excess, edge, the draft's, the closed face's)."""
    found = []
    for edge, ours, office in zip(("right", "left"), mine, theirs, strict=True):
        if ours - max(office, 0) > limit:
            found.append((ours - max(office, 0), edge, ours, office))
    return found


class Face:
    """One face: its HarfBuzz font, its character map and the ink box of each glyph."""

    def __init__(self, path: str) -> None:
        font = TTFont(path)
        self.cmap = font.getBestCmap()
        glyf = font["glyf"]
        self.boxes: list[Box] = []
        for name in font.getGlyphOrder():
            glyph = glyf[name]
            if glyph.numberOfContours == 0:
                self.boxes.append(None)
                continue
            glyph.recalcBounds(glyf)
            self.boxes.append((glyph.xMin, glyph.xMax))
        with open(path, "rb") as handle:
            self.hb = hb.Font(hb.Face(hb.Blob(handle.read())))

    def shaped(self, text: str) -> list[tuple[Box, int, int]]:
        """`text` as HarfBuzz shapes it in this face: each glyph's ink box, offset and advance."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.hb, buffer, {})
        return [
            (self.boxes[info.codepoint], position.x_offset, position.x_advance)
            for info, position in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True)
        ]

    def overhangs(self, text: str) -> tuple[int, int]:
        """The overhangs of `text` as HarfBuzz shapes it in this face."""
        return overhangs(self.shaped(text))

    def width(self, text: str) -> int:
        """The advance of `text` as HarfBuzz shapes it in this face."""
        return sum(advance for _, _, advance in self.shaped(text))


def joining(code: int) -> bool:
    """Whether the character is an Arabic letter, other than the tatweel."""
    character = chr(code)
    return (
        unicodedata.bidirectional(character) == "AL"
        and unicodedata.category(character) == "Lo"
        and character != TATWEEL
    )


def pair_rows(draft: Face, office: Face, letters: Sequence[int], limit: int) -> list[tuple]:
    """The pairs of `letters` in each position whose draft ink passes its room."""
    rows = []
    for first in letters:
        for second in letters:
            for position, (before, after) in POSITIONS.items():
                text = before + chr(first) + chr(second) + after
                found = excesses(draft.overhangs(text), office.overhangs(text), limit)
                pair = f"U+{first:04X} U+{second:04X}"
                rows.extend((excess, pair, position, *rest) for excess, *rest in found)
    return sorted(rows, reverse=True)


def word_rows(draft: Face, office: Face, words: Sequence[str], limit: int) -> list[tuple]:
    """The words, by their number from 1, whose draft ink passes their room."""
    rows = []
    for number, word in enumerate(words, 1):
        found = excesses(draft.overhangs(word), office.overhangs(word), limit)
        rows.extend((excess, number, *rest) for excess, *rest in found)
    return sorted(rows, reverse=True)


class Widths(Protocol):
    """Anything that gives the advance of a text, such as a `Face`."""

    def width(self, text: str) -> int: ...


def width_changes(draft: Widths, office: Widths, lines: Sequence[str]) -> list[float]:
    """For each line, how much wider the draft sets it than the closed face, as a share of the
    closed face's width."""
    return [draft.width(line) / office.width(line) - 1 for line in lines if office.width(line)]


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("draft")
    parser.add_argument("office")
    parser.add_argument("--sample")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args(argv)
    draft, office = Face(args.draft), Face(args.office)
    letters = sorted(
        code
        for code in set(draft.cmap) & set(office.cmap)
        if 0x0620 <= code <= 0x06FF and joining(code)
    )
    rows = pair_rows(draft, office, letters, args.limit)
    print(f"pairs: {len(letters)} letters, {len(rows)} runs past their room by over {args.limit}")
    for excess, pair, position, edge, mine, theirs in rows:
        print(f"{pair}\t{position}\t{edge}\t+{excess}\tdraft {mine}\toffice {theirs}")
    if args.sample:
        with open(args.sample, encoding="utf-8") as handle:
            lines = [line.strip() for line in handle if line.strip()]
        words = [word for line in lines for word in line.split()]
        changes = width_changes(draft, office, lines)
        mean, most = sum(changes) / len(changes), max(changes, key=abs)
        print(f"lines: {len(changes)}, wider than the closed face by {mean:+.2%} on the mean")
        print(f"lines: wider than the closed face by {most:+.2%} at most")
        found = word_rows(draft, office, words, args.limit)
        print(f"sample: {len(words)} words, {len(found)} past their room")
        for excess, number, edge, mine, theirs in found:
            print(f"word {number}\t{edge}\t+{excess}\tdraft {mine}\toffice {theirs}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

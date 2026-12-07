"""Where a draft shapes otherwise than the Office face on the kinds of samples that compatifont's
`GSUB` and `GPOS` items shape: each shared character alone and three times in a row, each ordered
pair of the letters of a script with at most 400 letters, and each script's first letter with
each mark. Each sample's first difference is counted by kind (glyph count or cluster, a glyph's
advance, the positions) and by the script of the sample, with up
to three samples of each as code points. Prints counts and code points only, never a value of the
Office face.

With `--marks SCRIPT` it shapes instead the samples with marks of one script: each letter that
is no mark with each mark of the script (by script or by script extension, from the Unicode data
of Python's `unicodedata` and the Scripts files, read from `fontTools.unicodedata`) alone, in its
first, middle and last form, and with each ordered pair of marks, and each sequence that a
ligature of either face joins with each mark after each character and with each ordered pair of
marks after two of its characters; `--every N` takes every Nth of them.

`uv run -q --with uharfbuzz --with fonttools python3 -I -B shaping_samples.py OFFICE DRAFT [--kind KIND] [--marks SCRIPT [--every N]]`
"""
import collections
import sys
import unicodedata

import uharfbuzz as hb
from fontTools.ttLib import TTFont

MOST_LETTERS_FOR_PAIRS = 400
SCRIPT_RANGES = (
    (0x0000, 0x007F, "Latn"), (0x0080, 0x024F, "Latn"), (0x0250, 0x02AF, "Latn"),
    (0x0370, 0x03FF, "Grek"), (0x0400, 0x052F, "Cyrl"), (0x0530, 0x058F, "Armn"),
    (0x0590, 0x05FF, "Hebr"), (0x0600, 0x06FF, "Arab"), (0x0750, 0x077F, "Arab"),
    (0x08A0, 0x08FF, "Arab"), (0x0E00, 0x0E7F, "Thai"), (0x1E00, 0x1EFF, "Latn"), (0x1F00, 0x1FFF, "Grek"),
    (0x2C60, 0x2C7F, "Latn"), (0x2C80, 0x2CFF, "Copt"), (0xA720, 0xA7FF, "Latn"),
    (0xFB00, 0xFB06, "Latn"), (0xFB13, 0xFB4F, "Hebr"), (0xFB50, 0xFDFF, "Arab"),
    (0xFE70, 0xFEFF, "Arab"),
)


def script(code):
    """A rough script of the character: marks are `Zinh`, characters outside the ranges `Zyyy`."""
    if unicodedata.category(chr(code)) in ("Mn", "Me"):
        return "Zinh"
    return next((name for first, last, name in SCRIPT_RANGES if first <= code <= last and chr(code).isalpha()), "Zyyy")


def shaper(path):
    font = hb.Font(hb.Face(open(path, "rb").read()))
    cmap = TTFont(path, lazy=True).getBestCmap()

    def shape(text):
        buffer = hb.Buffer()
        buffer.add_codepoints(text)
        buffer.guess_segment_properties()
        buffer.cluster_level = hb.BufferClusterLevel.MONOTONE_CHARACTERS
        hb.shape(font, buffer, {})
        return [
            (i.cluster, font.get_glyph_h_advance(i.codepoint), p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buffer.glyph_infos, buffer.glyph_positions)
        ]

    return shape, set(cmap)


def samples(shared):
    letters, marks, texts = collections.defaultdict(list), [], []
    for code in sorted(shared):
        texts.append([code])
        kind = script(code)
        if kind == "Zinh":
            marks.append(code)
        elif kind != "Zyyy" and not (0xFB00 <= code <= 0xFDFF or 0xFE70 <= code <= 0xFEFF):
            letters[kind].append(code)
    for codes in letters.values():
        texts += [[code] * 3 for code in codes]
        if len(codes) <= MOST_LETTERS_FOR_PAIRS:
            texts += [[a, b] for a in codes for b in codes]
        texts += [[codes[0], mark] for mark in marks]
    return texts


def script_marks(script_tag, shared):
    from fontTools import unicodedata as ucd
    return [
        code for code in sorted(shared)
        if unicodedata.category(chr(code)) in ("Mn", "Me")
        and (ucd.script(chr(code)) == script_tag or script_tag in ucd.script_extension(chr(code)) and ucd.script(chr(code)) in ("Zinh", "Zyyy"))
    ]


def ligature_sequences(path):
    """The sequences of characters that the ligature substitutions of the face join."""
    font = TTFont(path)
    nominal = {}
    for code, name in sorted(font.getBestCmap().items()):
        nominal.setdefault(name, code)
    found = set()
    if "GSUB" not in font:
        return found
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for table in lookup.SubTable:
            table = getattr(table, "ExtSubTable", table)
            if getattr(table, "LookupType", lookup.LookupType) != 4:
                continue
            for first, ligatures in table.ligatures.items():
                for ligature in ligatures:
                    names = [first, *ligature.Component]
                    if all(name in nominal for name in names):
                        found.add(tuple(nominal[name] for name in names))
    return found


def mark_samples(script_tag, office_path, draft_path, shared):
    from fontTools import unicodedata as ucd
    marks = script_marks(script_tag, shared)
    letters = [c for c in sorted(shared) if ucd.script(chr(c)) == script_tag and unicodedata.category(chr(c)) not in ("Mn", "Me")
               and not (0xFB00 <= c <= 0xFDFF or 0xFE70 <= c <= 0xFEFF)]
    for letter in letters:
        for mark in marks:
            yield "letter, mark", [letter, mark]
            yield "first form, mark", [letter, mark, letter, letter]
            yield "middle form, mark", [letter, letter, mark, letter]
            yield "last form, mark", [letter, letter, letter, mark]
            for second in marks:
                yield "letter, two marks", [letter, mark, second]
    for sequence in sorted(ligature_sequences(office_path) | ligature_sequences(draft_path)):
        if not set(sequence) <= shared or ucd.script(chr(sequence[0])) != script_tag:
            continue
        for first in range(len(sequence)):
            for mark in marks:
                yield "ligature, mark", list(sequence[:first + 1]) + [mark] + list(sequence[first + 1:])
                for second in range(first + 1, len(sequence)):
                    for other in marks:
                        yield "ligature, two marks", list(sequence[:first + 1]) + [mark] + list(sequence[first + 1:second + 1]) + [other] + list(sequence[second + 1:])


def difference(theirs, ours):
    if [g[0] for g in theirs] != [g[0] for g in ours]:
        return "glyph count or cluster"
    for a, b in zip(theirs, ours):
        if a[1] != b[1]:
            return "advance"
    for a, b in zip(theirs, ours):
        if a[2] - a[1] != b[2] - b[1]:
            return "position: advance"
        if a[3:] != b[3:]:
            return "position: offset"
    return None


def main():
    arguments = sys.argv[1:]
    only, marks_of, every = None, None, 1
    if "--marks" in arguments:
        at = arguments.index("--marks")
        marks_of = arguments[at + 1]
        del arguments[at:at + 2]
    if "--every" in arguments:
        at = arguments.index("--every")
        every = int(arguments[at + 1])
        del arguments[at:at + 2]
    if "--kind" in arguments:
        at = arguments.index("--kind")
        only = arguments[at + 1]
        del arguments[at:at + 2]
    (office, office_codes), (draft, draft_codes) = shaper(arguments[0]), shaper(arguments[1])
    counts = collections.Counter()
    examples = collections.defaultdict(list)
    if marks_of:
        texts = [(kind, text) for index, (kind, text) in enumerate(mark_samples(marks_of, arguments[0], arguments[1], office_codes & draft_codes)) if index % every == 0]
    else:
        texts = [(None, text) for text in samples(office_codes & draft_codes)]
    for kind, text in texts:
        found = difference(office(text), draft(text))
        if found and (only is None or found == only):
            key = (found, kind or next((script(c) for c in text if script(c) not in ("Zyyy", "Zinh")), script(text[0])))
            counts[key] += 1
            if len(examples[key]) < 3:
                examples[key].append(" ".join(f"{c:04X}" for c in text))
    print(f"{len(texts)} samples")
    for (kind, name), count in sorted(counts.items(), key=lambda item: -item[1]):
        print(f"  {kind}, {name}: {count}  e.g. {' | '.join(examples[(kind, name)])}")


if __name__ == "__main__":
    main()

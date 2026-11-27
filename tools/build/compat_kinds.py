"""The kinds of the shaping samples that `compatifont check --list SCRIPT` lists as differing.

Reads the lines that `--list` writes to the standard error, keeps those of one pair of
subfamilies, shapes each sample again with HarfBuzz in the described face and in the matched
face, and counts the samples by kind:

- the effect: `width` when the sample's total advance differs, which can move a line break;
  `same width` when the glyph count, the clusters or the advances differ but their sum does not;
  `position` when only an offset differs (ink only); each with what differs (fewer or more
  glyphs in the described face, other clusters, other advances);
- the structure of the sample: its base (a letter, the dotted circle U+25CC, a presentation
  form, or none when it starts with a mark), its count of marks, whether a joiner (ZWJ, ZWNJ,
  CGJ) stands among them, whether the matched face joins letters into fewer glyphs (a
  ligature), and the tone letters U+02E5 to U+02E9;
- for the Arabic, the two known mark cases of 2026-11-26: yeh with hamza with a superscript alef,
  and two marks on one part of a ligature.

Prints counts and code points only:

    uv run -q --with uharfbuzz python3 -I -B compat_kinds.py LIST DESCRIBED MATCHED
        [--pair "Regular > Regular"] [--examples N]
"""

import argparse
import collections
import sys
import unicodedata

import uharfbuzz as hb

JOINERS = {0x200C, 0x200D, 0x034F}
DOTTED_CIRCLE = 0x25CC
TONE_LETTERS = range(0x02E5, 0x02EA)
YEH_WITH_HAMZA = 0x0626
SUPERSCRIPT_ALEF = 0x0670


def is_mark(cp):
    return unicodedata.category(chr(cp)) in ("Mn", "Me", "Mc")


def is_presentation_form(cp):
    return 0xFB1D <= cp <= 0xFDFF or 0xFE70 <= cp <= 0xFEFF


class Shaper:
    def __init__(self, path):
        with open(path, "rb") as file:
            self.font = hb.Font(hb.Face(file.read()))

    def shape(self, codes, feature):
        buffer = hb.Buffer()
        buffer.add_codepoints(codes)
        buffer.guess_segment_properties()
        features = {}
        if feature:
            tag, value = feature.split("=")
            features[tag] = int(value)
            buffer.script = "Zmth"
        hb.shape(self.font, buffer, features)
        return [
            (info.cluster, pos.x_advance, pos.y_advance, pos.x_offset, pos.y_offset)
            for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions)
        ]


def effect(described, matched):
    if len(described) != len(matched):
        glyphs = "fewer glyphs" if len(described) < len(matched) else "more glyphs"
    elif any(d[0] != m[0] for d, m in zip(described, matched)):
        glyphs = "other clusters"
    elif any(d[1:3] != m[1:3] for d, m in zip(described, matched)):
        glyphs = "other advances"
    elif any(d[3:] != m[3:] for d, m in zip(described, matched)):
        return "position"
    else:
        return "equal here"
    width = sum(g[1] for g in described) - sum(g[1] for g in matched)
    return f"width, {glyphs}" if width else f"same width, {glyphs}"


def structure(codes, matched):
    marks = sum(1 for c in codes if is_mark(c))
    letters = [c for c in codes if not is_mark(c) and c not in JOINERS]
    if any(c in TONE_LETTERS for c in codes):
        base = "tone letter"
    elif not letters or is_mark(codes[0]) or codes[0] in JOINERS:
        base = "no base"
    elif codes[0] == DOTTED_CIRCLE:
        base = "dotted circle"
    elif is_presentation_form(codes[0]):
        base = "presentation form"
    else:
        base = "letter"
    ligature = "ligature" if len(letters) > 1 and len(matched) < len(codes) else "no ligature"
    joiner = "joiner" if any(c in JOINERS for c in codes) else "no joiner"
    marks = "marks 0" if marks == 0 else "marks 1" if marks == 1 else "marks 2+"
    return f"{base}, {marks}, {joiner}, {ligature}"


def known_arabic(codes, matched):
    if YEH_WITH_HAMZA in codes and SUPERSCRIPT_ALEF in codes:
        return "yeh with hamza and superscript alef"
    marks = [i for i, c in enumerate(codes) if is_mark(c)]
    letters = [c for c in codes if not is_mark(c)]
    if len(letters) > 1 and len(matched) < len(codes):
        if any(b == a + 1 for a, b in zip(marks, marks[1:])):
            return "two marks on one ligature part"
        return "marks on several ligature parts"
    return "other"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("list")
    parser.add_argument("described")
    parser.add_argument("matched")
    parser.add_argument("--pair", default="Regular > Regular")
    parser.add_argument("--examples", type=int, default=2)
    args = parser.parse_args()
    described, matched = Shaper(args.described), Shaper(args.matched)
    kinds = collections.Counter()
    by_effect = collections.Counter()
    arabic = collections.Counter()
    examples = collections.defaultdict(list)
    total = 0
    with open(args.list, encoding="utf-8") as listing:
        for line in listing:
            fields = line.rstrip("\n").split("\t")
            if fields[0] != args.pair:
                continue
            total += 1
            sample = fields[1].split(" ")
            feature = next((s for s in sample if "=" in s), None)
            codes = [int(s[2:], 16) for s in sample if s.startswith("U+")]
            d, m = described.shape(codes, feature), matched.shape(codes, feature)
            kind = (effect(d, m), structure(codes, m))
            kinds[kind] += 1
            by_effect[kind[0]] += 1
            if any(0x0600 <= c <= 0x06FF or 0x0750 <= c <= 0x08FF for c in codes):
                arabic[(kind[0], known_arabic(codes, m))] += 1
            if len(examples[kind]) < args.examples:
                examples[kind].append(" ".join(sample))
    print(f"differing samples of {args.pair}: {total}")
    print("\nby effect (width can move a line break):")
    for name, count in by_effect.most_common():
        print(f"{count:>9}  {name}")
    print("\nby effect and structure:")
    for (name, shape), count in kinds.most_common():
        print(f"{count:>9}  {name:<20} {shape}   e.g. {' / '.join(examples[(name, shape)])}")
    if arabic:
        print("\nArabic samples by the known cases of 2026-11-26:")
        for (name, case), count in arabic.most_common():
            print(f"{count:>9}  {name:<20} {case}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

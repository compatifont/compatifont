"""stacked_marks.py OFFICE DRAFT [OFFICE DRAFT...] [--pairs LOWER:TOP...]: where a draft puts a mark
above another mark or above a letter's hamza, against the Office face. Each pair names the lower
character and the top mark in hexadecimal: a lower mark (by default shadda U+0651 under fatha,
damma, kasra and maddah, and hamza above U+0654 under maddah) or a letter with hamza above (U+0623,
U+0624 and U+0626 under fatha and damma).

For a lower mark, each Arabic letter that both faces map (U+0621 to U+06D3) is shaped by HarfBuzz
in its four contexts (alone, after tatweel, before tatweel, between tatweels) with the lower mark
and the top mark after it; for a letter, the letter alone in its four contexts with the top mark.
Each mark is found by its own glyph (the face's glyph for its code point), so a text where a face
substitutes one is left out and counted. For each text it compares (a) the top mark's place against
the letter's origin, from the offsets of the mark attachments, and (b) the ink gap: the bottom of
the top mark's ink less the top of the lower mark's ink, or of the letter's ink. It prints, for each
face and pair, the texts measured, those whose top mark the draft places otherwise and by how much,
and the gap in Office and in the draft, with the draft's difference, and the two ends of the gap apart:
(c) the bottom of the top mark's ink and (d) the top of the ink under it, each the draft's less the
Office face's; in font units and in em. A letter without hamza as LOWER (such as U+0628) gives the
marks' ink on a plain letter.

Needs uharfbuzz (`uv run -q --with uharfbuzz python3 -I -B stacked_marks.py ...`).
"""
import argparse
import os
import statistics
import unicodedata

import uharfbuzz as hb

LETTERS = range(0x0621, 0x06D4)
TATWEEL = "\u0640"
CONTEXTS = (("", ""), (TATWEEL, ""), ("", TATWEEL), (TATWEEL, TATWEEL))
PAIRS = ("0651:064E", "0651:064F", "0651:0650", "0651:0653", "0654:0653",
         "0623:064E", "0623:064F", "0624:064E", "0624:064F", "0626:064E", "0626:064F")


class Face:
    def __init__(self, path):
        self.face = hb.Face(hb.Blob.from_file_path(path))
        self.font = hb.Font(self.face)
        self.upem = self.face.upem
        self.cmap = set(self.face.unicodes)

    def glyph(self, code_point):
        return self.font.get_nominal_glyph(code_point)

    def shape(self, text):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.font, buffer)
        pen, glyphs = 0, []
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            extents = self.font.get_glyph_extents(info.codepoint)
            top = extents.y_bearing if extents else 0
            glyphs.append({"gid": info.codepoint, "cluster": info.cluster, "x": pen + position.x_offset,
                           "y": position.y_offset, "top": position.y_offset + top,
                           "bottom": position.y_offset + top + (extents.height if extents else 0)})
            pen += position.x_advance
        return glyphs


def parts(face, text, cluster, marks):
    """The letter's glyph and the glyphs of `marks` in the cluster of the letter, or None."""
    glyphs = [g for g in face.shape(text) if g["cluster"] == cluster]
    if len(glyphs) != 1 + len(marks):
        return None
    found = []
    for mark in marks:
        gid = face.glyph(mark)
        match = [g for g in glyphs if g["gid"] == gid]
        if len(match) != 1:
            return None
        found.append(match[0])
    letter = [g for g in glyphs if all(g is not f for f in found)]
    return [letter[0]] + found


def texts(office, draft, lower, top):
    """The texts of a pair, each with the cluster of its letter and the marks to find."""
    is_mark = unicodedata.combining(chr(lower)) > 0
    letters = [c for c in LETTERS if c in office.cmap and c in draft.cmap] if is_mark else [lower]
    marks = [lower, top] if is_mark else [top]
    for letter in letters:
        for before, after in CONTEXTS:
            yield before + chr(letter) + "".join(map(chr, marks)) + after, len(before), marks


def measure(office, draft, lower, top):
    places, gaps, inks, left_out = [], [], [], 0
    for text, cluster, marks in texts(office, draft, lower, top):
        ours, theirs = parts(office, text, cluster, marks), parts(draft, text, cluster, marks)
        if ours is None or theirs is None:
            left_out += 1
            continue
        # The glyph under the top mark: the lower mark, or the letter itself.
        o_under, d_under = ours[-2], theirs[-2]
        places.append((theirs[-1]["x"] - theirs[0]["x"] - (ours[-1]["x"] - ours[0]["x"]),
                       theirs[-1]["y"] - ours[-1]["y"]))
        gaps.append((ours[-1]["bottom"] - o_under["top"], theirs[-1]["bottom"] - d_under["top"]))
        inks.append((theirs[-1]["bottom"] - ours[-1]["bottom"], d_under["top"] - o_under["top"]))
    return places, gaps, inks, left_out


def em(value, upem):
    return f"{value:g} ({value / upem:+.3f} em)"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("faces", nargs="+")
    parser.add_argument("--pairs", nargs="+", default=list(PAIRS))
    args = parser.parse_args()
    if len(args.faces) % 2:
        raise SystemExit("give the faces in pairs: OFFICE DRAFT")
    for office_path, draft_path in zip(args.faces[::2], args.faces[1::2]):
        office, draft = Face(office_path), Face(draft_path)
        upem = office.upem
        print(os.path.basename(draft_path))
        for pair in args.pairs:
            lower, top = (int(p, 16) for p in pair.split(":"))
            places, gaps, inks, left_out = measure(office, draft, lower, top)
            line = f"  U+{top:04X} on U+{lower:04X}: {len(gaps)} texts ({left_out} left out)"
            if not gaps:
                print(line)
                continue
            moved = sum(1 for p in places if p != (0, 0))
            o = statistics.median(g[0] for g in gaps)
            d = statistics.median(g[1] for g in gaps)
            diff = [g[1] - g[0] for g in gaps]
            print(f"{line}; (a) place differs in {moved}; (b) ink gap median Office {em(o, upem)}, "
                  f"draft {em(d, upem)}, draft - Office median {em(statistics.median(diff), upem)} "
                  f"[{min(diff)}, {max(diff)}]; (c) the top mark's ink bottom, draft - Office median "
                  f"{em(statistics.median(i[0] for i in inks), upem)}; (d) the ink top under it, draft - Office median "
                  f"{em(statistics.median(i[1] for i in inks), upem)}")


if __name__ == "__main__":
    main()

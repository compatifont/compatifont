"""How well candidate faces for the Arabic of the open fonts connect when they are laid out with the
Office face's numbers, as a layout engine would draw a draft built on them.

Each line of PLAIN (text without marks) and VOWELLED (text with harakat), both written for this, is
shaped with HarfBuzz in OFFICE, which gives each glyph's place, advance and mark offset. The
candidate draws it on those numbers as a draft does (`arabic_observed.py`): each run of letters
that both faces draw as one or more glyphs gets the candidate's glyphs of those letters shaped
alone, between tatweels on the sides where they join (a draft has one glyph for each Office glyph,
so the candidate's forms that depend on the letters around them do not come in), at one scale for
both axes only (units per em), in the Office advance of the run: a run that joins on one side has that side
at its edge, one that joins on both has its left side at the left edge and, where the candidate
is narrower, a joining stroke of the candidate's tatweel to the edge, and one that joins on neither
side stands in the middle; each mark is moved across into the middle of the Office mark glyph's box
at the Office offset, its height the candidate's own plus the Office offset. Office's text is
rendered from its own file with the same numbers. Office is read only through HarfBuzz's numbers,
its glyphs' boxes and rendered pixels; no outline of it is kept.

Measured per face, at SIZE pixels per em:

- joins: at each join between two letters that connect (in different runs; Office's own stroke
  there found from its rendered pixels), the ink of each letter next to the join line around the
  candidate's own joining height (its tatweel's): a break (a letter has no ink there, or no ink
  crosses the join line), a step (the two letters' strokes at the line overlap by less than half
  the thinner) or an overlap (the letters' inks meet outside the joining stroke); per 1,000 joins,
  with the median height of the stroke's middle over Office's (per mille of the em, positive
  lower) and of its thickness over Office's;
- collisions: the pairs of letter runs one or two apart that do not connect and whose inks meet,
  per 1,000 pairs, against Office's own count;
- marks: the harakat whose ink touches another mark or a letter, against Office's own count, and
  the groups of marks on a letter that Office draws and the candidate draws without ink;
- widths: the letter forms (each letter of the texts in its four forms) whose own advance is within
  5 % and within 10 % of Office's;
- coverage of Office's Arabic code points, and the license that the face's name table states.

JOINING is Unicode's ArabicShaping.txt, which says which letters join on which side (a test of
glyphs cannot: many faces draw a letter's final and isolated forms with one glyph).

FACES is a list file (candidates.tsv of `fetch_arabic_candidates.py`: path under ROOT, source,
license); one face per family is kept, the one nearest to regular weight and upright. Writes the
table, ranked by joins that fail plus letters that collide, then marks that touch beyond Office's, to TABLE (Markdown), and
with --sheet OUT_PREFIX the plain and the vowelled lines in Office and below it in the best COUNT
faces (OUT_PREFIX-plain.png, OUT_PREFIX-vowelled.png).

`uv run -q --with uharfbuzz --with fonttools --with freetype-py --with pillow --with numpy python3 -I -B arabic_connect.py OFFICE PLAIN VOWELLED ROOT FACES TABLE JOINING [--size N] [--jobs N] [--sheet OUT_PREFIX] [--count N]`
"""
import argparse
import concurrent.futures
import os
import re
import statistics
import sys
import unicodedata

import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arabic_forms import FORMS  # noqa: E402

TATWEEL = 0x0640
STROKE_OVERLAP = 40
INK = 96


def arabic(code):
    return 0x0600 <= code <= 0x06FF or 0x0750 <= code <= 0x077F or 0x08A0 <= code <= 0x08FF or 0xFB50 <= code <= 0xFDFF or 0xFE70 <= code <= 0xFEFF


JOINING = {}


def read_joining(path):
    """Unicode's joining types (ArabicShaping.txt): {code point: D, R, L, C, U or T}."""
    for line in open(path, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line:
            code, _, kind, _ = (field.strip() for field in line.split(";"))
            JOINING[int(code, 16)] = kind


def joins(code, side):
    """Whether a letter joins the next letter (`side` "left") or the one before ("right")."""
    kind = JOINING.get(code, "U")
    return kind in ("D", "C") if side == "left" else kind in ("D", "R", "C")


def drawable(code, cmap):
    """Whether a face can draw a code point: it maps it, or it is a presentation form whose
    letters it maps (a build maps the form to the face's own shaped glyph)."""
    if code in cmap:
        return True
    parts = unicodedata.decomposition(chr(code)).split()
    if not parts or not parts[0].startswith("<"):
        return False
    return all(int(part, 16) in cmap for part in parts[1:])


def mark(code):
    return unicodedata.category(chr(code)) == "Mn"


class Face:
    def __init__(self, path, size):
        self.path = path
        data = open(path, "rb").read()
        self.hb = hb.Font(hb.Face(data))
        self.font = TTFont(path, lazy=True)
        self.upem = self.font["head"].unitsPerEm
        self.cmap = self.font.getBestCmap() or {}
        self.ft = freetype.Face(path)
        self.ft.set_char_size(size * 64)
        self.size = size

    def shape(self, codes):
        buffer = hb.Buffer()
        buffer.add_codepoints(codes)
        buffer.guess_segment_properties()
        buffer.cluster_level = hb.BufferClusterLevel.MONOTONE_CHARACTERS
        hb.shape(self.hb, buffer, {})
        pen, glyphs = 0, []
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            glyphs.append((info.codepoint, info.cluster, pen, position.x_advance, position.x_offset, position.y_offset))
            pen += position.x_advance
        return glyphs

    def box(self, glyph):
        """The glyph's ink box (x min, x max) in its units, from the glyph table's numbers."""
        glyf = self.font["glyf"] if "glyf" in self.font else None
        if glyf is None:
            return None
        entry = glyf[self.font.getGlyphName(glyph)]
        if entry.numberOfContours == 0:
            return None
        if not hasattr(entry, "xMin"):
            entry.recalcBounds(glyf)
        return entry.xMin, entry.xMax

    def ink_box(self, glyph):
        """The ink box (x min, x max) in units, from the rendered outline when there is no glyph table."""
        box = self.box(glyph) if "glyf" in self.font else None
        if box is None:
            self.ft.load_glyph(glyph, freetype.FT_LOAD_NO_SCALE)
            points = self.ft.glyph.outline.points
            if not points:
                return None
            xs = [p[0] for p in points]
            box = (min(xs), max(xs))
        return box

    def render(self, glyph, x, y):
        """The ink of `glyph` with its origin at pixel (x, y) (y down from the top, fractions kept):
        (L array, left, top)."""
        whole_x, whole_y = int(np.floor(x)), int(np.floor(y))
        matrix = freetype.Matrix(0x10000, 0, 0, 0x10000)
        delta = freetype.Vector(round((x - whole_x) * 64), round(-(y - whole_y) * 64))
        self.ft.set_transform(matrix, delta)
        self.ft.load_glyph(glyph, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_BITMAP)
        slot = self.ft.glyph
        bitmap = slot.bitmap
        if not bitmap.width or not bitmap.rows:
            return None
        ink = np.array(bitmap.buffer, dtype=np.uint8).reshape(bitmap.rows, bitmap.pitch)[:, :bitmap.width]
        return ink, whole_x + slot.bitmap_left, whole_y - slot.bitmap_top

    def tatweel_band(self):
        glyph = self.cmap.get(TATWEEL)
        if glyph is None:
            return None
        self.ft.load_glyph(self.font.getGlyphID(glyph), freetype.FT_LOAD_NO_SCALE)
        ys = [p[1] for p in self.ft.glyph.outline.points]
        return (min(ys), max(ys)) if ys else None


class Canvas:
    """The elements of one drawn line: (kind, owner, ink array, left, top)."""

    def __init__(self, face, scale):
        self.face, self.scale, self.items, self.missing = face, scale, [], 0

    def glyph(self, kind, owner, glyph, x_units, y_units, baseline, origin):
        px = self.face.size / self.face.upem
        drawn = self.face.render(glyph, origin + x_units * px, baseline - y_units * px)
        if drawn:
            self.items.append((kind, owner, *drawn))

    def rectangle(self, owner, x0, x1, y0, y1, baseline, origin, px):
        left, right = origin + x0 * px, origin + x1 * px
        top, bottom = baseline - y1 * px, baseline - y0 * px
        width, height = max(1, int(np.ceil(right)) - int(np.floor(left))), max(1, int(np.ceil(bottom)) - int(np.floor(top)))
        ink = np.zeros((height, width), dtype=np.uint8)
        ink[:, :] = 255
        self.items.append(("base", owner, ink, int(np.floor(left)), int(np.floor(top))))

    def letter_masks(self):
        """Each run's letter ink as (mask, top, left) in its own box."""
        boxes = {}
        for kind, owner, ink, left, top in self.items:
            if kind == "base":
                t, l, b, r = boxes.get(owner, (top, left, top + ink.shape[0], left + ink.shape[1]))
                boxes[owner] = (min(t, top), min(l, left), max(b, top + ink.shape[0]), max(r, left + ink.shape[1]))
        masks = {owner: np.zeros((b - t, r - l), dtype=np.uint8) for owner, (t, l, b, r) in boxes.items()}
        for kind, owner, ink, left, top in self.items:
            if kind == "base":
                t, l = boxes[owner][:2]
                region = masks[owner][top - t:top - t + ink.shape[0], left - l:left - l + ink.shape[1]]
                np.maximum(region, ink, out=region)
        return {owner: (masks[owner] > INK, boxes[owner][0], boxes[owner][1]) for owner in masks}

    def mask(self, shape, select):
        out = np.zeros(shape, dtype=np.uint8)
        for kind, owner, ink, left, top in self.items:
            if select(kind, owner):
                region = out[top:top + ink.shape[0], left:left + ink.shape[1]]
                np.maximum(region, ink[:region.shape[0], :region.shape[1]], out=region)
        return out > INK


def spans_of(office_glyphs, candidate_glyphs, text):
    """Runs of base characters that both faces draw with their own glyphs: [(first, end)] by index."""
    starts_o = {g[1] for g in office_glyphs if not mark(text[g[1]])}
    starts_c = {g[1] for g in candidate_glyphs if not mark(text[g[1]])}
    common = sorted(starts_o & starts_c)
    spans = []
    for index, start in enumerate(common):
        end = common[index + 1] if index + 1 < len(common) else len(text)
        spans.append((start, end))
    return spans


def draw_line(office, candidate, text, baseline, origin):
    """Office's drawing and the candidate's drawing of `text` on Office's numbers, as two Canvases,
    and the connected joins [(right span, left span, join x in units)]."""
    office_glyphs = office.shape(text)
    candidate_glyphs = candidate.shape(text)
    spans = spans_of(office_glyphs, candidate_glyphs, text)
    span_of = {}
    for index, (start, end) in enumerate(spans):
        for at in range(start, end):
            span_of[at] = index
    scale = office.upem / candidate.upem
    ours, theirs = Canvas(office, 1), Canvas(candidate, scale)
    for glyph, cluster, pen, advance, x_offset, y_offset in office_glyphs:
        kind = "mark" if mark(text[cluster]) and advance == 0 else "base"
        owner = cluster if kind == "mark" else span_of.get(cluster, -1)
        ours.glyph(kind, owner, glyph, pen + x_offset, y_offset, baseline, origin)
    letters = [i for i, code in enumerate(text) if not mark(code)]

    def connected(a, b):
        return joins(text[a], "left") and joins(text[b], "right")

    next_letter = {a: b for a, b in zip(letters, letters[1:])}
    previous_letter = {b: a for a, b in zip(letters, letters[1:])}
    band = candidate.tatweel_band()
    found = []
    for index, (start, end) in enumerate(spans):
        in_office = [g for g in office_glyphs if span_of.get(g[1]) == index and not (mark(text[g[1]]) and g[3] == 0)]
        if not in_office:
            continue
        span_letters = [i for i in letters if start <= i < end]
        first, last = span_letters[0], span_letters[-1]
        right_join = first in previous_letter and connected(previous_letter[first], first)
        left_join = last in next_letter and connected(last, next_letter[last])
        before = [TATWEEL] if right_join else []
        alone = before + [text[i] for i in span_letters] + ([TATWEEL] if left_join else [])
        in_candidate = [g for g in candidate.shape(alone) if len(before) <= g[1] < len(before) + len(span_letters)]
        left = min(g[2] for g in in_office)
        advance = sum(g[3] for g in in_office)
        width = sum(g[3] for g in in_candidate) * scale
        difference = advance - width
        move = max(difference, 0) if left_join and right_join else difference if right_join else 0 if left_join else difference / 2
        if left_join and right_join and move > 0 and band:
            px = office.size / office.upem
            theirs.rectangle(index, left, left + move + STROKE_OVERLAP, band[0] * scale, band[1] * scale, baseline, origin, px)
        candidate_left = min((g[2] for g in in_candidate), default=0)
        for glyph, cluster, pen, _, x_offset, y_offset in in_candidate:
            theirs.glyph("base", index, glyph, (left + move) / scale + (pen - candidate_left) + x_offset, y_offset, baseline, origin)
        if left_join:
            found.append((index, span_of.get(next_letter[last]), left))
    groups, current = [], []
    for index, code in enumerate(text):
        if mark(code):
            current.append(index)
        elif current:
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    for group in groups:
        placed = [g for g in office_glyphs if g[1] in group and g[3] == 0]
        drawn = [g for g in candidate_glyphs if g[1] in group and g[3] == 0]
        if placed and not any(candidate.ink_box(g[0]) for g in drawn):
            theirs.missing += 1
        if not placed or not drawn:
            continue
        if len(placed) == len(drawn):
            pairs = [([p], [d]) for p, d in zip(placed, drawn)]
        else:
            pairs = [(placed, drawn)]
        for office_part, own_part in pairs:
            boxes = [(office.box(g[0]), g) for g in office_part]
            boxes = [(box, g) for box, g in boxes if box]
            if not boxes:
                continue
            low = min(g[2] + g[4] + box[0] for box, g in boxes)
            high = max(g[2] + g[4] + box[1] for box, g in boxes)
            own = [(candidate.ink_box(g[0]), g) for g in own_part]
            own = [(box, g) for box, g in own if box]
            if not own:
                continue
            own_low = min(g[4] + box[0] for box, g in own)
            own_high = max(g[4] + box[1] for box, g in own)
            shift = (low + high) / 2 / scale - (own_low + own_high) / 2
            y = office_part[0][5] / scale
            for box, g in own:
                theirs.glyph("mark", g[1], g[0], shift + g[4], y + (g[5] - own[0][1][5]), baseline, origin)
    return ours, theirs, [(a, b, x) for a, b, x in found if b is not None and b != a]


def runs(column):
    """Runs of True in a 1-D array: [(first, end)]."""
    found, start = [], None
    for i, value in enumerate(column):
        if value and start is None:
            start = i
        elif not value and start is not None:
            found.append((start, i))
            start = None
    if start is not None:
        found.append((start, len(column)))
    return found


def judge(a, b, x, near):
    """A join's verdict from the masks of the right letter `a` and the left letter `b` at the join
    column `x`, against the band `near` (first row, end row) of Office's stroke: ("break" | "step" |
    "overlap" | "joined", stroke rows or None)."""
    top, bottom = near
    thickness = bottom - top
    window = slice(max(0, top - max(thickness, 3)), bottom + max(thickness, 3))
    right = a[window, x:x + 3].any(axis=1)
    left = b[window, max(0, x - 3):x].any(axis=1)
    across = (a | b)[window, max(0, x - 1):x + 2].any(axis=0)
    if not right.any() or not left.any() or not across.all():
        return "break", None
    centre = (top + bottom) / 2 - window.start

    def nearest(rows):
        return min(runs(rows), key=lambda r: abs((r[0] + r[1]) / 2 - centre))

    ra, rb = nearest(right), nearest(left)
    shared = min(ra[1], rb[1]) - max(ra[0], rb[0])
    if shared < 0.5 * min(ra[1] - ra[0], rb[1] - rb[0]):
        return "step", None
    stroke = (min(ra[0], rb[0]) + window.start, max(ra[1], rb[1]) + window.start)
    both = a & b
    both[stroke[0] - 1:stroke[1] + 1, :] = False
    if both.sum() > 4:
        return "overlap", stroke
    return "joined", stroke


def collisions(canvas, connected):
    """Pairs of runs one or two apart that do not connect and whose letter inks meet (more than 4
    pixels), and the pairs looked at."""
    masks = canvas.letter_masks()
    owners = sorted(o for o in masks if o >= 0)
    joined = {(a, b) for a, b, _ in connected} | {(b, a) for a, b, _ in connected}
    found = pairs = 0
    for index, a in enumerate(owners):
        for b in owners[index + 1:index + 3]:
            if (a, b) in joined:
                continue
            pairs += 1
            ma, ta, la = masks[a]
            mb, tb, lb = masks[b]
            top, left = max(ta, tb), max(la, lb)
            bottom, right = min(ta + ma.shape[0], tb + mb.shape[0]), min(la + ma.shape[1], lb + mb.shape[1])
            if bottom <= top or right <= left:
                continue
            meet = ma[top - ta:bottom - ta, left - la:right - la] & mb[top - tb:bottom - tb, left - lb:right - lb]
            found += meet.sum() > 4
    return found, pairs


def dilated(mask):
    out = mask.copy()
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def touching_marks(canvas, shape):
    owners = sorted({owner for kind, owner, *_ in canvas.items if kind == "mark"})
    count = 0
    for owner in owners:
        own = canvas.mask(shape, lambda kind, o, owner=owner: kind == "mark" and o == owner)
        rest = canvas.mask(shape, lambda kind, o, owner=owner: not (kind == "mark" and o == owner))
        count += bool((dilated(own) & rest).any())
    return count, len(owners)


def measure_lines(office, candidate, lines):
    size = office.size
    joins, verdicts, offsets, thickness, touching, marks_seen = 0, {"break": 0, "step": 0, "overlap": 0}, [], [], [0, 0, 0], 0
    office_verdicts = {"break": 0, "step": 0, "overlap": 0}
    clashes = [0, 0, 0]
    for line in lines:
        text = list(map(ord, line))
        width = round(sum(g[3] for g in office.shape(text)) * size / office.upem) + 4 * size
        shape = (4 * size, width)
        baseline, origin = 2.6 * size, 2 * size
        ours, theirs, connected = draw_line(office, candidate, text, baseline, origin)
        touching[2] += theirs.missing
        band = candidate.tatweel_band()
        own_band = (int(np.floor(baseline - band[1] * size / candidate.upem)), int(np.ceil(baseline - band[0] * size / candidate.upem))) if band else None
        for a, b, x_units in connected:
            x = int(round(origin + x_units * size / office.upem))
            oa = ours.mask(shape, lambda kind, o, a=a: kind == "base" and o == a)
            ob = ours.mask(shape, lambda kind, o, b=b: kind == "base" and o == b)
            rows = oa[:, x:x + 3].any(axis=1) & ob[:, max(0, x - 3):x].any(axis=1)
            band = runs(rows)
            if not band:
                continue
            near = min(band, key=lambda r: abs((r[0] + r[1]) / 2 - baseline))
            joins += 1
            verdict, _ = judge(oa, ob, x, near)
            if verdict != "joined":
                office_verdicts[verdict] += 1
            ca = theirs.mask(shape, lambda kind, o, a=a: kind == "base" and o == a)
            cb = theirs.mask(shape, lambda kind, o, b=b: kind == "base" and o == b)
            verdict, stroke = judge(ca, cb, x, own_band or near)
            if verdict != "joined":
                verdicts[verdict] += 1
                if WHY:
                    print(f"{verdict}: U+{text[a]:04X} U+{text[b]:04X}", file=sys.stderr)
            if stroke:
                offsets.append(((stroke[0] + stroke[1]) - (near[0] + near[1])) / 2 / size * 1000)
                thickness.append((stroke[1] - stroke[0]) / max(1, near[1] - near[0]))
        office_found, pairs = collisions(ours, connected)
        found, _ = collisions(theirs, connected)
        clashes[0] += office_found
        clashes[1] += found
        clashes[2] += pairs
        if any(mark(c) for c in text):
            ours_touching, seen = touching_marks(ours, shape)
            theirs_touching, _ = touching_marks(theirs, shape)
            touching[0] += ours_touching
            touching[1] += theirs_touching
            marks_seen += seen
    return joins, verdicts, office_verdicts, offsets, thickness, touching, marks_seen, clashes


def form_widths(office, candidate, letters):
    within5 = within10 = total = 0
    for code in letters:
        if code not in candidate.cmap:
            continue
        for form in FORMS:
            before, after = FORMS[form]
            text = before + [code] + after
            at = len(before)
            theirs = sum(g[3] for g in office.shape(text) if g[1] == at) / office.upem
            ours = sum(g[3] for g in candidate.shape(text) if g[1] == at) / candidate.upem
            if theirs:
                total += 1
                within5 += abs(ours / theirs - 1) <= 0.05
                within10 += abs(ours / theirs - 1) <= 0.10
    return within5, within10, total


def one(task):
    global WHY
    office_path, path, licence, plain, vowelled, size, joining, WHY = task
    read_joining(joining)
    try:
        office, candidate = Face(office_path, size), Face(path, size)
        office_codes = [c for c in office.cmap if arabic(c)]
        coverage = sum(c in candidate.cmap for c in office_codes)
        reachable = sum(drawable(c, candidate.cmap) for c in office_codes)
        letters = sorted({ord(c) for line in plain for c in line if arabic(ord(c)) and not mark(ord(c)) and 0x0621 <= ord(c) <= 0x06D3})
        joins, verdicts, office_verdicts, offsets, thickness, touching, marks_seen, clashes = measure_lines(office, candidate, plain + vowelled)
        within5, within10, forms = form_widths(office, candidate, letters)
        failing = sum(verdicts.values())
        return {
            "path": path, "licence": full_licence(path) or licence, "joins": joins,
            "failing per 1,000": round(1000 * failing / joins, 1) if joins else None,
            "breaks": verdicts["break"], "steps": verdicts["step"], "overlaps": verdicts["overlap"],
            "office failing": sum(office_verdicts.values()),
            "stroke offset": round(statistics.median(offsets), 1) if offsets else None,
            "stroke thickness": round(statistics.median(thickness), 2) if thickness else None,
            "collisions per 1,000": round(1000 * clashes[1] / clashes[2], 1) if clashes[2] else None,
            "office collisions": clashes[0], "collisions": clashes[1], "pairs": clashes[2],
            "marks touching": touching[1], "office marks touching": touching[0], "marks": marks_seen, "marks missing": touching[2],
            "forms within 5 %": round(within5 / forms, 2) if forms else 0,
            "forms within 10 %": round(within10 / forms, 2) if forms else 0,
            "coverage": coverage, "reachable": reachable, "office code points": len(office_codes),
        }
    except Exception as error:
        return {"path": path, "licence": licence, "error": f"{type(error).__name__}: {error}"}


def family_faces(root, rows):
    """One face per family: the one nearest to regular weight, upright, on the shortest path."""
    chosen = {}
    for path, source, licence in rows:
        full = os.path.join(root, path)
        try:
            font = TTFont(full, lazy=True)
            name = font["name"]
            family = name.getDebugName(16) or name.getDebugName(1) or os.path.basename(path)
            weight = font["OS/2"].usWeightClass
            italic = bool(font["OS/2"].fsSelection & 1) or "italic" in os.path.basename(path).lower()
        except Exception:
            continue
        key = re.sub(r"\s+(fd-wol|fd|wol|vf)$", "", family.lower())
        family = family[:len(key)]
        rank = (italic, abs(weight - 400), any(v in path for v in ("Farsi-Digits", "Without-Latin", "webfonts", "/web/")), len(path))
        if key not in chosen or rank < chosen[key][0]:
            chosen[key] = (rank, full, licence, family)
    return [(full, licence, family) for _, full, licence, family in chosen.values()]


def full_licence(path):
    """The face's own license description and URL (name records 13 and 14), whole."""
    name = TTFont(path, lazy=True)["name"]
    return " ".join(" ".join((name.getDebugName(id_) or "").split()) for id_ in (13, 14)).strip()


def licence_kind(text):
    """OFL, Apache, GPL or other, from the license text and URL of the name table."""
    low = text.lower()
    for kind, words in (("OFL", ("open font licen", "sil open font", "scripts.sil.org/ofl", "openfontlicense", " ofl")), ("Apache", ("apache",)),
                        ("GPL", ("gpl", "gnu general public", "copyleft", "freefont")), ("Bitstream Vera", ("bitstream vera", "dejavu"))):
        if any(word in low for word in words):
            return kind
    return "other: " + (text[:60] or "none given")


COVERED = 0.9
WHY = False


def write_table(file, results, families):
    file.write("| Rank | Family | Joins failing per 1,000 (break, step, overlap) | Letters colliding per 1,000 pairs (Office) | Stroke middle vs Office, per mille em | Stroke thickness vs Office | Harakat touching (Office) of marks, mark groups missing | Forms within 5 % / 10 % | Coverage of Office's code points (with presentation forms from their letters) | License |\n")
    file.write("|---:|---|---|---|---:|---:|---|---|---:|---|\n")
    for rank, r in enumerate(results, 1):
        file.write(f"| {rank} | {families[r['path']]} | {r['failing per 1,000']} ({r['breaks']}, {r['steps']}, {r['overlaps']} of {r['joins']}) | "
                   f"{r['collisions per 1,000']} ({r['office collisions']}) of {r['pairs']} | "
                   f"{r['stroke offset']} | {r['stroke thickness']} | {r['marks touching']} ({r['office marks touching']}) of {r['marks']}, {r['marks missing']} missing | "
                   f"{r['forms within 5 %']:.2f} / {r['forms within 10 %']:.2f} | {r['coverage']} ({r['reachable']}) of {r['office code points']} | {licence_kind(r['licence'])} |\n")


def sheet(path, office_path, faces, lines, size):
    from PIL import Image, ImageDraw, ImageFont

    label_font = ImageFont.load_default(size=max(12, size // 5))
    office = Face(office_path, size)
    blocks = []
    for line in lines:
        text = list(map(ord, line))
        width = round(sum(g[3] for g in office.shape(text)) * size / office.upem) + 3 * size + 300
        rows = []
        for index, (face_path, label) in enumerate([(office_path, "Office")] + faces):
            candidate = Face(face_path, size)
            shape = (round(2.2 * size), width)
            ours, theirs, _ = draw_line(office, candidate, text, 1.5 * size, 300 + size)
            canvas = ours if index == 0 else theirs
            ink = np.zeros(shape, dtype=np.uint8)
            for kind, owner, glyph_ink, left, top in canvas.items:
                region = ink[top:top + glyph_ink.shape[0], left:left + glyph_ink.shape[1]]
                np.maximum(region, glyph_ink[:region.shape[0], :region.shape[1]], out=region)
            image = Image.fromarray(255 - ink)
            ImageDraw.Draw(image).text((6, 6), label[:40], fill=0, font=label_font)
            rows.append(image)
        block = Image.new("L", (width, sum(r.height for r in rows) + size // 3), 255)
        y = 0
        for row in rows:
            block.paste(row, (0, y))
            y += row.height
        ImageDraw.Draw(block).line((0, block.height - 2, width, block.height - 2), fill=140)
        blocks.append(block)
    image = Image.new("L", (max(b.width for b in blocks), sum(b.height for b in blocks)), 255)
    y = 0
    for block in blocks:
        image.paste(block, (0, y))
        y += block.height
    image.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("office")
    parser.add_argument("plain")
    parser.add_argument("vowelled")
    parser.add_argument("root")
    parser.add_argument("faces")
    parser.add_argument("table")
    parser.add_argument("joining")
    parser.add_argument("--size", type=int, default=96)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--sheet")
    parser.add_argument("--why", action="store_true", help="print each failing join's two letters")
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--show", help="families for the sheet, comma-separated, instead of the first COUNT of the ranking")
    arguments = parser.parse_args()
    read = lambda path: [line.strip() for line in open(path, encoding="utf-8") if line.strip()]
    plain, vowelled = read(arguments.plain), read(arguments.vowelled)
    rows = [line.rstrip("\n").split("\t") for line in open(arguments.faces)]
    faces = family_faces(arguments.root, rows)
    read_joining(arguments.joining)
    tasks = [(arguments.office, full, licence, plain, vowelled, arguments.size, arguments.joining, arguments.why) for full, licence, _ in faces]
    families = {full: family for full, _, family in faces}
    with concurrent.futures.ProcessPoolExecutor(arguments.jobs) as pool:
        results = list(pool.map(one, tasks))
    good = [r for r in results if "error" not in r and r["joins"]]
    defects = lambda r: r["failing per 1,000"] + r["collisions per 1,000"] + 1000 * (max(0, r["marks touching"] - r["office marks touching"]) + r["marks missing"]) / max(1, r["marks"])
    good.sort(key=lambda r: (r["reachable"] < COVERED * r["office code points"], defects(r), -r["forms within 10 %"]))
    free = [r for r in good if licence_kind(r["licence"]) in ("OFL", "Apache")]
    other = [r for r in good if licence_kind(r["licence"]) not in ("OFL", "Apache")]
    with open(arguments.table, "w") as file:
        file.write(f"Ranked by coverage first (at least {COVERED:.0%} of Office's code points, counting presentation forms whose letters the face has), then by joins failing plus letters colliding per 1,000, plus harakat touching beyond Office's count per 1,000 marks.\n\n")
        file.write("OFL or Apache:\n\n")
        write_table(file, free, families)
        file.write("\nOther licenses:\n\n")
        write_table(file, other, families)
    measured = len(good)
    good = free
    errors = [r for r in results if "error" in r]
    print(f"{len(faces)} families, {measured} measured, {len(free)} OFL or Apache, {len(errors)} failed: {[(os.path.basename(r['path']), r['error'][:80]) for r in errors]}")
    print(f"Office's own joins failing on the same texts: {good[0]['office failing'] if good else '-'} of {good[0]['joins'] if good else '-'}")
    for r in good[:12]:
        print(families[r["path"]], r["failing per 1,000"], r["marks touching"], r["office marks touching"], r["forms within 10 %"], r["coverage"])
    if arguments.sheet:
        best = [(r["path"], families[r["path"]]) for r in good[:arguments.count]]
        if arguments.show:
            by_name = {families[r["path"]]: r["path"] for r in results if "error" not in r}
            best = [(by_name[name], name) for name in arguments.show.split(",")]
        sheet(arguments.sheet + "-plain.png", arguments.office, best, plain[:4], arguments.size)
        sheet(arguments.sheet + "-vowelled.png", arguments.office, best, vowelled[:4], arguments.size)
        print(f"sheets: {arguments.sheet}-plain.png, {arguments.sheet}-vowelled.png")


if __name__ == "__main__":
    main()

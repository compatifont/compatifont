"""Gives an open-font draft an Arabic part whose shaping is written from what HarfBuzz does with the
Office face, with lookups of its own and Noto Naskh Arabic's outlines.

No table of the Office face enters the draft. The script shapes generated texts with the Office
face (OFFICE, the target's font folder) and records what the shaper gives, when it runs:

- each Arabic code point that the face maps, alone, first, middle and last (the forms), and the
  glyph of its character map entry (its nominal glyph), but a character whose glyph a character
  outside Arabic shares, which keeps the draft's glyph, and one that Noto draws more than
  `WIDEST_INK` times as wide as the Office glyph's ink, which stays out;
- every sequence of two letters, of three basic letters (U+0621 to U+064A) and of the compatibility
  decomposition of each mapped ligature, each presentation form beside each letter, common character
  and presentation form, alone and between tatweels, and each ligature found grown by one letter
  before or after or with one letter changed, until no new ligature is found: where the shaper draws
  several letters with one glyph (a ligature, and the feature that makes it), where it moves a
  glyph's advance or offset against shaping without kerning (kerning, in a text with a ligature seen
  with the ligature on), and where its contextual alternates, or in a text that it draws with a
  glyph for each character its ligature features, change a glyph, by the glyphs before and after it,
  none at the text's start or end (and where they keep a glyph); each pair of letters with an
  alternate at its start or end, again after or before each letter, each common character and each
  ligature drawn as one glyph that leaves that letter's form, with a letter's kerning given to the
  pair that makes it (`look_joined`);
- each ligature found with each mark and each pair of marks after each component but the last:
  whether the ligature skips them (and their offsets on the component), takes them in as
  components, or leaves its letters apart;
- each letter form with each mark, and each basic letter with each pair of marks: each mark's
  glyph and offset in the buffer's order, against the glyphs that HarfBuzz has before any
  substitution (the mark sequences that the face draws with other glyphs), and whether a second
  mark stands where it stands alone on the letter or at one offset from the first; then each
  letter form with each pair that the face draws with other glyphs or stacks by letter (a mark's
  offset on a letter is taken from the texts with that mark alone where there are any), and each
  basic letter with each pair that the face draws as one glyph and each mark after or before it:
  where the third mark stands on that glyph, or that glyph on the third mark;
- each ligature found with each mark after its last component, and each ligature that has another
  glyph with marks between also with each mark or such pair between and each mark after.

The draft gets one glyph for each Office glyph that the shaper gave, from Noto's outlines in the
draft's units, never scaled otherwise or stretched (a form from Noto's shaping of the same text and
a ligature from Noto's shaping of its letters, moved across to the Office advance on the side where
it joins, with a joining stroke of tatweel's height where it joins on both sides and Noto is
narrower; a mark moved across into the middle of the Office glyph's box; where the Office face
draws several forms of a letter with one glyph, such as Arial's initial and medial lam, each form
that Noto draws otherwise gets a glyph of its own with the Office glyph's advance, offsets and
rules; a presentation form that Noto lacks is Noto's shaping of its decomposition, joined on the
sides of its form in every context, and stays empty when Noto draws it wider than twice the
Office advance; a character that the Office face splits into several glyphs, which Noto does not
draw, is split as the Office face splits it, into empty glyphs with its advances), and lookups of
its own under
the script `arab`: `ccmp` ligatures of mark sequences (a sequence drawn with several glyphs
becomes an empty glyph that a multiple substitution splits), `isol`, `init`, `medi` and `fina` single
substitutions from the nominal glyph, ligatures under the feature that makes each in the Office
face (those that take in marks first, then those that skip marks, then the others), `kern` pair
positions (and, for a pair of letters that the Office face draws as one body with their dots apart,
a pair position that skips marks and gives the draft's two letters the body's advance), and
`mark` (to letters, then to ligature components) and `mkmk` attachments with one mark class per
mark,
whose anchors are measured on the draft and corrected until HarfBuzz gives the observed offsets;
`mkmk` only for the stacked pairs whose second mark keeps one offset from the first. A glyph
that HarfBuzz gives advance 0 in the Office face for a code point alone, or whose Office advance
is 0, is a mark.
Everything outside the script `arab` stays the draft's. Last, every Arabic glyph drawn and every
anchor of the script `arab` move up by one amount for the face, the same for all of them, which
`arabic_dimensions.rise` measures from the Office face (the median of how far the middle of the
Office glyph's ink box sits above the draft's); no glyph is fitted alone and none is scaled.

Writes each FACE (a draft file) to OUT under its own file name, beside it
FACE.advances.tsv with each letter drawn from Noto's shaping and its Office advance over Noto's
(farthest from 1 first) and FACE.outlines.tsv with the rise of the face's Arabic on its first line and each glyph drawn from
Noto, what it was drawn from (Noto's glyph ids with their x and y), its lift, its move across and
its joining strokes, the input of `outline_check.py`, and prints
per face the counts of what was observed and built and, with `--check`, of the observed texts that
HarfBuzz shapes for the draft with the Office face's advances and offsets, by count only.

With `--why`, the check also counts, per kind, the first field in which the draft's shaping differs,
with up to three of the generated texts as code points.

With `--marks borrowed`, the marks stand on the letters, ligatures and other marks as they stand in
the borrowed face, ARABIC: the draft's `mark` and `mkmk` take the borrowed face's own attachments
of marks (its default language of `arab`, without its context lookups), with the borrowed face's
mark classes and lookup flags, and each anchor moved as the outline of the draft glyph drawn from
its glyph moves; nothing is measured, no rule moves a mark, and the check leaves the texts of
marks out. `--marks measured`, the default, places them as the Office face does, as above.

With `--moves FILE`, the step writes the moves of marks that its first round of moves finds, before
the rules that make them go into the face, to FILE, a pickle of {the draft's glyph names of a
letter or ligature and its marks: {index of a mark: (x, y)}}, for a study of their form.

ARABIC is the base of the Arabic outlines as REGULAR_FILE[,BOLD_FILE].

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B arabic_observed.py OUT ARABIC OFFICE [--check | --why] [--marks borrowed|measured] [--moves FILE] FACE...`
"""

import bisect
import collections
import contextlib
import hashlib
import inspect
import itertools
import multiprocessing
import os
import pickle
import sys
import tempfile
import time
import unicodedata

import uharfbuzz as hb
from fontTools import subset
from fontTools.otlLib import builder as otl
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_dimensions  # noqa: E402
import arabic_ranges  # noqa: E402
import arabic_forms  # noqa: E402
import arabic_layout  # noqa: E402
import own_vdmx  # noqa: E402

TATWEEL = arabic_forms.TATWEEL
FORMS = arabic_forms.FORMS
# The sides (left, right) on which a presentation form joins in every context.
FIXED_SIDES = {
    "isol": (False, False),
    "init": (True, False),
    "medi": (True, True),
    "fina": (False, True),
}
# A presentation form drawn from its decomposition stays empty when the base draws it wider than
# this many Office advances: its ink would reach over half its own advance into each neighbour.
WIDEST_DECOMPOSED = 2
# A character stays out of the step when the base's ink is more than this many times as wide as the
# Office glyph's ink: the step never scales its base, and such a drawing, such as a bismillah set
# on one line where the Office face stacks it, covers its neighbours. The widest of the open fonts'
# other Arabic glyphs is under three times as wide as the Office glyph's ink.
WIDEST_INK = 4
BASE, MARK = 1, 3
STROKE_OVERLAP = 40
# Font units by which the base's ink for an Office ligature or contextual alternate may be wider
# than the Office glyph's ink before the build draws the letters apart, or the letter's plain form
# (but for one of two glyphs that draw one shape, `split_shape`).
ROOM_LIMIT = 10


def kept_apart(components, tag, too_wide):
    """Whether the draft keeps the letters of an Office ligature apart, at the ligature's advance:
    a ligature of two letters whose base ink is wider than the Office ligature's room. A ligature
    that the script requires (`rlig`, such as lam with alef) stays one glyph, as the Office face
    draws it, and its ink reaches over its joining side as a wider letter's does."""
    return too_wide and len(components) == 2 and tag != "rlig"


def skips_marks(shape, sign, count, outputs, marks):
    """Whether the Office face (`shape`) still gives `count` digits after the number sign `sign`
    the glyphs of `outputs` ({digit: [the sign's glyphs, then each digit's]}) with a mark between
    the sign and the digits, as each Office face with these signs does: for each of `marks` before
    the first digit, and for the first mark before each other digit. The glyphs of the sign's
    and the mark's clusters are then the sign's glyphs of `outputs` and those that the mark takes
    after the sign alone."""
    if not marks:
        return False
    digits = list(outputs)
    for mark, digit in [(mark, digits[0]) for mark in marks] + [(marks[0], d) for d in digits[1:]]:
        mark_glyphs = collections.Counter(g[0] for g in shape([sign, mark]))
        mark_glyphs -= collections.Counter(g[0] for g in shape([sign]))
        glyphs = shape([sign, mark] + [digit] * count)[::-1]
        found = [[g[0] for g in glyphs if g[1] == at + 1] for at in range(1, count + 1)]
        first = collections.Counter(g[0] for g in glyphs if g[1] < 2)
        if found != outputs[digit][1:] or first != mark_glyphs + collections.Counter(
            outputs[digit][0]
        ):
            return False
    return True


def marks_anywhere(seen):
    """The ligatures that the Office face draws with one other glyph whatever marks stand between
    their letters, as Arial's lam, lam and heh: {components: that glyph}. Their variants with
    marks (`seen.variants`) give that glyph after each component where marks were seen, and the
    marks after each other component keep the letters apart only because the letters before or
    after them join as a ligature of their own (`seen.apart_places`), which comes first; with
    marks also at another place, those letters take the glyph too (`seen.apart_glyphs`). The
    draft joins them by a ligature that skips marks, after its plain ligatures."""
    glyphs, places = collections.defaultdict(set), collections.defaultdict(set)
    for (components, at, _), found in seen.variants.items():
        glyphs[components].add(found.most_common(1)[0][0])
        places[components].add(at)
    plain = {
        components
        for components, (glyph, _) in seen.ligatures.items()
        if not isinstance(glyph, tuple)
    }
    anywhere = {}
    for components, found in glyphs.items():
        apart = {at for joined, at in seen.apart_places if joined == components}
        if (
            len(found) != 1
            or components in seen.skipping
            or isinstance(seen.ligatures[components][0], tuple)
            or apart & places[components]
            or apart | places[components] != set(range(1, len(components)))
            or any(
                components[at:] not in plain and components[:at] not in plain
                or seen.apart_glyphs.get((components, at)) != found
                for at in apart
            )
        ):
            continue
        anywhere[components] = next(iter(found))
    return anywhere


def split_shape(shaper, plain_form, text, at):
    """Whether the base draws the letter at `at` of `text` and a letter beside it both with other
    glyphs than their plain forms (`plain_form(text, index)`), as Noto Sans Arabic draws lam with
    alef: one shape split into two glyphs, which the plain form of either would break apart."""

    def other(index):
        shaped, plain = shaper.cluster(text, index, index), plain_form(text, index)
        return bool(shaped and plain) and [g[0] for g in shaped[0]] != [g[0] for g in plain[0]]

    letters = [index for index, code in enumerate(text) if unicodedata.category(chr(code)) != "Mn"]
    place = letters.index(at)
    beside = letters[max(place - 1, 0) : place] + letters[place + 1 : place + 2]
    return other(at) and any(other(index) for index in beside)


def placement(advance, width, sides, ink, office_ink):
    """The move across of a borrowed drawing `width` wide (its advance in the draft's units) with
    `ink` (x min, y min, x max, y max in the draft's units, before the move) in an Office glyph
    `advance` wide with `office_ink`, and the side ("left", "right" or None) on which a joining
    stroke fills the advance, for the joining `sides` (left, right); see shaped_glyph."""
    left, right = sides
    difference = advance - width
    if left and right:
        return round(max(difference, 0)), None
    if ink is None or office_ink is None:
        return round(difference if right else 0 if left else difference / 2), None
    if right:
        move = round(office_ink[0] - ink[0])
        return move, "right" if move + width < advance else None
    if left:
        move = round(office_ink[2] - ink[2])
        return move, "left" if move > 0 else None
    return round((office_ink[0] + office_ink[2]) / 2 - (ink[0] + ink[2]) / 2), None


IGNORE_MARKS = 0x0008
# The first presentation form of Arabic; those that the Office face draws without advance are
# placed on letters as marks.
PRESENTATION_FORMS = 0xFB50
# Unicode's prepended concatenation marks of Arabic: signs that span the digits after them.
NUMBER_SIGNS = (*range(0x0600, 0x0606), 0x06DD, 0x0890, 0x0891, 0x08E2)
DIGIT_SETS = (range(0x0660, 0x066A), range(0x06F0, 0x06FA))
# The most digits after a number sign that the build observes.
MOST_DIGITS = 10
WITHOUT_LIGATURES = {tag: False for tag in ("liga", "rlig", "calt", "rclt", "clig", "dlig")}
WITHOUT_KERNING = {"kern": False}
# The ligature features alone, with the contextual alternates (calt, rclt) left on.
LIGATURES_ALONE = {tag: False for tag in ("liga", "rlig", "clig", "dlig")}
WITHOUT_ALTERNATES = {"calt": False, "rclt": False}
WITHOUT_SUBSTITUTIONS = {
    tag: False
    for tag in (
        "ccmp",
        "locl",
        "isol",
        "init",
        "medi",
        "fina",
        "rlig",
        "liga",
        "clig",
        "calt",
        "rclt",
        "dlig",
        "mset",
    )
}
LIGATURE_TAGS = ("rlig", "liga", "clig", "calt", "rclt")
CONTEXTS = [([], []), ([TATWEEL], []), ([], [TATWEEL]), ([TATWEEL], [TATWEEL])]
# The characters that an Arabic run takes in from the Latin blocks, the spaces and punctuation of
# Basic Latin and Latin-1, whose kerning beside Arabic letters and whose glyph, advance and place
# in an Arabic run the Office face sets; and the letter before them that makes a run Arabic.
COMMON = tuple(
    code
    for code in [*range(0x20, 0x7F), *range(0xA0, 0x100)]
    if unicodedata.category(chr(code))[0] in "ZP"
)
COMMON_LEAD = 0x0628
# The size of one subtable of the rules that move marks, well below the 64 KiB that its 16-bit
# offsets reach.
MOST_SUBTABLE_BYTES = 32768
# The faces that a worker process keeps open: the Office face and the drafts of one pass.
MOST_WORKER_FACES = 4
# The variable that names the folder of the build's caches, and the one that sets the number of
# worker processes (by default half the processors).
CACHE_VARIABLE = "COMPATIFONT_CACHE"
JOBS_VARIABLE = "COMPATIFONT_JOBS"


class Shaper:
    """HarfBuzz on one face, one cluster per character."""

    def __init__(self, path):
        self.font = hb.Font(hb.Face(open(path, "rb").read()))

    def __call__(self, text, features=None):
        buffer = hb.Buffer()
        buffer.add_codepoints(text)
        buffer.guess_segment_properties()
        buffer.cluster_level = hb.BufferClusterLevel.MONOTONE_CHARACTERS
        hb.shape(self.font, buffer, features or {})
        return [
            (i.codepoint, i.cluster, p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buffer.glyph_infos, buffer.glyph_positions)
        ]


# Each worker process's shaper of the face that its last task named.
WORKER_SHAPERS = {}


def worker_shaper(path):
    """This process's shaper of the face at `path`, made once."""
    shape = WORKER_SHAPERS.get(path)
    if shape is None:
        if len(WORKER_SHAPERS) >= MOST_WORKER_FACES:
            WORKER_SHAPERS.clear()
        shape = WORKER_SHAPERS[path] = Shaper(path)
    return shape


# Each worker process's context of the phase or pass that its last task named.
WORKER_CONTEXT = {}
# Each worker process's glyph order of the faces that its last tasks named.
WORKER_ORDERS = {}


def worker_context(context_path):
    """The context of a phase or pass, read once in this process from the file at `context_path`."""
    if context_path not in WORKER_CONTEXT:
        WORKER_CONTEXT.clear()
        with open(context_path, "rb") as file:
            WORKER_CONTEXT[context_path] = pickle.load(file)
    return WORKER_CONTEXT[context_path]


def worker_order(path):
    """This process's glyph order of the face at `path`, read once."""
    order = WORKER_ORDERS.get(path)
    if order is None:
        if len(WORKER_ORDERS) >= MOST_WORKER_FACES:
            WORKER_ORDERS.clear()
        order = WORKER_ORDERS[path] = TTFont(path, lazy=True).getGlyphOrder()
    return order


@contextlib.contextmanager
def context_file(context):
    """A file that holds `context` for the tasks of a phase or a pass, removed after."""
    with tempfile.TemporaryDirectory() as folder:
        context_path = os.path.join(folder, "context.pickle")
        with open(context_path, "wb") as file:
            pickle.dump(context, file, protocol=pickle.HIGHEST_PROTOCOL)
        yield context_path


class Counted:
    """A shaper that counts the texts that it shapes."""

    def __init__(self, shape):
        self.shape, self.count = shape, 0

    def __call__(self, text, features=None):
        self.count += 1
        return self.shape(text, features)


def observed_piece(task):
    """The results of a piece of seeds of one phase of observations (`PHASES`) of the face at
    `path`, in a worker process or in this one: for each seed, the arguments of each record that
    the phase makes, in order, and the count of shapings that they took. The phase's context is
    read once from the file that the task names."""
    path, phase, context_path, seeds = task
    shape, context = Counted(worker_shaper(path)), worker_context(context_path)
    expand = PHASES[phase][0]
    return [list(expand(shape, context, seed)) for seed in seeds], shape.count


def sets_by_index():
    """A table of sets by index (a factory that a cache can store, unlike a lambda)."""
    return collections.defaultdict(set)


def trailing_text(before, codes, between, trailing, after):
    """The text of a ligature `codes` between `before` and `after` with the marks `trailing`
    after its last component and the marks `between[1]` after its component `between[0] - 1` or
    none, and where the ligature starts, its trailing marks start and they end."""
    at, marks = between or (len(codes), [])
    start = len(before)
    first = start + len(codes) + len(marks)
    end = first + len(trailing)
    return (
        before + list(codes[:at]) + marks + list(codes[at:]) + trailing + after,
        start,
        first,
        end,
    )


def office_glyph(key):
    """The Office glyph whose advance and ink a draft glyph keyed `key` takes: the glyph itself,
    or the first glyph, the one with the advance, of a ligature drawn with separate dots."""
    return key[0] if isinstance(key, tuple) else key


def by_cluster(glyphs):
    found = collections.defaultdict(list)
    for glyph in glyphs:
        found[glyph[1]].append(glyph)
    return found


def mark_order(marks):
    """`marks` in the order that HarfBuzz's normalization gives them, by combining class."""
    return sorted(marks, key=lambda code: unicodedata.combining(chr(code)))


def tag_of(shape, text, start, end):
    """The feature whose ligature joins the characters `start` to `end` of `text`."""
    for tag in LIGATURE_TAGS:
        clusters = by_cluster(shape(text, {tag: False}))
        if any(c in clusters for c in range(start + 1, end)):
            return tag
    return "rlig"


def kerning_change(kerned, plain):
    """What kerning adds to a glyph's advance, x offset and y offset: its shaping with kerning
    (`kerned`) less its shaping without (`plain`)."""
    return tuple(k - p for k, p in zip(kerned[2:], plain[2:], strict=True))


def pair_value(change):
    """The value of one glyph of a kerning pair from its change of advance, x offset and y offset
    (`kerning_change`), with a y offset only where it moves the glyph up or down."""
    advance, x, y = change
    return otl.buildValue({"XAdvance": advance, "XPlacement": x} | ({"YPlacement": y} if y else {}))


def look_letters(shape, text):
    """What `text` shows of ligatures or kerning: ("ligatures", [(start, end, components, glyph,
    tag)]) for the characters that the shaper joins into one glyph, or into one glyph with an
    advance and others without, a ligature that the face draws with separate dots (its glyphs,
    that one first, as `glyph`), else ("kerning", [((first, second), change)]) for the
    neighbours whose advances or offsets kerning changes, `change` the first glyph's and then the
    second's advance, x offset and y offset (`kerning_change`); None when the kerned shaping has
    another count of glyphs. Kerning is seen with the contextual alternates and the ligature
    features on, so that its pairs name the glyphs that they give, and with it the alternates, the
    glyphs that those features give one for one, as Segoe UI's two glyphs of lam with alef:
    [((glyph before, glyph, glyph after), alternate, cluster)], the glyph before as the alternates
    leave it, the others as they find them, None for the glyph before the text's first glyph and
    after its last; and the contexts (glyph before,
    glyph, glyph after) in the text's middle in which the alternates keep the glyph. Each glyph's
    change counts once, for the pair in which it comes first in the text's order, and the last
    glyph's for the pair in which it comes second, so that a glyph that kerning moves for its next
    neighbour is not taken as kerned after its last one."""
    full = shape(text)
    plain = shape(text, WITHOUT_LIGATURES | WITHOUT_KERNING)
    full_clusters, plain_clusters = by_cluster(full), by_cluster(plain)
    if set(full_clusters) != set(plain_clusters):
        found = []
        starts = sorted(full_clusters)
        for index, start in enumerate(starts):
            end = starts[index + 1] if index + 1 < len(starts) else len(text)
            cluster = full_clusters[start]
            bodies = [g for g in cluster if g[2]]
            if end - start > 1 and (len(cluster) == 1 or len(bodies) == 1):
                components = tuple(
                    g[0] for c in range(start, end) for g in plain_clusters.get(c, [])
                )
                glyph = (
                    cluster[0][0]
                    if len(cluster) == 1
                    else (bodies[0][0], *(g[0] for g in cluster if g is not bodies[0]))
                )
                if len(components) == end - start:
                    found.append((start, end, components, glyph, tag_of(shape, text, start, end)))
        return "ligatures", found
    return look_shaped(full, shape(text, WITHOUT_KERNING), plain)


def look_edges(shape, text):
    """`look_joined` for a text grown from a pair of letters with an alternate at an edge, with
    the ligatures on, so that the kerning and the contexts name the glyphs that they give. Where
    the face joins letters of the text into one glyph, such as lam with alef before the pair, the
    alternates are what the contextual alternates change; else they are what every ligature
    feature changes, as `look_letters` sees the text."""
    found = look_letters(shape, text)
    if found is None:
        return None
    if found[0] == "ligatures":
        return look_joined(shape, text, {})
    return look_joined(shape, text, {}, WITHOUT_LIGATURES)


def look_joined(shape, text, off, plain_off=WITHOUT_ALTERNATES):
    """The kerning, the alternates and the contexts that keep a glyph of `text`, as
    `look_letters` gives them, shaped with the features `off` off and the others on; the
    alternates are the glyphs that the features `plain_off` change. A face can
    put a pair's kerning on the pair's second glyph, as Calibri does for the alternate of yeh
    barree after dal with a ring, and then the glyph's change stays in the text cut before its
    next glyph: a letter's change goes to its pair with the next glyph only by as much as that
    cut takes away. A common character keeps its whole change, which holds its own place in an
    Arabic run (`look_common`), and so does a letter whose glyph the cut changes or whose next
    glyph is of the same character, as in a ligature drawn with separate dots."""
    kerned, plain = shape(text, off), shape(text, off | WITHOUT_KERNING)

    def own(left, right):
        at = plain[left][1]
        change = kerning_change(kerned[left], plain[left])
        if text[at] in COMMON or plain[right][1] <= at:
            return change
        cut = text[: plain[right][1]]
        cut_kerned = [g for g in shape(cut, off) if g[1] == at]
        cut_plain = [g for g in shape(cut, off | WITHOUT_KERNING) if g[1] == at]
        if [g[0] for g in cut_kerned] != [plain[left][0]] or [g[0] for g in cut_plain] != [
            plain[left][0]
        ]:
            return change
        return tuple(
            value - (k - p)
            for value, k, p in zip(change, cut_kerned[0][2:], cut_plain[0][2:], strict=True)
        )

    unaltered = shape(text, off | plain_off | WITHOUT_KERNING)
    return look_shaped(kerned, plain, unaltered, own)


def look_shaped(kerned, plain, unaltered, own=None):
    """The kerning, the alternates and the contexts that keep a glyph of one text, as
    `look_letters` gives them, from its shapings with kerning (`kerned`), without kerning
    (`plain`) and without kerning and alternates (`unaltered`); None when they differ in their
    count of glyphs. `own(left, right)`, when given, is the change of the glyph at `left` that
    belongs to its pair with the glyph at `right`, for a glyph that kerning moves."""
    if len(kerned) != len(plain) or len(unaltered) != len(plain):
        return None
    order = sorted(range(len(plain)), key=lambda i: plain[i][1])
    before = sorted(range(len(unaltered)), key=lambda i: unaltered[i][1])
    contexts, kept = [], []
    if [plain[i][1] for i in order] == [unaltered[i][1] for i in before]:
        for at in range(len(order)):
            glyph, alternate = unaltered[before[at]][0], plain[order[at]][0]
            key = (
                plain[order[at - 1]][0] if at else None,
                glyph,
                unaltered[before[at + 1]][0] if at + 1 < len(order) else None,
            )
            if alternate != glyph:
                contexts.append((key, alternate, plain[order[at]][1]))
            elif None not in key:
                kept.append(key)
    changes = []
    for index, (left, right) in enumerate(itertools.pairwise(order)):
        a, b = plain[left], plain[right]
        ka, kb = kerned[left], kerned[right]
        last = index == len(order) - 2
        first = kerning_change(ka, a)
        if own is not None and any(first):
            first = own(left, right)
        change = (*first, *(kerning_change(kb, b) if last else (0, 0, 0)))
        if any(change):
            changes.append(((a[0], b[0]), change))
    return "kerning", (changes, contexts, kept)


def look_ligature_marks(shape, text, start, end):
    """What the marks inside a ligature's characters `start` to `end` of `text` show: ("apart",)
    when the letters stay apart, ("with marks", glyph, components, tag) for a ligature that takes
    them in, ("otherwise",) when the ligature does not come first, else ("skipping", glyph,
    marks) for a ligature that skips them, with the marks' glyphs."""
    span = [glyph for glyph in shape(text)[::-1] if start <= glyph[1] < end]
    letters = [glyph for glyph in span if glyph[2] != 0]
    if len(letters) != 1:
        return ("apart",)
    if len(span) == 1:
        plain = tuple(
            glyph[0]
            for glyph in shape(text, WITHOUT_LIGATURES | WITHOUT_KERNING)[::-1]
            if start <= glyph[1] < end
        )
        return "with marks", span[0][0], plain, tag_of(shape, text, start, end)
    if span[0] != letters[0]:
        return ("otherwise",)
    return "skipping", letters[0][0], span[1:]


def look_marks(shape, before, code, marks, after):
    """The marks `marks` on the letter `code` between `before` and `after`: (text, the letter's
    glyph, the marks' glyphs, their nominal glyphs, marks), or None when the shaper merged the
    letter with a mark or drew no mark."""
    text = before + [code] + marks + after
    found = base_and_marks(shape(text), len(before), len(marks))
    nominal = base_and_marks(shape(text, WITHOUT_SUBSTITUTIONS), len(before), len(marks))
    if found is None or nominal is None:
        return None
    return text, found[0], found[1], tuple(glyph[0] for glyph in nominal[1]), marks


def look_trailing(shape, before, codes, between, trailing, after):
    """The marks `trailing` after a ligature's last component, with the marks `between[1]` after
    its component `between[0] - 1` or none: (text, start, end, first, the ligature's glyph, the
    trailing marks' glyphs), or None when the shaper gives no ligature glyph with them."""
    text, start, first, end = trailing_text(before, codes, between, trailing, after)
    span = [glyph for glyph in shape(text)[::-1] if start <= glyph[1] < end]
    letters = [glyph for glyph in span if glyph[2] != 0]
    placed = [glyph for glyph in span if glyph[2] == 0 and glyph[1] >= first]
    if len(letters) != 1 or span[0] != letters[0] or not placed:
        return None
    return text, start, end, first, letters[0][0], placed


def look_apart(shape, before, codes, after, at, marks, between):
    """The marks `marks` after a ligature's component `at - 1`, where marks alone keep its letters
    apart, with the marks `between[1]` after its component `between[0] - 1`: (text, start, end,
    how many of the ligature's marks come before them, how many they are, the glyph of the
    letters, their glyphs), or None when the shaper does not draw the letters as one glyph with
    every mark on it. The marks inside a ligature take its cluster, so they are told apart by
    their order, which is the text's."""
    later, inside = between
    start = len(before)
    places = sorted([(at, marks), (later, inside)], key=lambda place: place[0])
    text, done = list(before), 0
    for place, placed_marks in places:
        text += list(codes[done:place]) + placed_marks
        done = place
    text += list(codes[done:]) + after
    end = start + len(codes) + len(marks) + len(inside)
    span = [glyph for glyph in shape(text)[::-1] if start <= glyph[1] < end]
    letters = [glyph for glyph in span if glyph[2] != 0]
    if len(letters) != 1 or span[0] != letters[0] or len(span) != 1 + len(marks) + len(inside):
        return None
    skip = len(inside) if later < at else 0
    return text, start, end, skip, len(marks), letters[0][0], span[1 + skip : 1 + skip + len(marks)]


def look_common(shape, codes):
    """Each of `codes` in an Arabic run, after an Arabic letter and a space, as the Office face
    shapes it: {code: (glyph, (advance, x offset, y offset) that kerning adds))}, for the codes that
    do not mirror (a mirrored character takes its twin's glyph in a right-to-left run)."""
    found = {}
    for code in codes:
        if unicodedata.mirrored(chr(code)):
            continue
        text = [COMMON_LEAD, 0x20, code]
        kerned = [g for g in shape(text) if g[1] == 2]
        plain = [g for g in shape(text, WITHOUT_KERNING) if g[1] == 2]
        if len(kerned) == 1 and len(plain) == 1:
            k, p = kerned[0], plain[0]
            found[code] = (k[0], (k[2] - p[2], k[3] - p[3], k[4] - p[4]))
    return found


def letters_seen(shape, _, sequence):
    """Each context's text of `sequence` and what `look_letters` sees in it, and for a text in
    which the face joins letters into a ligature also its kerning and alternates with the
    ligature on (`look_joined`), so that the ligature's kerning against its neighbours is seen."""
    for before, after in CONTEXTS:
        text = before + list(sequence) + after
        found = look_letters(shape, text)
        if found is None:
            continue
        yield text, found
        if found[0] == "ligatures":
            joined = look_joined(shape, text, {})
            if joined is not None:
                yield text, joined


def edges_seen(shape, _, sequence):
    for before, after in CONTEXTS:
        text = before + list(sequence) + after
        found = look_edges(shape, text)
        if found is not None:
            yield text, found


def ligature_marks_seen(shape, insides, seed):
    components, before, codes, after, at = seed
    start = len(before)
    for inside in insides:
        end = start + len(codes) + len(inside)
        text = before + list(codes[:at]) + inside + list(codes[at:]) + after
        found = look_ligature_marks(shape, text, start, end)
        yield components, text, start, end, at, tuple(inside), found


def apart_seen(shape, _, seed):
    """`look_apart` for a mark at a place that keeps a ligature's letters apart, but for a mark
    that composes with the letter before it, as hamza above with alef: the text then holds
    another letter, in the Office face and the draft alike."""
    components, before, codes, after, at, mark, between = seed
    if len(unicodedata.normalize("NFC", chr(codes[at - 1]) + chr(mark))) > 1:
        yield components, at, look_apart(shape, before, codes, after, at, [mark], between)


def marks_seen(shape, marks, code):
    for before, after in CONTEXTS:
        for mark in marks:
            found = look_marks(shape, before, code, [mark], after)
            if found is not None:
                yield (found,)


def pairs_seen(shape, marks, code):
    for first in marks:
        for second in marks:
            found = look_marks(shape, [], code, [first, second], [])
            if found is not None:
                yield (found,)


def joined_triples(mark_sequences, pair_codes, marks):
    """The texts of three marks in which a pair of marks that the Office face draws as one glyph
    (a key of `mark_sequences` with one glyph, its characters in `pair_codes`) has each mark of
    `marks` after it and before it, sorted."""
    triples = set()
    for nominals, results in mark_sequences.items():
        if len(nominals) != 2 or len(results.most_common(1)[0][0]) != 1:
            continue
        for pair in pair_codes.get(nominals, ()):
            for mark in marks:
                triples.add((*pair, mark))
                triples.add((mark, *pair))
    return sorted(triples)


def joined_stacks_seen(shape, triples, code):
    for marks in triples:
        found = look_marks(shape, [], code, list(marks), [])
        if found is not None:
            yield (found,)


def context_pairs_seen(shape, pairs, seed):
    before, code, after = seed
    for first, second in pairs:
        found = look_marks(shape, before, code, [first, second], after)
        if found is not None:
            yield (found,)


def trailing_seen(shape, _, seed):
    before, codes, after, mark, between = seed
    calls = [(before, codes, None, [mark], after)]
    calls += [(before, codes, (at, list(inside)), [mark], after) for at, inside in between]
    for call in calls:
        found = look_trailing(shape, *call)
        if found is not None:
            yield (found,)


# The phases of observations: how a worker expands a seed into the arguments of its records, the
# name of the method of `Observations` that records them, and the seeds of one task.
PHASES = {
    "letters": (letters_seen, "record_letters", 500),
    "edges": (edges_seen, "record_edges", 500),
    "ligature marks": (ligature_marks_seen, "record_ligature_marks", 8),
    "marks": (marks_seen, "record_marks", 4),
    "pairs": (pairs_seen, "record_marks", 1),
    "joined stacks": (joined_stacks_seen, "record_stacks", 1),
    "context pairs": (context_pairs_seen, "record_marks", 1),
    "trailing": (trailing_seen, "record_trailing", 64),
    "apart": (apart_seen, "record_apart", 64),
}
# The tasks that wait for their results at most, so that results do not pile up.
AHEAD = 64


class Observations:
    def __init__(self, office_path, codes, nominal, pool=None):
        shape = Shaper(office_path)
        self.letters = [code for code in codes if unicodedata.category(chr(code)) != "Mn"]
        self.marks = [code for code in codes if unicodedata.category(chr(code)) == "Mn"]
        self.ligatures = {}
        self.ligature_texts = {}
        self.ligature_codes = {}
        self.with_marks = set()
        self.skipping = set()
        self.not_skipping = set()
        self.ligature_mark_cases = []
        self.ligature_mark_texts = []
        self.variant_insides = {}
        self.apart_places = set()
        self.apart_glyphs = {}
        self.ligatures_otherwise = 0
        self.variants = collections.defaultdict(collections.Counter)
        self.variant_marks = collections.defaultdict(sets_by_index)
        self.kerning = {}
        self.kerning_texts = []
        self.alternates = {}
        self.alternate_texts = {}
        self.alternate_codes = set()
        self.edge_codes = set()
        self.kept_contexts = set()
        self.nominal = nominal
        self.mark_sequences = {}
        self.mark_offsets = collections.defaultdict(collections.Counter)
        self.stack_cases = collections.defaultdict(list)
        self.stacked = {}
        self.stacked_by_letter = 0
        self.mark_texts = []
        self.pair_codes = collections.defaultdict(set)
        self.in_pairs = collections.defaultdict(collections.Counter)
        # The shapings and the records of each phase, for the counts that the step prints.
        self.shapings = collections.Counter()
        self.records = collections.Counter()
        cmap = set(codes)
        basic = [code for code in range(0x0621, 0x064B) if code in cmap]
        joining = [code for code in self.letters if code < 0xFB50]
        office_cmap = TTFont(office_path, lazy=True).getBestCmap()
        common = [code for code in COMMON if code in office_cmap]
        self.common = look_common(shape, common)
        sequences = [(a, b) for a in joining for b in joining]
        sequences += [pair for a in joining for n in common for pair in ((a, n), (n, a))]
        # A presentation form is a form of its own, which a face can kern against its neighbours
        # as it kerns the letters: each stands beside each letter, common character and
        # presentation form.
        presentation = [code for code in self.letters if code >= PRESENTATION_FORMS]
        sequences += [
            pair for a in presentation for b in (*joining, *common) for pair in ((a, b), (b, a))
        ]
        sequences += [(a, b) for a in presentation for b in presentation]
        sequences += [
            triple for a in basic for b in basic for triple in ((a, b, 0x20), (0x20, a, b))
        ]
        sequences += [(a, b, c) for a in basic for b in basic for c in basic]
        for code in codes:
            decomposition = [ord(c) for c in unicodedata.normalize("NFKC", chr(code))]
            if len(decomposition) > 1 and all(c in cmap for c in decomposition):
                sequences.append(tuple(decomposition))
        tried = set()
        observe = lambda phase, context, seeds: self.observe(
            office_path, pool, phase, context, seeds
        )  # noqa: E731
        while sequences:
            found = set(self.ligature_codes)
            tried.update(sequences)
            observe("letters", None, sequences)
            # Longer texts grow from the ligatures drawn as one glyph; one drawn with separate
            # dots joins two letters, and the triples of the basic letters hold their neighbours.
            new = {
                codes
                for key, (_, codes, _) in self.ligature_codes.items()
                if key not in found and not isinstance(self.ligatures[key][0], tuple)
            }
            sequences = sorted(
                {
                    grown
                    for codes in new
                    for letter in joining
                    for grown in [(letter, *codes), (*codes, letter)]
                    + [codes[:i] + (letter,) + codes[i + 1 :] for i in range(len(codes))]
                    if grown not in tried
                }
            )
        # An alternate is the glyph before of the next letter's context, which a text of three
        # letters does not show: each such text of the basic letters whose letters take an
        # alternate grows by one basic letter after it, once.
        basic_set = set(basic)
        grown = sorted(
            {
                (*codes, letter)
                for codes in self.alternate_codes
                if len(codes) == 3 and basic_set.issuperset(codes)
                for letter in basic
            }
            - tried
        )
        observe("letters", None, grown)
        del self.alternate_codes
        # An alternate at the start or the end of a pair of letters is the one that the face takes
        # where no letter stands before or after it, as at the start or the end of a run, and a
        # rule without that neighbour applies it (`alternate_lookup`). Each such pair grows, once,
        # by each neighbour that leaves the form of its letter at that edge, before its start or
        # after its end: the contexts in which the face takes another alternate or keeps the glyph
        # get rules of their own, and the kerning beside the alternate is seen.

        def form_glyphs(text, at):
            return [glyph[0] for glyph in shape(text) if glyph[1] == at]

        joins_left = {c for c in joining if form_glyphs([c], 0) != form_glyphs([c, TATWEEL], 0)}
        joins_right = {c for c in joining if form_glyphs([c], 0) != form_glyphs([TATWEEL, c], 1)}
        # Beside a pair stand the letters, the common characters, which join no letter, and the
        # ligatures of letters drawn as one glyph, such as lam with alef, which join on each side
        # as their letter at that side does.
        letter_set = set(joining)
        neighbours = sorted(
            {(letter,) for letter in joining}
            | {(code,) for code in self.common}
            | {
                codes
                for components, (_, codes, _) in self.ligature_codes.items()
                if not isinstance(self.ligatures[components][0], tuple)
                and letter_set.issuperset(codes)
            }
        )
        edges = {
            (*before, *codes)
            for codes, side in self.edge_codes
            if side == "start"
            for before in neighbours
            if before[-1] not in joins_left or codes[0] not in joins_right
        } | {
            (*codes, *after)
            for codes, side in self.edge_codes
            if side == "end"
            for after in neighbours
            if codes[-1] not in joins_left or after[0] not in joins_right
        }
        observe("edges", None, sorted(edges - tried))
        del self.edge_codes
        # Only the contexts that keep a glyph where a rule without a neighbour would reach stay.
        starts = {key[1:] for key in self.alternates if key[0] is None and key[2] is not None}
        ends = {key[:2] for key in self.alternates if key[2] is None and key[0] is not None}
        self.kept_contexts = {
            key for key in self.kept_contexts if key[1:] in starts or key[:2] in ends
        }
        presentation_marks = [
            code
            for code in self.letters
            if code >= PRESENTATION_FORMS and all(glyph[2] == 0 for glyph in shape([code]))
        ]
        observe("marks", self.marks + presentation_marks, self.letters)
        observe("pairs", self.marks, basic)
        triples = joined_triples(self.mark_sequences, self.pair_codes, self.marks)
        observe("joined stacks", triples, basic)
        pairs = {
            pair
            for glyphs, codes in self.pair_codes.items()
            if glyphs in self.mark_sequences
            or (len(glyphs) == 2 and self.stack_kind(glyphs) == "by letter")
            for pair in codes
        }
        observe("context pairs", sorted(pairs), self.base_forms(shape, basic))
        # The marks inside a ligature: each mark alone, and the pairs of marks that a letter
        # does not take as it takes each of them alone; any other pair stands on a component
        # as its marks stand alone or stacked.
        # A ligature drawn with separate dots takes each mark alone: the pairs inside the many
        # pairs of letters that such ligatures join would take most of the step's time.
        singles = [[mark] for mark in self.marks]
        insides = singles + [list(pair) for pair in sorted(pairs)]
        for dotted, inside in ((False, insides), (True, singles)):
            observe(
                "ligature marks",
                inside,
                [
                    (components, before, codes, after, at)
                    for components, (before, codes, after) in self.ligature_codes.items()
                    if isinstance(self.ligatures[components][0], tuple) == dotted
                    for at in range(1, len(codes))
                ],
            )
        # Marks at a place that keeps a ligature's letters apart, with marks where its one
        # variant stands: whether the letters then take the variant (`marks_anywhere`).
        variant_glyphs, first_inside = collections.defaultdict(set), {}
        for (components, _, _), found in self.variants.items():
            variant_glyphs[components].add(found.most_common(1)[0][0])
        for (components, at), by_glyph in sorted(self.variant_insides.items()):
            first_inside.setdefault(components, (at, list(next(iter(by_glyph.values())))))
        observe(
            "apart",
            None,
            [
                (components, *self.ligature_codes[components], at, mark, first_inside[components])
                for components, at in sorted(self.apart_places)
                if len(variant_glyphs[components]) == 1 and components in first_inside
                for mark in self.marks
            ],
        )
        # A mark after a ligature's last component takes its place on the ligature's glyph, so
        # it is tried after the ligature alone and after one inside for each other glyph that
        # marks inside give the ligature at each of its places, not after every inside.
        between = collections.defaultdict(list)
        for (components, at), by_glyph in self.variant_insides.items():
            between[components] += [(at, inside) for inside in by_glyph.values()]
        observe(
            "trailing",
            None,
            [
                (before, codes, after, mark, between.get(components, []))
                for components, (before, codes, after) in self.ligature_codes.items()
                for mark in self.marks
            ],
        )
        del self.variant_insides
        self.settle_stacks()
        # The cases that settle the stacks and the offsets on ligatures are not read again.
        del self.stack_cases, self.ligature_mark_cases
        self.number_signs_of(shape, cmap)

    def number_signs_of(self, shape, cmap):
        """Each number sign with each set of Arabic digits after it, for each count of digits whose
        last digit the sign still changes: the sign's glyph and, per digit in the logical order,
        each digit's glyphs, with the place (advance, x and y offset) of every glyph in order,
        which must be the same for every digit of the set, and whether the digits take those
        glyphs with a mark after the sign too (`skips_marks`). The kerning observed on such texts
        is dropped, as these rules place its glyphs."""
        self.number_signs = []
        self.number_sign_texts = []
        self.number_signs_by_digit = 0
        changed = set()
        for sign in [code for code in NUMBER_SIGNS if code in cmap]:
            for digits in DIGIT_SETS:
                digits = [digit for digit in digits if digit in cmap]
                if not digits:
                    continue
                for count in range(1, MOST_DIGITS + 1):
                    outputs, places = {}, set()
                    for digit in digits:
                        glyphs = shape([sign] + [digit] * count)[::-1]
                        alone = shape([digit] * count)[::-1]
                        last = (
                            [g[0] for g in glyphs if g[1] == count],
                            [g[2:] for g in glyphs if g[1] == count],
                        )
                        if last == (
                            [g[0] for g in alone if g[1] == count - 1],
                            [g[2:] for g in alone if g[1] == count - 1],
                        ):
                            break
                        outputs[digit] = [
                            [g[0] for g in glyphs if g[1] == at] for at in range(count + 1)
                        ]
                        places.add(tuple(g[2:] for g in glyphs))
                    else:
                        if len(places) > 1:
                            self.number_signs_by_digit += 1
                            break
                        skips = skips_marks(shape, sign, count, outputs, self.marks)
                        self.number_signs.append((sign, count, outputs, places.pop(), skips))
                        self.number_sign_texts += [[sign] + [digit] * count for digit in digits]
                        changed |= {
                            glyph for output in outputs.values() for at in output for glyph in at
                        } | {self.nominal[sign]}
                        continue
                    break
        self.kerning = {
            pair: change for pair, change in self.kerning.items() if not set(pair) & changed
        }
        self.kerning_texts = [
            text for text in self.kerning_texts if not set(text) & set(NUMBER_SIGNS)
        ]

    def observe(self, path, pool, phase, context, seeds):
        """Records the results of `phase` (`PHASES`) on the Office face at `path` for each of
        `seeds`, in their order: the worker processes of `pool` make, shape and look at the texts,
        a piece of seeds a task, and this process records what they give, or does it all itself
        without a pool. The phase's context goes to the workers once, in a file."""
        _, record_name, size = PHASES[phase]
        record_one = getattr(self, record_name)
        seeds = list(seeds)

        def record(piece):
            results, shapings = piece
            self.shapings[phase] += shapings
            for found in itertools.chain.from_iterable(results):
                self.records[phase] += 1
                record_one(*found)

        with context_file(context) as context_path:
            tasks = (
                (path, phase, context_path, seeds[at : at + size])
                for at in range(0, len(seeds), size)
            )
            if pool is None:
                for task in tasks:
                    record(observed_piece(task))
                return
            waiting = collections.deque()
            for task in itertools.chain(tasks, [None] * AHEAD):
                if task is not None:
                    waiting.append(pool.apply_async(observed_piece, (task,)))
                if waiting and (task is None or len(waiting) >= AHEAD):
                    record(waiting.popleft().get())

    def record_letters(self, text, found):
        kind, items = found
        if kind == "ligatures":
            for start, end, components, ligature, tag in items:
                if components not in self.ligatures:
                    self.ligatures[components] = (ligature, tag)
                    self.ligature_texts.setdefault(ligature, (text, start, end))
                    self.ligature_codes[components] = (
                        text[:start],
                        tuple(text[start:end]),
                        text[end:],
                    )
            return
        changes, contexts, kept = items
        if any(None not in key for key, _, _ in contexts):
            self.alternate_codes.add(tuple(code for code in text if code != TATWEEL))
        for pair, change in changes:
            self.kerning.setdefault(pair, change)
            self.kerning_texts.append(text)
        self.record_alternates(text, contexts, kept)

    def record_edges(self, text, found):
        """A text grown from a pair of letters with an alternate at its start or end: its
        alternates, the contexts that keep a glyph and its kerning (`look_edges`), whose text
        joins the texts of the check only for a pair that no text showed before."""
        _, (changes, contexts, kept) = found
        for pair, change in changes:
            if pair not in self.kerning:
                self.kerning[pair] = change
                self.kerning_texts.append(text)
        self.record_alternates(text, contexts, kept)

    def record_alternates(self, text, contexts, kept):
        """The alternates of `text` and the contexts that keep a glyph, and for a pair of letters
        with an alternate at its start or end, the pair and that edge."""
        letters = tuple(code for code in text if code != TATWEEL)
        for key, alternate, cluster in contexts:
            self.alternates.setdefault(key, alternate)
            self.alternate_texts.setdefault(alternate, (text, cluster))
            if len(letters) == 2:
                if key[0] is None:
                    self.edge_codes.add((letters, "start"))
                if key[2] is None:
                    self.edge_codes.add((letters, "end"))
        self.kept_contexts.update(kept)

    def record_ligature_marks(self, components, text, start, end, at, inside, found):
        """Records the marks after the ligature's component `at - 1`: a ligature that skips them
        (its glyph and the marks' offsets on the component), one whose components include them,
        or letters that stay apart."""
        if found[0] == "apart":
            self.not_skipping.add(components)
            self.apart_places.add((components, at))
            return
        if found[0] == "with marks":
            _, glyph, with_marks, tag = found
            if with_marks not in self.ligatures:
                self.ligatures[with_marks] = (glyph, tag)
                self.ligature_texts.setdefault(glyph, (text, start, end))
                self.with_marks.add(with_marks)
            return
        if found[0] == "otherwise":
            self.ligatures_otherwise += 1
            return
        _, glyph, marks = found
        plain = self.ligatures[components][0]
        if glyph == plain:
            self.skipping.add(components)
        else:
            key = (components, at, len(marks))
            self.variants[key][glyph] += 1
            self.variant_insides.setdefault((components, at), {}).setdefault(glyph, inside)
            for index, mark in enumerate(marks):
                self.variant_marks[key][index].add(mark[0])
            self.ligature_texts.setdefault(glyph, self.ligature_texts[plain])
        self.ligature_mark_cases.append((glyph, at - 1, marks))
        self.ligature_mark_texts.append((text, start, end, at - 1, start, 0, None))

    def record_apart(self, components, at, found):
        """Records the glyph that the Office face gives a ligature's letters with marks after its
        component `at - 1`, where marks alone keep them apart, and marks at a place of its
        variant (None for letters apart), and, for the variant's glyph, the offsets of the marks
        after that component on it."""
        glyph = found[5] if found else None
        self.apart_glyphs.setdefault((components, at), set()).add(glyph)
        variants = {
            counts.most_common(1)[0][0]
            for (joined, _, _), counts in self.variants.items()
            if joined == components
        }
        if glyph in variants:
            text, start, end, skip, count, _, placed = found
            self.ligature_mark_cases.append((glyph, at - 1, placed))
            self.ligature_mark_texts.append((text, start, end, at - 1, start, skip, count))

    def record_trailing(self, found):
        """Records the offsets of marks after a ligature's last component (-1) on its glyph."""
        text, start, end, first, glyph, placed = found
        self.ligature_mark_cases.append((glyph, -1, placed))
        self.ligature_mark_texts.append((text, start, end, -1, first, 0, None))

    def record_marks(self, found):
        """Records marks on a letter: each mark's glyph and offset in the buffer's order, the
        first on the letter and the second on the letter or on the first."""
        text, base, placed, nominals, marks = found
        self.mark_texts.append(text)
        glyphs = tuple(glyph[0] for glyph in placed)
        if glyphs != nominals:
            self.mark_sequences.setdefault(nominals, collections.Counter())[glyphs] += 1
        offsets = self.mark_offsets if len(marks) == 1 else self.in_pairs
        offsets[(base, placed[0][0])][placed[0][3:5]] += 1
        if len(marks) == 2:
            self.pair_codes[nominals].add(tuple(marks))
        for first, second in zip(placed, placed[1:]):
            self.stack_cases[(first[0], second[0])].append((base, first[3:5], second[3:5]))

    def record_stacks(self, found):
        """Records three marks on a letter of which the shaper drew two as one glyph: the text,
        and each two neighbouring glyphs as a stacked pair, as `record_marks` records two marks. A
        text in which no two marks gave one glyph adds nothing."""
        text, base, placed, _, marks = found
        if len(placed) == len(marks):
            return
        self.mark_texts.append(text)
        for first, second in zip(placed, placed[1:]):
            self.stack_cases[(first[0], second[0])].append((base, first[3:5], second[3:5]))

    def base_forms(self, shape, basic):
        """One letter in one context (before, letter, after) for each glyph that a letter of the
        face takes in a context, in the order of the letters and contexts, without the glyphs of
        the basic letters alone, whose pairs of marks the phase "pairs" tried: marks stand on a
        letter by its glyph, so a letter in a context that gives a glyph already tried adds
        nothing."""
        tried = {tuple(glyph[0] for glyph in shape([code])) for code in basic}
        found = []
        for code in self.letters:
            for before, after in CONTEXTS:
                glyphs = by_cluster(shape(before + [code] + after)).get(len(before), [])
                key = tuple(glyph[0] for glyph in glyphs)
                if key not in tried:
                    tried.add(key)
                    found.append((before, code, after))
        return found

    def stack_kind(self, pair):
        """How the second mark of a stacked pair stands: where it stands alone on the letter
        ("alone"), at one offset from the first ("stacked"), or by letter ("by letter")."""
        cases = self.stack_cases.get(pair, [])
        second = pair[1]
        alone = [self.mark_offsets.get((base, second)) for base, _, _ in cases]
        if all(
            counts and counts.most_common(1)[0][0] == offset
            for counts, (_, _, offset) in zip(alone, cases)
        ):
            return "alone"
        return (
            "stacked"
            if len({(b[0] - a[0], b[1] - a[1]) for _, a, b in cases}) == 1
            else "by letter"
        )

    def settle_stacks(self):
        """Each pair of stacked marks whose second mark does not stand where it stands alone on the
        letter: one offset from the first mark (`mkmk`), or, where that offset depends on the
        letter, the second mark's offset on each letter."""
        kinds = {pair: self.stack_kind(pair) for pair in self.stack_cases}
        for pair, cases in self.stack_cases.items():
            if kinds[pair] == "stacked":
                _, a, b = cases[0]
                self.stacked[pair] = (b[0] - a[0], b[1] - a[1])
            elif kinds[pair] == "by letter":
                self.stacked_by_letter += 1
                for base, _, offset in cases:
                    self.in_pairs[(base, pair[1])][offset] += 1
        for key, counts in self.in_pairs.items():
            if key not in self.mark_offsets:
                self.mark_offsets[key] = counts
        self.ligature_offsets = collections.defaultdict(collections.Counter)
        for ligature, component, placed in self.ligature_mark_cases:
            self.ligature_offsets[(ligature, component, placed[0][0])][placed[0][3:5]] += 1
            for first, second in zip(placed, placed[1:]):
                if (first[0], second[0]) not in self.stacked:
                    self.ligature_offsets[(ligature, component, second[0])][second[3:5]] += 1


def base_and_marks(glyphs, at, count):
    """The letter's glyph id and its marks' glyphs, in the buffer's order, of a right-to-left
    shaping whose letter is the character `at`, followed by `count` marks; None when the shaper
    merged the letter with a mark or drew no mark."""
    logical = glyphs[::-1]
    index = next((i for i, glyph in enumerate(logical) if glyph[1] >= at), None)
    if index is None or logical[index][1] != at or logical[index][2] == 0:
        return None
    placed = []
    for glyph in logical[index + 1 :]:
        if glyph[2] != 0 or glyph[1] > at + count:
            break
        placed.append(glyph)
    if not placed:
        return None
    return logical[index][0], placed


# The code whose results the cache of observations keeps.
OBSERVING = (
    Shaper,
    by_cluster,
    mark_order,
    base_and_marks,
    sets_by_index,
    trailing_text,
    worker_shaper,
    observed_piece,
    tag_of,
    look_letters,
    look_edges,
    look_joined,
    look_shaped,
    look_ligature_marks,
    look_marks,
    look_trailing,
    look_apart,
    look_common,
    letters_seen,
    edges_seen,
    ligature_marks_seen,
    marks_seen,
    pairs_seen,
    joined_triples,
    joined_stacks_seen,
    context_pairs_seen,
    trailing_seen,
    apart_seen,
    Observations,
)


def observation_key(office_path, codes, nominal):
    """The key of the observations of an Office face: the SHA-256 of the face's bytes, of the
    code points and nominal glyphs observed, of the code that observes and its values, and the
    versions of HarfBuzz and its binding."""
    digest = hashlib.sha256()
    with open(office_path, "rb") as file:
        digest.update(file.read())
    digest.update(repr((codes, sorted(nominal.items()))).encode())
    for part in OBSERVING:
        digest.update(inspect.getsource(part).encode())
    values = (
        sorted((phase, method) for phase, (_, method, _) in PHASES.items()),
        TATWEEL,
        FORMS,
        CONTEXTS,
        COMMON,
        COMMON_LEAD,
        WITHOUT_LIGATURES,
        WITHOUT_KERNING,
        WITHOUT_ALTERNATES,
        LIGATURES_ALONE,
        WITHOUT_SUBSTITUTIONS,
        LIGATURE_TAGS,
        PRESENTATION_FORMS,
        NUMBER_SIGNS,
        DIGIT_SETS,
        MOST_DIGITS,
    )
    digest.update(repr(values).encode())
    digest.update(f"{hb.__version__} {hb.version_string()}".encode())
    return digest.hexdigest()


def observed(office_path, codes, nominal, pool=None):
    """The observations of the Office face at `office_path`: from the cache of the folder that
    COMPATIFONT_CACHE names when it keeps them, else made and, with that folder, kept there. The
    Office face does not change between drafts, so a later build reads them instead of shaping
    every text again; the cache holds what HarfBuzz gives the Office face and stays on the
    machine."""
    root = os.environ.get(CACHE_VARIABLE)
    if not root:
        return Observations(office_path, codes, nominal, pool)
    path = os.path.join(
        root, "arabic-observed", observation_key(office_path, codes, nominal) + ".pickle"
    )
    if os.path.isfile(path):
        with open(path, "rb") as file:
            return pickle.load(file)
    seen = Observations(office_path, codes, nominal, pool)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    waiting = f"{path}.{os.getpid()}"
    with open(waiting, "wb") as file:
        pickle.dump(seen, file, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(waiting, path)
    return seen


def arabic_codes(office_path, office):
    """The Arabic code points of the Office face `office` that the step draws: those that HarfBuzz
    shapes alone to a glyph of their own, not the characters that it hides by giving them the
    face's space glyph without advance (default ignorable ones, such as the Arabic letter mark)."""
    cmap = office.getBestCmap()
    shape = Shaper(office_path)
    hidden = [(office.getGlyphID(cmap[0x20]), 0)] if 0x20 in cmap else []
    return sorted(
        code
        for code in cmap
        if arabic_ranges.arabic(code)
        and [(glyph[0], glyph[2]) for glyph in shape([code])] != hidden
    )


def drawn_codes(office, noto, codes):
    """The code points of `codes` that the step draws from the base `noto`, and the count of
    each kind that it leaves out. A character whose Office glyph is also the glyph of a character
    outside the Arabic blocks keeps the draft's glyph, as the Office face shares it, such as Segoe
    UI's ornate parentheses, which are its parentheses and take their kerning. A character whose
    base glyph's ink is more than `WIDEST_INK` times as wide as the Office glyph's stays out too."""
    office_cmap, noto_cmap = office.getBestCmap(), noto.getBestCmap()
    elsewhere = {glyph for code, glyph in office_cmap.items() if not arabic_ranges.arabic(code)}
    scale = office["head"].unitsPerEm / noto["head"].unitsPerEm
    kept, left_out = [], collections.Counter()
    for code in codes:
        if office_cmap[code] in elsewhere:
            left_out["characters that keep the glyph of a character outside Arabic"] += 1
            continue
        office_ink = arabic_layout.office_box(office, office_cmap[code])
        ink = (
            arabic_layout.bounds(
                arabic_layout.outline(noto, [(noto.getGlyphID(noto_cmap[code]), 0, 0)])
            )
            if code in noto_cmap
            else None
        )
        if (
            office_ink
            and ink
            and (ink[2] - ink[0]) * scale > WIDEST_INK * (office_ink[2] - office_ink[0])
        ):
            left_out["characters left out because the base draws them too wide"] += 1
            continue
        kept.append(code)
    return kept, left_out


def build(path, noto_path, office_path, pool=None, moves_path=None, borrowed=False):
    font = TTFont(path)
    office = TTFont(office_path)
    office_order = office.getGlyphOrder()
    office_cmap = office.getBestCmap()
    noto = TTFont(noto_path)
    codes, left_out = drawn_codes(office, noto, arabic_codes(office_path, office))
    started = time.monotonic()
    seen = observed(
        office_path, codes, {code: office.getGlyphID(office_cmap[code]) for code in codes}, pool
    )
    print(
        f"{os.path.basename(path)}: observations in {time.monotonic() - started:.0f} s; shapings "
        f"by phase {dict(seen.shapings)}; records by phase {dict(seen.records)}; texts that each "
        f"pass on the draft shapes: {len(seen.mark_texts)} of marks on letters and "
        f"{len(seen.ligature_mark_texts)} of marks on ligatures",
        file=sys.stderr,
        flush=True,
    )
    noto_order = noto.getGlyphOrder()
    noto_shaper = arabic_forms.Shaper(noto_path)
    office_shaper = arabic_forms.Shaper(office_path)
    noto_classes = noto["GDEF"].table.GlyphClassDef.classDefs
    noto_cmap = noto.getBestCmap()
    scale = font["head"].unitsPerEm / noto["head"].unitsPerEm
    office_advances = office["hmtx"].metrics
    forms, _ = arabic_forms.forms_of(office_shaper, noto_shaper, codes)
    font.glyphOrder = list(font.getGlyphOrder())
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    name_of = {}
    lacking = set()
    alone = Shaper(office_path)
    mark_glyphs = {glyph[0] for code in codes for glyph in alone([code]) if glyph[2] == 0}

    def add(office_id, name, glyph, kind):
        """The draft's glyph for the Office glyph `office_id`: the first one drawn for it, or `glyph`
        under `name`. A glyph left empty because the base lacks the letter takes a later outline."""
        if office_id in name_of:
            have = name_of[office_id]
            if (
                glyph is not None
                and office_id in lacking
                and font["glyf"][have].numberOfContours == 0
            ):
                glyph.recalcBounds(font["glyf"])
                font["glyf"].glyphs[have] = glyph
                font["hmtx"].metrics[have] = (
                    font["hmtx"].metrics[have][0],
                    getattr(glyph, "xMin", 0),
                )
                lacking.discard(office_id)
            return have
        if glyph is None:
            glyph = TTGlyphPen(None).glyph()
        advance = office_advances[office_order[office_glyph(office_id)]][0]
        if advance == 0 or office_id in mark_glyphs:
            kind = MARK
        arabic_forms.add_glyph(font, name, glyph, advance, kind, classes)
        name_of[office_id] = name
        return name

    ratios, drawn_from = {}, {}
    tatweel_box = arabic_layout.bounds(
        arabic_layout.outline(noto, [(noto.getGlyphID(noto_cmap[TATWEEL]), 0, 0)])
    )
    stroke_low, stroke_high = round(tatweel_box[1] * scale), round(tatweel_box[3] * scale)
    noto_tatweel = noto.getGlyphID(noto_cmap[TATWEEL])
    joining = {}

    def joins(code, side):
        """Whether Noto joins the letter `code` on `side` ("left", to the next letter, or "right")."""
        if (code, side) not in joining:
            alone = noto_shaper.cluster([code], 0, 0)
            text, at = ([code, TATWEEL], 0) if side == "left" else ([TATWEEL, code], 1)
            beside = noto_shaper.cluster(text, at, at)
            joining[(code, side)] = bool(alone and beside) and [g[0] for g in alone[0]] != [
                g[0] for g in beside[0]
            ]
        return joining[(code, side)]

    def joins_of(text, start, end):
        """The sides (left, right) on which the letters `start` to `end` of `text` join."""
        letters = [c for c in text[start:end] if unicodedata.category(chr(c)) != "Mn"]
        if not letters:
            return False, False
        right = start > 0 and text[start - 1] == TATWEEL and joins(letters[0], "right")
        left = end < len(text) and text[end] == TATWEEL and joins(letters[-1], "left")
        return left, right

    def shaped_glyph(glyphs, noto_advance, office_id, sides, key=None):
        """Noto's glyphs never scaled but to the draft's units. A letter that joins on both sides
        has its left side at the left edge and, where Noto is narrower than the Office advance, a
        joining stroke there (where Noto is wider, it reaches over its right edge). A letter that
        joins on one side has the ink of its other, free side where the Office glyph has it, so
        that the space after a word or a letter that does not join is the Office face's, and the
        joining side takes the rest: a joining stroke to the edge where Noto is narrower, a reach
        over the edge where it is wider. A letter that does not join has its ink in the middle of
        the Office glyph's ink. Without ink on either side, the edges of the advances stand in
        their place. The tatweel alone is a joining stroke over the Office glyph's ink. A form
        that Noto draws with its .notdef glyph, because it lacks the letter, stays empty. `key`
        names the glyph in the build records when it is not the Office glyph's
        first one."""
        if any(glyph == 0 for glyph, _, _ in glyphs):
            if key is None:
                lacking.add(office_id)
            return None
        key = office_id if key is None else key
        office_ink = arabic_layout.office_box(office, office_order[office_glyph(office_id)])
        if [glyph for glyph, _, _ in glyphs] == [noto_tatweel] and office_ink:
            strokes = [(office_ink[0], office_ink[2], stroke_low, stroke_high)]
            ratios.setdefault(key, 1)
            drawn_from.setdefault(key, ([(0, 0, 0)], 0, 0, strokes))
            return arabic_layout.joined(RecordingPen(), 1, 0, 0, strokes)
        lift = arabic_forms.lift_of(noto, glyphs)
        advance = office_advances[office_order[office_glyph(office_id)]][0]
        recording = arabic_layout.outline(noto, glyphs)
        width = noto_advance * scale
        left, right = sides
        ink = arabic_layout.bounds(recording)
        move, strokes = placement(
            advance,
            width,
            sides,
            tuple(value * scale for value in ink) if ink else None,
            office_ink,
        )
        if left and right and move > 0:
            strokes = [(0, move + STROKE_OVERLAP, stroke_low, stroke_high)]
        elif strokes == "left":
            strokes = [(0, move + STROKE_OVERLAP, stroke_low, stroke_high)]
        elif strokes == "right":
            strokes = [(round(move + width) - STROKE_OVERLAP, advance, stroke_low, stroke_high)]
        else:
            strokes = []
        ratios.setdefault(key, advance / width if width else 1)
        drawn_from.setdefault(key, (glyphs, lift, move, strokes))
        return arabic_layout.joined(recording, scale, move, lift, strokes)

    substitutions = {form: {} for form in FORMS}
    cmap_names = {}
    # The draft's form glyphs by the Office glyph of each form without the contextual alternates,
    # which the alternates' contexts name: the draft draws a form as the Office face shapes it
    # beside a tatweel, alternates on.
    plain_names = collections.defaultdict(set)
    first_drawn, twins, too_wide, from_decomposition = (
        {},
        collections.defaultdict(list),
        set(),
        set(),
    )
    for code, of_code in forms.items():
        if "isol" not in of_code:
            continue
        names = {}
        fixed = arabic_forms.decomposed(code) if code not in noto_cmap else None
        for form, (office_id, _, glyphs, noto_advance) in of_code.items():
            before, after = FORMS[form]
            sides = (
                FIXED_SIDES[fixed[0]]
                if fixed
                else joins_of(before + [code] + after, len(before), len(before) + 1)
            )
            drawing = (tuple(glyph for glyph, _, _ in glyphs), sides)
            office_advance = office_advances[office_order[office_id]][0]
            if (
                fixed
                and office_advance
                and noto_advance * scale > WIDEST_DECOMPOSED * office_advance
            ):
                too_wide.add(code)
                names[form] = add(office_id, f"ar{code:04X}.{form}", None, BASE)
                continue
            if office_id not in name_of:
                first_drawn[office_id] = drawing
                glyph = shaped_glyph(glyphs, noto_advance, office_id, sides)
                if fixed and glyph is not None:
                    from_decomposition.add(code)
                names[form] = add(office_id, f"ar{code:04X}.{form}", glyph, BASE)
                continue
            first = name_of[office_id]
            twin = f"ar{code:04X}.{form}"
            glyph = (
                shaped_glyph(glyphs, noto_advance, office_id, sides, twin)
                if first_drawn.get(office_id, drawing) != drawing
                else None
            )
            if glyph is None:
                names[form] = first
                continue
            arabic_forms.add_glyph(
                font, twin, glyph, office_advances[office_order[office_id]][0], BASE, classes
            )
            twins[first].append(twin)
            names[form] = twin
        for form, name in names.items():
            before, after = FORMS[form]
            plain = [
                glyph[0]
                for glyph in alone(before + [code] + after, WITHOUT_ALTERNATES)
                if glyph[1] == len(before) and glyph[2]
            ]
            if len(plain) == 1:
                plain_names[plain[0]].add(name)
        _, _, glyphs, noto_advance = of_code["isol"]
        nominal_id = office.getGlyphID(office_cmap[code])
        nominal = add(
            nominal_id,
            f"ar{code:04X}",
            shaped_glyph(glyphs, noto_advance, nominal_id, (False, False)),
            BASE,
        )
        for form, name in names.items():
            if name != nominal:
                substitutions[form].setdefault(nominal, name)
        cmap_names[code] = nominal

    def every(name):
        """The glyph `name` and the glyphs of the other forms that share its Office glyph."""
        return [name, *twins.get(name, [])]

    def form_spellings(office_id):
        """The draft's glyphs for the letter glyph `office_id` of the Office face, which a
        ligature's components and an alternate's context name without the contextual
        alternates: its own and those of the forms that stand where it stands."""
        found = set(every(name_of[office_id])) if office_id in name_of else set()
        found.update(
            spelling for name in plain_names.get(office_id, ()) for spelling in every(name)
        )
        return sorted(found)

    for code in seen.marks:
        office_id = office.getGlyphID(office_cmap[code])
        glyph = None
        if code in noto_cmap:
            glyphs = [(noto.getGlyphID(noto_cmap[code]), 0, 0)]
            glyph, move = arabic_layout.centred(
                arabic_layout.outline(noto, glyphs),
                arabic_layout.office_box(office, office_order[office_id]),
                scale,
            )
            if glyph is not None:
                drawn_from.setdefault(office_id, (glyphs, 0, move, []))
        cmap_names[code] = add(office_id, f"ar{code:04X}.mark", glyph, MARK)

    def mark_glyph(codes_drawn, office_id):
        shaped = noto_shaper.cluster([TATWEEL, *codes_drawn], 0, len(codes_drawn))
        glyphs = (
            [g for g in shaped[0] if noto_classes.get(noto_order[g[0]]) == MARK] if shaped else []
        )
        if not glyphs:
            return None
        glyph, move = arabic_layout.centred(
            arabic_layout.outline(noto, glyphs),
            arabic_layout.office_box(office, office_order[office_id]),
            scale,
        )
        if glyph is not None:
            drawn_from.setdefault(office_id, (glyphs, 0, move, []))
        return glyph

    code_of = {office.getGlyphID(office_cmap[code]): code for code in seen.marks}
    unchanged_marks = {mark for _, mark in seen.mark_offsets}
    contextual_mark_alts = {}
    for nominals, results in seen.mark_sequences.items():
        if len(nominals) != 1 or nominals[0] not in unchanged_marks or nominals[0] not in name_of:
            continue
        glyphs = results.most_common(1)[0][0]
        if len(glyphs) == 1 and glyphs[0] != nominals[0]:
            contextual_mark_alts[nominals[0]] = glyphs[0]
    mark_ligatures, mark_splits, mark_singles = {}, {}, {}
    mark_alt_pairs = {}
    for nominals, results in seen.mark_sequences.items():
        if not all(office_id in code_of and office_id in name_of for office_id in nominals):
            continue
        glyphs = results.most_common(1)[0][0]
        components = [code_of[office_id] for office_id in nominals]
        key = tuple(name_of[office_id] for office_id in nominals)
        tag = "_".join(f"{c:04X}" for c in components)
        if len(nominals) == 1 and len(glyphs) == 1 and nominals[0] in contextual_mark_alts:
            alt_id = contextual_mark_alts[nominals[0]]
            alt_name = add(alt_id, f"mk{tag}.0", mark_glyph(components, alt_id), MARK)
            mark_alt_pairs[(nominals[0], alt_id)] = (key[0], alt_name)
            continue
        if len(glyphs) == len(nominals) and all(
            glyph == nominal or contextual_mark_alts.get(nominal) == glyph
            for nominal, glyph in zip(nominals, glyphs)
        ):
            continue
        drawn = (
            [components]
            if len(glyphs) == 1
            else [[components[min(i, len(components) - 1)]] for i in range(len(glyphs))]
        )
        names = [
            add(office_id, f"mk{tag}.{i}", mark_glyph(codes_drawn, office_id), MARK)
            for i, (codes_drawn, office_id) in enumerate(zip(drawn, glyphs))
        ]
        if len(key) == 1 and len(names) == 1:
            mark_singles[key[0]] = names[0]
        elif len(key) == 1:
            mark_splits[key[0]] = names
        elif len(names) == 1:
            mark_ligatures[key] = names[0]
            for alt_index, other_glyphs in enumerate(sorted(results)):
                if len(other_glyphs) == 1 and other_glyphs[0] != glyphs[0]:
                    other_id = other_glyphs[0]
                    other_name = add(
                        other_id, f"mk{tag}.alt{alt_index}", mark_glyph(components, other_id), MARK
                    )
                    mark_alt_pairs[(glyphs[0], other_id)] = (names[0], other_name)
        else:
            joined = f"mkseq{tag}"
            arabic_forms.add_glyph(font, joined, TTGlyphPen(None).glyph(), 0, MARK, classes)
            mark_ligatures[key] = joined
            mark_splits[joined] = names

    def wider(shaped, office_id):
        """How much wider, in the draft's units, the base's ink of the cluster `shaped` is than
        the Office glyph's ink; 0 without either."""
        office_ink = arabic_layout.office_box(office, office_order[office_glyph(office_id)])
        ink = arabic_layout.bounds(arabic_layout.outline(noto, shaped[0])) if shaped else None
        if not office_ink or not ink:
            return 0
        return (ink[2] - ink[0]) * scale - (office_ink[2] - office_ink[0])

    def plain_form(text, at):
        """The base's shaping of the letter at `at` of `text` beside tatweels on the sides where
        it joins in `text`, without its other neighbours, as `noto_shaper.cluster` gives it."""
        code = text[at]
        letters = [c for c in text if unicodedata.category(chr(c)) != "Mn"]
        place = sum(1 for c in text[:at] if unicodedata.category(chr(c)) != "Mn")
        right = place > 0 and joins(letters[place - 1], "left") and joins(code, "right")
        left = (
            place + 1 < len(letters) and joins(code, "left") and joins(letters[place + 1], "right")
        )
        plain = [TATWEEL] * right + [code] + [TATWEEL] * left
        return noto_shaper.cluster(plain, int(right), int(right))

    ligature_rules = collections.defaultdict(dict)
    # The ligatures that `kept_apart` names: their letters stay apart, at the ligature's advance,
    # as the joined pairs below.
    apart = set()
    wide_ligatures = {}
    unnamed = 0
    for components, (office_id, tag) in seen.ligatures.items():
        if isinstance(office_id, tuple):
            continue
        if not all(form_spellings(c) for c in components):
            unnamed += 1
            continue
        if office_id not in wide_ligatures:
            text, start, end = seen.ligature_texts[office_id]
            shaped = noto_shaper.cluster(text, start, end - 1)
            wide_ligatures[office_id] = wider(shaped, office_id) > ROOM_LIMIT
        if kept_apart(components, tag, wide_ligatures[office_id]):
            apart.add(components)
            continue
        if office_id not in name_of:
            text, start, end = seen.ligature_texts[office_id]
            shaped = noto_shaper.cluster(text, start, end - 1)
            glyph = (
                shaped_glyph(shaped[0], shaped[1], office_id, joins_of(text, start, end))
                if shaped
                else None
            )
            add(office_id, f"lig{len(name_of)}", glyph, BASE)
        group = (
            "with marks"
            if components in seen.with_marks
            else "skipping"
            if components in seen.skipping
            else "letters"
        )
        for names in itertools.product(*(form_spellings(c) for c in components)):
            ligature_rules[(tag, group)][names] = name_of[office_id]
    variant_rules = []
    anywhere = marks_anywhere(seen)
    anywhere_rules = collections.defaultdict(dict)
    for (components, at, count), glyphs in seen.variants.items():
        if isinstance(seen.ligatures[components][0], tuple) or components in apart:
            continue
        office_id = glyphs.most_common(1)[0][0]
        tag = seen.ligatures[components][1]
        marks = seen.variant_marks[(components, at, count)]
        if not all(form_spellings(c) for c in components) or not all(
            m in name_of for index in marks for m in marks[index]
        ):
            continue
        if office_id not in name_of:
            text, start, end = seen.ligature_texts[office_id]
            shaped = noto_shaper.cluster(text, start, end - 1)
            glyph = (
                shaped_glyph(shaped[0], shaped[1], office_id, joins_of(text, start, end))
                if shaped
                else None
            )
            add(office_id, f"lig{len(name_of)}", glyph, BASE)
        spellings = [form_spellings(c) for c in components]
        if components in anywhere:
            for names in itertools.product(*spellings):
                anywhere_rules[tag][names] = name_of[office_id]
            continue
        inputs = (
            [set(n) for n in spellings[:at]]
            + [{name_of[m] for m in marks[index]} for index in range(count)]
            + [set(n) for n in spellings[at:]]
        )
        variant_rules.append((tag, list(itertools.product(*spellings)), name_of[office_id], inputs))

    common_names, singles = common_places(font, office, seen.common)

    def spellings(office_id):
        """The draft's glyphs for the Office glyph `office_id`, a letter's or a common
        character's; None for another."""
        if office_id in name_of:
            return every(name_of[office_id])
        return common_names.get(office_id)

    def plain_spellings(office_id):
        """The draft's glyphs that stand where the Office face, without its contextual
        alternates, has the glyph `office_id` (`form_spellings`), and those of `spellings`; None
        without one."""
        return sorted(set(spellings(office_id) or []) | set(form_spellings(office_id))) or None

    # The sides on which the Office face's form glyphs join, where one glyph is one form: an
    # alternate joins where the form that it stands for joins, also where its text shows no
    # tatweel beside it, as at the start of a run.
    form_sides = collections.defaultdict(set)
    for of_code in forms.values():
        for form, (office_id, *_) in of_code.items():
            form_sides[office_id].add(FIXED_SIDES[form])

    def alternate_sides(glyph, text, at):
        sides = form_sides.get(glyph, set())
        return next(iter(sides)) if len(sides) == 1 else joins_of(text, at, at + 1)

    alternate_contexts = collections.defaultdict(set)
    for (before, glyph, after), alternate in seen.alternates.items():
        if alternate not in name_of:
            text, at = seen.alternate_texts[alternate]
            shaped = noto_shaper.cluster(text, at, at)
            if wider(shaped, alternate) > ROOM_LIMIT and not split_shape(
                noto_shaper, plain_form, text, at
            ):
                # The base's form in this context is wider than the Office alternate: the base's
                # plain form of the letter stands in its place when it is narrower, unless the
                # base's form is one of two glyphs that draw one shape.
                plain = plain_form(text, at)
                if plain and wider(plain, alternate) < wider(shaped, alternate):
                    shaped = plain
            drawn = (
                shaped_glyph(shaped[0], shaped[1], alternate, alternate_sides(glyph, text, at))
                if shaped
                else None
            )
            add(alternate, f"alt{len(name_of)}", drawn, BASE)
        if (
            (before, after) != (None, None)
            and plain_spellings(glyph)
            and all(side is None or plain_spellings(side) for side in (before, after))
        ):
            alternate_contexts[(glyph, alternate)].add((before, after))
    kept_contexts = sorted(
        key for key in seen.kept_contexts if all(plain_spellings(glyph) for glyph in key)
    )

    def small_digit(digit, office_id):
        """The base's small form of `digit` (its glyph name with `.small`, or the digit itself) in
        the middle of the Office glyph's box; None for a glyph without advance."""
        if office_advances[office_order[office_id]][0] == 0 or digit not in noto_cmap:
            return None
        name = (
            noto_cmap[digit] + ".small"
            if noto_cmap[digit] + ".small" in noto.getGlyphSet()
            else noto_cmap[digit]
        )
        glyphs = [(noto.getGlyphID(name), 0, 0)]
        glyph, move = arabic_layout.centred(
            arabic_layout.outline(noto, glyphs),
            arabic_layout.office_box(office, office_order[office_id]),
            scale,
        )
        if glyph is not None:
            drawn_from.setdefault(office_id, (glyphs, 0, move, []))
        return glyph

    number_substitutions, number_places = [], []
    for sign, count, outputs, places, skips in seen.number_signs:
        sign_name = name_of.get(seen.nominal[sign])
        digit_names = {digit: name_of.get(seen.nominal[digit]) for digit in outputs}
        sign_glyphs = next(iter(outputs.values()))[0]
        if sign_name is None or None in digit_names.values() or len(sign_glyphs) != 1:
            continue
        if sign_glyphs[0] not in name_of:
            shaped = noto_shaper.cluster([sign], 0, 0)
            add(
                sign_glyphs[0],
                f"ar{sign:04X}.{count}",
                shaped_glyph(shaped[0], shaped[1], sign_glyphs[0], (False, False))
                if shaped
                else None,
                BASE,
            )
        for digit, output in outputs.items():
            for office_id in [office_id for at in output[1:] for office_id in at]:
                if office_id not in name_of:
                    add(
                        office_id,
                        f"ar{digit:04X}.sign{len(name_of)}",
                        small_digit(digit, office_id),
                        BASE,
                    )
        records = []
        for at in range(count, 0, -1):
            mapping = {
                digit_names[digit]: [name_of[office_id] for office_id in output[at]]
                for digit, output in outputs.items()
            }
            if any(
                names != [digit_names[digit]] for digit, names in zip(outputs, mapping.values())
            ):
                records.append((at, mapping))
        if name_of[sign_glyphs[0]] != sign_name:
            records.append((0, {sign_name: [name_of[sign_glyphs[0]]]}))
        number_substitutions.append(
            (count, [{sign_name}] + [set(digit_names.values())] * count, records, skips)
        )
        slots = [
            set(names)
            for names in zip(
                *(
                    [name_of[office_id] for at in output for office_id in at]
                    for output in outputs.values()
                )
            )
        ]
        moves = []
        for at, (slot, (advance, x, y)) in enumerate(zip(slots, places)):
            values = {name: (advance - font["hmtx"][name][0], x, y) for name in slot}
            if any(any(value) for value in values.values()):
                moves.append((at, values))
        number_places.append((count, slots, moves))
    splits = collections.defaultdict(dict)
    for code in codes:
        glyphs = alone([code])
        if code in cmap_names or len(glyphs) < 2:
            continue
        tag = next(
            (tag for tag in ("ccmp", *LIGATURE_TAGS) if len(alone([code], {tag: False})) == 1),
            "ccmp",
        )
        names = [
            add(glyph[0], f"ar{code:04X}.part{index}", None, BASE)
            for index, glyph in enumerate(glyphs[::-1])
        ]
        nominal = add(office.getGlyphID(office_cmap[code]), f"ar{code:04X}", None, BASE)
        splits[tag][nominal] = names
        cmap_names[code] = nominal
    for code in codes:
        if code not in cmap_names and office.getGlyphID(office_cmap[code]) in name_of:
            cmap_names[code] = name_of[office.getGlyphID(office_cmap[code])]
    # A character that the step leaves out because HarfBuzz hides it keeps the draft's glyph.
    for table in font["cmap"].tables:
        if table.isUnicode():
            for code in [code for code in table.cmap if arabic_ranges.arabic(code)]:
                if code in codes or code not in office_cmap:
                    del table.cmap[code]
            for code, name in cmap_names.items():
                if code <= 0xFFFF or table.format in (12, 13):
                    table.cmap[code] = name
    gsub = []
    ccmp = []
    if mark_ligatures:
        ccmp.append(otl.buildLookup([otl.buildLigatureSubstSubtable(mark_ligatures)]))
    if mark_splits:
        ccmp.append(otl.buildLookup([otl.buildMultipleSubstSubtable(mark_splits)]))
    if mark_singles:
        ccmp.append(arabic_forms.single(mark_singles))
    if splits["ccmp"]:
        ccmp.append(otl.buildLookup([otl.buildMultipleSubstSubtable(splits["ccmp"])]))
    if ccmp:
        gsub.append(("ccmp", ccmp))
    gsub += [
        (form, arabic_forms.single(substitutions[form]))
        for form in ("isol", "init", "medi", "fina")
    ]
    glyph_ids = {name: index for index, name in enumerate(font.glyphOrder)}
    lookup_list = font["GSUB"].table.LookupList
    own_from = len(lookup_list.Lookup)
    # The rules whose digits take their glyphs also with marks after the sign skip marks, each
    # group in its lookup, the most digits first.
    rules_by_flags = collections.defaultdict(list)
    for _, inputs, records, skips in sorted(number_substitutions, key=lambda rule: -rule[0]):
        rules_by_flags[IGNORE_MARKS if skips else 0].append((inputs, records))
    for flags, number_rules in sorted(rules_by_flags.items()):
        rules = []
        for inputs, records in number_rules:
            indices = []
            for at, mapping in records:
                if all(len(names) == 1 for names in mapping.values()):
                    subtable = otl.buildSingleSubstSubtable(
                        {name: names[0] for name, names in mapping.items()}
                    )
                else:
                    subtable = otl.buildMultipleSubstSubtable(mapping)
                lookup_list.Lookup.append(otl.buildLookup([subtable]))
                indices.append((at, len(lookup_list.Lookup) - 1))
            rules.append(chained("sub", inputs, indices, glyph_ids))
        lookup_list.LookupCount = len(lookup_list.Lookup)
        if not ccmp:
            gsub.insert(0, ("ccmp", ccmp))
        ccmp.append(otl.buildLookup(rules, flags=flags))
    for tag in LIGATURE_TAGS:
        variants = []
        for rule_tag, names, variant, inputs in variant_rules:
            if rule_tag != tag:
                continue
            lookup_list.Lookup.append(
                otl.buildLookup(
                    [otl.buildLigatureSubstSubtable(dict.fromkeys(names, variant))],
                    flags=IGNORE_MARKS,
                )
            )
            lookup_list.LookupCount = len(lookup_list.Lookup)
            variants.append(context_rule(inputs, len(lookup_list.Lookup) - 1, glyph_ids))
        lookups = (
            [otl.buildLookup([otl.buildMultipleSubstSubtable(splits[tag])])]
            if splits.get(tag)
            else []
        )
        lookups += [otl.buildLookup(variants)] if variants else []
        lookups += [
            otl.buildLookup(
                [otl.buildLigatureSubstSubtable(ligature_rules[(tag, group)])],
                flags=IGNORE_MARKS if group == "skipping" else 0,
            )
            for group in ("with marks", "skipping", "letters")
            if ligature_rules.get((tag, group))
        ]
        if anywhere_rules.get(tag):
            lookups.append(
                otl.buildLookup(
                    [otl.buildLigatureSubstSubtable(anywhere_rules[tag])], flags=IGNORE_MARKS
                )
            )
        if lookups:
            gsub.append((tag, lookups))
    alternates = alternate_lookup(
        glyph_ids, lookup_list, alternate_contexts, kept_contexts, plain_spellings, name_of
    )
    if alternates is not None:
        calt = next((lookups for tag, lookups in gsub if tag == "calt"), None)
        if calt is None:
            gsub.append(("calt", [alternates]))
        else:
            calt.append(alternates)
    if mark_alt_pairs:
        alt_bases = collections.defaultdict(set)
        for base, mark in seen.mark_offsets:
            if base in name_of:
                alt_bases[mark].update(every(name_of[base]))
        for lig, _, mark in seen.ligature_offsets:
            if lig in name_of:
                alt_bases[mark].update(every(name_of[lig]))
        mark_alt_lookup = mark_alternate_lookup(glyph_ids, lookup_list, mark_alt_pairs, alt_bases)
        if mark_alt_lookup is not None:
            calt = next((lookups for tag, lookups in gsub if tag == "calt"), None)
            if calt is None:
                gsub.append(("calt", [mark_alt_lookup]))
            else:
                calt.append(mark_alt_lookup)
    seen.variant_rules = len(variant_rules)
    seen.alternate_rules = sum(len(contexts) for contexts in alternate_contexts.values())
    arabic_forms.arab_script(font["GSUB"].table, gsub)
    lookup_list.Lookup[own_from:] = [
        substitution_extension(lookup) for lookup in lookup_list.Lookup[own_from:]
    ]
    font.setGlyphOrder(font.glyphOrder)
    font["glyf"].setGlyphOrder(font.glyphOrder)
    font["GDEF"].table.GlyphClassDef.classDefs = classes

    own_changes = {office_id: change for office_id, change in seen.common.values()}
    pairs = {}
    for (a, b), change in seen.kerning.items():
        firsts, seconds = spellings(a), spellings(b)
        if not firsts or not seconds:
            continue
        # A common character's own kerning in an Arabic run is its single place, not the pair's.
        first, second = (
            tuple(v - o for v, o in zip(values, own_changes.get(glyph, (0, 0, 0)), strict=True))
            for values, glyph in ((change[:3], a), (change[3:], b))
        )
        if not any(first) and not any(second):
            continue
        # A pair that leaves its second glyph alone has no second value, so that the second glyph
        # can begin the next pair, as in the Office faces.
        for pair in itertools.product(firsts, seconds):
            pairs[pair] = (pair_value(first), pair_value(second) if any(second) else None)
    # A pair of letters that the Office face draws as one body with their dots apart, or as a
    # ligature that the base draws wider, keeps the draft's two letters (or their alternates), with
    # the body's advance on the first. Where the two letters are wider than the body, the first
    # also moves across by as much, so that they overlap where they join and the first letter's
    # free side stays where the body's is.
    alternates_of = collections.defaultdict(set)
    for (_, glyph, _), alternate in seen.alternates.items():
        if alternate in name_of:
            alternates_of[glyph].add(name_of[alternate])
    widths = font["hmtx"].metrics
    joined = {}
    for components, (office_id, _) in seen.ligatures.items():
        if components in apart:
            body_glyphs = (office_id,)
        elif isinstance(office_id, tuple) and len(components) == 2:
            body_glyphs = office_id
        else:
            continue
        if not all(form_spellings(c) for c in components):
            continue
        body = sum(office_advances[office_order[glyph]][0] for glyph in body_glyphs)
        for pair in itertools.product(
            *(
                form_spellings(c) + sorted(alternates_of[c] - set(form_spellings(c)))
                for c in components
            )
        ):
            pairs.pop(pair, None)
            change = body - widths[pair[0]][0] - widths[pair[1]][0]
            if change < 0:
                joined[pair] = (otl.buildValue({"XAdvance": change, "XPlacement": change}), None)
            elif change:
                joined[pair] = (otl.buildValue({"XAdvance": change}), None)
    seen.joined_pairs = len(joined)
    kerning = (pairs, singles, joined)
    offsets = {}
    for (base, mark), counts in seen.mark_offsets.items():
        if base in name_of and mark in name_of:
            for name in every(name_of[base]):
                offsets[(name, name_of[mark])] = counts.most_common(1)[0][0]
    stacked = {}
    for (first, second), relative in seen.stacked.items():
        if first in name_of and second in name_of:
            stacked[(name_of[first], name_of[second])] = relative
    on_components = {}
    components_of = {}
    for (ligature, component, mark), counts in seen.ligature_offsets.items():
        if ligature in name_of and mark in name_of:
            on_components[(name_of[ligature], component, name_of[mark])] = counts.most_common(1)[0][
                0
            ]
    for components, (office_id, _) in seen.ligatures.items():
        if office_id in name_of and components not in seen.with_marks:
            components_of[name_of[office_id]] = max(
                components_of.get(name_of[office_id], 0), len(components)
            )
    for (components, _, _), glyphs in seen.variants.items():
        office_id = glyphs.most_common(1)[0][0]
        if office_id in name_of:
            components_of[name_of[office_id]] = max(
                components_of.get(name_of[office_id], 0), len(components)
            )
    gpos = font["GPOS"].table
    start = (len(gpos.LookupList.Lookup), len(gpos.FeatureList.FeatureRecord))
    borrowed_counts = {}
    if borrowed:
        drawn = {
            (key if isinstance(key, str) else name_of[key]): entry
            for key, entry in drawn_from.items()
            if isinstance(key, str) or key in name_of
        }
        lookups, borrowed_counts = borrowed_marks(font, noto, scale, drawn, components_of)
        set_gpos(font, start, kerning, {}, {}, {}, components_of, number_places, borrowed=lookups)
        moves = {}
    else:
        base_anchors = dict(offsets)
        stack_anchors = dict(stacked)
        component_anchors = dict(on_components)
        for _ in range(2):
            set_gpos(
                font,
                start,
                kerning,
                base_anchors,
                stack_anchors,
                component_anchors,
                components_of,
                number_places,
            )
            measured, measured_stacked, measured_components = measure(
                font, seen, set(stacked), pool
            )
            for key, want in on_components.items():
                have = measured_components.get(key)
                if have is not None:
                    component_anchors[key] = (
                        component_anchors[key][0] + want[0] - have[0],
                        component_anchors[key][1] + want[1] - have[1],
                    )
            for key, want in offsets.items():
                have = measured.get(key)
                if have is not None:
                    base_anchors[key] = (
                        base_anchors[key][0] + want[0] - have[0],
                        base_anchors[key][1] + want[1] - have[1],
                    )
            for key, want in stacked.items():
                have = measured_stacked.get(key)
                if have is not None:
                    stack_anchors[key] = (
                        stack_anchors[key][0] + want[0] - have[0],
                        stack_anchors[key][1] + want[1] - have[1],
                    )
        moves = {}
        for _ in range(2):
            if moves and moves_path:
                with open(moves_path, "wb") as file:
                    pickle.dump(moves, file, protocol=pickle.HIGHEST_PROTOCOL)
                moves_path = None
            set_gpos(
                font,
                start,
                kerning,
                base_anchors,
                stack_anchors,
                component_anchors,
                components_of,
                number_places,
                moves,
            )
            if not mark_moves(font, seen, office_path, moves, pool):
                break
        set_gpos(
            font,
            start,
            kerning,
            base_anchors,
            stack_anchors,
            component_anchors,
            components_of,
            number_places,
            moves,
        )
    counts = {
        "glyphs": len(name_of),
        "forms drawn apart from the form whose Office glyph they share": sum(
            len(names) for names in twins.values()
        ),
        "letter glyphs left empty because the base lacks the letter": len(lacking),
        "presentation forms drawn from their decomposition": len(from_decomposition),
        "presentation forms left empty because the base draws them too wide": len(too_wide),
        "letters with a joining stroke": sum(
            bool(strokes) for _, _, _, strokes in drawn_from.values()
        ),
        "letters wider than the Office advance": sum(value < 1 for value in ratios.values()),
        "ligatures": sum(len(rules) for rules in ligature_rules.values()),
        "ligatures without components": unnamed,
        "ligatures whose components include marks": len(seen.with_marks),
        "ligatures that skip marks": len(seen.skipping),
        "ligatures that skip some marks only": len(seen.skipping & seen.not_skipping),
        "ligatures with marks otherwise": seen.ligatures_otherwise,
        "ligature variants with marks between": seen.variant_rules,
        "contextual alternates": len(alternate_contexts),
        "pairs kept apart at the width of their body": seen.joined_pairs,
        "contexts of contextual alternates": seen.alternate_rules,
        "ligature variants with more than one result": sum(
            len(c) > 1 for c in seen.variants.values()
        ),
        "mark offsets on ligature components": len(on_components),
        "mark sequences": len(seen.mark_sequences),
        "mark sequences with more than one result": sum(
            len(c) > 1 for c in seen.mark_sequences.values()
        ),
        "mark ligatures": len(mark_ligatures),
        "mark splits": len(mark_splits),
        "single mark substitutions": len(mark_singles),
        "kerning pairs": len(kerning),
        "number sign rules": len(number_substitutions),
        "characters split into empty glyphs as the Office face splits them": sum(
            len(rules) for rules in splits.values()
        ),
        "number sign counts whose places depend on the digit": seen.number_signs_by_digit,
        "mark offsets": len(offsets),
        "mark offsets with more than one value": sum(
            len(c) > 1 for c in seen.mark_offsets.values()
        ),
        "stacked pairs": len(stacked),
        "stacked pairs placed by letter": seen.stacked_by_letter,
        "mark sequences whose marks move after the attachments": len(moves),
        **borrowed_counts,
        **left_out,
    }
    named = lambda key: key if isinstance(key, str) else name_of.get(key)
    seen.ratios = {named(key): value for key, value in ratios.items() if named(key)}
    seen.drawn_from = {named(key): entry for key, entry in drawn_from.items() if named(key)}
    return font, counts, seen


def context_rule(inputs, lookup_index, glyph_ids):
    """A chained context substitution of format 3 whose input is the glyph sets `inputs` and that
    applies the lookup `lookup_index` at the first of them."""
    return chained("sub", inputs, [(0, lookup_index)], glyph_ids)


def chained(kind, inputs, records, glyph_ids, before=(), after=()):
    """A chained context substitution ("sub") or positioning ("pos") of format 3 whose input is
    the glyph sets `inputs`, with the glyph sets `before` (the nearest first) and `after` around
    it, and that applies each lookup of `records` [(sequence index, lookup index)] in their
    order."""
    rule = ot.ChainContextSubst() if kind == "sub" else ot.ChainContextPos()
    rule.Format = 3
    rule.BacktrackCoverage = [otl.buildCoverage(glyphs, glyph_ids) for glyphs in before]
    rule.LookAheadCoverage = [otl.buildCoverage(glyphs, glyph_ids) for glyphs in after]
    rule.InputCoverage = [otl.buildCoverage(glyphs, glyph_ids) for glyphs in inputs]
    found = []
    for index, lookup_index in records:
        record = ot.SubstLookupRecord() if kind == "sub" else ot.PosLookupRecord()
        record.SequenceIndex, record.LookupListIndex = index, lookup_index
        found.append(record)
    rule.BacktrackGlyphCount, rule.InputGlyphCount = len(before), len(inputs)
    rule.LookAheadGlyphCount = len(after)
    if kind == "sub":
        rule.SubstLookupRecord, rule.SubstCount = found, len(found)
    else:
        rule.PosLookupRecord, rule.PosCount = found, len(found)
    return rule


def glyph_rules(rules, glyph_ids, most=MOST_SUBTABLE_BYTES):
    """Chained context positionings of format 1 for `rules` [(glyph names, [(sequence index, lookup
    index)])], which HarfBuzz tries at each glyph in the order given among the rules that start
    with that glyph, as it would one subtable of format 3 per rule in that order: the rules of each
    first glyph in their order, the first glyphs by glyph ID, packed in that order into subtables
    of at most `most` bytes, so that no offset or count of a subtable outgrows 16 bits."""
    by_first = collections.defaultdict(list)
    for names, records in rules:
        by_first[names[0]].append((names, records))
    subtables, current, size = [], {}, 6
    for first in sorted(by_first, key=glyph_ids.__getitem__):
        for names, records in by_first[first]:
            grown = 12 + 2 * len(names) + 4 * len(records) + (0 if first in current else 6)
            if current and size + grown > most:
                subtables.append(glyph_subtable(current, glyph_ids))
                current, size = {}, 6
                grown += 6
            current.setdefault(first, []).append((names, records))
            size += grown
    if current:
        subtables.append(glyph_subtable(current, glyph_ids))
    return subtables


def glyph_subtable(by_first, glyph_ids):
    """One chained context positioning of format 1 for the rules of `by_first` {first glyph:
    [(glyph names, [(sequence index, lookup index)])]}, whose keys come in the order of their
    glyph IDs."""
    subtable = ot.ChainContextPos()
    subtable.Format = 1
    subtable.Coverage = otl.buildCoverage(list(by_first), glyph_ids)
    subtable.ChainPosRuleSet = []
    for found in by_first.values():
        rule_set = ot.ChainPosRuleSet()
        rule_set.ChainPosRule = []
        for names, records in found:
            rule = ot.ChainPosRule()
            rule.BacktrackGlyphCount, rule.Backtrack = 0, []
            rule.InputGlyphCount, rule.Input = len(names), list(names[1:])
            rule.LookAheadGlyphCount, rule.LookAhead = 0, []
            rule.PosLookupRecord = []
            for index, lookup_index in records:
                record = ot.PosLookupRecord()
                record.SequenceIndex, record.LookupListIndex = index, lookup_index
                rule.PosLookupRecord.append(record)
            rule.PosCount = len(rule.PosLookupRecord)
            rule_set.ChainPosRule.append(rule)
        rule_set.ChainPosRuleCount = len(rule_set.ChainPosRule)
        subtable.ChainPosRuleSet.append(rule_set)
    subtable.ChainPosRuleSetCount = len(subtable.ChainPosRuleSet)
    return subtable


def substitution_extension(lookup):
    """The `GSUB` lookup `lookup` with its subtables in extension subtables, as `position_lookup`
    makes those of `GPOS`, so that the many ligatures and alternates of an Office face pack;
    the same lookup when it has them already."""
    if lookup.LookupType == 7:
        return lookup
    return otl.buildLookup(
        lookup.SubTable,
        lookup.LookupFlag,
        getattr(lookup, "MarkFilteringSet", None),
        table="GSUB",
        extension=True,
    )


def position_lookup(subtables, flags=0):
    """A lookup of `GPOS` that holds `subtables` through extension subtables, as every lookup of
    the Office faces does: their 32-bit offsets reach a subtable anywhere in the table, so that
    the table packs however many rules the draft gets."""
    return otl.buildLookup(subtables, flags, table="GPOS", extension=True)


def signed_digits(value):
    """The signed binary digits of `value`, lowest first, each -1, 0 or 1, no two neighbours both
    other than 0 (its non-adjacent form): the sum of each digit times 2 to its place is `value`."""
    digits = []
    while value:
        digit = 2 - value % 4 if value % 2 else 0
        digits.append(digit)
        value = (value - digit) // 2
    return digits


def move_steps(move):
    """The steps whose sum is the move (x, y): each (axis, amount), an amount a power of 2 or its
    negative, by the signed binary digits of x and of y."""
    return [
        (axis, digit * 2**place)
        for axis, value in zip(("XPlacement", "YPlacement"), move, strict=True)
        for place, digit in enumerate(signed_digits(value))
        if digit
    ]


def move_lookups(table, moved_marks, glyph_map):
    """Appends to the `LookupList` of `table` the single positionings that move the marks of
    `moved_marks` {sequence: {index: (x, y)}} and returns the indices of the lookups of each
    move: one lookup for each step of `move_steps` that a move takes, which moves every moved
    mark by that step, so that a move is the sum of its steps' lookups, as HarfBuzz adds the
    offsets of each lookup that it applies. Their count is at most four per bit of the largest
    move, however many moves the marks have."""
    moves = {move for moved in moved_marks.values() for move in moved.values()}
    glyphs = {sequence[index] for sequence, moved in moved_marks.items() for index in moved}
    lookup_of = {}
    for axis, amount in sorted({step for move in moves for step in move_steps(move)}):
        value = otl.buildValue({axis: amount})
        subtable = otl.buildSinglePosSubtable(dict.fromkeys(glyphs, value), glyph_map)
        table.LookupList.Lookup.append(position_lookup([subtable]))
        lookup_of[(axis, amount)] = len(table.LookupList.Lookup) - 1
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    return {move: [lookup_of[step] for step in move_steps(move)] for move in moves}


def borrowed_marks(font, noto, scale, drawn, components_of):
    """The draft's `mark` and `mkmk` lookups made from the attachments of marks of the borrowed
    face `noto` under the script `arab` in its default language, so that each mark stands on a
    letter, a ligature or another mark as it stands in the borrowed face: each lookup of mark to
    letter, to ligature and to mark with the borrowed face's mark classes and lookup flags, and
    each anchor of a borrowed glyph moved as the draft's outline drawn from it moves (`drawn`:
    {draft glyph: ([(borrowed glyph id, x, y)], lift, move, strokes)}, in the borrowed face's
    units before `scale`). A draft glyph takes the anchors of the first of its borrowed glyphs
    that the lookup covers: a mark of its first mark, a letter of its last letter (the first from
    the left). A ligature of `components_of` whose borrowed glyphs are its letters, one glyph each,
    takes their anchors as its components, its first letter from the right first. The marks of the
    draft get the borrowed face's classes of marks for the lookup flags. Context lookups are left
    out. Returns ({feature: [lookup]}, counts)."""
    table = noto["GPOS"].table
    order = noto.getGlyphOrder()
    noto_gdef = noto["GDEF"].table
    noto_classes = noto_gdef.GlyphClassDef.classDefs
    attach = noto_gdef.MarkAttachClassDef.classDefs if noto_gdef.MarkAttachClassDef else {}
    draft_classes = font["GDEF"].table.GlyphClassDef.classDefs
    glyph_map = font.getReverseGlyphMap(rebuild=True)
    default = next(
        record.Script.DefaultLangSys
        for record in table.ScriptList.ScriptRecord
        if record.ScriptTag == "arab"
    )
    marks_of, letters_of = {}, {}
    for name, (glyphs, lift, move, _) in drawn.items():
        placed = [(order[glyph], x, y) for glyph, x, y in glyphs if glyph]
        if draft_classes.get(name) == MARK:
            marks_of[name] = ([p for p in placed if noto_classes.get(p[0]) == MARK], lift, move)
        else:
            letters_of[name] = ([p for p in placed if noto_classes.get(p[0]) != MARK], lift, move)

    def moved(anchor, x, y, lift, move):
        return otl.buildAnchor(
            round(scale * (anchor.XCoordinate + x) + move),
            round(scale * (anchor.YCoordinate + y - lift)),
        )

    def draft_marks(records):
        """{draft mark: (class, anchor)} for the borrowed {glyph: (class, anchor)}."""
        found = {}
        for name, (sources, lift, move) in marks_of.items():
            source = next((s for s in sources if s[0] in records), None)
            if source is not None:
                kind, anchor = records[source[0]]
                found[name] = (kind, moved(anchor, source[1], source[2], lift, move))
        return found

    def anchors(row, x, y, lift, move, kinds):
        return {
            kinds[kind]: moved(anchor, x, y, lift, move)
            for kind, anchor in enumerate(row)
            if anchor is not None and kind in kinds
        }

    counts = collections.Counter()
    lookups = {"mark": [], "mkmk": []}
    gdef = font["GDEF"].table
    if gdef.MarkAttachClassDef is None:
        gdef.MarkAttachClassDef = ot.MarkAttachClassDef()
        gdef.MarkAttachClassDef.classDefs = {}
    for name, (sources, _, _) in marks_of.items():
        kind = next((attach[s[0]] for s in sources if s[0] in attach), None)
        if kind is not None:
            gdef.MarkAttachClassDef.classDefs[name] = kind
    for index in default.FeatureIndex:
        record = table.FeatureList.FeatureRecord[index]
        if record.FeatureTag not in lookups:
            continue
        for lookup_index in record.Feature.LookupListIndex:
            lookup = table.LookupList.Lookup[lookup_index]
            built, by_letters = [], []
            for subtable in lookup.SubTable:
                kind = lookup.LookupType
                if kind == 9:
                    kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
                if kind not in (4, 5, 6):
                    counts["borrowed context lookups left out"] += 1
                    continue
                if kind == 6:
                    records = {
                        glyph: (r.Class, r.MarkAnchor)
                        for glyph, r in zip(
                            subtable.Mark1Coverage.glyphs, subtable.Mark1Array.MarkRecord
                        )
                    }
                    marks = draft_marks(records)
                    kinds = {k: f"m{k}" for k in sorted({k for k, _ in marks.values()})}
                    rows = {
                        glyph: r.Mark2Anchor
                        for glyph, r in zip(
                            subtable.Mark2Coverage.glyphs, subtable.Mark2Array.Mark2Record
                        )
                    }
                    stacking = otl.MarkMarkPosBuilder(font, None)
                    stacking.lookupflag = lookup.LookupFlag
                    stacking.extension = True
                    for name, (sources, lift, move) in marks_of.items():
                        source = next((s for s in sources if s[0] in rows), None)
                        if source is not None:
                            row = anchors(rows[source[0]], *source[1:], lift, move, kinds)
                            if row:
                                stacking.baseMarks[name] = row
                    stacking.marks = {name: (kinds[k], a) for name, (k, a) in marks.items()}
                    if stacking.marks and stacking.baseMarks:
                        lookups[record.FeatureTag].append(stacking.build())
                        counts["borrowed marks on marks"] += len(stacking.baseMarks)
                    continue
                records = {
                    glyph: (r.Class, r.MarkAnchor)
                    for glyph, r in zip(subtable.MarkCoverage.glyphs, subtable.MarkArray.MarkRecord)
                }
                marks = draft_marks(records)
                kinds = {k: i for i, k in enumerate(sorted({k for k, _ in marks.values()}))}
                marks = {name: (kinds[k], a) for name, (k, a) in marks.items()}
                if not marks:
                    continue
                if kind == 4:
                    rows = {
                        glyph: r.BaseAnchor
                        for glyph, r in zip(
                            subtable.BaseCoverage.glyphs, subtable.BaseArray.BaseRecord
                        )
                    }
                    bases, ligatures = {}, {}
                    for name, (letters, lift, move) in letters_of.items():
                        count = components_of.get(name, 1)
                        if (
                            count > 1
                            and len(letters) == count
                            and all(glyph in rows for glyph, _, _ in letters)
                        ):
                            ligatures[name] = [
                                anchors(rows[glyph], x, y, lift, move, kinds)
                                for glyph, x, y in reversed(letters)
                            ]
                            continue
                        source = next((s for s in letters if s[0] in rows), None)
                        if source is not None:
                            row = anchors(rows[source[0]], *source[1:], lift, move, kinds)
                            if row:
                                bases[name] = row
                                counts["ligatures placed on their last letter"] += count > 1
                    if bases:
                        built.append(otl.buildMarkBasePosSubtable(marks, bases, glyph_map))
                        counts["borrowed letters with anchors"] += len(bases)
                    if ligatures:
                        by_letters.append(otl.buildMarkLigPosSubtable(marks, ligatures, glyph_map))
                        counts["ligatures with the anchors of their letters"] += len(ligatures)
                    continue
                rows = {
                    glyph: [c.LigatureAnchor for c in attached.ComponentRecord]
                    for glyph, attached in zip(
                        subtable.LigatureCoverage.glyphs, subtable.LigatureArray.LigatureAttach
                    )
                }
                ligatures = {}
                for name, (letters, lift, move) in letters_of.items():
                    if len(letters) == 1 and letters[0][0] in rows:
                        glyph, x, y = letters[0]
                        ligatures[name] = [
                            anchors(component, x, y, lift, move, kinds) for component in rows[glyph]
                        ]
                if ligatures:
                    built.append(otl.buildMarkLigPosSubtable(marks, ligatures, glyph_map))
                    counts["borrowed ligatures with anchors"] += len(ligatures)
            if built:
                lookups[record.FeatureTag].append(position_lookup(built, lookup.LookupFlag))
            if by_letters:
                lookups[record.FeatureTag].append(position_lookup(by_letters, lookup.LookupFlag))
    counts["draft marks with a borrowed class for the lookup flags"] = len(
        [name for name in marks_of if name in gdef.MarkAttachClassDef.classDefs]
    )
    return lookups, dict(counts)


def alternate_lookup(glyph_ids, lookup_list, contexts, kept, spellings, name_of):
    """The lookup of the contextual alternates, chained context substitutions of format 3, marks
    skipped: for each Office glyph and its alternate, the contexts {(glyph before, glyph after)} of
    `contexts`, each group of them a rule that applies a single substitution of the glyph's
    spellings by the alternate's draft glyph; None without one. Each single substitution goes to
    the end of `lookup_list`, before the chained lookup.

    The rules with a glyph before and after come first, grouped by the glyph after and then by the
    same glyphs before. A context at the start or the end of a run (None for the glyph before or
    after) gives a rule without that glyph, which would also apply where a glyph stands there: so
    such rules come last, those without a glyph before first, and before them each context of
    `kept` [(glyph before, glyph, glyph after)], in which the face keeps the glyph and that such
    a rule reaches, has a rule that keeps it. HarfBuzz applies the first rule that matches."""
    rules, keeping, edges = [], [], []
    starts, ends = collections.defaultdict(set), collections.defaultdict(set)
    for (glyph, alternate), pairs in sorted(contexts.items(), key=lambda item: item[0]):
        lookup_list.Lookup.append(
            otl.buildLookup(
                [otl.buildSingleSubstSubtable(dict.fromkeys(spellings(glyph), name_of[alternate]))]
            )
        )
        lookup_list.LookupCount = len(lookup_list.Lookup)
        index = len(lookup_list.Lookup) - 1
        befores_of = collections.defaultdict(set)
        for before, after in pairs:
            if before is not None and after is not None:
                befores_of[after].update(spellings(before))
        afters = {after for before, after in pairs if before is None}
        befores = {before for before, after in pairs if after is None}
        if afters:
            glyphs = set().union(*(spellings(after) for after in afters))
            edges.append((0, [(0, index)], glyph, [], [glyphs]))
            starts[glyph].update(afters)
        if befores:
            glyphs = set().union(*(spellings(before) for before in befores))
            edges.append((1, [(0, index)], glyph, [glyphs], []))
            ends[glyph].update(befores)
        rules.extend(grouped(glyph, [(0, index)], befores_of, spellings, glyph_ids))
    keeps_of = collections.defaultdict(lambda: collections.defaultdict(set))
    for before, glyph, after in kept:
        if after in starts[glyph] or before in ends[glyph]:
            keeps_of[glyph][after].update(spellings(before))
    for glyph in sorted(keeps_of):
        keeping.extend(grouped(glyph, [], keeps_of[glyph], spellings, glyph_ids))
    rules += keeping + [
        chained("sub", [spellings(glyph)], records, glyph_ids, before, after)
        for _, records, glyph, before, after in sorted(edges, key=lambda edge: edge[0])
    ]
    if not rules:
        return None
    return otl.buildLookup(rules, IGNORE_MARKS)


def grouped(glyph, records, befores_of, spellings, glyph_ids):
    """The rules that apply `records` to the spellings of the Office glyph `glyph` in the contexts
    {glyph after: draft glyphs before}: one rule for each set of the same glyphs before, with the
    glyphs after that share it."""
    afters_of = collections.defaultdict(set)
    for after, befores in befores_of.items():
        afters_of[frozenset(befores)].update(spellings(after))
    return [
        chained("sub", [spellings(glyph)], records, glyph_ids, [befores], [afters])
        for befores, afters in sorted(afters_of.items(), key=lambda item: sorted(item[0]))
    ]


def common_places(font, office, common):
    """The draft's glyphs of the common characters of an Arabic run: {Office glyph: [draft glyphs]}
    (characters such as the space and the no-break space share an Office glyph) and the single
    places {draft glyph: (advance, x, y)} that give each the advance and place of
    the Office face's glyph in the run, from `common` ({code: (Office glyph in the run, its own
    kerning change)}): the Office glyph's advance and ink centre over its glyph of the character
    outside the run, and its own kerning, on the draft's glyph of the character."""
    draft_cmap, office_cmap = font.getBestCmap(), office.getBestCmap()
    office_order, advances = office.getGlyphOrder(), office["hmtx"].metrics
    names, singles = {}, {}
    for code, (office_id, (advance, x, y)) in common.items():
        if code not in draft_cmap or code not in office_cmap:
            continue
        names.setdefault(office_id, []).append(draft_cmap[code])
        run, own = office_order[office_id], office_cmap[code]
        advance += advances[run][0] - advances[own][0]
        there, here = arabic_layout.office_box(office, run), arabic_layout.office_box(office, own)
        if there and here:
            x += round((there[0] + there[2]) / 2 - (here[0] + here[2]) / 2)
        if advance or x or y:
            singles[draft_cmap[code]] = (advance, x, y)
    return names, singles


def mark_alternate_lookup(glyph_ids, lookup_list, mark_alt_pairs, alt_bases):
    """Contextual `calt` lookup that switches a nominal mark (or mark ligature) to its alternate
    after the base glyphs that trigger it (or after an already-switched alternate in the same
    group)."""
    by_trigger = collections.defaultdict(dict)
    for (_, alt_id), (nom_name, alt_name) in sorted(mark_alt_pairs.items()):
        triggers = frozenset(alt_bases.get(alt_id, ()))
        if triggers and nom_name != alt_name:
            by_trigger[triggers][nom_name] = alt_name
    rules = []
    for triggers, mapping in sorted(by_trigger.items(), key=lambda item: sorted(item[0])):
        lookup_list.Lookup.append(otl.buildLookup([otl.buildSingleSubstSubtable(mapping)]))
        lookup_list.LookupCount = len(lookup_list.Lookup)
        sub_idx = len(lookup_list.Lookup) - 1
        rules.append(
            chained(
                "sub",
                [set(mapping)],
                [(0, sub_idx)],
                glyph_ids,
                before=[set(triggers) | set(mapping.values())],
            )
        )
    return otl.buildLookup(rules, 0) if rules else None


MOST_MKMK_MARKS = 8


def set_gpos(
    font,
    start,
    kerning,
    base_anchors,
    stack_anchors,
    component_anchors,
    components_of,
    number_places=(),
    moved_marks=None,
    borrowed=None,
):
    """Points the script `arab` of the draft's `GPOS` at its own `kern`, `mark` and `mkmk`.
    `kerning` is the pairs {(first, second): (value, value)}, the single places {glyph:
    (advance, x, y)} of the common characters in an Arabic run, and the pairs that the Office face
    joins into one body, whose lookup skips marks. The marks
    attach as on a letter, and those on a ligature's components before its last then again to the
    component, because HarfBuzz applies every lookup of a feature and the last attachment holds.
    The places of the glyphs after a number sign are context rules of `kern`, longest first, and
    the marks of `moved_marks` {(base or ligature, mark, ...): {index: (x, y)}} move by context rules,
    longest first, after every attachment, because an attachment sets a mark's offset. With
    `borrowed` ({feature: [lookup]}, from `borrowed_marks`), the marks attach by those lookups
    alone, and the anchors are not used.
    `start` is the counts of lookups and features before the first call; later calls replace what
    the last one added."""
    table = font["GPOS"].table
    del table.LookupList.Lookup[start[0] :]
    del table.FeatureList.FeatureRecord[start[1] :]
    glyph_map = font.getReverseGlyphMap(rebuild=True)
    features = []
    pairs, singles, joined = kerning
    # The Office faces' kerning passes over marks, as their ligatures do.
    kern = (
        [position_lookup(otl.buildPairPosGlyphs(pairs, glyph_map), IGNORE_MARKS)] if pairs else []
    )
    if joined:
        kern.append(position_lookup(otl.buildPairPosGlyphs(joined, glyph_map), IGNORE_MARKS))
    if singles:
        placed = {
            name: otl.buildValue({"XAdvance": advance, "XPlacement": x, "YPlacement": y})
            for name, (advance, x, y) in singles.items()
        }
        kern.append(position_lookup(otl.buildSinglePos(placed, glyph_map)))
    if number_places:
        rules = []
        for count, slots, moves in sorted(number_places, key=lambda rule: -rule[0]):
            indices = []
            for at, values in moves:
                placed = {
                    name: otl.buildValue({"XAdvance": advance, "XPlacement": x, "YPlacement": y})
                    for name, (advance, x, y) in values.items()
                }
                table.LookupList.Lookup.append(
                    position_lookup(otl.buildSinglePos(placed, glyph_map))
                )
                indices.append((at, len(table.LookupList.Lookup) - 1))
            rules.append(chained("pos", slots, indices, glyph_map))
        table.LookupList.LookupCount = len(table.LookupList.Lookup)
        kern.append(position_lookup(rules))
    if kern:
        features.append(("kern", kern))
    if borrowed is not None:
        features += [(tag, borrowed[tag]) for tag in ("mark", "mkmk") if borrowed[tag]]
        keep = [record for record in table.ScriptList.ScriptRecord if record.ScriptTag != "arab"]
        table.ScriptList.ScriptRecord = keep
        arabic_forms.arab_script(table, features)
        return
    marks = sorted({mark for _, mark in base_anchors} | {second for _, second in stack_anchors})
    classes = {mark: index for index, mark in enumerate(marks)}
    mark_lookups = []
    if component_anchors:
        on_marks = sorted({mark for _, _, mark in component_anchors})
        on_classes = {mark: index for index, mark in enumerate(on_marks)}
        ligatures = {}
        for (ligature, component, mark), (x, y) in component_anchors.items():
            anchors = ligatures.setdefault(ligature, [{} for _ in range(components_of[ligature])])
            anchors[component][on_classes[mark]] = otl.buildAnchor(round(x), round(y))
        mark_records = {mark: (on_classes[mark], otl.buildAnchor(0, 0)) for mark in on_marks}
        mark_lookups.append(
            position_lookup([otl.buildMarkLigPosSubtable(mark_records, ligatures, glyph_map)])
        )
    if base_anchors:
        bases = collections.defaultdict(dict)
        for (base, mark), (x, y) in base_anchors.items():
            bases[base][classes[mark]] = otl.buildAnchor(round(x), round(y))
        mark_records = {mark: (classes[mark], otl.buildAnchor(0, 0)) for mark in marks}
        mark_lookups.append(
            position_lookup([otl.buildMarkBasePosSubtable(mark_records, dict(bases), glyph_map)])
        )
    if mark_lookups:
        features.append(("mark", mark_lookups[::-1]))
    if stack_anchors:
        # Split MarkMarkPos by second mark so no single Mark2Array subtable overflows 64 KiB
        # (fontTools cannot auto-split GPOS lookup type 6).
        second_marks = sorted({second for _, second in stack_anchors})
        mkmk_lookups = []
        for start_at in range(0, len(second_marks), MOST_MKMK_MARKS):
            group = set(second_marks[start_at : start_at + MOST_MKMK_MARKS])
            stacking = otl.MarkMarkPosBuilder(font, None)
            for (first, second), (x, y) in stack_anchors.items():
                if second not in group:
                    continue
                stacking.baseMarks.setdefault(first, {})[f"m{classes[second]}"] = otl.buildAnchor(
                    round(x), round(y)
                )
                stacking.marks[second] = (f"m{classes[second]}", otl.buildAnchor(0, 0))
            stacking.extension = True
            mkmk_lookups.append(stacking.build())
        features.append(("mkmk", mkmk_lookups))
    if moved_marks:
        lookups_of = move_lookups(table, moved_marks, glyph_map)
        records = collections.defaultdict(list)
        for sequence, moved in moved_marks.items():
            records[sequence] += [
                (index, lookup) for index, move in moved.items() for lookup in lookups_of[move]
            ]
        table.LookupList.LookupCount = len(table.LookupList.Lookup)
        rules = [
            (sequence, sorted(records[sequence]))
            for sequence in sorted(records, key=lambda sequence: (-len(sequence), sequence))
            if records[sequence]
        ]
        moving = position_lookup(glyph_rules(rules, glyph_map))
        print(
            f"rules that move marks: {len(rules)} sequences, {len(lookups_of)} moves, "
            f"{len(moving.SubTable)} subtables in lookup {len(table.LookupList.Lookup)} and after",
            file=sys.stderr,
            flush=True,
        )
        if features and features[-1][0] in ("mark", "mkmk"):
            features[-1][1].append(moving)
        else:
            features.append(("mark", [moving]))
    keep = [record for record in table.ScriptList.ScriptRecord if record.ScriptTag != "arab"]
    table.ScriptList.ScriptRecord = keep
    arabic_forms.arab_script(table, features)


def letter_span(glyphs, text):
    """The letter and its marks in a shaping of `text`, a letter with marks between tatweels: the
    letter as (glyph, cluster, 1, 0, 0), then each mark's glyph; None when the shaper merged the
    letter with a mark or drew no mark."""
    at = next(i for i, c in enumerate(text) if c != TATWEEL)
    count = sum(unicodedata.category(chr(c)) == "Mn" for c in text)
    found = base_and_marks(glyphs, at, count)
    return None if found is None else [(found[0], at, 1, 0, 0), *found[1]]


def ligature_span(glyphs, start, end):
    """The ligature of the characters `start` to `end` and the marks on it in a shaping, the
    ligature first; None unless one letter glyph comes first and only marks follow it."""
    span = [glyph for glyph in glyphs[::-1] if start <= glyph[1] < end]
    if len(span) < 2 or span[0][2] == 0 or any(glyph[2] != 0 for glyph in span[1:]):
        return None
    return span


def measured_letters(paths, texts, stacked_pairs):
    """The draft's mark offsets on letters and of stacked marks on their first mark, in the texts
    of marks on letters, the later text's where two give one key."""
    shape, order = worker_shaper(paths[0]), worker_order(paths[0])
    offsets, stacked = {}, {}
    for text in texts:
        span = letter_span(shape(text), text)
        if span is None:
            continue
        base, placed = span[0][0], span[1:]
        offsets[(order[base], order[placed[0][0]])] = placed[0][3:5]
        if len(placed) == 2:
            pair = (order[placed[0][0]], order[placed[1][0]])
            if pair in stacked_pairs:
                stacked[pair] = (placed[1][3] - placed[0][3], placed[1][4] - placed[0][4])
            else:
                offsets[(order[base], pair[1])] = placed[1][3:5]
    return offsets, stacked


def measured_ligatures(paths, items, stacked_pairs):
    """The draft's mark offsets on ligature components in the texts of marks on ligatures: each
    (text, start, end, component, the cluster where its marks start, how many of those marks to
    pass over, how many to take or None for the rest)."""
    shape, order = worker_shaper(paths[0]), worker_order(paths[0])
    on_components = {}
    for text, start, end, component, first_mark, skip, count in items:
        span = ligature_span(shape(text), start, end)
        if span is None:
            continue
        ligature = order[span[0][0]]
        marks = [glyph for glyph in span[1:] if glyph[1] >= first_mark][skip:]
        span = span[:1] + (marks[:count] if count else marks)
        if len(span) < 2:
            continue
        on_components[(ligature, component, order[span[1][0]])] = span[1][3:5]
        for first, second in itertools.pairwise(span[1:]):
            if (order[first[0]], order[second[0]]) not in stacked_pairs:
                on_components[(ligature, component, order[second[0]])] = second[3:5]
    return on_components


def moved(paths, texts_and_spans):
    """For each (text, span of a shaping) the differences of the marks' offsets between the
    Office face (`paths[0]`) and the draft (`paths[1]`): {(the draft's glyphs, index of the
    mark): Counter of (x, y)}."""
    office, draft, order = worker_shaper(paths[0]), worker_shaper(paths[1]), worker_order(paths[1])
    found = {}
    for text, span_of in texts_and_spans:
        theirs, ours = span_of(office(text)), span_of(draft(text))
        if theirs is None or ours is None or len(theirs) != len(ours):
            continue
        sequence = tuple(order[glyph[0]] for glyph in ours)
        for index, (a, b) in enumerate(zip(theirs[1:], ours[1:]), 1):
            counts = found.setdefault((sequence, index), collections.Counter())
            counts[(a[3] - b[3], a[4] - b[4])] += 1
    return found


def moved_on_letters(paths, texts, _):
    return moved(
        paths, ((text, lambda glyphs, text=text: letter_span(glyphs, text)) for text in texts)
    )


def moved_on_ligatures(paths, items, _):
    spans = (
        (text, lambda glyphs, start=start, end=end: ligature_span(glyphs, start, end))
        for text, start, end, *_ in items
    )
    return moved(paths, spans)


def compared(paths, texts, clusters):
    """How each text's shaping by the draft (`paths[1]`) first differs from the Office face's
    (`paths[0]`): the count of each first difference (None where they agree) and up to three
    texts of each, as code points. With `clusters`, each cluster counts as its glyph with an
    advance, with the cluster's advance (see `clustered`)."""
    office, draft = worker_shaper(paths[0]), worker_shaper(paths[1])
    differences, examples = collections.Counter(), {}
    for text in texts:
        theirs, ours = office(text), draft(text)
        if clusters:
            theirs, ours = clustered(theirs), clustered(ours, {g[1] for g in theirs})
        found = difference(theirs, ours)
        differences[found] += 1
        if found and len(examples.setdefault(found, [])) < 3:
            examples[found].append(" ".join(f"{c:04X}" for c in text))
    return differences, examples


# The passes on a draft: what a worker does with a piece of texts and the faces of `paths`, and
# gives back as a small result that this process merges in the texts' order.
PASSES = {
    "measure letters": measured_letters,
    "measure ligatures": measured_ligatures,
    "moves on letters": moved_on_letters,
    "moves on ligatures": moved_on_ligatures,
    "compare": compared,
}
# The texts of one task of a pass.
PASS_PIECE = 2000


def pass_piece(task):
    """The result of the pass `name` (`PASSES`) on a piece of texts, in a worker process or in
    this one."""
    name, paths, items, context_path = task
    return PASSES[name](paths, items, worker_context(context_path))


def run_pass(pool, name, paths, items, context, merge):
    """Runs the pass `name` on `items`, a piece of `PASS_PIECE` at a time, in the worker processes
    of `pool` or in this one without a pool, and gives each piece's result to `merge` in the
    items' order, so that the merged result is the one of one pass over all items. The context
    goes to the workers once, in a file."""
    with context_file(context) as context_path:
        tasks = (
            (name, paths, items[at : at + PASS_PIECE], context_path)
            for at in range(0, len(items), PASS_PIECE)
        )
        for result in map(pass_piece, tasks) if pool is None else pool.imap(pass_piece, tasks):
            merge(result)


def mark_moves(font, seen, office_path, moves, pool=None):
    """Adds to `moves` the differences between the Office face's mark offsets and the draft's on
    the observed texts of marks on letters and on ligatures, keyed by the draft's glyphs of the
    letter or ligature and its marks, and by the index of the mark that moves, where most texts of
    a key give one; returns whether it added any. A mark sequence on a ligature whose marks stand
    on different components in different texts gets the move of most texts, because a context
    rule cannot tell the component and the marks take the ligature's cluster."""
    found = collections.defaultdict(collections.Counter)

    def merge(piece):
        for key, counts in piece.items():
            found[key].update(counts)

    with tempfile.NamedTemporaryFile(suffix=".ttf") as file:
        font.save(file.name)
        paths = (office_path, file.name)
        run_pass(pool, "moves on letters", paths, seen.mark_texts, None, merge)
        run_pass(pool, "moves on ligatures", paths, seen.ligature_mark_texts, None, merge)
    added = False
    for (sequence, index), counts in found.items():
        move = counts.most_common(1)[0][0]
        if move != (0, 0):
            before = moves.setdefault(sequence, {}).get(index, (0, 0))
            moves[sequence][index] = (before[0] + move[0], before[1] + move[1])
            added = True
    return added


def measure(font, seen, stacked_pairs, pool=None):
    """The mark offsets on letters, the offsets of stacked marks on their first mark and the mark
    offsets on ligature components that HarfBuzz gives the draft on the observed texts."""
    offsets, stacked, on_components = {}, {}, {}

    def merge_letters(piece):
        offsets.update(piece[0])
        stacked.update(piece[1])

    with tempfile.NamedTemporaryFile(suffix=".ttf") as file:
        font.save(file.name)
        paths = (file.name,)
        run_pass(pool, "measure letters", paths, seen.mark_texts, stacked_pairs, merge_letters)
        run_pass(
            pool,
            "measure ligatures",
            paths,
            seen.ligature_mark_texts,
            stacked_pairs,
            on_components.update,
        )
    return offsets, stacked, on_components


FIELDS = ("cluster", "advance", "x offset", "y offset")


def clustered(glyphs, starts=None):
    """A shaping with each cluster as one glyph: its first glyph with an advance (else its first
    glyph), with the advance of the whole cluster, so that a ligature drawn with separate dots
    compares with one drawn as one glyph. With `starts`, the clusters of the Office face's
    shaping, each glyph counts in the Office cluster that holds its character, so that two
    letters that the draft keeps apart compare with the Office face's one body."""
    if starts:
        order = sorted(starts)
        glyphs = [
            (g[0], order[max(bisect.bisect_right(order, g[1]) - 1, 0)], *g[2:]) for g in glyphs
        ]
    found = []
    for cluster, members in by_cluster(glyphs).items():
        body = next((g for g in members if g[2]), members[0])
        found.append((body[0], cluster, sum(g[2] for g in members), *body[3:]))
    return found


def difference(theirs, ours):
    """The first thing in which two shapings of one text differ, or None."""
    if len(theirs) != len(ours):
        return "glyph count"
    for a, b in zip(theirs, ours):
        for field, x, y in zip(FIELDS, a[1:], b[1:]):
            if x != y:
                return field
    return None


def check(office_path, draft_path, seen, why=False, pool=None, marks=True):
    """The observed texts that HarfBuzz shapes for the draft with the Office face's advances and
    offsets: {kind: (equal, texts)}, and with `why` per kind the count of each first difference and
    up to three of its generated texts as code points. Without `marks`, the texts of marks are left
    out: their marks stand at the borrowed face's places, not the Office face's."""
    kinds = {
        "forms": [
            before + [code] + after for code in seen.letters for before, after in FORMS.values()
        ],
        "ligatures": [text for text, _, _ in seen.ligature_texts.values()],
        "kerning": seen.kerning_texts,
        "number signs": seen.number_sign_texts,
    }
    if marks:
        kinds["marks"] = seen.mark_texts
        kinds["marks on ligatures"] = [text for text, *_ in seen.ligature_mark_texts]
    result = {}
    for kind, texts in kinds.items():
        differences = collections.Counter()
        examples = collections.defaultdict(list)

        def merge(piece, differences=differences, examples=examples):
            differences.update(piece[0])
            for found, texts_of_found in piece[1].items():
                examples[found].extend(texts_of_found[: 3 - len(examples[found])])

        clusters = kind not in ("marks", "marks on ligatures")
        run_pass(pool, "compare", (office_path, draft_path), texts, clusters, merge)
        result[kind] = (differences[None], len(texts))
        if why:
            result[f"{kind} differences"] = {
                found: (count, examples[found]) for found, count in differences.items() if found
            }
    return result


def reached(path, codes):
    """The glyphs of the face at `path` that the characters `codes` reach, through every lookup."""
    options = subset.Options()
    options.layout_features = ["*"]
    options.layout_scripts = ["*"]
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=codes)
    subsetter._closure_glyphs(TTFont(path))
    return subsetter.glyphs_retained


def empty_replaced(source, font):
    """Empties each glyph with contours that the Arabic characters of the draft `source` reached and
    that no character of `font` reaches any more (the Arabic that this build replaced), so that no
    outline but the drawn ones stays; returns their count."""
    before = reached(
        source,
        [code for code in TTFont(source, lazy=True).getBestCmap() if arabic_ranges.arabic(code)],
    )
    now = reached(font.reader.file.name, list(font.getBestCmap()))
    glyf, emptied = font["glyf"], 0
    for name in font.getGlyphOrder():
        if name in before and name not in now and glyf[name].numberOfContours != 0:
            glyf[name] = TTGlyphPen(None).glyph()
            emptied += 1
    return emptied


def raise_arabic(font, rise, names):
    """Moves each glyph of `names` up by `rise` units, and every anchor of the lookups of the
    script `arab` with them, which leaves each mark's offset as it was."""
    glyf = font["glyf"]
    for name in names:
        glyph = glyf[name]
        if glyph.numberOfContours > 0:
            glyph.coordinates.translate((0, rise))
            glyph.recalcBounds(glyf)
    table = font["GPOS"].table
    arab = {
        lookup
        for script in table.ScriptList.ScriptRecord
        if script.ScriptTag == "arab"
        for lang in [
            script.Script.DefaultLangSys,
            *[r.LangSys for r in script.Script.LangSysRecord],
        ]
        if lang is not None
        for index in lang.FeatureIndex
        for lookup in table.FeatureList.FeatureRecord[index].Feature.LookupListIndex
    }
    anchors = []
    for index in arab:
        for subtable in table.LookupList.Lookup[index].SubTable:
            subtable = getattr(subtable, "ExtSubTable", subtable)
            for record in getattr(getattr(subtable, "MarkArray", None), "MarkRecord", []):
                anchors.append(record.MarkAnchor)
            for record in getattr(getattr(subtable, "Mark1Array", None), "MarkRecord", []):
                anchors.append(record.MarkAnchor)
            for record in getattr(getattr(subtable, "BaseArray", None), "BaseRecord", []):
                anchors.extend(record.BaseAnchor)
            for record in getattr(getattr(subtable, "Mark2Array", None), "Mark2Record", []):
                anchors.extend(record.Mark2Anchor)
            for ligature in getattr(getattr(subtable, "LigatureArray", None), "LigatureAttach", []):
                for component in ligature.ComponentRecord:
                    anchors.extend(component.LigatureAnchor)
    for anchor in {id(anchor): anchor for anchor in anchors if anchor is not None}.values():
        anchor.YCoordinate += rise


def main():
    jobs = int(os.environ.get(JOBS_VARIABLE) or 0) or max(1, (os.cpu_count() or 2) // 2)
    # The workers start before any face is read, so each holds a small copy of this process.
    with multiprocessing.get_context("fork").Pool(jobs) as pool:
        observe(sys.argv[1:], pool)


def observe(arguments, pool):
    """The step for the arguments of `main`, with the worker processes of `pool`."""
    checking = "--check" in arguments or "--why" in arguments
    why = "--why" in arguments
    borrowed = False
    if "--marks" in arguments:
        at = arguments.index("--marks")
        if arguments[at + 1] not in ("borrowed", "measured"):
            sys.exit(f"--marks takes borrowed or measured, not {arguments[at + 1]}")
        borrowed = arguments[at + 1] == "borrowed"
        arguments = arguments[:at] + arguments[at + 2 :]
    moves_path = None
    if "--moves" in arguments:
        at = arguments.index("--moves")
        moves_path = arguments[at + 1]
        arguments = arguments[:at] + arguments[at + 2 :]
    arguments = [argument for argument in arguments if argument not in ("--check", "--why")]
    out, arabic_base, office_dir, faces = arguments[0], arguments[1], arguments[2], arguments[3:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        face = TTFont(path, lazy=True)
        family, style = own_vdmx.names(face)
        office_face = office[(family, style)]
        target = os.path.join(out, os.path.basename(path))
        if not any(
            arabic_ranges.arabic(code) for code in TTFont(office_face.path, lazy=True).getBestCmap()
        ):
            TTFont(path).save(target)
            print(f"{os.path.basename(path)}: no Arabic", flush=True)
            continue
        regular, _, bold = arabic_base.partition(",")
        noto = bold if bold and "bold" in style else regular
        started = time.monotonic()
        font, counts, seen = build(path, noto, office_face.path, pool, moves_path, borrowed)
        font.save(target)
        font = TTFont(target)
        counts["replaced glyphs emptied"] = empty_replaced(path, font)
        font.save(target)
        rise = arabic_dimensions.rise(office_face.path, target)
        font = TTFont(target)
        raise_arabic(font, rise, seen.drawn_from)
        font.save(target)
        counts["Arabic rise"] = rise
        with open(target + ".advances.tsv", "w") as file:
            for name, value in sorted(seen.ratios.items(), key=lambda item: -abs(item[1] - 1)):
                file.write(f"{name}\t{value:.3f}\n")
        with open(target + ".outlines.tsv", "w") as file:
            file.write(f"#rise\t{rise}\n")
            for name, (glyphs, lift, move, strokes) in sorted(seen.drawn_from.items()):
                if font["glyf"][name].numberOfContours == 0:
                    continue
                parts = ";".join(f"{glyph}:{x}:{y}" for glyph, x, y in glyphs)
                rectangles = ";".join(":".join(str(v) for v in stroke) for stroke in strokes) or "-"
                file.write(f"{name}\t{parts}\t{lift}\t{move}\t{rectangles}\n")
        line = f"{os.path.basename(path)}: {counts}"
        if checking:
            found = check(office_face.path, target, seen, why, pool, marks=not borrowed)
            line += f"; as the Office face: {found}"
        print(line, flush=True)
        print(
            f"{os.path.basename(path)}: {time.monotonic() - started:.0f} s",
            file=sys.stderr,
            flush=True,
        )


if __name__ == "__main__":
    main()

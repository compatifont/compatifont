"""Tests of the rules with which the Arabic step moves marks."""

import collections
import itertools
import multiprocessing
import tempfile
import types
from pathlib import Path
from typing import Any

import pytest
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

import arabic_forms
import arabic_observed

MIRZA = Path(__file__).resolve().parents[2] / "bases" / "mirza-1.0010g" / "Mirza-Regular.ttf"
NOTO = MIRZA.parents[1] / "noto-sans-arabic-2.013" / "NotoSansArabic-ExtraCondensed.ttf"
TATWEEL = arabic_forms.TATWEEL
LETTERS = [0x0628, 0x062C, 0x0633, 0x0644, 0x0647]
MARKS = [0x064E, 0x064F, 0x0650, 0x0651]
GLYPH_RULES = arabic_observed.glyph_rules


def shaped(font: Any, texts: list[list[int]]) -> list[list[tuple[int, ...]]]:
    with tempfile.NamedTemporaryFile(suffix=".ttf") as file:
        font.save(file.name)
        shape = arabic_observed.Shaper(file.name)
        return [shape(text) for text in texts]


def with_moves(
    rules_of: Any, monkeypatch: pytest.MonkeyPatch
) -> tuple[Any, list[list[int]], tuple[int, int]]:
    """Mirza with lookups of its own under `arab` that move the marks of every letter form with one
    mark and with two marks, longer sequences by other amounts than their start, the rules built
    by `rules_of`; and the texts that reach them."""
    monkeypatch.setattr(arabic_observed, "glyph_rules", rules_of)
    font: Any = TTFont(MIRZA)
    texts = [
        [*before, letter, *marks, *after]
        for letter in LETTERS
        for marks in [[mark] for mark in MARKS]
        + [list(pair) for pair in itertools.permutations(MARKS, 2)]
        for before, after in arabic_observed.CONTEXTS
    ]
    order = font.getGlyphOrder()
    moves: dict[tuple[str, ...], dict[int, tuple[int, int]]] = {}
    for glyphs in shaped(font, texts):
        # HarfBuzz gives right-to-left glyphs in visual order; lookups see them in logical order.
        sequence = tuple(order[glyph[0]] for glyph in reversed(glyphs))
        for index in range(1, len(sequence)):
            moves.setdefault(sequence, {})[index] = (
                10 * index + len(sequence),
                7 * len(sequence) - index,
            )
            moves.setdefault(sequence[: index + 1], {}).setdefault(index, (-3 * index, 5 * index))
    table = font["GPOS"].table
    start = (len(table.LookupList.Lookup), len(table.FeatureList.FeatureRecord))
    arabic_observed.set_gpos(font, start, ({}, {}, {}), {}, {}, {}, {}, (), moves)
    return font, texts, start


def as_format_3(rules: list[Any], glyph_ids: dict[str, int]) -> list[Any]:
    return [
        arabic_observed.chained("pos", [{name} for name in names], records, glyph_ids)
        for names, records in rules
    ]


def test_rules_by_first_glyph_move_marks_as_one_rule_per_subtable_does(monkeypatch) -> None:
    reference, texts, start = with_moves(as_format_3, monkeypatch)
    expected = shaped(reference, texts)
    arabic_observed.set_gpos(reference, start, ({}, {}, {}), {}, {}, {}, {}, ())
    unmoved = shaped(reference, texts)
    assert sum(a != b for a, b in zip(expected, unmoved, strict=True)) > len(texts) // 2
    for most in (arabic_observed.MOST_SUBTABLE_BYTES, 120):
        font, _, _ = with_moves(
            lambda rules, ids, most=most: GLYPH_RULES(rules, ids, most), monkeypatch
        )
        assert len(font["GPOS"].table.LookupList.Lookup[-1].SubTable) > (1 if most == 120 else 0)
        assert shaped(font, texts) == expected


def test_packs_the_rules_into_subtables_of_at_most_the_given_size() -> None:
    names = [f"g{index}" for index in range(400)]
    glyph_ids = {name: index for index, name in enumerate(names)}
    rules = [
        ((first, mark, other), [(1, 0), (2, 1)])
        for first in names[:300]
        for mark in names[300:310]
        for other in names[310:330]
    ]
    subtables = GLYPH_RULES(rules, glyph_ids, 4096)
    assert sum(
        len(rule_set.ChainPosRule)
        for subtable in subtables
        for rule_set in subtable.ChainPosRuleSet
    ) == len(rules)
    assert len(subtables) > 1
    for subtable in subtables:
        glyphs = subtable.Coverage.glyphs
        assert glyphs == sorted(glyphs, key=glyph_ids.__getitem__)
        size = 6 + sum(
            6
            + sum(
                12 + 2 * rule.InputGlyphCount + 4 * rule.PosCount for rule in rule_set.ChainPosRule
            )
            for rule_set in subtable.ChainPosRuleSet
        )
        assert size <= 4096
    kept = [
        ((first, *rule.Input), [(r.SequenceIndex, r.LookupListIndex) for r in rule.PosLookupRecord])
        for subtable in subtables
        for first, rule_set in zip(subtable.Coverage.glyphs, subtable.ChainPosRuleSet, strict=True)
        for rule in rule_set.ChainPosRule
    ]
    assert kept == rules


def test_a_move_is_the_sum_of_its_steps_with_no_two_neighbouring_digits() -> None:
    for value in range(-5000, 5001):
        digits = arabic_observed.signed_digits(value)
        assert sum(digit * 2**place for place, digit in enumerate(digits)) == value
        assert all(not (a and b) for a, b in itertools.pairwise(digits))
    steps = arabic_observed.move_steps((-7, 12))
    assert sum(amount for axis, amount in steps if axis == "XPlacement") == -7
    assert sum(amount for axis, amount in steps if axis == "YPlacement") == 12


def test_moves_thousands_of_ways_with_a_few_lookups_that_still_pack() -> None:
    font: Any = TTFont(MIRZA)
    cmap = font.getBestCmap()
    letter, mark = cmap[LETTERS[0]], cmap[MARKS[0]]
    moves = {
        (letter, mark, *[mark] * (index % 3)): {1: (index - 2000, 3 * index - 4500)}
        for index in range(4000)
    }
    table = font["GPOS"].table
    start = (len(table.LookupList.Lookup), len(table.FeatureList.FeatureRecord))
    arabic_observed.set_gpos(font, start, ({}, {}, {}), {}, {}, {}, {}, (), moves)
    assert len(table.LookupList.Lookup) - start[0] <= 4 * 14 + 1
    with tempfile.NamedTemporaryFile(suffix=".ttf") as file:
        font.save(file.name)
        assert len(TTFont(file.name)["GPOS"].table.LookupList.Lookup) == len(
            table.LookupList.Lookup
        )


CODES = [0x0627, 0x0628, 0x062A, 0x0644, 0x0647, 0x064E, 0x064F, 0x0650, 0x0651, 0x0652]


def nominal_of(path: Path) -> dict[int, int]:
    font: Any = TTFont(path)
    cmap = font.getBestCmap()
    return {code: font.getGlyphID(cmap[code]) for code in CODES}


def test_observes_the_same_in_worker_processes_and_in_one(tmp_path: Path) -> None:
    alone = arabic_observed.Observations(str(MIRZA), CODES, nominal_of(MIRZA))
    with multiprocessing.get_context("fork").Pool(2) as pool:
        shared = arabic_observed.Observations(str(MIRZA), CODES, nominal_of(MIRZA), pool)
        font: Any = TTFont(MIRZA)
        pairs = set(alone.stacked)
        assert arabic_observed.measure(font, shared, pairs, pool) == arabic_observed.measure(
            font, alone, pairs
        )
        draft = tmp_path / "draft.ttf"
        font.save(draft)
        assert arabic_observed.check(
            str(MIRZA), str(draft), shared, True, pool
        ) == arabic_observed.check(str(MIRZA), str(draft), alone, True)
        moves_shared: dict[Any, Any] = {}
        moves_alone: dict[Any, Any] = {}
        assert arabic_observed.mark_moves(
            font, shared, str(MIRZA), moves_shared, pool
        ) == arabic_observed.mark_moves(font, alone, str(MIRZA), moves_alone)
        assert moves_shared == moves_alone
    assert len(alone.mark_texts) > 100
    assert vars(shared) == vars(alone)


def test_keeps_the_observations_of_an_office_face_in_the_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(arabic_observed.CACHE_VARIABLE, str(tmp_path / "cache"))
    made = arabic_observed.observed(str(MIRZA), CODES, nominal_of(MIRZA))
    kept = list((tmp_path / "cache" / "arabic-observed").glob("*.pickle"))
    assert len(kept) == 1

    def again(*_: Any) -> None:
        raise AssertionError("observed again")

    monkeypatch.setattr(arabic_observed.Observations, "__init__", again)
    read = arabic_observed.observed(str(MIRZA), CODES, nominal_of(MIRZA))
    assert vars(read) == vars(made)
    other = tmp_path / "other.ttf"
    font: Any = TTFont(MIRZA)
    font["head"].fontRevision = 9.0
    font.save(other)
    assert arabic_observed.observation_key(str(other), CODES, nominal_of(MIRZA)) != kept[0].stem


def without_context_and_kerning(font: Any) -> None:
    """Leaves the context lookups of `mark` and the whole of `kern` out of the default language of
    the script `arab` of `font`'s `GPOS`, which the borrowed marks do not copy."""
    table = font["GPOS"].table
    arab = next(r.Script for r in table.ScriptList.ScriptRecord if r.ScriptTag == "arab")
    for index in arab.DefaultLangSys.FeatureIndex:
        feature = table.FeatureList.FeatureRecord[index]
        lookups = feature.Feature.LookupListIndex
        if feature.FeatureTag == "kern":
            lookups[:] = []
        elif feature.FeatureTag == "mark":
            lookups[:] = [i for i in lookups if table.LookupList.Lookup[i].LookupType in (4, 5, 6)]
        feature.Feature.LookupCount = len(lookups)


def test_borrowed_marks_stand_where_the_borrowed_face_places_them() -> None:
    mirza: Any = TTFont(MIRZA)
    font: Any = TTFont(MIRZA)
    order = font.getGlyphOrder()
    drawn = {name: ([(glyph, 0, 0)], 0, 0, []) for glyph, name in enumerate(order) if glyph}
    lookups, counts = arabic_observed.borrowed_marks(font, mirza, 1, drawn, {})
    assert lookups["mark"] and lookups["mkmk"]
    assert counts["borrowed context lookups left out"] > 0
    table = font["GPOS"].table
    start = (len(table.LookupList.Lookup), len(table.FeatureList.FeatureRecord))
    arabic_observed.set_gpos(font, start, ({}, {}, {}), {}, {}, {}, {}, (), None, borrowed=lookups)
    without_context_and_kerning(mirza)
    texts = [
        [*before, letter, *marks, *after]
        for letter in [*LETTERS, 0x0644, 0x0627]
        for marks in [[]]
        + [[mark] for mark in MARKS]
        + [list(p) for p in itertools.permutations(MARKS, 2)]
        for before, after in arabic_observed.CONTEXTS
    ]
    texts += [[0x0644, mark, 0x0627, other] for mark in MARKS for other in MARKS]
    assert shaped(font, texts) == shaped(mirza, texts)


def test_a_borrowed_anchor_moves_and_scales_with_its_glyph() -> None:
    mirza: Any = TTFont(MIRZA)
    font: Any = TTFont(MIRZA)
    order = font.getGlyphOrder()
    beh = font.getBestCmap()[0x0628]
    fatha = font.getBestCmap()[0x064E]
    drawn = {
        beh: ([(order.index(beh), 7, 3)], 5, 40, []),
        fatha: ([(order.index(fatha), 0, 0)], 0, -9, []),
    }
    lookups, _ = arabic_observed.borrowed_marks(font, mirza, 2, drawn, {})
    base = lookups["mark"][0].SubTable[0].ExtSubTable
    theirs = mirza["GPOS"].table.LookupList.Lookup[0].SubTable[0]
    their_base = theirs.BaseArray.BaseRecord[theirs.BaseCoverage.glyphs.index(beh)]
    their_mark = theirs.MarkArray.MarkRecord[theirs.MarkCoverage.glyphs.index(fatha)]
    mark = base.MarkArray.MarkRecord[base.MarkCoverage.glyphs.index(fatha)]
    assert (mark.MarkAnchor.XCoordinate, mark.MarkAnchor.YCoordinate) == (
        2 * their_mark.MarkAnchor.XCoordinate - 9,
        2 * their_mark.MarkAnchor.YCoordinate,
    )
    anchor = their_base.BaseAnchor[their_mark.Class]
    ours = base.BaseArray.BaseRecord[base.BaseCoverage.glyphs.index(beh)].BaseAnchor[mark.Class]
    assert (ours.XCoordinate, ours.YCoordinate) == (
        2 * (anchor.XCoordinate + 7) + 40,
        2 * (anchor.YCoordinate + 3 - 5),
    )


PLACE = arabic_observed.placement


def test_a_free_side_keeps_the_ink_edge_of_the_office_glyph() -> None:
    # A final form (joins on the right): its left ink stands where the Office glyph's does, and
    # a stroke fills the right side where the borrowed drawing is narrower.
    assert PLACE(1000, 700, (False, True), (50, 0, 650, 500), (80, 0, 950, 500)) == (30, "right")
    # A wider final form reaches over its right edge and needs no stroke.
    assert PLACE(1000, 1300, (False, True), (-20, 0, 1290, 500), (80, 0, 950, 500)) == (100, None)
    # An initial form (joins on the left): its right ink stands where the Office glyph's does.
    assert PLACE(1000, 700, (True, False), (0, 0, 600, 500), (-80, 0, 990, 500)) == (390, "left")
    assert PLACE(1000, 1300, (True, False), (0, 0, 1250, 500), (-80, 0, 990, 500)) == (-260, None)
    # A letter alone has its ink in the middle of the Office glyph's ink.
    assert PLACE(1000, 700, (False, False), (40, 0, 640, 500), (100, 0, 900, 500)) == (160, None)
    # A medial form keeps its left side at the left edge, its stroke made by the caller.
    assert PLACE(1000, 700, (True, True), (0, 0, 700, 500), (0, 0, 1000, 500)) == (300, None)
    # Without ink, the edges of the advances stand in their place.
    assert PLACE(1000, 700, (False, True), None, (80, 0, 950, 500)) == (300, None)


def test_a_required_ligature_stays_one_glyph_when_the_base_is_wider() -> None:
    lam_alef, beh_meem = (0x0644, 0x0627), (0x0628, 0x0645)
    # A ligature that the script requires stays one glyph, however wide the base's ink.
    assert not arabic_observed.kept_apart(lam_alef, "rlig", True)
    # Another two-letter ligature wider than the Office room keeps its letters apart.
    assert arabic_observed.kept_apart(beh_meem, "liga", True)
    assert not arabic_observed.kept_apart(beh_meem, "liga", False)
    # A ligature of three letters stays one glyph.
    assert not arabic_observed.kept_apart((0x0644, 0x0644, 0x0647), "liga", True)


HEH, DAL, ALEF, REH, WAW, SPACE, PERIOD, EXCLAM = (
    0x647,
    0x62F,
    0x627,
    0x631,
    0x648,
    0x20,
    0x2E,
    0x21,
)


def with_alternates(path: Path) -> tuple[Any, dict[str, int]]:
    """Mirza with the alternates of `alternate_lookup` added to its `calt` under `arab`, saved to
    `path`: Mirza's initial heh takes one alternate at the start of a run, which a run shows
    beside a space or a period too, and another after alef, and keeps its glyph after dal; its
    isolated heh after alef takes a third at the end of a run, also before a space or an
    exclamation mark, and keeps its glyph before a period. The glyph ids are Mirza's, and the
    alternates are the nominal glyphs of jeem, hah and khah."""
    font: Any = TTFont(MIRZA)
    order, cmap = font.getGlyphOrder(), font.getBestCmap()
    initial, isolated, alef, dal, final_dal, period = (
        font.getGlyphID(name)
        for name in ("uniFEEB", "uni0647", "uni0627", "uni062F", "uniFEAA", "period")
    )
    ids = {
        name: font.getGlyphID(cmap[code])
        for name, code in (("start", 0x062C), ("after alef", 0x062D), ("end", 0x062E))
    }
    contexts = {
        (initial, ids["start"]): {(None, final_dal)},
        (initial, ids["after alef"]): {(alef, final_dal)},
        (isolated, ids["end"]): {(alef, None)},
    }
    kept = [(dal, initial, final_dal), (alef, isolated, period), (dal, isolated, period)]
    table = font["GSUB"].table
    lookup = arabic_observed.alternate_lookup(
        {name: index for index, name in enumerate(order)},
        table.LookupList,
        contexts,
        kept,
        lambda glyph: [order[glyph]],
        {glyph: order[glyph] for glyph in ids.values()},
    )
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    arab = next(r.Script for r in table.ScriptList.ScriptRecord if r.ScriptTag == "arab")
    calt = next(
        table.FeatureList.FeatureRecord[index].Feature
        for index in arab.DefaultLangSys.FeatureIndex
        if table.FeatureList.FeatureRecord[index].FeatureTag == "calt"
    )
    calt.LookupListIndex.append(len(table.LookupList.Lookup) - 1)
    calt.LookupCount = len(calt.LookupListIndex)
    font.save(path)
    return font, ids


def test_an_alternate_at_a_runs_edge_applies_where_no_seen_context_keeps_the_glyph(
    tmp_path: Path,
) -> None:
    _, ids = with_alternates(tmp_path / "alternates.ttf")
    shape = arabic_observed.Shaper(str(tmp_path / "alternates.ttf"))
    plain = arabic_observed.Shaper(str(MIRZA))

    def glyph(shaper: Any, text: list[int], at: int) -> int:
        return next(found[0] for found in shaper(text) if found[1] == at)

    expected = {
        (HEH, DAL): ("start", 0),
        (SPACE, HEH, DAL): ("start", 1),
        (PERIOD, HEH, DAL): ("start", 1),
        (REH, HEH, DAL): ("start", 1),
        (WAW, HEH, DAL): ("start", 1),
        (ALEF, HEH, DAL): ("after alef", 1),
        (DAL, HEH, DAL): (None, 1),
        (ALEF, HEH): ("end", 1),
        (ALEF, HEH, SPACE): ("end", 1),
        (ALEF, HEH, EXCLAM): ("end", 1),
        (ALEF, HEH, PERIOD): (None, 1),
        (DAL, HEH, PERIOD): (None, 1),
        (DAL, HEH): (None, 1),
    }
    for text, (alternate, at) in expected.items():
        mirza = glyph(plain, list(text), at)
        assert glyph(shape, list(text), at) == (mirza if alternate is None else ids[alternate])


def test_sees_alternates_at_a_texts_edges_and_the_contexts_that_keep_a_glyph(
    tmp_path: Path,
) -> None:
    font, ids = with_alternates(tmp_path / "alternates.ttf")
    shape = arabic_observed.Shaper(str(tmp_path / "alternates.ttf"))
    initial, isolated, alef, dal, final_dal = (
        font.getGlyphID(name) for name in ("uniFEEB", "uni0647", "uni0627", "uni062F", "uniFEAA")
    )
    found = arabic_observed.look_letters(shape, [HEH, DAL])
    assert found is not None and found[0] == "kerning"
    assert ((None, initial, final_dal), ids["start"], 0) in found[1][1]
    found = arabic_observed.look_letters(shape, [ALEF, HEH])
    assert found is not None and ((alef, isolated, None), ids["end"], 1) in found[1][1]
    found = arabic_observed.look_letters(shape, [DAL, HEH, DAL])
    assert found is not None and (dal, initial, final_dal) in found[1][2]
    assert not found[1][1]


LAM = 0x0644


def test_sees_the_alternates_and_kerning_after_a_ligature_with_the_ligature_on(
    tmp_path: Path,
) -> None:
    font, ids = with_alternates(tmp_path / "alternates.ttf")
    shape = arabic_observed.Shaper(str(tmp_path / "alternates.ttf"))
    initial, final_dal = (font.getGlyphID(name) for name in ("uniFEEB", "uniFEAA"))
    (lam_alef,) = (glyph[0] for glyph in shape([LAM, ALEF]))
    text = [LAM, ALEF, HEH, DAL]
    letters = arabic_observed.look_letters(shape, text)
    assert letters is not None and letters[0] == "ligatures"
    found = arabic_observed.look_edges(shape, text)
    assert found is not None and found[0] == "kerning"
    assert ((lam_alef, initial, final_dal), ids["start"], 2) in found[1][1]
    assert arabic_observed.look_edges(shape, [HEH, DAL]) == arabic_observed.look_letters(
        shape, [HEH, DAL]
    )


def test_grows_an_edge_pair_by_punctuation_and_by_a_ligature_drawn_as_one_glyph(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "alternates.ttf"
    font, ids = with_alternates(path)
    cmap = font.getBestCmap()
    codes = [ALEF, DAL, LAM, HEH]
    observed: dict[str, list[Any]] = {}
    observe = arabic_observed.Observations.observe

    def keeping(self: Any, office: str, pool: Any, phase: str, context: Any, seeds: Any) -> Any:
        observed.setdefault(phase, []).extend(seeds)
        return observe(self, office, pool, phase, context, seeds)

    monkeypatch.setattr(arabic_observed.Observations, "observe", keeping)
    seen = arabic_observed.Observations(
        str(path), codes, {code: font.getGlyphID(cmap[code]) for code in codes}
    )
    edges = set(observed["edges"])
    assert {(PERIOD, HEH, DAL), (LAM, ALEF, HEH, DAL), (ALEF, HEH, PERIOD)} <= edges
    assert (ALEF, HEH, LAM, ALEF) not in edges
    shape = arabic_observed.Shaper(str(path))
    (lam_alef,) = (glyph[0] for glyph in shape([LAM, ALEF]))
    initial, final_dal = (font.getGlyphID(name) for name in ("uniFEEB", "uniFEAA"))
    assert seen.alternates[(lam_alef, initial, final_dal)] == ids["start"]


DAL_RING, YEH_BARREE, HAMZA, LAM_ALEF = 0x0689, 0x06D2, 0x0621, 1


def made_up(text: list[int], features: dict[str, bool] | None = None) -> list[tuple[int, ...]]:
    """A shaper of a made-up face: each character is one glyph, its code point, 1000 units wide,
    in the text's order, but lam before alef, which is the glyph LAM_ALEF unless `rlig` is off.
    With kerning on, yeh barree after dal with a ring is 290 units narrower, a pair's kerning on
    its second glyph, and LAM_ALEF before hamza is 140 units narrower and moves as much."""
    features = features or {}
    glyphs, at = [], 0
    while at < len(text):
        if text[at : at + 2] == [LAM, ALEF] and features.get("rlig", True):
            glyphs.append([LAM_ALEF, at, 1000, 0, 0])
            at += 2
        else:
            glyphs.append([text[at], at, 1000, 0, 0])
            at += 1
    if features.get("kern", True):
        for first, second in itertools.pairwise(glyphs):
            if (first[0], second[0]) == (DAL_RING, YEH_BARREE):
                second[2] -= 290
            if (first[0], second[0]) == (LAM_ALEF, HAMZA):
                first[2] -= 140
                first[3] -= 140
    return [tuple(glyph) for glyph in glyphs]


def test_gives_a_letters_kerning_to_the_pair_that_makes_it() -> None:
    off = arabic_observed.LIGATURES_ALONE
    text = [DAL_RING, YEH_BARREE, SPACE]
    letters = arabic_observed.look_letters(made_up, text)
    assert letters is not None and letters[1][0] == [((YEH_BARREE, SPACE), (-290, 0, 0, 0, 0, 0))]
    joined = arabic_observed.look_joined(made_up, text, off)
    assert joined is not None and joined[1][0] == []
    pair = arabic_observed.look_joined(made_up, [DAL_RING, YEH_BARREE], off)
    assert pair is not None and pair[1][0] == [((DAL_RING, YEH_BARREE), (0, 0, 0, -290, 0, 0))]


def test_sees_a_ligatures_kerning_against_the_letter_after_it() -> None:
    seen = [
        found
        for text, found in arabic_observed.letters_seen(made_up, None, (LAM, ALEF, HAMZA))
        if text == [LAM, ALEF, HAMZA]
    ]
    assert [found[0] for found in seen] == ["ligatures", "kerning"]
    assert seen[1][1][0] == [((LAM_ALEF, HAMZA), (-140, -140, 0, 0, 0, 0))]


def test_keeps_the_whole_change_of_a_glyph_whose_next_glyph_is_of_its_character() -> None:
    def dotted(text: list[int], features: dict[str, bool] | None = None) -> list[tuple[int, ...]]:
        """lam with alef as a body and its dots, both of the lam's character, the body 140 units
        narrower with kerning on; no empty text, which `Shaper` cannot shape."""
        assert text
        kern = (features or {}).get("kern", True)
        if text[:2] == [LAM, ALEF]:
            glyphs = [(LAM_ALEF, 0, 860 if kern else 1000, 0, 0), (2, 0, 0, 0, 0)]
            return glyphs + [(code, at, 1000, 0, 0) for at, code in enumerate(text) if at > 1]
        return [(code, at, 1000, 0, 0) for at, code in enumerate(text)]

    found = arabic_observed.look_joined(dotted, [LAM, ALEF, HAMZA], {})
    assert found is not None and found[1][0] == [((LAM_ALEF, 2), (-140, 0, 0, 0, 0, 0))]


def test_sees_and_builds_a_pairs_kerning_up_or_down() -> None:
    def raised(text: list[int], features: dict[str, bool] | None = None) -> list[tuple[int, ...]]:
        """lam with alef as one glyph, and with kerning on the letter after it 15 units higher."""
        kern = (features or {}).get("kern", True)
        rest = [(code, at, 1000, 0, 15 if kern else 0) for at, code in enumerate(text) if at > 1]
        return [(LAM_ALEF, 0, 1000, 0, 0), *rest]

    found = arabic_observed.look_joined(raised, [LAM, ALEF, HAMZA], {})
    assert found is not None and found[1][0] == [((LAM_ALEF, HAMZA), (0, 0, 0, 0, 0, 15))]
    up = arabic_observed.pair_value((0, 0, 15))
    assert (up.getFormat(), up.YPlacement) == (0x0007, 15)
    assert arabic_observed.pair_value((-40, 0, 0)).getFormat() == 0x0005


LAM_PART, ALEF_PART = 2, 3


def in_parts(text: list[int], features: dict[str, bool] | None = None) -> list[tuple[int, ...]]:
    """A shaper of a made-up face that draws lam before alef, with `rlig` on, as two glyphs of its
    own, one for each character, as Segoe UI does; each other character is its code point. Each
    glyph is 1000 units wide, in the text's order."""
    rlig = (features or {}).get("rlig", True)
    glyphs = []
    for at, code in enumerate(text):
        glyph = code
        if rlig and code == LAM and text[at + 1 : at + 2] == [ALEF]:
            glyph = LAM_PART
        elif rlig and code == ALEF and at > 0 and text[at - 1] == LAM:
            glyph = ALEF_PART
        glyphs.append((glyph, at, 1000, 0, 0))
    return glyphs


def test_sees_the_glyphs_that_a_ligature_feature_gives_one_for_one_as_alternates() -> None:
    found = arabic_observed.look_letters(in_parts, [LAM, ALEF])
    assert found is not None and found[0] == "kerning"
    assert ((None, LAM, ALEF), LAM_PART, 0) in found[1][1]
    assert ((LAM_PART, ALEF, None), ALEF_PART, 1) in found[1][1]
    assert arabic_observed.look_edges(in_parts, [LAM, ALEF]) == found


def test_sets_each_presentation_form_beside_each_letter_common_character_and_form(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    font: Any = TTFont(MIRZA)
    cmap = font.getBestCmap()
    form = 0xFEEB
    codes = [ALEF, form]
    observed: dict[str, list[Any]] = {}
    observe = arabic_observed.Observations.observe

    def keeping(self: Any, office: str, pool: Any, phase: str, context: Any, seeds: Any) -> Any:
        observed.setdefault(phase, []).extend(seeds)
        return observe(self, office, pool, phase, context, seeds)

    monkeypatch.setattr(arabic_observed.Observations, "observe", keeping)
    arabic_observed.Observations(
        str(MIRZA), codes, {code: font.getGlyphID(cmap[code]) for code in codes}
    )
    letters = set(observed["letters"])
    assert {(form, ALEF), (ALEF, form), (form, form), (form, PERIOD), (PERIOD, form)} <= letters


def test_leaves_out_a_character_sharing_a_glyph_outside_arabic_or_drawn_too_wide() -> None:
    noto: Any = TTFont(MIRZA)
    office: Any = TTFont(MIRZA)
    for table in office["cmap"].tables:
        if table.isUnicode():
            table.cmap[0xFD3E] = table.cmap[0x28]
    pen = TTGlyphPen(None)
    for point in ((0, 0), (0, 100), (20, 100), (20, 0)):
        (pen.lineTo if point != (0, 0) else pen.moveTo)(point)
    pen.closePath()
    office["glyf"][office.getBestCmap()[0x062A]] = pen.glyph()
    kept, left_out = arabic_observed.drawn_codes(office, noto, [ALEF, 0x062A, 0xFD3E])
    assert kept == [ALEF]
    assert sorted(left_out.values()) == [1, 1]


def plain_beside_tatweel(shaper: Any) -> Any:
    """The plain form of the letter at `at` of a text of two joining letters, beside a tatweel."""
    return lambda text, at: shaper.cluster(
        [text[0], TATWEEL] if at == 0 else [TATWEEL, text[1]], at, at
    )


def test_keeps_both_glyphs_of_one_shape_that_the_base_splits_in_two(tmp_path: Path) -> None:
    noto = arabic_forms.Shaper(str(NOTO))
    plain = plain_beside_tatweel(noto)
    for alef in (ALEF, 0x0625):
        assert arabic_observed.split_shape(noto, plain, [LAM, alef], 0)
        assert arabic_observed.split_shape(noto, plain, [LAM, alef], 1)
    # Mirza's initial heh with an alternate before a final dal that keeps its plain form.
    with_alternates(tmp_path / "alternates.ttf")
    mirza = arabic_forms.Shaper(str(tmp_path / "alternates.ttf"))
    text = [HEH, DAL]
    assert mirza.cluster(text, 0, 0) != plain_beside_tatweel(mirza)(text, 0)
    assert not arabic_observed.split_shape(mirza, plain_beside_tatweel(mirza), text, 0)


def test_joins_a_ligature_whatever_marks_stand_between_its_letters_where_its_variants_agree() -> (
    None
):
    lam_lam_heh, alef_lam_lam_heh, lam_alef = (LAM, LAM, HEH), (ALEF, LAM, LAM, HEH), (LAM, ALEF)
    variants: Any = collections.defaultdict(collections.Counter)
    # Lam, lam and heh take one glyph for marks after either lam, alef before them another.
    variants[(lam_lam_heh, 1, 1)][20] += 3
    variants[(lam_lam_heh, 2, 2)][20] += 1
    variants[(alef_lam_lam_heh, 2, 1)][21] += 1
    variants[(alef_lam_lam_heh, 3, 1)][21] += 1
    # Lam with alef takes a glyph for a mark after lam that it skips otherwise.
    variants[(lam_alef, 1, 1)][22] += 1
    seen: Any = types.SimpleNamespace(
        variants=variants,
        skipping={lam_alef},
        ligatures={
            lam_lam_heh: (10, "liga"),
            alef_lam_lam_heh: (11, "liga"),
            lam_alef: (12, "rlig"),
        },
        # A mark after alef alone keeps it apart, as lam, lam and heh join first; with a mark after
        # a lam too, the four letters take their variant.
        apart_places={(alef_lam_lam_heh, 1)},
        apart_glyphs={(alef_lam_lam_heh, 1): {21}},
    )
    assert arabic_observed.marks_anywhere(seen) == {lam_lam_heh: 20, alef_lam_lam_heh: 21}
    # Letters apart there also with a mark after a lam, or with no ligature after alef to explain
    # them, keep the four letters out.
    seen.apart_glyphs = {(alef_lam_lam_heh, 1): {21, None}}
    assert arabic_observed.marks_anywhere(seen) == {lam_lam_heh: 20}
    seen.apart_glyphs = {(alef_lam_lam_heh, 1): {21}}
    del seen.ligatures[lam_lam_heh]
    seen.ligatures[lam_lam_heh] = ((10, 13), "liga")
    assert arabic_observed.marks_anywhere(seen) == {}
    # Another glyph at another place leaves a ligature out.
    seen.ligatures[lam_lam_heh] = (10, "liga")
    variants[(lam_lam_heh, 2, 1)][23] += 5
    assert arabic_observed.marks_anywhere(seen) == {alef_lam_lam_heh: 21}


def test_sees_marks_where_a_ligatures_letters_stay_apart_with_marks_at_another_place() -> None:
    word, mark, other, joined = [ALEF, LAM, LAM, HEH], 0x0610, 0x064E, 30

    def shape(text: list[int], features: dict[str, bool] | None = None) -> list[tuple[int, ...]]:
        """A face that joins alef, lam, lam and heh as one glyph when a mark follows the first lam,
        whose marks take its cluster, as HarfBuzz gives them, and places each mark 7 units up;
        other letters are their code points, in the visual order."""
        letters = [code for code in text if code not in (mark, other)]
        after_lam = text[text.index(LAM) + 1 :][:1] if LAM in text else []
        inside = after_lam in ([mark], [other])
        glyphs: list[tuple[int, ...]] = []
        for at, code in enumerate(text):
            if code in (mark, other):
                glyphs.append((code, 0 if letters == word and inside else at, 0, 0, 7))
            elif not (letters == word and inside):
                glyphs.append((code, at, 1000, 0, 0))
            elif at == 0:
                glyphs.append((joined, 0, 3000, 0, 0))
        return glyphs[::-1]

    found = arabic_observed.look_apart(shape, [], word, [], 1, [mark], (2, [other]))
    assert found is not None
    text, start, end, skip, count, glyph, placed = found
    assert (text, start, end, skip, count, glyph) == (
        [ALEF, mark, LAM, other, LAM, HEH],
        0,
        6,
        0,
        1,
        joined,
    )
    assert placed == [(mark, 0, 0, 0, 7)]
    # The marks after the second lam come after those of the other place in the text.
    found = arabic_observed.look_apart(shape, [], word, [], 3, [mark], (2, [other]))
    assert found is not None and found[3:5] == (1, 1) and found[6] == [(mark, 0, 0, 0, 7)]
    # Without a mark after the first lam, the letters stay apart.
    assert arabic_observed.look_apart(shape, [], word, [], 1, [mark], (3, [other])) is None
    # Hamza above makes alef another letter, so it says nothing of the ligature.
    seed = (tuple(word), [], word, [], 1, 0x0654, (2, [other]))
    assert list(arabic_observed.apart_seen(shape, None, seed)) == []
    seed = (tuple(word), [], word, [], 1, mark, (2, [other]))
    assert [found[:2] for found in arabic_observed.apart_seen(shape, None, seed)] == [
        (tuple(word), 1)
    ]


def test_sees_whether_a_number_signs_digits_take_their_forms_with_a_mark_after_the_sign() -> None:
    sign, one, two, fatha, kasra = 0x06DD, 0x0661, 0x0662, 0x064E, 0x0650
    small = {one: 1, two: 2}

    def shaper(skipping: set[int]) -> Any:
        """A face that draws each digit after the sign small (its glyph 1 or 2), and each other
        character as its code point, one cluster for each, in the visual order, as the step's
        shaper gives them; a mark of `skipping` between the sign and the digit leaves the digit
        small."""

        def shape(text: list[int]) -> list[tuple[int, ...]]:
            glyphs: list[tuple[int, ...]] = []
            for at, code in enumerate(text):
                before = [c for c in text[:at] if c not in skipping]
                drawn = small[code] if code in small and before[-1:] in ([sign], [code]) else code
                glyphs.append((drawn, at, 0, 0, 0))
            return glyphs[::-1]

        return shape

    outputs = {one: [[sign], [1]], two: [[sign], [2]]}
    assert arabic_observed.skips_marks(shaper({fatha, kasra}), sign, 1, outputs, [fatha, kasra])
    # A face that draws the digit full size after one of the marks does not skip them.
    assert not arabic_observed.skips_marks(shaper({fatha}), sign, 1, outputs, [fatha, kasra])
    assert not arabic_observed.skips_marks(shaper({fatha, kasra}), sign, 1, outputs, [])


HAMZA, FATHATAN, JOINED = 0x0654, 0x064B, 3417
ROOM = {0x0628: 300, 0x062C: 100}


def joining_marks(
    text: list[int], features: dict[str, bool] | None = None
) -> list[tuple[int, ...]]:
    """A face that draws hamza with fathatan as one glyph, with substitutions on, and places the
    first mark on a letter at ROOM across and 100 up; a mark after that glyph stands 200 across
    and 590 up from it, and a glyph after any other mark 15 back and 640 up from the mark."""
    glyphs: list[tuple[int, ...]] = [(text[0], 0, 1000, 0, 0)]
    marks = [(code, at) for at, code in enumerate(text[1:], 1)]
    for at in range(len(marks) - 1):
        if features is None and [code for code, _ in marks[at : at + 2]] == [HAMZA, FATHATAN]:
            marks[at : at + 2] = [(JOINED, marks[at][1])]
            break
    x, y = ROOM[text[0]], 100
    for index, (code, at) in enumerate(marks):
        if index and marks[index - 1][0] == JOINED:
            x, y = x + 200, y + 590
        elif index:
            x, y = x - 15, y + 640
        glyphs.append((code, at, 0, x, y))
    return glyphs[::-1]


def test_stacks_a_mark_on_a_pair_of_marks_that_the_face_draws_as_one_glyph() -> None:
    hamza, fathatan, mark, joined, room, shape = (
        HAMZA,
        FATHATAN,
        0x0610,
        JOINED,
        ROOM,
        joining_marks,
    )
    sequences = {
        (hamza, fathatan): collections.Counter({(joined,): 2}),
        (fathatan, hamza): collections.Counter({(fathatan, hamza): 2}),
    }
    codes = {(hamza, fathatan): {(hamza, fathatan)}, (fathatan, hamza): {(fathatan, hamza)}}
    triples = arabic_observed.joined_triples(sequences, codes, [fathatan, mark])
    assert triples == sorted(
        [
            (fathatan, hamza, fathatan),
            (hamza, fathatan, fathatan),
            (hamza, fathatan, mark),
            (mark, hamza, fathatan),
        ]
    )
    seen: Any = types.SimpleNamespace(
        stack_cases=collections.defaultdict(list),
        mark_texts=[],
        mark_offsets={(letter, mark): collections.Counter({(553, -10): 1}) for letter in room},
        in_pairs=collections.defaultdict(collections.Counter),
        stacked={},
        stacked_by_letter=0,
        ligature_mark_cases=[],
    )
    seen.stack_kind = lambda pair: arabic_observed.Observations.stack_kind(seen, pair)
    for letter in room:
        for (found,) in arabic_observed.joined_stacks_seen(shape, triples, letter):
            arabic_observed.Observations.record_stacks(seen, found)
    arabic_observed.Observations.settle_stacks(seen)
    assert seen.stacked[(joined, mark)] == (200, 590)
    assert seen.stacked[(mark, joined)] == (-15, 640)
    assert len(seen.mark_texts) == len(triples) * len(room)
    # A text in which no two marks give one glyph is not kept.
    found = arabic_observed.look_marks(shape, [], 0x0628, [fathatan, mark, hamza], [])
    arabic_observed.Observations.record_stacks(seen, found)
    assert len(seen.mark_texts) == len(triples) * len(room)


def test_splits_mark_on_mark_lookups_across_second_marks(tmp_path: Path) -> None:
    font: Any = TTFont(MIRZA)
    order, cmap = font.getGlyphOrder(), font.getBestCmap()
    letter = order[arabic_observed.Shaper(str(MIRZA))([0x0628])[0][0]]
    mark_codes = [
        0x0654,
        0x064B,
        0x064C,
        0x064D,
        0x064E,
        0x064F,
        0x0650,
        0x0652,
        0x0656,
        0x0670,
    ]
    assert len(mark_codes) - 1 > arabic_observed.MOST_MKMK_MARKS
    mark_names = [cmap[code] for code in mark_codes]
    first = mark_names[0]
    base_anchors = {(letter, first): (250, 500)}
    stack_anchors = {
        (first, second): (10 * index, 100 + 20 * index)
        for index, second in enumerate(mark_names[1:], 1)
    }
    table = font["GPOS"].table
    start = (len(table.LookupList.Lookup), len(table.FeatureList.FeatureRecord))
    arabic_observed.set_gpos(font, start, ({}, {}, {}), base_anchors, stack_anchors, {}, {})
    arab = next(r.Script for r in table.ScriptList.ScriptRecord if r.ScriptTag == "arab")
    mkmk = next(
        table.FeatureList.FeatureRecord[i].Feature
        for i in arab.DefaultLangSys.FeatureIndex
        if table.FeatureList.FeatureRecord[i].FeatureTag == "mkmk"
    )
    assert len(mkmk.LookupListIndex) == 2
    path = tmp_path / "split-mkmk.ttf"
    font.save(path)
    shape = arabic_observed.Shaper(str(path))
    for index, code in enumerate(mark_codes[1:], 1):
        glyphs = shape([0x0628, mark_codes[0], code])[::-1]
        assert glyphs[1][3:5] == (250, 500)
        assert glyphs[2][3:5] == (250 + 10 * index, 500 + 100 + 20 * index)


def test_switches_a_mark_to_its_contextual_alternate_only_after_triggering_bases(
    tmp_path: Path,
) -> None:
    font: Any = TTFont(MIRZA)
    order, cmap = font.getGlyphOrder(), font.getBestCmap()
    glyph_ids = {name: index for index, name in enumerate(order)}
    alef, beh = cmap[ALEF], cmap[0x0628]
    fatha, damma = cmap[0x064E], cmap[0x064F]
    fatha_alt, damma_alt = cmap[0x064B], cmap[0x064C]
    mark_alt_pairs = {(1, 101): (fatha, fatha_alt), (2, 102): (damma, damma_alt)}
    alt_bases = {101: {alef}, 102: {alef}}
    table = font["GSUB"].table
    lookup = arabic_observed.mark_alternate_lookup(
        glyph_ids, table.LookupList, mark_alt_pairs, alt_bases
    )
    assert lookup is not None
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    arab = next(r.Script for r in table.ScriptList.ScriptRecord if r.ScriptTag == "arab")
    calt = next(
        table.FeatureList.FeatureRecord[i].Feature
        for i in arab.DefaultLangSys.FeatureIndex
        if table.FeatureList.FeatureRecord[i].FeatureTag == "calt"
    )
    calt.LookupListIndex.append(len(table.LookupList.Lookup) - 1)
    calt.LookupCount = len(calt.LookupListIndex)
    path = tmp_path / "mark-alts.ttf"
    font.save(path)
    shape = arabic_observed.Shaper(str(path))

    def names(text: list[int]) -> list[str]:
        return [order[g[0]] for g in reversed(shape(text))]

    assert names([ALEF, 0x064E]) == [alef, fatha_alt]
    assert names([ALEF, 0x064E, 0x064F]) == [alef, fatha_alt, damma_alt]
    assert names([0x0628, 0x064E]) == [beh, fatha]
    assert names([0x0628, 0x064E, 0x064F]) == [beh, fatha, damma]

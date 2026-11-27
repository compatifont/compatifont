"""Tests of the rules with which the Arabic step moves marks."""

import itertools
import multiprocessing
import tempfile
from pathlib import Path
from typing import Any

import pytest
from fontTools.ttLib import TTFont

import arabic_observed

MIRZA = Path(__file__).resolve().parents[2] / "bases" / "mirza-1.0010g" / "Mirza-Regular.ttf"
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
    arabic_observed.set_gpos(font, start, {}, {}, {}, {}, {}, (), moves)
    return font, texts, start


def as_format_3(rules: list[Any], glyph_ids: dict[str, int]) -> list[Any]:
    return [
        arabic_observed.chained("pos", [{name} for name in names], records, glyph_ids)
        for names, records in rules
    ]


def test_rules_by_first_glyph_move_marks_as_one_rule_per_subtable_does(monkeypatch) -> None:
    reference, texts, start = with_moves(as_format_3, monkeypatch)
    expected = shaped(reference, texts)
    arabic_observed.set_gpos(reference, start, {}, {}, {}, {}, {}, ())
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
    arabic_observed.set_gpos(font, start, {}, {}, {}, {}, {}, (), moves)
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

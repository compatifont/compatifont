import pytest

import ink_room


def test_overhangs_measure_ink_past_each_edge():
    # Two glyphs in visual order: the left one's ink starts 5 units before the run, the right
    # one's ink, moved 30 units across, ends 20 units after the run's 200 units of advance.
    placed = [((-5, 90), 0, 100), (None, 0, 0), ((10, 90), 30, 100)]
    assert ink_room.overhangs(placed) == (20, 5)


def test_overhangs_without_ink_are_zero():
    assert ink_room.overhangs([(None, 0, 100)]) == (0, 0)


def test_excesses_count_only_past_the_closed_faces_overhang():
    # Right: 488 against the closed face's -73 counts from 0; left: 12 against 5 is within 10.
    assert ink_room.excesses((488, 12), (-73, 5), 10) == [(488, "right", 488, -73)]
    assert ink_room.excesses((30, 30), (25, 25), 10) == []


def test_joining_takes_arabic_letters_only():
    assert ink_room.joining(0x0641)
    assert not ink_room.joining(0x0640)
    assert not ink_room.joining(0x064E)
    assert not ink_room.joining(0x0041)


class FixedWidths:
    def __init__(self, widths):
        self.widths = widths

    def width(self, text):
        return self.widths[text]


def test_width_changes_are_shares_of_the_closed_faces_width():
    draft = FixedWidths({"a": 110, "b": 90, "c": 5})
    office = FixedWidths({"a": 100, "b": 100, "c": 0})
    assert ink_room.width_changes(draft, office, ["a", "b", "c"]) == pytest.approx([0.1, -0.1])

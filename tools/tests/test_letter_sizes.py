"""Tests of tools/letter_sizes.py on small faces built with fontTools."""

import pytest
from faces import Box, face

import letter_sizes


def letters(
    cap: tuple[int, int], x: tuple[int, int], stem: tuple[int, int]
) -> dict[int, Box | None]:
    """H and x as rectangles of (width, top), l from (left, right) up to H's top, and an empty
    space."""
    return {
        ord("H"): (0, cap[0], 0, cap[1]),
        ord("x"): (0, x[0], 0, x[1]),
        ord("l"): (stem[0], stem[1], 0, cap[1]),
        ord(" "): None,
    }


def test_gives_each_size_in_an_em_of_2048_and_as_a_share_of_the_first_face(tmp_path, capsys):
    first = face(tmp_path / "a.ttf", 2048, letters((900, 1300), (800, 950), (0, 180)))
    second = face(tmp_path / "b.ttf", 1000, letters((500, 714), (400, 536), (10, 108)))
    letter_sizes.main([first, second])
    assert capsys.readouterr().out.splitlines() == [
        "face\tcap\tx-height\tstem",
        "a.ttf\t1300 (100.0 %)\t950 (100.0 %)\t180 (100.0 %)",
        "b.ttf\t1462 (112.5 %)\t1098 (115.6 %)\t201 (111.5 %)",
    ]


def test_refuses_a_letter_without_ink(tmp_path):
    path = face(tmp_path / "a.ttf", 1000, letters((500, 700), (400, 500), (0, 100)))
    with pytest.raises(SystemExit, match="' ' has no ink"):
        letter_sizes.ink(letter_sizes.TTFont(path), " ")

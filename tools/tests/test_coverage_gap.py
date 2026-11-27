"""Tests of tools/coverage_gap.py on small faces built with fontTools."""

from faces import face

import coverage_gap


def empty(*codes: int) -> dict[int, None]:
    return dict.fromkeys(codes)


def test_counts_what_no_base_maps_by_script_and_shared_block(tmp_path, capsys):
    office = face(tmp_path / "office.ttf", 1000, empty(0x41, 0x5D0, 0x5D1, 0x627, 0x2013, 0x301))
    latin = face(tmp_path / "latin.ttf", 1000, empty(0x41))
    arabic = face(tmp_path / "arabic.ttf", 1000, empty(0x627))
    coverage_gap.main([office, latin, arabic])
    assert capsys.readouterr().out.splitlines() == [
        "4 of 6 code points missing",
        "2\tHebrew\tU+05D0..U+05D1",
        "1\tCommon: General Punctuation\tU+2013..U+2013",
        "1\tInherited: Combining Diacritical Marks\tU+0301..U+0301",
    ]


def test_finds_nothing_missing_when_the_bases_map_everything(tmp_path):
    office = face(tmp_path / "office.ttf", 1000, empty(0x41, 0x42))
    base = face(tmp_path / "base.ttf", 1000, empty(0x41, 0x42, 0x43))
    assert coverage_gap.missing(coverage_gap.mapped(office), [coverage_gap.mapped(base)]) == set()

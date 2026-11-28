from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

import ink_overlap


def ink(rng: np.random.Generator, size: np.ndarray, place: np.ndarray) -> ink_overlap.Ink:
    rows, columns = (int(n) for n in size)
    levels = rng.integers(0, 256, (rows, columns), dtype=np.uint8)
    levels[rng.random((rows, columns)) < 0.5] = 0
    return ink_overlap.Ink(levels, int(place[0]), int(place[1]))


def bar(columns: int, left: int) -> ink_overlap.Ink:
    return ink_overlap.Ink(np.full((4, columns), 255, dtype=np.uint8), left, 0)


def float_smallest(ours: ink_overlap.Ink, theirs: ink_overlap.Ink, shifts: range) -> int:
    """The rule in floats, one canvas per shift."""
    areas = {shift: ink_overlap.unshared(ours, theirs, shift) for shift in shifts}
    return min(areas, key=lambda shift: (areas[shift], abs(shift)))


def test_gives_the_area_of_every_shift_in_whole_gray_levels() -> None:
    rng = np.random.default_rng(1)
    for _ in range(100):
        ours = ink(rng, rng.integers(1, 30, 2), rng.integers(-20, 20, 2))
        theirs = ink(rng, rng.integers(1, 30, 2), rng.integers(-20, 20, 2))
        shifts = range(int(rng.integers(-30, 0)), int(rng.integers(1, 30)))
        areas = ink_overlap.level_areas(ours, theirs, shifts)
        for shift, area in zip(shifts, areas.tolist(), strict=True):
            assert area == pytest.approx(255 * ink_overlap.unshared(ours, theirs, shift), rel=1e-5)


def test_chooses_the_shift_that_the_float_areas_choose() -> None:
    rng = np.random.default_rng(2)
    shifts = range(-6, 7)
    for _ in range(300):
        ours = ink(rng, rng.integers(1, 12, 2), np.zeros(2))
        theirs = ink(rng, rng.integers(1, 12, 2), rng.integers(-3, 3, 2))
        assert ink_overlap.smallest(ours, theirs, shifts) == float_smallest(ours, theirs, shifts)


def test_takes_the_smaller_shift_on_a_tie() -> None:
    assert ink_overlap.smallest(bar(2, 0), bar(4, -1), range(-3, 4)) == 0
    assert float_smallest(bar(2, 0), bar(4, -1), range(-3, 4)) == 0


def test_gives_the_whole_ink_of_glyphs_on_rows_apart() -> None:
    low = ink_overlap.Ink(np.full((2, 2), 255, dtype=np.uint8), 0, -10)
    assert ink_overlap.level_areas(bar(2, 0), low, range(-1, 2)).tolist() == [3060] * 3


def box(left: int) -> Glyph:
    pen = TTGlyphPen(None)
    pen.moveTo((left, 0))
    pen.lineTo((left, 700))
    pen.lineTo((left + 300, 700))
    pen.lineTo((left + 300, 0))
    pen.closePath()
    return pen.glyph()


def font(path: Path, left: int, composite: bool) -> str:
    builder = FontBuilder(1000, isTTF=True)
    names = [".notdef", "a", "b", "c"]
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({ord("a"): "a", ord("b"): "b", ord("c"): "c"})
    glyphs = {".notdef": TTGlyphPen(None).glyph(), "a": box(left), "b": box(left), "c": box(200)}
    builder.setupGlyf(glyphs)
    advances = {".notdef": (800, 0), "a": (800, left), "b": (800, left), "c": (800, 200)}
    builder.setupHorizontalMetrics(advances)
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Test", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    builder.save(str(path))
    if composite:
        face = TTFont(str(path))
        component = GlyphComponent()
        component.glyphName, component.x, component.y, component.flags = "a", 0, 0, 0
        face["glyf"]["b"].numberOfContours, face["glyf"]["b"].components = -1, [component]
        face.save(str(path))
    return str(path)


@pytest.mark.parametrize(("jobs", "report"), [(1, ["--report"]), (2, [])])
def test_moves_each_glyph_to_its_best_overlap(
    tmp_path: Path, jobs: int, report: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    office = font(tmp_path / "office.ttf", 100, composite=False)
    (tmp_path / "draft").mkdir()
    draft = font(tmp_path / "draft" / "Face-Regular.ttf", 140, composite=True)
    ink_overlap.main(["apply", str(tmp_path / "out"), office, draft, "--jobs", str(jobs), *report])
    moved = TTFont(str(tmp_path / "out" / "Face-Regular.ttf"))
    moved["glyf"]["a"].recalcBounds(moved["glyf"])
    assert moved["glyf"]["a"].xMin == 100
    assert moved["glyf"]["b"].components[0].x == -40
    assert moved["glyf"]["c"].xMin == 200
    printed = capsys.readouterr().out
    assert "Face-Regular.ttf: 2 moves" in printed
    assert ("more than 2 units from the best shift now 1 of 3" in printed) == bool(report)


def test_measures_the_ink_that_a_draft_leaves_unshared(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    office = font(tmp_path / "office.ttf", 100, composite=False)
    before = font(tmp_path / "before.ttf", 140, composite=False)
    ink_overlap.main(["measure", office, before, office, "--show", "a"])
    printed = capsys.readouterr().out
    assert "Latn: 3 glyphs" in printed
    assert "after better 2, worse 0; after more than 0.01 em from the best shift 0" in printed
    assert "U+0061 Latn -0.000" in printed


def test_needs_the_faces_in_pairs_and_threes(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        ink_overlap.main(["apply", str(tmp_path), "office.ttf"])
    with pytest.raises(SystemExit):
        ink_overlap.main(["measure", "office.ttf", "before.ttf"])


def test_measures_only_the_glyphs_whose_key_the_cache_has_not_seen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # The builds compare byte for byte: fix the `head` table's modified time, which fontTools
    # takes from SOURCE_DATE_EPOCH as every step of a build does, or two builds that fall in
    # different seconds differ.
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1")
    office = font(tmp_path / "office.ttf", 100, composite=False)
    (tmp_path / "draft").mkdir()
    draft = font(tmp_path / "draft" / "Face-Regular.ttf", 140, composite=True)
    ink_overlap.main(["apply", str(tmp_path / "plain"), office, draft])
    monkeypatch.setenv(ink_overlap.CACHE_VARIABLE, str(tmp_path / "cache"))
    measured: list[str] = []
    real = ink_overlap.shifts

    def counted(office: str, draft: str, items: list[tuple[str, int]]) -> Any:
        measured.extend(name for name, _ in items)
        return real(office, draft, items)

    monkeypatch.setattr(ink_overlap, "shifts", counted)
    for out in ("cold", "warm"):
        ink_overlap.main(["apply", str(tmp_path / out), office, draft])
    plain = (tmp_path / "plain" / "Face-Regular.ttf").read_bytes()
    assert (tmp_path / "cold" / "Face-Regular.ttf").read_bytes() == plain
    assert (tmp_path / "warm" / "Face-Regular.ttf").read_bytes() == plain
    assert sorted(measured) == ["a", "b", "c"]
    face = TTFont(draft)
    face["hmtx"]["c"] = (800, 210)
    face.save(draft)
    measured.clear()
    ink_overlap.main(["apply", str(tmp_path / "changed"), office, draft])
    assert measured == ["c"]
    capsys.readouterr()

from pathlib import Path

import pytest
from faces import face

import unsqueezed_fit

# The Office face draws A at the base's own width and B narrower than the squeezed B; the base
# draws both 300 units wide, and its squeezed face 246 units wide. C has no ink in the Office face.
OFFICE = {0x41: (100, 400, 0, 700), 0x42: (100, 300, 0, 700), 0x43: None}
KEPT = {0x41: (100, 400, 0, 700), 0x42: (100, 400, 0, 700), 0x43: (100, 400, 0, 700)}
SQUEEZED = {0x41: (82, 328, 0, 700), 0x42: (82, 328, 0, 700), 0x43: (82, 328, 0, 700)}


def triple(tmp_path: Path) -> list[str]:
    return [
        face(tmp_path / "office.ttf", 1000, OFFICE),
        face(tmp_path / "kept.ttf", 1000, KEPT),
        face(tmp_path / "squeezed.ttf", 1000, SQUEEZED),
    ]


def test_measures_each_glyph_at_its_own_width_and_squeezed(tmp_path: Path) -> None:
    fits = unsqueezed_fit.fits(*triple(tmp_path), None)
    assert [fit.code for fit in fits] == [0x41, 0x42]
    a, b = fits
    assert a.kept == pytest.approx(0, abs=0.01)
    assert a.kept < a.squeezed
    assert b.squeezed < b.kept


def test_prints_the_characters_that_fit_better_at_their_own_width(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    unsqueezed_fit.main([*triple(tmp_path), "--codes", "U+0041,U+0042"])
    printed = capsys.readouterr().out.splitlines()
    assert printed[0] == "office.ttf"
    assert printed[1].startswith("  U+0041\tkept 0.0")
    assert printed[2] == "  1 characters fit better at their own width"


def test_needs_three_faces_for_each_office_face(tmp_path: Path) -> None:
    office, kept, _ = triple(tmp_path)
    with pytest.raises(SystemExit):
        unsqueezed_fit.main([office, kept])
    with pytest.raises(SystemExit):
        unsqueezed_fit.main([*triple(tmp_path), "--codes"])


def test_centers_the_ink_before_the_search_as_the_build_does(tmp_path: Path) -> None:
    # The Office face draws A's ink 500 units right of the base's, beyond the search's 0.1 em.
    office = face(tmp_path / "office.ttf", 1000, {0x41: (600, 900, 0, 700)})
    kept = face(tmp_path / "kept.ttf", 1000, {0x41: (100, 400, 0, 700)})
    squeezed = face(tmp_path / "squeezed.ttf", 1000, {0x41: (82, 328, 0, 700)})
    [fit] = unsqueezed_fit.fits(office, kept, squeezed, None)
    assert fit.kept == pytest.approx(0, abs=0.01)
    assert fit.kept < fit.squeezed


def test_counts_a_glyph_without_ink_as_wholly_unshared() -> None:
    assert unsqueezed_fit.share(unsqueezed_fit.Ink.__new__(unsqueezed_fit.Ink), None) == 1.0

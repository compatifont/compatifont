from pathlib import Path

from faces import face
from fontTools.ttLib import TTFont
from PIL import Image

import borrowed_sheet

INK = (100, 900, 0, 1400)
# The face draws A, n and H itself, borrows À and Ж, and leaves the space empty.
FACE = {
    0x41: INK,
    0x6E: (100, 900, 0, 1000),
    0x48: INK,
    0xC0: (100, 900, 0, 1800),
    0x416: (100, 1000, 0, 1400),
    0x20: None,
}
OFFICE = {0x41: INK, 0xC0: (100, 900, 0, 1700), 0x416: (100, 950, 0, 1400)}
BORROWED = [
    ["u00C0", "00C0", "Lato", "Agrave", "0.9", "0"],
    ["u0416", "0416", "Noto Sans", "uni0416", "0.88", "-5"],
]


def test_takes_the_letter_that_a_character_decomposes_to() -> None:
    def own(code: int) -> bool:
        return code == 0x41

    assert borrowed_sheet.reference(0xC0, own) == 0x41
    assert borrowed_sheet.reference(0x1EA0, own) == 0x41
    assert borrowed_sheet.reference(0x416, own) == ord("H")
    assert borrowed_sheet.reference(0x436, own) == ord("n")
    assert borrowed_sheet.reference(0xE9, own) == ord("n")
    assert borrowed_sheet.reference(0xBD, own) == ord("n")


def test_gives_the_offsets_of_the_ink_from_the_office_box() -> None:
    assert borrowed_sheet.offsets((10, 90, -5, 700), (10, 80, 0, 690)) == "+0 +10 -5 +10"
    assert borrowed_sheet.offsets(None, (10, 80, 0, 690)) == "no ink"


def test_lists_the_borrowed_glyphs_by_character(tmp_path: Path) -> None:
    font = TTFont(face(tmp_path / "Face-Regular.ttf", 2048, FACE))
    rows = borrowed_sheet.rows_of(font, list(reversed(BORROWED)))
    assert [(row.name, row.code, row.reference) for row in rows] == [
        ("u00C0", 0xC0, "u0041"),
        ("u0416", 0x416, "u0048"),
    ]
    assert borrowed_sheet.box(font, "u0020") is None


def test_draws_the_pages(tmp_path: Path) -> None:
    path = face(tmp_path / "Face-Regular.ttf", 2048, FACE)
    office = face(tmp_path / "office.ttf", 2048, OFFICE)
    listed = tmp_path / "Face-Regular.ttf.borrowed.tsv"
    listed.write_text("".join("\t".join(fields) + "\n" for fields in BORROWED))
    written: list[str] = []
    out = str(tmp_path / "sheet")
    borrowed_sheet.main([out, path, office, str(listed), "--per-page", "1"], write=written.append)
    assert written == [f"{out}: 2 borrowed glyphs, 2 pages"]
    image = Image.open(f"{out}-01.png")
    assert image.size == (
        borrowed_sheet.COLUMNS * (borrowed_sheet.LABEL + 4 * borrowed_sheet.EM),
        2 * borrowed_sheet.EM,
    )
    assert image.getextrema() == (0, 255)
    assert Path(f"{out}-02.png").exists()


def test_a_face_without_letters_shows_the_borrowed_glyph_beside_itself(tmp_path: Path) -> None:
    symbols = TTFont(face(tmp_path / "Symbols-Regular.ttf", 2048, {0x2713: INK}))
    listed = [["u2713", "2713", "Noto Sans Symbols 2", "uni2713", "1.0", "0"]]
    rows = borrowed_sheet.rows_of(symbols, listed)
    assert [(row.name, row.reference) for row in rows] == [("u2713", "u2713")]

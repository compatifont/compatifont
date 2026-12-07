"""Tests of tools/build/thai_forms.py on small synthetic faces."""

from pathlib import Path
from typing import Any

import pytest
from faces import rectangle
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont

import thai_forms

THAI_BASE_CODES = {
    "uni0E01": (1200, 0x0E01),
    "uni0E0D": (1704, 0x0E0D),
    "uni0E10": (1139, 0x0E10),
    "uni0E31": (0, 0x0E31),
    "uni0E32": (993, 0x0E32),
    "uni0E33": (993, 0x0E33),
    "uni0E35": (0, 0x0E35),
    "uni0E38": (0, 0x0E38),
    "uni0E39": (0, 0x0E39),
    "uni0E3A": (0, 0x0E3A),
    "uni0E48": (0, 0x0E48),
    "uni0E49": (0, 0x0E49),
    "uni0E4D": (0, 0x0E4D),
}

OFFICE_GSUB = """languagesystem DFLT dflt;
languagesystem thai dflt;
lookup tailless {
  sub [uni0E0D uni0E10]' [uni0E38 uni0E39 uni0E3A] by [alt0E0D alt0E10];
} tailless;
lookup sara_am {
  sub uni0E33 by uni0E4D uni0E32;
} sara_am;
lookup raised {
  sub [uni0E31 uni0E35 uni0E4D uni0E48 uni0E49 alt0E48 alt0E49]
      [uni0E48 uni0E49]' by [alt0E48 alt0E49];
} raised;
feature ccmp {
  script thai;
  lookup tailless;
  lookup sara_am;
  lookup raised;
} ccmp;
"""


def make_font(
    path: Path,
    extra: dict[str, tuple[int, tuple[int, int, int, int]]] | None = None,
    features: str = "",
    em: int = 2048,
) -> Path:
    """Writes a synthetic TrueType face with Thai glyphs and optional alternates/GSUB."""
    extra = extra or {}
    order = [".notdef", *THAI_BASE_CODES, *extra]
    cmap = {code: name for name, (_, code) in THAI_BASE_CODES.items()}
    glyf: dict[str, Any] = {".notdef": rectangle((0, 100, 0, 100)).glyph()}
    hmtx: dict[str, tuple[int, int]] = {".notdef": (500, 0)}
    for name, (adv, _) in THAI_BASE_CODES.items():
        glyf[name] = rectangle((100, 500, 0, 800)).glyph()
        hmtx[name] = (adv, 100)
    for name, (adv, box) in extra.items():
        glyf[name] = rectangle(box).glyph()
        hmtx[name] = (adv, box[0])
    builder = FontBuilder(em, isTTF=True)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(glyf)
    builder.setupHorizontalMetrics(hmtx)
    builder.setupHorizontalHeader(ascent=1800, descent=-400)
    builder.setupNameTable({"familyName": "Test", "styleName": "Regular", "psName": "Test-Regular"})
    builder.setupOS2()
    builder.setupPost()
    font = builder.font
    if features:
        addOpenTypeFeaturesFromString(font, features, tables=["GSUB"])
    font.save(path)
    return path


def test_adds_tailless_sara_am_and_raised_tones_matching_office(tmp_path: Path) -> None:
    office = make_font(
        tmp_path / "office.ttf",
        extra={
            "alt0E0D": (1702, (123, 1500, 0, 1100)),
            "alt0E10": (1190, (82, 1000, 0, 1100)),
            "alt0E48": (0, (-351, -239, 1700, 2000)),
            "alt0E49": (0, (-591, -9, 1700, 2000)),
        },
        features=OFFICE_GSUB,
    )
    make_font(
        tmp_path / "Thai-Regular.ttf",
        extra={
            "uni0E0D.less": (875, (46, 786, 0, 566)),
            "uni0E10.less": (546, (42, 492, 0, 564)),
            "uni0E48.small": (0, (-175, -90, 883, 1063)),
            "uni0E49.small": (0, (-330, -7, 883, 1100)),
        },
        em=1000,
    )
    face = make_font(tmp_path / "Draft-Regular.ttf")
    out = tmp_path / "out"
    thai_forms.main(
        [
            str(out),
            str(office),
            str(face),
            "--font",
            "Noto Sans Thai Looped",
            str(tmp_path / "Thai-{}.ttf"),
            "0.967,0.976,-,-",
        ]
    )
    built = TTFont(out / "Draft-Regular.ttf")
    shape = thai_forms.shaper_of(built)
    assert shape([0x0E0D, 0x0E38]) == ["uni0E0D.less", "uni0E38"]
    assert shape([0x0E0D, 0x0E35, 0x0E38]) == ["uni0E0D.less", "uni0E35", "uni0E38"]
    assert shape([0x0E10, 0x0E38]) == ["uni0E10.less", "uni0E38"]
    assert shape([0x0E33]) == ["uni0E4D", "uni0E32"]
    assert shape([0x0E01, 0x0E35, 0x0E48]) == ["uni0E01", "uni0E35", "uni0E48.small"]
    assert shape([0x0E01, 0x0E38, 0x0E48]) == ["uni0E01", "uni0E38", "uni0E48"]
    assert built["hmtx"].metrics["uni0E0D.less"] == (1702, 123)
    assert built["hmtx"].metrics["uni0E10.less"] == (1190, 82)
    assert built["hmtx"].metrics["uni0E48.small"] == (0, -351)
    assert built["GDEF"].table.GlyphClassDef.classDefs["uni0E48.small"] == thai_forms.MARK_CLASS
    rows = (out / "Draft-Regular.ttf.thai.tsv").read_text().splitlines()
    assert len(rows) == 4
    assert rows[0].startswith("uni0E0D.less\t0E0D\tNoto Sans Thai Looped\tuni0E0D.less\t0.967\t")


def test_appends_to_existing_thai_ccmp_and_handles_plain_office(tmp_path: Path) -> None:
    office = make_font(tmp_path / "office.ttf")
    make_font(tmp_path / "Thai-Regular.ttf", em=1000)
    face = make_font(
        tmp_path / "Draft-Regular.ttf",
        features="languagesystem thai dflt;\nfeature ccmp { sub uni0E01 by uni0E01; } ccmp;\n",
    )
    out = tmp_path / "out"
    thai_forms.main(
        [
            str(out),
            str(office),
            str(face),
            "--font",
            "Noto Sans Thai Looped",
            str(tmp_path / "Thai-{}.ttf"),
            "1.0,1.0,-,-",
        ]
    )
    assert (out / "Draft-Regular.ttf.thai.tsv").read_text() == ""


def test_rejects_bad_factor_lists() -> None:
    with pytest.raises(SystemExit, match="2 factors"):
        thai_forms.factor_for("1.0,1.0", "Regular", "Thai")
    with pytest.raises(SystemExit, match="no factor for Italic"):
        thai_forms.factor_for("1.0,1.0,-,-", "Italic", "Thai")

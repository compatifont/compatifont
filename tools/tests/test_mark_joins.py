import sys
from pathlib import Path

import pytest
from faces import face
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont

import mark_joins

BOX = (0, 100, 0, 100)
LETTERS = (0x41, 0x66, 0x69, 0x76, 0x131, 0x627, 0x644)
MARKS = (0x301, 0x307, 0x323, 0x327)
# Glyphs of ligatures, mapped to code points of private use so that the test faces build them.
LIGATURES = (0xE000, 0xE001, 0xE002, 0xE003)
HEAD = """languagesystem DFLT dflt;
languagesystem latn dflt;
@marks = [u0301 u0307 u0323 u0327];
markClass @marks <anchor 0 0> @all;
table GDEF {
  GlyphClassDef [u0041 u0066 u0069 u0076 u0131 u0627 u0644], [uE000 uE001 uE002 uE003], @marks, ;
} GDEF;
lookup dotless { sub u0069 by u0131; } dotless;
"""
# Draws i without its dot before any of the marks, joins v with a dot below, A with an acute and
# lam with alef, and joins f and i only with no mark between them.
OWN = (
    HEAD
    + """feature ccmp {
  lookup soft { sub u0069' lookup dotless [u0301 u0307 u0323 u0327]; } soft;
  lookup joined {
    sub u0076 u0323 by uE000; sub u0041 u0301 by uE001; sub u0644 u0627 by uE003;
  } joined;
} ccmp;
feature liga { sub u0066 u0069 by uE002; } liga;
feature mark { pos base u0041 <anchor 250 700> mark @all; } mark;
"""
)
# Draws i without its dot before a dot above, also with a cedilla between them, joins only A with
# an acute, and joins f and i also across a mark, with a mark on each part of the ligature.
OFFICE = (
    HEAD
    + """feature ccmp {
  sub u0069' lookup dotless u0307;
  sub u0069' lookup dotless u0327 u0307;
  lookup joined { sub u0041 u0301 by uE001; } joined;
} ccmp;
feature liga { lookupflag IgnoreMarks; sub u0066 u0069 by uE002; } liga;
feature mark {
  pos base u0041 <anchor 250 700> mark @all;
  pos ligature uE002 <anchor 120 700> mark @all ligComponent <anchor 380 650> mark @all;
} mark;
"""
)
TEXTS = (
    [0x69, 0x307],
    [0x69, 0x301],
    [0x69, 0x327, 0x307],
    [0x69, 0x323, 0x307],
    [0x76, 0x323],
    [0x41, 0x301],
    [0x66, 0x301, 0x69],
    [0x66, 0x69],
    [0x66, 0x69, 0x307],
)


def made_face(path: Path, features: str | None) -> str:
    """A test face at `path` with the letters, marks and ligature glyphs, and `features`."""
    found = face(path, 1000, dict.fromkeys((*LETTERS, *MARKS, *LIGATURES), BOX))
    if features is not None:
        font = TTFont(found)
        addOpenTypeFeaturesFromString(font, features)
        font.save(found)
    return found


def office_of(path: str) -> mark_joins.Office:
    font = TTFont(path)
    return mark_joins.Office(mark_joins.Shaper(font), mark_joins.cmap_of(font))


def test_takes_the_office_joins_of_letters_and_marks(tmp_path: Path) -> None:
    font = TTFont(made_face(tmp_path / "face.ttf", OWN))
    office = office_of(made_face(tmp_path / "office.ttf", OFFICE))
    counts = mark_joins.join_as_office(font, office)
    assert (counts.kept, counts.left_out, counts.unseen) == (1, 1, 1)
    assert (counts.lookups_out, counts.substitutions, counts.skipping) == (0, 2, 1)
    # Two parts and four marks, but before a dot above the i loses its dot and joins no f.
    assert counts.ligature_places == 7
    ours = mark_joins.Shaper(font)
    assert [ours.placed(text) for text in TEXTS] == [office.shaper.placed(t) for t in TEXTS]
    assert ours.glyphs([0x644, 0x627]) == ["uE003"]


def test_leaves_out_a_lookup_of_marks_ahead_when_the_office_face_changes_no_letter(
    tmp_path: Path,
) -> None:
    font = TTFont(made_face(tmp_path / "face.ttf", OWN))
    office = office_of(made_face(tmp_path / "office.ttf", HEAD))
    counts = mark_joins.join_as_office(font, office)
    assert (counts.lookups_out, counts.substitutions, counts.skipping) == (1, 0, 0)
    assert mark_joins.Shaper(font).glyphs([0x69, 0x307]) == ["u0069", "u0307"]


def test_stops_when_no_lookup_gives_the_substitutions_a_place(tmp_path: Path) -> None:
    font = TTFont(made_face(tmp_path / "face.ttf", HEAD))
    office = office_of(made_face(tmp_path / "office.ttf", OFFICE))
    with pytest.raises(SystemExit, match="no chained lookup"):
        mark_joins.join_as_office(font, office)


def test_stops_when_no_gpos_takes_the_places_of_marks_on_ligatures(tmp_path: Path) -> None:
    font = TTFont(
        made_face(tmp_path / "face.ttf", HEAD + "feature liga { sub u0066 u0069 by uE002; } liga;")
    )
    flagged = HEAD + "feature liga { lookupflag IgnoreMarks; sub u0066 u0069 by uE002; } liga;"
    office = office_of(made_face(tmp_path / "office.ttf", flagged))
    with pytest.raises(SystemExit, match="no GPOS"):
        mark_joins.join_as_office(font, office)


def test_writes_each_face_with_the_joins_of_its_office_face(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "office").mkdir()
    made_face(tmp_path / "office" / "office.ttf", OFFICE)
    own = made_face(tmp_path / "face.ttf", OWN)
    plain = made_face(tmp_path / "plain.ttf", None)
    out = tmp_path / "out"
    monkeypatch.setattr(
        sys, "argv", ["mark_joins.py", str(out), str(tmp_path / "office"), own, plain]
    )
    mark_joins.main()
    printed = capsys.readouterr().out
    assert "face.ttf: ccmp ligatures kept 1, left out 1, not seen 1" in printed
    assert "plain.ttf: ccmp ligatures kept 0" in printed
    assert mark_joins.Shaper(TTFont(out / "face.ttf")).glyphs([0x69, 0x301]) == ["u0069", "u0301"]


def test_stops_for_a_face_without_its_office_face(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "office").mkdir()
    own = TTFont(made_face(tmp_path / "face.ttf", OWN))
    own["name"].setName("Other", 1, 3, 1, 0x409)
    own.save(tmp_path / "other.ttf")
    arguments = ["mark_joins.py", str(tmp_path / "out"), str(tmp_path / "office")]
    monkeypatch.setattr(sys, "argv", [*arguments, str(tmp_path / "other.ttf")])
    with pytest.raises(SystemExit, match="no Office face"):
        mark_joins.main()

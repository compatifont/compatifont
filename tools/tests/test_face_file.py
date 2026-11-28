"""Tests of tools/build/face_file.py on small faces built with fontTools."""

from pathlib import Path
from typing import Any

from faces import face
from fontTools.ttLib import TTCollection, TTFont

import face_file


def test_reads_the_file_and_number_of_a_face() -> None:
    assert face_file.face_spec("fonts/one.ttf") == ("fonts/one.ttf", -1)
    assert face_file.face_spec("fonts/pair.ttc#1") == ("fonts/pair.ttc", 1)
    assert face_file.face_spec("fonts/a#b.ttf") == ("fonts/a#b.ttf", -1)


def test_opens_a_file_or_a_face_of_a_collection(tmp_path: Path) -> None:
    first = face(tmp_path / "first.ttf", 1000, {0x41: (0, 100, 0, 100)})
    second = face(tmp_path / "second.ttf", 2048, {0x42: (0, 100, 0, 100)})
    collection = TTCollection()
    collection.fonts = [TTFont(first), TTFont(second)]
    collection.save(tmp_path / "pair.ttc")
    single: Any = face_file.open_face(first)
    assert single["head"].unitsPerEm == 1000
    opened: Any = face_file.open_face(f"{tmp_path / 'pair.ttc'}#1", lazy=True)
    assert opened["head"].unitsPerEm == 2048
    assert set(opened.getBestCmap() or {}) == {0x42}

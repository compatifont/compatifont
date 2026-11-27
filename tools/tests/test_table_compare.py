"""Tests of tools/table_compare.py on small faces built in memory."""

import re

import pytest

import table_compare


def face(tables: dict[bytes, bytes]) -> bytes:
    """A face with `tables` and a table directory, its tables stored in the order given."""
    head = (0x10000).to_bytes(4, "big") + len(tables).to_bytes(2, "big") + bytes(6)
    offset = 12 + 16 * len(tables)
    directory, body = b"", b""
    for tag, data in tables.items():
        directory += tag + bytes(4) + (offset + len(body)).to_bytes(4, "big")
        directory += len(data).to_bytes(4, "big")
        body += data
    return head + directory + body


HEAD = bytes(8) + b"\1\2\3\4" + b"rest"


def test_compares_head_without_its_checksum_adjustment():
    other = bytes(8) + b"\x09\x09\x09\x09" + b"rest"
    assert table_compare.differing(face({b"head": HEAD}), face({b"head": other}), []) == []


def test_finds_a_table_that_differs_or_that_one_face_lacks():
    old = face({b"head": HEAD, b"name": b"old", b"glyf": b"same"})
    new = face({b"glyf": b"same", b"head": HEAD[:-1] + b"!", b"name": b"new", b"kern": b""})
    assert table_compare.differing(old, new, []) == ["head", "kern", "name"]
    assert table_compare.differing(old, new, ["name", "kern"]) == ["head"]


def test_prints_whether_two_faces_are_equal(tmp_path, capsys):
    old, new, other = (tmp_path / name for name in ("old.ttf", "new.ttf", "other.ttf"))
    old.write_bytes(face({b"name": b"old", b"glyf": b"same"}))
    new.write_bytes(face({b"name": b"new", b"glyf": b"same"}))
    other.write_bytes(face({b"name": b"old", b"glyf": b"else"}))
    table_compare.main([str(old), str(new), "--except", "name"])
    assert "new.ttf: equal, 2 tables" in capsys.readouterr().out
    with pytest.raises(SystemExit, match=re.escape("other.ttf: 1 tables differ: glyf")):
        table_compare.main([str(old), str(other), "--except", "name"])

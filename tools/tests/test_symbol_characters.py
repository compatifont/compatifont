import hashlib
from pathlib import Path
from typing import Any

import pytest

import symbol_characters

TABLE = """export const dingbats = {
  "SYMBOL": { 65: 913, 225: 12296, 240: 63743, 241: 12297 },
  "WINGDINGS": { 252: 10003, 65: 9996 },
  "WINGDINGS 2": { 32: 32 },
  "WINGDINGS 3": { 33: 11104 },
  "WEBDINGS": { 33: 128375, 34: 913 }
};
"""


def test_takes_every_character_once_with_symbols_changes() -> None:
    assert symbol_characters.characters(TABLE) == [
        32,
        913,
        9996,
        10003,
        0x27E8,
        0x27E9,
        11104,
        128375,
    ]


def test_writes_and_checks_the_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    source = tmp_path / "dingbats.js"
    source.write_text(TABLE)
    out = tmp_path / "characters.txt"
    with pytest.raises(SystemExit, match="SHA-256"):
        symbol_characters.main([str(source), str(out)])
    monkeypatch.setattr(
        symbol_characters, "DINGBATS_SHA256", hashlib.sha256(source.read_bytes()).hexdigest()
    )
    with pytest.raises(SystemExit, match="differs"):
        symbol_characters.main([str(source), str(out), "--check"])
    symbol_characters.main([str(source), str(out)])
    assert capsys.readouterr().out == f"{out}: 8 characters\n"
    lines = out.read_text().splitlines()
    assert lines[0].startswith("# The characters of the symbol maps")
    assert lines[-2:] == ["U+2B60", "U+1F577"]
    symbol_characters.main([str(source), str(out), "--check"])


def test_refuses_a_table_without_a_font_and_no_arguments() -> None:
    with pytest.raises(SystemExit, match="WEBDINGS"):
        symbol_characters.characters(TABLE.replace('"WEBDINGS"', '"OTHER"'))
    with pytest.raises(SystemExit):
        symbol_characters.main([])

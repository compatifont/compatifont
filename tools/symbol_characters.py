"""symbol_characters.py DINGBATS OUT [--check]: the characters of the symbol maps of Symbol,
Wingdings, Wingdings 2, Wingdings 3 and Webdings, the list that Noto Symbols CF holds.

DINGBATS is `dist/dingbats.js` of the npm package `dingbat-to-unicode` 1.0.2 (BSD-2-Clause),
whose table gives the Unicode character of each code of the five fonts; the script checks its
SHA-256. The list takes every character of the table, with three changes for Symbol: its code
0xF0, which the table maps to the private use character U+F8FF, holds no symbol, and its angle
brackets 0xE1 and 0xF1 take the mathematical angle brackets U+27E8 and U+27E9 in place of the CJK
brackets U+3008 and U+3009. It writes OUT, one code point per line in the order of the code
points, under a comment that names the source, or with --check exits with 1 when OUT differs.

`python3 -I -B tools/symbol_characters.py DINGBATS fonts/noto-symbols-cf/characters.txt`
"""

import hashlib
import re
import sys
from collections.abc import Sequence
from pathlib import Path

PACKAGE = "dingbat-to-unicode 1.0.2"
DINGBATS_SHA256 = "5d99a6ab462352f6a6b2c2ce1dd9062821a0c211b41bbe7249bef631df1e05d6"
FONTS = ("SYMBOL", "WINGDINGS", "WINGDINGS 2", "WINGDINGS 3", "WEBDINGS")
# Symbol's codes where the list leaves the table: the code and its character, or None.
SYMBOL_CHANGES = {0xF0: None, 0xE1: 0x27E8, 0xF1: 0x27E9}
HEADER = f"""# The characters of the symbol maps of Symbol, Wingdings, Wingdings 2, Wingdings 3 and
# Webdings: the table of the npm package {PACKAGE} (BSD-2-Clause), with no symbol at
# Symbol's code 0xF0 and the mathematical angle brackets at its codes 0xE1 and 0xF1. Written by
# tools/symbol_characters.py; do not edit by hand.
"""


def tables(text: str) -> dict[str, dict[int, int]]:
    """The table of each font of the package's file: each code with its character."""
    found = {}
    for name, body in re.findall(r'"([A-Z0-9 ]+)":\s*\{([^}]*)\}', text):
        found[name] = {int(code): int(char) for code, char in re.findall(r"(\d+):\s*(\d+)", body)}
    return found


def characters(text: str) -> list[int]:
    """The characters of the five maps, once each, in the order of the code points."""
    found = tables(text)
    missing = [name for name in FONTS if name not in found]
    if missing:
        raise SystemExit(f"the table has no font {', '.join(missing)}")
    symbol = dict(found["SYMBOL"])
    for code, char in SYMBOL_CHANGES.items():
        if char is None:
            symbol.pop(code, None)
        else:
            symbol[code] = char
    found["SYMBOL"] = symbol
    return sorted({char for name in FONTS for char in found[name].values()})


def listed(codes: Sequence[int]) -> str:
    return HEADER + "".join(f"U+{code:04X}\n" for code in codes)


def main(argv: Sequence[str] | None = None) -> None:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) < 2:
        sys.exit(__doc__)
    data = Path(arguments[0]).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != DINGBATS_SHA256:
        sys.exit(f"{arguments[0]}: SHA-256 {digest}, not {DINGBATS_SHA256}")
    text = listed(characters(data.decode("utf-8")))
    out = Path(arguments[1])
    if "--check" in arguments[2:]:
        if not out.exists() or out.read_text() != text:
            sys.exit(f"{out} differs from what the script writes")
        return
    out.write_text(text)
    print(f"{out}: {text.count(chr(10)) - HEADER.count(chr(10))} characters")


if __name__ == "__main__":
    main()

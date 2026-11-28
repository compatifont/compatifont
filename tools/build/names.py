"""The plain spelling of an open font's family name, which its file names and PostScript names
take: the name without spaces, each letter without its accents ("CurunirCF" for "Curunír CF"),
since a PostScript name holds printable ASCII only. Imports nothing outside the standard library,
so that `tools/fonts.py` imports it too.
"""

import unicodedata


def plain(family: str) -> str:
    """`family` without spaces and accents; fails on a letter that has no plain spelling."""
    decomposed = unicodedata.normalize("NFKD", family)
    letters = "".join(c for c in decomposed if not unicodedata.combining(c) and not c.isspace())
    if not letters.isascii() or not letters.isprintable():
        raise SystemExit(f"{family}: a letter without a plain spelling")
    return letters

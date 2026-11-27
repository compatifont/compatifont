"""unmapped.py OUT OFFICE FACE...: leaves unmapped each character of a draft's face whose glyph
has no outline while the Office face's glyph of it has one, so that a program draws the
character with another font rather than with an empty glyph.

OFFICE is the folder of the Office faces, each FACE's found by its family and style. The glyphs
stay; only the character maps lose the characters. Writes each face to OUT under its file name
and prints per face the count of characters left unmapped.

`uv run -q --with fonttools --with freetype-py python3 -I -B unmapped.py OUT OFFICE FACE...`
"""

import os
import sys
from collections.abc import Sequence
from typing import Any

from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import own_vdmx
from borrowed_glyphs import has_outline


def missing(face: TTFont, office: TTFont) -> set[int]:
    """The characters whose glyph in `face` is empty and in `office` has an outline that draws
    ink, so that a space stays mapped also where the Office face draws it with a contour of one
    point."""
    office_cmap = office.getBestCmap() or {}
    return {
        code
        for code, name in (face.getBestCmap() or {}).items()
        if code in office_cmap
        and not has_outline(face, name)
        and has_outline(office, office_cmap[code])
    }


def unmap(face: TTFont, codes: set[int]) -> None:
    cmap: Any = face["cmap"]
    for subtable in cmap.tables:
        for code in codes & set(subtable.cmap):
            del subtable.cmap[code]


def main(argv: Sequence[str]) -> None:
    if len(argv) < 3:
        sys.exit(__doc__)
    out, office_dir, faces = argv[0], argv[1], argv[2:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        face = TTFont(path)
        theirs = office.get(own_vdmx.names(face))
        if theirs is None:
            sys.exit(f"{os.path.basename(path)}: no Office face of its family and style")
        codes = missing(face, theirs)
        unmap(face, codes)
        face.save(os.path.join(out, os.path.basename(path)))
        print(f"{os.path.basename(path)}: {len(codes)} characters left unmapped", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])

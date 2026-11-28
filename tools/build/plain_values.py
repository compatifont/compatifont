"""plain_values.py OUT OFFICE FACE...: the values of step 4 of `build.py` for an Office font without
a `GPOS` table, such as Arial Narrow, in the place of `office_values.py`: each face of a draft takes
the Office face's `gasp` and `VDMX` tables and each glyph's `LTSH` threshold of the Office glyph of
the same character, with `office_values.py`'s own functions. There is no kerning or mark place to
correct: the Office face kerns by its `kern` table alone, which the draft has from `open_draft.py`,
and the draft, as the Office face, has no `GPOS` that places a mark. The Office face of a face is
the one of its family and style (name IDs 1 and 2) in OFFICE.

Writes each face to OUT under its own file name and prints per face the tables taken and the count
of thresholds, never a value of the Office face.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B plain_values.py OUT
OFFICE FACE...`
"""

import os
import sys
from collections.abc import Callable, Sequence

from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import office_values
import own_vdmx


def main(argv: Sequence[str] | None = None, write: Callable[[str], None] = print) -> None:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) < 3:
        sys.exit(__doc__)
    out, folder, faces = arguments[0], arguments[1], arguments[2:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(folder)
    for path in faces:
        font = TTFont(path)
        name = os.path.basename(path)
        theirs = office.get(own_vdmx.names(font))
        if theirs is None:
            sys.exit(f"{name}: no Office face of its family and style in {folder}")
        if "GPOS" in theirs or "GPOS" in font:
            sys.exit(f"{name}: a GPOS table, whose values office_values.py gives")
        office_values.copy_tables(font, theirs)
        thresholds = office_values.set_ltsh(font, theirs)
        font.save(os.path.join(out, name))
        taken = ", ".join(tag for tag in office_values.COPIED if tag in theirs)
        write(f"{name}: {taken} taken; {thresholds} LTSH thresholds")


if __name__ == "__main__":
    main()

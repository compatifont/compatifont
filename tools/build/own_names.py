"""own_names.py OUT OFFICE FAMILY FACE...: gives each face of a draft that carries an Office font's
names (open_draft.py --as-office) the open font's own names and version, as `open_draft.py
--release 1` names a build: the family FAMILY (the recipe's font, such as Arimo CF), the
PostScript name FAMILY-STYLE without spaces, and the version string "Version V.1" with V the
version of the Office face of the same family and style in OFFICE (the Office font folder), so
that a layout takes it as that face when its font choice lists the family as exact. Everything
but the names and the `head` revision stays. Writes FAMILY-STYLE.ttf into OUT and prints each
file's names and version.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B tools/build/own_names.py OUT OFFICE FAMILY FACE...`
"""
import os
import sys

from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_draft  # noqa: E402
import own_vdmx  # noqa: E402

RELEASE = 1


def main(argv):
    if len(argv) < 5:
        sys.exit(__doc__)
    out, office_dir, own, faces = argv[1], argv[2], argv[3], argv[4:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        font = TTFont(path)
        family, style = own_vdmx.names(font)
        if (family, style) not in office:
            sys.exit(f"{os.path.basename(path)}: no Office face of its family and style in {office_dir}")
        style_name = font["name"].getDebugName(2).strip()
        postscript = f"{own.replace(' ', '')}-{style_name.replace(' ', '')}"
        open_draft.set_names(font, own, style_name, postscript, own)
        version = open_draft.office_version(office[(family, style)])
        open_draft.set_version(font, version, RELEASE, postscript)
        font.save(os.path.join(out, f"{postscript}.ttf"))
        print(f"{os.path.basename(path)}: {own} {style_name}, {postscript}, {font['name'].getDebugName(5)}")


if __name__ == "__main__":
    main(sys.argv)

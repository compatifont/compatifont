"""own_names.py OUT OFFICE FAMILY FACE...: gives each face of a draft that carries an Office font's
names (open_draft.py --as-office) the open font's own names and version, as `open_draft.py
--release 1` names a build: the family FAMILY (the recipe's font, such as Arimo CF), the
PostScript name FAMILY-STYLE without spaces and accents (`names.plain`), and the version string
"Version V.1" with V the highest version of the Office faces of the same family in OFFICE (the
Office font folder), the same for every face, since one family has one version: for Arial's
"Version 7.06", "Version 7.06.1"; for Cambria, whose Regular is 6.99 and whose other faces are
6.98, "Version 6.99.1" in every face. Everything but the names and the `head` revision stays.
Writes FAMILY-STYLE.ttf into OUT and prints each file's names and version.

`OWN` maps each Office family, in lower case, to the open family that takes its place, from the
recipes beside the tools (`fonts/*/recipe.toml`, their `office` and `font`), so that a later
step finds the Office face of a face that carries the open font's names.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B
tools/build/own_names.py OUT OFFICE FAMILY FACE...`
"""

import glob
import os
import sys
import tomllib
from collections.abc import Sequence
from typing import Any

from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names
import open_draft
import own_vdmx

RELEASE = 1
RECIPES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fonts")


def own_families(recipes: str = RECIPES) -> dict[str, str]:
    """The open family of each Office family (in lower case, as `own_vdmx.names` gives it), from
    the recipes in the folders of `fonts`."""
    found = {}
    for path in sorted(glob.glob(os.path.join(recipes, "*", "recipe.toml"))):
        with open(path, "rb") as file:
            recipe = tomllib.load(file)
        if "office" in recipe:
            found[recipe["office"].lower()] = recipe["font"]
    return found


OWN = own_families()


def family_versions(office: dict[tuple[str, str], Any]) -> dict[str, str]:
    """The highest version (`open_draft.office_version`) of the faces of each family of
    `office`."""
    found: dict[str, str] = {}
    for (family, _), face in office.items():
        version = open_draft.office_version(face)
        if family not in found or number(version) > number(found[family]):
            found[family] = version
    return found


def number(version: str) -> tuple[int, ...]:
    """A version such as 6.99 as numbers, for comparison."""
    return tuple(int(part) for part in version.split("."))


def main(argv: Sequence[str]) -> None:
    if len(argv) < 5:
        sys.exit(__doc__)
    out, office_dir, own, faces = argv[1], argv[2], argv[3], argv[4:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    versions = family_versions(office)
    for path in faces:
        font: Any = TTFont(path)
        family, style = own_vdmx.names(font)
        if (family, style) not in office:
            sys.exit(
                f"{os.path.basename(path)}: no Office face of its family and style in {office_dir}"
            )
        style_name = font["name"].getDebugName(2).strip()
        postscript = f"{names.plain(own)}-{style_name.replace(' ', '')}"
        open_draft.set_names(font, own, style_name, postscript, own)
        version = versions[family]
        open_draft.set_version(font, version, RELEASE, postscript)
        font.save(os.path.join(out, f"{postscript}.ttf"))
        version_string = font["name"].getDebugName(5)
        print(f"{os.path.basename(path)}: {own} {style_name}, {postscript}, {version_string}")


if __name__ == "__main__":
    main(sys.argv)

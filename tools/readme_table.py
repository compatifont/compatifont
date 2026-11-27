"""readme_table.py [ROOT]: the README's table of what each font's maker or a known list claims
and what the checks measured, from the descriptions in ROOT/fonts and the checks in ROOT/checks.

One row per check, in the order of the check files: the described font and version, the font it
replaces with its version (and its one subfamily when the check matched only one), the claim of
the description's entries for that family whose basis is `maker` or `list` (equal advance widths,
or the items that they name), and the measured advance widths: equal, or how many of the compared
places differ and in which scripts. Prints the table as Markdown.

`python3 -I -B tools/readme_table.py [ROOT]`
"""

import glob
import os
import sys
import tomllib
from collections.abc import Sequence
from typing import Any

WIDTHS = "hmtx.advanceWidth"
SCRIPTS = {
    "Arab": "Arabic",
    "Armn": "Armenian",
    "Bopo": "Bopomofo",
    "Copt": "Coptic",
    "Cyrl": "Cyrillic",
    "Grek": "Greek",
    "Hebr": "Hebrew",
    "Latn": "Latin",
    "Zinh": "combining marks",
    "Zyyy": "common signs",
    "Zzzz": "unassigned",
}
ITEMS = {"GPOS.kern": "kerning", WIDTHS: "widths"}


def load(path: str) -> dict[str, Any]:
    with open(path, "rb") as file:
        return tomllib.load(file)


def claim(description: dict[str, Any], family: str) -> str:
    """What the entries for `family` whose basis is `maker` or `list` claim."""
    said = []
    for entry in description.get("compatible_with", []):
        if entry["family_name"] != family or entry["basis"] not in ("maker", "list"):
            continue
        for item, result in entry.get("items", {}).items():
            name = ITEMS.get(item, item)
            said.append(f"equal {name}" if result == "equal" else f"{name} {result}")
    return ", ".join(dict.fromkeys(said)) or "no claim"


def measured(check: dict[str, Any]) -> str:
    """The measured advance widths of a check."""
    widths = check["items"][WIDTHS]
    compared, differing = widths["compared"], widths["differing"]
    if not differing:
        return f"equal in all {compared:,} places"
    scripts = [
        SCRIPTS.get(code, code)
        for code, result in widths.get("scripts", {}).items()
        if result != "equal"
    ]
    where = f": {', '.join(scripts)}" if scripts else ""
    return f"differ in {differing:,} of {compared:,} places{where}"


def row(check: dict[str, Any], description: dict[str, Any]) -> str:
    described, matched = check["described"], check["matched"]
    replaces = f"{matched['family_name']} {matched['version']}"
    if len(matched["fonts"]) == 1:
        replaces += f" ({matched['fonts'][0]['subfamily_name']} only)"
    font = f"{described['family_name']} {described['version']}"
    return (
        f"| {font} | {replaces} | {claim(description, matched['family_name'])} | "
        f"{measured(check)} |"
    )


def table(root: str) -> list[str]:
    descriptions = {}
    for path in glob.glob(os.path.join(root, "fonts", "*.toml")):
        description = load(path)
        descriptions[description["family_name"]] = description
    lines = ["| Font | Replaces | Claimed | Measured advance widths |", "|---|---|---|---|"]
    for path in sorted(glob.glob(os.path.join(root, "checks", "*.toml"))):
        check = load(path)
        lines.append(row(check, descriptions[check["described"]["family_name"]]))
    return lines


def main(argv: Sequence[str] | None = None) -> None:
    arguments = list(sys.argv[1:] if argv is None else argv)
    print("\n".join(table(arguments[0] if arguments else ".")))


if __name__ == "__main__":
    main()

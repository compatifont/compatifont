"""readme_table.py [ROOT] [--write]: the README's two tables, from the descriptions in ROOT/fonts,
the checks in ROOT/checks, the recipes and the drafts' records.

- `fonts`: one row for each font that this repository builds (each font with a recipe, in
  `fonts/<font>/` or `recipes/<font>/`): its name linked to its folder (or to its description
  while it has no folder), the font that it replaces with its version, its base with the base's
  release, its license, and its state: the last draft whose record names it, not released.
- `widths`: one row per check, in the order of the check files: the described font and version,
  linked to its folder or description when this repository builds it and else to its homepage,
  the font it replaces with its version (and its one subfamily when the check matched only one),
  the claim of the description's entries for that family whose basis is `maker` or `list` (equal
  advance widths, or the items that they name), and the measured advance widths: equal, or how
  many of the compared places differ and in which scripts.

Prints both tables; with `--write`, puts each into ROOT/README.md between the lines
`<!-- readme_table.py: NAME -->` and `<!-- readme_table.py: end -->`.

`python3 -I -B tools/readme_table.py [ROOT] [--write]`
"""

import argparse
import glob
import os
import re
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

WIDTHS = "hmtx.advanceWidth"
SCRIPTS = {
    "Arab": "Arabic", "Armn": "Armenian", "Bopo": "Bopomofo", "Copt": "Coptic",
    "Cyrl": "Cyrillic", "Grek": "Greek", "Hebr": "Hebrew", "Latn": "Latin",
    "Zinh": "combining marks", "Zyyy": "common signs", "Zzzz": "unassigned",
}  # fmt: skip
ITEMS = {"GPOS.kern": "kerning", WIDTHS: "widths"}
MARK = "<!-- readme_table.py: {} -->"
END = MARK.format("end")


def load(path: str) -> dict[str, Any]:
    with open(path, "rb") as file:
        return tomllib.load(file)


@dataclass(frozen=True)
class Font:
    """A description, with the link of its name and, for a font built here, its recipe."""

    description: dict[str, Any]
    link: str
    recipe: dict[str, Any] | None
    key: str


def recipe_of(root: str, key: str) -> dict[str, Any] | None:
    for folder in ("fonts", "recipes"):
        path = os.path.join(root, folder, key, "recipe.toml")
        if os.path.exists(path):
            return load(path)
    return None


def fonts_of(root: str) -> dict[str, Font]:
    """Every description of ROOT/fonts, as a single file or as the folder's compatifont.toml, by
    its family name."""
    found = {}
    paths = glob.glob(os.path.join(root, "fonts", "*.toml"))
    paths += glob.glob(os.path.join(root, "fonts", "*", "compatifont.toml"))
    for path in paths:
        description = load(path)
        folder = os.path.relpath(os.path.dirname(path), root)
        if os.path.basename(path) == "compatifont.toml":
            key, link = os.path.basename(folder), f"{folder}/"
        else:
            key = os.path.splitext(os.path.basename(path))[0]
            link = os.path.relpath(path, root)
        recipe = recipe_of(root, key)
        link = link if recipe else description.get("homepage", link)
        found[description["family_name"]] = Font(description, link, recipe, key)
    return found


def named(font: Font) -> str:
    description = font.description
    return f"[{description['family_name']} {description['version']}]({font.link})"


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


def row(check: dict[str, Any], font: Font) -> str:
    matched = check["matched"]
    replaces = f"{matched['family_name']} {matched['version']}"
    if len(matched["fonts"]) == 1:
        replaces += f" ({matched['fonts'][0]['subfamily_name']} only)"
    return (
        f"| {named(font)} | {replaces} | {claim(font.description, matched['family_name'])} | "
        f"{measured(check)} |"
    )


def widths_table(root: str, fonts: dict[str, Font]) -> list[str]:
    lines = ["| Font | Replaces | Claimed | Measured advance widths |", "|---|---|---|---|"]
    for path in sorted(glob.glob(os.path.join(root, "checks", "*.toml"))):
        check = load(path)
        lines.append(row(check, fonts[check["described"]["family_name"]]))
    return lines


def last_draft(root: str, family: str) -> int | None:
    """The number of the last draft whose record names `family`."""
    numbers = []
    for path in glob.glob(os.path.join(root, "drafts", "*", "BUILD.toml")):
        if any(font["font"] == family for font in load(path).get("fonts", [])):
            numbers.append(int(os.path.basename(os.path.dirname(path))))
    return max(numbers, default=None)


def fonts_table(root: str, fonts: dict[str, Font]) -> list[str]:
    lines = ["| Font | Replaces | Base | License | State |", "|---|---|---|---|---|"]
    built = sorted((font for font in fonts.values() if font.recipe), key=lambda font: font.key)
    for font in built:
        recipe: dict[str, Any] = font.recipe or {}
        name = f"[{font.description['family_name']}]({font.link})"
        replaces = f"{recipe['office']} {recipe['office_version']}"
        base = f"{recipe['base']['name']} ({recipe['base']['release']})"
        draft = last_draft(root, font.description["family_name"])
        state = f"draft {draft}, not released" if draft is not None else "no draft yet"
        license_ = font.description["spdx_license"]
        lines.append(f"| {name} | {replaces} | {base} | {license_} | {state} |")
    return lines


def tables(root: str) -> dict[str, list[str]]:
    fonts = fonts_of(root)
    return {"fonts": fonts_table(root, fonts), "widths": widths_table(root, fonts)}


def written(text: str, name: str, lines: list[str]) -> str:
    """`text` with the lines between the marks of `name` replaced by `lines`."""
    pattern = re.compile(re.escape(MARK.format(name)) + r"\n.*?" + re.escape(END), re.S)
    if not pattern.search(text):
        raise SystemExit(f"README.md has no mark {MARK.format(name)}")
    block = "\n".join([MARK.format(name), *lines, END])
    return pattern.sub(lambda _: block, text)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--write", action="store_true")
    arguments = parser.parse_args(argv)
    found = tables(arguments.root)
    if not arguments.write:
        print("\n\n".join("\n".join(lines) for lines in found.values()))
        return
    path = os.path.join(arguments.root, "README.md")
    with open(path) as file:
        text = file.read()
    for name, lines in found.items():
        text = written(text, name, lines)
    with open(path, "w") as file:
        file.write(text)


if __name__ == "__main__":
    main()

"""readme_table.py [ROOT] [--write]: the README's two tables and its covers, from the folders of
ROOT/fonts: each font's description `compatifont.toml`, its checks in `checks/` and, for a font
that this repository builds, its recipe, its cover and the record `BUILD.toml` of its last build.

- `fonts`: one row for each font that this repository builds (each folder with a `recipe.toml`):
  its name linked to its folder, the font that it replaces with its version, its base with the
  base's release, its license, and its state: the draft of its last build, not released.
- `widths`: one row per check, in the order of the checks' file names: the described font and
  version, linked to its folder when this repository builds it and else to its homepage,
  the font it replaces with its version (and its one subfamily when the check matched only one),
  the claim of the description's entries for that family whose basis is `maker` or `list` (equal
  advance widths, or the items that they name), and the measured advance widths: equal, or how
  many of the compared places differ and in which scripts.
- `covers`: the cover `cover.svg` of each font that this repository builds, linked to its folder.

Prints the tables and the covers; with `--write`, puts each into ROOT/README.md between the lines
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


def fonts_of(root: str) -> dict[str, Font]:
    """The description of each font folder of ROOT/fonts, by its family name."""
    found = {}
    for path in glob.glob(os.path.join(root, "fonts", "*", "compatifont.toml")):
        description = load(path)
        folder = os.path.dirname(path)
        recipe_path = os.path.join(folder, "recipe.toml")
        recipe = load(recipe_path) if os.path.exists(recipe_path) else None
        link = f"{os.path.relpath(folder, root)}/" if recipe else description["homepage"]
        key = os.path.basename(folder)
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
    paths = glob.glob(os.path.join(root, "fonts", "*", "checks", "*.toml"))
    for path in sorted(paths, key=os.path.basename):
        check = load(path)
        lines.append(row(check, fonts[check["described"]["family_name"]]))
    return lines


def last_draft(root: str, key: str) -> int | None:
    """The draft of the last build of the font of `fonts/<key>`, from the command of its record."""
    path = os.path.join(root, "fonts", key, "BUILD.toml")
    if not os.path.exists(path):
        return None
    found = re.search(r"--draft (\d+)", load(path)["command"])
    return int(found.group(1)) if found else None


def fonts_table(root: str, fonts: dict[str, Font]) -> list[str]:
    lines = ["| Font | Replaces | Base | License | State |", "|---|---|---|---|---|"]
    built = sorted((font for font in fonts.values() if font.recipe), key=lambda font: font.key)
    for font in built:
        recipe: dict[str, Any] = font.recipe or {}
        name = f"[{font.description['family_name']}]({font.link})"
        replaces = f"{recipe['office']} {recipe['office_version']}"
        base = f"{recipe['base']['name']} ({recipe['base']['release']})"
        draft = last_draft(root, font.key)
        state = f"draft {draft}, not released" if draft is not None else "no draft yet"
        license_ = font.description["spdx_license"]
        lines.append(f"| {name} | {replaces} | {base} | {license_} | {state} |")
    return lines


def covers(root: str, fonts: dict[str, Font]) -> list[str]:
    lines = []
    for font in sorted((font for font in fonts.values() if font.recipe), key=lambda f: f.key):
        recipe: dict[str, Any] = font.recipe or {}
        if not os.path.exists(os.path.join(root, "fonts", font.key, "cover.svg")):
            continue
        alt = f"{font.description['family_name']}, with the layout of {recipe['office']}"
        lines.append(
            f'<p align="center"><a href="{font.link}"><img src="fonts/{font.key}/cover.svg" '
            f'alt="{alt}" width="880"></a></p>'
        )
    return lines


def tables(root: str) -> dict[str, list[str]]:
    fonts = fonts_of(root)
    return {
        "fonts": fonts_table(root, fonts),
        "covers": covers(root, fonts),
        "widths": widths_table(root, fonts),
    }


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

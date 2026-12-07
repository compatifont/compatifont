"""readme_table.py [ROOT] [--write]: the README's two tables and its covers, from the folders of
ROOT/fonts (the fonts that this repository builds) and ROOT/examples (other makers' fonts): each
font's description `compatifont.toml`, its checks in `checks/` and, for a font that this
repository builds, its recipe and its cover.

- `fonts`: one row for each font that this repository builds (each folder with a `recipe.toml`), in
  the order of ORDER: its name linked to its folder, the font that it replaces (for a recipe of
  kind "merge", the fonts whose symbols it draws), its base with the base's release (each merged
  font), and its license.
- `widths`: one row per check, in the order of the checks' file names: the described font and
  version, linked to its folder when this repository builds it and else to its homepage,
  the font it replaces with its version (and its one subfamily when the check matched only one),
  the claim of the description's entries for that family whose basis is `maker` or `list` (equal
  advance widths, or the items that they name; left empty for fonts built here), and the measured
  advance widths: equal, or how many of the compared places differ and in which scripts.
- `covers`: the cover `cover.svg` of each font that this repository builds, in the same order,
  linked to its folder.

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
PLACES = ("fonts", "examples")
# The order of this repository's fonts in the tables and covers: the fonts that documents use most
# first (the owner, 2026-11-28: "font order follows the representation of fonts in the dataset like
# Arimo Tinos Celeborn symbol one etc"), by the documents that draw the closed font in F-Office's
# font usage data, except Comic Relief CF right after Celeborn CF (the owner, 2026-11-29: "comic
# sans is the most popular font after calibri, order like that in the repo"). Unlisted layout
# fonts come after them by folder name, and symbol-map fonts (recipes without `office`, such as
# Noto Symbols CF) come last.
ORDER = (
    "arimo-cf",
    "tinos-cf",
    "celeborn-cf",
    "comic-relief-cf",
    "caladea-cf",
    "caladea-math-cf",
    "intos-cf",
    "curunir-cf",
    "arimo-narrow-cf",
    "intos-display-cf",
    "gelasio-cf",
    "sindar-cf",
    "arimo-black-cf",
    "tulkas-cf",
    "plumeria-cf",
    "noto-indic-cf",
)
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


def in_places(root: str, *parts: str) -> list[str]:
    """The paths that `parts` match in each font's folder of ROOT/fonts and ROOT/examples."""
    return [path for place in PLACES for path in glob.glob(os.path.join(root, place, "*", *parts))]


def fonts_of(root: str) -> dict[str, Font]:
    """The description of each font folder of ROOT/fonts and ROOT/examples, by its family name."""
    found = {}
    for path in in_places(root, "compatifont.toml"):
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
    claimed = "" if font.recipe else claim(font.description, matched["family_name"])
    return f"| {named(font)} | {replaces} | {claimed} | {measured(check)} |"


def widths_table(root: str, fonts: dict[str, Font]) -> list[str]:
    lines = ["| Font | Replaces | Claimed | Measured advance widths |", "|---|---|---|---|"]
    for path in sorted(in_places(root, "checks", "*.toml"), key=os.path.basename):
        check = load(path)
        lines.append(row(check, fonts[check["described"]["family_name"]]))
    return lines


def base_link(base: dict[str, Any]) -> str:
    """The base's name linked to its source on GitHub, from its release: `OWNER/REPOSITORY
    COMMIT`, or `OWNER/REPOSITORY PATH COMMIT` for a font in one folder of a repository."""
    parts = base["release"].split()
    url = f"https://github.com/{parts[0]}"
    if len(parts) == 3:
        url += f"/tree/main/{parts[1]}"
    return f"[{base['name']}]({url})"


def replaces(recipe: dict[str, Any]) -> str:
    """The font that a recipe's font replaces, or the fonts whose symbols it draws by a map."""
    if "office" in recipe:
        return str(recipe["office"])
    return f"{', '.join(recipe['stands_in_for'])}, by a map of their characters"


def bases(recipe: dict[str, Any]) -> str:
    return ", ".join(base_link(base) for base in recipe.get("merged") or [recipe["base"]])


def published(fonts: dict[str, Font]) -> list[Font]:
    """The fonts that this repository builds, in the order of ORDER, then any other layout font by
    its folder's name, and symbol-map fonts (recipes without `office`) last."""
    built = [font for font in fonts.values() if font.recipe]
    rank = {key: place for place, key in enumerate(ORDER)}
    return sorted(
        built,
        key=lambda font: (
            "office" not in (font.recipe or {}),
            rank.get(font.key, len(ORDER)),
            font.key,
        ),
    )


def fonts_table(fonts: dict[str, Font]) -> list[str]:
    lines = ["| Font | Replaces | Base | License |", "|---|---|---|---|"]
    for font in published(fonts):
        recipe: dict[str, Any] = font.recipe or {}
        name = f"[{font.description['family_name']}]({font.link})"
        license_ = font.description["spdx_license"]
        lines.append(f"| {name} | {replaces(recipe)} | {bases(recipe)} | {license_} |")
    return lines


def covers(root: str, fonts: dict[str, Font]) -> list[str]:
    lines = []
    for font in published(fonts):
        recipe: dict[str, Any] = font.recipe or {}
        if not os.path.exists(os.path.join(root, "fonts", font.key, "cover.svg")):
            continue
        family = font.description["family_name"]
        if "office" in recipe:
            alt = f"{family}, with the layout of {recipe['office']}"
        else:
            alt = f"{family}, for the symbols of {', '.join(recipe['stands_in_for'])}"
        lines.append(
            f'<p align="center"><a href="{font.link}"><img src="fonts/{font.key}/cover.svg" '
            f'alt="{alt}" width="880"></a></p>'
        )
    return lines


def tables(root: str) -> dict[str, list[str]]:
    fonts = fonts_of(root)
    return {
        "fonts": fonts_table(fonts),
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

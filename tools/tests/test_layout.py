"""The repository keeps the layout of AGENTS.md: five folders at the top, and every font in its
folder with its description, a font that this repository builds with all of its files."""

import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOP = {"crates", "fonts", "bases", "tools", "docs"}
BUILT = (
    "compatifont.toml", "recipe.toml", "files/", "BUILD.toml", "SHA256SUMS", "OFL.txt",
    "FONTLOG.txt", "README.md", "cover.svg", "Cargo.toml", "src/lib.rs", "src/files.rs",
)  # fmt: skip


def problems(paths: list[str]) -> list[str]:
    """What the committed files `paths` break of the layout."""
    found = []
    tops = {path.split("/")[0] for path in paths if "/" in path}
    found += [f"{top}/: not a folder of the layout" for top in sorted(tops - TOP)]
    by_font: dict[str, set[str]] = {}
    for path in paths:
        parts = path.split("/")
        if parts[0] != "fonts":
            continue
        if len(parts) == 2:
            found.append(f"{path}: a file of fonts/ outside a font's folder")
            continue
        inside = "/".join(parts[2:])
        by_font.setdefault(parts[1], set()).update([inside, *(f"{part}/" for part in parts[2:-1])])
    for font, inside in sorted(by_font.items()):
        needs = BUILT if "recipe.toml" in inside else ("compatifont.toml",)
        found += [f"fonts/{font}/: no {name}" for name in needs if name not in inside]
    return found


def committed() -> list[str]:
    done = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, check=True, text=True)
    return [path for path in done.stdout.splitlines() if not path.startswith(".")]


def test_the_repository_keeps_the_layout() -> None:
    assert problems(committed()) == []


def test_finds_a_folder_outside_the_layout_and_a_font_that_lacks_a_file() -> None:
    paths = [
        "README.md",
        "drafts/15/BUILD.toml",
        "fonts/loose.toml",
        "fonts/open/checks/a.toml",
        "fonts/built-cf/recipe.toml",
        "fonts/built-cf/compatifont.toml",
        *(f"fonts/built-cf/{name}" for name in BUILT if name not in ("files/", "OFL.txt")),
        "fonts/built-cf/files/BuiltCF-Regular.ttf",
        "fonts/whole-cf/recipe.toml",
        *(f"fonts/whole-cf/{name}" for name in BUILT if name != "files/"),
        "fonts/whole-cf/files/WholeCF-Regular.ttf",
    ]
    assert problems(paths) == [
        "drafts/: not a folder of the layout",
        "fonts/loose.toml: a file of fonts/ outside a font's folder",
        "fonts/built-cf/: no OFL.txt",
        "fonts/open/: no compatifont.toml",
    ]

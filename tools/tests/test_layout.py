"""The repository keeps the layout of AGENTS.md: nine folders at the top, every font that this
repository builds in its folder of fonts/ with all of its files, and every font of another maker in
its folder of examples/ with its description and no recipe."""

import os
import subprocess
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOP = {"crates", "fonts", "examples", "bases", "tools", "docs", "packages", "scripts", "site"}
BUCKET_BUILT = (
    "compatifont.toml", "recipe.toml", "BUILD.toml", "SHA256SUMS", "OFL.txt",
    "FONTLOG.txt", "README.md", "cover.svg",
)  # fmt: skip
BUILT = (
    *BUCKET_BUILT, "files/", "Cargo.toml", "src/lib.rs", "src/files.rs",
)  # fmt: skip
NEEDS = {"fonts": BUILT, "examples": ("compatifont.toml",)}


def is_bucket_font(font: str) -> bool:
    """Whether `fonts/<font>/recipe.toml` declares off-Git HF Bucket binary storage."""
    recipe = os.path.join(ROOT, "fonts", font, "recipe.toml")
    if not os.path.isfile(recipe):
        return False
    with open(recipe, "rb") as file:
        return bool(tomllib.load(file).get("bucket"))


def required_for(place: str, font: str) -> tuple[str, ...]:
    if place == "fonts" and is_bucket_font(font):
        return BUCKET_BUILT
    return NEEDS[place]


def problems(paths: list[str]) -> list[str]:
    """What the committed files `paths` break of the layout."""
    found = []
    tops = {path.split("/")[0] for path in paths if "/" in path}
    found += [f"{top}/: not a folder of the layout" for top in sorted(tops - TOP)]
    by_font: dict[tuple[str, str], set[str]] = {}
    for path in paths:
        parts = path.split("/")
        if parts[0] not in NEEDS:
            continue
        if len(parts) == 2:
            found.append(f"{path}: a file of {parts[0]}/ outside a font's folder")
            continue
        inside = "/".join(parts[2:])
        by_font.setdefault((parts[0], parts[1]), set()).update(
            [inside, *(f"{part}/" for part in parts[2:-1])]
        )
    for (place, font), inside in sorted(by_font.items()):
        found += [
            f"{place}/{font}/: no {name}"
            for name in required_for(place, font)
            if name not in inside
        ]
        if place == "examples" and "recipe.toml" in inside:
            found.append(f"{place}/{font}/: a recipe, which belongs to a font of fonts/")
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
        "examples/open/checks/a.toml",
        "examples/built/compatifont.toml",
        "examples/built/recipe.toml",
        "fonts/open/compatifont.toml",
        "fonts/built-cf/recipe.toml",
        "fonts/built-cf/compatifont.toml",
        *(f"fonts/built-cf/{name}" for name in BUILT if name not in ("files/", "OFL.txt")),
        "fonts/built-cf/files/BuiltCF-Regular.ttf",
        "fonts/whole-cf/recipe.toml",
        *(f"fonts/whole-cf/{name}" for name in BUILT if name != "files/"),
        "fonts/whole-cf/files/WholeCF-Regular.ttf",
    ]
    found = problems(paths)
    assert found[:5] == [
        "drafts/: not a folder of the layout",
        "fonts/loose.toml: a file of fonts/ outside a font's folder",
        "examples/built/: a recipe, which belongs to a font of fonts/",
        "examples/open/: no compatifont.toml",
        "fonts/built-cf/: no OFL.txt",
    ]
    assert "fonts/open/: no recipe.toml" in found
    assert not any("whole-cf" in problem for problem in found)

"""Tests of tools/readme_table.py on a small folder of descriptions, recipes, checks and drafts."""

from pathlib import Path

import pytest

import readme_table

DESCRIPTION = """family_name = "Open"
version = "1.0"
homepage = "https://example.org/open"
spdx_license = "OFL-1.1"
[[compatible_with]]
family_name = "Closed"
basis = "maker"
[compatible_with.items]
"hmtx.advanceWidth" = "equal"
"GPOS.kern" = "differs"
[[compatible_with]]
family_name = "Closed"
basis = "check"
[compatible_with.items]
"hmtx.advanceWidth" = "differs"
"""

BUILT = """family_name = "Built CF"
version = "2.0.1"
spdx_license = "OFL-1.1"
"""

RECIPE = """font = "Built CF"
office = "Closed"
office_version = "2.0"
[base]
name = "Open"
release = "example/open 1.0"
"""

CHECK = """[described]
family_name = "{described}"
version = "1.0"
[matched]
family_name = "Closed"
version = "2.0"
{fonts}
[items."hmtx.advanceWidth"]
compared = {compared}
differing = {differing}
[items."hmtx.advanceWidth".scripts]
Latn = "equal"
Hebr = "{hebrew}"
Xxxx = "{hebrew}"
"""

FONT = '[[matched.fonts]]\nsubfamily_name = "{}"\n'

FONTS_TABLE = [
    "| Font | Replaces | Base | License | State |",
    "|---|---|---|---|---|",
    "| [Built CF]({link}) | Closed 2.0 | Open (example/open 1.0) | OFL-1.1 | {state} |",
]


def repository(root: Path, *, folder: bool) -> None:
    """A repository whose font Built CF has a folder, or a single description and a recipe."""
    for name in ("fonts", "checks"):
        (root / name).mkdir()
    (root / "fonts" / "open.toml").write_text(DESCRIPTION)
    if folder:
        (root / "fonts" / "built-cf").mkdir()
        (root / "fonts" / "built-cf" / "compatifont.toml").write_text(BUILT)
        (root / "fonts" / "built-cf" / "recipe.toml").write_text(RECIPE)
    else:
        (root / "fonts" / "built-cf.toml").write_text(BUILT)
        (root / "recipes" / "built-cf").mkdir(parents=True)
        (root / "recipes" / "built-cf" / "recipe.toml").write_text(RECIPE)
    two = FONT.format("Regular") + FONT.format("Bold")
    (root / "checks" / "a.toml").write_text(
        CHECK.format(described="Open", fonts=two, compared=1200, differing=3, hebrew="differs")
    )
    (root / "checks" / "b.toml").write_text(
        CHECK.format(
            described="Built CF",
            fonts=FONT.format("Italic"),
            compared=10,
            differing=0,
            hebrew="equal",
        )
    )


def test_prints_both_tables(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository(tmp_path, folder=False)
    readme_table.main([str(tmp_path)])
    fonts = [line.format(link="fonts/built-cf.toml", state="no draft yet") for line in FONTS_TABLE]
    assert capsys.readouterr().out.splitlines() == [
        *fonts,
        "",
        "| Font | Replaces | Claimed | Measured advance widths |",
        "|---|---|---|---|",
        "| [Open 1.0](https://example.org/open) | Closed 2.0 | equal widths, kerning differs | "
        "differ in 3 of 1,200 places: Hebrew, Xxxx |",
        "| [Built CF 2.0.1](fonts/built-cf.toml) | Closed 2.0 (Italic only) | no claim | "
        "equal in all 10 places |",
    ]


def test_writes_the_tables_of_a_font_folder_into_the_readme(tmp_path: Path) -> None:
    repository(tmp_path, folder=True)
    for number, fonts in ((1, 'font = "Built CF"'), (2, 'font = "Built CF"'), (3, 'font = "X"')):
        (tmp_path / "drafts" / str(number)).mkdir(parents=True)
        (tmp_path / "drafts" / str(number) / "BUILD.toml").write_text(f"[[fonts]]\n{fonts}\n")
    readme = tmp_path / "README.md"
    readme.write_text(
        "Top\n<!-- readme_table.py: fonts -->\nold\n<!-- readme_table.py: end -->\nMiddle\n"
        "<!-- readme_table.py: widths -->\n<!-- readme_table.py: end -->\nEnd\n"
    )
    readme_table.main([str(tmp_path), "--write"])
    lines = readme.read_text().splitlines()
    fonts = [
        line.format(link="fonts/built-cf/", state="draft 2, not released") for line in FONTS_TABLE
    ]
    assert lines[:6] == [
        "Top",
        "<!-- readme_table.py: fonts -->",
        *fonts,
        "<!-- readme_table.py: end -->",
    ]
    assert lines[6:9] == ["Middle", "<!-- readme_table.py: widths -->", lines[8]]
    assert "| [Built CF 2.0.1](fonts/built-cf/) |" in "\n".join(lines)
    assert lines[-2:] == ["<!-- readme_table.py: end -->", "End"]


def test_refuses_a_readme_without_the_marks(tmp_path: Path) -> None:
    repository(tmp_path, folder=True)
    (tmp_path / "README.md").write_text("no marks\n")
    with pytest.raises(SystemExit, match="no mark"):
        readme_table.main([str(tmp_path), "--write"])

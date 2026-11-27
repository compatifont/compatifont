"""Tests of tools/readme_table.py on a small folder of fonts with descriptions, recipes, checks and
records."""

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
homepage = "https://example.org/built"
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

COVER = (
    '<p align="center"><a href="fonts/built-cf/"><img src="fonts/built-cf/cover.svg" '
    'alt="Built CF, with the layout of Closed" width="880"></a></p>'
)

MARK = "<!-- readme_table.py: {} -->"

FONT = '[[matched.fonts]]\nsubfamily_name = "{}"\n'

FONTS_TABLE = [
    "| Font | Replaces | Base | License | State |",
    "|---|---|---|---|---|",
    "| [Built CF]({link}) | Closed 2.0 | Open (example/open 1.0) | OFL-1.1 | {state} |",
]


def repository(root: Path, *, built: bool) -> None:
    """A repository with the font Open and the font Built CF, each in its folder with a check;
    Built CF with a recipe and, when `built`, the record of its build."""
    for key, description in (("open", DESCRIPTION), ("built-cf", BUILT)):
        (root / "fonts" / key / "checks").mkdir(parents=True)
        (root / "fonts" / key / "compatifont.toml").write_text(description)
    (root / "fonts" / "built-cf" / "recipe.toml").write_text(RECIPE)
    (root / "fonts" / "built-cf" / "cover.svg").write_text("<svg/>")
    if built:
        (root / "fonts" / "built-cf" / "BUILD.toml").write_text(
            'command = "python3 tools/fonts.py build built-cf --draft 2 --epoch 5"\n'
        )
    two = FONT.format("Regular") + FONT.format("Bold")
    (root / "fonts" / "open" / "checks" / "a.toml").write_text(
        CHECK.format(described="Open", fonts=two, compared=1200, differing=3, hebrew="differs")
    )
    (root / "fonts" / "built-cf" / "checks" / "b.toml").write_text(
        CHECK.format(
            described="Built CF",
            fonts=FONT.format("Italic"),
            compared=10,
            differing=0,
            hebrew="equal",
        )
    )


def test_prints_both_tables(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository(tmp_path, built=False)
    readme_table.main([str(tmp_path)])
    fonts = [line.format(link="fonts/built-cf/", state="no draft yet") for line in FONTS_TABLE]
    assert capsys.readouterr().out.splitlines() == [
        *fonts,
        "",
        COVER,
        "",
        "| Font | Replaces | Claimed | Measured advance widths |",
        "|---|---|---|---|",
        "| [Open 1.0](https://example.org/open) | Closed 2.0 | equal widths, kerning differs | "
        "differ in 3 of 1,200 places: Hebrew, Xxxx |",
        "| [Built CF 2.0.1](fonts/built-cf/) | Closed 2.0 (Italic only) | no claim | "
        "equal in all 10 places |",
    ]


def test_writes_the_tables_into_the_readme_with_the_draft_of_the_last_build(
    tmp_path: Path,
) -> None:
    repository(tmp_path, built=True)
    readme = tmp_path / "README.md"
    readme.write_text(
        "Top\n<!-- readme_table.py: fonts -->\nold\n<!-- readme_table.py: end -->\n"
        "<!-- readme_table.py: covers -->\n<!-- readme_table.py: end -->\nMiddle\n"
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
    assert lines[6:9] == [MARK.format("covers"), COVER, "<!-- readme_table.py: end -->"]
    assert lines[9:12] == ["Middle", "<!-- readme_table.py: widths -->", lines[11]]
    assert "| [Built CF 2.0.1](fonts/built-cf/) |" in "\n".join(lines)
    assert lines[-2:] == ["<!-- readme_table.py: end -->", "End"]


def test_reads_no_draft_from_a_record_without_one(tmp_path: Path) -> None:
    repository(tmp_path, built=True)
    (tmp_path / "fonts" / "built-cf" / "BUILD.toml").write_text('command = "other"\n')
    assert readme_table.last_draft(str(tmp_path), "built-cf") is None


def test_refuses_a_readme_without_the_marks(tmp_path: Path) -> None:
    repository(tmp_path, built=True)
    (tmp_path / "README.md").write_text("no marks\n")
    with pytest.raises(SystemExit, match="no mark"):
        readme_table.main([str(tmp_path), "--write"])

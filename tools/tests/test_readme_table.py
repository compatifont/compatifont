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
    "| Font | Replaces | Base | License |",
    "|---|---|---|---|",
    "| [Built CF](fonts/built-cf/) | Closed | [Open](https://github.com/example/open) | OFL-1.1 |",
]


def repository(root: Path) -> None:
    """A repository with the font Open in examples/ and the font Built CF in fonts/, each in its
    folder with a check; Built CF with a recipe and a cover."""
    for place, key, description in (
        ("examples", "open", DESCRIPTION),
        ("fonts", "built-cf", BUILT),
    ):
        (root / place / key / "checks").mkdir(parents=True)
        (root / place / key / "compatifont.toml").write_text(description)
    (root / "fonts" / "built-cf" / "recipe.toml").write_text(RECIPE)
    (root / "fonts" / "built-cf" / "cover.svg").write_text("<svg/>")
    two = FONT.format("Regular") + FONT.format("Bold")
    (root / "examples" / "open" / "checks" / "a.toml").write_text(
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
    repository(tmp_path)
    readme_table.main([str(tmp_path)])
    assert capsys.readouterr().out.splitlines() == [
        *FONTS_TABLE,
        "",
        COVER,
        "",
        "| Font | Replaces | Claimed | Measured advance widths |",
        "|---|---|---|---|",
        "| [Open 1.0](https://example.org/open) | Closed 2.0 | equal widths, kerning differs | "
        "differ in 3 of 1,200 places: Hebrew, Xxxx |",
        "| [Built CF 2.0.1](fonts/built-cf/) | Closed 2.0 (Italic only) |  | "
        "equal in all 10 places |",
    ]


def test_claim_reports_no_claim_for_other_makers_without_maker_or_list_entry() -> None:
    assert readme_table.claim({"compatible_with": []}, "Closed") == "no claim"


def test_writes_the_tables_into_the_readme(tmp_path: Path) -> None:
    repository(tmp_path)
    readme = tmp_path / "README.md"
    readme.write_text(
        "Top\n<!-- readme_table.py: fonts -->\nold\n<!-- readme_table.py: end -->\n"
        "<!-- readme_table.py: covers -->\n<!-- readme_table.py: end -->\nMiddle\n"
        "<!-- readme_table.py: widths -->\n<!-- readme_table.py: end -->\nEnd\n"
    )
    readme_table.main([str(tmp_path), "--write"])
    lines = readme.read_text().splitlines()
    assert lines[:6] == [
        "Top",
        "<!-- readme_table.py: fonts -->",
        *FONTS_TABLE,
        "<!-- readme_table.py: end -->",
    ]
    assert lines[6:9] == [MARK.format("covers"), COVER, "<!-- readme_table.py: end -->"]
    assert lines[9:12] == ["Middle", "<!-- readme_table.py: widths -->", lines[11]]
    assert "| [Built CF 2.0.1](fonts/built-cf/) |" in "\n".join(lines)
    assert lines[-2:] == ["<!-- readme_table.py: end -->", "End"]


def test_refuses_a_readme_without_the_marks(tmp_path: Path) -> None:
    repository(tmp_path)
    (tmp_path / "README.md").write_text("no marks\n")
    with pytest.raises(SystemExit, match="no mark"):
        readme_table.main([str(tmp_path), "--write"])


def test_links_a_base_in_one_folder_of_a_repository() -> None:
    base = {"name": "Carlito", "release": "google/fonts ofl/carlito 83c62e30d8"}
    assert readme_table.base_link(base) == (
        "[Carlito](https://github.com/google/fonts/tree/main/ofl/carlito)"
    )


def test_names_the_fonts_and_bases_of_a_font_that_stands_in_by_a_map() -> None:
    recipe = {
        "font": "Symbols CF",
        "kind": "merge",
        "stands_in_for": ["Symbol", "Wingdings"],
        "merged": [
            {"name": "Math", "release": "example/math Math-v1"},
            {"name": "Signs", "release": "example/signs Signs-v2"},
        ],
    }
    assert readme_table.replaces(recipe) == "Symbol, Wingdings, by a map of their characters"
    assert readme_table.bases(recipe) == (
        "[Math](https://github.com/example/math), [Signs](https://github.com/example/signs)"
    )


def test_orders_the_published_fonts_by_the_list_then_by_folder() -> None:
    def font(key: str, recipe: dict[str, object] | None = None) -> readme_table.Font:
        return readme_table.Font(
            {"family_name": key}, f"fonts/{key}/", recipe or {"office": "x"}, key
        )

    keys = [
        "a-cf",
        "caladea-cf",
        "caladea-math-cf",
        "celeborn-cf",
        "intos-cf",
        "intos-display-cf",
        "curunir-cf",
        "arimo-narrow-cf",
        "tinos-cf",
        "arimo-cf",
        "b-cf",
    ]
    fonts = {key: font(key) for key in keys}
    fonts["noto-symbols-cf"] = font(
        "noto-symbols-cf", {"kind": "merge", "stands_in_for": ["Symbol"]}
    )
    fonts["open"] = readme_table.Font({"family_name": "open"}, "https://example.org", None, "open")
    assert [found.key for found in readme_table.published(fonts)] == [
        "arimo-cf",
        "tinos-cf",
        "celeborn-cf",
        "caladea-cf",
        "caladea-math-cf",
        "intos-cf",
        "curunir-cf",
        "arimo-narrow-cf",
        "intos-display-cf",
        "a-cf",
        "b-cf",
        "noto-symbols-cf",
    ]

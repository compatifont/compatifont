"""Tests of tools/readme_table.py on a small folder of descriptions and checks."""

from pathlib import Path

import pytest

import readme_table

DESCRIPTION = """family_name = "Open"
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
[[compatible_with]]
family_name = "Other"
basis = "check"
"""

CHECK = """[described]
family_name = "Open"
version = "1.0"
[matched]
family_name = "{family}"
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


def test_writes_a_row_for_each_check(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "fonts").mkdir()
    (tmp_path / "checks").mkdir()
    (tmp_path / "fonts" / "open.toml").write_text(DESCRIPTION)
    two = FONT.format("Regular") + FONT.format("Bold")
    (tmp_path / "checks" / "a.toml").write_text(
        CHECK.format(family="Closed", fonts=two, compared=1200, differing=3, hebrew="differs")
    )
    (tmp_path / "checks" / "b.toml").write_text(
        CHECK.format(
            family="Other", fonts=FONT.format("Italic"), compared=10, differing=0, hebrew="equal"
        )
    )
    readme_table.main([str(tmp_path)])
    assert capsys.readouterr().out.splitlines() == [
        "| Font | Replaces | Claimed | Measured advance widths |",
        "|---|---|---|---|",
        "| Open 1.0 | Closed 2.0 | equal widths, kerning differs | "
        "differ in 3 of 1,200 places: Hebrew, Xxxx |",
        "| Open 1.0 | Other 2.0 (Italic only) | no claim | equal in all 10 places |",
    ]

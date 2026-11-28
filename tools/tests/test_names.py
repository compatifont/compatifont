import pytest

import names


def test_spells_a_family_without_spaces_and_accents() -> None:
    assert names.plain("Curunír CF") == "CurunirCF"
    assert names.plain("Arimo CF") == "ArimoCF"


def test_refuses_a_letter_without_a_plain_spelling() -> None:
    with pytest.raises(SystemExit, match="without a plain spelling"):
        names.plain("Ωmega CF")

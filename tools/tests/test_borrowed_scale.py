"""Tests of tools/borrowed_scale.py on small faces built with fontTools."""

import pytest
from faces import face
from fontTools.ttLib import TTFont
from fontTools.ttLib.ttCollection import TTCollection

import borrowed_scale


def tall(*heights: tuple[int, int]) -> dict[int, tuple[int, int, int, int]]:
    """Each (code point, height) as a rectangle from the baseline to that height."""
    return {code: (0, 100, 0, height) for code, height in heights}


def test_gives_each_borrowed_face_the_median_of_its_own_characters(tmp_path, capsys):
    office = tall((0x41, 700), (0x42, 600), (0x43, 900), (0x44, 300), (0x45, 400), (0x46, 500))
    office_face = face(tmp_path / "office.ttf", 1000, {**office, 0x47: None})
    main = face(tmp_path / "main.ttf", 1000, tall((0x41, 650)))
    # B, C and D at heights whose ratios are 1.2, 0.9 and 1.5; it also maps E, which it gives.
    first = face(tmp_path / "first.ttf", 2000, tall((0x42, 1000), (0x43, 2000), (0x44, 400)))
    first_with_e = face(
        tmp_path / "first-e.ttf",
        2000,
        tall((0x42, 1000), (0x43, 2000), (0x44, 400), (0x45, 800)),
    )
    # It maps D too, which the first face gives, F, and G, which has no ink in the Office face.
    second = face(tmp_path / "second.ttf", 1000, tall((0x44, 300), (0x46, 400), (0x47, 100)))
    borrowed_scale.main([office_face, main, first, second])
    assert capsys.readouterr().out.splitlines() == [
        "face\tgiven\twith ink\tfactor\tquartiles",
        "first.ttf\t3\t3\t1.200\t0.900..1.500",
        "second.ttf\t2\t1\t-\t-",
    ]
    borrowed_scale.main([office_face, main, first_with_e, second])
    assert capsys.readouterr().out.splitlines()[1] == "first-e.ttf\t4\t4\t1.100\t0.925..1.425"
    borrowed_scale.main([office_face, main, second, "--shared"])
    assert capsys.readouterr().out.splitlines()[1] == "second.ttf\t3\t2\t1.125\t0.938..1.312"
    borrowed_scale.main([office_face, main, first, second, "--each"])
    assert capsys.readouterr().out.splitlines()[2:5] == [
        "\tU+0042\t1.200",
        "\tU+0043\t0.900",
        "\tU+0044\t1.500",
    ]


def test_measures_the_ranges_and_the_axis_that_it_is_given(tmp_path, capsys):
    office = tall((0x42, 600), (0x43, 900), (0x44, 300))
    office_face = face(tmp_path / "office.ttf", 1000, office)
    main = face(tmp_path / "main.ttf", 1000, tall((0x41, 650)))
    first = face(tmp_path / "first.ttf", 2000, tall((0x42, 1000), (0x43, 2000), (0x44, 400)))
    borrowed_scale.main([office_face, main, first, "--range", "42-43"])
    assert capsys.readouterr().out.splitlines()[1].startswith("first.ttf\t2\t2\t1.050\t")
    borrowed_scale.main([office_face, main, first, "--range", "44,42-43", "--axis", "width"])
    assert capsys.readouterr().out.splitlines()[1] == "first.ttf\t3\t3\t2.000\t2.000..2.000"


def test_fit_takes_the_width_only_where_it_leaves_clearly_less_ink_unshared(tmp_path, capsys):
    # The Office glyphs are 400 units wide and 700 high. The wide face draws them 800 wide and 350
    # high: at the height's factor 2.0 its ink is four times the Office ink's width, three times
    # the Office ink unshared; at the width's factor 0.5 it is a quarter as high, 0.75 unshared.
    # The like face draws them at the Office glyphs' shape, so both axes give the same factor.
    office = face(
        tmp_path / "office.ttf", 1000, {0x41: (100, 500, 0, 700), 0x42: (100, 500, 0, 700)}
    )
    main = face(tmp_path / "main.ttf", 1000, tall((0x5A, 700)))
    wide = face(tmp_path / "wide.ttf", 1000, {0x41: (0, 800, 0, 350), 0x42: (0, 800, 0, 350)})
    like = face(tmp_path / "like.ttf", 1000, {0x41: (0, 200, 0, 350), 0x42: (0, 200, 0, 350)})
    borrowed_scale.main([office, main, wide, "--fit"])
    header, line = capsys.readouterr().out.splitlines()
    assert header == "face\tgiven\twith ink\theight\tunshared\twidth\tunshared\taxis"
    name, given_count, inked, height, left_height, width, left_width, axis = line.split("\t")
    assert (name, given_count, inked, height, width, axis) == (
        "wide.ttf",
        "2",
        "2",
        "2.000",
        "0.500",
        "width",
    )
    assert float(left_height) == pytest.approx(3.0, abs=0.05)
    assert float(left_width) == pytest.approx(0.75, abs=0.05)
    borrowed_scale.main([office, main, like, "--fit"])
    fields = capsys.readouterr().out.splitlines()[1].split("\t")
    assert (fields[3], fields[5], fields[7]) == ("2.000", "2.000", "height")
    assert float(fields[4]) == pytest.approx(0, abs=0.05)
    with pytest.raises(SystemExit, match="plain files"):
        borrowed_scale.main([f"{office}#0", main, like, "--fit"])


def test_reads_a_face_of_a_collection(tmp_path, capsys):
    office = face(tmp_path / "office.ttf", 1000, tall((0x42, 600), (0x43, 900)))
    other = face(tmp_path / "other.ttf", 1000, tall((0x42, 100), (0x43, 100)))
    collection = TTCollection()
    collection.fonts = [TTFont(other), TTFont(office)]
    collection.save(tmp_path / "office.ttc")
    main = face(tmp_path / "main.ttf", 1000, tall((0x41, 650)))
    borrowed = face(tmp_path / "borrowed.ttf", 1000, tall((0x42, 500), (0x43, 1000)))
    borrowed_scale.main([f"{tmp_path / 'office.ttc'}#1", main, borrowed])
    # The second face's ratios, 1.2 and 0.9, not the first's.
    assert capsys.readouterr().out.splitlines()[1] == "borrowed.ttf\t2\t2\t1.050\t0.825..1.275"

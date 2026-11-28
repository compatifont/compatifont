# Compatifont

<p align="center">
  <img src="docs/cover.png" alt="compatifont: A toolkit and declarative format for figuring out how well a font can replace another font. The picture draws the letter R of Liberation Sans 2.1.5 over the R of Nimbus Sans 1.00. Both are 0.722 em wide, but the R of Nimbus Sans is taller, 0.729 em against 0.688 em, and has another leg. All 95 ASCII characters have equal widths in the two fonts, and 621 of the 718 characters that both fonts have." width="880">
</p>

Compatifont is a toolkit and declarative format for figuring out how well a font can replace
another font. A description lists the values that a font shares with the font it replaces, such as
the advance widths that Carlito shares with Calibri, so that a program without Calibri can draw a
document with Carlito and still break the lines in the same places. The `compatifont` command
measures these claims against the real font files, and a Rust crate reads them for programs that
choose fonts.

The format can still change before its first release.

## Fonts in this repository

This repository builds these open fonts, each with the layout of the font it replaces, and one
font for the symbols of the symbol fonts, which stands in for them by a map of their characters.
Their outlines come from open bases; the section [Open fonts](#open-fonts) tells how they are
built.

<!-- readme_table.py: fonts -->
| Font | Replaces | Base | License |
|---|---|---|---|
| [Arimo CF](fonts/arimo-cf/) | Arial | [Arimo](https://github.com/googlefonts/arimo) | OFL-1.1 |
| [Tinos CF](fonts/tinos-cf/) | Times New Roman | [Tinos](https://github.com/googlefonts/tinos) | OFL-1.1 |
| [Celeborn CF](fonts/celeborn-cf/) | Calibri | [Carlito](https://github.com/google/fonts/tree/main/ofl/carlito) | OFL-1.1 |
| [Comic Relief CF](fonts/comic-relief-cf/) | Comic Sans MS | [Comic Relief](https://github.com/loudifier/Comic-Relief) | OFL-1.1 |
| [Noto Symbols CF](fonts/noto-symbols-cf/) | Symbol, Wingdings, Wingdings 2, Wingdings 3, Webdings, by a map of their characters | [Noto Sans Math](https://github.com/notofonts/math), [Noto Sans Symbols 2](https://github.com/notofonts/symbols), [Noto Sans Symbols](https://github.com/notofonts/symbols), [Noto Sans](https://github.com/notofonts/latin-greek-cyrillic) | OFL-1.1 |
| [Caladea CF](fonts/caladea-cf/) | Cambria | [Caladea](https://github.com/huertatipografica/Caladea) | OFL-1.1 |
| [Caladea Math CF](fonts/caladea-math-cf/) | Cambria Math | [Caladea](https://github.com/huertatipografica/Caladea) | OFL-1.1 |
| [Intos CF](fonts/intos-cf/) | Aptos | [Intos](https://github.com/muglug/intos) | OFL-1.1 |
| [Curunír CF](fonts/curunir-cf/) | Courier New | [Cousine](https://github.com/googlefonts/cousine) | OFL-1.1 |
| [Arimo Narrow CF](fonts/arimo-narrow-cf/) | Arial Narrow | [Arimo](https://github.com/googlefonts/arimo) | OFL-1.1 |
| [Intos Display CF](fonts/intos-display-cf/) | Aptos Display | [Intos Display](https://github.com/muglug/intos) | OFL-1.1 |
| [Gelasio CF](fonts/gelasio-cf/) | Georgia | [Gelasio](https://github.com/SorkinType/Gelasio) | OFL-1.1 |
| [Sindar CF](fonts/sindar-cf/) | Segoe UI | [Selawik](https://github.com/microsoft/Selawik) | OFL-1.1 |
<!-- readme_table.py: end -->

<!-- readme_table.py: covers -->
<p align="center"><a href="fonts/arimo-cf/"><img src="fonts/arimo-cf/cover.svg" alt="Arimo CF, with the layout of Arial" width="880"></a></p>
<p align="center"><a href="fonts/tinos-cf/"><img src="fonts/tinos-cf/cover.svg" alt="Tinos CF, with the layout of Times New Roman" width="880"></a></p>
<p align="center"><a href="fonts/celeborn-cf/"><img src="fonts/celeborn-cf/cover.svg" alt="Celeborn CF, with the layout of Calibri" width="880"></a></p>
<p align="center"><a href="fonts/comic-relief-cf/"><img src="fonts/comic-relief-cf/cover.svg" alt="Comic Relief CF, with the layout of Comic Sans MS" width="880"></a></p>
<p align="center"><a href="fonts/noto-symbols-cf/"><img src="fonts/noto-symbols-cf/cover.svg" alt="Noto Symbols CF, for the symbols of Symbol, Wingdings, Wingdings 2, Wingdings 3, Webdings" width="880"></a></p>
<p align="center"><a href="fonts/caladea-cf/"><img src="fonts/caladea-cf/cover.svg" alt="Caladea CF, with the layout of Cambria" width="880"></a></p>
<p align="center"><a href="fonts/caladea-math-cf/"><img src="fonts/caladea-math-cf/cover.svg" alt="Caladea Math CF, with the layout of Cambria Math" width="880"></a></p>
<p align="center"><a href="fonts/intos-cf/"><img src="fonts/intos-cf/cover.svg" alt="Intos CF, with the layout of Aptos" width="880"></a></p>
<p align="center"><a href="fonts/curunir-cf/"><img src="fonts/curunir-cf/cover.svg" alt="Curunír CF, with the layout of Courier New" width="880"></a></p>
<p align="center"><a href="fonts/arimo-narrow-cf/"><img src="fonts/arimo-narrow-cf/cover.svg" alt="Arimo Narrow CF, with the layout of Arial Narrow" width="880"></a></p>
<p align="center"><a href="fonts/intos-display-cf/"><img src="fonts/intos-display-cf/cover.svg" alt="Intos Display CF, with the layout of Aptos Display" width="880"></a></p>
<p align="center"><a href="fonts/gelasio-cf/"><img src="fonts/gelasio-cf/cover.svg" alt="Gelasio CF, with the layout of Georgia" width="880"></a></p>
<p align="center"><a href="fonts/sindar-cf/"><img src="fonts/sindar-cf/cover.svg" alt="Sindar CF, with the layout of Segoe UI" width="880"></a></p>
<!-- readme_table.py: end -->

## Descriptions

A description is a TOML file for one font family. It gives the family's version and the SHA-256
of each of its files. It also has one entry for each family that the font can replace, and that
entry lists the items that give the same result, by their OpenType names:

```toml
[[compatible_with]]
family_name = "Calibri"
basis = "maker"
reference = "https://github.com/googlefonts/carlito"
subfamilies = { Regular = "Regular", Bold = "Bold", Italic = "Italic", "Bold Italic" = "Bold Italic" }

[compatible_with.items]
"hmtx.advanceWidth" = "equal"
```

Each listed item is `equal`, `differs` or `absent`, or equal within a tolerance. An item that the
entry leaves out is unchecked. The `basis` says who makes the claim. It is `maker` when the font's
maker says so and `list` when a known list of substitutes says so, and `reference` points to that
statement. It is `check` when this repository measured the items itself.

A program computes the entry's level from its items. The level is `widths` when the advance
widths are equal, and `layout` when every value that text layout reads is equal.

This repository keeps its descriptions in [`fonts/`](fonts) and the checks that measured them in
[`checks/`](checks). The checks show that a maker's claim often holds only in part. Liberation
Sans, for example, has the advance widths of Arial for Latin letters, but its Hebrew and some of
its Cyrillic widths differ. A font can also ship its own description beside its files, as
`compatifont.toml`. The full format is in [docs/SPEC.md](docs/SPEC.md).

What the makers or known lists claim, and what the checks measured against the fonts installed
with Microsoft Windows and Office:

<!-- readme_table.py: widths -->
| Font | Replaces | Claimed | Measured advance widths |
|---|---|---|---|
| [Arimo 1.33](https://github.com/googlefonts/arimo) | Arial 7.06 | equal widths | differ in 1,089 of 10,272 places: Cyrillic, Greek, Hebrew, Latin, common signs |
| [Arimo CF 7.06.1](fonts/arimo-cf/) | Arial 7.06 | no claim | equal in all 12,634 places |
| [Arimo Narrow CF 2.40.1](fonts/arimo-narrow-cf/) | Arial Narrow 2.40 | no claim | equal in all 2,624 places |
| [Caladea 1.001](https://github.com/huertatipografica/Caladea) | Cambria 6.98 | equal widths | differ in 981 of 1,292 places: Greek, Latin, common signs |
| [Caladea 1.001](https://github.com/huertatipografica/Caladea) | Cambria 6.99 (Regular only) | equal widths | differ in 296 of 434 places: Latin, common signs |
| [Caladea CF 6.99.1](fonts/caladea-cf/) | Cambria 6.98 | no claim | equal in all 6,963 places |
| [Caladea CF 6.99.1](fonts/caladea-cf/) | Cambria 6.99 (Regular only) | no claim | equal in all 4,644 places |
| [Caladea Math CF 6.99.1](fonts/caladea-math-cf/) | Cambria Math 6.99 (Regular only) | no claim | equal in all 4,515 places |
| [Carlito 1.104](https://github.com/googlefonts/carlito) | Calibri 6.27 | equal widths | differ in 11 of 8,448 places: Latin |
| [Celeborn CF 6.27.1](fonts/celeborn-cf/) | Calibri 6.27 | no claim | equal in all 12,188 places |
| [Comic Relief 1.300](https://github.com/loudifier/Comic-Relief) | Comic Sans MS 5.15 | equal widths | differ in 12 of 1,166 places: Cyrillic, Greek, Latin, common signs |
| [Comic Relief CF 5.15.1](fonts/comic-relief-cf/) | Comic Sans MS 5.15 | no claim | equal in all 2,812 places |
| [Cousine 1.241](https://github.com/googlefonts/cousine) | Courier New 6.95 | no claim | differ in 808 of 9,024 places: Cyrillic, Greek, Hebrew, combining marks, common signs |
| [Curunír CF 6.95.1](fonts/curunir-cf/) | Courier New 6.95 | no claim | equal in all 11,055 places |
| [Gelasio 1.008](https://github.com/SorkinType/Gelasio) | Georgia 5.59 | equal widths | differ in 103 of 1,796 places: Greek, Latin, combining marks, common signs |
| [Gelasio CF 5.59.1](fonts/gelasio-cf/) | Georgia 5.59 | no claim | equal in all 2,478 places |
| [Intos 1.000](https://github.com/muglug/intos) | Aptos 2.01 | equal widths, equal kerning | equal in all 3,948 places |
| [Intos CF 2.01.1](fonts/intos-cf/) | Aptos 2.01 | no claim | equal in all 4,344 places |
| [Intos Display 1.000](https://github.com/muglug/intos) | Aptos Display 2.01 | equal widths | equal in all 2,961 places |
| [Intos Display CF 2.01.1](fonts/intos-display-cf/) | Aptos Display 2.01 | no claim | equal in all 3,258 places |
| [Liberation Mono 2.1.5](https://github.com/liberationfonts/liberation-fonts) | Courier New 6.95 | equal widths | differ in 808 of 9,024 places: Cyrillic, Greek, Hebrew, combining marks, common signs |
| [Liberation Sans 2.1.5](https://github.com/liberationfonts/liberation-fonts) | Arial 7.06 | equal widths | differ in 354 of 9,188 places: Cyrillic, Hebrew, common signs |
| [Liberation Serif 2.1.5](https://github.com/liberationfonts/liberation-fonts) | Times New Roman 7.12 | equal widths | differ in 424 of 9,232 places: Cyrillic, Hebrew, common signs |
| [Nimbus Sans Narrow 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Arial Narrow 2.40 | no claim | differ in 937 of 2,620 places: Cyrillic, Greek, Latin, common signs |
| [P052 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Book Antiqua 2.35 (Regular only) | no claim | differ in 306 of 651 places: Cyrillic, Greek, Latin, common signs |
| [P052 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Palatino Linotype 5.03 | equal widths | differ in 1,222 of 2,556 places: Cyrillic, Greek, Latin, common signs |
| [Selawik 1.01](https://github.com/microsoft/Selawik) | Segoe UI 5.71 | kerning differs | differ in 499 of 1,740 places: Latin, combining marks, common signs |
| [Sindar CF 5.71.1](fonts/sindar-cf/) | Segoe UI 5.71 | no claim | equal in all 13,811 places |
| [Tinos 1.340](https://github.com/googlefonts/tinos) | Times New Roman 7.12 | equal widths | differ in 1,699 of 11,152 places: Cyrillic, Greek, Hebrew, Latin, common signs |
| [Tinos CF 7.12.1](fonts/tinos-cf/) | Times New Roman 7.12 | no claim | equal in all 13,322 places |
| [URW Bookman 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Bookman Old Style 2.35 | equal widths | differ in 708 of 1,953 places: Cyrillic, Greek, Latin, common signs |
| [URW Bookman 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Bookman Old Style 2.36 (Italic only) | equal widths | differ in 238 of 651 places: Cyrillic, Greek, Latin, common signs |
<!-- readme_table.py: end -->

Arimo and Tinos are the bases of Arimo CF and Tinos CF, so their rows show what the build
changed. Each count adds up all subfamilies. The checks in each font's folder, such as
[`examples/carlito/checks/`](examples/carlito/checks), give every item, and for
each item the result in each script. `python3 -I -B tools/readme_table.py --write` writes both tables and the covers of this README
from them.

## Install

The command needs a Rust toolchain. From a clone of this repository:

```sh
cargo install --path crates/compatifont-cli
```

## Measuring a font

`compatifont check` compares a described font with the font that it claims to replace, item by
item, and writes the result as a check file in the described font's folder. Run it at the top of
the repository:

```sh
compatifont check examples/carlito/compatifont.toml --family Calibri \
  --described carlito/ --matched calibri.ttf calibrib.ttf calibrii.ttf calibriz.ttf \
  --out examples/carlito/checks/carlito-1.104--calibri-6.27.toml
```

`--described` is the folder with the files of the described font, and `--matched` takes the files
of the font that it replaces. The command also prints the `[compatible_with.items]` table that the
measured results support, so that you can paste it into the description with `basis = "check"`.
A check holds only results, counts, versions and SHA-256 values. It never holds a font's tables or
outlines, so you can publish it even when the license of the matched font forbids sharing that
font. `--tolerance` sets the largest difference, in units of the matched font's em, that still
counts as equal within a tolerance.

Two more commands check the descriptions themselves. `compatifont verify examples/carlito/compatifont.toml
carlito/` checks that the files in a folder have the names, version, weight, style and SHA-256
that the description gives. `compatifont validate` reads every description and check in the
repository, and it fails when an entry with basis `check` does not list exactly the results of its
check.

## fontconfig aliases

On Linux, fontconfig can offer the fonts of this list as substitutes in every program. This
command writes an alias for every description that reaches the level `layout`:

```sh
compatifont export fontconfig --level layout > ~/.config/fontconfig/conf.d/60-compatifont.conf
```

With the default level, `widths`, it also offers the fonts that share only the advance widths.

## Rust crate

The crate `compatifont` reads descriptions and checks and chooses a font for a requested family.
It reads no files and parses no fonts, so it also runs in a browser.

```toml
[dependencies]
compatifont = { git = "https://github.com/osolmaz/compatifont", rev = "<commit>" }
```

```rust
let text = std::fs::read_to_string("examples/carlito/compatifont.toml")?;
let descriptions = [compatifont::Description::from_toml(&text)?];
if let Some(best) = compatifont::choose(&descriptions, "Calibri", None).first() {
    println!("{} replaces Calibri at level {:?}", best.description.family_name, best.level);
}
```

`choose` returns the fonts that can replace the family, with the best one first. A font at level
`layout` comes before a font at level `widths`, and between two fonts of one level the entry with
more equal items comes first. The third argument is the version of the requested font that the
document was made with, when it is known. An entry for that version then comes before the entries
for other versions.

## Open fonts

This repository also makes open fonts that track the layout of a closed font: Arimo CF has every
value of Arial that text layout reads, and Tinos CF every value of Times New Roman, with the
outlines of Arimo and Tinos. Noto Symbols CF draws the symbols of Symbol, Wingdings, Wingdings 2,
Wingdings 3 and Webdings at their Unicode characters, with the outlines of Noto fonts, for a
program that maps a symbol font's codes to characters. Each lives in its own folder, which is also
its crate, with its recipe, its faces, the record of its last build, its check, its credits and
its license. The fonts are not released yet.

The crate `compatifont-fonts` holds the fonts for a program, each behind its own feature:

```toml
[dependencies]
compatifont-fonts = { git = "https://github.com/osolmaz/compatifont", rev = "<commit>", features = ["arimo-cf"] }
```

Each font has its own crate (`compatifont-arimo-cf`, `compatifont-tinos-cf` and so on), which
holds its description and, behind its feature `files`, its faces.

## Fonts to be done

No open font with the widths of these closed fonts has been found yet, so they have no open font
here. Each stays TBD until an open base with its widths turns up.

| Closed font | State |
|---|---|
| Verdana | TBD. DejaVu Sans looks closest, but most of its Latin widths differ from Verdana's. |
| Calibri Light | TBD. Carlito, the base of Celeborn CF, has no light face. |

## Repository layout

`fonts/` holds only the fonts that this repository publishes, each with everything of it in
`fonts/<font>/`; a new font starts as a copy of an existing folder. `examples/` holds the
descriptions and checks of other makers' fonts, such as Carlito and Liberation Sans.
[AGENTS.md](AGENTS.md) has the full tree, and `tools/tests/test_layout.py` keeps it.

```text
crates/          the format's crates and the command compatifont
fonts/<font>/    a font that this repository publishes: compatifont.toml (the description),
                 checks/, recipe.toml, device/, files/ (the faces), BUILD.toml and SHA256SUMS
                 (the record of the last build), OFL.txt, FONTLOG.txt, README.md, cover.svg,
                 Cargo.toml and src/: the font's crate
examples/<font>/ another maker's font: compatifont.toml and checks/
bases/<base>/    the base releases that the builds read, each with its OFL.txt
tools/           the build (fonts.py, build/), the README's tables and the covers
docs/            the format's specification
```

`python3 -I -B tools/fonts.py build FONT... --draft N --office DIR` builds fonts into their
folders from committed inputs and records every input, and `tools/fonts.py check FONT... --office
DIR` builds them again and fails on any byte ([tools/README.md](tools/README.md)).

## License

The code is under the [MIT](LICENSE) license. The open fonts are under the SIL Open Font License
1.1, in each font's `OFL.txt`, and their bases under the license in each base's folder of
[`bases/`](bases).

# Compatifont

<p align="center">
  <img src="assets/cover.png" alt="compatifont: A toolkit and declarative format for figuring out how well a font can replace another font. The picture draws the letter R of Liberation Sans 2.1.5 over the R of Nimbus Sans 1.00. Both are 0.722 em wide, but the R of Nimbus Sans is taller, 0.729 em against 0.688 em, and has another leg. All 95 ASCII characters have equal widths in the two fonts, and 621 of the 718 characters that both fonts have." width="880">
</p>

Compatifont is a toolkit and declarative format for figuring out how well a font can replace
another font. A description lists the values that a font shares with the font it replaces, such as
the advance widths that Carlito shares with Calibri, so that a program without Calibri can draw a
document with Carlito and still break the lines in the same places. The `compatifont` command
measures these claims against the real font files, and a Rust crate reads them for programs that
choose fonts.

The format can still change before its first release.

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

## Install

The command needs a Rust toolchain. From a clone of this repository:

```sh
cargo install --path crates/compatifont-cli
```

## Measuring a font

`compatifont check` compares a described font with the font that it claims to replace, item by
item, and writes the result as a check file. Run it in the folder that holds `fonts/` and
`checks/`:

```sh
compatifont check fonts/carlito.toml --family Calibri \
  --described carlito/ --matched calibri.ttf calibrib.ttf calibrii.ttf calibriz.ttf \
  --out checks/carlito-1.104--calibri-6.27.toml
```

`--described` is the folder with the files of the described font, and `--matched` takes the files
of the font that it replaces. The command also prints the `[compatible_with.items]` table that the
measured results support, so that you can paste it into the description with `basis = "check"`.
A check holds only results, counts, versions and SHA-256 values. It never holds a font's tables or
outlines, so you can publish it even when the license of the matched font forbids sharing that
font. `--tolerance` sets the largest difference, in units of the matched font's em, that still
counts as equal within a tolerance.

Two more commands check the descriptions themselves. `compatifont verify fonts/carlito.toml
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
let text = std::fs::read_to_string("fonts/carlito.toml")?;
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

This repository also makes open fonts that carry the layout of a closed font: Arimo CF has every
value of Arial 7.06 that text layout reads, and Tinos CF every value of Times New Roman 7.12, with
the outlines of Arimo and Tinos. Each has a recipe in [`recipes/`](recipes), its description in
[`fonts/`](fonts) and its check in [`checks/`](checks). `tools/fonts.py` builds the drafts in
[`drafts/`](drafts) from the recipes and records every input, so that the same command gives the
same bytes ([tools/README.md](tools/README.md)). The fonts are not released yet.

The crate `compatifont-fonts` holds the fonts for a program, each behind its own feature:

```toml
[dependencies]
compatifont-fonts = { git = "https://github.com/osolmaz/compatifont", rev = "<commit>", features = ["arimo-cf"] }
```

Each font has its own crate (`compatifont-arimo-cf`, `compatifont-tinos-cf`), which holds its
description and, behind its feature `files`, its four faces.

## License

The code is under the [MIT](LICENSE) license. The open fonts are under the SIL Open Font License
1.1, in each font crate's `OFL.txt`, and their bases under the licenses of [`licenses/`](licenses).

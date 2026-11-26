# Compatifont

Compatifont is a format for a font to declare that it can replace another font, and in which
ways, with a list of such declarations and a command that measures them. Its main use is replacing
proprietary fonts with open ones: a program that lacks Calibri can read here which values Carlito
shares with Calibri, and draw the document with Carlito so that its lines break in the same places.

Status: draft. The format may still change until its first release.

## What a description says

Each file in [`fonts/`](fonts) describes one font family: its version and files, and each family
that it can replace. For each replaced family it lists which items give the same result, named as
OpenType names them:

```toml
[[compatible_with]]
family_name = "Calibri"
basis = "maker"
reference = "https://github.com/googlefonts/carlito"
subfamilies = { Regular = "Regular", Bold = "Bold", Italic = "Italic", "Bold Italic" = "Bold Italic" }

[compatible_with.items]
"hmtx.advanceWidth" = "equal"
```

An item can be `equal`, within a tolerance, `differs` or `absent`; an item that is not listed is
unchecked. Each declaration also says why it is made: the font's maker says so, a known list says
so, or a check measured it. Programs compute levels from the items: `widths` when the advance
widths are equal, `layout` when every value that text layout reads is equal.

A font can ship the same declaration beside its own files as `compatifont.toml`. The full format
is in [docs/SPEC.md](docs/SPEC.md).

## The command

```sh
cargo install --path crates/compatifont-cli
```

| Command | What it does |
|---|---|
| `compatifont check fonts/carlito.toml --family Calibri --described <folder> --matched calibri.ttf calibrib.ttf --out checks/<name>.toml` | measures all 48 items, writes the check to `checks/`, and prints the entry for the description |
| `compatifont verify fonts/carlito.toml <folder>` | checks that the files have the names, version, weight, style and SHA-256 of the description |
| `compatifont validate` | checks every description and check, and that each measured entry lists its check's results |
| `compatifont export fontconfig` | writes fontconfig aliases from the descriptions |

A check stores only results, counts, versions and SHA-256 values, never a font's tables or
outlines. The Rust crate `compatifont` in [`crates/compatifont`](crates/compatifont) reads
descriptions and checks for programs that choose fonts.

## The list so far

What the makers or known lists claim, and what the checks measured against the fonts installed
with Microsoft Windows and Office:

| Font | Replaces | Claimed | Measured advance widths |
|---|---|---|---|
| Liberation Sans 2.1.5 | Arial 7.06 | equal widths | differ in 354 of 9,188 places: Hebrew, some Cyrillic, superscripts 4 to 9 |
| Liberation Serif 2.1.5 | Times New Roman 7.12 | equal widths | differ in 424 of 9,232 places |
| Liberation Mono 2.1.5 | Courier New 6.95 | equal widths | differ in 808 of 9,024 places |
| Carlito 1.104 | Calibri 6.27 | equal widths | differ in 11 of 8,448 places: ƒ, ɪ, ʙ, ᵆ |
| Caladea 1.001 | Cambria 6.98 and 6.99 | equal widths | differ in 1,277 of 1,726 places |
| Selawik 1.01 | Segoe UI 5.71 | kerning differs | differ in 499 of 1,740 places |
| Nimbus Sans Narrow 1.00 | Arial Narrow 2.40 | nothing | differ in 937 of 2,620 places |
| P052 1.00 | Book Antiqua 2.35 (Regular only) | nothing | differ in 306 of 651 places |
| P052 1.00 | Palatino Linotype 5.03 | equal widths | differ in 1,222 of 2,556 places |
| URW Bookman 1.00 | Bookman Old Style 2.35 and 2.36 | equal widths | differ in 946 of 2,604 places |

Each count adds up all subfamilies. The checks in [`checks/`](checks) give every item, and for
each item the result in each script.

## License

[MIT](LICENSE)

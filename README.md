# Compatifont

<p align="center">
  <img src="docs/cover.png" alt="compatifont: A toolkit for measuring font compatibility, and open drop-in replacements for proprietary fonts such as Arial and Times New Roman. The picture draws the letter R of Liberation Sans 2.1.5 over the R of Nimbus Sans 1.00. Both are 0.722 em wide, but the R of Nimbus Sans is taller, 0.729 em against 0.688 em, and has another leg. All 95 ASCII characters have equal widths in the two fonts, and 621 of the 718 characters that both fonts have." width="880">
</p>

Compatifont is a toolkit for measuring how well a font can replace another font, and a collection
of open fonts that can drop-in replace popular proprietary fonts such as Arial and Times New Roman.
Each open font combines outlines from an open base with the layout values of the font it replaces,
so documents keep the same line breaks and page layout without requiring proprietary font files.
The toolkit defines a TOML description format and a command-line checker that tests compatibility
claims against real font files, along with Rust and JavaScript libraries for choosing and loading
replacement fonts.

## Open fonts

Each published font lives in its own folder under `fonts/` with its recipe, build record, check
results, credits, cover specimen, and `OFL.txt` license. Smaller Latin and symbol `.ttf` faces are
committed in `fonts/<font>/files/`, while larger East Asian `.ttf` faces live in the public
[Hugging Face Bucket](https://huggingface.co/buckets/osolmaz/compatifont) and are served alongside
every other family from [compatifont.com](https://compatifont.com),
`https://cdn.compatifont.com/latest/`, and `@compatifont/fonts`. Most fonts track the layout of a
single proprietary family, while `Noto Symbols CF` draws the symbols of `Symbol`, `Wingdings`,
`Wingdings 2`, `Wingdings 3`, and `Webdings` at their Unicode code points so programs can substitute
them through a character map.

<!-- readme_table.py: fonts -->
| Font | Replaces | Base | License |
|---|---|---|---|
| [Arimo CF](fonts/arimo-cf/) | Arial | [Arimo](https://github.com/googlefonts/arimo) | OFL-1.1 |
| [Tinos CF](fonts/tinos-cf/) | Times New Roman | [Tinos](https://github.com/googlefonts/tinos) | OFL-1.1 |
| [Celeborn CF](fonts/celeborn-cf/) | Calibri | [Carlito](https://github.com/google/fonts/tree/main/ofl/carlito) | OFL-1.1 |
| [Comic Relief CF](fonts/comic-relief-cf/) | Comic Sans MS | [Comic Relief](https://github.com/loudifier/Comic-Relief) | OFL-1.1 |
| [Caladea CF](fonts/caladea-cf/) | Cambria | [Caladea](https://github.com/huertatipografica/Caladea) | OFL-1.1 |
| [Caladea Math CF](fonts/caladea-math-cf/) | Cambria Math | [Caladea](https://github.com/huertatipografica/Caladea) | OFL-1.1 |
| [Intos CF](fonts/intos-cf/) | Aptos | [Intos](https://github.com/muglug/intos) | OFL-1.1 |
| [Curunír CF](fonts/curunir-cf/) | Courier New | [Cousine](https://github.com/googlefonts/cousine) | OFL-1.1 |
| [Arimo Narrow CF](fonts/arimo-narrow-cf/) | Arial Narrow | [Arimo](https://github.com/googlefonts/arimo) | OFL-1.1 |
| [Intos Display CF](fonts/intos-display-cf/) | Aptos Display | [Intos Display](https://github.com/muglug/intos) | OFL-1.1 |
| [Gelasio CF](fonts/gelasio-cf/) | Georgia | [Gelasio](https://github.com/SorkinType/Gelasio) | OFL-1.1 |
| [Sindar CF](fonts/sindar-cf/) | Segoe UI | [Selawik](https://github.com/microsoft/Selawik) | OFL-1.1 |
| [Arimo Black CF](fonts/arimo-black-cf/) | Arial Black | [Arimo](https://github.com/google/fonts/tree/main/ofl/arimo) | OFL-1.1 |
| [Tulkas CF](fonts/tulkas-cf/) | Tahoma | [DejaVu Sans Condensed](https://github.com/dejavu-fonts/dejavu-fonts) | OFL-1.1 |
| [Plumeria CF](fonts/plumeria-cf/) | Leelawadee UI | [Noto Sans](https://github.com/notofonts/latin-greek-cyrillic) | OFL-1.1 |
| [Noto Indic CF](fonts/noto-indic-cf/) | Nirmala UI | [Noto Sans](https://github.com/notofonts/latin-greek-cyrillic) | OFL-1.1 |
| [Noto Clean SC CF](fonts/noto-clean-sc-cf/) | DengXian | [Noto Clean SC](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Gothic JP CF](fonts/noto-gothic-jp-cf/) | MS Gothic | [Noto Gothic JP](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Hei SC CF](fonts/noto-hei-sc-cf/) | SimHei | [Noto Hei SC](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Sans JP CF](fonts/noto-sans-jp-cf/) | Yu Gothic | [Noto Sans JP](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Sans KR CF](fonts/noto-sans-kr-cf/) | Malgun Gothic | [Noto Sans KR](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Sans SC CF](fonts/noto-sans-sc-cf/) | Microsoft YaHei | [Noto Sans SC](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Sans TC CF](fonts/noto-sans-tc-cf/) | Microsoft JhengHei | [Noto Sans TC](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Serif JP CF](fonts/noto-serif-jp-cf/) | MS Mincho | [Noto Serif JP](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Serif SC CF](fonts/noto-serif-sc-cf/) | SimSun | [Noto Serif SC](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Serif TC CF](fonts/noto-serif-tc-cf/) | PMingLiU | [Noto Serif TC](https://github.com/notofonts/noto-cjk) | OFL-1.1 |
| [Noto Symbols CF](fonts/noto-symbols-cf/) | Symbol, Wingdings, Wingdings 2, Wingdings 3, Webdings, by a map of their characters | [Noto Sans Math](https://github.com/notofonts/math), [Noto Sans Symbols 2](https://github.com/notofonts/symbols), [Noto Sans Symbols](https://github.com/notofonts/symbols), [Noto Sans](https://github.com/notofonts/latin-greek-cyrillic) | OFL-1.1 |
<!-- readme_table.py: end -->

<!-- readme_table.py: covers -->
<p align="center"><a href="fonts/arimo-cf/"><img src="fonts/arimo-cf/cover.svg" alt="Arimo CF, with the layout of Arial" width="880"></a></p>
<p align="center"><a href="fonts/tinos-cf/"><img src="fonts/tinos-cf/cover.svg" alt="Tinos CF, with the layout of Times New Roman" width="880"></a></p>
<p align="center"><a href="fonts/celeborn-cf/"><img src="fonts/celeborn-cf/cover.svg" alt="Celeborn CF, with the layout of Calibri" width="880"></a></p>
<p align="center"><a href="fonts/comic-relief-cf/"><img src="fonts/comic-relief-cf/cover.svg" alt="Comic Relief CF, with the layout of Comic Sans MS" width="880"></a></p>
<p align="center"><a href="fonts/caladea-cf/"><img src="fonts/caladea-cf/cover.svg" alt="Caladea CF, with the layout of Cambria" width="880"></a></p>
<p align="center"><a href="fonts/caladea-math-cf/"><img src="fonts/caladea-math-cf/cover.svg" alt="Caladea Math CF, with the layout of Cambria Math" width="880"></a></p>
<p align="center"><a href="fonts/intos-cf/"><img src="fonts/intos-cf/cover.svg" alt="Intos CF, with the layout of Aptos" width="880"></a></p>
<p align="center"><a href="fonts/curunir-cf/"><img src="fonts/curunir-cf/cover.svg" alt="Curunír CF, with the layout of Courier New" width="880"></a></p>
<p align="center"><a href="fonts/arimo-narrow-cf/"><img src="fonts/arimo-narrow-cf/cover.svg" alt="Arimo Narrow CF, with the layout of Arial Narrow" width="880"></a></p>
<p align="center"><a href="fonts/intos-display-cf/"><img src="fonts/intos-display-cf/cover.svg" alt="Intos Display CF, with the layout of Aptos Display" width="880"></a></p>
<p align="center"><a href="fonts/gelasio-cf/"><img src="fonts/gelasio-cf/cover.svg" alt="Gelasio CF, with the layout of Georgia" width="880"></a></p>
<p align="center"><a href="fonts/sindar-cf/"><img src="fonts/sindar-cf/cover.svg" alt="Sindar CF, with the layout of Segoe UI" width="880"></a></p>
<p align="center"><a href="fonts/arimo-black-cf/"><img src="fonts/arimo-black-cf/cover.svg" alt="Arimo Black CF, with the layout of Arial Black" width="880"></a></p>
<p align="center"><a href="fonts/tulkas-cf/"><img src="fonts/tulkas-cf/cover.svg" alt="Tulkas CF, with the layout of Tahoma" width="880"></a></p>
<p align="center"><a href="fonts/plumeria-cf/"><img src="fonts/plumeria-cf/cover.svg" alt="Plumeria CF, with the layout of Leelawadee UI" width="880"></a></p>
<p align="center"><a href="fonts/noto-indic-cf/"><img src="fonts/noto-indic-cf/cover.svg" alt="Noto Indic CF, with the layout of Nirmala UI" width="880"></a></p>
<p align="center"><a href="fonts/noto-clean-sc-cf/"><img src="fonts/noto-clean-sc-cf/cover.svg" alt="Noto Clean SC CF, with the layout of DengXian" width="880"></a></p>
<p align="center"><a href="fonts/noto-gothic-jp-cf/"><img src="fonts/noto-gothic-jp-cf/cover.svg" alt="Noto Gothic JP CF, with the layout of MS Gothic" width="880"></a></p>
<p align="center"><a href="fonts/noto-hei-sc-cf/"><img src="fonts/noto-hei-sc-cf/cover.svg" alt="Noto Hei SC CF, with the layout of SimHei" width="880"></a></p>
<p align="center"><a href="fonts/noto-sans-jp-cf/"><img src="fonts/noto-sans-jp-cf/cover.svg" alt="Noto Sans JP CF, with the layout of Yu Gothic" width="880"></a></p>
<p align="center"><a href="fonts/noto-sans-kr-cf/"><img src="fonts/noto-sans-kr-cf/cover.svg" alt="Noto Sans KR CF, with the layout of Malgun Gothic" width="880"></a></p>
<p align="center"><a href="fonts/noto-sans-sc-cf/"><img src="fonts/noto-sans-sc-cf/cover.svg" alt="Noto Sans SC CF, with the layout of Microsoft YaHei" width="880"></a></p>
<p align="center"><a href="fonts/noto-sans-tc-cf/"><img src="fonts/noto-sans-tc-cf/cover.svg" alt="Noto Sans TC CF, with the layout of Microsoft JhengHei" width="880"></a></p>
<p align="center"><a href="fonts/noto-serif-jp-cf/"><img src="fonts/noto-serif-jp-cf/cover.svg" alt="Noto Serif JP CF, with the layout of MS Mincho" width="880"></a></p>
<p align="center"><a href="fonts/noto-serif-sc-cf/"><img src="fonts/noto-serif-sc-cf/cover.svg" alt="Noto Serif SC CF, with the layout of SimSun" width="880"></a></p>
<p align="center"><a href="fonts/noto-serif-tc-cf/"><img src="fonts/noto-serif-tc-cf/cover.svg" alt="Noto Serif TC CF, with the layout of PMingLiU" width="880"></a></p>
<p align="center"><a href="fonts/noto-symbols-cf/"><img src="fonts/noto-symbols-cf/cover.svg" alt="Noto Symbols CF, for the symbols of Symbol, Wingdings, Wingdings 2, Wingdings 3, Webdings" width="880"></a></p>
<!-- readme_table.py: end -->

### Using the fonts

You can browse every family and download `.ttf` faces directly from
[compatifont.com](https://compatifont.com), `https://cdn.compatifont.com/latest/`, or the
[GitHub Releases](https://github.com/osolmaz/compatifont/releases/latest) page to install them on a
desktop or server. On Linux, the `compatifont` command can also write fontconfig alias rules so
applications pick up the substitutes automatically:

```sh
compatifont export fontconfig --level layout > ~/.config/fontconfig/conf.d/60-compatifont.conf
```

Passing the default `--level widths` includes fonts that match only advance widths in addition to
full layout matches.

In Rust, the `compatifont` crate (with the `known` feature) carries every published family's
description, including all East Asian families. The `compatifont-fonts` crate bundles the Latin and
symbol fonts that fit within crates.io's package size limit behind one Cargo feature per family, and
each of those fonts is also published as its own crate (`compatifont-arimo-cf`,
`compatifont-tinos-cf`, and so on) with its description always available and its font bytes behind
the `files` feature:

```sh
cargo add compatifont-fonts --features arimo-cf
```

In JavaScript and TypeScript, `@compatifont/fonts` ships the typed catalog for every published
family (Latin, symbol, and East Asian) and an on-demand fetcher that downloads `.ttf` files as
needed and checks their SHA-256 digests before returning them, keeping multi-megabyte font binaries
out of your application bundle:

```sh
npm install @compatifont/fonts
```

```ts
import { fontFetcher, resolveFamily } from "@compatifont/fonts";

const entry = resolveFamily("Calibri"); // resolves to Celeborn CF
const fetchFont = fontFetcher();
const faces = await fetchFont("Calibri"); // Uint8Array[] verified against SHA-256
```

To self-host the `.ttf` files instead of fetching from `https://cdn.compatifont.com`, run:

```sh
npx @compatifont/fonts sync --out public/fonts
```

and pass `baseUrl: "/fonts"` to `fontFetcher({ baseUrl })`.

### Fonts to be done

No open base with matching widths has been found yet for these families, so they remain open until
a suitable base turns up.

| Closed font | State |
|---|---|
| Verdana | TBD. DejaVu Sans looks closest, but most of its Latin widths differ from Verdana's. |
| Calibri Light | TBD. Carlito, the base of Celeborn CF, has no light face. |

## Compatibility descriptions

A description is a `compatifont.toml` file for one font family that records its version, the
SHA-256 digest of each file, and one `[[compatible_with]]` entry for each family it can replace.
Each entry lists OpenType items and records whether they are `equal`, `differs`, `absent`, or equal
within a tolerance, leaving unchecked items out:

```toml
[[compatible_with]]
family_name = "Calibri"
basis = "maker"
reference = "https://github.com/googlefonts/carlito"
subfamilies = { Regular = "Regular", Bold = "Bold", Italic = "Italic", "Bold Italic" = "Bold Italic" }

[compatible_with.items]
"hmtx.advanceWidth" = "equal"
```

The `basis` field records where a claim comes from, with `maker` for the font's author, `list` for
a known substitute list, and `check` when `compatifont check` measured the files directly. From the
listed items, the library computes a compatibility level of `widths` when advance widths match or
`layout` when every value read by text layout matches. A font can ship its own `compatifont.toml`
beside its files; the complete format is specified in [docs/SPEC.md](docs/SPEC.md).

This repository keeps descriptions and checks for published Compatifont families in
[`fonts/`](fonts) and for other makers' fonts in [`examples/`](examples). Comparing maker claims
with measurements on the fonts installed with Microsoft Windows and Office shows that many claims
hold only in part, such as Liberation Sans matching Arial on Latin letters while differing in
Hebrew and parts of Cyrillic.

<!-- readme_table.py: widths -->
| Font | Replaces | Claimed | Measured advance widths |
|---|---|---|---|
| [Arimo 1.33](https://github.com/googlefonts/arimo) | Arial 7.06 | equal widths | differ in 1,089 of 10,272 places: Cyrillic, Greek, Hebrew, Latin, common signs |
| [Arimo Black CF 5.23.1](fonts/arimo-black-cf/) | Arial Black 5.23 (Regular only) |  | equal in all 667 places |
| [Arimo CF 7.06.1](fonts/arimo-cf/) | Arial 7.06 |  | equal in all 12,634 places |
| [Arimo Narrow CF 2.40.1](fonts/arimo-narrow-cf/) | Arial Narrow 2.40 |  | equal in all 2,624 places |
| [Caladea 1.001](https://github.com/huertatipografica/Caladea) | Cambria 6.98 | equal widths | differ in 981 of 1,292 places: Greek, Latin, common signs |
| [Caladea 1.001](https://github.com/huertatipografica/Caladea) | Cambria 6.99 (Regular only) | equal widths | differ in 296 of 434 places: Latin, common signs |
| [Caladea CF 6.99.1](fonts/caladea-cf/) | Cambria 6.98 |  | equal in all 6,963 places |
| [Caladea CF 6.99.1](fonts/caladea-cf/) | Cambria 6.99 (Regular only) |  | equal in all 4,644 places |
| [Caladea Math CF 6.99.1](fonts/caladea-math-cf/) | Cambria Math 6.99 (Regular only) |  | equal in all 4,515 places |
| [Carlito 1.104](https://github.com/googlefonts/carlito) | Calibri 6.27 | equal widths | differ in 11 of 8,448 places: Latin |
| [Celeborn CF 6.27.1](fonts/celeborn-cf/) | Calibri 6.27 |  | equal in all 12,188 places |
| [Comic Relief 1.300](https://github.com/loudifier/Comic-Relief) | Comic Sans MS 5.15 | equal widths | differ in 12 of 1,166 places: Cyrillic, Greek, Latin, common signs |
| [Comic Relief CF 5.15.1](fonts/comic-relief-cf/) | Comic Sans MS 5.15 |  | equal in all 2,812 places |
| [Cousine 1.241](https://github.com/googlefonts/cousine) | Courier New 6.95 | no claim | differ in 808 of 9,024 places: Cyrillic, Greek, Hebrew, combining marks, common signs |
| [Curunír CF 6.95.1](fonts/curunir-cf/) | Courier New 6.95 |  | equal in all 11,055 places |
| [Gelasio 1.008](https://github.com/SorkinType/Gelasio) | Georgia 5.59 | equal widths | differ in 103 of 1,796 places: Greek, Latin, combining marks, common signs |
| [Gelasio CF 5.59.1](fonts/gelasio-cf/) | Georgia 5.59 |  | equal in all 2,478 places |
| [Intos 1.000](https://github.com/muglug/intos) | Aptos 2.01 | equal widths, equal kerning | equal in all 3,948 places |
| [Intos CF 2.01.1](fonts/intos-cf/) | Aptos 2.01 |  | equal in all 4,344 places |
| [Intos Display 1.000](https://github.com/muglug/intos) | Aptos Display 2.01 | equal widths | equal in all 2,961 places |
| [Intos Display CF 2.01.1](fonts/intos-display-cf/) | Aptos Display 2.01 |  | equal in all 3,258 places |
| [Liberation Mono 2.1.5](https://github.com/liberationfonts/liberation-fonts) | Courier New 6.95 | equal widths | differ in 808 of 9,024 places: Cyrillic, Greek, Hebrew, combining marks, common signs |
| [Liberation Sans 2.1.5](https://github.com/liberationfonts/liberation-fonts) | Arial 7.06 | equal widths | differ in 354 of 9,188 places: Cyrillic, Hebrew, common signs |
| [Liberation Serif 2.1.5](https://github.com/liberationfonts/liberation-fonts) | Times New Roman 7.12 | equal widths | differ in 424 of 9,232 places: Cyrillic, Hebrew, common signs |
| [Nimbus Sans Narrow 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Arial Narrow 2.40 | no claim | differ in 937 of 2,620 places: Cyrillic, Greek, Latin, common signs |
| [Noto Clean SC CF 1.15.1](fonts/noto-clean-sc-cf/) | DengXian 1.15 |  | equal in all 57,572 places |
| [Noto Gothic JP CF 5.32.1](fonts/noto-gothic-jp-cf/) | MS Gothic 5.32 (Regular only) |  | equal in all 15,954 places |
| [Noto Hei SC CF 5.03.1](fonts/noto-hei-sc-cf/) | SimHei 5.03 (Regular only) |  | equal in all 28,496 places |
| [Noto Indic CF 1.46.1](fonts/noto-indic-cf/) | Nirmala UI 1.46 |  | equal in all 3,030 places |
| [Noto Sans JP CF 1.93.1](fonts/noto-sans-jp-cf/) | Yu Gothic 1.93 |  | equal in all 33,016 places |
| [Noto Sans KR CF 6.68.1](fonts/noto-sans-kr-cf/) | Malgun Gothic 6.68 |  | equal in all 54,262 places |
| [Noto Sans SC CF 6.30.1](fonts/noto-sans-sc-cf/) | Microsoft YaHei 6.30 |  | equal in all 59,697 places |
| [Noto Sans TC CF 6.15.1](fonts/noto-sans-tc-cf/) | Microsoft JhengHei 6.14 (Regular only) |  | equal in all 29,576 places |
| [Noto Sans TC CF 6.15.1](fonts/noto-sans-tc-cf/) | Microsoft JhengHei 6.15 (Bold only) |  | equal in all 29,559 places |
| [Noto Serif JP CF 5.32.1](fonts/noto-serif-jp-cf/) | MS Mincho 5.32 (Regular only) |  | equal in all 15,602 places |
| [Noto Serif SC CF 5.21.1](fonts/noto-serif-sc-cf/) | SimSun 5.21 (Regular only) |  | equal in all 28,710 places |
| [Noto Serif TC CF 7.10.1](fonts/noto-serif-tc-cf/) | PMingLiU 7.10 (Regular only) |  | equal in all 28,976 places |
| [P052 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Book Antiqua 2.35 (Regular only) | no claim | differ in 306 of 651 places: Cyrillic, Greek, Latin, common signs |
| [P052 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Palatino Linotype 5.03 | equal widths | differ in 1,222 of 2,556 places: Cyrillic, Greek, Latin, common signs |
| [Plumeria CF 6.00.1](fonts/plumeria-cf/) | Leelawadee UI 6.00 |  | equal in all 1,366 places |
| [Selawik 1.01](https://github.com/microsoft/Selawik) | Segoe UI 5.71 | kerning differs | differ in 499 of 1,740 places: Latin, combining marks, common signs |
| [Sindar CF 5.71.1](fonts/sindar-cf/) | Segoe UI 5.71 |  | equal in all 13,811 places |
| [Tinos 1.340](https://github.com/googlefonts/tinos) | Times New Roman 7.12 | equal widths | differ in 1,699 of 11,152 places: Cyrillic, Greek, Hebrew, Latin, common signs |
| [Tinos CF 7.12.1](fonts/tinos-cf/) | Times New Roman 7.12 |  | equal in all 13,322 places |
| [Tulkas CF 7.05.1](fonts/tulkas-cf/) | Tahoma 7.05 |  | equal in all 7,516 places |
| [URW Bookman 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Bookman Old Style 2.35 | equal widths | differ in 708 of 1,953 places: Cyrillic, Greek, Latin, common signs |
| [URW Bookman 1.00](https://github.com/ArtifexSoftware/urw-base35-fonts) | Bookman Old Style 2.36 (Italic only) | equal widths | differ in 238 of 651 places: Cyrillic, Greek, Latin, common signs |
<!-- readme_table.py: end -->

Arimo and Tinos are the bases of Arimo CF and Tinos CF, so their rows show what the build changed.
Each count sums all subfamilies, and the `checks/` folder inside each font's directory (such as
[`examples/carlito/checks/`](examples/carlito/checks)) breaks down every item by script. Running
`python3 -I -B tools/readme_table.py --write` regenerates the tables and cover list above from
those files.

## Command-line tool

Install `compatifont` with Cargo from a Rust toolchain:

```sh
cargo install compatifont-cli
```

`compatifont check` compares a described font against the matched font it replaces and writes a
check file containing only results, counts, versions, and SHA-256 digests. Because a check file
never stores tables or outlines from the matched font, it can be published even when the matched
font's license forbids redistribution. Pass `--tolerance` to set the maximum difference in units of
the matched font's em that still counts as equal within a tolerance.

```sh
compatifont check examples/carlito/compatifont.toml --family Calibri \
  --described carlito/ --matched calibri.ttf calibrib.ttf calibrii.ttf calibriz.ttf \
  --out examples/carlito/checks/carlito--calibri.toml
```

Two companion subcommands check the descriptions themselves. `compatifont verify` checks that the
files in a folder match the names, version, weight, style, and SHA-256 digests listed in a
`compatifont.toml`, while `compatifont validate` scans every description and check in a repository
and fails if any `check` entry disagrees with its check file.

## Rust crate

The `compatifont` crate parses descriptions and checks and chooses the best substitute for a
requested family. It performs no file I/O and parses no font binaries, so it also runs in
WebAssembly inside a browser.

```sh
cargo add compatifont
```

```rust
let text = std::fs::read_to_string("examples/carlito/compatifont.toml")?;
let descriptions = [compatifont::Description::from_toml(&text)?];
if let Some(best) = compatifont::choose(&descriptions, "Calibri", None).first() {
    println!("{} replaces Calibri at level {:?}", best.description.family_name, best.level);
}
```

`choose` ranks matching fonts with `layout` matches ahead of `widths` matches, breaking ties by the
number of equal items. Passing a known document font version as the third argument prefers entries
checked against that version.

## Repository layout

The top-level folders separate published fonts, other makers' examples, libraries, and build tools.
See [tools/README.md](tools/README.md) for rebuilding the open fonts from committed recipes and
verifying byte-identical output.

```text
crates/          compatifont, compatifont-cli, and compatifont-fonts crates
fonts/<font>/    published open font: compatifont.toml, checks/, recipe.toml, device/,
                 BUILD.toml, SHA256SUMS, OFL.txt, FONTLOG.txt, README.md, cover.svg,
                 plus files/ and a per-font Rust crate for in-repo families (larger
                 East Asian binaries are hosted in hf://buckets/osolmaz/compatifont)
examples/<font>/ other makers' fonts: compatifont.toml and checks/
bases/<base>/    upstream open base releases and their licenses
packages/fonts/  @compatifont/fonts npm package (catalog, SHA-256-verified fetcher, sync CLI)
scripts/         zero-compute static CDN builder (dist/cdn/ from git release tags)
site/            compatifont.com static site (Vite + TypeScript -> site/dist/)
tools/           font build scripts, README table generator, and tests
docs/            format specification and notes
```

## License

The code is under the [MIT](LICENSE) license. The open fonts are under the SIL Open Font License
1.1 (`OFL.txt` in each font's folder), and their upstream bases are under the licenses in
[`bases/`](bases).

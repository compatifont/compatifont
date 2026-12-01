# East Asian fonts — Wave 1

## TL;DR

Wave 1 adds ten open East Asian Compatifont families (fifteen faces) covering Simplified Chinese, Traditional Chinese, Japanese, and Korean defaults from Windows and Microsoft Office. Every face is built from SIL Open Font License 1.1 bases (`Noto Sans CJK`, `Noto Serif CJK`, `Noto Sans`, `Noto Serif`, `Noto Sans Mono`, and `BIZ UDMincho`), passes `compatifont check` at zero advance-width tolerance across all compared characters, and is hosted in the public Hugging Face Bucket (`hf://buckets/osolmaz/compatifont`) as well as on `cdn.compatifont.com` and `@compatifont/fonts`.

## Families and bases

Each Windows target receives its own Compatifont family matching the target's regional glyph forms (`SC`, `TC`, `JP`, `KR`), style class (*Songti*/*Mingti*/*Mincho* vs *Heiti*/*Gothic*/*Godik*), and subfamily set (Regular-only for legacy single-weight families; Regular and Bold for modern two-weight families). None of the ten Windows targets ship native Italic faces.

| Compatifont family | Replaces | Region & style | Faces | Main CJK base (OFL-1.1) | Borrowed ASCII / sign base (OFL-1.1) |
| --- | --- | --- | --- | --- | --- |
| `Noto Serif SC CF` | `SimSun` | SC Songti | Regular | Noto Serif CJK SC VF | BIZ UDMincho (0.5 em mono serif) |
| `Noto Hei SC CF` | `SimHei` | SC Heiti | Regular | Noto Sans CJK SC VF | Noto Sans Mono VF (`wdth=62.5`) |
| `Noto Sans SC CF` | `Microsoft YaHei` | SC Heiti (humanist) | Regular, Bold | Noto Sans CJK SC VF | Noto Sans VF + Noto Sans Mono VF |
| `Noto Clean SC CF` | `DengXian` | SC Heiti (clean) | Regular, Bold | Noto Sans CJK SC VF | Noto Sans VF (`wdth=92`) + Noto Sans Mono VF |
| `Noto Serif TC CF` | `PMingLiU` | TC Mingti | Regular | Noto Serif CJK TC VF | Noto Serif VF (`wdth=85`) |
| `Noto Sans TC CF` | `Microsoft JhengHei` | TC Heiti (humanist) | Regular, Bold | Noto Sans CJK TC VF | Noto Sans VF + Noto Sans Mono VF |
| `Noto Sans JP CF` | `Yu Gothic` | JP Gothic (modern) | Regular, Bold | Noto Sans CJK JP VF | Noto Sans VF (`wdth=97`) |
| `Noto Gothic JP CF` | `MS Gothic` | JP Gothic (classic) | Regular | Noto Sans CJK JP VF | Noto Sans Mono VF (`wdth=62.5`) |
| `Noto Serif JP CF` | `MS Mincho` | JP Mincho | Regular | Noto Serif CJK JP VF | BIZ UDMincho + Noto Sans Mono VF (`wdth=62.5`) |
| `Noto Sans KR CF` | `Malgun Gothic` | KR Godik | Regular, Bold | Noto Sans CJK KR VF | Noto Sans VF (`wdth=95`) |

## Independent stroke-thickness matching

Static Windows CJK faces vary widely in stroke weight within the same nominal weight class ("Regular" or "Bold"), and Latin strokes inside a single Windows face are often heavier or lighter than its CJK strokes. Rather than scaling outlines unevenly, each recipe pins variable-font `wght` and `wdth` coordinates measured by `tools/stroke_weight.py` (unhinted `2 * ink_area / ink_perimeter` at 220 px/em) and instantiated deterministically by `tools/build/base_faces.py`.

| Target face | `cjk_wght` | Borrowed ASCII axis & uniform cap-height scale | `latin_wght` |
| --- | ---: | --- | ---: |
| `SimSun` Regular | `255` | BIZ UDMincho (`0.90x`) | static |
| `SimHei` Regular | `396` | Noto Sans Mono `wdth=62.5` (`0.96x`) | `438` |
| `Microsoft YaHei` Regular | `412` | Noto Sans `wdth=100` (`1.06x`) | `412` |
| `Microsoft YaHei` Bold | `798` | Noto Sans `wdth=100` (`1.059x`) | `691` |
| `DengXian` Regular | `326` | Noto Sans `wdth=92` (`0.91x`) + Mono `%` (`334`) | `340` |
| `DengXian` Bold | `477` | Noto Sans `wdth=92` (`0.909x`) + Mono `%` (`640`) | `598` |
| `PMingLiU` Regular | `200` | Noto Serif `wdth=85` (`0.92x`) | `295` |
| `Microsoft JhengHei` Regular | `318` | Noto Sans `wdth=100` (`1.06x`) | `366` |
| `Microsoft JhengHei` Bold | `485` | Noto Sans `wdth=100` (`1.059x`) | `513` |
| `Yu Gothic` Regular | `280` | Noto Sans `wdth=97` (`1.05x`) | `309` |
| `Yu Gothic` Bold | `650` | Noto Sans `wdth=97` (`1.05x`) | `640` |
| `MS Gothic` Regular | `435` | Noto Sans Mono `wdth=62.5` (`1.00x`) | `424` |
| `MS Mincho` Regular | `200` | BIZ UDMincho (`0.90x`) | static |
| `Malgun Gothic` Regular | `359` | Noto Sans `wdth=95` (`1.01x`) | `366` |
| `Malgun Gothic` Bold | `643` | Noto Sans `wdth=95` (`1.007x`) | `640` |

## Build pipeline and glyph refinements

Building at 15,000 to 30,000 glyphs per face surfaced several pipeline and glyph-level edge cases that were resolved cleanly across all ten recipes:

- **Full-width CJK sidebearings (`places = "base"`):** Ink-overlap alignment toward a closed glyph's bounding box can push symmetric full-width ideographs (such as `一`, `律`, `权`) close to their advance boundaries when the open design has wider horizontal bars. Setting `places = "base"` restores Noto's centered sidebearings for every glyph whose advance equals its base advance, eliminating neighbor collisions.
- **Shared-glyph splitting on replacements (`tools/build/borrowed_glyphs.py`):** Japanese Windows faces share one glyph between `U+005C` (backslash) and `U+00A5` (yen sign). Cloning shared glyphs before replacing a character ensures replacing `U+005C` never overwrites `U+00A5` or combining marks, and all three Japanese recipes explicitly borrow `U+00A5`.
- **Half-width Latin-1, punctuation, and box-drawing/geometric signs:** Proportional em/en dashes (`U+2013`–`U+2014`) and punctuation (`U+2018`–`U+2022`, `U+2025`–`U+2026`) are borrowed and centered so dashes join cleanly and ellipses sit on the baseline where expected; proportional sans families keep barless `I` (`U+0049`) from Noto CJK; half-width Latin-1 characters on monospaced-ASCII families and non-full-width `U+2500`–`U+25FF` box-drawing and geometric shapes are borrowed from `Noto Sans Mono` or `BIZ UDMincho` so adjacent blocks and circles do not collide.
- **Missing `GDEF` guard (`tools/build/office_values.py`):** Faces with `GPOS` and no `GDEF` (`SimHei`, `DengXian`, `Malgun Gothic`, `Microsoft YaHei Bold`) now initialize `GDEF` lazily only when mark-to-mark groups are written.
- **Bounded bitmap cache (`tools/build/ink_overlap.py`):** Capping `Face.drawn` at 32 entries reduces peak memory during 29,000-glyph builds from 6–9 GiB per worker to roughly 30 MiB per worker.
- **Off-Git binary distribution (`tools/build/bucket.py` and `scripts/bucket-fetch.mjs`):** Each CJK `.ttf` weighs 5 to 14 MB (below Cloudflare Pages' 25 MiB per-file limit, above crates.io's 10 MiB crate limit). Binaries are stored in `hf://buckets/osolmaz/compatifont`, verified against committed `compatifont.toml` and `SHA256SUMS` digests at build and CDN assembly time, and served from `https://cdn.compatifont.com/latest/` and `@compatifont/fonts`.

## Verification

- Every face passed `compatifont check` at tolerance `0` on all shared advance widths, kerning tables, and line metrics; exact per-script counts live in each family's `checks/` folder and the README widths table.
- `compatifont validate .` passes across all descriptions and check files in the repository.
- Visual side-by-side verification against the Windows reference faces confirmed clean rendering across Simplified Chinese, Traditional Chinese, Japanese, Korean, Latin, and symbol specimens in regular, bold, italic, and bold-italic documents.

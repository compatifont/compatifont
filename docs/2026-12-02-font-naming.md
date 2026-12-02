# Font naming policy

## TL;DR

Compatifont keeps all existing Wave 1 East Asian family names unchanged and avoids breaking renames. Dedicated unreserved bases keep their own name plus `CF` (`Arimo CF`, `Tinos CF`, `WenKai CF`). Shared-base families either blend a cue from the matched font with the base name (`Helvimo CF` for Helvetica from Arimo) or pair `Noto` with a free generic style word (`Noto Hei SC CF`, `Noto Gothic JP CF`, `Noto FangSong SC CF`, `Noto Dotum KR CF`). Only true overflow families where no free style slot remains (such as `Meiryo` and `Yu Mincho`) take a distinct regional place name plus style and `CF`.

## Why shared base names need clear rules

Several matched fonts share one open base. `SimSun`, `NSimSun`, `PMingLiU`, `MingLiU`, `MS Mincho`, `MS PMincho`, `Yu Mincho`, and `Batang` all build on Noto Serif CJK, while `Microsoft YaHei`, `DengXian`, `SimHei`, `Microsoft JhengHei`, `Yu Gothic`, `MS Gothic`, `Meiryo`, `Malgun Gothic`, and `Dotum` all build on Noto Sans CJK. In Latin, `Helvetica` and `Helvetica Neue` can share outlines with Arimo alongside `Arial`.

Machine matching never depends on the described font's family name. Each family's `compatifont.toml` and `catalog.json` map the exact matched font names to the described font. Family names exist for humans reading a font menu, a PDF font table, or a package list, and to stay clear of third-party trademarks and Reserved Font Names.

## Owner's initial thoughts

Onur, 2026-12-02:

> Another point so we don't need to make it perfectly symmetric. Like, first of all, most the font most people know is Arial, and it's actually based on Helvetica. We will also create an open variant of Helvetica, namely. Neue Havitika and the variants of Arimo that will map to it cleanly.
>
> But we won't really, you know, name it Arimo H.... or sth like that
>
> We might name it Helvimo
>
> So, the guiding principle is: I don't know if because I'm not like I'm neither Chinese, Korean, nor Japanese, but the principle is if there is a font everybody knows by name, and that is like the default font, like everybody for this, like the whole world knows Arial and Times New Roman, these can get their own, you know. Shorter names, or like these could just map to Noto JP/KR/CN or sth
>
> And then, for lesser known fonts that people also know, we could do something like the naming convention you suggested.

## The naming rules

Every published Compatifont family ends in `CF`, uses printable ASCII in file names and PostScript names, and avoids copying a matched font's trademarked name verbatim or using any Reserved Font Name of its open bases. Families do not have to follow one symmetric template; pick the first rule below that fits cleanly.

### 1. One-to-one unreserved open base

When a described font is built from a dedicated open base whose license reserves no font name, keep the base's name plus `CF`. Existing examples are `Arimo CF`, `Tinos CF`, `Caladea CF`, `Intos CF`, `Gelasio CF`, and `Comic Relief CF`. In East Asian Wave 2, a `KaiTi` drop-in built from LXGW WenKai follows the same rule (`WenKai CF`).

### 2. Blend from the base and matched font, or `Noto` plus a generic style word

When multiple matched fonts share an open base, combine the base with a cue from the matched font:

- **Latin blends.** Combine a short cue from the matched font with the base name (for example `Helvimo CF` for Helvetica built from Arimo, following the same echo pattern as `Arial` to `Arimo` and `Times` to `Tinos`). Never bolt clunky target suffixes like `Arimo H` onto a base name.
- **East Asian `Noto <Style> <Region> CF`.** Pair `Noto` with a free generic style word (`Sans`, `Serif`, `Hei`, `Gothic`, `FangSong`, `Kai`, `Round`, `Batang`, `Dotum`, `Gulim`, `Gungsuh`) plus the region code and `CF`. Because these are generic typeface style words in Chinese, Japanese, and Korean, each free style slot maps cleanly without colliding or touching a trademark.

### 3. Distinct overflow names (`<Place> <Style> CF` or standalone name)

When a matched font shares a base and its generic style slots are already taken (or its dedicated base has a Reserved Font Name), give it its own distinct name:

- **Latin reserved-base families** take a short standalone name plus `CF` (`Celeborn CF` for Calibri, `Curunír CF` for Courier New, `Sindar CF` for Segoe UI).
- **East Asian overflow families** take a regional place name plus style class and `CF` (`<Place> <Style> CF`), where `<Place>` is a short, easy-to-pronounce mountain, river, valley, island, or landmark from that script's region, in plain ASCII, checked against existing font names.

### 4. Sub-variants and sibling faces

Sibling faces from the same matched family or `.ttc` collection reuse the parent's root. Existing Latin examples are `Arimo CF` / `Arimo Narrow CF`, `Caladea CF` / `Caladea Math CF`, and `Intos CF` / `Intos Display CF`. East Asian sibling faces follow the same pattern (`<Root> CF`, `<Root> UI CF`, `<Root> Mono CF`, or proportional/fixed pairs such as `Noto Gothic JP CF`, `Noto PGothic JP CF`, and `Noto UI Gothic JP CF`).

## East Asian naming map

All published Wave 1 families stay as they are, with zero breaking renames. Wave 2 families use dedicated base names or free generic `Noto <Style> <Region> CF` slots first, and only true overflow targets (`Yu Mincho` and `Meiryo`) take regional place names.

### Simplified Chinese (SC)

| Matched font | Rule | Family name | Status | Siblings |
| --- | --- | --- | --- | --- |
| `SimSun` | Rule 2 (`Noto` + style) | `Noto Serif SC CF` | Keep as-is | `NSimSun` (`Noto Serif SC Mono CF`) |
| `Microsoft YaHei` | Rule 2 (`Noto` + style) | `Noto Sans SC CF` | Keep as-is | `Microsoft YaHei UI` (`Noto Sans SC UI CF`) |
| `SimHei` | Rule 2 (`Noto` + style) | `Noto Hei SC CF` | Keep as-is | none |
| `DengXian` | Wave 1 shipped | `Noto Clean SC CF` | Keep as-is | none |
| `FangSong` | Rule 2 (`Noto` + style) | `Noto FangSong SC CF` | Wave 2 | none |
| `KaiTi` | Rule 1 (1:1 base) | `WenKai CF` (LXGW WenKai) | Wave 2 | none |
| `YouYuan` | Rule 2 (`Noto` + style) | `Noto Round SC CF` | Wave 2 | none |

### Traditional Chinese (TC)

| Matched font | Rule | Family name | Status | Siblings |
| --- | --- | --- | --- | --- |
| `PMingLiU` | Rule 2 (`Noto` + style) | `Noto Serif TC CF` | Keep as-is | `MingLiU` (`Noto Serif TC Mono CF`) |
| `Microsoft JhengHei` | Rule 2 (`Noto` + style) | `Noto Sans TC CF` | Keep as-is | `Microsoft JhengHei UI` (`Noto Sans TC UI CF`) |
| `DFKai-SB` | Rule 2 (`Noto` + style) | `Noto Kai TC CF` | Wave 2 | none |

### Japanese (JP)

| Matched font | Rule | Family name | Status | Siblings |
| --- | --- | --- | --- | --- |
| `MS Mincho` | Rule 2 (`Noto` + style) | `Noto Serif JP CF` | Keep as-is | `MS PMincho` (`Noto Serif JP P CF`) |
| `Yu Gothic` | Rule 2 (`Noto` + style) | `Noto Sans JP CF` | Keep as-is | `Yu Gothic UI` (`Noto Sans JP UI CF`) |
| `MS Gothic` | Rule 2 (`Noto` + style) | `Noto Gothic JP CF` | Keep as-is | `MS PGothic` (`Noto PGothic JP CF`), `MS UI Gothic` (`Noto UI Gothic JP CF`) |
| `Yu Mincho` | Rule 3 (overflow) | `Aso Mincho CF` (Mount Aso) | Wave 2 | none |
| `Meiryo` | Rule 3 (overflow) | `Izu Gothic CF` (Izu Peninsula) | Wave 2 | `Meiryo UI` (`Izu Gothic UI CF`) |

### Korean (KR)

| Matched font | Rule | Family name | Status | Siblings |
| --- | --- | --- | --- | --- |
| `Malgun Gothic` | Rule 2 (`Noto` + style) | `Noto Sans KR CF` | Keep as-is | none |
| `Batang` | Rule 2 (`Noto` + style) | `Noto Serif KR CF` (or `Noto Batang KR CF`) | Wave 2 | `BatangChe` (`... Mono CF`) |
| `Dotum` | Rule 2 (`Noto` + style) | `Noto Dotum KR CF` | Wave 2 | `DotumChe` (`Noto Dotum KR Mono CF`) |
| `Gulim` | Rule 2 (`Noto` + style) | `Noto Gulim KR CF` | Wave 2 | `GulimChe` (`Noto Gulim KR Mono CF`) |
| `Gungsuh` | Rule 2 (`Noto` + style) | `Noto Gungsuh KR CF` | Wave 2 | `GungsuhChe` (`Noto Gungsuh KR Mono CF`) |

## Latin naming notes

Existing Latin families already follow these rules. Dedicated unreserved bases keep their own names (`Arimo CF`, `Tinos CF`, `Caladea CF`, `Intos CF`, `Gelasio CF`, `Comic Relief CF`), while families whose base reserves its name or that carry a distinct standalone name use that name (`Celeborn CF`, `Curunír CF`, `Sindar CF`).

Future Latin families derived from an existing Compatifont base take a short blend from the matched font and base name (for example `Helvimo CF` for Helvetica and Helvetica Neue built from Arimo).

## Open checks before public launch

1. **Trademark review.** Include blended names (`Helvimo CF`), literary names (`Celeborn`, `Curunír`, `Sindar`), and overflow place names (`Aso Mincho CF`, `Izu Gothic CF`) in the pre-launch trademark check.
2. **Korean serif slot.** When building `Batang` in Wave 2, pick between `Noto Serif KR CF` (matching `Noto Serif SC/TC/JP CF`) and `Noto Batang KR CF` (matching `Noto Dotum/Gulim/Gungsuh KR CF`).

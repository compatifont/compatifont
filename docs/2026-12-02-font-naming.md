# Font naming policy

## TL;DR

Compatifont does not force every described font into one mechanical naming template, and it never tacks awkward modifiers onto a shared base name such as `Arimo H` or `Noto Clean SC CF`. The flagship default fonts that everyone knows by name keep short, direct names (such as `Arimo CF`, `Tinos CF`, `Celeborn CF`, a short coined name for Helvetica, or at most one canonical `Noto Sans` or `Noto Serif` slot per East Asian region). Every other font derived from a shared base gets a distinct, readable name using a regional place name and style class plus `CF`, while any font built from a one-to-one unreserved open base keeps that base's name plus `CF`.

## Why shared base names break down

Several matched fonts often share one open base. For example, `SimSun`, `NSimSun`, `PMingLiU`, `MingLiU`, `MS Mincho`, `MS PMincho`, `Yu Mincho`, and `Batang` all build on Noto Serif CJK, while `Microsoft YaHei`, `DengXian`, `SimHei`, `Microsoft JhengHei`, `Yu Gothic`, `MS Gothic`, `Meiryo`, `Malgun Gothic`, and `Dotum` all build on Noto Sans CJK. In Latin, `Helvetica` and `Helvetica Neue` can share outlines with Arimo alongside `Arial`.

Naming every derived family `Noto <Adjective> <Region> CF` runs out of plain words immediately. Japanese sans already used `Noto Sans JP CF` and `Noto Gothic JP CF`, leaving no clear names for `Meiryo`, `Meiryo UI`, `Yu Gothic UI`, `MS PGothic`, or `MS UI Gothic`. Names like `Noto Clean SC CF`, `Noto Hei SC CF`, and `Noto Gothic JP CF` also look nearly identical in a font list or fidelity popover, so a reader cannot tell which family is which.

Machine matching never depends on the described font's family name. Each family's `compatifont.toml` and `catalog.json` map the exact matched font names to the described font. Family names exist for humans reading a font menu, a PDF font table, or a package list, and to keep every published font clear of third-party trademarks and Reserved Font Names.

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

## The naming rule

Every published Compatifont family ends in `CF`, uses printable ASCII in file names and PostScript names, and avoids both the matched font's trademarked name and any Reserved Font Name of its open bases. Within those bounds, naming follows two tiers.

### 1. One-to-one unreserved open base

When a described font is built from a dedicated open base whose license reserves no font name, keep the base's name plus `CF`. Existing examples are `Arimo CF`, `Tinos CF`, `Caladea CF`, `Intos CF`, `Gelasio CF`, and `Comic Relief CF`. In East Asian Wave 2, a `KaiTi` drop-in built from LXGW WenKai would follow the same rule (`WenKai CF`).

### 2. Tier 1: Flagship and universal default fonts

The handful of matched fonts that nearly every reader of a script knows by name and treats as a default earn short, direct names that stand on their own.

- **Latin flagships** take a short standalone name plus `CF`. Examples are `Arimo CF` (Arial), `Tinos CF` (Times New Roman), `Celeborn CF` (Calibri), `Curunír CF` (Courier New), `Sindar CF` (Segoe UI), and `Intos CF` (Aptos). A future Helvetica family built from Arimo takes its own short coined name (such as `Helvimo CF`, subject to trademark review), leaving `Arimo` clean of target suffixes.
- **East Asian flagships** may use the plain canonical `Noto Sans <Region> CF` or `Noto Serif <Region> CF` name at most once per region and style class, reserved strictly for that region's primary default sans and primary default serif. No extra adjective words (`Clean`, `Hei`, `Gothic`) are added onto `Noto` to fit a second family into the same region.

### 3. Tier 2: Secondary and specific-purpose fonts

Every other matched font that shares a base (or whose dedicated base has a Reserved Font Name) gets its own distinct name using a geographic root plus its regional style class and `CF`:

`<Place> <Style> CF`

- **`<Place>`** is a short, easy-to-pronounce mountain, river, valley, island, or landmark from that script's region, in plain ASCII, checked to avoid existing font names.
- **`<Style>`** is the standard regional style class (`Song`, `Hei`, `Ming`, `Mincho`, `Gothic`, `FangSong`, `Kai`, `Batang`, `Round`, `Brush`) so a reader can tell serif, sans, rounded, and brush families apart at a glance.

### 4. Sub-variants and sibling faces

Sibling faces from the same matched family or `.ttc` collection reuse the parent's root. Existing Latin examples are `Arimo CF` / `Arimo Narrow CF`, `Caladea CF` / `Caladea Math CF`, and `Intos CF` / `Intos Display CF`. East Asian sibling faces follow the same pattern (`<Root> CF`, `<Root> UI CF`, `<Root> Mono CF`, or proportional/fixed pairs such as `Kiso Gothic CF`, `Kiso PGothic CF`, and `Kiso UI Gothic CF`).

## Proposed East Asian naming map

Under the two-tier rule, the canonical `Noto Serif <Region> CF` and `Noto Sans <Region> CF` slots hold the single primary serif and primary sans for each region. The awkward Wave 1 adjective names (`Noto Clean SC CF`, `Noto Hei SC CF`, `Noto Gothic JP CF`) and all shared-base Wave 2 families move to `<Place> <Style> CF`.

### Simplified Chinese (SC)

| Matched font | Tier | Current name | Proposed name | Siblings |
| --- | --- | --- | --- | --- |
| `SimSun` | Tier 1 | `Noto Serif SC CF` | `Noto Serif SC CF` | `NSimSun` (`Noto Serif SC Mono CF`) |
| `Microsoft YaHei` | Tier 1 | `Noto Sans SC CF` | `Noto Sans SC CF` | `Microsoft YaHei UI` (`Noto Sans SC UI CF`) |
| `DengXian` | Tier 2 | `Noto Clean SC CF` | `Qilian Hei CF` (Qilian Mountains) | none |
| `SimHei` | Tier 2 | `Noto Hei SC CF` | `Emei Hei CF` (Mount Emei) | none |
| `FangSong` | Tier 2 | pending | `Lushan FangSong CF` (Mount Lu) | none |
| `KaiTi` | Rule 1 or Tier 2 | pending | `WenKai CF` (if 1:1 LXGW WenKai) or `Taihang Kai CF` | none |
| `YouYuan` | Tier 2 | pending | `Minjiang Round CF` (Min River) | none |

### Traditional Chinese (TC)

| Matched font | Tier | Current name | Proposed name | Siblings |
| --- | --- | --- | --- | --- |
| `PMingLiU` | Tier 1 | `Noto Serif TC CF` | `Noto Serif TC CF` | `MingLiU` (`Noto Serif TC Mono CF`) |
| `Microsoft JhengHei` | Tier 1 | `Noto Sans TC CF` | `Noto Sans TC CF` | `Microsoft JhengHei UI` (`Noto Sans TC UI CF`) |
| `DFKai-SB` | Tier 2 | pending | `Tamsui Kai CF` (Tamsui River) | none |

### Japanese (JP)

| Matched font | Tier | Current name | Proposed name | Siblings |
| --- | --- | --- | --- | --- |
| `MS Mincho` | Tier 1 | `Noto Serif JP CF` | `Noto Serif JP CF` | `MS PMincho` (`Noto Serif JP P CF`) |
| `Yu Gothic` | Tier 1 | `Noto Sans JP CF` | `Noto Sans JP CF` | `Yu Gothic UI` (`Noto Sans JP UI CF`) |
| `MS Gothic` | Tier 2 | `Noto Gothic JP CF` | `Kiso Gothic CF` (Kiso Valley) | `MS PGothic` (`Kiso PGothic CF`), `MS UI Gothic` (`Kiso UI Gothic CF`) |
| `Yu Mincho` | Tier 2 | pending | `Aso Mincho CF` (Mount Aso) | none |
| `Meiryo` | Tier 2 | pending | `Izu Gothic CF` (Izu Peninsula) | `Meiryo UI` (`Izu Gothic UI CF`) |

### Korean (KR)

| Matched font | Tier | Current name | Proposed name | Siblings |
| --- | --- | --- | --- | --- |
| `Malgun Gothic` | Tier 1 | `Noto Sans KR CF` | `Noto Sans KR CF` | none |
| `Batang` | Tier 1 or Tier 2 | pending | `Noto Serif KR CF` or `Jiri Batang CF` (Jirisan) | `BatangChe` (`... Mono CF`) |
| `Dotum` | Tier 2 | pending | `Seorak Gothic CF` (Seoraksan) | `DotumChe` (`Seorak Gothic Mono CF`) |
| `Gulim` | Tier 2 | pending | `Taebaek Round CF` (Taebaek Mountains) | `GulimChe` (`Taebaek Round Mono CF`) |
| `Gungsuh` | Tier 2 | pending | `Sobaek Brush CF` (Sobaek Mountains) | `GungsuhChe` (`Sobaek Brush Mono CF`) |

## Latin naming notes

Existing Latin families already follow this policy. Dedicated unreserved bases keep their own names (`Arimo CF`, `Tinos CF`, `Caladea CF`, `Intos CF`, `Gelasio CF`, `Comic Relief CF`), while families whose base reserves its name or that carry a distinct standalone name use that name (`Celeborn CF`, `Curunír CF`, `Sindar CF`).

Future Latin flagships derived from an existing Compatifont base, such as `Helvetica` and `Helvetica Neue` built from Arimo, take their own short coined name (for example `Helvimo CF`), leaving `Arimo` free of target suffixes.

## Open checks before renaming

1. **Trademark review.** Before public launch, check close coined names (such as `Helvimo CF` near Monotype's `Helvetica`) and literary names (`Celeborn`, `Curunír`, `Sindar`) with a trademark lawyer, and verify that none of the chosen regional place names collide with existing font trademarks.
2. **Japanese and Korean Tier 1 slots.** Confirm whether `MS Mincho` or `Yu Mincho` is the better holder of `Noto Serif JP CF`, whether `Yu Gothic` or `MS Gothic` is the better holder of `Noto Sans JP CF`, and whether `Batang` should take `Noto Serif KR CF` or `Jiri Batang CF`.
3. **Rename window.** Rename the Wave 1 East Asian families that carry extra adjectives (`Noto Clean SC CF`, `Noto Hei SC CF`, `Noto Gothic JP CF`) before the first stable catalog release so downstream consumers do not pin them permanently.

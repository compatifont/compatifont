# East Asian fonts plan

> **Status:** Wave 1 is complete and published — see [docs/2026-12-01-east-asian-wave1.md](2026-12-01-east-asian-wave1.md) for the final ten families, solved variable-font stroke weights, pipeline refinements, and verification results.

## TL;DR

Compatifont currently ships 13 font families covering Latin, Greek, Cyrillic, Arabic, Hebrew, Indic, math and symbols, with no East Asian fonts or bases yet. To match Word for Windows on East Asian documents, each Windows family will get its own Compatifont family pairing a regional open base (Simplified Chinese, Traditional Chinese, Japanese, or Korean) in the matching typographic style with the closed font's metrics and widths. Before starting the first draft, five decisions need confirmation (build order, Latin width pairing, character coverage scope, file packaging, and family names).

## Scope and current state

This plan lays out the terminology, target inventory, open base candidates, and rollout order for adding East Asian drop-in fonts to Compatifont, along with the tooling checks needed first. The Windows reference fonts are already on disk in `~/scratch/libooxml/office-fonts/` (21 files across four regions). Every file uses TrueType outlines, which matches Compatifont's `glyf` build pipeline, and 20 of the 21 carry vertical-layout tables (`vhea` and `vmtx`).

The checker specification in `docs/SPEC.md` already defines vertical table checks (`vhea`, `vmtx` and `VORG`), while `tools/build/face_file.py` reads individual faces out of `.ttc` collections (`FILE#N`). The repository still lacks East Asian bases under `bases/` and East Asian recipes under `fonts/`. We also have no timing data yet for `build.py` or `ink_overlap.py` at 16,000 to 34,000 glyphs per face.

## East Asian typeface terminology

Latin terms like "serif" and "sans-serif" fit East Asian type poorly, because East Asian letterforms grew out of brush calligraphy and woodblock printing. Using the standard regional style names keeps each language's design traditions distinct.

### Main style classes

| Style class | Regional names | Visual character | Windows examples |
| --- | --- | --- | --- |
| Modulated print (serif-like) | **Songti** (宋体, mainland China), **Mingti** (明體, Taiwan and Hong Kong), **Mincho** (明朝, Japan), **Batang** (바탕) or **Myeongjo** (명조, Korea) | Thin horizontal strokes with thick vertical strokes and sharp triangular endings (*uroko* in Japanese) at stroke ends | `SimSun`, `PMingLiU`, `MS Mincho`, `Yu Mincho`, `Batang` |
| Even-stroke sans (gothic or humanist) | **Heiti** (黑体, China), **Gothic** (ゴシック, Japan), **Dotum** (돋움) or **Godik** (고딕, Korea) | Uniform or gently modulated strokes without triangular endings, while modern humanist variants open up counters and soften stroke ends | `DengXian`, `Microsoft YaHei`, `Microsoft JhengHei`, `Yu Gothic`, `MS Gothic`, `Meiryo`, `Malgun Gothic`, `SimHei` |
| Rounded | **Yuanti** (圆体, China), **Maru Gothic** (丸ゴシック, Japan), **Gulim** (굴림, Korea) | Stroke endings and corners are rounded. Japanese *Maru Gothic* also uses softer, rounder kana and looser rhythm than Chinese *Yuanti* or Korean *Gulim* | `YouYuan` (幼圆), `Gulim`, Japanese rounded faces |
| Regular script (calligraphic) | **Kaiti** (楷体, China), **Kaisho** (楷書, Japan), **Gungsuh** (궁서, Korea) | Formal brush handwriting with visible entry angles and flowing hooks | `KaiTi`, `Gungsuh` |
| Imitation Song | **FangSong** (仿宋, China) | Narrower, slanted horizontal strokes and light calligraphic weight, standard in Chinese government and legal documents | `FangSong`, `STFangsong` |

### Term origins

- **Songti** (宋体) combines *Song* (宋, Song dynasty, 960 to 1279) with *ti* (体, "body" or "style"), after Song woodblock printing where cutting along the grain kept horizontal strokes thin and vertical strokes thick.
- **Mingti** (明體), **Mincho** (明朝) and **Myeongjo** (명조) combine *Ming* (明, Ming dynasty, 1368 to 1644) with *ti* ("style") or *chao* (朝, "dynasty"). The print style began under the Song, sharpened into its familiar form under the Ming, and reached Japan and Korea as Ming-era lead type in the 1800s, which is why mainland China names it after the Song while Taiwan, Hong Kong, Japan and Korea name it after the Ming.
- **Uroko** (鱗) is Japanese for "fish scale" and names the small triangular wedge at the right end of a horizontal stroke where a brush originally pressed down to stop.
- **Batang** (바탕) is a native Korean word meaning "ground" or "foundation" (standard body text), adopted by the Korean Ministry of Culture in 1993 to replace *Myeongjo*.
- **Heiti** (黑体) means "black style" (*hei* 黑 "black" plus *ti* 体 "style"), because thick uniform strokes make a page look darker than Songti.
- **Gothic** (ゴシック) and **Godik** (고딕) come from 19th-century English and American printing, which called sans-serif faces "Gothic" (as in Franklin Gothic). Japan kept the borrowed name (*Goshikku*) for even-stroke Japanese type, and Korean adopted it as *Godik*.
- **Dotum** (돋움) comes from native Korean *dot-uda* (돋우다, "to raise up" or "make stand out"), coined alongside *Batang* in 1993 for even-stroke type that stands out crisply on the page.
- **Yuanti** (圆体) means "round style" (*yuan* 圆 "round" plus *ti* 体), while **YouYuan** (幼圆) adds *you* (幼, "slender" or "delicate") to mean "slender round". **Maru Gothic** (丸ゴシック) adds *maru* (丸, "round" or "circle") to *Gothic*. **Gulim** (굴림) comes from native Korean *gul-lida* (굴리다, "to roll") and means "rolled" or "rounded".
- **Kaiti** (楷体) and **Kaisho** (楷書) use *kai* (楷, "model" or "standard", originally a straight-growing tree used as a metaphor for order) with *ti* ("style") or *sho* (書, "writing"), naming the standard brush script children still learn first. **Gungsuh** (궁서, 宮書) means "palace script" (*gung* 宮 "palace" plus *seo* 書 "writing"), after the Hangul brush style developed by Joseon-era royal court ladies.
- **FangSong** (仿宋) literally means "imitation Song" (*fang* 仿 "imitate" plus *Song* 宋). Type designers in Beijing created it in 1915 to revive the softer, calligraphic woodblock look of actual Song-dynasty books after "Songti" had settled into the stiffer Ming-era form.
- **Hanzi** (汉字), **Kanji** (漢字) and **Hanja** (漢字) are the same two characters, *Han* (漢, the Han dynasty) plus *zi/ji/ja* (字, "character"), pronounced in Chinese, Japanese and Korean.
- **Kana** (仮名) combines *ka* (仮, "borrowed" or "provisional") with *na* (名, "name" or "character"), contrasted with *Mana* (真名, "true characters", meaning Kanji). **Hiragana** (平仮名) means "plain kana" and **Katakana** (片仮名) means "fragmentary kana", because each Katakana sign comes from one piece of a Kanji.
- **Hangul** (한글) combines native Korean *han* (한, "great" and "Korean") with *geul* (글, "script" or "writing"), coined in the 1910s.
- **Zenkaku** (全角) and **Hankaku** (半角) literally mean "full square" and "half square", from the square em body of East Asian movable type.

### Writing systems and widths

Four writing-system details affect how Compatifont must build and test these fonts.

1. **Shared ideographs with regional shapes (Han unification).** Chinese characters are called **Hanzi** (汉字/漢字) in Chinese, **Kanji** (漢字) in Japanese, and **Hanja** (漢字) in Korean. Unicode assigns one code point to a shared character even when mainland China (`SC`), Taiwan and Hong Kong (`TC`/`HK`), Japan (`JP`), and Korea (`KR`) draw it with different stroke structures (for example `直`, `骨`, `海`, and `令`). Punctuation placement also differs across regions, with commas and full stops sitting at the lower left in Japanese and Simplified Chinese while Traditional Chinese centers them inside the em square.
2. **Phonetic scripts alongside ideographs.** Japanese fonts pair Kanji with **Kana** (**Hiragana** and **Katakana**), which carry much of a Japanese page's visual texture and humanist or rounded feel. Korean fonts pair Hanja with **Hangul** (11,172 precomposed syllables in modern fonts).
3. **Full-width, half-width and proportional Latin.** Ideographs occupy a square em box (**full-width**, *zenkaku*). Inside the same font, ASCII characters and punctuation may be half-width (*hankaku*, 0.5 em monospace, as in `NSimSun` and `MS Mincho`) or proportional (as in `SimSun`, `MS PGothic`, `PMingLiU`, `Yu Gothic`, `Microsoft YaHei` and `Malgun Gothic`).
4. **Embedded bitmaps and small em squares.** Older Windows CJK fonts (`SimSun`, `MS Gothic`, `MS Mincho`, `MingLiU`, `Batang` and `Gulim`) use small `unitsPerEm` values (256 or 1024) and ship `EBDT` bitmap strikes for small screen sizes. Modern Windows CJK fonts (`DengXian`, `Microsoft YaHei`, `Microsoft JhengHei`, `Yu Gothic`, `Meiryo` and `Malgun Gothic`) use `unitsPerEm = 2048`. The modern Chinese UI families (`DengXian`, `YaHei` and `JhengHei`) also carry `hdmx` device-width tables.

## Language and style separation

Each Windows East Asian family gets its own Compatifont family. We will keep Chinese bases for Chinese targets and Japanese bases for Japanese targets, and we will match Song or Mincho families with Song or Mincho bases instead of Gothic ones.

Keeping every family separate solves two problems at once. First, every Windows family has its own line metrics and proportional Latin widths, so merging two targets into one font breaks drop-in layout compatibility. Second, readers immediately spot wrong regional stroke forms or a mismatched style class, such as Simplified Chinese stroke forms inside a Japanese document or pointed Mincho strokes replaced by rounded Maru Gothic.

The difference between Japanese rounded and Chinese rounded faces follows the same rule. A Japanese rounded target pairs with a Japanese *Maru Gothic* open base (with Japanese kana and Japanese Kanji forms), while a Chinese rounded target pairs with a Chinese *Yuanti* open base and a Korean rounded target (`Gulim`) pairs with a Korean rounded base.

## Windows target inventory

The table below measures the 21 Windows East Asian font files in `~/scratch/libooxml/office-fonts/`. Sizes are per file on disk, and `.ttc` collections bundle multiple sibling faces (typically proportional and monospaced, or regular and UI).

| Region | Style class | Windows family (file) | Sibling faces in `.ttc` | Code points | `upem` | Vertical (`vhea`/`vmtx`) | Extra table | File size |
| --- | --- | --- | --- | ---: | ---: | --- | --- | ---: |
| SC | Songti | `SimSun` (`simsun.ttc`) | `NSimSun` | 28,806 | 256 | yes | `EBDT` | 17.2 MB |
| SC | Heiti (clean) | `DengXian` (`Deng.ttf`, `Dengb.ttf`) | none | 28,807 | 2048 | yes | `hdmx` | 15.3 / 15.5 MB |
| SC | Heiti (humanist) | `Microsoft YaHei` (`msyh.ttc`, `msyhbd.ttc`) | `Microsoft YaHei UI` | 29,898 | 2048 | yes | `hdmx` | 18.8 / 16.1 MB |
| SC | Heiti (classic) | `SimHei` (`simhei.ttf`) | none | 28,522 | 256 | yes | none | 9.3 MB |
| SC | Kaiti | `KaiTi` (`simkai.ttf`) | none | 28,522 | 256 | yes | none | 11.2 MB |
| SC | FangSong | `FangSong` (`simfang.ttf`) | none | 28,522 | 256 | yes | none | 10.1 MB |
| SC | Yuanti (rounded) | `YouYuan` (`SIMYOU.TTF`) | none | 21,982 | 256 | no | none | 6.4 MB |
| TC | Heiti (humanist) | `Microsoft JhengHei` (`msjh.ttc`, `msjhbd.ttc`) | `Microsoft JhengHei UI` | 29,593 | 2048 | yes | `hdmx` | 20.4 / 13.8 MB |
| TC | Mingti | `MingLiU` / `PMingLiU` (`mingliu7_10.ttc`) | `MingLiU_HKSCS`, `MingLiU_MSCS` | 28,991 to 33,877 | 1024 | yes | `EBDT` | 26.4 MB |
| JP | Mincho | `MS Mincho` (`msmincho5_32.ttc`) | `MS PMincho` | 16,134 | 256 | yes | `EBDT` | 9.6 MB |
| JP | Gothic (modern) | `Yu Gothic` (`YuGothR.ttc`, `YuGothB.ttc`) | `Yu Gothic UI` | 16,536 | 2048 | yes | none | 13.2 / 14.1 MB |
| JP | Gothic (classic) | `MS Gothic` (`msgothic.ttc`) | `MS UI Gothic`, `MS PGothic` | 16,127 | 256 | yes | `EBDT` | 8.6 MB |
| JP | Gothic (humanist) | `Meiryo` (`meiryo6_51.ttc`) | `Meiryo Italic`, `Meiryo UI` | 17,189 | 2048 | yes | none | 9.1 MB |
| KR | Godik (humanist) | `Malgun Gothic` (`malgun.ttf`, `malgunbd.ttf`) | none | 27,133 | 2048 | yes | none | 12.8 / 12.0 MB |
| KR | Batang / Myeongjo | `Batang` (`batang5_03.ttc`) | `BatangChe`, `Gungsuh`, `GungsuhChe` | 20,609 | 1024 | yes | `EBDT` | 15.5 MB |
| KR | Gulim (rounded) | `Gulim` (`gulim5_04.ttc`) | `GulimChe`, `Dotum`, `DotumChe` | 20,606 | 1024 | yes | `EBDT` | 12.9 MB |

## Open base font candidates

Every base font must carry an open license (OFL-1.1 or Apache-2.0) and match the target's region and style class. Because `AGENTS.md` forbids stretching or scaling outlines to force widths, each base must be evaluated on both CJK coverage and proportional Latin width fit.

| Region and style | Primary OFL base candidates | Notes on fit and coverage |
| --- | --- | --- |
| SC Songti (`SimSun`) | **Noto Serif CJK SC** (TTF), Source Han Serif SC | Full CJK coverage. Verify proportional Latin widths against `SimSun`. |
| SC Heiti (`DengXian`, `Microsoft YaHei`, `SimHei`) | **Noto Sans CJK SC** (TTF), IBM Plex Sans SC | Noto Sans CJK SC covers the full GB18030 set. Test whether its Latin glyphs fit `YaHei` and `DengXian` or need a borrowed Latin base. |
| SC Kaiti (`KaiTi`) | **LXGW WenKai** (OFL-1.1) | Authentic Simplified Chinese regular brush script. Check coverage gaps beyond roughly 20,000 characters. |
| SC FangSong (`FangSong`) | FandolFang and open FangSong candidates | Verify license and coverage before committing because the open pool is smaller than for Song or Hei. |
| SC Yuanti (`YouYuan`) | **Resource Han Rounded SC** (OFL-1.1) | Chinese rounded terminals derived from Source Han Sans SC. |
| TC Mingti (`PMingLiU`, `MingLiU`) | **Noto Serif CJK TC** (TTF) | Taiwan standard glyph forms and centered punctuation. |
| TC Heiti (`Microsoft JhengHei`) | **Noto Sans CJK TC** (TTF), Chiron Hei HK | Check Big5 and Hong Kong extensions against `msjh.ttc`. |
| JP Mincho (`MS Mincho`, `Yu Mincho`) | **Noto Serif CJK JP** (TTF), **BIZ UDMincho**, Shippori Mincho | `BIZ UDMincho` sits closer to classic Japanese Office proportions. Check coverage against JIS X 0213. |
| JP Gothic (`Yu Gothic`, `MS Gothic`, `Meiryo`) | **Noto Sans CJK JP** (TTF), **BIZ UDPGothic**, IBM Plex Sans JP, M PLUS 1p | `BIZ UDPGothic` and `M PLUS 1p` offer softer humanist kana suited to `Meiryo` and `Yu Gothic`. |
| JP Maru Gothic (rounded, if needed) | **Zen Maru Gothic**, **M PLUS Rounded 1c**, **Kosugi Maru** | Distinct Japanese rounded kana and stroke terminals. |
| KR Godik (`Malgun Gothic`, `Dotum`) | **Noto Sans CJK KR** (TTF), **Pretendard**, IBM Plex Sans KR, Nanum Gothic | Full 11,172 Hangul syllables plus Hanja. `Pretendard` is closer in humanist Latin and Hangul balance to `Malgun Gothic`. |
| KR Batang (`Batang`) | **Noto Serif CJK KR** (TTF), Nanum Myeongjo | Covers Korean Hanja and Hangul in Myeongjo style. |
| KR Gulim (`Gulim`) | Korean rounded OFL candidates (to be audited) | Needs a base with all 11,172 Hangul syllables and rounded terminals. |

### Matching stroke thickness with variable-font interpolation

Every Microsoft East Asian font in Windows ships as static TrueType files (one fixed weight per file, no `fvar` axis). Both Windows and Noto label their default faces "Regular (`400`)", yet their actual stroke widths vary widely across families — and within a single Windows font, the Latin strokes are often noticeably heavier than the CJK strokes (for example, `Microsoft JhengHei` and `SimHei`).

Because `Noto Sans CJK` (`wght` 100–900) and `Noto Serif CJK` (`wght` 200–900) ship as official OpenType Variable Fonts built from interpolation-compatible designer masters — and `Noto Sans`, `Noto Serif`, and `Noto Sans Mono` ship with continuous `wght` (100–900) and `wdth` (62.5–100) axes — our methodology is:

1. **Measure unhinted geometric stroke thickness, not total pixel count.** Total ink area equals `stroke length × stroke thickness`, so matching pixel count forces a font with slightly larger ideograph boxes (longer strokes) to use thinner strokes. Instead, we strip hinting (`fpgm`, `prep`, `cvt `, `EBDT`) from both the Windows reference and the open candidate, rasterize isolated characters at high resolution (220 px/em), and measure geometric stroke thickness as `2 × ink_area / ink_perimeter`.
2. **Solve `cjk_wght` and `latin_wght` independently.** We binary-search `cjk_wght` on a regional CJK sample, and independently binary-search `latin_wght` on ASCII **after** applying the uniform cap-height scale factor (`win_H_cap / open_H_cap`), so uniform height scaling never thins out the borrowed Latin strokes.
3. **Instantiate statically into each Compatifont face.** `tools/build/base_faces.py` takes optional variable-axis coordinates (`weight`, `width`) in each family's recipe and runs `fontTools.varLib.instancer` deterministically, producing authentic designer-interpolated static outlines with zero outline stretching or synthetic bolding.

| Windows target | Variable CJK base | `cjk_wght` (stroke diff) | Borrowed ASCII base (uniform cap-height scale) | `latin_wght` (stroke diff) | Windows kerning |
| --- | --- | --- | --- | --- | --- |
| `Microsoft YaHei` R | Noto Sans CJK SC | `412` (`0.0%`) | `Noto Sans` VF (`wdth=100`, `1.06×`) | `412` (`+0.1%`) | 583 `kern` pairs |
| `SimSun` | Noto Serif CJK SC | `255` (`0.0%`) | `BIZ UDMincho` (0.5 em mono serif, `0.90×`) | static (`+16.9%`) | none |
| `MS Gothic` | Noto Sans CJK JP | `435` (`+0.1%`) | `Noto Sans Mono` VF (`wdth=62.5`, `1.00×`) | `424` (`-0.2%`) | none |
| `MS Mincho` | Noto Serif CJK JP | `200` (`+2.1%`) | `BIZ UDMincho` (0.5 em mono serif, `0.90×`) | static (`+17.7%`) | none |
| `SimHei` | Noto Sans CJK SC | `396` (`+0.1%`) | `Noto Sans Mono` VF (`wdth=62.5`, `0.96×`) | `438` (`-0.4%`) | none |
| `PMingLiU` | Noto Serif CJK TC | `200` (`+1.5%`) | `Noto Serif` VF (`wdth=85`, `0.92×`) | `295` (`+0.1%`) | none |
| `Yu Gothic` R | Noto Sans CJK JP | `280` (`+0.2%`) | `Noto Sans` VF (`wdth=97`, `1.05×`) | `309` (`+0.4%`) | `GPOS.kern` |
| `Microsoft JhengHei` R | Noto Sans CJK TC | `318` (`-0.2%`) | `Noto Sans` VF (`wdth=100`, `1.06×`) | `366` (`-0.4%`) | 583 `kern` pairs |
| `DengXian` R | Noto Sans CJK SC | `326` (`+0.5%`) | `Noto Sans` VF (`wdth=92`, `0.91×`) + mono `%` | `340` (`+0.3%`) | none |
| `Malgun Gothic` R | Noto Sans CJK KR | `359` (`0.0%`) | `Noto Sans` VF (`wdth=95`, `1.01×`) | `366` (`-0.3%`) | 583 `kern` pairs |

### Mixed Latin, sidebearings and kerning

Full-width CJK ideographs are almost always 1.0 em wide, so matching their advance widths is straightforward. Latin ASCII is where collisions happen if widths do not match:

- **Half-width monospace ASCII (`0.500 em`)** in `SimSun`, `MS Mincho`, `MS Gothic`, and `SimHei` cannot take proportional Latin outlines from Noto CJK (where `W`, `m`, and `%` are 0.83–0.94 em wide). Each of those four targets borrows a native `0.500 em` monospaced OFL ASCII base (`BIZ UDMincho`, `BIZ UDGothic`, or `Noto Sans Mono` VF at `wdth=62.5`), scaled once uniformly to the Windows Latin cap height.
- **Narrow proportional ASCII** in `PMingLiU`, `DengXian`, and `Malgun Gothic` borrows `Noto Serif` VF or `Noto Sans` VF at the matching `wght` and `wdth` axes (again scaled once uniformly to match the Windows Latin cap height, never stretched per glyph).
- **Sidebearings and kerning.** `open_draft.py` centers each outline by half the advance delta so sidebearings stay balanced, `ink_overlap.py` aligns glyph ink inside each advance box, and `open_draft.py` + `office_values.py` transfer the Windows `kern` table (`YaHei`, `JhengHei`, `Malgun`) and `GPOS.kern` lookups (`Yu Gothic`) verbatim.

## Tooling and packaging work

Four engineering checks need attention before building at CJK scale.

1. **Performance at 16,000 to 34,000 glyphs.** Existing Compatifont families hold 2,000 to 5,000 glyphs. We should benchmark `build.py` and `ink_overlap.py` (plus `compatifont check`) on a 16,000-glyph Japanese face (`MS Mincho` or `Yu Gothic`) first so we know whether any step needs parallelization or caching.
2. **Small `unitsPerEm` targets (`upem = 256` and `1024`).** Legacy Windows CJK fonts (`SimSun`, `MS Mincho`, `MS Gothic` and `SimHei`) use `upem = 256`, while Noto CJK bases use `upem = 1000` or `2048`. Check whether `build.py` scales base outlines cleanly to the target `upem` (or keeps `2048` where `compatifont check` compares normalized em values) without rounding artifacts on dense ideographs.
3. **Vertical layout tables (`vhea` and `vmtx`).** Twenty of the 21 reference files carry `vhea` and `vmtx`. The checker spec (`docs/SPEC.md`) already includes them, so we need to verify that `build.py` transfers or aligns vertical metrics and that vertical writing runs pass `compatifont check`.
4. **Distribution of 10 to 25 MB font files.** A two-weight CJK family (`Regular` and `Bold`) will run 20 to 40 MB. In JavaScript, `@compatifont/fonts` already fetches `.ttf` files on demand from `cdn.compatifont.com` with SHA-256 checks, which handles large CJK files cleanly without bloating app bundles. In Rust, each East Asian font should live behind its own opt-in crate and Cargo feature and stay disabled by default in `compatifont-fonts`.

## Rollout waves

Work splits into two waves driven by F-Office's `word-win` theme defaults and fallback chains (`crates/f-office-docx/src/text.rs` and `substitute.rs`), ordered by visible document frequency.

**Wave 1 covers the core Office defaults and fallbacks across all four regions.** It builds one Song/Mincho family and one Hei/Gothic family for each region. That covers `SimSun`, `DengXian` and `Microsoft YaHei` for Simplified Chinese, plus `MS Mincho`, `Yu Gothic` and `MS Gothic` for Japanese. For Korean and Traditional Chinese it covers `Malgun Gothic`, `Microsoft JhengHei` and `PMingLiU`. Starting with `MS Mincho` or `Yu Gothic` (~16,000 glyphs, 9 to 14 MB) gives the fastest first prototype before tackling the 29,000-glyph Chinese families.

**Wave 2 adds secondary humanist, rounded and brush-script variants.** That covers `Meiryo` and `Yu Mincho` for Japanese, `KaiTi`, `FangSong`, `SimHei` and `YouYuan` for Simplified Chinese, and `Batang` plus `Gulim` for Korean, along with a Japanese *Maru Gothic* family if document demand warrants it.

## Open decisions

Five choices should be settled before creating the first East Asian folder under `fonts/`.

1. **First target font.** Start with a Japanese family (`MS Mincho` or `Yu Gothic`, ~16,000 glyphs) to prove the pipeline fast, or start with the highest-frequency East Asian font in F-Office's visible `word-win` corpus (likely `SimSun` or `DengXian`, ~29,000 glyphs)?
2. **Character coverage scope.** Match the full `cmap` of each Windows target (~16,000 to 30,000 code points, 10 to 25 MB per weight) from draft 1, or build a core subset first and expand later?
3. **Sibling faces in `.ttc` collections.** Ship each family as separate `.ttf` files (for example `SimSun` and `NSimSun` as separate folders or faces) to match `fonts/<name>/files/*.ttf`, or add `.ttc` output support so sibling faces share one outline table on disk?
4. **Vertical metrics timing.** Match `vhea` and `vmtx` in draft 1, or lock horizontal layout first and add vertical metrics in a follow-up pass?
5. **Family naming.** Decided. See [docs/2026-12-02-font-naming.md](2026-12-02-font-naming.md): keep all Wave 1 names unchanged, use 1:1 unreserved base names or free generic `Noto <Style> <Region> CF` slots where available, and use `<Place> <Style> CF` only for true overflow families.

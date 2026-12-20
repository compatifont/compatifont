# AGENTS.md

## Terms

- Use the terms of [docs/SPEC.md](docs/SPEC.md) and no others: description, described font,
  matched font, item, result, level, basis, check. One name for one concept, in files, code and
  messages.
- Take every other name from the standards that docs/SPEC.md lists: OpenType for tables, fields,
  features and name IDs; ISO 15924 for scripts; SPDX for licenses; Fontist and Google Fonts for
  file and family keys. Do not invent a name where one of them has one.
- The format knows nothing about licenses or owners: any font can declare compatibility with any
  other font. Keep "proprietary" and "open" out of the spec; they belong to the README's use case.

## Content rules

- Never commit a closed font's file, or a copy of any closed font's tables or outlines. A check
  stores counts, the level found, and the SHA-256 and version of both fonts. The open fonts' bases
  and drafts are committed as the next section says.
- Every declaration has a `basis` and a `reference` that a reader can follow. List an item only
  when the maker's statement, the known list or a check says it; leave every other item out.
- `family_name`, `version` and each entry of `fonts` must equal the published files.
- Change the format in place and keep `format = 1` until the first release. Do not add readers for
  old forms.
- Write nothing about the owner except his name: no machines, local paths, accounts or private
  repository names.
- Prose never names a version, a draft number, a commit or a count that a new release or build
  changes (Onur, 2026-11-27: "don't put versions like this. we just need to note that it is
  tracking the layout. make that a universal rule. these kind of texts should not become outdated
  with new releases"). Say what a font tracks, such as "Arimo CF tracks the layout of Arial", and
  leave the exact versions to the data that holds them: `compatifont.toml`, `checks/`,
  `BUILD.toml`, `bases/`, and the README tables that `tools/readme_table.py` writes from that data
  and its test keeps equal to it. This holds for every README, cover, credit line and document.

## Repository layout

Everything of one font lives in `fonts/<font>/`; a new font starts by copying an existing folder
(Onur, 2026-11-27: "make sure to document it so that it will be followed by future work").
`fonts/` holds only the fonts that this repository publishes, and the descriptions of other
makers' fonts live in `examples/` (Onur, 2026-11-28: "why does this dir contain fonts that we
havent designed???? migrate that info out of this. they could be just examples", "like make it
contain only the fonts we are publishing"). The top level holds nine folders and no others:

```text
crates/              the format's crates: compatifont, compatifont-cli, compatifont-fonts
fonts/<font>-cf/     a font that this repository publishes, which is also its own crate:
  compatifont.toml   the font's description
  checks/            the checks of the font against each closed font
  recipe.toml        what the build takes and does
  characters.txt     for a font that stands in by a map, the characters that it holds
  device/            the device data that a layout engine measured
  files/             the faces of the last build
  BUILD.toml         the record of the last build, with the draft's number
  SHA256SUMS         the SHA-256 of each face
  OFL.txt            the font's license
  FONTLOG.txt        the font's history and the credits of its bases
  README.md          the cover, what the font replaces, the credits and how to use it
  cover.svg          the cover, drawn by tools/cover.py
  Cargo.toml, src/   the crate compatifont-<font>, a member of the workspace
                     (a font whose recipe names a Hugging Face Bucket keeps its faces there and
                     has no files/, Cargo.toml or src/)
examples/<font>/     another maker's font, such as Carlito: compatifont.toml and checks/ only
bases/<base>/        each base release that a build reads, with its OFL.txt
packages/fonts/      the npm package @compatifont/fonts: the catalog, the fetcher and its sync command
scripts/             the builder of the static CDN and the fetcher of the Bucket's faces
site/                the site compatifont.com
tools/               the build, the checks of the README and the other scripts, with their tests
docs/                the format's specification and the notes
```

`tools/tests/test_layout.py` fails when a top-level folder other than these nine appears, when a
folder of `fonts/` lacks one of its files, or when a folder of `examples/` lacks
`compatifont.toml` or holds a recipe.

## Open fonts

The open fonts, such as Arimo CF and Tinos CF, carry the layout of a closed font with outlines of
their own. Each lives in its folder `fonts/<font>/`, which is its crate `compatifont-<font>`; the crate
`compatifont-fonts` bundles them, one feature per font. Onur moved them here on 2026-11-27: "we
need to remove our branding of the fonts", "we could name it
like Arimo CF for Compatifont", "collect all the fonts in one repo, and their provenance scripts
as well. in the compatifont repo", "we will move all the fonts to compatifont package, including
crate names as well", "ok good, do it like that".

- Never ship a closed font or a private test font: no font file that a vendor made, no face
  rebuilt from a closed font's documents and no other font of a test machine goes into this
  repository, a release, an issue or a pull request's text. The open fonts ship in their crates
  from tagged releases only; their drafts are committed in their folders and go to no public
  repository or release before the owner's release decision.
- Never scale or stretch an outline of an open font, not even by a little (Onur, 2026-11-26:
  "why do we change aspect ratio at all?"; drafts 3 to 7 fitted each outline to the closed
  glyph's box in width and height apart, squeezed the digit 1 and thickened the italic f). Each
  glyph keeps its base's outline exactly; the build may move it sideways only, and a glyph that
  needs another shape is drawn new. One exception for borrowed fonts: a glyph that a font takes
  from another open font than its main base (such as Celeborn's combining marks from Lato and its
  further Latin, Cyrillic and Greek from Noto Sans) is scaled by one uniform factor for that
  borrowed font and style, the same on both axes and for every glyph from it, recorded in the
  recipe and measured on the closed font's own glyphs (`tools/borrowed_scale.py`), so that the
  borrowed letters stand at the closed font's size; nothing is scaled per glyph (Onur,
  2026-11-27 11:53, asked "May XI scale each borrowed font once, uniformly, to Carlito's size?":
  "ok"; at 11:55 he asked why the target was Carlito and not Calibri). A math font's borrowed
  factor is measured on the closed font's math signs and large operators, not on its letters, and
  the borrowed math font also draws the math signs whose closed outline is not the closed text
  font's, and the other signs and delimiters that grow in the closed font's `MATH` variants, in
  place of the base's text signs; a variant that the borrowed math font has no glyph of
  its size for is its own parts (`MATH` assembly parts) placed end to end, unscaled beyond the
  factor, to the closed variant's size and on its ink (Onur, 2026-11-28, "yes" to the watch's fix
  of Caladea Math CF after "the sum signs have different sizes and things shift around"). One
  exception for the large n-ary operators (∑ ∏ ∐ ⋃ ⋂ ⋀ ⋁ ⨀ to ⨉ and the integrals, as the
  recipe lists them), and only for the glyphs of them that a layout draws, the operator's own
  glyph and its display variant: each is a glyph of an open math font scaled by one uniform
  factor of its own, the same on both axes, so that the box of its points is exactly as tall as
  the closed font's glyph of the same slot, and set on that box; its font and glyph are the first
  of the recipe's `nary` fonts whose glyph at that size has strokes within the recipe's `weight`
  of the closed glyph's and is within the width limit of `tools/build/math_ink.py` (Onur,
  2026-11-28, after "i still see some shift ... vertically, in Equations example" and "also
  summation sign seems a bit too bold", "y" to the watch's "Fix I recommend: let each large
  display sign (∑, ∏, ∫ and the others) get its own scale factor, the same in width and height so
  the shape does not stretch, that makes it exactly as tall as Cambria Math's sign. G then takes
  each sign from the open font whose strokes, at that size, are closest to Cambria Math's
  thickness. That makes every equation line exactly as tall as in Word, so nothing below moves,
  and it gives a lighter ∑. This is the second factor that I asked about before, now limited to
  the large display signs. Should G do it?"). The same exception holds for the non-assembled
  vertical variants of the radical sign (√, U+221A: its own glyph and the variants that are not
  assembled from parts, as the recipe's `radicals` lists it), and the borrowed math font also
  draws ∞ (U+221E) at its one factor centered on Cambria Math's ink (Onur, 2026-11-29, asked
  whether to add exceptions to scale √ variants to exact height and take ∞ from a math font for
  0 px shift: "you can do all those, allowed. continue to finish all font work"). One exception
  for math signs: each math sign that
  a math font borrows moves up or down by one measured amount for its glyph, so that the middle
  of its ink lands on the middle of the closed font's ink of the same sign, which for the signs
  that the closed font centers on its math axis is that axis; the outline keeps its shape (Onur,
  2026-11-28, "yes" to "You allow G to move the borrowed signs up to Cambria Math's middle line.
  That is a move with no change of shape, like the Arabic moves you allowed."). The same vertical
  centering holds for Comic Relief CF's borrowed subscript digits (U+2080 to U+2089 from Noto
  Sans, which otherwise sit about 0.1 em below Comic Sans MS's): each moves up by one measured
  amount for its glyph so that the middle of its ink lands on the middle of Comic Sans MS's ink,
  keeping its shape (Onur, 2026-11-29, asked whether to add an exception to move Comic Relief
  CF's borrowed subscript digits up to match Comic Sans MS: "you can do all those, allowed.
  continue to finish all font work"). Three
  exceptions, all for Arabic:
  - the Arabic glyphs of a font, letters and marks, also move up or down by one fixed amount for
    that font, the same for every Arabic glyph and its mark anchors, so that they sit where the
    closed font's Arabic sits (Onur, 2026-11-26: "arabic -> yes");
  - in each form of an Arabic letter with hamza above, the hamza's own contour moves up by one
    measured amount for that glyph, to the closed font's hamza top (Onur, 2026-11-26: "go with
    the recommended ones");
  - each Arabic vowel mark glyph's outline, and that of maddah and of the hamza marks (U+0653 to
    U+0655, U+065F), moves up or down by one measured amount for that glyph, so that its ink
    lands where the closed font's mark ink lands, while its anchors and `GPOS` stay the closed
    font's (Onur, 2026-11-26: "yo ucan do that for vowel marks", and "yes" for maddah and the
    hamza marks).

  One exception for a font whose base lacks the italic styles that the closed font has: its
  Italic and Bold Italic take the Regular and Bold outlines slanted by one shear for the font,
  the same for every glyph and recorded in the recipe, with no other change of shape. It holds for
  Comic Relief CF, whose base Comic Relief has Regular and Bold only, while Comic Sans MS has all
  four styles (the watch asked on 2026-11-28 whether to slant Regular and Bold into the two italic
  faces, a recorded exception, or to ship two styles and let a program slant the letters; Onur:
  "ok that sounds fine"). It holds too for Sindar CF, whose base Selawik has Regular and Bold
  only, while Segoe UI has all four styles (asked on 2026-11-28: "May B do that for Sindar CF too,
  after Comic Relief CF?"; Onur: "yes B can do that"). It holds too for a borrowed font with
  upright faces only: the italic faces take its glyphs slanted by the font's one recorded shear,
  the shear of the exception above, or for a font whose base has italic faces the angle measured
  from the closed font's italic faces (`tools/slant_angle.py`) and recorded as the recipe's
  `slant` (asked on 2026-11-28: "May the italic faces take these borrowed letters slanted, by the
  same one angle that the font already uses for its italics? That extends your earlier slant
  exception for Comic Relief CF and Sindar CF to borrowed letters."; Onur: "ok yes"). It holds
  too for borrowed letters that the closed font draws slanted in its upright faces as well, such
  as Segoe UI's Nuskhuri: all four styles take them slanted by one angle for those letters,
  measured from the closed font's upright faces (`tools/slant_angle.py --ink`) and recorded as
  the borrowed entry's own `slant` (the watch asked on 2026-11-28: "May C slant them in the
  upright faces too? I recommend yes, because it is the same slant, and we match what Word
  draws."; Onur: "yeah ok").

  One exception for a base with `CFF ` outlines: step 0 of the build (`tools/build/base_faces.py`)
  draws each cubic curve of the base as quadratic curves within one unit of an em of 2048, the
  TrueType outlines that the later steps and the fonts use, after one change of the face's units
  per em to 2048 that keeps each outline's shape and its size in the em. It holds for Caladea CF,
  whose base Caladea has CFF outlines (asked on 2026-11-28: "Cambria: keep (a) and add the curve
  conversion to the rules as an exception?"; Onur: "Yeah, do all those"). The outline check
  compares each glyph with the base's face after this step. It holds too for a borrowed font with
  CFF outlines, whose glyphs `tools/build/borrowed_glyphs.py` draws as quadratic curves within one
  unit after the factor, and the outline check in the same way: KpMath, Garamond-Math and
  XCharter Math, n-ary fonts of Caladea Math CF (Onur's "yes" of 2026-11-28 to the search of the
  open math fonts, which named the TeX Gyre math fonts, whose outlines are CFF only).

  One exception for a closed font that is another closed font squeezed across: step 0 of the
  build (`tools/build/base_faces.py --squeeze`) multiplies every x coordinate of the base's
  outlines, each component's x offset and each advance by one factor for the whole font, recorded
  in the recipe and rounded to a unit; nothing else of a glyph changes and nothing moves up or
  down. A glyph of a character that the closed font keeps at the other closed font's width, listed
  in the recipe, keeps its base's outline and advance, as the rule without the exception asks. It
  holds for Arimo Narrow CF at 0.82, as Arial Narrow is Arial at 0.82 across (its
  advances and ink widths are Arial's times 0.820 in all four faces, its heights Arial's); the
  watch asked on 2026-11-28 "May lane G build Arimo Narrow CF this way, with the 82% squeeze as a
  recorded exception?", and Onur answered "yes it can". The outline check compares each glyph
  with the base's face after this step.

  One exception for a closed font whose weight lies beyond the axis range of its open variable
  base: step 0 of the build (`tools/build/base_faces.py --extrapolate`, implemented in
  `tools/build/extrapolate.py`) extrapolates each point-compatible simple glyph along one variable
  axis (`start`..`end`) with one set of face-wide parameters `(tx, ty, sx, sy)` recorded in the
  recipe, cleans self-intersections with `skia-pathops`, and automatically eases back glyphs whose
  contour count drops or whose ink area inverts; composite offsets scale by `(sx, sy)` and nothing
  else changes after step 0 except sideways moves. It holds for Arimo Black CF, whose base
  `Arimo[wght].ttf` runs from 400 to 700 while Arial Black is a heavy 900 display face (approved by
  Onur on 2026-12-02). The outline check (`tools/build/outline_check.py --extrapolate`) replays the
  same extrapolation from the variable base and checks every built glyph against it.

  One exception for a borrowed 2-axis (`wdth`, `wght`) variable font whose script glyphs vary
  individually in width from the closed font: step 2a of the build (`tools/build/base_faces.py
  --wdth-fit`, implemented in `tools/build/wdth_fit.py`) instantiates three linear basis masters
  `(wdth=w0, wght=g0)`, `(wdth=w_min, wght=g0)`, and `(wdth=w0, wght=g_step)`, measures the
  unhinted stroke-thickness sensitivities `dS/dwdth` and `dS/dwght`, and fits each base
  non-combining glyph whose width differs by more than 4% along the constant-stroke line
  `wght = g0 + alpha * (wdth - w0)` within safe axis bounds (`wdth` in 70..136, `wght` in 250..850),
  propagating the same `(wdth, wght)` to GSUB single-substitution alternates and easing back any
  glyph whose contour topology changes (approved by Onur on 2026-12-07 for Noto Sans Thai Looped
  and similar 2-axis variable fonts). The outline check (`tools/build/outline_check.py --wdth-fit`)
  replays every fitted glyph from the variable font's exact 3-master linear basis and its recorded
  `.wdth-fit.tsv` sidecar, checking that no arbitrary scaling occurred.

  One exception for pure-rectangle horizontal rule and bar glyphs (`_` U+005F, `-` U+002D, `–`
  U+2013, `—` U+2014, `―` U+2015, `−` U+2212): step 2d of the build (`tools/build/rule_bars.py`,
  listed as `bars = [...]` in the recipe) replaces each listed character with a clean 4-point
  geometric bar (upright rectangle on upright faces and math symbols `Sm`; parallelogram sheared by
  the face's `post.italicAngle` on italic punctuation bars) spanning the matched glyph's bounding
  box `(xMin, yMin, xMax, yMax)` without reading closed outline coordinates, so repeated
  underscores (`______`) connect into a solid unbroken line at the matched underline height and
  dashes match cleanly (approved by Onur on 2026-12-07). The outline check
  (`tools/build/outline_check.py --bars`) checks every listed bar glyph against its recorded
  4-point contour in `.bars.tsv`.

  One exception for barred capital-I letters when the matched font draws a barred I-beam while the
  open base draws a barless vertical stick: step 2e of the build (`tools/build/barred_i.py`, listed
  as `barred_i = [...]` in the recipe) replaces the 4-point vertical stem contour in each listed
  capital-I glyph (Latin `I` and its accented forms, Greek `Ι`/`Ί`/`Ϊ`, Cyrillic `І`/`Ї`, and `Ĳ`)
  with a 12-point barred I-beam constructed purely from the base's own stem width, cap height,
  oblique slant, and optically balanced serif bar thickness (proportioned to the stem and capped at
  capital `T`'s bar thickness), spanning the matched capital `I`'s horizontal crossbar width without
  reading closed outline coordinates; side-adjacent contours such
  as Greek tonos or `J` shift sideways just enough to clear the crossbars (approved by Onur on
  2026-12-07 for Varda CF). The outline check (`tools/build/outline_check.py --barred-i`) replays
  the exact 12-point construction on the base glyph's contours from `.barred-i.tsv`.

  One rule and one exception for a character that the base lacks and the closed font draws
  within a small advance. The base draws a character whose compatibility decomposition names its
  own letters (a Latin ligature such as U+FB00 from f and f, a Roman numeral such as U+2167 from
  V, I, I and I) from those letters, side by side at their advances with each joint closed by one
  amount to the closed advance, each letter moved across only, so that it looks like its letters
  typed in a row (step 2 of the build, `tools/build/letter_parts.py`, listed as `composed = [...]`
  in the recipe, and drawn again in step 5 from the letters at their places after the build moves
  them). And each glyph that
  a borrowed font or these letters give keeps its ink inside its room, the advance widened on each
  side to the closed glyph's ink where that reaches further: it moves sideways into it, and when
  its ink is wider than its room, it is first squeezed across to the room's width, each point's x
  moved toward the glyph's leftmost point by one factor for that glyph, recorded in the build's
  list (step 5, `tools/build/room_fit.py`, `fit = true` in the recipe). Both hold for Arimo CF and
  Tinos CF (the watch asked on 2026-12-20 to "compose ff/ft/st ligatures (U+FB00, U+FB05,
  U+FB06) from Arimo CF Italic own letters", to "compose Roman numerals ... from Tinos CF own serif
  I/V/X/L/C/D/M (and lowercase) glyphs fitted to Times New Roman advance widths", to
  "horizontally fit/shift the borrowed glottal hook letters (and any other overhanging Arimo CF
  Italic borrows) so their ink stays cleanly inside Arial Italic advance boxes" and to fit the
  Arabic honorifics "inside Arial/TNR advance boxes like Office does"; Onur: "yeah fix").

  An Arabic form reaches the closed advance by its joining stroke. The outline check
  (`tools/build/outline_check.py`) fails when a glyph's outline differs from its base's by more
  than a sideways move plus these vertical moves, or for a borrowed glyph by more than its
  borrowed font's recorded factor and a move (and for a math sign its listed move up or down), or
  for an assembled variant by more than its listed parts at their offsets, or for a composed
  glyph by more than its base letters at their listed places and a move, or for a fitted glyph by
  more than its listed squeeze across, outside a named list of glyphs drawn new.
- Look at the shapes, not only the numbers. Each draft comes with a sheet
  (`tools/build/glyph_sheet.py`) that renders every glyph it changed beside the base's glyph, and
  the author and the reviewer look at it before a test or a viewer uses the draft.
- Run the mandatory pre-finalization checklist in
  [`.agents/skills/font-audit/SKILL.md`](.agents/skills/font-audit/SKILL.md) before opening a pull
  request for review or merging any new or updated font.
- Record every change to an open font, and make it reproducible (Onur, 2026-11-26: "any changes
  we do should also be recorded and reproducible btw. to fonts. in the private repo, the
  records"). A draft or a release comes only from `python3 tools/fonts.py build` run on committed
  inputs: the recipe, the generated data beside it (the device data and the measured moves per
  glyph), the base release, each closed face named by version and SHA-256, and the tools. The
  font's folder holds the record of its last build with all of these, and `python3 tools/fonts.py
  check FONT` builds it again and fails unless the bytes are equal. Nobody edits a font file or a
  generated data file by hand; the device data changes only through `python3 tools/fonts.py
  measure`, which names the layout engine's commit. The record names the closed faces and never
  holds their outlines or tables.

## Commits

- Conventional Commits with a sign-off (`git commit -s`). Add `[skip ci]` to commits that change
  only documentation or descriptions.

## Checks

Run these before every commit that changes code, and fix every finding:

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace --all-targets
cargo llvm-cov --workspace --fail-under-lines 85
cargo audit
cargo run --quiet --bin compatifont -- validate .
slophammer-rs check .
uv run ruff format --check tools
uv run ruff check tools
uv run ty check
uv run pytest --cov=tools --cov-fail-under=85
uv audit
uvx slophammer-py@0.6.0 dry .
uvx slophammer-py@0.6.0 check .
```

- CI runs the same commands, with `slophammer-rs` and `slophammer-py` pinned to the version in
  `.github/workflows/ci.yml`. Change that pin and the local tools together.
- The Python checks cover the tools outside `tools/build` and `tools/sources`, the build scripts
  that moved here from another repository. A change that edits a moved file brings it under the checks (out of
  the excludes of `pyproject.toml`, `ty.toml` and `slophammer.yml`); the rest join one group at a
  time.
- Mutation tests are off: `slophammer.yml` keeps `mutation.enabled: false`. Do not add
  cargo-mutants to CI or run it.
- After a change to a description, run `compatifont verify <fonts or examples>/<font>/compatifont.toml <folder
  of its files>` against the published files.
- Tests build their fonts in memory (`src/testfont.rs`); no test reads a font file.

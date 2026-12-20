---
name: font-audit
description: Mandatory pre-finalization audit checklist for every new or updated Compatifont family before opening a PR for review or merging. Covers target inspection, mapped and GSUB/GPOS shaped widths, kerning and metrics parity, per-script stroke weight, geometric/ink-width outliers, OpenType table hygiene, outline/reproducibility/packaging CI gates, and visual sign-off.
---

# Compatifont Pre-Finalization Font Audit

Run every applicable section of this checklist on every new or updated font in `fonts/<slug>/` **before** marking its pull request ready for review or merging it to `main`.

Every item below encodes a real regression caught during Compatifont builds (`arimo-cf`, `arimo-black-cf`, `arimo-narrow-cf`, `tinos-cf`, `celeborn-cf`, `caladea-cf`, `caladea-math-cf`, `intos-cf`, `curunir-cf`, `gelasio-cf`, `sindar-cf`, `comic-relief-cf`, `noto-symbols-cf`, East Asian Wave 1, and Wave 2).

Keep every public artifact clean:
- Never commit closed font files, closed outline coordinates, private machine paths, account names, or private repository names.
- Never hardcode versions, draft numbers, commits, or family counts in prose (`README.md`, `FONTLOG.txt`, docs, PR descriptions); let `compatifont.toml`, `checks/`, `BUILD.toml`, and `tools/readme_table.py` carry those numbers.
- Include each base font's required copyright and license notices cleanly in `OFL.txt`, `FONTLOG.txt`, and `README.md`, without license commentary.

---

## 1. Script Style & Base Selection

Inspect the actual matched reference font files first — never assume style or script coverage from memory.

- [ ] **Exact shipped faces and version**: Confirm which subfamilies the matched font actually ships (Regular-only, Regular + Bold, or full 4-style) and verify every reference file is the real shipping version (not a stub missing scripts).
- [ ] **Visual style match per script**: Render and inspect the matched font on every script it covers before choosing bases:
  - Thai / Lao: looped vs loopless (`Noto Sans Thai Looped` vs `Noto Sans Thai`).
  - Proportions: condensed vs regular width, monospace vs proportional ASCII/digits.
  - Stroke style: sans (`Heiti`/`Gothic`/`Godik`) vs serif (`Songti`/`Mingti`/`Mincho`), and exact regional glyph forms (`SC`, `TC`, `JP`, `KR`).
  - Slant: native italics vs slanted upright base (recorded `slant` exception in `recipe.toml`); check whether specific borrowed scripts are slanted in upright faces too (for example, Nuskhuri) or kept upright in italic faces (box-drawing).
- [ ] **Shared-glyph collisions on replacements**: Verify whether the matched font maps multiple code points to one shared glyph (such as `U+005C` backslash and `U+00A5` yen in Japanese faces). Ensure replacements clone shared glyphs cleanly so replacing one character never overwrites another.
- [ ] **Unmapped fallback**: Every build runs `tools/build/unmapped.py`, so characters that no base draws stay unmapped for clean font fallback rather than rendering empty glyphs; `compatifont validate` fails on a visible character that a face maps to a glyph without ink. List each one under `not_covered` with its reason.

```sh
# Check cmap gaps between a candidate base and the matched face:
uv run -q python3 -I -B tools/coverage_gap.py <BASE_FACE> <MATCHED_FACE>

# Measure borrowed uniform scale (comparing height vs width ink fit):
uv run -q python3 -I -B tools/borrowed_scale.py --fit <BORROWED_FACE> <MATCHED_FACE>

# Measure italic or ink slant angle from the matched face:
uv run -q python3 -I -B tools/slant_angle.py <MATCHED_ITALIC>
```

---

## 2. Mapped AND Shaped (`GSUB`/`GPOS`) Line Widths

Checking `cmap` advance widths alone misses unmapped glyphs produced by `GSUB` (conjuncts, half-forms, matras, contextual alternates, ligatures) and positioning shifts from `GPOS`.

- [ ] **Mapped advances (zero tolerance)**: `compatifont check` reports `"hmtx.advanceWidth" = "equal"` across every face.
- [ ] **Shaped multi-word sentences per covered script and style**: Shape realistic phrases, conjuncts, ligatures, punctuation neighbors, and stacked marks through HarfBuzz (`uharfbuzz`) for both the matched face and the built face across **every** covered script and style:
  - Indic scripts: half-forms, conjuncts, reph, pre-/post-base matras, nukta forms.
  - Thai / Khmer / Lao: above/below mark shifts, descenderless/short alternates, subscript coengs.
  - Arabic: initial/medial/final/isolated forms, required `lam-alef` ligatures (must stay one glyph even when base ink exceeds Office room), Arabic number signs past marks, marks stacked on joined mark pairs, and kerning beside spaces, punctuation, and `lam-alef`.
  - Latin / Greek / Cyrillic: ligatures (`fi`, `fl`, etc.) with combining marks on ligature components.
- [ ] **Vertical metrics (East Asian / vertical scripts)**: When the matched face carries `vhea`/`vmtx`, verify vertical advances and `VORG` match and that `vmtx` is loaded before the glyph order grows.

```sh
# Run compatifont check on every style:
cargo run -q -- check fonts/<slug>/compatifont.toml \
  --family "<Matched Family>" \
  --described fonts/<slug>/files \
  --matched <MATCHED_FACES...> \
  --out fonts/<slug>/checks/<check-file>.toml

# Compare HarfBuzz shaped glyph runs and total advances on real sentences:
uv run -q python3 -I -B - <MATCHED_FACE> <BUILT_FACE> <<'PY'
import sys, uharfbuzz as hb

def shape_width(path: str, text: str) -> int:
    face = hb.Face(open(path, "rb").read())
    font = hb.Font(face)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return sum(p.x_advance for p in buf.glyph_positions)

matched, built = sys.argv[1], sys.argv[2]
samples = [
    ("Latin", "AVATAR To We ffl office 12345"),
    # Add representative multi-word sentences, conjuncts, and stacked marks
    # for EVERY script the font covers (Arabic, Hebrew, Thai, Indic, CJK, etc.).
]
for label, text in samples:
    mw, bw = shape_width(matched, text), shape_width(built, text)
    diff = bw - mw
    print(f"{label:12s}: matched={mw:6d} built={bw:6d} diff={diff:+d}")
PY
```

---

## 3. Kerning, Positioning & Metrics Parity

- [ ] **Legacy `kern` vs `GPOS.kern`**: Check both tables explicitly in `checks/*.toml`. Never claim full kerning parity in `README.md` if `GPOS.kern` is `"differs"` — if a font only matches `kern` and differs on `GPOS.kern`, note that clearly in the font's `README.md`.
- [ ] **Negative and positive kerning pairs**: Confirm both tightening (negative) and loosening (positive) kerns match, including vertical kerning adjustments in Arabic where used.
- [ ] **`GPOS` `mark` / `mkmk` anchors & `GDEF`**: Verify combining marks land on the matched anchor positions and that `GDEF` is initialized only when needed (for matched faces that carry `GPOS` without `GDEF`).
- [ ] **Line & OS/2 metrics**: Verify `hhea` (`ascender`, `descender`, `lineGap`), `OS/2` (`sTypo*`, `usWin*`, `sxHeight`, `sCapHeight`, `xAvgCharWidth`, `usWeightClass`, `usWidthClass`, `fsSelection`, `panose`, **both** `ulCodePageRange1` and `ulCodePageRange2`), and `post.italicAngle` / `post.isFixedPitch`.
- [ ] **Device tables**: Verify `gasp`, `VDMX` (including computed fallback when the matched face has no `VDMX`), `hdmx`, and `LTSH` match the matched face's presence and values.
- [ ] **Sidebearing placement mode**: Verify `places` matches the family's needs (`"closer"` default, `"base"` for full-width CJK ideographs to prevent neighbor collisions, `"balanced"` for extrapolated display faces).

```sh
# Compare OpenType tables side by side:
uv run -q python3 -I -B tools/table_compare.py <MATCHED_FACE> <BUILT_FACE>
```

---

## 4. Per-Script Unhinted Stroke Weight

Static uniform scaling scales stroke thickness by the same factor as height — scaling up a static base can make Indic or borrowed scripts 15–36% too heavy, while choosing the wrong static Arabic weight can leave Bold >20% too light.

- [ ] **Measure EVERY covered script separately** on **Regular** and **Bold** (and Italic / Bold Italic when distinct) using `tools/stroke_weight.py` (`2 * ink_area / ink_perimeter` on unhinted outlines at 220 px/em).
- [ ] **Account for uniform `factors`**: Always pass `--scale` when evaluating a borrowed candidate before building, and re-measure on the final built `.ttf` files.
- [ ] **2-axis `(wdth, wght)` constant-stroke fitting (`wdth_fit = true`)**: Check stroke thickness **separately** on the **widened** glyph subset and the **slimmed** glyph subset so opposite weight drifts cannot cancel in the script average.
- [ ] **Variable-font extrapolation (`--extrapolate`)**: Check stroke weight, per-axis curve monotonicity (no cusps/loops), automatic topology/counter-closure guards, and backwards-thinning glyphs (`_`, `√`, `∞`, `∫`, `⁵`, `₻`).

```sh
# Measure unhinted stroke weight per script on built faces vs matched faces:
uv run -q python3 -I -B - <MATCHED_REG> <BUILT_REG> <MATCHED_BOLD> <BUILT_BOLD> <<'PY'
import sys
sys.path.insert(0, "tools")
import stroke_weight

m_reg, b_reg, m_bld, b_bld = sys.argv[1:5]
samples = {
    "Latin": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
    # Add every script covered by the font. When using wdth_fit = true,
    # include separate groups for widened glyphs and slimmed glyphs!
}
for name, text in samples.items():
    mr = stroke_weight.stroke_thickness(stroke_weight.unhinted_subset(m_reg, text), text)
    br = stroke_weight.stroke_thickness(stroke_weight.unhinted_subset(b_reg, text), text)
    mb = stroke_weight.stroke_thickness(stroke_weight.unhinted_subset(m_bld, text), text)
    bb = stroke_weight.stroke_thickness(stroke_weight.unhinted_subset(b_bld, text), text)
    print(f"{name:14s}: Reg {mr:5.2f}->{br:5.2f} ({(br/mr-1)*100:+5.1f}%) | Bold {mb:5.2f}->{bb:5.2f} ({(bb/mb-1)*100:+5.1f}%)")
PY
```

---

## 5. Per-Character Ink-Width & Geometric-Symbol Outliers

Script averages hide individual glyph mismatches — especially oversized or squashed geometric shapes, bullets, arrows, dashes, and math signs.

- [ ] **Full-cmap ink-width & ink-height outlier scan**: Flag every mapped character whose ink width or ink height differs by more than **35%** from the matched face (ignoring tiny punctuation where absolute difference is negligible) and confirm every remaining outlier is intentional.
- [ ] **Sidebearing skew check**: Verify no spacing glyph (`adv >= 200`) is shoved asymmetrically onto one side of its advance box (`|CF_lsb - CF_rsb| - |Ref_lsb - Ref_rsb| > 180` with `|CF_lsb - CF_rsb| > 250`), which creates false mid-word spaces on one side and collisions on the other; ensure `GPOS` mark/subscript anchors track any horizontal centering move.
- [ ] **Per-script vertical baseline offset check**: Measure median `dyMin` and median `dyMax` (`built - matched`, scaled to the built font's units per em) separately for every covered script and style. Flag any script with `|median dyMin| > 40` or `|median dyMax| > 40` units (for example, when the matched font elevates an entire script above `y = 0` to leave room for subscripts) and apply a uniform recorded vertical rise (`rise` in `recipe.toml`, shifting both outlines and `GPOS` anchor `YCoordinate`s together).
- [ ] **Geometric shapes, bullets, box drawing & arrows**: Explicitly compare `U+25A0-U+25FF` (squares, circles, diamonds), `U+2022` / `U+2219` (bullets), `U+2500-U+257F` (box drawing), and `U+2190-U+21FF` (arrows). Replace severely oversized or condensed shapes (such as DejaVu's 1.7–2.2× geometric shapes or Arimo's short arrows) from an approved base (`Arimo`, `Noto Sans Math`, `Noto Sans Mono`, etc.).
- [ ] **Pure-rectangle horizontal rules & bars (`_`, `-`, `–`, `—`, `―`, `−`)**: Check whether repeated underscores (`______`) connect seamlessly into a solid unbroken line at the matched underline height (no dashed gaps from a shorter base glyph or too-low `yMin`/`yMax`) and whether hyphens/en-dashes/em-dashes/minus match vertical placement and length across all styles (including italic slant). Use `bars = [...]` (`tools/build/rule_bars.py`, verified by `outline_check.py --bars`) when the base's horizontal bars diverge.
- [ ] **Math / subscripts**: For math fonts, check large n-ary operators, radical variants, `MATH` assemblies, and vertical centering on the math axis; for borrowed subscripts, check vertical baseline alignment.

```sh
# Scan all mapped characters for >35% ink width or height outliers + dump geometric shapes:
uv run -q python3 -I -B - <MATCHED_FACE> <BUILT_FACE> <<'PY'
import sys
from fontTools.ttLib import TTFont

m, b = TTFont(sys.argv[1]), TTFont(sys.argv[2])
mc, bc = m.getBestCmap(), b.getBestCmap()
mu, bu = m["head"].unitsPerEm, b["head"].unitsPerEm

def dims(font, gname, upem):
    g = font["glyf"][gname]
    if g.numberOfContours == 0:
        return None
    return (g.xMax - g.xMin) / upem, (g.yMax - g.yMin) / upem

outliers = []
for cp in sorted(set(mc) & set(bc)):
    dm = dims(m, mc[cp], mu)
    db = dims(b, bc[cp], bu)
    if not dm or not db or dm[0] < 0.08 or dm[1] < 0.08:
        continue
    rw, rh = db[0] / dm[0], db[1] / dm[1]
    if abs(rw - 1.0) > 0.35 or abs(rh - 1.0) > 0.35:
        outliers.append((max(abs(rw - 1.0), abs(rh - 1.0)), cp, dm, db, rw, rh))

print(f"Outliers (>35% width/height): {len(outliers)}")
for _, cp, dm, db, rw, rh in sorted(outliers, reverse=True)[:30]:
    print(f"  U+{cp:04X} {chr(cp)}  matched=({dm[0]:.3f}x{dm[1]:.3f}) built=({db[0]:.3f}x{db[1]:.3f}) ratio=({rw:.2f}x,{rh:.2f}x)")

print("\nBullets & Geometric Shapes (U+2022, U+2219, U+25A0-U+25FF):")
for cp in [0x2022, 0x2219] + [c for c in sorted(mc) if 0x25A0 <= c <= 0x25FF]:
    if cp in mc and cp in bc:
        dm, db = dims(m, mc[cp], mu), dims(b, bc[cp], bu)
        if dm and db:
            print(f"  U+{cp:04X} {chr(cp)}  matched=({dm[0]:.3f}x{dm[1]:.3f}) built=({db[0]:.3f}x{db[1]:.3f})")

scale = bu / mu
skewed = []
for cp in sorted(set(mc) & set(bc)):
    rg, bg = m["glyf"][mc[cp]], b["glyf"][bc[cp]]
    if rg.numberOfContours == 0 or bg.numberOfContours == 0:
        continue
    ca = b["hmtx"][bc[cp]][0]
    if ca < 200:
        continue
    rl, rr = rg.xMin * scale, m["hmtx"][mc[cp]][0] * scale - rg.xMax * scale
    cl, cr = bg.xMin, ca - bg.xMax
    excess = abs(cl - cr) - abs(rl - rr)
    if excess > 180 and abs(cl - cr) > 250:
        skewed.append((excess, cp, rl, rr, cl, cr))
print(f"\nSidebearing skew outliers (excess > 180u & skew > 250u): {len(skewed)}")
for excess, cp, rl, rr, cl, cr in sorted(skewed, reverse=True)[:20]:
    print(f"  U+{cp:04X} {chr(cp)}  matched L/R=({rl:.0f}/{rr:.0f}) built L/R=({cl:.0f}/{cr:.0f}) excess=+{excess:.0f}")

import collections, statistics, unicodedata
by_script_dy = collections.defaultdict(list)
for cp in sorted(set(mc) & set(bc)):
    if not unicodedata.category(chr(cp)).startswith(("L", "N")):
        continue
    rg, bg = m["glyf"][mc[cp]], b["glyf"][bc[cp]]
    if rg.numberOfContours == 0 or bg.numberOfContours == 0:
        continue
    script = unicodedata.name(chr(cp), "UNKNOWN").split()[0]
    by_script_dy[script].append((bg.yMin - rg.yMin * scale, bg.yMax - rg.yMax * scale))
print("\nPer-script vertical baseline offset (flag |med dyMin| or |med dyMax| > 40u):")
for script, vals in sorted(by_script_dy.items()):
    if len(vals) < 5:
        continue
    dmin = statistics.median(v[0] for v in vals)
    dmax = statistics.median(v[1] for v in vals)
    flag = "  <-- FLAG (>40u)" if abs(dmin) > 40 or abs(dmax) > 40 else ""
    print(f"  {script:14s} (n={len(vals):3d}): med dyMin={dmin:+6.1f}  med dyMax={dmax:+6.1f}{flag}")
PY
```

---

## 6. OpenType Table & Binary Hygiene

- [ ] **Zero unsorted `GSUB`/`GPOS` subtables**: Verify every `Coverage` table and `PairValueRecord` array is strictly sorted by glyph ID (no fontTools subsetter/compiler warnings about unsorted tables).
- [ ] **Non-BMP format 12 `cmap` preserved**: If the matched font maps non-BMP characters (`U+10000+`), verify a format 12 `cmap` subtable survives pruning (`--prune`) and maps every expected non-BMP code point.
- [ ] **`.ttc` extraction & variable-font cleanup**: When reading a `.ttc` collection, verify the exact `FILE#N` subfont index via `tools/build/face_file.py`; after instantiating or extrapolating a variable font, confirm no stale `fvar`/`gvar`/`STAT` tables remain.
- [ ] **English `name` table records**: Verify `name.getDebugName(1)` (family) and `name.getDebugName(2)` (subfamily) resolve cleanly to English (`platformID=3, platEncID=1, langID=0x0409`) and are not shadowed by a localized first record.

```sh
# Audit GSUB/GPOS Coverage & PairPos sorting, format 12 cmap, stale VF tables, and English names:
uv run -q python3 -I -B - <MATCHED_FACE> <BUILT_FACE> <<'PY'
import sys
from fontTools.ttLib import TTFont

m, b = TTFont(sys.argv[1]), TTFont(sys.argv[2])
gid = b.getGlyphID

# 1. Stale variable-font tables
stale = [t for t in ("fvar", "gvar", "avar", "HVAR", "MVAR", "STAT") if t in b]
assert not stale, f"Stale VF tables present: {stale}"

# 2. English name IDs 1, 2, 4, 6
name = b["name"]
for nid in (1, 2, 4, 6):
    val = name.getDebugName(nid)
    assert val, f"Missing English name ID {nid}"
    print(f"name[{nid}] = {val!r}")

# 3. Non-BMP format 12 cmap preservation
non_bmp_m = {cp for cp in m.getBestCmap() if cp > 0xFFFF}
non_bmp_b = {cp for cp in b.getBestCmap() if cp > 0xFFFF}
if non_bmp_m:
    fmt12 = [t for t in b["cmap"].tables if t.format == 12]
    assert fmt12, "Matched face has non-BMP chars but built face lacks format 12 cmap"
    print(f"non-BMP cmap: matched={len(non_bmp_m)} built={len(non_bmp_b)} (format 12 present)")

# 4. Sorted Coverage & PairPos records in GSUB/GPOS
issues = []
for tag in ("GSUB", "GPOS"):
    if tag not in b:
        continue
    table = b[tag].table
    if not table.LookupList:
        continue
    for li, lookup in enumerate(table.LookupList.Lookup):
        for si, sub in enumerate(lookup.SubTable):
            cov = getattr(sub, "Coverage", None)
            if cov and getattr(cov, "glyphs", None):
                gids = [gid(g) for g in cov.glyphs]
                if gids != sorted(gids) or len(gids) != len(set(gids)):
                    issues.append(f"{tag} lookup {li} sub {si}: unsorted/duplicate Coverage")
            if getattr(sub, "Format", None) == 1 and hasattr(sub, "PairSet"):
                for pi, ps in enumerate(sub.PairSet):
                    secs = [gid(r.SecondGlyph) for r in ps.PairValueRecord]
                    if secs != sorted(secs):
                        issues.append(f"{tag} lookup {li} sub {si} pairset {pi}: unsorted PairValueRecord")
assert not issues, "\n".join(issues[:20])
print("OpenType table hygiene: PASS")
PY
```

---

## 7. Outlines, Reproducibility, Packaging & Full CI

- [ ] **Outline verification**: Run `tools/build/outline_check.py` on **every** built face (passing `--wdth-fit`, `--extrapolate`, `--slant`, `--noto`, `--borrowed`, etc. as applicable) — **0 failures**.
- [ ] **Byte-for-byte reproducibility**: `tools/fonts.py check <slug> --office <OFFICE_DIR>` passes with every file byte-equal from a clean Git checkout.
- [ ] **Crate size ceiling**: `tools/fonts.py size` passes — every Git-committed font crate is strictly below the 10 MiB crates.io limit (families above that use `bucket = true` off-Git storage, below Cloudflare Pages' 25 MiB per-file ceiling).
- [ ] **Description, known list, and README sync**:
  - `compatifont verify fonts/<slug>/compatifont.toml fonts/<slug>/files` passes.
  - `compatifont validate .` passes.
  - `crates/compatifont/data/known.json` refreshed from `cargo check -p compatifont --features known`.
  - `README.md` tables regenerated via `uv run -q python3 -I -B tools/readme_table.py --write`.
- [ ] **Zero leftover working names**: `git grep` confirms no temporary/old family names remain anywhere in `fonts/`, `crates/`, `packages/`, `tools/`, `README.md`, or `site/`.
- [ ] **Full Rust, Python, JS, CDN & Site checks**:

```sh
# Reproducibility & crate sizes
uv run -q python3 -I -B tools/fonts.py check <slug> --office <OFFICE_DIR>
uv run -q python3 -I -B tools/fonts.py size

# Rust workspace & descriptions
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo test --workspace --all-features
cargo llvm-cov --workspace --fail-under-lines 85
cargo run --quiet --bin compatifont -- validate .
cargo run --quiet --bin compatifont -- verify fonts/<slug>/compatifont.toml fonts/<slug>/files
slophammer-rs check .

# Python tools (includes tools/tests/test_layout.py and tools/tests/test_own_names.py)
uv run ruff format --check tools
uv run ruff check tools
uv run ty check
uv run pytest --cov=tools --cov-fail-under=85
uvx slophammer-py@0.6.0 dry .
uvx slophammer-py@0.6.0 check .

# JS package (@compatifont/fonts), CDN build, and static site
npm --prefix packages/fonts run build
npm --prefix packages/fonts run typecheck
npm --prefix packages/fonts test
node scripts/build-cdn.mjs
(cd dist/cdn/v0.1.0 && sha256sum -c SHA256SUMS)
rm -rf dist
npm --prefix site run build
npm --prefix site test
git checkout -- site/package-lock.json
```

---

## 8. Multi-Document Glyph Placement & Visual Sign-Off

Numbers on isolated characters never clear a font — layout engines interact with kerning, shaping, device metrics, line breaking, and page breaking across full documents.

- [ ] **Multi-document glyph-placement comparison**: Render a varied set of multi-page, multi-script DOCX documents with the matched font vs the open font and compare **every** rendered glyph's `(x, y)` origin, line breaks, and page counts across all documents:
  - Flag any moved glyph origin `> 0.005 pt`, any changed line wrap, or any changed page count, and investigate the root cause before shipping.
  - Test across **real corpus/dataset documents** and **font-swapped document variants** for every covered script.
  - Whenever real dataset documents are missing or sparse for a covered script (for example Thai, Lao, Khmer, or regional South Asian scripts), generate **rich multi-paragraph, multi-style synthetic DOCX test documents** for that script — covering real multi-word prose, conjuncts and stacked marks, punctuation, underscores, bullets, digits, tables, and wrapping lines across every shipped style (Regular, Bold, Italic, Bold Italic) — and verify glyph `(x, y)` origins, line wraps, and page counts across all of them.
- [ ] **Glyph sheets**: Inspect `tools/build/glyph_sheet.py` (and `borrowed_sheet.py` / `mark_sheet.py` where used) for changed, borrowed, and mark-positioned glyphs beside the matched face.
- [ ] **Rendered document comparison**: Inspect rendered matched-vs-open comparisons across **every** covered script and **every** shipped style (Regular, Bold, Italic, Bold Italic) — checking vertical baseline alignment (zero vertical jump when blinking matched vs open), even inter-letter rhythm (zero fake mid-word spaces), line breaks, vertical rhythm, stroke balance, punctuation/bullets/geometric shapes, diacritics, and complex-script shaping before marking the PR ready for review.

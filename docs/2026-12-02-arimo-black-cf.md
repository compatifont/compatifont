# Arimo Black CF, the open font for Arial Black

## TL;DR

Arimo Black CF is an open font that replaces Windows Arial Black 5.23 at the `layout` compatibility level across all 667 mapped characters.
Its outlines come from extrapolating the variable font `Arimo[wght].ttf` past Bold (700) with stem-compensated horizontal advance fitting (`tx = 2.08`, `ty = 2.05`, `sx = 1.10`, `sy = 1.0405`), plus seven borrowed arrows from Noto Sans Math.
During extrapolation, per-axis curve monotonicity prevents cusps like the spike on `2`, advance-ratio scaling with compensated `tx` keeps vertical stems uniform while eliminating overhangs on `@`, `W`, `π`, `д` and `―`, and an automatic topology guard keeps tight counters open.
Four Regular-weight symbols (`_`, `√`, `∞`, `∫`) stay at Arimo 400 and two tight glyphs (`⁵`, `₻`) stay at Arimo 700, while lowercase `r` keeps its full Regular-to-Bold reach.

## Arial Black

Windows ships Arial Black 5.23 as a single heavy display face (`windows-ariblk.ttf`, SHA-256 `10df702864b1f89cb29ba0d6b97c04228338d16807e13e8d8c74b91aba5e5f23`). It maps 667 characters at 2048 units per em with `OS/2` version 3, weight class 900, cap height 1466 and x-height 1062. It carries 496 legacy `kern` pairs alongside 6,101 `GPOS.kern` pairs, plus the `hdmx`, `LTSH` and `gasp` device tables, with no `VDMX` and no `STAT` table.

Arimo's open variable font (`bases/arimo-vf-903d466732/Arimo[wght].ttf`, from `google/fonts` `ofl/arimo` commit `903d466732`) covers all 667 characters of Arial Black, so no character stays unmapped. However, Arimo's weight axis stops at Bold (700), where the vertical stem of `I` is 295 units and the cap height is 1409 units. Arial Black reaches a 454-unit vertical stem and a 1466-unit cap height, with a 360-unit horizontal bar, so scaling Arimo Bold alone cannot close the weight gap without stretching the counters out of shape.

## Extrapolation method

Step 0 of the build (`tools/build/extrapolate.py`, recorded as an exception in `AGENTS.md`) generates a static Black base face from Arimo's variable font before the normal `compatifont` pipeline copies Arial Black's advances, kerning and line metrics along with measured device tables. Every outline adjustment happens in step 0 using only Arimo's own 400 and 700 masters, without reading any closed outline coordinates. After step 0, each glyph moves sideways only.

The extrapolation follows Tim Ahrens' widen-then-extrapolate approach, combining uniform scaling `(sx, sy)` with anisotropic extrapolation `(tx, ty)` along the `400 -> 700` master vector. For each simple glyph with point-compatible masters `a1` (Regular 400) and `a2` (Bold 700), step 0 runs five operations in order.

1. Master center alignment and capped width growth (`_normalize_master_x`). Before extrapolating, the opposite master `a1` is horizontally centered on the reference master `a2` so advance shifts between Regular and Bold do not push glyphs off-center when multiplied by `tx`. For glyphs wider than 20% of the em (`409.6` units), outer-width growth from 400 to 700 is capped at 1.5% of the em (`30.72` units). Single-stem glyphs like `I` and `l` stay below the 20% threshold and keep their full stem thickening, while wider glyphs keep modest outward growth without multiplying outlier jumps like `π` (`+227` units) or `Ф` (`+285` units).
2. Coordinate extrapolation and scaling. Every point moves to `(a1_x + tx * (a2_x - a1_x)) * sx` in X and `(a1_y + ty * (a2_y - a1_y)) * sy` in Y. Draft 5 uses `tx = 2.08`, `ty = 2.05`, `sx = 1.10`, and `sy = 1.0405`. Composite component offsets scale by `(sx, sy)` and vertical metrics in `hhea` and `OS/2` scale by `sy`. The stale variable-font `STAT` table is then removed.
3. Tangent-preserving curve monotonicity (`_preserve_monotonicity`). Pushing a curve past Bold can cause two neighboring points to move toward each other and cross, creating a self-intersecting loop or a sharp spike. Before overlap removal, cyclic isotonic projection checks every curve edge (any edge touching at least one off-curve point) along X and Y independently and projects reversed edges back to the reference master's non-decreasing or non-increasing order. Curve edges that were already vertically or horizontally aligned in both masters and in the raw extrapolation stay aligned, which preserves smooth tangents at extrema while leaving straight-line polygon edges untouched.
4. Overlap removal and dust stripping. `skia-pathops` simplifies overlapping contours with clockwise winding, and degenerate micro-contours smaller than 500 square units are dropped.
5. Automatic topology and area guard (`_guard_topology`). If a glyph's significant contour count changes relative to Bold (meaning a counter hole closed or an open gap fused shut), or if its ink area shrinks by more than 5% relative to Bold (catching backwards-thinning rules like `underscore`, whose height drops from 130 units at 400 to 78 units at 700), a 9-step binary search eases `(tx, ty)` back toward `(1.0, 1.0)` until the contour count and area hold.

After step 0, `fonts/arimo-black-cf/recipe.toml` borrows seven arrows (`U+2190` through `U+2195` and `U+21A8`) from `NotoSansMath-Regular.ttf` at scale `0.901`, matching `arimo-narrow-cf`, because Arimo's own arrows stand at about 64% of Arial Black's size. Sidebearing placement uses `places = "balanced"` (`tools/build/base_places.py`), which centers each glyph's ink box symmetrically inside Arial Black's fixed advance width.

## Draft history

Five drafts were built on 2026-12-02 while auditing Latin, Greek, Cyrillic, digits and symbol sets against stock Windows Arial Black 5.23.

Draft 1 established the extrapolated variable-font pipeline (`tx = 2.22`, `ty = 2.05`, `sx = 1.08`, `sy = 1.0405`) with `GPOS.kern` (6,101 pairs) and measured device tables (`hdmx`, `LTSH` and `gasp`), along with the `_area_valid` guard for backwards-thinning glyphs. Visual review showed collisions in Greek and Latin where glyphs with large 400-to-700 width jumps expanded past Arial Black's advances.

Draft 2 introduced wide-glyph outer-width normalization (initially capping outer-width growth to zero for glyphs wider than 20% of the em) and shifted the recipe to `tx = 2.13`, `ty = 2.05`, `sx = 1.10`, `sy = 1.0405`. It also added `places = "balanced"` and borrowed the seven Noto Sans Math arrows.

Draft 3 fixed uneven spacing seen in letters such as `a`, `c`, `k`, `C` and `F`. Aligning the opposite master's horizontal center to Bold before extrapolation removed `+50` to `+75` units of rightward drift caused by Bold advance growth, and simplifying `balanced_target` to symmetric centering inside each Arial Black advance made inter-letter rhythm uniform.

Draft 4 addressed two visual findings from Draft 3. Lowercase letters and digits had landed narrower than Arial Black (median width ratio `0.964` on `a` to `z` and `0.911` on `0` to `9`) because capping width growth to zero stripped the `+90` to `+124` units of natural outward stem growth that Arimo lowercase glyphs have from Regular to Bold. Allowing a 1.5% em growth cap at `tx = 2.08` brought median ink-width ratios against Arial Black to `1.001` on `A` to `Z`, `0.995` on `a` to `z`, `0.998` on Greek, `0.973` on Cyrillic and `0.941` on `0` to `9`, with lowercase `n` matching Arial Black's width (`1124` versus `1123` units) and stem (`407` versus `407` units). Draft 4 also added a 2D dot-product handle clamp that removed the vertical loop on `2`, `~`, `r`, `u` and `ф`.

Draft 5 (`302363ed536761fff828555a16d988cd777e0e7a2e689c952780b12228f3ea97`) fixed a remaining horizontal cusp on `2` and a diagonal kink on Cyrillic `к`. On `2`, on-curve point 10 had moved right to `x = 767` while the vertical inner wall at points 12 to 14 moved left to `x = 730`, leaving a 37-unit horizontal overshoot that kept a positive 2D dot product because `dy` stayed upward. Replacing the 2D handle clamp with tangent-preserving per-axis curve monotonicity removed the overshoot on `2` and `к` without leaving a stair-step at the vertical tangent.

Draft 6 (`e2d13a6bf3f0e5cf634473f3d7e12e8e02ab16cf38bf5dbcced922af497e6e38`) resolved every item from the 667-glyph visual triage. Turning on `advance_fit = true` scales wide glyphs horizontally toward `office_advance / arimo_700_advance` (reading advance widths only, never closed outlines) while compensating `tx` in the opposite direction so vertical stem thickness stays constant across the face. That eliminated collisions on `@`, `―`, `π`, `д` and `W` while tightening default spacing on lowercase and digits. Proportional sidebearing balancing in `base_places.py` (preserving Arimo's `lsb / (lsb + rsb)` share within `[0.20, 0.80]`) and `uncapped_width = ["U+0072"]` gave lowercase `r` full horizontal reach (`835` units) without breaking `ft` or `rf`. Finally, `keep_start = ["U+005F", "U+221A", "U+221E", "U+222B"]` kept `_`, `√`, `∞` and `∫` at Regular weight (fitting `_`, `∞` and `∫` to their advance), and `keep_end = ["U+2075", "U+20BB"]` kept `⁵` and `₻` at Bold weight so the top arm of `⁵` stays separated and `₻` stays free of inner-loop pinches.

## Verification and audit results

Draft 6 passes `tools/fonts.py check arimo-black-cf` byte for byte (`4 files equal`), along with `compatifont verify` and `compatifont validate`. Against Arial Black 5.23, `compatifont check` records level `layout` with 0 missing characters and every metric, line value, device table and kerning table equal, leaving only the four `glyf` bounding boxes different.

Out of the 667 mapped characters of Arial Black, the automatic topology and area guard now eases 5 glyphs back toward Bold so their counters stay intact (`Ŋ`, `Θ`, `Ђ`, `⁸`, plus any glyph whose stem-compensated `tx` approaches counter closure), while `_`, `⁵` and `₻` are explicitly held at their base masters in `recipe.toml`.

## Remaining design differences

Minor drawing differences inherent to Arimo remain on a few secondary symbols, including smaller musical notes (`♪`, `♫`) and gender symbols (`♀`, `♂`) compared to Arial Black, and `□`, `◊` and `▬` shapes that match Arimo's own proportions.

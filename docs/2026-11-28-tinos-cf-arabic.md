# Tinos CF's Arabic on the build tools of main

Tinos CF's draft 16 was built with the tools of 2026-11-27, before Celeborn CF's work changed the
Arabic step: the borrowed letters' ink edges, Times New Roman's contextual alternates, its kerning
beside spaces and punctuation, the tatweel of its width, and the rules for shapes wider than the
closed font's room. Arimo CF took these tools in its draft 18 and its lam-alef fix in draft 19
(`docs/2026-11-28-arimo-cf-arabic.md`). On 2026-11-28 the watch asked lane B to build Tinos CF's
Arabic again with the current tools, as draft 18 did for Arimo CF, and to fix what its check
against Times New Roman shows.

## Draft 16 against Times New Roman 7.12

The check of draft 16 with the checker of `main` equals the committed check. Its Arabic:

- 360,112 Arabic shaping samples differ (`compatifont check --list Arab`), 180,056 in each of the
  Regular and the Bold. 358,720 of them are unsized (the two faces give another count of glyphs),
  nearly all words of 5 and 6 characters with marks.
- `GSUB` differs in 5,521,856 samples and `GPOS` in 6,203,002; `GPOS.kern` is equal, and Times New
  Roman has no Arabic pairs in it.
- `OS/2.ulCodePageRange` differs in the Regular and the Bold: their second range is 0xDFF70000
  against Times New Roman's 0xFFFF0000. The two bits that the draft lacks, 19 and 29, are the
  Arabic OEM code pages 864 and 708. `open_draft.py` takes the first range from the Office face
  and leaves the base's second range; the italic faces have the same second range as Times New
  Roman's, which lacks those bits there.
- `post.italicAngle` differs in the italic faces, -16.330 against -16.333; that is not Arabic, and
  five other fonts show it too, so it is left for a change of its own.

Times New Roman's Arabic is close to Arial's: of their 695 Arabic characters, 674 have the same
advance in the Regular face and 536 the same outline. Draft 16's list of differing samples has
360,112 entries, as Arimo CF's draft 17 had, and the two lists differ in 1,379 samples each way.

## The change

`open_draft.py` also takes the Office face's second code page range, `ulCodePageRange2`, as it
takes the first. This changes every font at its next build: each face then declares the Office
face's code pages.

## Draft 17

The recipe does not change. The device data are measured again, with F-Office's `xtask` at
`39097fcc` (draft 16's were measured at `32b4824a06e3`), at draft 16's epoch.

### Prediction, against Times New Roman 7.12, beside draft 16

From Arimo CF's drafts 17 to 19, which took the same tools: 80 samples fixed and none broken,
`GSUB` unchanged, `GPOS` 80 fewer, and fewer differing glyph boxes.

- Arabic samples that differ: from 1 to 200 fewer than 360,112, and no sample that draft 16 shapes
  as Times New Roman differs in draft 17; no lam-alef pair differs.
- `GSUB`: at most 5,521,856 differing samples; `GPOS`: from 1 to 200 fewer than 6,203,002.
- `GPOS.kern`: equal.
- `glyf.xMin` and `glyf.xMax`: fewer differing glyphs than 12,477 and 12,829.
- `OS/2.ulCodePageRange`: equal.
- `post.italicAngle`: differs, as before.
- Every other item keeps its result, at the level "widths": the advances, the line values, `kern`,
  `cmap` and the device tables `hdmx`, `LTSH` and `VDMX`.
- The Italic and Bold Italic faces change in no item of the check.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check tinos-cf` rebuilds the
  faces equal from the record.

The prediction fails if a sample that draft 16 shapes as Times New Roman differs, if no Arabic
sample is fixed, or if an item other than the Arabic shaping, the glyph boxes and
`OS/2.ulCodePageRange` changes its result.

### Result

Every predicted item held but one: `glyf.xMax` differs in 10 more places, not fewer.

| Item, against Times New Roman 7.12 | Draft 16 | Draft 17 |
| --- | ---: | ---: |
| Arabic shaping samples that differ (`--list Arab`) | 360,112 | 360,032 |
| `GSUB`, differing samples | 5,521,856 | 5,521,856 |
| `GPOS`, differing samples | 6,203,002 | 6,202,922 |
| `GPOS.kern` | equal | equal |
| `glyf.xMin`, differing glyphs | 12,477 | 12,303 |
| `glyf.xMax`, differing glyphs | 12,829 | 12,839 |
| `OS/2.ulCodePageRange` | differs | equal |

- The 80 samples that left the list are 40 in each face; no sample joined it, and no lam-alef pair
  differs. They are the 80 samples that Arimo CF's draft 18 fixed. The plan above was wrong to say
  that the lists of the two fonts differ in 1,379 samples: those lines differ only in their sizes.
  By face and sample, draft 16's list is Arimo CF's draft-17 list, and draft 17's list is Arimo
  CF's draft-19 list.
- `glyf.xMax`: the borrowed letters now keep Times New Roman's ink edge on their free side. A final
  form joins on its right, so its free side is the left: 174 more glyphs match `xMin`, while 120
  final and other forms lose the `xMax` that they matched, as their joining side takes the rest
  of Mirza's width, and 110 others gain it. In all, 164 fewer glyph box edges differ. Arimo CF's
  `glyf.xMax` fell under the same tools; the prediction took that over without a measure of its
  own.
- The Italic and Bold Italic faces are equal to draft 16's byte for byte; their device data too.
  The Regular and Bold faces' device data equal draft 16's but for `hdmx`, which lists widths by
  glyph. `post.italicAngle` still differs in the italic faces.
- `outline_check.py` passes on all four faces. `arabic_view.py` (Times New Roman, draft 16 and
  draft 17 one above the other) shows draft 17's forms spaced closer to Times New Roman's and
  lam-alef as one ligature; the glyph sheets show Mirza's and Tinos's shapes moved sideways only,
  with their joining strokes. The cover, drawn again by the current cover tool, was looked at.
- `tools/fonts.py check tinos-cf` rebuilds the 12 files equal from the record.

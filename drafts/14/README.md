# Draft 14

The first draft built by `cargo xtask open-fonts build arien tilion --draft 14` from the recipes
`open-fonts/families/arien.toml` and `tilion.toml`, with its record `BUILD.toml`;
`cargo xtask open-fonts check --draft 14` builds it again from the record and compares every byte.
It was built twice with the epoch of `BUILD.toml`, first from the commit before the record named
its inputs by their Git objects, then by the command of the record: every face and list is
byte-equal between the two builds.

It takes the clean route (the base, its own outlines, Mirza's Arabic, the Office values, the
names, ink overlap, the hamza move and the marks), without draft 3's route, and is check-equal to
draft 13 (2026-11-26):

- every mapped code point (Arien 3,506 per Regular and Bold face and 2,811 per italic face,
  Tilion 3,678 and 2,983) and every glyph that `GSUB` reaches (4,505, 2,998, 4,834 and 3,155)
  draws equal, with equal advance and left side bearing (`draft_compare.py`); the glyphs that
  nothing reached are dropped: Arien Regular 82 and Bold 88, Tilion Regular 84 and Bold 90;
- the outline, hamza and mark lists are byte-equal to draft 13's;
- HarfBuzz shapes 2.84 million samples per Arabic face equal (`shaping_compare.py`);
- compatifont against Arial and Times New Roman: 46 of 48 items equal; `GSUB` and `GPOS` have
  270 fewer differing samples per family, as draft 13's `GSUB` carried a `DFLT` script and 36
  `GSUB` and 21 `GPOS` lookups from the Noto step of draft 3's route (`compat_diff.py`);
- layout identity, draft 13's drawing against draft 14's: 2,134 of 2,134 visible documents that
  use Arial or Times New Roman pass, 0 moved glyphs (`layout_identity.py compare --against`);
  against the Office fonts as draft 13: 2,036 pass and 98 move.

Sizes (`face_sizes.py`): 11,616,536 bytes raw, 4,031,571 with `zstd -19`, 3,259,728 as WOFF2.

# Free fonts

The free fonts that are said to match a closed font, or that are base candidates of an open font,
and their comparison with the closed fonts, the face match survey. Run the scripts with
`python3 -I -B` from the repository root.

- `open-fonts.toml` lists each release: the family, the version, the source address, the SHA-256
  value of each file and the license, and for each font file the closed font that it is compared
  with (a file of the closed font folder of Word for Windows).
- `open_fonts.py fetch tools/sources/open-fonts.toml ROOT` downloads each release into a new
  empty folder of its own, `ROOT/<folder>`, outside every repository, and checks each SHA-256
  value. From an archive it takes only the members that the manifest names. Nothing in a
  download is run. `verify tools/sources/open-fonts.toml` downloads every address a second time,
  into memory, and checks that the values are the same. `members URL` prints the names in one
  archive, and `fill tools/sources/open-fonts.toml ROOT` writes the values of a first download
  into the manifest's empty fields.
- `sanity.py manifest tools/sources/open-fonts.toml ROOT OFFICE_FOLDER OUT.tsv` compares each
  free font of the manifest with its closed font in `OFFICE_FOLDER` by character: the
  characters, advances, glyph boxes, the kerning that a layout engine of OpenType takes, and the
  line values. It writes counts and gaps only, and `sanity.py tables OUT.tsv` prints them as
  tables. `sanity.py pair OFFICE FREE` compares one pair. It needs fontTools: run it with
  `uv run --offline --with fonttools python -I -B`. It is the independent check of the layout
  engine's `face-match` command. `--placed-boxes` reads each glyph's box as a layout engine that
  draws by the points places the outline: the box of its points, moved by the left side bearing
  less the header's least x.
  `sanity.py header-boxes FONT...` counts the characters whose glyph header box is not the box of
  the glyph's points.
- `face_match_pairs.py run tools/sources/open-fonts.toml ROOT OFFICE_FOLDER XTASK OUT_DIR` runs
  the `face-match` command of an outside layout engine (the binary `XTASK`) on each pair of the manifest, keeps each
  report in `OUT_DIR`, and writes one row per pair to `OUT_DIR/pairs.tsv`; `collect` writes the
  rows again from the kept reports. `check OUT_DIR/pairs.tsv SANITY.tsv` compares its counts with
  those of `sanity.py manifest`, and `tables OUT_DIR/pairs.tsv SANITY.tsv` prints the tables of
  the kinds that only the tool reads. Counts, places and gaps only.

The closed fonts are only read; no script copies or changes one, and no output holds one of their
values.

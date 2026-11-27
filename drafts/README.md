# Drafts

The numbered drafts of the open fonts that a test, a note or a report uses, with their SHA-256
values. A trial build between drafts stays outside the repository. The drafts go to no public
repository or release before the owner's release decision, and a font crate takes a draft only
through `python3 tools/fonts.py import --draft <n>`, into its own ignored folder `fonts`.

- `<n>/`: the faces of draft `n` and `SHA256SUMS` (`sha256sum -c SHA256SUMS` checks them); from
  draft 8 also `outlines/`, what each Arabic glyph is drawn from (the input of
  `tools/build/outline_check.py`), and `sheets/`, page 1 of each face's sheet of
  `tools/build/glyph_sheet.py` (the 50 glyphs that moved most, each beside its base); from draft
  12 also `hamza/`, the hamza contours that the build moved up (`outline_check.py --hamza`); from
  draft 13 also `marks/`, the Arabic marks that the build moved up or down (`outline_check.py
  --marks`). From draft 14 also `BUILD.toml`, the build record: the command, the Git object of
  each input, the `SOURCE_DATE_EPOCH` of the build, the Python and package versions, each font's
  recipe with its SHA-256, each base and each closed face by version and SHA-256, and the SHA-256
  of each file that the build wrote.

Drafts 7 to 14 were built in another repository, before the fonts moved here, under the names
Arien (base Arimo) and Tilion (base Tinos); their records name that repository's commands and Git
objects, so `tools/fonts.py check` rebuilds drafts from 15 on. Draft 7 and 8 take the Arabic outlines of Noto
Naskh Arabic, the drafts from 9 those of Mirza.

Draft 15 is the first draft of Arimo CF and Tinos CF: draft 14 with the new names, built here
from the device data of draft 14, measured again on the faces of this build. Its faces have the tables of draft 14's faces byte
for byte except `name` and the checksum of `head` (`tools/table_compare.py`).

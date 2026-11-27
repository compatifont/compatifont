# Drafts

The numbered drafts of the open fonts that a test, a note or a report uses, with their SHA-256
values. A trial build between drafts stays outside the repository. The drafts go to no public
repository or release before the owner's release decision, and a font crate takes a draft only
through `python3 tools/fonts.py import --draft <n>`, into its folder `fonts`, which is committed
so that a build from a pinned commit has the faces.

- `<n>/`: the faces of draft `n`, `SHA256SUMS` (`sha256sum -c SHA256SUMS` checks them) and
  `BUILD.toml`, the build record: the command, the Git object of each input, the
  `SOURCE_DATE_EPOCH` of the build, the Python and package versions, each font's recipe with its
  SHA-256, each base and each closed face by version and SHA-256, and the SHA-256 of each file
  that the build wrote; `python3 tools/fonts.py check --draft <n>` rebuilds the draft from it.
  Also `outlines/`, what each Arabic glyph is drawn from (the input of
  `tools/build/outline_check.py`), `hamza/`, the hamza contours that the build moved up
  (`outline_check.py --hamza`), and `marks/`, the Arabic marks that the build moved up or down
  (`outline_check.py --marks`).

Draft 15 is the first draft of Arimo CF and Tinos CF. The drafts before it were built in another
repository under other names and are in this repository's history up to commit 9f81e5e; draft 15
has the tables of draft 14's faces byte for byte except `name`.

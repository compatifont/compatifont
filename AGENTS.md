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

- Never commit a font file, or a copy of any font's tables or outlines. A check stores counts, the
  level found, and the SHA-256 and version of both fonts.
- Every declaration has a `basis` and a `reference` that a reader can follow. List an item only
  when the maker's statement, the known list or a check says it; leave every other item out.
- `family_name`, `version` and each entry of `fonts` must equal the published files.
- Change the format in place and keep `format = 1` until the first release. Do not add readers for
  old forms.
- Write nothing about the owner except his name: no machines, local paths, accounts or private
  repository names.

## Commits

- Conventional Commits with a sign-off (`git commit -s`). Add `[skip ci]` to commits that change
  only documentation or descriptions.

## Checks

- Until there is code: every file in `fonts/` must parse as TOML and follow docs/SPEC.md.
- When the Rust reader or the Python checker arrives, add `slophammer-rs` or `slophammer-py` with
  its configuration, pin the checker's exact version in CI, and run it before every commit.

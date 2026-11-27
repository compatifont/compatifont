# Draft 11

Built by the scripts before the build records: a hand-ordered chain of the steps in
`tools/analysis/open-fonts`, through draft 3's route (`open_draft.py --boxes --arabic`, Noto
Naskh Arabic), which the build of draft 14 left out. It has no `BUILD.toml`, and `cargo xtask
open-fonts check --draft 11` cannot build it again. Its last steps, `office_values.py`, `own_names.py` and the two passes of `ink_overlap.py apply`, rerun on their stored inputs at main 93f1cff71a, give their outputs again, equal in every byte but the save time in `head`; the steps before them went through draft 3's route (2026-11-26). No test, note or page uses it after draft
14, which `cargo xtask open-fonts build` made from the recipes.

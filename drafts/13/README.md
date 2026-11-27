# Draft 13

Built by the scripts before the build records: a hand-ordered chain of the steps in
`tools/analysis/open-fonts`, through draft 3's route (`open_draft.py --boxes --arabic`, Noto
Naskh Arabic), which the build of draft 14 left out. It has no `BUILD.toml`, and `cargo xtask
open-fonts check --draft 13` cannot build it again. Rerun on draft 12 at main 93f1cff71a, `vowel_marks.py` gives these faces again, equal in every byte but the save time in `head` (2026-11-26). No test, note or page uses it after draft
14, which `cargo xtask open-fonts build` made from the recipes.

# Draft 7

Built by the scripts before the build records: a hand-ordered chain of the steps in
`tools/analysis/open-fonts`, through draft 3's route (`open_draft.py --boxes --arabic`, Noto
Naskh Arabic), which the build of draft 14 left out. It has no `BUILD.toml`, and `cargo xtask
open-fonts check --draft 7` cannot build it again. No test, note or page uses it after draft
14, which `cargo xtask open-fonts build` made from the recipes.

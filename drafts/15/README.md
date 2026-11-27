# Draft 15

The first draft built in this repository, by `python3 tools/fonts.py build arimo-cf tinos-cf
--draft 15` from the recipes `recipes/arimo-cf/recipe.toml` and `recipes/tinos-cf/recipe.toml`,
with its record `BUILD.toml`; `python3 tools/fonts.py check --draft 15` builds it again from the
record and compares every byte. It has the fonts' new names, Arimo CF and Tinos CF, and takes
the steps of draft 14 on the same bases, device data and epoch.

It is draft 14 with new names (2026-11-27):

- each of the eight faces has every table but `name` equal to draft 14's face of the same style,
  byte for byte (`tools/table_compare.py OLD NEW --except name`): 19 tables per Arimo CF face
  and 20 per Tinos CF face;
- the outline, hamza and mark lists are byte-equal to draft 14's.

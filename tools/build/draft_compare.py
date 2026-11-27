"""draft_compare.py OLD NEW: whether two builds of the same faces draw the same glyphs, for a new
build route that must keep a draft's glyphs while its glyph set and glyph order change.

For each face of OLD (a folder of .ttf files) and the face of NEW with the same file name: for
each code point that either maps, whether both map it and its glyph draws the same outline
(components decomposed, every point and contour the same), with the same advance and left side
bearing; for each glyph that a mapped code point reaches through the `GSUB` substitutions
(fontTools' closure, all features and scripts) in both faces under the same name, whether it
draws the same; and the glyphs of each face that no mapped code point reaches, by count, with the
size of the glyph set. Prints one line per face and the code points that differ, at most --show of them
(default 20).

`uv run -q --with fonttools python3 -I -B draft_compare.py OLD NEW [--show N]`
"""
import os
import sys

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont


def drawing(font, glyph_set, name):
    """The decomposed outline of glyph `name` with its advance and left side bearing."""
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(pen)
    return pen.value, font["hmtx"].metrics[name]


def reached(path):
    """The glyphs of the face at `path` that a mapped code point reaches, and the glyph order."""
    font = TTFont(path)
    options = Options()
    options.layout_features = ["*"]
    options.layout_scripts = ["*"]
    options.notdef_outline = True
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=font.getBestCmap().keys())
    subsetter._closure_glyphs(font)
    return subsetter.glyphs_retained, font.getGlyphOrder()


def compare(old_path, new_path, show):
    old, new = TTFont(old_path), TTFont(new_path)
    old_set, new_set = old.getGlyphSet(), new.getGlyphSet()
    old_cmap, new_cmap = old.getBestCmap(), new.getBestCmap()
    equal, differ, only_old, only_new = 0, [], [], []
    for code in sorted(set(old_cmap) | set(new_cmap)):
        if code not in new_cmap:
            only_old.append(code)
        elif code not in old_cmap:
            only_new.append(code)
        elif drawing(old, old_set, old_cmap[code]) == drawing(new, new_set, new_cmap[code]):
            equal += 1
        else:
            differ.append(code)
    old_reached, old_order = reached(old_path)
    new_reached, new_order = reached(new_path)
    both = sorted(old_reached & new_reached)
    drawn_differ = [name for name in both if drawing(old, old_set, name) != drawing(new, new_set, name)]
    print(f"{os.path.basename(old_path)}: mapped {equal + len(differ)} in both, equal {equal}, "
          f"differ {len(differ)}, only old {len(only_old)}, only new {len(only_new)}; reached glyphs "
          f"in both {len(both)}, differ {len(drawn_differ)}, only old {len(old_reached - new_reached)}, "
          f"only new {len(new_reached - old_reached)}; glyphs {len(old_order)} -> {len(new_order)}, "
          f"unreached {len(old_order) - len(old_reached)} -> {len(new_order) - len(new_reached)}")
    if drawn_differ:
        print("  reached glyphs that differ: " + " ".join(drawn_differ[:show])
              + (" ..." if len(drawn_differ) > show else ""))
    for kind, codes in (("differ", differ), ("only old", only_old), ("only new", only_new)):
        if codes:
            print(f"  {kind}: " + " ".join(f"U+{code:04X}" for code in codes[:show])
                  + (" ..." if len(codes) > show else ""))
    return not differ and not only_old and not only_new and not drawn_differ and old_reached == new_reached


def main():
    arguments = sys.argv[1:]
    show = 20
    if "--show" in arguments:
        at = arguments.index("--show")
        show = int(arguments[at + 1])
        del arguments[at:at + 2]
    old_dir, new_dir = arguments
    same = True
    for name in sorted(os.listdir(old_dir)):
        if name.endswith(".ttf") and os.path.exists(os.path.join(new_dir, name)):
            same &= compare(os.path.join(old_dir, name), os.path.join(new_dir, name), show)
    sys.exit(0 if same else 1)


if __name__ == "__main__":
    main()

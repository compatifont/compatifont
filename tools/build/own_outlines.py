"""Gives the glyphs of built drafts their base's outlines again, moved sideways only: no outline is
scaled or stretched.

For each face (a draft with the Office font's names, `open_draft.py --as-office`), each simple
glyph with contours whose name its base has (the face in BASE whose file name ends in -STYLE.ttf,
STYLE Regular, Bold, Italic or BoldItalic) gets the base's outline again (components decomposed),
and each glyph of a character outside the Arabic that the face, the base and the Office face map
and whose Office glyph has an outline is moved so that its left edge is the Office glyph's left
side bearing; a composite keeps its parts' places against each other. A glyph whose new outline
is the one that it had keeps its program; another loses it, so that `cargo xtask advance-deltas` gives it its deltas
again. Writes each face to OUT under its own file name and prints per face the counts of the
glyphs moved and changed.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B own_outlines.py OUT OFFICE BASE FACE...`
"""
import os
import sys

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_ranges  # noqa: E402
import own_vdmx  # noqa: E402

STYLES = {"regular": "Regular", "bold": "Bold", "italic": "Italic", "bold italic": "BoldItalic"}


def outline_of(base, name):
    """The base glyph `name` as a simple glyph, its components decomposed."""
    glyph_set = base.getGlyphSet()
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    pen = TTGlyphPen(None)
    recording.replay(pen)
    return pen.glyph()


def same(a, b):
    return (list(a.coordinates) == list(b.coordinates) and list(a.endPtsOfContours) == list(b.endPtsOfContours)
            and [flag & 1 for flag in a.flags] == [flag & 1 for flag in b.flags])


def move_sideways(font, office, codes=None):
    """each glyph of a character that both map (of `codes`, or all) whose Office glyph has an
    outline, moved sideways only so that its left edge and left side bearing are the Office glyph's
    left side bearing (the advance stays); every composite glyph keeps its parts where they were
    against each other, so that it moves as one or not at all. Returns {glyph name: (code, the
    move)}."""
    cmap, office_cmap = font.getBestCmap(), office.getBestCmap()
    glyf, office_glyf, hmtx = font["glyf"], office["glyf"], font["hmtx"].metrics
    wanted = {}
    for code, name in sorted(cmap.items()):
        other = office_cmap.get(code)
        if other is None or name in wanted or codes is not None and code not in codes or glyf[name].numberOfContours == 0:
            continue
        if office_glyf[other].numberOfContours == 0:
            continue
        wanted[name] = (code, office["hmtx"].metrics[other][1])
    done, settled = {}, set()

    def settle(name):
        if name in settled:
            return
        settled.add(name)
        glyph = glyf[name]
        if glyph.isComposite():
            for component in glyph.components:
                settle(component.glyphName)
                if component.glyphName in done:
                    move = done[component.glyphName][1]
                    xx, xy = component.transform[0] if hasattr(component, "transform") else (1, 0)
                    component.x -= round(move * xx)
                    component.y -= round(move * xy)
        if name not in wanted:
            return
        code, side = wanted[name]
        glyph.recalcBounds(glyf)
        move = side - glyph.xMin
        if glyph.isComposite():
            for component in glyph.components:
                component.x += move
        else:
            glyph.coordinates.translate((move, 0))
        glyph.recalcBounds(glyf)
        hmtx[name] = (hmtx[name][0], side)
        done[name] = (code, move)

    for name in font.getGlyphOrder():
        settle(name)
    return done


def refit(path, office, base):
    font = TTFont(path)
    if font["head"].unitsPerEm != base["head"].unitsPerEm:
        raise SystemExit(f"{os.path.basename(path)}: another em than its base")
    glyf, hmtx = font["glyf"], font["hmtx"].metrics
    base_cmap, office_cmap = base.getBestCmap(), office.getBestCmap()
    before, codes, base_names = {}, set(), set(base.getGlyphOrder())
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if name not in base_names or glyph.isComposite() or glyph.numberOfContours <= 0:
            continue
        new = outline_of(base, name)
        if new.numberOfContours <= 0:
            continue
        before[name] = (glyph, hmtx[name])
        new.recalcBounds(glyf)
        glyf[name] = new
        hmtx[name] = (hmtx[name][0], new.xMin)
    for code, name in font.getBestCmap().items():
        if not arabic_ranges.arabic(code) and name in base_names and code in base_cmap and code in office_cmap:
            codes.add(code)
    fitted = move_sideways(font, office, codes)
    changed = 0
    for name, (glyph, metrics) in before.items():
        if not same(glyf[name], glyph):
            changed += 1
            continue
        glyf[name] = glyph
        hmtx[name] = metrics
    return font, fitted, changed


def main():
    out, office_dir, base_dir, faces = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        family, style = own_vdmx.names(TTFont(path, lazy=True))
        found = [name for name in sorted(os.listdir(base_dir)) if name.endswith(f"-{STYLES[style]}.ttf")]
        if len(found) != 1:
            raise SystemExit(f"{base_dir}: not one face of the style {STYLES[style]}")
        base = TTFont(os.path.join(base_dir, found[0]))
        font, fitted, changed = refit(path, TTFont(office[(family, style)].path), base)
        target = os.path.join(out, os.path.basename(path))
        font.save(target)
        print(f"{os.path.basename(path)}: moved {len(fitted)}, changed {changed}", flush=True)


if __name__ == "__main__":
    main()

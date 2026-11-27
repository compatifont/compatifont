"""specimen.py FACES_DIR OUT.png [--work WORK]: one specimen image of an open font's four faces, for
the exposition of its own repository: the family name, a pangram in each face, a waterfall of
the regular face from 10 to 28 pt, and Article 1 of the Universal Declaration of Human Rights in
English, set by headless Chrome from the faces' own files. Only these public sample texts are
set; FACES_DIR holds the four faces (Regular, Bold, Italic, BoldItalic in their file names).
WORK (default: a folder beside OUT) keeps the page that Chrome sets.

Needs fontTools and Pillow and a Chrome or Chromium on PATH
(`uv run -q --with fonttools --with pillow python3 -I -B specimen.py ...`).
"""
import html
import os
import shutil
import subprocess
import sys

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops

PANGRAMS = ("The quick brown fox jumps over the lazy dog.", "Sphinx of black quartz, judge my vow. 0123456789")
ARTICLE = (
    "All human beings are born free and equal in dignity and rights. They are endowed with reason "
    "and conscience and should act towards one another in a spirit of brotherhood."
)
STYLES = (("Regular", 400, "normal"), ("Bold", 700, "normal"), ("Italic", 400, "italic"),
          ("BoldItalic", 700, "italic"))
WATERFALL = (10, 12, 16, 20, 28)
WIDTH = 900
SCALE = 2


def chrome():
    for name in ("google-chrome", "chromium", "chromium-browser"):
        if path := shutil.which(name):
            return path
    sys.exit("no Chrome or Chromium on PATH")


def faces_in(folder):
    found = {}
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".ttf"):
            continue
        stem = os.path.splitext(name)[0]
        for style, _, _ in STYLES:
            if stem.endswith("-" + style):
                found[style] = os.path.join(folder, name)
    if len(found) != len(STYLES):
        sys.exit(f"{folder} does not hold the four faces")
    return found


def page(faces, work):
    family = TTFont(faces["Regular"], lazy=True)["name"].getDebugName(4).rsplit(" ", 1)[0]
    rules = []
    for style, weight, slant in STYLES:
        link = os.path.join(work, f"{style}.ttf")
        if os.path.lexists(link):
            os.remove(link)
        os.symlink(os.path.realpath(faces[style]), link)
        rules.append(f"@font-face {{ font-family: specimen; src: url('{style}.ttf'); font-weight: {weight}; "
                     f"font-style: {slant}; }}")
    body = [f"<h1>{html.escape(family)}</h1>"]
    for style, weight, slant in STYLES:
        body.append(f"<p class='label'>{style}</p><p style='font-weight:{weight};font-style:{slant}'>"
                    f"{html.escape(PANGRAMS[0])}<br>{html.escape(PANGRAMS[1])}</p>")
    for size in WATERFALL:
        body.append(f"<p class='label'>{size} pt</p><p style='font-size:{size}pt;white-space:nowrap'>"
                    f"{html.escape(PANGRAMS[0])}</p>")
    body.append("<p class='label'>Universal Declaration of Human Rights, Article 1, 12 pt</p>"
                f"<p style='font-size:12pt'>{html.escape(ARTICLE)}</p>")
    return (
        "<!doctype html><html lang='en'><meta charset='utf-8'><style>"
        + "".join(rules)
        + f"body {{ margin: 24px; width: {WIDTH - 48}px; background: #fff; color: #111; overflow: hidden;"
        " font: 22pt/1.25 specimen; }"
        "h1 { font: 700 30pt/1.2 specimen; margin: 0 0 12px; }"
        "p { margin: 0 0 6px; } .label { font: 9pt/1.2 sans-serif; color: #888; margin: 14px 0 2px; }"
        "</style>" + "".join(body)
    )


def main():
    args = sys.argv[1:]
    work = None
    if "--work" in args:
        at = args.index("--work")
        work = args[at + 1]
        del args[at:at + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    folder, out = args
    work = work or os.path.splitext(out)[0] + "-work"
    os.makedirs(work, exist_ok=True)
    source = os.path.join(work, "specimen.html")
    with open(source, "w", encoding="utf-8") as handle:
        handle.write(page(faces_in(folder), work))
    shot = os.path.join(work, "shot.png")
    subprocess.run(
        [chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
         f"--force-device-scale-factor={SCALE}", f"--window-size={WIDTH},2400", "--virtual-time-budget=4000",
         f"--screenshot={shot}", f"file://{os.path.abspath(source)}"],
        check=True, capture_output=True,
    )
    image = Image.open(shot).convert("RGB")
    box = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
    if box:
        image = image.crop((0, 0, image.width, min(box[3] + 24 * SCALE, image.height)))
    image.save(out, optimize=True)
    print(f"{out}: {image.width} x {image.height} px")


if __name__ == "__main__":
    main()

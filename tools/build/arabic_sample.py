"""arabic_sample.py OUT WORK OPEN OFFICE: one page that sets a public sample Arabic paragraph, Article 1 of the
Universal Declaration of Human Rights in the United Nations' Arabic text, in the target's Arial and
Times New Roman and in open fonts that can give Arimo CF and Tinos CF their Arabic, each at 12 and 24
pt, with each font's license under it.

Downloads the pinned releases of RELEASES from their publishers' GitHub releases into
OPEN/<name>/<version>/ (a folder outside every repository) when they are not there, and checks that each license file
is the SIL Open Font License 1.1. FreeSerif comes from OPEN/freefont/20120503,
Arial and Times New Roman from the target's font folder OFFICE. Each
sample is set by headless Chrome, whose shaping is HarfBuzz's, and only its image goes to OUT, so
that no font file is served. A font that lacks a character of the paragraph is named and its
sample left out, so that no fallback font can stand in. WORK keeps the pages that Chrome sets.

Needs fontTools and Pillow and a Chrome or Chromium on PATH
(`uv run -q --with fonttools --with pillow python3 -I -B tools/build/arabic_sample.py OUT WORK OPEN OFFICE`).
"""
import html
import io
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops

GITHUB = "https://github.com"
SAMPLE = (
    "يولد جميع الناس أحرارًا متساوين في الكرامة والحقوق. "
    "وقد وهبوا عقلاً وضميرًا وعليهم أن يعامل بعضهم بعضًا بروح الإخاء."
)
SIZES = (12, 24)
# The width of the text column, in CSS pixels: 6.5 in, a Letter page less two 1 in margins.
WIDTH = 624
SCALE = 2
OFL = ("SIL OPEN FONT LICENSE", "Version 1.1")
GPL = ("GNU GENERAL PUBLIC LICENSE", "Version 3")
RELEASES = (
    {"name": "Noto Naskh Arabic", "folder": "noto-naskh-arabic", "version": "2.021",
     "url": "notofonts/arabic/releases/download/NotoNaskhArabic-v2.021/NotoNaskhArabic-v2.021.zip",
     "font": "NotoNaskhArabic/unhinted/ttf/NotoNaskhArabic-Regular.ttf", "license": "OFL.txt"},
    {"name": "Noto Sans Arabic", "folder": "noto-sans-arabic", "version": "2.013",
     "url": "notofonts/arabic/releases/download/NotoSansArabic-v2.013/NotoSansArabic-v2.013.zip",
     "font": "NotoSansArabic/unhinted/ttf/NotoSansArabic-Regular.ttf", "license": "OFL.txt"},
    {"name": "Amiri", "folder": "amiri", "version": "1.003",
     "url": "aliftype/amiri/releases/download/1.003/Amiri-1.003.zip",
     "font": "Amiri-1.003/Amiri-Regular.ttf", "license": "Amiri-1.003/OFL.txt"},
    {"name": "Vazirmatn", "folder": "vazirmatn", "version": "33.003",
     "url": "rastikerdar/vazirmatn/releases/download/v33.003/vazirmatn-v33.003.zip",
     "font": "fonts/ttf/Vazirmatn-Regular.ttf", "license": "OFL.txt"},
)


def fetch(open_root, release):
    """The paths of the release's regular face and license file under `open_root`, downloaded
    when missing."""
    folder = os.path.join(open_root, release["folder"], release["version"])
    font = os.path.join(folder, os.path.basename(release["font"]))
    license_file = os.path.join(folder, "OFL.txt")
    if not (os.path.exists(font) and os.path.exists(license_file)):
        os.makedirs(folder, exist_ok=True)
        archive = os.path.join(folder, os.path.basename(release["url"]))
        with urllib.request.urlopen(f"{GITHUB}/{release['url']}") as response, open(archive, "wb") as out:
            shutil.copyfileobj(response, out)
        with zipfile.ZipFile(archive) as bundle:
            for member, path in ((release["font"], font), (release["license"], license_file)):
                with bundle.open(member) as source, open(path, "wb") as out:
                    shutil.copyfileobj(source, out)
    return font, license_file


def licensed(path, marks):
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read().upper()
    return all(mark.upper() in text for mark in marks)


def name_of(font, name_id):
    record = font["name"].getName(name_id, 3, 1) or font["name"].getName(name_id, 1, 0)
    return str(record.toUnicode()).strip() if record else ""


def missing(font):
    cmap = font.getBestCmap()
    return sorted({f"U+{ord(ch):04X}" for ch in SAMPLE if ch != " " and ord(ch) not in cmap})


def chrome():
    for name in ("google-chrome", "chromium", "chromium-browser"):
        if path := shutil.which(name):
            return path
    sys.exit("no Chrome or Chromium on PATH")


def set_sample(browser, work, key, font, size):
    """Chrome's image of the paragraph in `font` at `size` pt, cropped to its ink and a margin."""
    folder = os.path.join(work, key)
    os.makedirs(folder, exist_ok=True)
    face = os.path.join(folder, "face" + os.path.splitext(font)[1])
    if not os.path.exists(face):
        os.symlink(os.path.realpath(font), face)
    page = os.path.join(folder, f"{size}.html")
    with open(page, "w", encoding="utf-8") as handle:
        handle.write(
            "<!doctype html><html lang='ar' dir='rtl'><meta charset='utf-8'><style>"
            f"@font-face {{ font-family: sample; src: url('{os.path.basename(face)}'); }}"
            f"body {{ margin: 8px; width: {WIDTH}px; background: #fff; }}"
            f"p {{ margin: 0; font: {size}pt/1.15 sample; }}"
            f"</style><p>{html.escape(SAMPLE)}</p>"
        )
    shot = os.path.join(folder, f"{size}.png")
    subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
         f"--force-device-scale-factor={SCALE}", f"--window-size={WIDTH + 16},{size * 12 + 40}",
         "--virtual-time-budget=3000", f"--screenshot={shot}", f"file://{page}"],
        check=True, capture_output=True,
    )
    image = Image.open(shot).convert("RGB")
    box = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
    if box:
        margin = 4 * SCALE
        image = image.crop((0, max(box[1] - margin, 0), image.width, min(box[3] + margin, image.height)))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue(), image.width // SCALE


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    out, work, open_root, target = sys.argv[1:]
    fonts = [
        {"name": "Arial", "font": os.path.join(target, "windows-arial.ttf"), "license": None},
        {"name": "Times New Roman", "font": os.path.join(target, "windows-times.ttf"), "license": None},
    ]
    for release in RELEASES:
        font, license_file = fetch(open_root, release)
        if not licensed(license_file, OFL):
            sys.exit(f"{release['name']}: the license file is not the SIL Open Font License 1.1")
        fonts.append({"name": release["name"], "font": font, "license": "SIL Open Font License 1.1",
                      "source": f"{GITHUB}/{release['url']}"})
    freefont = os.path.join(open_root, "freefont", "20120503")
    if not licensed(os.path.join(freefont, "COPYING"), GPL):
        sys.exit("FreeSerif: the license file is not the GNU GPL version 3")
    fonts.append({"name": "FreeSerif", "font": os.path.join(freefont, "FreeSerif.ttf"),
                  "license": "GNU General Public License version 3, with the GNU FreeFont font exception",
                  "source": "GNU FreeFont 2012-05-03"})
    browser = chrome()
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    sections = []
    for number, entry in enumerate(fonts):
        face = TTFont(entry["font"], lazy=True)
        version = name_of(face, 5)
        lacking = missing(face)
        key = f"{number}-{entry['name'].lower().replace(' ', '-')}"
        if entry["license"] is None:
            license_text = f"{name_of(face, 0)} Microsoft's license for the fonts of Windows."
            source = "the target's Windows font, read only and never served"
        else:
            license_text, source = entry["license"], entry["source"]
        print(f"{entry['name']}: {version}; {len(lacking)} characters of the sample missing")
        parts = [f"<h2>{html.escape(entry['name'])}</h2>"]
        if lacking:
            parts.append(f"<p class='gap'>Not set: the font lacks {len(lacking)} characters of the sample ({', '.join(lacking)}).</p>")
        else:
            for size in SIZES:
                data, width = set_sample(browser, work, key, entry["font"], size)
                name = f"{key}-{size}.png"
                with open(os.path.join(out, name), "wb") as handle:
                    handle.write(data)
                parts.append(f"<div class='size'>{size} pt</div><img src='{name}' width='{width}' alt=''>")
        parts.append(
            f"<p class='license'>{html.escape(version)}. Source: {html.escape(source)}. "
            f"License: {html.escape(license_text)}</p>"
        )
        sections.append("<section>" + "".join(parts) + "</section>")
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as handle:
        handle.write(
            "<!doctype html><html lang='en'><meta charset='utf-8'><title>Arabic sample</title><style>"
            "body { margin: 24px auto; max-width: 700px; font: 13px system-ui, sans-serif; color: #222; }"
            "section { margin: 0 0 28px; padding: 0 0 16px; border-bottom: 1px solid #ddd; }"
            "h2 { font-size: 16px; margin: 0 0 8px; } .size { color: #777; margin: 8px 0 2px; }"
            "img { display: block; } .license { color: #555; font-size: 12px; } .gap { color: #a33; }"
            "</style><h1>Arabic sample</h1><p>Article 1 of the Universal Declaration of Human Rights, the "
            "United Nations' Arabic text, set by Chrome (HarfBuzz shaping) in each font, 6.5 in wide.</p>"
            + "".join(sections)
        )
    print(f"{len(fonts)} fonts, {sum(1 for s in sections if 'img' in s)} set")


if __name__ == "__main__":
    main()

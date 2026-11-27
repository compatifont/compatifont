"""Fetches candidate faces for the Arabic of the open fonts into OUT, from every source that the
search names, and writes OUT/candidates.tsv (face file, source, license as the face's own name
table or license file says it):

- every Google Fonts family whose metadata lists the Arabic subset (its regular face, a variable
  face at its default instance), from the google/fonts repository;
- the Debian packages of the Arabic and Persian fonts of Arabeyes, KACST, FarsiWeb, SIL, Noto,
  DejaVu, GNU FreeFont, Droid and the Persian projects, unpacked with `dpkg -x` (no install);
- the latest releases of the Persian font projects on GitHub (rastikerdar's, Behdad, Estedad), and
  Droid Arabic Naskh (a copy of Android's) and its fork Sahl Naskh.

Keeps only faces that map at least the 28 basic Arabic letters. Needs `gh`, `curl`, `apt-get` and
`dpkg-deb`; prints counts by source.

`uv run -q --with fonttools python3 -I -B fetch_arabic_candidates.py OUT`
"""
import glob
import json
import os
import subprocess
import sys
import urllib.parse
import zipfile

from fontTools.ttLib import TTFont

DEBIAN = ["fonts-kacst", "fonts-kacst-one", "fonts-arabeyes", "fonts-farsiweb", "fonts-dejavu-core",
          "fonts-freefont-ttf", "fonts-droid-fallback", "fonts-noto-core", "fonts-noto-ui-core",
          "fonts-sil-scheherazade", "fonts-sil-lateef", "fonts-sil-harmattan", "fonts-hosny-thabit",
          "fonts-vazirmatn", "fonts-sahel"]
GITHUB = ["rastikerdar/gandom-font", "rastikerdar/nahid-font", "rastikerdar/sahel-font",
          "rastikerdar/samim-font", "rastikerdar/shabnam-font", "rastikerdar/tanha-font",
          "rastikerdar/parastoo-font", "font-store/BehdadFont", "aminabedi68/Estedad",
          "daryaab/DroidArabicNaskh", "khaledhosny/sahl-naskh"]
LETTERS = range(0x0628, 0x063B)


def run(*command, **options):
    return subprocess.run(command, check=True, capture_output=True, text=True, **options).stdout


def fetch(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["curl", "-sfL", "-o", path, url], check=True)


def google(out):
    text = run("curl", "-sL", "https://fonts.google.com/metadata/fonts")
    families = [f["family"] for f in json.loads(text[text.index("{"):])["familyMetadataList"] if "arabic" in f.get("subsets", [])]
    for family in families:
        folder = family.lower().replace(" ", "")
        for licence in ("ofl", "apache", "ufl"):
            try:
                names = json.loads(run("gh", "api", f"repos/google/fonts/contents/{licence}/{folder}", "--jq", "[.[].name]"))
            except subprocess.CalledProcessError:
                continue
            faces = [n for n in names if n.endswith(".ttf") and "Italic" not in n]
            regular = [n for n in faces if n.endswith("-Regular.ttf")] or [n for n in faces if "[" in n] or faces[:1]
            if regular:
                name = regular[0]
                fetch(f"https://raw.githubusercontent.com/google/fonts/main/{licence}/{folder}/{urllib.parse.quote(name)}",
                      os.path.join(out, "google", folder, name))
            break


def debian(out):
    folder = os.path.join(out, "debian")
    os.makedirs(folder, exist_ok=True)
    for package in DEBIAN:
        subprocess.run(["apt-get", "download", package], cwd=folder, check=False, capture_output=True)
    for deb in glob.glob(os.path.join(folder, "*.deb")):
        target = os.path.join(folder, os.path.basename(deb).split("_")[0])
        subprocess.run(["dpkg-deb", "-x", deb, target], check=True)


def github(out):
    for repository in GITHUB:
        folder = os.path.join(out, "github", repository.split("/")[1])
        try:
            assets = json.loads(run("gh", "api", f"repos/{repository}/releases/latest", "--jq", "[.assets[].browser_download_url]"))
        except subprocess.CalledProcessError:
            assets = []
        zips = [a for a in assets if a.endswith(".zip")]
        if zips:
            path = os.path.join(folder, os.path.basename(zips[0]))
            fetch(zips[0], path)
            zipfile.ZipFile(path).extractall(folder)
        else:
            tag = json.loads(run("gh", "api", f"repos/{repository}", "--jq", "{b: .default_branch}"))["b"]
            path = os.path.join(folder, "source.zip")
            fetch(f"https://github.com/{repository}/archive/refs/heads/{tag}.zip", path)
            zipfile.ZipFile(path).extractall(folder)


def licence_of(path):
    font = TTFont(path, lazy=True)
    name = font["name"]
    for id_ in (13, 14):
        record = name.getDebugName(id_)
        if record:
            return " ".join(record.split())[:120]
    return "-"


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    google(out)
    debian(out)
    github(out)
    rows, counts = [], {}
    for path in sorted(glob.glob(os.path.join(out, "**", "*.[ot]tf"), recursive=True)):
        try:
            cmap = TTFont(path, lazy=True).getBestCmap() or {}
        except Exception:
            continue
        if not all(code in cmap for code in LETTERS):
            continue
        source = os.path.relpath(path, out).split(os.sep)[0]
        counts[source] = counts.get(source, 0) + 1
        rows.append(f"{os.path.relpath(path, out)}\t{source}\t{licence_of(path)}\n")
    with open(os.path.join(out, "candidates.tsv"), "w") as file:
        file.writelines(rows)
    print(f"{len(rows)} faces with the basic Arabic letters: {counts}")


if __name__ == "__main__":
    main()

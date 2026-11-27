"""face_sizes.py FACE...: the size of each face as it is, compressed with zstd at level 19 (the
`zstd` command), and as WOFF2 (fontTools with brotli), in bytes, as a Markdown table with a total
row, to choose how the open fonts ship.

`uv run -q --with fonttools --with brotli python3 -I -B face_sizes.py FACE...`
"""
import io
import os
import subprocess
import sys

from fontTools.ttLib import TTFont


def zstd(path):
    done = subprocess.run(["zstd", "-19", "-q", "-c", path], capture_output=True, check=True)
    return len(done.stdout)


def woff2(path):
    font = TTFont(path)
    font.flavor = "woff2"
    buffer = io.BytesIO()
    font.save(buffer, reorderTables=False)
    return len(buffer.getvalue())


def main():
    rows = [(os.path.basename(path), os.path.getsize(path), zstd(path), woff2(path)) for path in sys.argv[1:]]
    print("| Face | Raw | zstd -19 | WOFF2 |")
    print("| --- | ---: | ---: | ---: |")
    for name, *sizes in rows + [("Total", *(sum(row[i] for row in rows) for i in (1, 2, 3)))]:
        print(f"| {name} | " + " | ".join(f"{size:,}" for size in sizes) + " |")


if __name__ == "__main__":
    main()

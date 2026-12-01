"""ink_overlap.py measure|apply: how well each draft glyph's ink covers the Office glyph's ink of
the same character, and the sideways move that makes the cover best.

Each glyph is drawn unhinted at its place in its advance. The measure is the area of ink that the
two glyphs do not share (the sum of the gray differences), as a share of the Office glyph's ink.
The best shift is the sideways move, at most 0.1 em, that makes the area smallest: searched in
whole pixels at 240 pixels per em, then refined at 960. Unlike the middle of the ink box, it
follows the strokes that the two glyphs share, so a part that only one of them has (a foot on a
digit one, a longer hook of an f) does not pull the glyph away. Arabic glyphs are left out, as in
ink_centers.py.

The areas of all shifts of a glyph come at once, in whole gray levels, from one padded image and
its sliding windows. The area in floats, as the gray values of 0 to 1 sum it, then decides
between the shifts whose whole-level areas lie within its rounding of the least, so a tie falls
as the float sums make it fall.

`measure OFFICE BEFORE AFTER [OFFICE BEFORE AFTER...] [--top N] [--show CHARS]` prints per face
and script the area of BEFORE, of AFTER and at AFTER's best shift, how many glyphs AFTER makes
better and worse than BEFORE, and how many lie more than 0.01 em from the best shift; then the N
glyphs farthest from it, and the characters of --show (default "f1").

`apply OUT OFFICE DRAFT [OFFICE DRAFT...] [--jobs N] [--report]` moves each glyph outside Arabic
by its best shift, to the nearest unit: simple glyphs first, then each composite by what it still
needs after its components moved, its components by one offset; with the left side bearing in
`hmtx`. Nothing moves up or down, and no advance, kerning or place changes. Each face is written
to OUT under its own file name, and the count of moves is printed; with --report, also how many
glyphs lie more than 2 units from their best shift after the moves, which measures every glyph
again. N processes (default 1) measure the glyphs; each draws an Office glyph once per size.

When COMPATIFONT_CACHE names a folder, `apply` keeps each glyph's best move there, keyed by the
Office face's bytes, the character, the draft glyph's own bytes (its outline, the outlines of its
components and their metrics) and this code, and measures only the glyphs whose key it has not
seen: a draft that changes a few glyphs measures those. The kept moves come from the Office
faces and stay on the machine.

`uv run -q --with fonttools --with freetype-py --with numpy python3 -I -B ink_overlap.py ...`
"""

import argparse
import concurrent.futures
import ctypes
import hashlib
import os
import sqlite3
import sys
import tempfile
from collections import defaultdict
from collections.abc import Iterable, Sequence
from functools import cached_property
from importlib import metadata
from typing import Any, NamedTuple

import freetype
import numpy as np
import numpy.typing as npt
from fontTools.ttLib import TTFont
from freetype.ft_enums.ft_load_flags import FT_LOAD_FLAGS

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ink_centers import ARABIC_PART, script_of, shift_glyph

REACH = 0.1
COARSE, FINE = 240, 960
LIMIT = 0.01
UNHINTED = FT_LOAD_FLAGS["FT_LOAD_NO_HINTING"] | FT_LOAD_FLAGS["FT_LOAD_RENDER"]
# The float sum of an area errs by less than this share of the two glyphs' ink.
ROUNDING = 1e-4
# The variable that names the folder of the build's caches.
CACHE_VARIABLE = "COMPATIFONT_CACHE"


class Ink:
    """A glyph's gray levels (0 to 255) with the left and top edge of its image, in pixels."""

    def __init__(self, levels: npt.NDArray[np.uint8], left: int, top: int) -> None:
        self.levels, self.left, self.top = levels, left, top

    @cached_property
    def gray(self) -> npt.NDArray[np.float32]:
        return self.levels.astype(np.float32) / np.float32(255)

    @cached_property
    def total(self) -> int:
        return int(self.levels.sum(dtype=np.int64))


class Face:
    """A face drawn by FreeType, unhinted, at `ppem` pixels per em; each glyph drawn once."""

    def __init__(self, path: str, ppem: int) -> None:
        self.face = freetype.Face(path)
        self.face.set_pixel_sizes(ppem, ppem)
        self.ppem = ppem
        self.drawn: dict[int, Ink | None] = {}

    def ink(self, code: int) -> Ink | None:
        """The ink of a character's glyph, or None without ink."""
        if code not in self.drawn:
            if len(self.drawn) >= 32:
                self.drawn.clear()
            self.drawn[code] = self.draw(code)
        return self.drawn[code]

    def draw(self, code: int) -> Ink | None:
        self.face.load_char(chr(code), UNHINTED)
        slot = self.face.glyph
        bitmap = slot.bitmap
        if bitmap.width == 0 or bitmap.rows == 0:
            return None
        # `bitmap.buffer` copies the image into a list one pixel at a time; this copies its bytes.
        data = ctypes.string_at(bitmap._FT_Bitmap.buffer, bitmap.rows * bitmap.pitch)
        levels = np.frombuffer(data, dtype=np.uint8).reshape(bitmap.rows, bitmap.pitch)
        return Ink(levels[:, : bitmap.width], slot.bitmap_left, slot.bitmap_top)


def unshared(ours: Ink, theirs: Ink, shift: int) -> float:
    """The ink area that two glyphs do not share, `theirs` moved `shift` pixels to the right."""
    a, ax, ay = ours.gray, ours.left, ours.top
    b, bx, by = theirs.gray, theirs.left + shift, theirs.top
    left, top = min(ax, bx), max(ay, by)
    right = max(ax + a.shape[1], bx + b.shape[1])
    bottom = min(ay - a.shape[0], by - b.shape[0])
    canvas = np.zeros((top - bottom, right - left, 2), dtype=np.float32)
    canvas[top - ay : top - ay + a.shape[0], ax - left : ax - left + a.shape[1], 0] = a
    canvas[top - by : top - by + b.shape[0], bx - left : bx - left + b.shape[1], 1] = b
    return float(np.abs(canvas[..., 0] - canvas[..., 1]).sum())


def level_areas(ours: Ink, theirs: Ink, shifts: range) -> npt.NDArray[np.int64]:
    """The unshared area in gray levels of each shift of `shifts`, all at once. The area is the
    two glyphs' ink less twice the ink that they share, the smaller gray level of each pixel,
    which is nothing outside the rows of both images and the columns of `ours`: so `theirs` is
    cut to those rows and padded so that each sliding window holds it at one shift over the
    columns of `ours`."""
    a, b = ours.levels, theirs.levels
    count, total = len(shifts), ours.total + theirs.total
    top, bottom = min(ours.top, theirs.top), max(ours.top - a.shape[0], theirs.top - b.shape[0])
    if top <= bottom:
        return np.full(count, total, dtype=np.int64)
    a, b = a[ours.top - top : ours.top - bottom], b[theirs.top - top : theirs.top - bottom]
    width = a.shape[1]
    offset = count - 1 + theirs.left + shifts[0] - ours.left
    padded = np.zeros((top - bottom, width + count - 1), dtype=np.uint8)
    start, end = max(0, offset), min(padded.shape[1], offset + b.shape[1])
    if start < end:
        padded[:, start:end] = b[:, start - offset : end - offset]
    windows = np.lib.stride_tricks.sliding_window_view(padded, width, axis=1)
    shared = np.minimum(a[:, None, :], windows).sum(axis=(0, 2), dtype=np.int64)
    return total - 2 * shared[::-1]


def smallest(ours: Ink, theirs: Ink, shifts: range) -> int:
    """The shift that leaves the least ink unshared, the smaller shift on a tie. The float areas
    decide only between the shifts whose whole-level areas they could put first."""
    exact = level_areas(ours, theirs, shifts).tolist()
    near = min(exact) + ROUNDING * (ours.total + theirs.total)
    candidates = [shift for shift, area in zip(shifts, exact, strict=True) if area <= near]
    if len(candidates) == 1:
        return candidates[0]
    areas = {shift: unshared(ours, theirs, shift) for shift in candidates}
    return min(areas, key=lambda shift: (areas[shift], abs(shift)))


class Move(NamedTuple):
    """A sideways move in whole pixels at `ppem` pixels per em."""

    pixels: int
    ppem: int

    @property
    def em(self) -> float:
        return self.pixels / self.ppem


class Drawn(NamedTuple):
    office: Ink
    draft: Ink
    ppem: int


class Pair:
    """An Office face and a draft face, each drawn at the coarse and the fine size."""

    def __init__(self, office: Sequence[Face], draft: str) -> None:
        self.office = office
        self.draft = [Face(draft, ppem) for ppem in (COARSE, FINE)]

    @classmethod
    def of(cls, office: str, draft: str) -> Pair:
        return cls(office_faces(office), draft)

    def drawn(self, code: int) -> Drawn:
        """The two inks and the pixels per em at the fine size, or at the coarse size for a glyph
        too large for FreeType's rasterizer at the fine size."""
        for index in (1, 0):
            try:
                ours, theirs = self.office[index].ink(code), self.draft[index].ink(code)
            except freetype.FT_Exception:
                continue
            if ours is None or theirs is None:
                raise SystemExit(f"U+{code:04X} has no ink at {self.office[index].ppem} ppem")
            return Drawn(ours, theirs, self.office[index].ppem)
        raise SystemExit(f"U+{code:04X} cannot be drawn")

    def area(self, code: int) -> float:
        """The share of the Office ink that the draft glyph leaves unshared at its own place."""
        ours, theirs, _ = self.drawn(code)
        return unshared(ours, theirs, 0) / float(ours.gray.sum())

    def best_move(self, code: int) -> Move | None:
        """The draft glyph's best sideways move, or None when either glyph has no ink."""
        ours, theirs = self.office[0].ink(code), self.draft[0].ink(code)
        if ours is None or theirs is None:
            return None
        reach = round(REACH * COARSE)
        coarse = smallest(ours, theirs, range(-reach, reach + 1))
        ours, theirs, ppem = self.drawn(code)
        step = ppem // COARSE
        return Move(
            smallest(ours, theirs, range(coarse * step - step + 1, coarse * step + step)), ppem
        )

    def best_shift(self, code: int) -> tuple[float, float] | None:
        """The draft glyph's best sideways move in em, and the share of the Office ink left
        unshared there, or None when either glyph has no ink."""
        move = self.best_move(code)
        if move is None:
            return None
        ours, theirs, _ = self.drawn(code)
        return move.em, unshared(ours, theirs, move.pixels) / float(ours.gray.sum())


OFFICE: dict[str, list[Face]] = {}


def office_faces(path: str) -> list[Face]:
    """The Office face at both sizes, drawn once in this process: the Office faces never change."""
    if path not in OFFICE:
        OFFICE[path] = [Face(path, ppem) for ppem in (COARSE, FINE)]
    return OFFICE[path]


def cmap_of(face: TTFont) -> dict[int, str]:
    return face.getBestCmap() or {}


def shared_codes(*faces: str) -> list[int]:
    codes = set.intersection(*(set(cmap_of(TTFont(face, lazy=True))) for face in faces))
    return sorted(code for code in codes if script_of(code) != "Arab")


class Row(NamedTuple):
    code: int
    script: str
    before: float
    after: float
    best: float
    distance: float


def measure(args: argparse.Namespace) -> None:
    if len(args.faces) % 3:
        raise SystemExit("give the faces in threes: OFFICE BEFORE AFTER")
    for office, before, after in zip(
        args.faces[::3], args.faces[1::3], args.faces[2::3], strict=True
    ):
        old, new = Pair.of(office, before), Pair.of(office, after)
        rows = []
        for code in shared_codes(office, before, after):
            found = new.best_shift(code)
            if found is None or old.draft[0].ink(code) is None:
                continue
            shift, best = found
            rows.append(Row(code, script_of(code), old.area(code), new.area(code), best, -shift))
        report(after, rows, args.top, args.show)


def report(path: str, rows: list[Row], top: int, show: str) -> None:
    print(os.path.basename(path))
    by_script: defaultdict[str, list[Row]] = defaultdict(list)
    for row in rows:
        by_script[row.script].append(row)
    order = sorted(by_script, key=lambda s: (s != "Latn", -len(by_script[s])))
    for script in [*order, "all"]:
        summary(script, rows if script == "all" else by_script[script])
    print("  farthest from the best shift (em, + means the best shift lies to the left):")
    for row in sorted(rows, key=lambda r: -abs(r.distance))[:top]:
        line(row)
    print("  the characters of --show:")
    for row in rows:
        if chr(row.code) in show:
            line(row)


def summary(script: str, group: list[Row]) -> None:
    better = sum(1 for r in group if r.after < r.before - 0.01)
    worse = sum(1 for r in group if r.after > r.before + 0.01)
    far = sum(1 for r in group if abs(r.distance) > LIMIT)

    def mean(values: Iterable[float]) -> float:
        return sum(values) / len(group)

    print(
        f"  {script}: {len(group)} glyphs; mean unshared ink before "
        f"{mean(r.before for r in group):.3f}, after {mean(r.after for r in group):.3f}, "
        f"at the best shift {mean(r.best for r in group):.3f}; after better {better}, "
        f"worse {worse}; after more than 0.01 em from the best shift {far}"
    )


def line(row: Row) -> None:
    print(
        f"    U+{row.code:04X} {row.script} {row.distance:+.3f}  before {row.before:.3f} "
        f"after {row.after:.3f} best {row.best:.3f}"
    )


def digest(*parts: bytes) -> str:
    found = hashlib.sha256()
    for part in parts:
        found.update(len(part).to_bytes(8, "little"))
        found.update(part)
    return found.hexdigest()


def code_digest() -> str:
    """The digest of the code that measures a move and of the libraries that draw the glyphs."""
    with open(os.path.abspath(__file__), "rb") as file:
        source = file.read()
    versions = f"{freetype.version()} {metadata.version('freetype-py')} {np.__version__}".encode()
    return digest(source, versions)


def glyph_keys(office: str, draft: str, items: list[tuple[str, int]]) -> dict[str, str]:
    """The key of the best move of each glyph of `items` [(glyph, character)] of the face at
    `draft` against the face at `office`: what FreeType draws on both sides and how it measures."""
    with open(office, "rb") as file:
        office_part = hashlib.sha256(file.read()).digest()
    face: Any = TTFont(draft)
    glyf, hmtx, head = face["glyf"], face["hmtx"], face["head"]
    common = digest(code_digest().encode(), office_part, f"{head.unitsPerEm} {head.flags}".encode())
    own: dict[str, bytes] = {}

    def drawn(name: str) -> bytes:
        if name not in own:
            glyph = glyf[name]
            parts = [
                name.encode(),
                glyph.compile(glyf, recalcBBoxes=False),
                repr(hmtx[name]).encode(),
            ]
            if glyph.isComposite():
                parts += [drawn(component) for component in glyph.getComponentNames(glyf)]
            own[name] = digest(*parts).encode()
        return own[name]

    return {name: digest(common.encode(), str(code).encode(), drawn(name)) for name, code in items}


class Kept:
    """The best moves kept in the folder that COMPATIFONT_CACHE names, or none without it."""

    def __init__(self) -> None:
        root = os.environ.get(CACHE_VARIABLE)
        self.db = None
        if root:
            folder = os.path.join(root, "ink-overlap")
            os.makedirs(folder, exist_ok=True)
            self.db = sqlite3.connect(os.path.join(folder, "moves.sqlite"), timeout=600)
            with self.db:
                self.db.execute(
                    "create table if not exists moves"
                    " (key text primary key, pixels integer, ppem integer)"
                )

    def get(self, keys: Iterable[str]) -> dict[str, Move | None]:
        if self.db is None:
            return {}
        wanted, found = list(keys), {}
        for start in range(0, len(wanted), 500):
            part = wanted[start : start + 500]
            rows = self.db.execute(
                f"select key, pixels, ppem from moves where key in ({','.join('?' * len(part))})",
                part,
            )
            for key, pixels, ppem in rows:
                found[key] = None if pixels is None else Move(pixels, ppem)
        return found

    def put(self, moves: dict[str, Move | None]) -> None:
        if self.db is None:
            return
        with self.db:
            self.db.executemany(
                "insert or replace into moves values (?, ?, ?)",
                [(key, *(move or (None, None))) for key, move in moves.items()],
            )

    def close(self) -> None:
        if self.db is not None:
            self.db.close()


class Measurer:
    """The best shifts of a draft's glyphs, measured by `jobs` processes, each with its own
    drawings of the Office face, and taken from the moves kept before where they are known."""

    def __init__(self, office: str, jobs: int) -> None:
        self.office = office
        self.kept = Kept()
        self.pool = (
            concurrent.futures.ProcessPoolExecutor(
                jobs, initializer=office_faces, initargs=(office,)
            )
            if jobs > 1
            else None
        )
        self.jobs = jobs

    def __enter__(self) -> Measurer:
        return self

    def __exit__(self, *_: object) -> None:
        if self.pool:
            self.pool.shutdown()
        self.kept.close()

    def moves(self, draft: str, names: dict[str, int]) -> dict[str, int]:
        """{glyph: move in units} of the glyphs of `names` ({glyph: character}) that move."""
        face: Any = TTFont(draft, lazy=True)
        upem = face["head"].unitsPerEm
        items = list(names.items())
        keys = glyph_keys(self.office, draft, items) if self.kept.db is not None else {}
        known = self.kept.get(keys.values())
        missing = [(name, code) for name, code in items if keys.get(name) not in known]
        measured: dict[str, Move | None] = {}
        if self.pool is None or not missing:
            measured = shifts(self.office, draft, missing)
        else:
            parts = [missing[start :: self.jobs * 4] for start in range(self.jobs * 4)]
            for part in self.pool.map(
                shifts, [self.office] * len(parts), [draft] * len(parts), parts
            ):
                measured |= part
        self.kept.put({keys[name]: move for name, move in measured.items() if name in keys})
        found = {
            name: measured[name] if name in measured else known[keys[name]] for name, _ in items
        }
        moved = {name: round(move.em * upem) for name, move in found.items() if move}
        return {name: dx for name, dx in moved.items() if dx}


def shifts(office: str, draft: str, items: list[tuple[str, int]]) -> dict[str, Move | None]:
    pair = Pair.of(office, draft)
    return {name: pair.best_move(code) for name, code in items}


def apply(args: argparse.Namespace) -> None:
    if len(args.faces) % 2:
        raise SystemExit("give the faces in pairs: OFFICE DRAFT")
    os.makedirs(args.out, exist_ok=True)
    for office, draft_path in zip(args.faces[::2], args.faces[1::2], strict=True):
        with Measurer(office, args.jobs) as measurer:
            apply_face(measurer, office, draft_path, args.out, report=args.report)


def apply_face(
    measurer: Measurer, office: str, draft_path: str, out_folder: str, *, report: bool
) -> None:
    draft = TTFont(draft_path)
    cmap = cmap_of(draft)
    names: dict[str, int] = {}
    for code in shared_codes(office, draft_path):
        if not ARABIC_PART.match(cmap[code]):
            names.setdefault(cmap[code], code)
    out = os.path.join(out_folder, os.path.basename(draft_path))
    moved = 0
    with tempfile.TemporaryDirectory() as work:
        current = draft_path
        for composite in (False, True):
            glyf = draft["glyf"]
            group = {
                name: code for name, code in names.items() if glyf[name].isComposite() == composite
            }
            for name, dx in measurer.moves(current, group).items():
                shift_glyph(draft, name, dx)
                moved += 1
            current = os.path.join(work, f"step-{composite}.ttf")
            draft.save(current)
            draft = TTFont(current)
    draft.save(out)
    line = f"{os.path.basename(draft_path)}: {moved} moves"
    if report:
        left = measurer.moves(out, names)
        far = sum(1 for dx in left.values() if abs(dx) > 2)
        line += f"; more than 2 units from the best shift now {far} of {len(names)}"
    print(line)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    measuring = commands.add_parser("measure")
    measuring.add_argument("faces", nargs="+")
    measuring.add_argument("--top", type=int, default=15)
    measuring.add_argument("--show", default="f1")
    applying = commands.add_parser("apply")
    applying.add_argument("out")
    applying.add_argument("faces", nargs="+")
    applying.add_argument(
        "--jobs", type=int, default=int(os.environ.get("COMPATIFONT_INK_JOBS", "1"))
    )
    applying.add_argument("--report", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "measure":
        measure(args)
    else:
        apply(args)


if __name__ == "__main__":
    main()

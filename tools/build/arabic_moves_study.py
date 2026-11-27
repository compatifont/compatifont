"""arabic_moves_study.py MOVES: how compact the Arabic step's moves of marks can be written.

MOVES is the file of `arabic_observed.py --moves`: {the draft's glyph names of a letter or
ligature and its marks: {index of a mark: (x, y)}}. Prints counts only:

- the sequences by length, and the moved marks by the size of their move (the larger of |x| and
  |y|, in font units);
- the rules of each form: one rule per sequence (the form of the step today); one rule per mark
  sequence and move pattern, with the set of letters as a coverage (format 3); and, with one
  class definition of the letters and one of the mark sequences, the classes of each and the
  cells of a class table that move anything (format 2);
- the same counts without the moves of at most 1 unit, and of at most 2.

`python3 -I -B tools/build/arabic_moves_study.py MOVES`
"""

import collections
import pickle
import sys


def size(move):
    return max(abs(move[0]), abs(move[1]))


def bucket(value):
    for top in (1, 2, 4, 8, 16, 64):
        if value <= top:
            return f"<= {top}"
    return "> 64"


def kept(moves, least):
    """The moves of more than `least` units, without the sequences that keep none."""
    found = {}
    for sequence, moved in moves.items():
        big = {index: move for index, move in moved.items() if size(move) > least}
        if big:
            found[sequence] = big
    return found


def forms(moves):
    """The counts of rules of each form for `moves`."""
    by_marks = collections.defaultdict(dict)
    for sequence, moved in moves.items():
        by_marks[sequence[1:]][sequence[0]] = tuple(sorted(moved.items()))
    patterns = sum(len(set(bases.values())) for bases in by_marks.values())
    # One class of letters: the letters with the same pattern under every mark sequence.
    letters = collections.defaultdict(dict)
    for marks, bases in by_marks.items():
        for base, pattern in bases.items():
            letters[base][marks] = pattern
    letter_class = {}
    signatures = {}
    for base, row in letters.items():
        letter_class[base] = signatures.setdefault(tuple(sorted(row.items())), len(signatures))
    # One class of mark sequences: those with the same pattern on every letter class.
    columns = {}
    for marks, bases in by_marks.items():
        row = tuple(sorted({(letter_class[base], pattern) for base, pattern in bases.items()}))
        columns.setdefault(row, []).append(marks)
    cells = sum(len(row) for row in columns)
    return {
        "sequences": len(moves),
        "mark sequences": len(by_marks),
        "rules, one per mark sequence and pattern": patterns,
        "letter classes": len(signatures),
        "mark sequence classes": len(columns),
        "cells that move": cells,
    }


def main(argv):
    if len(argv) != 1:
        sys.exit(__doc__)
    with open(argv[0], "rb") as file:
        moves = pickle.load(file)
    lengths = collections.Counter(len(sequence) for sequence in moves)
    sizes = collections.Counter(
        bucket(size(move)) for moved in moves.values() for move in moved.values()
    )
    distinct = len({move for moved in moves.values() for move in moved.values()})
    print(f"sequences by length: {dict(sorted(lengths.items()))}")
    print(f"moved marks by size: {dict(sorted(sizes.items()))}; distinct moves: {distinct}")
    for least in (0, 1, 2):
        print(f"moves of more than {least} units: {forms(kept(moves, least))}")


if __name__ == "__main__":
    main(sys.argv[1:])

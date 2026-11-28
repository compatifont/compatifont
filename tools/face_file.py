"""The face that a tool's argument names, as a recipe names an Office face: a file, or the face N
of a collection as `FILE#N`, such as `windows-cambria.ttc#0` for Cambria's Regular."""

from fontTools.ttLib import TTFont


def open_face(spec: str, lazy: bool | None = None) -> TTFont:
    """The face `spec`: a file, or the face N of a collection as `FILE#N`."""
    path, mark, number = spec.rpartition("#")
    if mark and number.isdigit():
        return TTFont(path, lazy=lazy, fontNumber=int(number))
    return TTFont(spec, lazy=lazy)

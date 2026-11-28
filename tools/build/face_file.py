"""The face that a recipe or a tool's argument names: a file, or the face N of a collection as
`FILE#N`, such as `windows-cambria.ttc#0` for Cambria's Regular."""

from fontTools.ttLib import TTFont


def face_spec(spec: str) -> tuple[str, int]:
    """The file and the face number of `spec`, -1 for a file of one face."""
    path, mark, number = spec.rpartition("#")
    if mark and number.isdigit():
        return path, int(number)
    return spec, -1


def open_face(spec: str, lazy: bool | None = None) -> TTFont:
    """The face `spec`: a file, or the face N of a collection as `FILE#N`."""
    path, number = face_spec(spec)
    if number < 0:
        return TTFont(path, lazy=lazy)
    return TTFont(path, lazy=lazy, fontNumber=number)

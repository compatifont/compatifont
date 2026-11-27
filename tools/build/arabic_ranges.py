"""The code points of the Arabic blocks, presentation forms included, for the steps that treat the
Arabic part of an open font apart from the rest."""

ARABIC_RANGES = ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))


def arabic(code):
    return any(low <= code <= high for low, high in ARABIC_RANGES)

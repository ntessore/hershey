"""Read optional anchor coordinates from glyph definitions."""

from ast import literal_eval


def split_glyph_definition(definition):
    """Return the bounds, stroke lines, and optional integer raster anchors."""

    header, _, drawing = definition.partition("\n")
    pairs = literal_eval(header)
    if not isinstance(pairs, (tuple, list)) or len(pairs) not in (2, 3):
        raise ValueError("expected one bounds pair or a bounds pair followed by two anchor pairs")
    bounds, anchors = (pairs[0], tuple(pairs[1:])) if len(pairs) == 3 else (pairs, ())
    if not (
        isinstance(bounds, (tuple, list))
        and len(bounds) == 2
        and all(type(value) in (int, float) for value in bounds)
    ):
        raise ValueError("expected two numbers for the left and right bounds")
    for index, point in enumerate(anchors, 1):
        if not (
            isinstance(point, (tuple, list))
            and len(point) == 2
            and all(type(value) is int for value in point)
        ):
            raise ValueError(f"anchor {index}: expected two integer raster coordinates")
    return bounds, drawing.splitlines(), anchors

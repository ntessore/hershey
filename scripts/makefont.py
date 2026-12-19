"""Generate a font file from font and character specification.

Usage::

    fontforge -script scripts/makefont.py fonts/sans.ini

The stroker builds the union of the areas swept by a circular pen. FontForge
handles the glyphs, metrics, layout tables, hinting, and font export.

[charmap] maps Unicode character names to glyph IDs. Glyph definitions
are loaded from every INI file in the repository's glyphs directory.
Glyph IDs begin with a number, followed by a name when available.
Each glyph definition gives the horizontal bounds followed by one line per
stroke. Every glyph uses its source ID as its name and can have multiple
code points. Referenced alternates and math variants can be unencoded.
A font specification can also supply local definitions in [glyphs].
A [feature.TAG] section may map a
Unicode character name to an alternate glyph ID alongside its name and
type options.
For gsub_alternate, list the alternate glyph IDs in order, separated by commas.
A single ssty alternate is used at both script levels.
Encoded Latin f-ligatures are also exposed through the standard liga feature
when the font contains their component letters.
Latin-1 compositions and OpenType mark positioning use the above and below
anchor coordinates in glyph definitions. [accents] dotless-i can select
the drawing for i under an upper accent.

In [meta], use the same family name for related faces. The Italic style
sets the font's italic flags, and italic-angle gives its slant in degrees.
[metrics] may set text-line-pitch in source raster units.
[kerning] minimum-letter-clearance sets a centerline clearance for principal
Latin, Greek, and Cyrillic letter pairs, independent of pen width.

[math] enables an OpenType MATH table. [math-variants] lists comma-separated
larger glyph IDs by Unicode character name, in increasing size.
Math distances are expressed in source raster units. Configured gaps
are centerline clearances and are converted to ink clearances for OpenType.
The optional bold-weight-increment adds to the pen width for mathematical
bold and bold italic glyphs drawn from their encoded unbolded counterparts.
The optional script-percent-scale-down and scriptscript-percent-scale-down
values are percentages of the normal math size.
When [math] provides an index-baseline, the ssty alternates use that
baseline and are scaled inversely to script-percent-scale-down so they
render at their source raster size in first-level scripts.

"""

import argparse
import os
import re
import subprocess
import sys
import unicodedata
from ast import literal_eval
from cmath import phase, rect
from collections import defaultdict
from configparser import ConfigParser, Error
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from math import ceil, floor, isfinite, pi, sqrt, tan, tau
from pathlib import Path

# nominal em for fonts
EM = 1024
GLYPH_DIR = Path(__file__).resolve().parents[1] / "glyphs"

WEIGHT_CLASSES = {
    "Thin": 100,
    "ExtraLight": 200,
    "Light": 300,
    "Regular": 400,
    "Medium": 500,
    "SemiBold": 600,
    "Bold": 700,
    "ExtraBold": 800,
    "Black": 900,
}


def get_points(path, unit, left, baseline):
    """Compute points from a path."""
    return [((x - left) * unit, (baseline - y) * unit) for x, y in path]


# Tolerance for floating-point comparisons, in font units. The union is
# computed before FontForge converts curves and quantizes the output.
STROKE_EPSILON = 1e-7


# Complex numbers represent two-dimensional points and vectors. Multiplying
# by 1j rotates a vector counterclockwise by 90 degrees.
def dot(a, b):
    return (a.conjugate() * b).real


def cross(a, b):
    return (a.conjugate() * b).imag


@dataclass(frozen=True)
class Edge:
    """A line segment or a counterclockwise circular arc."""

    start: complex
    end: complex
    center: complex | None = None
    sweep: float = 0

    def point(self, t):
        if self.center is None:
            return self.start + (self.end - self.start) * t
        return self.center + (self.start - self.center) * rect(1, t * self.sweep)

    def parameter(self, point):
        if abs(point - self.start) <= STROKE_EPSILON:
            return 0.0
        if abs(point - self.end) <= STROKE_EPSILON:
            return 1.0
        if self.center is None:
            direction = self.end - self.start
            t = dot(point - self.start, direction) / abs(direction)**2
            if 0 < t < 1 and abs(self.point(t) - point) <= STROKE_EPSILON:
                return t
        else:
            start = self.start - self.center
            radial = point - self.center
            angle = phase(start.conjugate() * radial) % tau
            if abs(abs(radial) - abs(start)) <= STROKE_EPSILON and 0 < angle < self.sweep:
                return angle / self.sweep
        return None

    def tangent(self, point):
        if self.center is None:
            return self.end - self.start
        return 1j * (point - self.center)

    def bounds(self):
        # Arcs are split at the coordinate extrema on construction.
        return bounds(self.start, self.end)


def bounds(a, b, padding=0):
    return (min(a.real, b.real) - padding, min(a.imag, b.imag) - padding,
            max(a.real, b.real) + padding, max(a.imag, b.imag) + padding)


def overlaps(a, b):
    return (a[0] <= b[2] + STROKE_EPSILON and b[0] <= a[2] + STROKE_EPSILON
            and a[1] <= b[3] + STROKE_EPSILON and b[1] <= a[3] + STROKE_EPSILON)


def arcs(center, start, sweep):
    """Emit counterclockwise arcs split at the four cardinal directions."""
    angle = phase(start)
    stop = angle + sweep
    quarter = pi / 2
    cuts = [angle]
    for i in range(floor(angle / quarter) + 1, floor(stop / quarter) + 1):
        if angle + STROKE_EPSILON < i * quarter < stop - STROKE_EPSILON:
            cuts.append(i * quarter)
    cuts.append(stop)
    radius = abs(start)
    first = center + start
    for a, b in pairwise(cuts):
        last = center + rect(radius, b)
        yield Edge(first, last, center, b - a)
        first = last


def capsule_edges(a, b, radius):
    if a == b:
        yield from arcs(a, complex(radius), tau)
        return
    normal = 1j * (b - a) * (radius / abs(b - a))
    yield Edge(a - normal, b - normal)
    yield from arcs(b, -normal, pi)
    yield Edge(b + normal, a + normal)
    yield from arcs(a, normal, pi)


def edge_intersections(a, b, radius):
    """Return candidate intersections of the supporting lines and circles."""
    if a.center is None and b.center is None:
        u, v = a.end - a.start, b.end - b.start
        delta = b.start - a.start
        determinant = cross(u, v)
        if abs(determinant) > STROKE_EPSILON * abs(u) * abs(v):
            return (a.start + u * (cross(delta, v) / determinant),)
        if abs(cross(delta, u)) <= STROKE_EPSILON * abs(u):
            return a.start, a.end, b.start, b.end
        return ()

    if a.center is None or b.center is None:
        line, circle = (a, b) if a.center is None else (b, a)
        direction = line.end - line.start
        unit = direction / abs(direction)
        nearest = line.start + unit * dot(circle.center - line.start, unit)
        distance = abs(circle.center - nearest)
        if distance > radius + STROKE_EPSILON:
            return ()
        if abs(distance - radius) <= STROKE_EPSILON:
            return (nearest,)
        offset = unit * sqrt((radius - distance) * (radius + distance))
        return nearest - offset, nearest + offset

    delta = b.center - a.center
    distance = abs(delta)
    if distance <= STROKE_EPSILON:
        return a.start, a.end, b.start, b.end
    if distance > 2 * radius + STROKE_EPSILON:
        return ()
    middle = (a.center + b.center) / 2
    if abs(distance - 2 * radius) <= STROKE_EPSILON:
        return (middle,)
    offset = 1j * delta / distance * sqrt((radius - distance / 2) * (radius + distance / 2))
    return middle - offset, middle + offset


def covered(point, outside, a, b, radius):
    """Check whether another capsule covers the exterior side of a boundary."""
    direction = b - a
    nearest = a
    if direction:
        t = dot(point - a, direction) / abs(direction)**2
        nearest += min(max(t, 0), 1) * direction
    radial = point - nearest
    distance = abs(radial)
    return (distance < radius - STROKE_EPSILON
            or (abs(distance - radius) <= STROKE_EPSILON and dot(radial, outside) < 0))


def boundary_edges(segments, radius):
    capsules = [(a, b, bounds(a, b, radius)) for a, b in segments]
    edges = [(edge, owner, edge.bounds())
             for owner, (a, b, _) in enumerate(capsules)
             for edge in capsule_edges(a, b, radius)]
    cuts = [[0.0, 1.0] for _ in edges]
    for i, (a, owner, box) in enumerate(edges):
        for j in range(i + 1, len(edges)):
            b, other, other_box = edges[j]
            if owner == other or not overlaps(box, other_box):
                continue
            for point in edge_intersections(a, b, radius):
                ta, tb = a.parameter(point), b.parameter(point)
                if ta is not None and tb is not None:
                    cuts[i].append(ta)
                    cuts[j].append(tb)

    for (edge, owner, box), parameters in zip(edges, cuts):
        neighbors = [(a, b) for i, (a, b, other_box) in enumerate(capsules)
                     if i != owner and overlaps(box, other_box)]
        for a, b in pairwise(sorted(set(parameters))):
            start, end = edge.point(a), edge.point(b)
            if abs(end - start) <= STROKE_EPSILON:
                continue
            mid = edge.point((a + b) / 2)
            outside = -1j * edge.tangent(mid)
            if not any(covered(mid, outside, x, y, radius) for x, y in neighbors):
                yield Edge(start, end, edge.center, edge.sweep * (b - a))


def trace_contours(edges):
    """Join the boundary pieces at a shared vertex, keeping ink to the left."""
    vertices = []
    buckets = defaultdict(list)

    def vertex(point):
        x, y = floor(point.real / STROKE_EPSILON), floor(point.imag / STROKE_EPSILON)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for index in buckets[x + dx, y + dy]:
                    if abs(point - vertices[index]) <= STROKE_EPSILON:
                        return index
        index = len(vertices)
        vertices.append(point)
        buckets[x, y].append(index)
        return index

    outgoing = defaultdict(dict)
    for edge in edges:
        start, end = vertex(edge.start), vertex(edge.end)
        if start != end:
            # Coincident arcs have the same endpoints and source center.
            outgoing[start][end, edge.center] = edge

    while outgoing:
        start = current = next(iter(outgoing))
        path = []
        incoming = None
        while True:
            choices = outgoing.get(current)
            if not choices:
                raise ValueError(f"capsule union has an open boundary at {vertices[current]}")

            def turn(edge):
                tangent = edge.tangent(vertices[current])
                angle = phase(tangent.conjugate() * -incoming) % tau
                # A zero turn would double back at a point contact.
                return tau if angle < STROKE_EPSILON else angle

            key = (min(choices, key=lambda key: turn(choices[key]))
                   if incoming is not None and len(choices) > 1 else next(iter(choices)))
            edge = choices.pop(key)
            if not choices:
                del outgoing[current]
            end = key[0]
            path.append(Edge(vertices[current], vertices[end], edge.center, edge.sweep))
            if end == start:
                break
            current = end
            incoming = edge.tangent(vertices[end])
        yield path


def merge_stroke_edges(path):
    """Remove subdivisions on the same line or arc, retaining arc extrema."""
    merged = []
    for edge in path:
        if merged:
            prev = merged[-1]
            if prev.center is None and edge.center is None:
                u, v = prev.end - prev.start, edge.end - edge.start
                if dot(u, v) > 0 and abs(cross(u, v)) <= STROKE_EPSILON * abs(u):
                    merged[-1] = Edge(prev.start, edge.end)
                    continue
            elif prev.center == edge.center:
                radial = edge.start - edge.center
                sweep = prev.sweep + edge.sweep
                if (sweep <= pi / 2 + STROKE_EPSILON
                        and min(abs(radial.real), abs(radial.imag)) > STROKE_EPSILON):
                    merged[-1] = Edge(prev.start, edge.end, edge.center, sweep)
                    continue
        merged.append(edge)
    return merged


def collapses_on_grid(path):
    """Check whether a straight contour has no area on the TrueType grid."""
    if any(edge.center is not None for edge in path):
        return False
    points = [complex(round(edge.start.real), round(edge.start.imag)) for edge in path]
    origin = points[0]
    axis = next((point - origin for point in points if point != origin), 0j)
    return all(cross(axis, point - origin) == 0 for point in points)


def grid_point(point):
    return round(point.real), round(point.imag)


def draw_quadratic_arc(pen, edge):
    """Approximate a clockwise arc using short, tangent-matched quadratics."""
    pieces = ceil(edge.sweep / (pi / 4))
    tangent_scale = tan(edge.sweep / (2 * pieces))
    start = edge.end
    for i in range(pieces - 1, -1, -1):
        end = edge.point(i / pieces) if i else edge.start
        control = start - tangent_scale * edge.tangent(start)
        first, last = grid_point(start), grid_point(end)
        if first != last:
            handle = grid_point(control)
            # A collinear quadratic can double back after rounding. Keep
            # only the line between its endpoints in that case.
            if cross(complex(*last) - complex(*first), complex(*handle) - complex(*first)):
                pen.qCurveTo(handle, last)
            else:
                pen.lineTo(last)
        start = end


def stroke_to_pen(strokes, width, pen, *, quadratic=False):
    """Sweep a circular pen over the centerlines and write closed outlines."""
    if not isfinite(width) or width <= 0:
        raise ValueError("stroke width must be finite and positive")
    segments = {}
    for stroke in strokes:
        points = tuple(stroke)
        sides = [(a, b) for a, b in pairwise(points) if a != b]
        if points and not sides:
            sides = [(points[0], points[0])]
        for a, b in sides:
            if b < a:
                a, b = b, a
            segments[complex(*a), complex(*b)] = None

    def xy(point):
        return point.real, point.imag

    for path in trace_contours(boundary_edges(segments, width / 2)):
        path = merge_stroke_edges(path)
        if quadratic and collapses_on_grid(path):
            continue
        # FontForge's outer outlines run clockwise. Reverse each contour,
        # including counters, to retain the relative winding.
        coordinates = grid_point if quadratic else xy
        pen.moveTo(coordinates(path[-1].end))
        for edge in reversed(path):
            if edge.center is None:
                if not quadratic or coordinates(edge.start) != coordinates(edge.end):
                    pen.lineTo(coordinates(edge.start))
            elif quadratic:
                draw_quadratic_arc(pen, edge)
            else:
                factor = 4 / 3 * tan(edge.sweep / 4)
                control1 = edge.end - factor * edge.tangent(edge.end)
                control2 = edge.start + factor * edge.tangent(edge.start)
                pen.curveTo(xy(control1), xy(control2), xy(edge.start))
        pen.closePath()


def load_glyphs(config, features):
    """Load the glyphs used by the font and assign their Unicode code points."""

    glyphs = {}
    for path in sorted(GLYPH_DIR.glob("*.ini")):
        source = ConfigParser(interpolation=None)
        source.optionxform = str
        with path.open(encoding="utf-8") as fp:
            source.read_file(fp)
        for section in source.sections():
            for glyph_id, definition in source[section].items():
                if glyph_id in glyphs:
                    raise ValueError(f"{path}: duplicate glyph {glyph_id}")
                glyphs[glyph_id] = definition

    used = set()
    for section in ("glyphs", "contributed-glyphs"):
        if section in config:
            duplicates = used.intersection(config[section])
            if duplicates:
                raise ValueError(f"Duplicate font glyphs: {', '.join(sorted(duplicates))}")
            used.update(config[section])
            glyphs.update(config[section])

    dotless_i = config.get("accents", "dotless-i", fallback=None)
    if dotless_i is not None:
        if dotless_i not in glyphs:
            raise ValueError(f"[accents] dotless-i: undefined glyph {dotless_i}")
        used.add(dotless_i)

    for lookup in features.values():
        for key, value in lookup.items():
            if key not in ("name", "type"):
                used.update(feature_alternates(lookup, value))
    if "math" in config:
        for variants in config["math-variants"].values():
            used.update(variant.strip() for variant in variants.split(","))

    codepoints = defaultdict(list)
    mapped = {}
    for character, glyph_id in config["charmap"].items():
        if glyph_id not in glyphs:
            raise ValueError(f"{character}: undefined glyph {glyph_id}")
        used.add(glyph_id)
        try:
            codepoint = ord(unicodedata.lookup(character))
        except KeyError as exc:
            raise ValueError(f"[charmap] {character}: unknown Unicode name") from exc
        except TypeError as exc:
            raise ValueError(f"{character}: Unicode name must identify one code point") from exc
        previous = mapped.setdefault(codepoint, glyph_id)
        if previous != glyph_id:
            raise ValueError(
                f"[charmap] U+{codepoint:04X}: assigned to both {previous} and {glyph_id}"
            )
        if codepoint not in codepoints[glyph_id]:
            codepoints[glyph_id].append(codepoint)

    loaded = {}
    anchors = {}
    for glyph_id, data in glyphs.items():
        if glyph_id in used:
            bounds, strokes, points = parse_glyph(glyph_id, data)
            loaded[glyph_id] = (codepoints[glyph_id], bounds, strokes)
            if points:
                anchors[glyph_id] = points
    authored = set(anchors)
    compositions = add_latin1_accents(loaded, mapped, anchors, dotless_i)
    return loaded, compositions, anchors, authored


def is_coordinate_pair(value):
    return (
        isinstance(value, (tuple, list))
        and len(value) == 2
        and all(
            type(coordinate) in (int, float) and isfinite(coordinate)
            for coordinate in value
        )
    )


def feature_alternates(lookup, value):
    """Return the glyph IDs in one substitution rule."""
    if lookup["type"] == "gsub_alternate":
        return tuple(glyph.strip() for glyph in value.split(","))
    return (value,)


def load_font_config(paths):
    config = ConfigParser(interpolation=None)
    config.optionxform = str
    for path in paths:
        with open(path, encoding="utf-8") as fp:
            config.read_file(fp)
    return config


def font_features(config):
    return {
        section.removeprefix("feature."): config[section]
        for section in config if section.startswith("feature.")
    }


def glyph_maps(config, glyphs, compositions):
    charmap = dict(config["charmap"])
    for codepoint, (name, _, _) in compositions.items():
        charmap.setdefault(unicodedata.name(chr(codepoint)), name)
    encoded = {
        codepoint: glyph_id
        for glyph_id, (codepoints, _, _) in glyphs.items()
        for codepoint in codepoints
    }
    return charmap, encoded


def glyph_substitutions(features, charmap, glyphs):
    substitutions = {}
    for feature, lookup in features.items():
        for character, value in lookup.items():
            if character in ("name", "type"):
                continue
            if character not in charmap:
                raise ValueError(f"[feature.{feature}] {character}: undefined base character")
            alternates = feature_alternates(lookup, value)
            if feature == "ssty" and lookup["type"] == "gsub_alternate" and len(alternates) == 1:
                alternates *= 2
            for alternate in alternates:
                if alternate not in glyphs:
                    raise ValueError(f"[feature.{feature}] {character}: undefined glyph {alternate}")
            base = charmap[character]
            previous = substitutions.setdefault((feature, base), alternates)
            if previous != alternates:
                raise ValueError(f"[feature.{feature}] {base}: conflicting alternates {previous} and {alternates}")
    return substitutions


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


def parse_glyph(name, data):
    """Read the bounds and flagged strokes from a glyph definition."""

    try:
        bounds, lines, anchors = split_glyph_definition(data)
    except (SyntaxError, ValueError) as exc:
        raise ValueError(f"{name}: {exc}") from exc
    try:
        if not is_coordinate_pair(bounds) or bounds[0] > bounds[1]:
            raise ValueError
    except (IndexError, OverflowError, SyntaxError, ValueError) as exc:
        raise ValueError(
            f"{name}: expected two finite bounds in left-to-right order"
        ) from exc

    strokes = []
    for index, line in enumerate(lines, start=1):
        try:
            stroke = literal_eval(line)
            if not isinstance(stroke, (tuple, list)):
                raise ValueError
            if len(stroke) < 2 or not all(map(is_coordinate_pair, stroke)):
                raise ValueError
        except (OverflowError, SyntaxError, ValueError) as exc:
            raise ValueError(
                f"{name}: stroke {index} must contain at least two finite (x, y) points"
            ) from exc
        strokes.append(stroke)
    return bounds, strokes, anchors


def is_below_mark(codepoint):
    # Unicode combining classes Attached_Below and Below.
    return unicodedata.combining(chr(codepoint)) in (202, 220)


def add_latin1_accents(glyphs, mapped, anchors, dotless_i):
    """Compose Latin-1 glyphs by aligning the two source anchors."""

    compositions = {}
    for codepoint in range(0xC0, 0x100):
        decomposition = unicodedata.normalize("NFD", chr(codepoint))
        if len(decomposition) != 2:
            continue
        letter, mark = map(ord, decomposition)
        base, accent = mapped.get(letter), mapped.get(mark)
        if base is None or accent is None:
            continue

        below = is_below_mark(mark)
        body = dotless_i if letter == ord("i") and not below and dotless_i else base
        if body not in anchors or accent not in anchors:
            continue
        if codepoint not in mapped:
            body_above, body_below = anchors[body]
            accent_above, accent_below = anchors[accent]
            origin = body_below if below else body_above
            attach = accent_above if below else accent_below
            dx, dy = origin[0] - attach[0], origin[1] - attach[1]

            _, bounds, _ = glyphs[base]
            _, _, body_strokes = glyphs[body]
            _, _, accent_strokes = glyphs[accent]
            translated = [tuple((x + dx, y + dy) for x, y in stroke) for stroke in accent_strokes]
            name = f"uni{codepoint:04X}"
            glyphs[name] = ([codepoint], bounds, body_strokes + translated)
            anchors[name] = (
                body_above if below else (accent_above[0] + dx, accent_above[1] + dy),
                (accent_below[0] + dx, accent_below[1] + dy) if below else body_below,
            )
            mapped[codepoint] = name

        compositions[codepoint] = (mapped[codepoint], base, accent)

    return compositions


def combining_mark_anchors(glyphs, anchors):
    """Assign the two authored raster points to their OpenType anchor classes."""

    result = {}
    for name, (above, below) in anchors.items():
        codepoints, _, _ = glyphs[name]
        mark = next((cp for cp in codepoints if unicodedata.combining(chr(cp))), None)
        if mark is None:
            result[name] = [
                ("accent-above", "base", *above),
                ("accent-below", "base", *below),
            ]
        else:
            side = "below" if is_below_mark(mark) else "above"
            attach, stack = (above, below) if side == "below" else (below, above)
            result[name] = [
                (f"accent-{side}", "mark", *attach),
                (f"stack-{side}", "mark", *attach),
                (f"stack-{side}", "basemark", *stack),
            ]
    return result


def clearance_edge(start, end, radius):
    """Return the right edge of a segment's radius-expanded slice at y=0."""

    if start.imag > end.imag:
        start, end = end, start
    low, high = max(-radius, start.imag), min(radius, end.imag)
    if low > high:
        return float("-inf")
    if start.imag == end.imag:
        return max(start.real, end.real) + sqrt(max(0, radius**2 - low**2))

    slope = (end.real - start.real) / (end.imag - start.imag)
    # Maximize x(y) plus the disk's horizontal reach at that height.
    y = min(high, max(low, radius * slope / sqrt(1 + slope**2)))
    return start.real + slope * (y - start.imag) + sqrt(max(0, radius**2 - y**2))


def path_pair_kern(left, right, advance, clearance):
    """Find the smallest whole-unit advance increase that separates two paths."""

    forbidden = []
    for a, b, lbox in left:
        for c, d, rbox in right:
            if (lbox[2] + clearance <= rbox[0] + advance
                    or lbox[3] + clearance <= rbox[1]
                    or rbox[3] + clearance <= lbox[1]):
                continue
            # Differences of points on the two segments fill a parallelogram.
            # Expanding it by the clearance disk gives the forbidden offsets.
            vertices = (a - c - advance, a - d - advance,
                        b - d - advance, b - c - advance)
            edges = tuple(pairwise((*vertices, vertices[0])))
            end = max(clearance_edge(p, q, clearance) for p, q in edges)
            if end > STROKE_EPSILON:
                start = -max(clearance_edge(-p, -q, clearance) for p, q in edges)
                forbidden.append((start, end))

    kern = 0
    for start, end in sorted(forbidden):
        if start >= kern - STROKE_EPSILON:
            break
        kern = max(kern, ceil(end - STROKE_EPSILON))
    return kern


def set_letter_clearance(font, charmap, glyphs, unit, baseline, clearance):
    """Add spacing where source paths approach within the configured clearance."""

    letters = tuple(dict.fromkeys(
        glyph for character, glyph in charmap.items()
        if character.startswith(("LATIN ", "GREEK ", "CYRILLIC "))
        and unicodedata.lookup(character).isalpha()
    ))
    subtable = "letter-clearance-pairs"
    scripts = tuple((tag, ("dflt",)) for tag in ("DFLT", "latn", "grek", "cyrl"))
    paths = {}
    for name in letters:
        _, (left, _), strokes = glyphs[name]
        segments = [
            (a, b, bounds(a, b))
            for stroke in strokes
            for a, b in pairwise(complex(*point) for point in get_points(stroke, unit, left, baseline))
        ]
        if segments:
            paths[name] = (segments, min(box[0] for _, _, box in segments),
                           max(box[2] for _, _, box in segments))

    font.addLookup("letter-clearance", "gpos_pair", 0, (("kern", scripts),))
    font.addLookupSubtable("letter-clearance", subtable)
    for name, (left, _, right_edge) in paths.items():
        advance = font[name].width
        for other, (right, left_edge, _) in paths.items():
            if right_edge + clearance > left_edge + advance:
                kern = path_pair_kern(left, right, advance, clearance)
                if kern:
                    font[name].addPosSub(subtable, other, kern)


def set_math(font, config, unit, baseline, stroke_width):
    """Set math metrics in font units and register the available sizes."""

    math = font.math
    math.AxisHeight = round(baseline * unit)
    display_height = config["math"].getfloat("display-operator-min-height")
    math.DisplayOperatorMinHeight = round(display_height * unit + stroke_width)
    math.ScriptPercentScaleDown = config["math"].getint(
        "script-percent-scale-down", fallback=math.ScriptPercentScaleDown
    )
    math.ScriptScriptPercentScaleDown = config["math"].getint(
        "scriptscript-percent-scale-down", fallback=math.ScriptScriptPercentScaleDown
    )
    script_scale = math.ScriptPercentScaleDown / 100
    script_baseline = baseline * script_scale
    script_stroke = stroke_width * script_scale
    if config.has_option("math", "index-baseline"):
        script_baseline = config["math"].getfloat("index-baseline")
        script_stroke = stroke_width
    # A gap from two centerlines loses one pen radius at each facing edge.
    index_edge_growth = (stroke_width + script_stroke) / 2
    math.UpperLimitGapMin = math.LowerLimitGapMin = round(max(0, 3 * unit - index_edge_growth))
    math.FractionRuleThickness = math.RadicalRuleThickness = round(stroke_width)
    for option, field, edge_growth in (
        ("radical-vertical-gap", "RadicalVerticalGap", stroke_width),
        ("radical-vertical-gap", "RadicalDisplayStyleVerticalGap", stroke_width),
        ("fraction-display-numerator-gap-min", "FractionNumeratorDisplayStyleGapMin", stroke_width),
        ("fraction-display-denominator-gap-min", "FractionDenominatorDisplayStyleGapMin", stroke_width),
        ("fraction-numerator-gap-min", "FractionNumeratorGapMin", index_edge_growth),
        ("fraction-denominator-gap-min", "FractionDenominatorGapMin", index_edge_growth),
    ):
        if config.has_option("math", option):
            gap = config["math"].getfloat(option) * unit
            setattr(math, field, round(max(0, gap - edge_growth)))
    if config.has_option("math", "superscript-center-offset"):
        offset = config["math"].getfloat("superscript-center-offset")
        # Convert a center-to-center rise into a baseline-to-baseline rise.
        shift = (offset + baseline - script_baseline) * unit
        math.SuperscriptShiftUp = math.SuperscriptShiftUpCramped = round(shift)
        # Allow the ink to extend by half a stroke below the script baseline.
        math.SuperscriptBottomMin = round(shift - script_stroke / 2)
    if config.has_option("math", "superscript-bottom-min"):
        # MATH measures the bottom of the script ink above the base baseline.
        bottom = config["math"].getfloat("superscript-bottom-min")
        math.SuperscriptBottomMin = round(bottom * unit)
    if config.has_option("math", "superscript-baseline-drop-max"):
        drop = config["math"].getfloat("superscript-baseline-drop-max")
        # OpenType measures the drop from the ink at the top of the base.
        math.SuperscriptBaselineDropMax = round(drop * unit + stroke_width / 2)
    if config.has_option("math", "subscript-center-offset"):
        offset = config["math"].getfloat("subscript-center-offset")
        math.SubscriptShiftDown = round((offset + script_baseline - baseline) * unit)
    if config.has_option("math", "space-after-script"):
        math.SpaceAfterScript = round(config["math"].getfloat("space-after-script") * unit)
    if config.has_option("math", "space-before-superscript"):
        kern = round(config["math"].getfloat("space-before-superscript") * unit)
        for character, name in config["charmap"].items():
            italic = (
                character.startswith("MATHEMATICAL ITALIC ") or character == "PLANCK CONSTANT"
            ) and "-italic-" in name
            upright = (
                character.startswith(("LATIN ", "GREEK ")) and " LETTER " in character
            ) and "-italic-" not in name
            if upright or italic:
                font[name].mathKern.topRight = ((kern, 0),)
    if config.has_option("math", "fraction-display-center-offset"):
        offset = config["math"].getfloat("fraction-display-center-offset")
        # The glyph center and the fraction bar are both on the math axis.
        shift = round(offset * unit)
        math.FractionNumeratorDisplayStyleShiftUp = shift
        math.FractionDenominatorDisplayStyleShiftDown = shift
    if config.has_option("math", "fraction-inline-center-offset"):
        offset = config["math"].getfloat("fraction-inline-center-offset")
        math.FractionNumeratorShiftUp = round((offset + baseline - script_baseline) * unit)
        math.FractionDenominatorShiftDown = round((offset + script_baseline - baseline) * unit)
    if config.has_option("math", "limit-center-offset"):
        offset = config["math"].getfloat("limit-center-offset")
        # MATH measures limit baselines from the operator ink, so calibrate
        # the two minimums to the font's normal-size integral.
        _, bottom, _, top = font[config["charmap"]["INTEGRAL"]].boundingBox()
        upper = (baseline + offset - script_baseline) * unit
        lower = (baseline - offset - script_baseline) * unit
        math.UpperLimitBaselineRiseMin = max(0, ceil(upper - top))
        math.LowerLimitBaselineDropMin = max(0, ceil(bottom - lower))
    if config.has_option("math", "leading"):
        math.MathLeading = round(config["math"].getfloat("leading") * unit)
    if config["math"].getboolean("register-math-script", fallback=False):
        # unicode-math checks the layout script list as well as the MATH table.
        # Register the script with a neutral positioning record on the plus sign.
        font.addLookup("math-script", "gpos_single", 0, (("kern", (("math", ("dflt",)),)),))
        font.addLookupSubtable("math-script", "math-script-marker")
        font[config["charmap"]["PLUS SIGN"]].addPosSub("math-script-marker", 0, 0, 0, 0)
    glyph_variants = {}
    for character, variants in config["math-variants"].items():
        if character not in config["charmap"]:
            raise ValueError(f"{character}: math variants require an encoded base glyph")
        name = config["charmap"][character]
        sizes = [name, *(variant.strip() for variant in variants.split(","))]
        for size in sizes:
            if size not in font:
                raise ValueError(f"{character}: undefined math glyph {size!r}")
        previous = glyph_variants.setdefault(name, sizes)
        if previous != sizes:
            raise ValueError(f"{name}: conflicting math variants for shared glyph")

    for name, sizes in glyph_variants.items():
        font[name].verticalVariants = " ".join(sizes)


def git_version():
    root = Path(__file__).resolve().parents[1]
    if not (root / ".git").exists():
        return "0.0"
    try:
        result = subprocess.run(
            ["git", "describe", "--tags", "--long", "--always", "--dirty",
             "--match", "v[0-9]*.[0-9]*", "--match", "[0-9]*.[0-9]*",
             "--exclude", "*.*.*", "--exclude", "*[!v0-9.]*"],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except FileNotFoundError:
        return "0.0"
    description = result.stdout.strip()
    if not description:
        return "0.0"

    dirty = description.endswith("-dirty")
    description = description.removesuffix("-dirty")
    match = re.fullmatch(r"v?(\d+)\.(\d+)-(\d+)-(g[0-9a-f]+)", description)
    if match:
        major, minor, distance, node = match.groups()
        if distance == "0" and not dirty:
            return f"{major}.{minor}"
    else:
        major, minor = "0", "0"
        node = f"g{description}"
        distance = subprocess.check_output(
            ["git", "rev-list", "--count", "HEAD"], cwd=root, text=True
        ).strip()

    local = f"{node}.d{date.today():%Y%m%d}" if dirty else node
    return f"{major}.{int(minor) + 1}.dev{distance}+{local}"


def main(args):
    import fontforge

    config = load_font_config(args.config)

    # font metadata
    meta = config["meta"]

    # the font family to generate
    family = meta["family"]
    style = meta["style"]
    italic_angle = meta.getfloat("italic-angle", fallback=0.0)
    version = args.version if args.version is not None else git_version()
    designer = meta["designer"]
    license_file = meta["license-file"]
    vendor_url = meta["vendor-url"]

    # read license text from file
    with open(license_file) as fp:
        license_text = fp.read()

    # font metrics for drawing
    metrics = config["metrics"]
    em = metrics.getint("em")
    unit = EM / em
    baseline = metrics.getfloat("baseline")
    capheight = metrics.getfloat("cap-height")
    ascent = round((baseline - metrics.getfloat("ascent")) * unit)
    descent = round((baseline - metrics.getfloat("descent")) * unit)

    # font weights to generate
    weights = config["weights"]
    if args.weight:
        widths = {weight: weights.getfloat(weight) for weight in args.weight}
    else:
        widths = {weight: weights.getfloat(weight) for weight in weights}

    # feature definitions
    features = font_features(config)

    glyphs, compositions, anchors, _ = load_glyphs(config, features)
    if not glyphs:
        raise ValueError(f"{', '.join(args.config)}: font specification has no glyphs")

    charmap, encoded_glyphs = glyph_maps(config, glyphs, compositions)
    ligatures = []
    for codepoint in range(0xFB00, 0xFB05):
        if codepoint in encoded_glyphs:
            letters = unicodedata.normalize("NFKD", chr(codepoint))
            if all(ord(letter) in encoded_glyphs for letter in letters):
                components = tuple(encoded_glyphs[ord(letter)] for letter in letters)
                ligatures.append((encoded_glyphs[codepoint], components))
    ligatures.sort(key=lambda rule: len(rule[1]), reverse=True)

    substitutions = glyph_substitutions(features, charmap, glyphs)

    index_glyphs = set()
    index_baseline = baseline
    index_scale = 1.0
    if config.has_option("math", "index-baseline"):
        index_baseline = config["math"].getfloat("index-baseline")
        script_percent = config["math"].getint("script-percent-scale-down", fallback=100)
        if script_percent <= 0:
            raise ValueError("script-percent-scale-down must be positive with index-baseline")
        index_scale = 100 / script_percent
        index_glyphs = {
            alternate
            for (feature, _), alternates in substitutions.items()
            if feature == "ssty"
            for alternate in alternates
        }

    bold_increment = config.getfloat("math", "bold-weight-increment", fallback=0)
    if not (0 <= bold_increment < float("inf")):
        raise ValueError("[math] bold-weight-increment must be finite and nonnegative")
    bold_bases = {}
    if bold_increment:
        for codepoint in range(0x1D400, 0x1D800):
            if codepoint in encoded_glyphs:
                continue
            character = chr(codepoint)
            name = unicodedata.name(character, "")
            if name.startswith("MATHEMATICAL BOLD ITALIC "):
                base_name = name.replace("BOLD ", "", 1)
                if base_name == "MATHEMATICAL ITALIC SMALL H":
                    base_name = "PLANCK CONSTANT"
                base = charmap.get(base_name)
            elif name.startswith("MATHEMATICAL BOLD ") and (
                name.startswith(("MATHEMATICAL BOLD CAPITAL ", "MATHEMATICAL BOLD SMALL ",
                                 "MATHEMATICAL BOLD DIGIT "))
                or name.endswith((" SYMBOL", " NABLA", " PARTIAL DIFFERENTIAL"))
            ):
                # The direct Unicode decomposition preserves Greek variants.
                _, base_hex = unicodedata.decomposition(character).split()
                base = encoded_glyphs.get(int(base_hex, 16))
            else:
                continue
            if base is None:
                continue
            bold = f"u{codepoint:X}"
            _, bounds, strokes = glyphs[base]
            glyphs[bold] = ([codepoint], bounds, strokes)
            bold_bases[bold] = base
            if ("ssty", base) in substitutions:
                alternates = []
                for source in substitutions["ssty", base]:
                    alternate = f"{source}.math-bold"
                    _, bounds, strokes = glyphs[source]
                    glyphs[alternate] = ([], bounds, strokes)
                    bold_bases[alternate] = source
                    if source in index_glyphs:
                        index_glyphs.add(alternate)
                    alternates.append(alternate)
                substitutions["ssty", bold] = tuple(alternates)

    mark_anchors = combining_mark_anchors(glyphs, anchors)
    mark_classes = sorted({
        anchor_class for points in mark_anchors.values()
        for anchor_class, anchor_type, _, _ in points if anchor_type == "mark"
    })

    print("---")
    print(family)
    print("glyphs", len(glyphs))
    print("features", len(features))

    # generate font for each weight
    for weight, width in widths.items():
        stroke_width = width * unit

        # name of font (weight and style)
        if weight == "Regular":
            subfamily = style
        elif style == "Regular":
            subfamily = weight
        else:
            subfamily = weight + " " + style

        # generate the associated postscript name
        # this will also be the output file name
        psname = "".join(family.split()) + "-" + "".join(subfamily.split())

        # full name of the font
        fullname = family + " " + subfamily

        print("---")
        print(fullname)

        # create the new font and set metadata
        font = fontforge.font()
        quadratic = args.format.lower() == "ttf"
        font.is_quadratic = quadratic
        font.encoding = "UnicodeFull"
        font.em = EM
        font.weight = weight
        if weight in WEIGHT_CLASSES:
            font.os2_weight = WEIGHT_CLASSES[weight]

        # set up names
        font.familyname = family
        font.fontname = psname
        font.fullname = fullname
        font.version = version
        font.appendSFNTName("English (US)", "Version", f"Version {version}")
        if style == "Italic":
            font.italicangle = italic_angle
            font.appendSFNTName("English (US)", 2, subfamily)
            font.macstyle = 0x02 | (0x01 if weight == "Bold" else 0)
            font.os2_stylemap = 0x01 | (0x20 if weight == "Bold" else 0)
        font.appendSFNTName("English (US)", "Designer", designer)
        font.appendSFNTName("English (US)", "License", license_text)
        font.appendSFNTName("English (US)", "Vendor URL", vendor_url)

        # Set the signed line metrics from the source grid.
        font.hhea_ascent_add = font.hhea_descent_add = False
        font.os2_typoascent_add = font.os2_typodescent_add = False
        font.hhea_ascent = font.os2_typoascent = ascent
        font.hhea_descent = font.os2_typodescent = descent
        if "text-line-pitch" in metrics:
            pitch = round(metrics.getfloat("text-line-pitch") * unit)
            font.hhea_linegap = font.os2_typolinegap = pitch - (ascent - descent)

        # add feature lookup tables
        scripts = (("DFLT", ("dflt",)),)
        if "math" in config:
            scripts += (("math", ("dflt",)),)
        latin_scripts = scripts + (("latn", ("dflt",)),)
        if compositions:
            font.addLookup("accent-composition", "gsub_ligature", 0,
                           (("ccmp", latin_scripts),))
            font.addLookupSubtable("accent-composition", "accent-composition-rules")
        for feature, lookup in features.items():
            font.addLookup(
                feature,
                lookup["type"],
                0,
                ((feature, scripts),),
            )
            # add subtable with given name
            font.addLookupSubtable(feature, lookup["name"])
        if ligatures:
            font.addLookup(
                "standard-ligatures",
                "gsub_ligature",
                0,
                (("liga", latin_scripts),),
            )
            font.addLookupSubtable("standard-ligatures", "standard-ligature-rules")
        mark_scripts = latin_scripts + (("grek", ("dflt",)), ("cyrl", ("dflt",)))
        for feature, lookup_type, prefix, after in (
            ("mark", "gpos_mark2base", "accent-", ()),
            ("mkmk", "gpos_mark2mark", "stack-", ("mark-attachment",)),
        ):
            classes = [name for name in mark_classes if name.startswith(prefix)]
            if not classes:
                continue
            lookup_name = f"{feature}-attachment"
            subtable = f"{lookup_name}-rules"
            font.addLookup(lookup_name, lookup_type, 0, ((feature, mark_scripts),), *after)
            font.addLookupSubtable(lookup_name, subtable)
            for anchor_class in classes:
                font.addAnchorClass(subtable, anchor_class)

        # add glyphs
        win_ascent = max(0, ascent)
        win_descent = max(0, -descent)
        for glyphname, (codepoints, (left, right), strokes) in glyphs.items():
            if args.verbose:
                print(f"Adding glyph {glyphname}", file=sys.stderr, flush=True)
            glyph = font.createChar(codepoints[0] if codepoints else -1, glyphname)
            if len(codepoints) > 1:
                glyph.altuni = tuple((codepoint, -1, 0) for codepoint in codepoints[1:])
            glyph_baseline, glyph_scale = baseline, 1.0
            if glyphname in index_glyphs:
                glyph_baseline, glyph_scale = index_baseline, index_scale
            glyph_unit = unit * glyph_scale
            glyph_stroke = stroke_width + (bold_increment * unit if glyphname in bold_bases else 0)
            pen = glyph.glyphPen()
            centerlines = (
                get_points(stroke, glyph_unit, left, glyph_baseline)
                for stroke in strokes
            )
            try:
                stroke_to_pen(
                    centerlines, glyph_stroke * glyph_scale, pen,
                    quadratic=quadratic,
                )
            except ValueError as exc:
                raise ValueError(f"{fullname}, glyph {glyphname}: {exc}") from exc
            del pen
            glyph.width = round((right - left) * glyph_unit)
            for anchor_class, anchor_type, x, y in mark_anchors.get(glyphname, ()):
                if anchor_class in mark_classes:
                    glyph.addAnchorPoint(
                        anchor_class, anchor_type,
                        round((x - left) * glyph_unit), round((glyph_baseline - y) * glyph_unit),
                    )
            _, ymin, _, ymax = glyph.boundingBox()
            win_ascent = max(win_ascent, ceil(ymax))
            win_descent = max(win_descent, ceil(-ymin))
            del glyph

        # Windows clipping metrics use unsigned distances from the baseline.
        font.os2_winascent_add = font.os2_windescent_add = False
        font.os2_winascent = win_ascent
        font.os2_windescent = win_descent

        # Set up substitutions once every glyph has been drawn.
        for accented, base, mark in compositions.values():
            font[accented].addPosSub("accent-composition-rules", (base, mark))
        for (feature, base), alternates in substitutions.items():
            lookup = features[feature]
            replacement = alternates if lookup["type"] == "gsub_alternate" else alternates[0]
            font[base].addPosSub(lookup["name"], replacement)
        for ligature, components in ligatures:
            font[ligature].addPosSub("standard-ligature-rules", components)

        if config.has_option("kerning", "minimum-letter-clearance"):
            clearance = config["kerning"].getfloat("minimum-letter-clearance")
            set_letter_clearance(font, charmap, glyphs, unit, baseline, clearance * unit)

        if "math" in config:
            set_math(font, config, unit, baseline, stroke_width)
            for bold, base in bold_bases.items():
                kern = font[base].mathKern.topRight
                if kern:
                    font[bold].mathKern.topRight = kern

        # print some diagnostics
        print("nominal cap height", capheight * unit)
        print("half stroke width", stroke_width / 2)
        print("actual cap height", font.capHeight)

        # get the output filename of the font
        if args.prefix:
            basename = os.path.join(args.prefix, psname)
        else:
            basename = psname

        # write font file
        font.generate(basename + "." + args.format)


if __name__ == "__main__":
    # construct the command line parser
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "config",
        nargs="+",
        help="INI files with font specifications, merged in order",
    )
    parser.add_argument(
        "-P",
        "--prefix",
        help="directory prefix for font files",
    )
    parser.add_argument(
        "-f",
        "--format",
        default="ttf",
        help="generate font files in this format",
    )
    parser.add_argument(
        "--version",
        help="set the font version explicitly instead of reading Git tags",
    )
    parser.add_argument(
        "-w",
        "--weight",
        action="append",
        help="only generate the given weight",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="print each glyph name before adding it",
    )
    args = parser.parse_args()

    # run program
    try:
        main(args)
    except (Error, OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: error: {exc}\n")

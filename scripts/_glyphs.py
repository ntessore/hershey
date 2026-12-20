"""Read Hershey glyph definitions, build compositions, and resolve font mappings."""

import unicodedata
from ast import literal_eval, parse
from collections import defaultdict
from configparser import ConfigParser
from math import isfinite
from pathlib import Path


GLYPH_DIR = Path(__file__).resolve().parents[1] / "glyphs"


def is_coordinate_pair(value):
    return (
        isinstance(value, (tuple, list))
        and len(value) == 2
        and all(
            type(coordinate) in (int, float) and isfinite(coordinate)
            for coordinate in value
        )
    )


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


def parse_glyph_source(definition):
    """Read glyph strokes with their flags and source tokens."""
    bounds, lines, anchors = split_glyph_definition(definition)
    if not is_coordinate_pair(bounds) or bounds[0] > bounds[1]:
        raise ValueError("expected two finite bounds in left-to-right order")

    strokes = []
    for index, line in enumerate(lines, 1):
        expression = parse(line.lstrip(" \t"), mode="eval").body
        stroke = literal_eval(expression)
        flags = ""
        first_point = 0
        if isinstance(stroke, (list, tuple)) and stroke and isinstance(stroke[0], str):
            flags, *stroke = stroke
            first_point = 1
        if not isinstance(stroke, (list, tuple)) or not stroke or not all(
            map(is_coordinate_pair, stroke)
        ):
            raise ValueError(f"stroke {index} must contain finite (x, y) points")
        source = line.lstrip(" \t").encode()
        prefix = line[:len(line) - len(line.lstrip(" \t"))]
        parts = [prefix]
        end = 0
        for point in expression.elts[first_point:]:
            parts[-1] += source[end:point.col_offset].decode()
            end = point.end_col_offset
            parts.extend([source[point.col_offset:end].decode(), ""])
        parts[-1] += source[end:].decode()
        strokes.append({"points": stroke, "fill": "f" in flags, "source": parts})
    return {"bounds": bounds, "strokes": strokes, "anchors": anchors}


def read_drawing(definition):
    if definition is None:
        return None
    glyph = parse_glyph_source(definition)
    strokes = tuple(
        (tuple(map(tuple, stroke["points"])), stroke["fill"])
        for stroke in glyph["strokes"]
    )
    return tuple(glyph["bounds"]), strokes


def load_font_config(paths):
    config = ConfigParser(interpolation=None)
    config.optionxform = str
    for path in paths:
        with open(path, encoding="utf-8") as fp:
            config.read_file(fp)
    return config


def read_glyphs(path):
    config = load_font_config((path,))
    return {
        key: value for section in config.sections() for key, value in config[section].items()
    }


def font_features(config):
    return {
        section.removeprefix("feature."): config[section]
        for section in config if section.startswith("feature.")
    }


def feature_alternates(lookup, value):
    """Return the glyph IDs in one substitution rule."""
    if lookup["type"] == "gsub_alternate":
        return tuple(glyph.strip() for glyph in value.split(","))
    return (value,)


def load_glyphs(config, features, *, library=None):
    """Load the glyphs used by the font and assign their Unicode code points."""

    if library is None:
        glyphs = {}
        for path in sorted(GLYPH_DIR.glob("*.ini")):
            source = load_font_config((path,))
            for section in source.sections():
                for glyph_id, definition in source[section].items():
                    if glyph_id in glyphs:
                        raise ValueError(f"{path}: duplicate glyph {glyph_id}")
                    glyphs[glyph_id] = definition

    else:
        glyphs = dict(library)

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

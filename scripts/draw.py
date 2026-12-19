#!/usr/bin/env python3
"""Draw Hershey glyphs in the style of Appendix B of the 1976 report."""

import argparse
from ast import literal_eval
from configparser import ConfigParser, Error
from html import escape
from math import ceil, hypot
from pathlib import Path

from browser import parse_glyph
from glyph_data import split_glyph_definition
from makefont import (
    combining_mark_anchors,
    font_features,
    glyph_maps,
    load_font_config,
    load_glyphs,
)


def read_glyphs(path):
    config = ConfigParser(interpolation=None)
    config.optionxform = str
    with path.open(encoding="utf-8") as stream:
        config.read_file(stream)
    return {
        key: value for section in config.sections() for key, value in config[section].items()
    }


def symbol_number(key):
    return key.split("-", 1)[0]


def select_glyphs(glyphs, selectors):
    if not selectors:
        return list(glyphs.items())
    by_number = {
        int(symbol_number(key)): key for key in glyphs
        if symbol_number(key).isascii() and symbol_number(key).isdecimal()
    }
    selected = []
    for selector in selectors:
        key = by_number.get(int(selector), selector) if selector.isascii() and selector.isdecimal() else selector
        if key not in glyphs:
            raise ValueError(f"No glyph found for {selector!r}")
        selected.append((key, glyphs[key]))
    return selected


def segment(ax, ay, bx, by, width, color="black"):
    dx, dy = bx - ax, by - ay
    length = hypot(dx, dy)
    if length == 0:
        return ""
    nx, ny = -dy * width / (2 * length), dx * width / (2 * length)
    corners = ((ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny))
    points = " ".join(f"{x:g},{y:g}" for x, y in corners)
    return f'<polygon points="{points}" fill="{color}"/>'


def dot(x, y, radius, color="black"):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{radius:g}" fill="{color}"/>'


def draw_label(key, x, y):
    identifier = escape(symbol_number(key))
    return (
        f'<text x="{x + 10}" y="{y + 24}" '
        f'font-family="serif" font-weight="bold" font-size="17">{identifier}</text>'
    )


def draw_glyph(bounds, strokes, cx, cy, unit, *, color="black", bound_color="#ad5652"):
    left, right = bounds
    points = list(dict.fromkeys(tuple(point) for stroke in strokes for point in stroke))
    top = min((y for _, y in points), default=-12)
    bottom = max((y for _, y in points), default=9)
    elements = []
    for bound in (left, right):
        x = cx + bound * unit
        elements.append(
            segment(x, cy + top * unit - 5, x, cy + bottom * unit + 5, 1.8, bound_color)
        )
    for stroke in strokes:
        for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
            elements.append(
                segment(cx + ax * unit, cy + ay * unit, cx + bx * unit, cy + by * unit, 2.8, color)
            )
    for x, y in points:
        elements.append(dot(cx + x * unit, cy + y * unit, 4, color))
        elements.append(dot(cx + x * unit, cy + y * unit, 2.25, "white"))
    return elements


def draw_fills(strokes, cx, cy, unit, color):
    elements = []
    for points, fill in strokes:
        if fill:
            coords = " ".join(f"{cx + x * unit:g},{cy + y * unit:g}" for x, y in points)
            elements.append(f'<polygon points="{coords}" fill="{color}"/>')
    return elements


def draw_panel(key, bounds, strokes, cx, cy, half_width, half_height, unit):
    label = draw_label(key, cx - half_width * unit, cy - half_height * unit)
    return [label, *draw_glyph(bounds, strokes, cx, cy, unit)]


def draw_sheet(glyphs, columns, *, show_anchors=False):
    panels = []
    anchors = {}
    for key, data in glyphs:
        bounds, lines, authored = split_glyph_definition(data)
        panels.append((key, bounds, *map(literal_eval, lines)))
        if show_anchors and authored:
            anchors[key] = [(label, x, y) for label, (x, y) in zip(("Above", "Below"), authored)]
    if show_anchors:
        return draw_anchor_sheet(panels, columns, anchors, anchors)
    return draw_panels(panels, columns, draw_panel)


def draw_anchor_sheet(panels, columns, anchors, authored):
    def render_panel(key, bounds, strokes, cx, cy, half_width, half_height, unit):
        elements = draw_panel(key, bounds, strokes, cx, cy, half_width, half_height, unit)
        bottom = max((y for stroke in strokes for _, y in stroke), default=0)
        labels = {}
        for label, x, y in anchors.get(key, ()):
            labels.setdefault((x, y), []).append(label)
        color = "#AC4000" if key in authored else "#006CAC"
        source = "Explicit" if key in authored else "Composed"
        label_y = float("-inf")
        for (x, y), names in sorted(labels.items(), key=lambda item: item[0][1]):
            px, py = cx + x * unit, cy + y * unit
            label_y = max(py + (16 if y >= bottom else 5), label_y + 20)
            label = escape(f"{' / '.join(names)} ({x}, {y})")
            elements.append(f'<g><title>{source}: {label}</title>')
            elements.append(segment(px, py, px + 9, label_y - 4, 1, color))
            elements.append(dot(px, py, 6, color))
            elements.append(dot(px, py, 2.5, "white"))
            elements.append(
                f'<text x="{px + 12:g}" y="{label_y:g}" fill="{color}" '
                f'font-family="sans-serif" font-size="15">{label}</text></g>'
            )
        return elements

    points = [(x + 16, y) for labels in anchors.values() for _, x, y in labels]
    return draw_panels(panels, columns, render_panel, extra_points=points)


def draw_font_anchors(config, selectors, columns):
    features = font_features(config)
    glyphs, compositions, anchors, authored = load_glyphs(config, features)
    _, encoded = glyph_maps(config, glyphs, compositions)
    points = combining_mark_anchors(glyphs, anchors)
    base_labels = {"accent-above": "Above", "accent-below": "Below"}
    mark_classes = {
        anchor_class for entries in points.values()
        for anchor_class, role, _, _ in entries if role == "mark"
    }
    anchors = {}
    for key, glyph_points in points.items():
        anchors[key] = []
        for anchor_class, role, x, y in glyph_points:
            if anchor_class not in mark_classes:
                continue
            if role == "base":
                label = base_labels[anchor_class]
            elif role == "basemark":
                label = "Next mark"
            else:
                label = "To base" if anchor_class.startswith("accent-") else "To mark"
            anchors[key].append((label, x, y))

    selected = []
    for selector in selectors:
        if selector.upper().startswith("U+"):
            selector = encoded.get(int(selector[2:], 16), selector)
        elif len(selector) == 1 and not selector.isdecimal():
            selector = encoded.get(ord(selector), selector)
        selected.append(selector)
    drawable = glyphs if selected else {key: glyphs[key] for key in points}
    panels = [
        (key, bounds, *strokes)
        for key, (_, bounds, strokes) in select_glyphs(drawable, selected)
    ]
    return draw_anchor_sheet(panels, columns, anchors, authored)


def draw_panels(panels, columns, render_panel, *, fit_width=False, extra_points=()):
    if not panels:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="48" viewBox="0 0 200 48">'
            '<text x="16" y="30" font-family="serif" font-size="17">No glyph changes</text>'
            '</svg>\n'
        )
    half_width, half_height = 17, 23
    for x, y in extra_points:
        half_width = max(half_width, ceil(abs(x) + 4))
        half_height = max(half_height, ceil(abs(y) + 5))
    for _, bounds, *strokes in panels:
        half_width = max(half_width, ceil(max(map(abs, bounds)) + 4))
        for stroke in strokes:
            for x, y in stroke:
                half_width = max(half_width, ceil(abs(x) + 4))
                half_height = max(half_height, ceil(abs(y) + 5))

    columns = min(columns, len(panels))
    rows = (len(panels) + columns - 1) // columns
    unit, margin = 12, 18
    cell_width, cell_height = 2 * half_width * unit, 2 * half_height * unit
    width = 2 * margin + columns * cell_width
    height = 2 * margin + rows * cell_height
    viewport = ""
    if fit_width:
        viewport = (
            f' style="display:block;width:100%;height:calc(100vw * {height} / {width})"'
            ' preserveAspectRatio="xMinYMin meet"'
        )
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}"{viewport}>',
        '<rect width="100%" height="100%" fill="white"/>',
    ]
    for index in range(1, 2 * half_width * columns):
        x = margin + index * unit
        major = (index % (2 * half_width) - half_width) % 10 == 0
        color = "#dce0e4" if major else "#eef0f2"
        elements.append(segment(x, margin, x, height - margin, 1, color))
    for index in range(1, 2 * half_height * rows):
        y = margin + index * unit
        major = (index % (2 * half_height) - half_height) % 10 == 0
        color = "#dce0e4" if major else "#eef0f2"
        elements.append(segment(margin, y, width - margin, y, 1, color))

    for row in range(rows + 1):
        y = margin + row * cell_height
        for index in range(2 * half_width * columns + 1):
            x = margin + index * unit
            tick = (index % (2 * half_width) - half_width) % 10 == 0
            elements.append(segment(x, y - 5, x, y + 5, 1.6) if tick else dot(x, y, 1))
    for column in range(columns + 1):
        x = margin + column * cell_width
        for index in range(2 * half_height * rows + 1):
            if index % (2 * half_height) == 0:
                continue
            y = margin + index * unit
            tick = (index % (2 * half_height) - half_height) % 10 == 0
            elements.append(segment(x - 5, y, x + 5, y, 1.6) if tick else dot(x, y, 1))

    for index, (key, bounds, *strokes) in enumerate(panels):
        row, column = divmod(index, columns)
        cx = margin + column * cell_width + cell_width // 2
        cy = margin + row * cell_height + cell_height // 2
        elements.extend(render_panel(key, bounds, strokes, cx, cy, half_width, half_height, unit))
    return "\n".join([*elements, "</svg>", ""])


def read_drawing(definition):
    if definition is None:
        return None
    glyph = parse_glyph(definition)
    strokes = tuple(
        (tuple(map(tuple, stroke["points"])), stroke["fill"])
        for stroke in glyph["strokes"]
    )
    return tuple(glyph["bounds"]), strokes


def diff_sheet(before, after, columns, selectors, *, fit_width=False):
    comparisons = {}
    panels = []
    for key, _ in select_glyphs(before | after, selectors):
        old, new = before.get(key), after.get(key)
        if old == new:
            continue
        old, new = read_drawing(old), read_drawing(new)
        if old == new:
            continue
        comparisons[key] = old, new
        drawings = [drawing for drawing in (old, new) if drawing is not None]
        bounds = tuple(bound for edges, _ in drawings for bound in edges)
        strokes = [points for _, strokes in drawings for points, _ in strokes]
        panels.append((key, (min(bounds), max(bounds)), *strokes))

    def render_panel(key, _bounds, _strokes, cx, cy, half_width, half_height, unit):
        elements = [draw_label(key, cx - half_width * unit, cy - half_height * unit)]
        old, new = comparisons[key]
        before_color, after_color = "#AC4000", "#006CAC"
        layers = [(old, before_color, 1), (new, after_color, 1)]
        if old is not None and new is not None:
            layers.append((old, before_color, 0.5))
        for drawing, color, opacity in layers:
            if drawing is None:
                continue
            bounds, strokes = drawing
            elements.append(f'<g opacity="{opacity}">')
            elements.extend(draw_fills(strokes, cx, cy, unit, color))
            elements.extend(draw_glyph(bounds, [points for points, _ in strokes],
                                       cx, cy, unit, color=color, bound_color=color))
            elements.append("</g>")
        return elements

    return draw_panels(panels, columns, render_panel, fit_width=fit_width)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ini", type=Path, help="glyph INI file, or font INI with --anchors")
    parser.add_argument("glyphs", nargs="*", help="symbol numbers or glyph keys (default: all)")
    parser.add_argument("--diff", type=Path, metavar="AFTER",
                        help="compare with a later INI (before rust, after blue, overlap grey)")
    parser.add_argument("-o", "--output", type=Path, help="output SVG file (default: stdout)")
    parser.add_argument("--columns", type=int, default=5, help="maximum panels per row (default: 5)")
    parser.add_argument("--anchors", action="store_true",
                        help="show source anchors and composed glyph anchors when drawing a font INI")
    args = parser.parse_intermixed_args()
    if args.columns < 1:
        parser.error("--columns must be positive")
    if args.anchors and args.diff is not None:
        parser.error("--anchors cannot be combined with --diff")

    try:
        config = load_font_config((args.ini,)) if args.anchors else None
        if config is not None and "charmap" in config and "meta" in config:
            svg = draw_font_anchors(config, args.glyphs, args.columns)
        else:
            glyphs = read_glyphs(args.ini)
            if args.diff is not None:
                svg = diff_sheet(glyphs, read_glyphs(args.diff), args.columns, args.glyphs)
            else:
                selected = select_glyphs(glyphs, args.glyphs)
                if not selected:
                    parser.error("no glyphs selected")
                svg = draw_sheet(selected, args.columns, show_anchors=args.anchors)
        if args.output:
            args.output.write_text(svg, encoding="utf-8")
        else:
            print(svg, end="")
    except (Error, OSError, SyntaxError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

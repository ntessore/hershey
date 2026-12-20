# Glyphs

See [Hershey's glyph-design notes](../docs/design.md) for excerpts from the 1967 and 1976 reports and guidance on adding glyphs.

- [`hersh.ini`](hersh.ini) contains all 1,597 original Hershey glyphs in numerical order. Section names follow the family, alphabet, and size labels in [Appendix C](../docs/appendix-c.md). Blanks, numerals, punctuation, and thematic runs such as meteorological symbols and musical notation have their own sections within each family.
- [`contributed.ini`](contributed.ini) contains additional spaces and glyphs designed for these fonts.
- [`origin/`](origin/) contains the original distribution, including the four packed `hersh.oc` files used to decode `hersh.ini` and the `.hmp` files that record the original character assignments.

Each glyph key combines its number and a descriptive name, such as `001-roman-capital-a`. Its value starts with the left and right bounds in Hershey raster units. Each indented line gives the points of one stroke. A blank has bounds and zero strokes.

The first line is either one pair for the bounds or three pairs for the bounds
and two anchors. The advance is the difference between the right and left
bounds. For example:

```ini
501-roman-capital-a = (-9, 9), (0, -17), (0, 9)
  (0, -12), (-8, 9)
  (0, -12), (8, 9)
  (-5, 2), (5, 2)
```

The two anchor pairs for a base letter are, in order, above and below.
The upper accents, including the ring above, share the above anchor.
The below anchor handles the cedilla.

The pairs also mean above and below on a combining mark. For an upper mark,
its below point attaches to the base's above point. A lower mark attaches in
the opposite direction. A mark's other point is available for stacking.

Anchor coordinates are integers in the glyph's raster coordinates, with
y increasing downward. A bounds-only header supplies no anchors. The font
generator uses the same points for build-time Latin-1 composition and for
OpenType attachment. A face can select its drawing for accented lowercase
i with `[accents] dotless-i`.

Use `draw.py --anchors` with a font INI to see the effective anchor positions.
Source anchors are rust and anchors carried over from the components of a
composed letter are blue. For example:

```sh
python3 scripts/draw.py fonts/serif-italic.ini A a c U+030A --anchors -o anchors.svg
```

With a glyph INI, the same flag shows the explicit coordinates present in
the drawing.

[`makefont.py`](../scripts/makefont.py) loads every INI file in this directory. The [font INIs](../fonts/) use glyph keys in their Unicode character maps and math variants.

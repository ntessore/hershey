# Glyphs

See [Hershey's glyph-design notes](../docs/design.md) for excerpts from the 1967 and 1976 reports and guidance on adding glyphs.

- [`hersh.ini`](hersh.ini) contains all 1,597 original Hershey glyphs in numerical order. Section names follow the family, alphabet, and size labels in [Appendix C](../docs/appendix-c.md). Blanks, numerals, punctuation, and thematic runs such as meteorological symbols and musical notation have their own sections within each family.
- [`contributed.ini`](contributed.ini) contains additional spaces and glyphs designed for these fonts.
- [`origin/`](origin/) contains the original distribution, including the four packed `hersh.oc` files used to decode `hersh.ini` and the `.hmp` files that record the original character assignments.

Each glyph key combines its number and a descriptive name, such as `001-roman-capital-a`. Its value starts with the left and right bounds in Hershey raster units. Each indented line gives the points of one stroke. A blank has bounds and zero strokes.

[`makefont.py`](../scripts/makefont.py) loads every INI file in this directory. The [font INIs](../fonts/) use glyph keys in their Unicode character maps and math variants.

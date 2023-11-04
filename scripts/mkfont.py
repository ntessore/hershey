"""Generate a font file from font and character specification.

Usage::

    mkfont fonts/cartographic.yml characters/{default.yml,additions.yml}

"""

import math
import sys
import yaml
import fontforge


# nominal em for fonts
EM = 1000


def draw(pen, strokes, left, baseline, unit):
    """Draw a sequence of strokes with a glyph pen."""

    for stroke in strokes:
        x, y = stroke[0]
        pen.moveTo((x - left) * unit, (baseline - y) * unit)
        for x, y in stroke[1:]:
            pen.lineTo((x - left) * unit, (baseline - y) * unit)
        pen.endPath()


def iter_chars(char, uni):
    """Expand and iterate over character mapping."""

    if isinstance(char, str) and "-" in char:
        char1, char2 = char.split("-", 1)
        chars = range(int(char1), int(char2) + 1)
        unis = []
        for urange in uni.split(","):
            uni1, uni2 = urange.split("-", 1)
            unis += list(range(ord(uni1), ord(uni2) + 1))
        yield from zip(chars, unis, strict=True)
    elif isinstance(char, int):
        if uni is None:
            return
        if isinstance(uni, str):
            yield char, ord(uni)
        elif isinstance(uni, list):
            for u in uni:
                if isinstance(u, int):
                    yield char, u
                elif isinstance(u, str):
                    yield char, ord(u)
                else:
                    raise TypeError("unicode list must be int or character")
        else:
            raise TypeError("unicode must be character or list of characters")
    else:
        raise TypeError("character must be int or a range XXX-YYY")


# make sure enough filenames are given
if len(sys.argv) < 3:
    print("usage: makefont FONT SPEC CHAR [CHAR ...]", file=sys.stderr)
    sys.exit(1)

# get arguments from command line
specfile, *charfiles = sys.argv[1:]

# load font spec
with open(specfile, "rb") as fp:
    spec = yaml.safe_load(fp)

# load character sets
charset = {}
for charfile in charfiles:
    with open(charfile, "rb") as fp:
        _charset = yaml.safe_load(fp)
    if dup := charset.keys() & _charset.keys():
        print(
            "ERROR: duplicate characters:",
            ", ".join(map(str, dup)),
            file=sys.stderr,
        )
        sys.exit(1)
    charset.update(_charset)
    del _charset

# the font family to generate
family = spec["meta"]["family"]
subfamily = spec["meta"]["subfamily"]
version = spec["meta"]["version"]
weight = spec["meta"]["weight"]
designer = spec["meta"]["designer"]

# generate the associated postscript name
# this will also be the output file name
psname = "".join(family.split()) + "-" + "".join(subfamily.split())

# retrieve font metrics for drawing
size = spec["metrics"]["size"]
unit = EM / spec["metrics"]["em"]
baseline = spec["metrics"]["baseline"]
width = spec["metrics"]["width"]

# character map of the font
characters = spec["characters"]

# create the new font and set metadata
font = fontforge.font()
font.em = EM
font.weight = weight
font.strokedfont = 1
font.strokewidth = width * unit

# set up names
font.appendSFNTName("English (US)", "Family", family)
font.appendSFNTName("English (US)", "SubFamily", subfamily)
font.appendSFNTName("English (US)", "Fullname", family + " " + subfamily)
font.appendSFNTName("English (US)", "PostScriptName", psname)
font.appendSFNTName("English (US)", "Version", "Version " + version)
font.appendSFNTName("English (US)", "Designer", designer)
font.appendSFNTName("English (US)", "UniqueID", psname + "-v" + version)

# for each set of characters, draw the stroked font
for chars, mapped in characters.items():
    for char, uni in iter_chars(chars, mapped):
        print(f"-- {char} -> {uni} [{chr(uni)}] --", flush=True)
        (left, right), *strokes = charset[char]
        glyph = font.createChar(uni)
        pen = glyph.glyphPen()
        draw(pen, strokes, left, baseline, unit)
        glyph.width = math.ceil((right - left) * unit)
        glyph.stroke("circular", width * unit)

# done, write font to file
font.generate(psname + ".ttf")

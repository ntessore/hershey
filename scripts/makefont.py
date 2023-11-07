"""Generate a font file from font and character specification.

Usage::

    makefont sources/simplex.yml

"""

import argparse
import math
import os.path
import sys
import yaml
import fontforge


# nominal em for fonts
EM = 1000

# default dot size in raster units
DOT_SIZE = 2.3


def format_ranges(characters):
    """Format a set of character codes as ranges."""

    chars = sorted(characters)
    if not chars:
        return ""
    out = str(chars[0])
    start = stop = chars[0]
    for char in chars[1:]:
        if char == stop + 1:
            stop += 1
        else:
            if stop == start:
                pass
            elif stop == start + 1:
                out += f",{stop}"
            else:
                out += f"-{stop}"
            out += f",{char}"
            start = stop = char
    if stop == start:
        pass
    elif stop == start + 1:
        out += f",{stop}"
    else:
        out += f"-{stop}"
    return out


def draw(pen, stroke, left, baseline, unit, stretch):
    """Draw a stroke with a glyph pen."""

    if closed := stroke[0] == stroke[-1]:
        stroke = stroke[::-1]
    for i, (x, y) in enumerate(stroke):
        _x = (x - left) * unit
        _y = (baseline - y * stretch) * unit
        if i == 0:
            pen.moveTo(_x, _y)
        else:
            pen.lineTo(_x, _y)
    if closed:
        pen.closePath()
    else:
        pen.endPath()


def make_charmap(characters):
    """Make character map.

    Expands character ranges and turns strings into code points.

    """

    charmap = {}
    for char, code in characters.items():
        if isinstance(char, str) and "-" in char:
            char1, char2 = char.split("-", 1)
            chars = range(int(char1), int(char2) + 1)
            codes = []
            for urange in code.split(","):
                code1, code2 = urange.split("-", 1)
                codes += list(range(ord(code1), ord(code2) + 1))
            for char, code in zip(chars, codes, strict=True):
                charmap[char] = code
        elif isinstance(char, (int, str)):
            if code is None:
                charmap[char] = code
            elif isinstance(code, int):
                charmap[char] = code
            elif isinstance(code, str):
                charmap[char] = ord(code)
            elif isinstance(code, list):
                for c in code:
                    if isinstance(c, int):
                        charmap[char] = c
                    elif isinstance(c, str):
                        charmap[char] = ord(c)
                    else:
                        msg = "charmap values must be int or char"
                        raise TypeError(msg)
            else:
                msg = "charmap values must be int, char or list of char"
                raise TypeError(msg)
        else:
            msg = "charmap keys must be int or str"
            raise TypeError(msg)
    return charmap


# construct the command line parser
parser = argparse.ArgumentParser(prog="makefont")
parser.add_argument(
    "source",
    help="file with YAML font specification",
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
    "-w",
    "--weight",
    action="append",
    help="only generate the given weight",
)
args = parser.parse_args()

# load font spec
with open(args.source, "rb") as fp:
    spec = yaml.safe_load(fp)

# font metadata
meta = spec["meta"]

# the font family to generate
family = meta["family"]
style = meta["style"]
version = meta["version"]
designer = meta["designer"]
license_file = meta["license-file"]
vendor_url = meta["vendor-url"]

# read license text from file
if not os.path.isabs(license_file):
    license_file = os.path.normpath(
        os.path.join(os.path.dirname(args.source), license_file)
    )
with open(license_file) as fp:
    license_text = fp.read()

# font metrics for drawing
size = spec["metrics"]["size"]
unit = EM / spec["metrics"]["em"]
baseline = spec["metrics"]["baseline"]

# font weights to generate
weights = spec["weights"]
if args.weight:
    weights = {weight: weights[weight] for weight in args.weight}

# character map of the font
charmap = make_charmap(spec["charmap"])

# character glyphs
characters = spec["characters"]

# checks on character mapping
missing = charmap.keys() - characters.keys()
unused = characters.keys() - charmap.keys()

if missing:
    print(
        "ERROR: missing characters:", format_ranges(missing),
        file=sys.stderr,
    )
    sys.exit(1)

if unused:
    print(
        "WARNING: unused characters:", format_ranges(unused),
        file=sys.stderr,
    )

print(f"# {family}\n")
print(f"characters: {len(characters)}")
print()

# generate font for each weight
for weight, width in weights.items():

    # name of font (weight and style)
    if weight.lower() == "regular":
        subfamily = style
    elif style.lower() == "regular":
        subfamily = weight
    else:
        subfamily = weight + " " + style

    # generate the associated postscript name
    # this will also be the output file name
    psname = "".join(family.split()) + "-" + "".join(subfamily.split())

    # other names
    fullname = family + " " + subfamily
    uniqueid = psname + "-v" + version

    # create the new font and set metadata
    font = fontforge.font()
    font.em = EM
    font.weight = weight
    font.strokedfont = 1
    font.strokewidth = DOT_SIZE * unit

    # pen size stretches characters vertically
    stretch = (size + DOT_SIZE) / (size + DOT_SIZE * width)

    # set up names
    font.appendSFNTName("English (US)", "Family", family)
    font.appendSFNTName("English (US)", "SubFamily", subfamily)
    font.appendSFNTName("English (US)", "Fullname", fullname)
    font.appendSFNTName("English (US)", "PostScriptName", psname)
    font.appendSFNTName("English (US)", "Version", "Version " + version)
    font.appendSFNTName("English (US)", "Designer", designer)
    font.appendSFNTName("English (US)", "License", license_text)
    font.appendSFNTName("English (US)", "Vendor URL", vendor_url)
    font.appendSFNTName("English (US)", "UniqueID", uniqueid)

    print(f"## {fullname}\n")

    # for each set of characters, draw the stroked font
    for char, uni in charmap.items():
        if uni is None:
            print(f"- {char} ->", flush=True)
            continue
        print(f"- {char} -> {uni} [{chr(uni)}]", flush=True)
        [left, right], *strokes = characters[char]
        buffer = fontforge.layer()
        glyph = font.createChar(uni, str(char))
        pen = glyph.glyphPen()
        stroke_args = ("circular", font.strokewidth * width)
        stroke_kwds = dict(
            removeinternal=False,
            extrema=True,
            simplify=True,
            accuracy=1e-5,
        )
        for stroke in strokes:
            if isinstance(stroke, str):
                if not glyph.foreground.isEmpty():
                    glyph.stroke(*stroke_args, **stroke_kwds)
                    buffer += glyph.foreground
                    glyph.clear()
                stroke_kwds["removeinternal"] = "x" in stroke
            else:
                draw(pen, stroke, left, baseline, unit, stretch)
        if not glyph.foreground.isEmpty():
            glyph.stroke(*stroke_args, **stroke_kwds)
            buffer += glyph.foreground
            glyph.clear()
        if not buffer.isEmpty():
            glyph.foreground += buffer
        glyph.manualHints = True
        glyph.width = math.ceil((right - left) * unit)

    # print some diagnostics
    print()
    print("cap height (nominal):", size * unit)
    print("cap height (actual):", font.capHeight)
    print()

    # done, write font to file
    if args.prefix:
        basename = os.path.join(args.prefix, psname)
    else:
        basename = psname
    font.generate(basename + "." + args.format)

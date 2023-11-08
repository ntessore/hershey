"""Generate a font file from font and character specification.

Usage::

    makefont sources/simplex.yml

"""

import argparse
import os.path
import sys
import yaml
import fontforge


# nominal em for fonts
EM = 1024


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


def draw(path, unit, left, baseline):
    """Draw a contour from a path."""

    contour = fontforge.contour()
    contour.closed = path[0] == path[-1]
    if contour.closed:
        path = path[::-1]
    for i, (x, y) in enumerate(path):
        _x = (x - left) * unit
        _y = (baseline - y) * unit
        if i == 0:
            contour.moveTo(_x, _y)
        else:
            contour.lineTo(_x, _y)
    return contour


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
em = spec["metrics"]["em"]
unit = EM / em
baseline = spec["metrics"]["baseline"]
capheight = spec["metrics"]["cap-height"]
ascent = spec["metrics"]["ascent"]
descent = spec["metrics"]["descent"]

# font weights to generate
weights = spec["weights"]
if args.weight:
    weights = {weight: weights[weight] for weight in args.weight}

# character map of the font
charmap = spec["charmap"]

# character glyphs
characters = spec["characters"]

# character substitutions
alternates = spec.get("alternates", {})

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

    print(f"## {fullname}\n")

    # create the new font and set metadata
    font = fontforge.font()
    font.em = EM
    font.weight = weight
    font.strokedfont = 1
    font.strokewidth = width * unit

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

    # set height metrics of the font
    # ascenders
    for asc, asc_add in [
        ("hhea_ascent", "hhea_ascent_add"),
        ("os2_typoascent", "os2_typoascent_add"),
        ("os2_winascent", "os2_winascent_add"),
    ]:
        setattr(font, asc_add, False)
        setattr(font, asc, round((baseline - ascent) * unit))
    # descenders
    for desc, desc_add in [
        ("hhea_descent", "hhea_descent_add"),
        ("os2_typodescent", "os2_typodescent_add"),
        ("os2_windescent", "os2_windescent_add"),
    ]:
        setattr(font, desc_add, False)
        setattr(font, desc, round((baseline - descent) * unit))

    # for each set of characters, draw the stroked font
    for char, data in characters.items():
        print(f"\rdrawing {char} ... ", end="", flush=True)
        [left, right], *strokes = data

        glyph = font.createChar(-1, str(char))
        buffer = fontforge.layer()
        for stroke in strokes:
            if isinstance(stroke[0], str):
                cmd, *stroke = stroke
            else:
                cmd = None
            contour = draw(stroke, unit, left, baseline)
            if cmd is None:
                glyph.foreground += contour
            elif cmd == "fill":
                fill = fontforge.layer()
                fill += contour
                fill.stroke(
                    "circular",
                    font.strokewidth,
                    extrema=True,
                    simplify=True,
                    accuracy=1e-5,
                    removeinternal=True,
                )
                buffer += fill
                del fill
        glyph.stroke(
            "circular",
            font.strokewidth,
            extrema=True,
            simplify=True,
            accuracy=1e-5,
        )
        if not buffer.isEmpty():
            glyph.foreground += buffer
        glyph.correctDirection()
        glyph.width = round((right - left) * unit)
        del glyph, buffer

    # map characters to unicode points
    unicode = {}
    for char, mapped in charmap.items():
        try:
            # see if a mapping was given
            codes = mapped.get(None, [])
        except AttributeError:
            codes = mapped
        if isinstance(codes, (int, str, type(None))):
            codes = [codes]
        mapsto = ", ".join(map(repr, codes))
        print(f"\rmapping {char} to {mapsto} ... ", end="", flush=True)
        points = []
        for code in codes:
            if isinstance(code, int):
                points.append(code)
            elif isinstance(code, str):
                points.append(ord(code))
            else:
                TypeError("unicode point {code!r} must be int or str")
        if points:
            uni, *altuni = points
            glyph = font[str(char)]
            glyph.unicode = uni
            if altuni:
                glyph.altuni = tuple((u, -1, 0) for u in altuni)
            for point in points:
                unicode[point] = str(char)

    # add alternate tables
    for tag, name in alternates.items():
        # add lookup table for all languages and scripts
        font.addLookup(
            tag,
            "gsub_single",
            0,
            ((tag, (("DFLT", ("dflt",)),)),),
        )
        # add subtable with given name
        font.addLookupSubtable(tag, name)
    # add alternates to tables
    for char, alts in charmap.items():
        if not hasattr(alts, "items"):
            # not a dictionary of alternates, skip
            continue
        all_alts = sum(map(lambda s: s.split(","), alts.keys()), [])
        all_tables = ", ".join(map(str.strip, all_alts))
        print(f"\ralternate {char} in {all_tables} ... ", end="", flush=True)
        for alt, codes in alts.items():
            if isinstance(codes, (int, str)):
                codes = [codes]
            for code in codes:
                if isinstance(code, int):
                    point = code
                else:
                    point = ord(code)
                try:
                    alt_for = unicode[point]
                except KeyError:
                    msg = (
                        f"character {char!r} is an alternate for unicode"
                        f"point {code!r}, is not mapped"
                    )
                    raise ValueError(msg) from None
                glyph = font[alt_for]
                for tag in alt.split(","):
                    table = alternates[tag.strip()]
                    glyph.addPosSub(table, str(char))

    # print some diagnostics
    print("\rdone                      ")
    print()
    print(f"nominal cap height  {capheight * unit:10}")
    print(f"half stroke width   {font.strokewidth / 2:10}")
    print(f"expected cap height {capheight * unit + font.strokewidth / 2:10}")
    print(f"actual cap height   {font.capHeight:10}")
    print()

    # get the output filename of the font
    if args.prefix:
        basename = os.path.join(args.prefix, psname)
    else:
        basename = psname

    # write font file
    font.generate(basename + "." + args.format)

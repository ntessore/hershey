"""Generate a font file from font and character specification.

Usage::

    fontforge -script scripts/makefont.py fonts/sans.ini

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
Encoded Latin f-ligatures are also exposed through the standard liga feature
when the font contains their component letters.

In [meta], use the same family name for related faces. The Italic style
sets the font's italic flags, and italic-angle gives its slant in degrees.

[math] enables an OpenType MATH table. [math-variants] lists comma-separated
larger glyph IDs by Unicode character name, in increasing size. The
display-operator-min-height is expressed in source raster units.
When [math] provides an index-baseline and index-cap-height, the ssty
alternates use that source grid and are drawn at the font's nominal cap height.

"""

import argparse
import os
import sys
import unicodedata
from ast import literal_eval
from collections import defaultdict
from configparser import ConfigParser, Error
from math import ceil, isfinite
from pathlib import Path

import fontforge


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


def draw(path, unit, left, baseline):
    """Draw a contour from a path."""

    contour = fontforge.contour()
    contour.closed = path[0] == path[-1]
    if contour.closed:
        # Reverse the winding and let FontForge close the contour.
        path = path[:0:-1]
    for i, (x, y) in enumerate(path):
        _x = (x - left) * unit
        _y = (baseline - y) * unit
        if i == 0:
            contour.moveTo(_x, _y)
        else:
            contour.lineTo(_x, _y)
    return contour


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

    return {
        glyph_id: (codepoints[glyph_id], *parse_glyph(glyph_id, data))
        for glyph_id, data in glyphs.items()
        if glyph_id in used
    }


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


def parse_glyph(name, data):
    """Read the bounds and flagged strokes from a glyph definition."""

    lines = data.splitlines()
    try:
        bounds = literal_eval(lines[0])
        if not is_coordinate_pair(bounds) or bounds[0] > bounds[1]:
            raise ValueError
    except (IndexError, OverflowError, SyntaxError, ValueError) as exc:
        raise ValueError(
            f"{name}: expected two finite bounds in left-to-right order"
        ) from exc

    strokes = []
    for index, line in enumerate(lines[1:], start=1):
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
    return bounds, strokes


def set_math(font, config, unit, baseline, stroke_width):
    """Set math metrics in font units and register the available sizes."""

    math = font.math
    math.AxisHeight = round(baseline * unit)
    display_height = config["math"].getfloat("display-operator-min-height")
    math.DisplayOperatorMinHeight = round(display_height * unit)
    math.UpperLimitGapMin = math.LowerLimitGapMin = round(3 * unit)
    math.FractionRuleThickness = math.RadicalRuleThickness = round(stroke_width)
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


def main(args):
    # load font spec
    config = ConfigParser(
        interpolation=None,
    )
    config.optionxform = lambda option: option
    for path in args.config:
        with open(path) as fp:
            config.read_file(fp)

    # font metadata
    meta = config["meta"]

    # the font family to generate
    family = meta["family"]
    style = meta["style"]
    italic_angle = meta.getfloat("italic-angle", fallback=0.0)
    version = meta["version"]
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
    features = {}
    for section in config:
        if section.startswith("feature."):
            features[section.removeprefix("feature.")] = config[section]

    glyphs = load_glyphs(config, features)
    if not glyphs:
        raise ValueError(f"{', '.join(args.config)}: font specification has no glyphs")

    charmap = config["charmap"]
    encoded_glyphs = {
        codepoint: glyph_id
        for glyph_id, (codepoints, _, _) in glyphs.items()
        for codepoint in codepoints
    }
    ligatures = []
    for codepoint in range(0xFB00, 0xFB05):
        if codepoint in encoded_glyphs:
            letters = unicodedata.normalize("NFKD", chr(codepoint))
            if all(ord(letter) in encoded_glyphs for letter in letters):
                components = tuple(encoded_glyphs[ord(letter)] for letter in letters)
                ligatures.append((encoded_glyphs[codepoint], components))
    ligatures.sort(key=lambda rule: len(rule[1]), reverse=True)

    substitutions = {}
    for feature, lookup in features.items():
        for character, value in lookup.items():
            if character in ("name", "type"):
                continue
            if character not in charmap:
                raise ValueError(f"[feature.{feature}] {character}: undefined base character")
            alternates = feature_alternates(lookup, value)
            for alternate in alternates:
                if alternate not in glyphs:
                    raise ValueError(f"[feature.{feature}] {character}: undefined glyph {alternate}")
            base = charmap[character]
            previous = substitutions.setdefault((feature, base), alternates)
            if previous != alternates:
                raise ValueError(
                    f"[feature.{feature}] {base}: conflicting alternates {previous} and {alternates}"
                )

    index_glyphs = set()
    index_unit, index_baseline = unit, baseline
    if config.has_option("math", "index-cap-height"):
        index_unit = unit * capheight / config["math"].getfloat("index-cap-height")
        index_baseline = config["math"].getfloat("index-baseline")
        index_glyphs = {
            alternate
            for (feature, _), alternates in substitutions.items()
            if feature == "ssty"
            for alternate in alternates
        }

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

        # add feature lookup tables
        scripts = (("DFLT", ("dflt",)),)
        if "math" in config:
            scripts += (("math", ("dflt",)),)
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
                (("liga", scripts + (("latn", ("dflt",)),)),),
            )
            font.addLookupSubtable("standard-ligatures", "standard-ligature-rules")

        # add glyphs
        win_ascent = max(0, ascent)
        win_descent = max(0, -descent)
        for glyphname, (codepoints, (left, right), strokes) in glyphs.items():
            if args.verbose:
                print(f"Adding glyph {glyphname}", file=sys.stderr, flush=True)
            glyph = font.createChar(codepoints[0] if codepoints else -1, glyphname)
            if len(codepoints) > 1:
                glyph.altuni = tuple((codepoint, -1, 0) for codepoint in codepoints[1:])
            glyph_unit, glyph_baseline = unit, baseline
            if glyphname in index_glyphs:
                glyph_unit, glyph_baseline = index_unit, index_baseline
            layer = fontforge.layer()
            for stroke in strokes:
                layer += draw(stroke, glyph_unit, left, glyph_baseline)
            layer.stroke(
                "circular",
                stroke_width,
                extrema=True,
                simplify=False,
                removeoverlap="contour",
            )
            glyph.setLayer(layer, "Fore")
            glyph.width = round((right - left) * glyph_unit)
            glyph.autoHint()
            _, ymin, _, ymax = glyph.boundingBox()
            win_ascent = max(win_ascent, ceil(ymax))
            win_descent = max(win_descent, ceil(-ymin))
            del glyph

        # Windows clipping metrics use unsigned distances from the baseline.
        font.os2_winascent_add = font.os2_windescent_add = False
        font.os2_winascent = win_ascent
        font.os2_windescent = win_descent

        # Set up substitutions once every glyph has been drawn.
        for (feature, base), alternates in substitutions.items():
            lookup = features[feature]
            replacement = alternates if lookup["type"] == "gsub_alternate" else alternates[0]
            font[base].addPosSub(lookup["name"], replacement)
        for ligature, components in ligatures:
            font[ligature].addPosSub("standard-ligature-rules", components)

        if "math" in config:
            set_math(font, config, unit, baseline, stroke_width)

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
    parser = argparse.ArgumentParser(prog="makefont")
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

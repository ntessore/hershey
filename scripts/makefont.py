"""Generate a font file from font and character specification.

Usage::

    makefont sources/simplex.yml

"""

import argparse
import io
import os
import sys
import unicodedata
from ast import literal_eval
from configparser import ConfigParser

import fontforge


# nominal em for fonts
EM = 1024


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


def main(args):
    # load font spec
    config = ConfigParser(
        interpolation=None,
    )
    config.optionxform = lambda option: option
    config.read(args.config)

    # font metadata
    meta = config["meta"]

    # the font family to generate
    family = meta["family"]
    style = meta["style"]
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
    ascent = metrics.getfloat("ascent")
    descent = metrics.getfloat("descent")

    # font weights to generate
    weights = config["weights"]
    if args.weight:
        widths = {weight: weights.getfloat(weight) for weight in args.weight}
    else:
        widths = {weight: weights.getfloat(weight) for weight in weights}

    # character glyphs
    characters = config["characters"]

    # feature definitions
    features = {}
    for section in config:
        if section.startswith("feature."):
            features[section.removeprefix("feature.")] = config[section]

    print("---")
    print(family)
    print("characters", len(characters))
    print("features", len(features))

    # generate font for each weight
    for weight, width in widths.items():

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
        font.encoding = "unicode"
        font.em = EM
        font.weight = weight
        font.strokedfont = 1
        font.strokewidth = width * unit

        # set up names
        font.familyname = family
        font.fontname = psname
        font.fullname = fullname
        font.version = version
        font.appendSFNTName("English (US)", "Designer", designer)
        font.appendSFNTName("English (US)", "License", license_text)
        font.appendSFNTName("English (US)", "Vendor URL", vendor_url)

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

        # add feature lookup tables
        for feature, lookup in features.items():
            # add lookup table for all languages and scripts
            font.addLookup(
                feature,
                lookup["type"],
                0,
                ((feature, (("DFLT", ("dflt",)),)),),
            )
            # add subtable with given name
            font.addLookupSubtable(feature, lookup["name"])

        # add characters
        for name, data in characters.items():
            # see if character has a unicode point
            try:
                unicode = ord(unicodedata.lookup(name))
            except KeyError:
                unicode = -1

            # glyph name without spaces
            glyphname = name.replace(" ", "_")

            # create glyph
            first, *rest = data.splitlines()
            try:
                left, right = literal_eval(first)
            except TypeError:
                print(
                    f"ERROR: {name}: first line must contain character bounds",
                    file=sys.stderr,
                )
                continue
            strokes = list(map(literal_eval, rest))
            glyph = font.createChar(unicode, glyphname)
            for stroke in strokes:
                if isinstance(stroke[0], str):
                    flags, *stroke = stroke
                else:
                    flags = ""
                layer = fontforge.layer()
                layer += draw(stroke, unit, left, baseline)
                layer.stroke(
                    "circular",
                    font.strokewidth,
                    extrema=True,
                    simplify=False,
                    removeoverlap="contour",
                    removeinternal="f" in flags,
                )
                layer.correctDirection()
                glyph.foreground += layer
                glyph.removeOverlap()
                glyph.correctDirection()
                del layer
            glyph.width = round((right - left) * unit)
            glyph.autoHint()
            del glyph

            # if glyph name contains "." then this is an alternate glyph
            subname, _, feature = glyphname.partition(".")
            if feature:
                # get lookup table for feature
                lookup = features[feature]
                # define glyph substitution
                glyph = font[subname]
                glyph.addPosSub(lookup["name"], glyphname)
                del glyph

        # print some diagnostics
        print("nominal cap height", capheight * unit)
        print("half stroke width", font.strokewidth / 2)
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
        help="ini file with font specification",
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

    # run program
    main(args)

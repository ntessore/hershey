"""Generate a font file from font and character specification.

Usage::

    makefont sources/simplex.yml

"""

import argparse
import contextlib
import io
import os
import sys
import threading
import unicodedata
import yaml
import fontforge


# nominal em for fonts
EM = 1024


@contextlib.contextmanager
def pipe(file1, file2):
    """Pipe output from one file object to another.

    Does not properly handle encoding between streams.

    """

    def _pipe(infile, outfile, encoding):
        try:
            while buf := os.read(infile, 1024):
                outfile.write(buf.decode(encoding))
        except BrokenPipeError:
            pass

    # needs to be replaced with something for all bytes/str combinations
    encoding = file1.encoding

    fileno = file1.fileno()
    _fileno = os.dup(fileno)
    pipein, pipeout = os.pipe()
    os.dup2(pipeout, fileno)
    os.close(pipeout)
    try:
        t = threading.Thread(target=_pipe, args=(pipein, file2, encoding))
        t.start()
        yield
    finally:
        os.close(fileno)
        t.join()
        os.close(pipein)
        os.dup2(_fileno, fileno)
        os.close(_fileno)


def format_ranges(characters):
    """Format a set of character codes as ranges."""

    def nextafter(s):
        prefix = s.rstrip("0123456789")
        return prefix + str(int(s[len(prefix):]) + 1)

    chars = sorted(map(str, characters))
    if not chars:
        return ""
    out = str(chars[0])
    start = stop = chars[0]
    for char in chars[1:]:
        if char == nextafter(stop):
            stop = char
        else:
            if stop == start:
                pass
            elif stop == nextafter(start):
                out += f",{stop}"
            else:
                out += f"-{stop}"
            out += f",{char}"
            start = stop = char
    if stop == start:
        pass
    elif stop == nextafter(start):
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


def main(args):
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
            # skip unnamed chars
            if char is None:
                continue

            # get unicode point
            unicode = charmap.get(char, -1)
            if isinstance(unicode, str):
                unicode = ord(unicode)

            # capture errors from fontforge on stderr
            errors = io.StringIO()

            # draw the character
            [left, right], *strokes = data
            glyph = font.createChar(unicode, str(char))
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
                    with pipe(sys.stderr, errors):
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
            with pipe(sys.stderr, errors):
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

            # show warnings if there were errors
            if errmsg := errors.getvalue():
                if unicode > -1:
                    mapsto = f" [{unicodedata.name(chr(unicode))}]"
                else:
                    mapsto = ""
                print(f"WARNING: character {char}{mapsto}")
                for line in errmsg.splitlines():
                    print(f"  {line}")
                print()

            del glyph, buffer

        # add alternate tables
        for tag, alt in alternates.items():
            alt_type = alt["type"]
            alt_name = alt["name"]
            alt_charmap = alt["charmap"] or {}
            # add lookup table for all languages and scripts
            font.addLookup(
                tag,
                alt_type,
                0,
                ((tag, (("DFLT", ("dflt",)),)),),
            )
            # add subtable with given name
            font.addLookupSubtable(tag, alt_name)
            # add characters
            for char, unicode in alt_charmap.items():
                if isinstance(unicode, str):
                    unicode = ord(unicode)
                glyph = font[unicode]
                glyph.addPosSub(alt_name, str(char))

        # print some diagnostics
        print(f"nominal cap height  {capheight * unit:10}")
        print(f"half stroke width   {font.strokewidth / 2:10}")
        print(f"actual cap height   {font.capHeight:10}")
        print()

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

    # run program
    try:
        main(args)
    except BrokenPipeError:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        sys.exit(1)

# Hershey Fonts

## Overview

## Why another Hershey font?

There are many attempts to bring the iconic vector fonts by Dr. A. V. Hershey
into a modern format.  In my experience, these generally suffer from confusion
in mapping the various fonts, alphabets, weights, and sizes of Hershey's fonts
to modern typeface.

I believe the confusion goes back to the report of Wolcott & Hilsenrath (1976),
which classifies various character sets broadly as "Simplex", "Complex",
"Duplex", and "Triplex", further divided into "Roman", "Greek", "Script", etc.
This classification is shown in the form of individual fonts (their Figure 6):

![Figure 6 of Wolcott & Hilsenrath (1976)](figures/wh1976-fig6.png)

However, in the original report of Hershey (1967), the character classes have a
different meaning (emphasis added):

> The word _simplex_ has been selected to describe those alphabets which are
> composed of lines of uniform thickness and have no serifs or flourishes.
> [...] The word _complex_ may be applied to those alphabets which are composed
> of lines of variable thickness and do have serifs or flourishes.  [...] The
> words _uniplex_, _duplex_, _multiplex_ may be used to express the number of
> lines which are used in parallel to obtain a variation in line thickness.

In Hershey's original writing, a "simplex" character therefore consists of
single lines, making it necessarily sans-serif.  A "complex" character is one
requiring _either_ variable thickness _or_ serifs _or_ both.  In particular,
any serif character must be "complex", but so would be a sans-serif character
requiring variable thickness.

Looking again at Figure 6 of Wolcott & Hilsenrath (1976), it thus seems fairly
obvious that Hershey designed essentially _three_ typefaces:

1. A sans-serif typeface ("Simplex").
2. A sans-serif display font ("Duplex").
3. A serif typeface with a regular ("Complex") and bold ("Triplex") font.

This is the basis of the "Hershey Sans", "Hershey Sans Display", and "Hershey
Serif" typefaces.  Note that "Duplex" is _not_ the bold font for "Simplex", as
there are many stylistic differences between the two (see "t", "y", "\*", "$").

## Design choices

To aid the outlining procedure, some of the original characters had their
published strokes reordered.  This is purely to help the outlining algorithm;
the overall set of lines has not been changed.

## References

- A. V. Hershey, 1967, _Calligraphy for Computers_, NWL Report *2101*
- N. M. Wolcott and J. Hilsenrath, 1976, _A Contribution to Computer
  Typesetting Techniques: Tables of Coordinates for Hershey's Repertory of
  Occidental Type Fonts and Graphic Symbols_, NBS Special Publication *424*

## Acknowledgements

The Hershey Fonts were originally created by Dr. A. V. Hershey while working at
the U. S. National Bureau of Standards.

The format of the Font data in this distribution was originally created by

    James Hurt
    Cognition, Inc.
    900 Technology Park Drive
    Billerica, MA 01821
    (mit-eddie!ci-dandelion!hurt)

The original distribution of the font data was created by Peter Holzmann for
Volume 4, Issue 42 of the "mod.sources" Usenet newsgroup.  The original message
header of the attachment named "part1" reads as follows:

    From: talcott!topaz!pyramid!octopus!pete (Pete Holzmann)
    Subject: Hershey Fonts, Part 1 of 5
    Newsgroups: mod.sources
    Approved: jpn@panda.UUCP

    Mod.sources:  Volume 4, Issue 42
    Submitted by: pyramid!octopus!pete (Pete Holzmann)


    This is part 1 of five parts of the first Usenet distribution of
    the Hershey Fonts. See the README file for more details.


    Peter Holzmann, Octopus Enterprises
    USPS: 19611 La Mar Court, Cupertino, CA 95014
    UUCP: {hplabs!hpdsd,pyramid}!octopus!pete
    Phone: 408/996-7746

The original distribution is extracted in the "sources/origin" folder.  More
information, acknowledgements, and terms for redistribution are found in the
contained README file.

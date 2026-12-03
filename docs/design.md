# Hershey glyph design

Use this reference when adding or adapting stroke glyphs. The excerpts below
retain the reports' wording with line wrapping and spacing normalized. Page
numbers refer to the printed reports.

## A. V. Hershey, Calligraphy for Computers (1967)
Naval Weapons Laboratory Report 2101
[Digitized report](https://books.google.com/books?id=qFFCAAAAIAAJ)

### Introduction, p. 3 — Style and stroke construction

> The word simplex has been selected to describe those alphabets which are
> composed of lines of uniform thickness and have no serifs or flourishes.

> The words uniplex, duplex, multiplex may be used to express the number of
> lines which are used in parallel to obtain a variation in line thickness.

### Character Design, pp. 10–11 — Design Criteria

> The problem of design arises from the need to make a compromise between the
> three factors of smallness, smoothness, and legibility. It is desirable to make
> the characters as small as possible so that as many characters can be printed
> on a line of print as possible. It is desirable to make the edges of curved
> lines smooth so that characters may have a professional appearance. It is
> essential that there be no loss of legibility because of bridging or filling
> of small gaps. The finest detail in any character of an alphabet sets a limit
> on the smallness of character for the whole alphabet.

> The problem of digitalization is to locate successive points in a relatively
> coarse grid such that vectors can be drawn between the points with optimum
> results. The absolute position of the successive vectors is not so important
> as the relative orientation of the successive vectors.

### Character Design, pp. 11–13 — Character Size

> The smallest sizes are an octagon of 4 or 6 raster units diameter and a
> dodecagon of 8 raster units diameter. The next two sizes are hexadecagons with
> 10 or 14 raster units diameter. The choice of diameter is related to the fact
> that the polygon appears round only if it has the same radius at 45°
> inclinations as it has at 0° or 90° inclinations.

> From a mathematical standpoint, an ellipse would be polygonalized by a
> polygon which is tangent to the ellipse at the point of contact between
> ellipse and polygon.

> The above considerations have led to a choice of 14 raster units as the basic
> width and 21 raster units as the basic height of the upper case letters of
> principal lines of type, and a choice of 10 raster units as the basic width
> and 13 raster units as the basic height of the upper case letters of indexical
> lines of type.

### Character Design, pp. 13–14 — Character Space and Character Style

> Inasmuch as the lettering in the present alphabets is intended to be used
> interchangeably in words of a text or as symbols in a graph, the letters have
> been designed to appear uniform in width.

> In the present alphabets each character block is allotted its own width, but
> the width can be changed to any other value as may be desired under program
> control in the computer.

> The digitalizations of simplex alphabets are adaptations of the alphabets on
> Le Roy lettering sets.

### Discussion, p. 27 — Visual judgment

> The primary criterion for a choice between character designs is based on
> what looks best. Attempts to apply mathematical rules have not been entirely
> adequate.


## Wolcott and Hilsenrath (1976)

A Contribution to Computer Typesetting Techniques, NBS Special Publication 424
[Digitized report](https://books.google.com/books?id=8DOGhKjPAyEC)

### §3, p. 4 — The Digitized Character Set

> The digitizations should conform to several restrictions: (1) They should be
> adequate in detail to provide suitable representations of the desired
> characters; (2) They should not be overly definitive to minimize core
> requirements on the host computer; and (3) The organization scheme should be
> flexible so as to allow for modification, replacement, or extension of the
> character set.

### §4, p. 4 — Description of the Hershey Occidental Repertory

> The characters are described as uniplex, duplex, or triplex according to the
> number of parallel strokes used in the construction of the character. The
> description as simplex, complex, or gothic, indicates the extent to which the
> characters contain tapered segments.

> Three sizes of characters are available: the principal or normal size
> (21 raster units high, em=32), the indexical size (13 raster units high,
> em=21), and the cartographic size (9 raster units).

### §§4.1–4.2, p. 5 — Coordinates, widths, and stroke breaks

> In the Hershey system, characters are drawn by connecting lines between
> successive (x,y) coordinate pairs.

> The first column is the character number, the first pair of numbers separated
> by colons (:) are the left and right boundaries of the character in raster
> coordinates, and succeeding pairs of numbers set off by colons denote the
> (x,y) set for that character. An (x,y) coordinate pair of (-64,0) indicates
> that the pen is lifted at that point in the character; a coordinate pair of
> (-64,-64) indicates that the end of the character has been reached.

> In the displays a right handed coordinate system is used in which the +x axis
> is toward the right and the +y axis is toward the bottom of the page.


## Applying the reports in this repository

1. Start with the closest original glyphs by role and size. The 1967 report's
   Appendix B shows the original specimens with character-block edges marked.
   The 1976 report's Appendix A gives coordinates, Appendix B shows stroke
   drawings, and Appendix C indexes the repertoire. See [the local index](appendix-c.md)
   and [the stroke data](../glyphs/hersh.ini) for the local index and stroke data.

2. Preserve the target family's scale and alignment. Base Sans and Serif use
   a 32-unit em, a 21-unit cap height, and source baseline y=9. Compare new
   delimiters with the parentheses, operators with neighboring operators, and
   punctuation with existing punctuation. Choose left and right bounds for
   consistent apparent spacing in context.

3. Draw on the integer grid. Use only the vertices needed to control the
   silhouette, and look at how consecutive segments turn. For small round
   details, start from Hershey's diameter examples or a matching original
   loop. Mirror the coordinates for genuinely mirrored pairs.

4. Use uniform pen weight for Simplex. A glyph may have several independent
   strokes, such as the bars of an equals sign. A stroke repeated alongside
   another to make it heavier changes the apparent weight. Check clearance
   where strokes approach each other so gaps and counters survive at heavy
   weights and small output sizes.

5. Put new source geometry in [contributed.ini](../glyphs/contributed.ini). Give the bounds first
   and put each continuous pen stroke on its own indented line. Add the
   Unicode mapping to the relevant font INI. Compare the generated glyph with
   its neighbors at typical display sizes and at a heavy weight.

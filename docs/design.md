# Hershey glyph design

Use this reference when adding or adapting stroke glyphs and setting math
metrics. Block quotations retain the reports' wording with line wrapping and
spacing normalized. Page numbers refer to the printed reports.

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

### Script and Gothic Alphabets, pp. 14–15 — Provenance

Hershey adapted the script alphabet from a Varityper Headliner Typemaster, the
English Gothic from a Le Roy Old English set, the Italian Gothic from an
American Type Founders face, and the German Gothic from Fraktur. Use the German
Gothic source when assigning mathematical Fraktur.

### Discussion, p. 27 — Visual judgment

> The primary criterion for a choice between character designs is based on
> what looks best. Attempts to apply mathematical rules have not been entirely
> adequate.

## A. V. Hershey, FORTRAN IV Programming for Cartography and Typography (1969)

Naval Weapons Laboratory Technical Report TR-2339, AD703220

### Introduction, p. 2 — The design grid and the printing device

Hershey distinguishes the abstract design raster from the printer's actual
raster. The centerlines were designed for a stroke one abstract raster unit
wide at half intensity. At the printer, the half-intensity stroke occupied two
or more actual raster units. Check line weight at the intended output size.
An opaque outline's width and a cathode-ray printer's half-intensity width
describe different output processes.

### Character spacing, pp. 9–12

- **Design sizes.** The principal capitals span 21 raster units between serif
  centerlines, with an em of 32. Index capitals span 13 units. Hershey gives the
  index em as 20 here (p. 10). Wolcott and Hilsenrath give 21 in 1976 (§4.1).
  The capital heights agree. The 1967 report (p. 13) cites 10-point principal
  type and 6-point index type as its printing model.
- **Word space and leading.** The normal word space is one en, half the em.
  Hershey's text pitch is 40 raster units at principal size and 24 at index
  size. His math examples allow 48 units for a normal-size line and 24 for an
  index-size line without scripts (pp. 10, 12, 15).
- **Optical side bearings.** Set clearance by the outer contour. A recessed
  side can have a smaller bearing than a straight side while leaving the same
  apparent space. Hershey gives H and I the same clearance, then uses
  successively smaller clearances for X and for Y or V (p. 10).
- **Spacing proofs.** Calibrate against HH and match OO by eye. Test a symbol
  in a string such as `HH+HH` and examine difficult words such as NAVAL and
  TILTING alongside those controls. Pangrams show the repertoire, while the
  targeted specimens expose spacing problems. Hershey kept at least two
  raster units between principal-size serifs and allowed index-size serifs
  to touch. Gothic capitals are intended as initials (p. 11).
- **Script placement.** The `SB` and `SP` controls select the same index
  drawings and move the line to subscript or superscript level. Place those
  line centers 10 raster units below or above the principal center (pp. 9,
  12). Insert 2 units before the next character on a principal-to-superscript
  or a subscript-to-principal transition to account for italic slant (p. 11).

### Automation, p. 13 — Ligatures

Hershey's routine detects sequences that can form a ligature and lets the
typesetter turn the substitution off through a variant control. Keep the
individual letters available when providing a ligature.

### Mathematics, pp. 15–16

- **Script contents.** A subscript or superscript can itself be a complete
  line. The report specifies one index repertoire for both subscript and
  superscript positions. It gives no separate size for nested
  scripts. Set letter symbols in italic and abbreviations in roman.
- **Case fractions.** In a normal-size line, use index numerals. Raise the
  numerator 12 raster units and lower the denominator 12. Leave 4 units
  between these fractions or abbreviations and adjacent symbols.
- **Built-up fractions.** Each operand is a complete line. Center the
  numerator 24 raster units above the bar and the denominator 24 below it.
  Leave half an en on either side of the fraction. Hershey plots the bars
  separately after positioning the expression. The report specifies no
  separate fraction-bar weight for scripts.
- **Operator spacing.** Set half an en between conjunctive or predicative
  signs and their neighbors, equivalent to 8 raster units at principal size
  or 6 at index size.
- **Delimiters and limits.** At each design size, use the smaller parentheses,
  integrals, and radicals for single lines and the larger ones for lines with
  built-up fractions. At normal size, place sum and integral limits 20 raster
  units above or below a single line, or 30 for a line with built-up fractions.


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

### Applying the math layout rules

- **Script glyphs.** Serif uses the same original Complex index glyph in both
  OpenType `ssty` positions. The generator aligns the index outlines on source
  baseline y=6 and pre-scales their coordinates, advances, and strokes by the
  reciprocal of the first-level script scale. Serif currently uses 80% for
  both levels, so both reproduce the native index dimensions. If the scales
  differ, nested glyphs render at the ratio of the two scales. Only glyphs
  with an `ssty` mapping get a source index drawing. See
  [Serif's math settings](../fonts/serif.ini) and [the generator](../scripts/makefont.py).
- **Script placement.** Serif converts the 10-unit center-line rise into a
  13-unit baseline rise using the principal and index baselines at y=9 and
  y=6. The 10-unit center-line drop similarly gives a 7-unit subscript
  baseline drop. Serif allows half a stroke of ink below the superscript
  baseline and adds a two-unit upper-right math kern on italic Latin bases.
  The engine can increase either shift for clearance. Return spacing after
  a subscript still depends on the typesetter. Upright Sans uses the same
  center offsets, with its script baseline and stroke scaled from the
  principal glyphs instead of taken from the Complex index drawings.
- **Display fractions.** In Sans and Serif, the principal source center y=0 is 9
  raster units above the baseline, at the math axis. The bar is also on that
  axis. For principal-size operands the two baseline shifts thus follow
  Hershey's 24-unit center offsets. At 1,024 font units per 32-unit em, each
  shift is 768 font units. OpenType's separate ink-gap fields set minimum
  clearance and can move tall operands farther from the bar.
- **Case fractions and limits.** The 12-unit case-fraction center offsets
  give a 15-unit numerator rise and a 9-unit denominator drop. OpenType
  applies those settings to non-display fractions generally. Sans computes
  the equivalent shifts using its scaled principal glyphs. Both faces
  converts the 20-unit limit offsets to minimum clearances relative to
  the ink edges of the single-line integral. Those minimums apply to all
  operators. The compositor controls when to use the 30-unit layout.
- **Rule thickness.** A static OpenType MATH table supplies one
  `FractionRuleThickness` for all fraction styles. Serif sets it from the
  principal drawing stroke width. TeX scales the rule with the math style,
  independently of the compensated index outlines. See the
  [OpenType MATH specification](https://learn.microsoft.com/en-us/typography/opentype/spec/math#mathconstants-table).

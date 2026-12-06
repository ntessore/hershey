# Hershey glyph design

This reference summarizes the design and typesetting rules in the reports.
Block quotations retain the reports' wording with line wrapping and spacing
normalized. Page numbers refer to the printed reports.

## Glyph design

The following 1967 references are to *Calligraphy for Computers*.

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
American Type Founders face, and the German Gothic from Fraktur.

### Discussion, p. 27 — Visual judgment

> The primary criterion for a choice between character designs is based on
> what looks best. Attempts to apply mathematical rules have not been entirely
> adequate.

The following 1969 references are to *FORTRAN IV Programming for Cartography
and Typography*.

### Introduction, p. 2 — The design grid and the printing device

Hershey distinguishes the abstract design raster from the printer's actual
raster. The centerlines were designed for a stroke one abstract raster unit
wide at half intensity. At the printer, the half-intensity stroke occupied two
or more actual raster units.

### Character spacing, pp. 9–12

- **Design sizes.** The principal capitals span 21 raster units between serif
  centerlines, with an em of 32. Index capitals span 13 units. Hershey gives the
  index em as 20 here (p. 10). Wolcott and Hilsenrath give 21 in 1976 (§4.1).
  The capital heights agree. The 1967 report (p. 13) cites 10-point principal
  type and 6-point index type as its printing model.
- **Optical side bearings.** Set clearance by the outer contour. A recessed
  side can have a smaller bearing than a straight side while leaving the same
  apparent space. Hershey gives H and I the same clearance, then uses
  successively smaller clearances for X and for Y or V (p. 10).
- **Spacing proofs.** Calibrate against HH and match OO by eye. Test a symbol
  in a string such as `HH+HH` and examine difficult words such as NAVAL and
  TILTING alongside those controls. Pangrams show the repertoire, while the
  targeted specimens expose spacing problems. Gothic capitals are intended
  as initials (p. 11).

The following 1976 references are to *A Contribution to Computer Typesetting
Techniques*.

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

## Font implementation

These rules concern the glyph repertoire, character metrics, and default
positioning that a font can supply.

- **Design sizes and advances.** Preserve the distinct principal and index
  drawings and their proportions on the common raster. Use the character-block
  boundaries to establish advances and optical bearings. The normal space is
  one en of the relevant size (1967, pp. 11–14; 1969, pp. 9–11; 1976, §4.1).
- **Serif separation.** Hershey gives a minimum of **2 raster units** between
  principal-size serifs and allows index-size serifs to touch (1969, p. 11).
  The report does not specify the measurement endpoints. The original Roman
  `VV` illustrates the centerline reading. Each principal-size `V` advances
  20 units and spans 18 units between its outer serif endpoints, leaving
  2 units between the facing stroke paths. The index-size `V` advances and
  spans 14 units, so the facing paths meet.
- **Math repertoire and variants.** Supply the same index drawings for
  superscripts and subscripts. Supply the small and large forms of
  parentheses, integrals, and radicals at both the principal and index
  sizes (1969, pp. 9, 12, 15–16).
- **Math positioning defaults.** The script center is 10 raster units above
  or below the principal center. In a principal-size case fraction, the
  index numerals are raised or lowered by 12 raster units. Built-up fraction
  operands are centered 24 raster units above and below the bar. These
  dimensions describe the original layout geometry (1969, pp. 12, 15–16).
- **Subscript exit spacing.** OpenType MathKern positions a script relative
  to its base. It cannot add space between a subscript and the next
  principal-level character. The MATH table's `SpaceAfterScript` applies
  after both subscripts and superscripts.
- **Ligatures.** Supply both ligatures and their component letters so the
  typesetter can override automatic substitution (1969, p. 13).

### Wolcott and Hilsenrath (1976), §§4.1–4.2, p. 5 — Coordinates, widths, and stroke breaks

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

## Typesetting rules

These rules depend on the role of the material, its neighbors, or its
position on the page (Hershey 1969, pp. 9–16).

- **Flush-left alignment.** Place the left edge of the first character
  block on the margin. That edge is the glyph's recorded left boundary.
  The first visible stroke can fall at a different distance from the
  margin depending on the character's side bearing (pp. 9–10).
- **Word space and leading.** The normal word space is one en, half the em.
  The nominal baseline pitch is 40 raster units at principal size and 24 at
  index size. The `IS` control lets the typesetter increase or decrease
  interline spacing. Hershey gives no numerical limits for the adjustment.
  His math examples allow 48 units for a normal-size line and 24 for an
  index-size line without scripts (pp. 9–10, 12, 15).
- **Ligature selection.** The typesetter can override automatic ligature
  substitution through a variant control (p. 13).
- **Script placement.** The `SB` and `SP` controls select the same index
  drawings and move the line to subscript or superscript level. Place those
  line centers 10 raster units below or above the principal center (pp. 9,
  12). Insert 2 raster units before the next character when moving from the
  principal level to a superscript or from a subscript back to the principal
  level. Hershey mentions italic slant as part of the rationale and states
  the rule for every such transition, which includes upright math (p. 11).
  The typesetting engine must insert the 2 units when returning from a
  subscript to the principal level because the font has no rule for that
  transition.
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
  signs and their neighbors. Hershey gives 8 raster units per side at
  principal size and 6 at index size (p. 15). In TeX, an em of the current
  math style is 18 mu. At principal size, a fixed `\medmuskip=4.5mu`
  gives binary operators half an en per side, or 8 of the 32 raster
  units in the em. TeX usually suppresses automatic binary-operator
  spacing in scripts, so the 6-unit index rule requires separate
  typesetting.
- **Delimiters and limits.** At each design size, use the smaller parentheses,
  integrals, and radicals for single lines and the larger ones for lines with
  built-up fractions. The report gives this size-selection rule without a
  numerical clearance between the radical bar and the expression beneath it.
  At normal size, place sum and integral limits 20 raster units above or below
  a single line, or 30 for a line with built-up fractions.
- **Display placement and page breaks.** Adjust the white space around displays
  as needed to keep each equation within the page. Assemble and align the
  parts of a formula before drawing fraction bars and other rules. Set the
  complete expression flush left, flush right, or centered according to its
  intended placement (pp. 13, 16).

## Reports

- A. V. Hershey (1967), *Calligraphy for Computers*, Naval Weapons Laboratory
  Report 2101. [Digitized report](https://books.google.com/books?id=qFFCAAAAIAAJ)
- A. V. Hershey (1969), *FORTRAN IV Programming for Cartography and Typography*,
  Naval Weapons Laboratory Technical Report TR-2339, AD703220.
- N. M. Wolcott and J. Hilsenrath (1976), *A Contribution to Computer
  Typesetting Techniques*, NBS Special Publication 424.
  [Digitized report](https://books.google.com/books?id=8DOGhKjPAqEC)

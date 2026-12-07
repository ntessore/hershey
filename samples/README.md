# Hershey specimens

Run `make -C samples` from the repository root to build the reproductions and
comparisons in `samples/generated/`. LuaLaTeX writes intermediate PDFs to
`samples/build/` for Poppler to render.

The standalone TeX documents reproduce the content of Figures 4, 5, 7, and 8
from Wolcott and Hilsenrath's *A Contribution to Computer Typesetting
techniques* (NBS SP 424, 1976), printed pages 12, 13, 16, and 17. Their text
widths come from the interior of each scan, scaled so the measured cap height
corresponds to Hershey Serif at the default 10 pt size. For Figure 7 the
measurement uses the Complex Roman row. LuaLaTeX handles line breaking, spacing,
and equations using the current Hershey fonts. Missing characters appear as
warnings in the figure logs under `samples/build/`.

Build an individual plate with `make -C samples figure4` (or `figure5`,
`figure7`, `figure8`). These targets generate the required fonts from the
existing `fonts/*.ini` definitions using FontForge with Python scripting. They
share the `fonts/ttf/` output directory with `make fonts`.
Figures 4, 5, and 7 also use `unicode-math`. Figure 7 uses the Complex faces for
the index-size rows and the dedicated Gothic faces for the three Gothic rows.

Figure 4 loads [`hershey.sty`](hershey.sty) for principal- and index-size
operator spacing. It defines its own `hequation` environment with explicit
above- and below-display skips. The package also provides `\hfrac` for built-up
fractions, `\hcasefrac` for case fractions, `\habbr` for roman abbreviations,
and `\hsubscript{base}{index}` for a subscript followed by a return to the
principal line. Use `\hparens*{formula}` and
`\hlimits*{operator}{upper}{lower}` for lines containing built-up fractions,
or the unstarred forms for single lines. `\hersheytextlayout` selects the
nominal prose word space and baseline pitch.

The comparison is also available as `make -C samples compare`. For Figure 7,
the build renders the PDF to [`generated/figure7.png`](generated/figure7.png)
and compares it with `original/figure7.png` to produce
[`generated/figure7.diff.png`](generated/figure7.diff.png). The build uses
`pdftoppm` (Poppler) and Python 3 with Pillow. Set `PYTHON` when running make
to select an interpreter with Pillow installed. The 288 dpi reference crops
from the 1976 report are in `samples/original/` and include the
printed frames, or the bottom rule and surrounding margin for Figure 8.
The PDF is rendered at the original scan width with its aspect ratio
preserved. The two layers align at the upper-left corner of the full page,
including its margins. Scan ink is red, typeset ink is blue,
and overlapping ink is dark. The typeset layer uses the PDF as rendered,
including any missing glyphs or font substitutions.

In a sandbox where LuaLaTeX cannot write its usual font cache, set
`TEXMFVAR` to a writable directory. If LuaLaTeX also rejects the active locale,
set `LC_ALL` to an installed UTF-8 locale. For example, on macOS:

```sh
mkdir -p samples/build/texmf-var
LC_ALL=en_US.UTF-8 TEXMFVAR="$PWD/samples/build/texmf-var" make -C samples
```

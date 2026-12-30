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

Figure 4 loads [`hershey.sty`](hershey.sty) to select Hershey Serif for text
and math and to set the nominal operator spacing and baseline
pitch. The package works with LuaLaTeX and XeLaTeX and loads `unicode-math`
internally with TeX math styling (`math-style=TeX`). In math, `\mathbf`
uses the Hershey math font's bold symbols (`mathbf=sym`).

```latex
\usepackage[path=../fonts/ttf,weight=Medium,bold-weight=Bold,original]{hershey}
```

Omit `path` to use installed Hershey Serif fonts. An explicit path is
relative to the compilation working directory unless it is absolute, and the
trailing slash is optional. The default weights are `Regular` and `Bold`.
Use the case-sensitive weight suffixes of the Hershey Serif fonts. The two
weights apply to both text and the normal and bold math versions.

The `original` option activates `ss02` and restores the 16-unit interword
glue used in the historical specimens. Omit it to use the 12-unit space,
short hyphen, and new number sign. If loading the fonts directly through
`fontspec`, use `RawFeature=+ss02` and add `WordSpace=1.333333` with LuaLaTeX's
default renderer.

Run `make -C samples punctuation` for a side-by-side proof of both settings
at 9.2 pt against Computer Modern at 10 pt in `samples/build/punctuation.pdf`.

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

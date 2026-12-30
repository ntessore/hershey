LUALATEX ?= lualatex
FONTFORGE ?= fontforge
PDFTOPPM ?= pdftoppm
PYTHON ?= python3
LATEX_FLAGS = -halt-on-error -interaction=nonstopmode -output-directory=build
OUT = generated
TTF_DIR = ../fonts/ttf
GLYPHS = $(wildcard ../glyphs/*.ini)

FIGURES = figure4 figure5 figure7 figure8
FIGURE_PDFS = $(addprefix build/,$(addsuffix .pdf,$(FIGURES)))
REPROS = $(addprefix $(OUT)/,$(addsuffix .png,$(FIGURES)))
DIFFS = $(addprefix $(OUT)/,$(addsuffix .diff.png,$(FIGURES)))

.PHONY: all $(FIGURES) compare punctuation
all: compare
$(FIGURES): %: $(OUT)/%.diff.png
compare: $(DIFFS)
punctuation: build/punctuation.pdf

build $(OUT) $(TTF_DIR):
	mkdir -p $@

$(FIGURE_PDFS) build/punctuation.pdf: build/%.pdf: %.tex | build
	$(LUALATEX) $(LATEX_FLAGS) $<

build/figure4.pdf: hershey.sty $(TTF_DIR)/HersheySerif-Medium.ttf $(TTF_DIR)/HersheySerif-Bold.ttf
build/figure5.pdf: $(TTF_DIR)/HersheySerif-Regular.ttf $(TTF_DIR)/HersheySerif-Bold.ttf
build/figure7.pdf: $(TTF_DIR)/HersheySans-Regular.ttf $(TTF_DIR)/HersheySansDisplay-Regular.ttf $(TTF_DIR)/HersheySerif-Regular.ttf $(TTF_DIR)/HersheySerif-Italic.ttf $(TTF_DIR)/HersheySerifDisplay-Regular.ttf $(TTF_DIR)/HersheySerifDisplay-Italic.ttf \
  $(TTF_DIR)/HersheyGothicEnglish-Regular.ttf $(TTF_DIR)/HersheyGothicGerman-Regular.ttf $(TTF_DIR)/HersheyGothicItalian-Regular.ttf
build/figure8.pdf: $(TTF_DIR)/HersheySerif-Medium.ttf $(TTF_DIR)/HersheySerif-Italic.ttf $(TTF_DIR)/HersheySerifDisplay-Italic.ttf
build/punctuation.pdf: $(TTF_DIR)/HersheySans-Regular.ttf $(TTF_DIR)/HersheySansDisplay-Regular.ttf $(TTF_DIR)/HersheySerif-Regular.ttf $(TTF_DIR)/HersheySerif-Italic.ttf $(TTF_DIR)/HersheySerifDisplay-Regular.ttf $(TTF_DIR)/HersheySerifDisplay-Italic.ttf \
  $(TTF_DIR)/HersheyGothicEnglish-Regular.ttf $(TTF_DIR)/HersheyGothicGerman-Regular.ttf $(TTF_DIR)/HersheyGothicItalian-Regular.ttf

$(TTF_DIR)/HersheySans-Regular.ttf: ../fonts/sans.ini
$(TTF_DIR)/HersheySansDisplay-Regular.ttf: ../fonts/sans-display.ini
$(TTF_DIR)/HersheySerif-Regular.ttf $(TTF_DIR)/HersheySerif-Medium.ttf $(TTF_DIR)/HersheySerif-Bold.ttf: ../fonts/serif.ini
$(TTF_DIR)/HersheySerif-Italic.ttf: ../fonts/serif-italic.ini
$(TTF_DIR)/HersheySerifDisplay-Regular.ttf: ../fonts/serif-display.ini
$(TTF_DIR)/HersheySerifDisplay-Italic.ttf: ../fonts/serif-display-italic.ini
$(TTF_DIR)/HersheyGothicEnglish-Regular.ttf: ../fonts/gothic-english.ini
$(TTF_DIR)/HersheyGothicGerman-Regular.ttf: ../fonts/gothic-german.ini
$(TTF_DIR)/HersheyGothicItalian-Regular.ttf: ../fonts/gothic-italian.ini
$(TTF_DIR)/HersheySans-Regular.ttf $(TTF_DIR)/HersheySansDisplay-Regular.ttf \
$(TTF_DIR)/HersheySerif-Regular.ttf $(TTF_DIR)/HersheySerif-Medium.ttf $(TTF_DIR)/HersheySerif-Bold.ttf $(TTF_DIR)/HersheySerif-Italic.ttf \
$(TTF_DIR)/HersheySerifDisplay-Regular.ttf $(TTF_DIR)/HersheySerifDisplay-Italic.ttf \
$(TTF_DIR)/HersheyGothicEnglish-Regular.ttf $(TTF_DIR)/HersheyGothicGerman-Regular.ttf $(TTF_DIR)/HersheyGothicItalian-Regular.ttf: ../scripts/makefont.py ../LICENSE $(GLYPHS) | $(TTF_DIR)
	cd .. && $(FONTFORGE) -lang=py -script scripts/makefont.py $(patsubst ../%,%,$(filter ../fonts/%.ini,$^)) \
	  -w $(if $(filter %-Bold.ttf,$@),Bold,$(if $(filter %-Medium.ttf,$@),Medium,Regular)) -P $(patsubst ../%,%,$(TTF_DIR))

$(REPROS): $(OUT)/%.png: build/%.pdf original/%.png Makefile | $(OUT)
	width=$$("$(PYTHON)" -c 'import sys; from PIL import Image; print(Image.open(sys.argv[1]).width)' "$(word 2,$^)") && \
	  tmp=$$(mktemp -d) && \
	  trap 'rm -f "$$tmp/page.png"; rmdir "$$tmp"' EXIT && \
	  "$(PDFTOPPM)" -scale-to-x "$$((4 * width))" -scale-to-y -1 -f 1 -l 1 -singlefile -gray -png "$<" "$$tmp/page" && \
	  "$(PYTHON)" -c 'import sys; from PIL import Image; image = Image.open(sys.argv[1]); dpi = tuple(value / 4 for value in image.info["dpi"]); image.reduce(4).save(sys.argv[2], dpi=dpi)' "$$tmp/page.png" "$@"

$(DIFFS): $(OUT)/%.diff.png: original/%.png $(OUT)/%.png diff.py Makefile
	"$(PYTHON)" diff.py "$<" "$(word 2,$^)" "$@"

FONTFORGE = fontforge
FONTIMAGE = fontimage

FONTIMAGE_FLAGS ?= --pixelsize 150

FONT_FAMILIES = sans sans-display serif serif-display serif-italic serif-display-italic

FONTS = \
	HersheySans-ExtraLight \
	HersheySans-Light \
	HersheySans-Regular \
	HersheySans-Medium \
	HersheySans-SemiBold \
	HersheySans-Bold \
	HersheySans-Black \
	HersheySansDisplay-Regular \
	HersheySansDisplay-Medium \
	HersheySansDisplay-SemiBold \
	HersheySansDisplay-Bold \
	HersheySansDisplay-Black \
	HersheySerif-Regular \
	HersheySerif-Medium \
	HersheySerif-SemiBold \
	HersheySerif-Bold \
	HersheySerif-Black \
	HersheySerifDisplay-Regular \
	HersheySerifDisplay-Medium \
	HersheySerif-Italic \
	HersheySerif-MediumItalic \
	HersheySerif-SemiBoldItalic \
	HersheySerif-BoldItalic \
	HersheySerif-BlackItalic \
	HersheySerifDisplay-Italic \
	HersheySerifDisplay-MediumItalic

.PHONY: help fonts fontimages $(FONT_FAMILIES)

help:
	@echo 'Run `make TARGET` with a specific target:'
	@echo '  help          show this help'
	@echo '  fonts         generate all TrueType fonts in fonts/ttf/'
	@echo '  fontimages    generate font images in figures/fonts/'
	@echo '  Individual font targets: $(FONT_FAMILIES)'

fonts: $(FONT_FAMILIES)

fontimages: $(addprefix figures/fonts/,$(addsuffix .png,$(FONTS)))

figures/fonts/%.png: fonts/ttf/%.ttf
	$(FONTIMAGE) $(FONTIMAGE_FLAGS) -o $@ $<

$(FONT_FAMILIES): %: fonts/%.ini scripts/makefont.py LICENSE $(wildcard glyphs/*.ini)
	mkdir -p fonts/ttf
	$(FONTFORGE) -script scripts/makefont.py -P fonts/ttf $<


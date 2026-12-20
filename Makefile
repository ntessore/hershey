FONTFORGE = fontforge
FONTIMAGE = fontimage
FONT_FORMAT ?= ttf
FONT_VERSION ?=

FONTIMAGE_FLAGS ?= --pixelsize 150

FONT_FAMILIES = sans sans-display serif serif-display serif-italic serif-display-italic \
	gothic-german gothic-english gothic-italian

FONTS = \
	HersheySans-ExtraLight \
	HersheySans-Light \
	HersheySans-Regular \
	HersheySans-Medium \
	HersheySans-SemiBold \
	HersheySans-Bold \
	HersheySans-ExtraBold \
	HersheySans-Black \
	HersheySansDisplay-Light \
	HersheySansDisplay-Regular \
	HersheySansDisplay-Medium \
	HersheySansDisplay-SemiBold \
	HersheySansDisplay-Bold \
	HersheySansDisplay-ExtraBold \
	HersheySansDisplay-Black \
	HersheySerif-Light \
	HersheySerif-Regular \
	HersheySerif-Medium \
	HersheySerif-SemiBold \
	HersheySerif-Bold \
	HersheySerif-ExtraBold \
	HersheySerif-Black \
	HersheySerifDisplay-Light \
	HersheySerifDisplay-Regular \
	HersheySerifDisplay-Medium \
	HersheySerifDisplay-SemiBold \
	HersheySerifDisplay-Bold \
	HersheySerifDisplay-ExtraBold \
	HersheySerifDisplay-Black \
	HersheySerif-LightItalic \
	HersheySerif-Italic \
	HersheySerif-MediumItalic \
	HersheySerif-SemiBoldItalic \
	HersheySerif-BoldItalic \
	HersheySerif-ExtraBoldItalic \
	HersheySerif-BlackItalic \
	HersheySerifDisplay-LightItalic \
	HersheySerifDisplay-Italic \
	HersheySerifDisplay-MediumItalic \
	HersheySerifDisplay-SemiBoldItalic \
	HersheySerifDisplay-BoldItalic \
	HersheySerifDisplay-ExtraBoldItalic \
	HersheySerifDisplay-BlackItalic \
	HersheyGothicGerman-Regular \
	HersheyGothicEnglish-Regular \
	HersheyGothicItalian-Regular

.PHONY: help fonts fontimages $(FONT_FAMILIES)

help:
	@echo 'Run `make TARGET` with a specific target:'
	@echo '  help          show this help'
	@echo '  fonts         generate all TrueType fonts in fonts/ttf/'
	@echo '                set FONT_FORMAT=otf for OpenType fonts in fonts/otf/'
	@echo '  fontimages    generate font images in figures/fonts/'
	@echo '  Individual font targets: $(FONT_FAMILIES)'

fonts: $(FONT_FAMILIES)

fontimages: $(addprefix figures/fonts/,$(addsuffix .png,$(FONTS)))

figures/fonts/%.png: fonts/ttf/%.ttf
	$(FONTIMAGE) $(FONTIMAGE_FLAGS) -o $@ $<

$(FONT_FAMILIES): %: fonts/%.ini scripts/makefont.py scripts/_glyphs.py LICENSE $(wildcard glyphs/*.ini)
	mkdir -p fonts/$(FONT_FORMAT)
	$(FONTFORGE) -script scripts/makefont.py -f $(FONT_FORMAT) -P fonts/$(FONT_FORMAT) $(if $(FONT_VERSION),--version "$(FONT_VERSION)") $<


FONTFORGE = fontforge
FONTIMAGE = fontimage

FONTS = \
	HersheySans-Thin \
	HersheySans-Light \
	HersheySans-Regular \
	HersheySans-Medium \
	HersheySans-SemiBold \
	HersheySans-Bold \
	HersheySans-Black \

.PHONY: help fontimages

help:
	@echo 'Run `make TARGET` with a specific target:'
	@echo '  help          show this help'
	@echo '  fontimages    generate font images in figures/fonts/'

fontimages: $(addprefix figures/fonts/,$(addsuffix .png,$(FONTS)))

figures/fonts/%.png: fonts/ttf/%.ttf
	$(FONTIMAGE) $(FONTIMAGE_FLAGS) -o $@ $<

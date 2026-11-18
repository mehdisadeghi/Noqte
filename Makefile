UV ?= uv
FONTFORGE ?= fontforge
HB_VIEW ?= hb-view
TOOLS_PYTHON ?= 3.12
FONTTOOLS_PACKAGE ?= fonttools[woff]==4.63.0
FONTBAKERY_PACKAGE ?= fontbakery==1.1.0
OTS_PACKAGE ?= opentype-sanitizer==9.2.0
FONT_SOURCE := noqte.sfd
FONT_OUTPUTS := noqte.ttf noqte.woff noqte.woff2
SPECIMEN_TEXT := specimen.txt
ASCII_GLYPH_MODEL := noqte.glyphs.json
FIGFONT := noqte.flf
PYTHON ?= python3

.PHONY: all build ascii-font proof watch clean add-deps inspect-deps

all: build

build: $(FONT_OUTPUTS)

ascii-font: $(FIGFONT)

$(ASCII_GLYPH_MODEL): noqte.ttf tools/generate_ascii_glyphs.py
	$(FONTFORGE) -quiet -lang=py -script tools/generate_ascii_glyphs.py \
		$< $@

$(FIGFONT): $(ASCII_GLYPH_MODEL) tools/export_figfont.py
	$(PYTHON) tools/export_figfont.py $< $@

noqte.ttf: $(FONT_SOURCE)
	$(FONTFORGE) -quiet -lang ff -c "Open(\"$<\",1);Generate(\"$@\")"

noqte.woff: $(FONT_SOURCE)
	$(FONTFORGE) -quiet -lang ff -c "Open(\"$<\",1);Generate(\"$@\")"

noqte.woff2: $(FONT_SOURCE)
	$(FONTFORGE) -quiet -lang ff -c "Open(\"$<\",1);Generate(\"$@\")"

noqte.tar.gz: noqte.ttf noqte.woff noqte.woff2 noqte.png $(FIGFONT) $(ASCII_GLYPH_MODEL)
	tar czf noqte.tar.gz noqte.ttf noqte.woff noqte.woff2 glyphs.png \
		$(FIGFONT) $(ASCII_GLYPH_MODEL) noqte.sh \
		tools/render_ascii_text.py tools/generate_ascii_glyphs.py \
		tools/export_figfont.py tools/build_ascii_font.sh

proof: glyphs.png

glyphs.png: noqte.ttf $(SPECIMEN_TEXT)
	@command -v "$(HB_VIEW)" >/dev/null 2>&1 || { \
		echo "hb-view is required; install the HarfBuzz command-line tools" >&2; \
		exit 1; \
	}
	$(HB_VIEW) --shapers=ot --font-size=50 --line-space=20 --margin=20 \
		--background=000000 --foreground=ff9900 --output-format=png \
		--output-file="$@" --text-file="$(SPECIMEN_TEXT)" "$<"

watch:
	./build.sh

add-deps:
	@command -v "$(UV)" >/dev/null 2>&1 || { \
		echo "uv is required; install it from https://docs.astral.sh/uv/" >&2; \
		exit 1; \
	}
	$(UV) tool install --force --python "$(TOOLS_PYTHON)" "$(FONTTOOLS_PACKAGE)"
	$(UV) tool install --force --python "$(TOOLS_PYTHON)" \
		--with "$(OTS_PACKAGE)" "$(FONTBAKERY_PACKAGE)"

inspect-deps:
	@status=0; \
	for tool in ttx fontbakery; do \
		path=$$(command -v "$$tool" 2>/dev/null || true); \
		if [ -z "$$path" ]; then \
			printf '%-14s %s\n' "$$tool" "MISSING"; \
			status=1; \
		else \
			printf '%-14s %s\n' "$$tool" "$$path"; \
			"$$tool" --version || status=1; \
		fi; \
	done; \
	tool_dir=$$("$(UV)" tool dir 2>/dev/null || true); \
	ots_python="$$tool_dir/fontbakery/bin/python"; \
	if [ ! -x "$$ots_python" ]; then \
		printf '%-14s %s\n' "ots-sanitize" "MISSING"; \
		status=1; \
	else \
		ots_path=$$("$$ots_python" -c 'import ots; print(ots.OTS_SANITIZE)' 2>/dev/null || true); \
		if [ -z "$$ots_path" ] || [ ! -x "$$ots_path" ]; then \
			printf '%-14s %s\n' "ots-sanitize" "MISSING"; \
			status=1; \
		else \
			printf '%-14s %s\n' "ots-sanitize" "$$ots_path"; \
			"$$ots_python" -m ots --version || status=1; \
		fi; \
	fi; \
	exit $$status

clean:
	rm -f $(FONT_OUTPUTS) $(ASCII_GLYPH_MODEL) $(FIGFONT) noqte.tar.gz

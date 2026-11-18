#!/bin/sh

set -eu

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    printf '%s\n' 'Usage: build_ascii_font.sh FONT [OUTPUT_PREFIX]' >&2
    exit 2
fi

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
font=$1
prefix=${2:-${font%.*}}
fontforge_bin=${FONTFORGE:-fontforge}
python_bin=${PYTHON:-python3}

"$fontforge_bin" -quiet -lang=py -script \
    "$script_dir/generate_ascii_glyphs.py" \
    "$font" "$prefix.glyphs.json"
"$python_bin" "$script_dir/export_figfont.py" \
    "$prefix.glyphs.json" "$prefix.flf"

printf 'Generated %s and %s\n' "$prefix.glyphs.json" "$prefix.flf"

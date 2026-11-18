#!/bin/bash

set -euo pipefail

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
default_font="$script_dir/noqte.ttf"
default_model="$script_dir/noqte.glyphs.json"
default_figfont="$script_dir/noqte.flf"
figlet_bin=${FIGLET:-figlet}
hb_shape_bin=${HB_SHAPE:-hb-shape}
hb_view_bin=${HB_VIEW:-hb-view}
magick_bin=${MAGICK:-magick}
fontforge_bin=${FONTFORGE:-fontforge}
python_bin=${PYTHON:-python3}
em_rows=10
render_mode=auto
backend=native
height=10
corners=auto
x_scale=2
threshold=65
custom_generation=0
fonts=()

usage() {
    cat >&2 <<'EOF'
Usage: noqte.sh [OPTIONS] <text>

Options:
  -f, --font FONT       TTF/OTF to use; repeat to compare fonts
      --backend NAME    native (default) or figlet
      --height ROWS     native output height (default: 10)
      --x-scale N       native columns per bitmap cell (default: 2)
      --threshold N     native black threshold, 1-99 (default: 65)
      --corners STYLE   auto, square, or smooth (default: auto)
      --em-rows ROWS    ASCII rows per em when generating (default: 10)
      --render-mode M   auto, contours, or filled-outline (default: auto)
  -h, --help            Show this help

Examples:
  noqte.sh 'سلام'
  noqte.sh --font Vazirmatn-Regular.ttf 'سلام'
  noqte.sh -f noqte.ttf -f Vazirmatn-Regular.ttf 'سلام'
  noqte.sh --backend figlet 'سلام'
EOF
}

while (($#)); do
    case $1 in
        -f|--font)
            (($# >= 2)) || { usage; exit 2; }
            fonts+=("$2")
            shift 2
            ;;
        --em-rows)
            (($# >= 2)) || { usage; exit 2; }
            em_rows=$2
            custom_generation=1
            shift 2
            ;;
        --backend)
            (($# >= 2)) || { usage; exit 2; }
            backend=$2
            shift 2
            ;;
        --height)
            (($# >= 2)) || { usage; exit 2; }
            height=$2
            shift 2
            ;;
        --x-scale)
            (($# >= 2)) || { usage; exit 2; }
            x_scale=$2
            shift 2
            ;;
        --threshold)
            (($# >= 2)) || { usage; exit 2; }
            threshold=$2
            shift 2
            ;;
        --corners)
            (($# >= 2)) || { usage; exit 2; }
            corners=$2
            shift 2
            ;;
        --render-mode)
            (($# >= 2)) || { usage; exit 2; }
            render_mode=$2
            custom_generation=1
            shift 2
            ;;
        --)
            shift
            break
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        -*)
            printf 'noqte.sh: unknown option: %s\n' "$1" >&2
            usage
            exit 2
            ;;
        *)
            break
            ;;
    esac
done

(($#)) || { usage; exit 2; }
text=$*
((${#fonts[@]})) || fonts+=("$default_font")

case $backend in
    native)
        required_commands=("$hb_view_bin" "$magick_bin" "$python_bin")
        ;;
    figlet)
        required_commands=("$figlet_bin" "$hb_shape_bin" jq "$python_bin")
        ;;
    *)
        printf 'noqte.sh: invalid backend: %s\n' "$backend" >&2
        exit 2
        ;;
esac

for command_name in "${required_commands[@]}"; do
    command -v "$command_name" >/dev/null 2>&1 || {
        printf 'noqte.sh: required command not found: %s\n' "$command_name" >&2
        exit 127
    }
done

temporary_dir=
cleanup() {
    if [[ -n $temporary_dir && -d $temporary_dir ]]; then
        rm -rf -- "$temporary_dir"
    fi
}
trap cleanup EXIT HUP INT TERM

render_figlet() {
    local font=$1
    local model=$2
    local figfont=$3
    local shaped encoded

    shaped=$("$hb_shape_bin" --shapers=ot --output-format=json "$font" "$text")
    encoded=$(
        jq -nr \
            --slurpfile model "$model" \
            --argjson shaped "$shaped" '
                (reduce $model[0].glyphs[] as $glyph
                    ({}; .[$glyph.name] = $glyph.pua)) as $transport
                | [$shaped[]
                    | ($transport[.g]
                        // error("shaped glyph is absent from model: " + .g))]
                | implode
            '
    )
    # HarfBuzz emits Arabic glyphs in visual order. PUA characters are neutral,
    # so FIGlet must preserve the sequence from left to right.
    printf '%s' "$encoded" | "$figlet_bin" -C utf8 -L -k -f "$figfont"
}

render_native() {
    local font=$1
    local corner_style=$corners
    local font_directory font_absolute
    font_directory=$(CDPATH= cd -- "$(dirname -- "$font")" && pwd)
    font_absolute="$font_directory/$(basename "$font")"
    if [[ $corner_style == auto ]]; then
        if [[ $font_absolute == "$default_font" ]]; then
            corner_style=square
        else
            corner_style=smooth
        fi
    fi
    "$python_bin" "$script_dir/tools/render_ascii_text.py" \
        --font "$font" \
        --height "$height" \
        --x-scale "$x_scale" \
        --threshold "$threshold" \
        --corners "$corner_style" \
        --hb-view "$hb_view_bin" \
        --magick "$magick_bin" \
        "$text"
}

font_count=${#fonts[@]}
font_index=0
for font in "${fonts[@]}"; do
    [[ -f $font ]] || {
        printf 'noqte.sh: font not found: %s\n' "$font" >&2
        exit 1
    }
    if ((font_count > 1)); then
        printf '== %s ==\n' "$(basename "$font")"
    fi

    if [[ $backend == native ]]; then
        render_native "$font"
        ((font_index += 1))
        continue
    fi

    model=$default_model
    figfont=$default_figfont
    if [[ $font != "$default_font" || $custom_generation -eq 1 ]]; then
        command -v "$fontforge_bin" >/dev/null 2>&1 || {
            printf 'noqte.sh: required command not found: %s\n' "$fontforge_bin" >&2
            exit 127
        }
        if [[ -z $temporary_dir ]]; then
            temporary_dir=$(mktemp -d "${TMPDIR:-/tmp}/noqte-ascii.XXXXXX")
        fi
        prefix="$temporary_dir/font-$font_index"
        generation_log="$prefix.fontforge.log"
        if ! "$fontforge_bin" -quiet -lang=py -script \
            "$script_dir/tools/generate_ascii_glyphs.py" \
            --em-rows "$em_rows" --render-mode "$render_mode" \
            "$font" "$prefix.glyphs.json" \
            >"$generation_log" 2>&1; then
            sed -n '1,200p' "$generation_log" >&2
            exit 1
        fi
        "$python_bin" "$script_dir/tools/export_figfont.py" \
            "$prefix.glyphs.json" "$prefix.flf"
        model="$prefix.glyphs.json"
        figfont="$prefix.flf"
    fi

    render_figlet "$font" "$model" "$figfont"
    ((font_index += 1))
done

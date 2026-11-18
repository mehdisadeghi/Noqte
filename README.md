# Noqte
A fun, minimalistic Persian pixel font.
![](noqte.png)

## Introduction
I made this font in a week from scratch in order to use it in my game. The em-height is 1024 points. Each glyph is made of 100x100 points squares. There are some exceptions, sadly, mainly for designing diacritics. Those might be removed in a final version, however. For those at moment another square size is used which is 75% of the base square, i.e. 75x75 points.

I have made a few design choices and tried to remain consistent as much as possible:
- There is no left bearing anywhere
- All initial glyphs have one block right bearing (100 points empty space to the right)
- Important: medial forms have no bearing to the right. I assumed that other initial or medial glyph should consider this and add blocks to the left if necessary
- The bottom left block on each initial glyph is empty (exceptions FEH & QAF)
- The bottom left block on each medial glyph is full

There might be some minor divergences, which is either a bug and should be fixed or is due to diacritics.

## Features
The font covers main charachters for Persian from the following Unicode blocks:
- Arabic (0600–06FF)
- Arabic Presentation Forms-A (FB50–FDFF)
- Arabic Presentation Forms-B (FE70–FEFF)
- Basic Latin (ASCII)
- Latin-1 Supplement (partial)

Moreover, Basic Latin i.e. ASCII and some suplementary letters and signs are included. I included as much as necessary to make the font usable for German and Spanish.

## Glyphs
Here is a subset of glyphs.

![](glyphs.png)

## Building
Install FontForge, then build the TTF and webfonts with:

	$ make

The generated files are `noqte.ttf`, `noqte.woff`, and `noqte.woff2`.

### FIGlet-style ASCII output

Generate the renderer-neutral ASCII glyph model and its FIGfont export with:

    $ make ascii-font

This creates:

- `noqte.glyphs.json`: generated ASCII contours, source glyph names and GIDs,
  metrics, Unicode mappings, and private-use transport code points. This is
  the backend-neutral source for future exporters.
- `noqte.flf`: a FIGfont export of that model for the current FIGlet-based
  runtime.

Print shaped Persian or Arabic text with the native whole-word renderer:

    $ ./noqte.sh 'سلام'

The native renderer uses HarfBuzz to shape and rasterize the complete joined
word, then traces its silhouette using only ASCII `_`, `|`, `/`, and `\`
characters. Use any Persian TTF/OTF by passing its path:

    $ ./noqte.sh --font /path/to/Vazirmatn-Regular.ttf 'سلام'

Repeat `--font` to compare the same shaped text. Each result is labelled:

    $ ./noqte.sh \
        --font ./noqte.ttf \
        --font /path/to/Vazirmatn-Regular.ttf \
        'سلام'

`--em-rows` controls detail and `--render-mode` can force `contours` or
`filled-outline` when generating the compatibility FIGfont. For native output,
use `--height`, `--threshold`, `--x-scale`, and `--corners`:

    $ ./noqte.sh --height 14 --threshold 65 'البرز'

Noqte automatically uses square corners. Other fonts use smoothed `/` and `\`
corners unless overridden with `--corners square`.

Native output requires `hb-view`, ImageMagick's `magick`, and Python 3.

The temporary FIGlet backend remains available for compatibility:

    $ ./noqte.sh --backend figlet 'سلام'

It requires `hb-shape`, `jq`, and `figlet`. HarfBuzz selects contextual glyphs
and ligatures, the wrapper converts their glyph IDs to private-use characters
declared in `noqte.flf`, and FIGlet lays out those pre-shaped glyphs. These
transport characters never appear in the printed output.

The ASCII contours are sampled from the source outlines on Noqte's 100-unit
design grid. To experiment with another resolution or terminal aspect ratio,
run the model generator explicitly before exporting it:

    $ fontforge -quiet -lang=py -script tools/generate_ascii_glyphs.py \
        --cell-size 100 --x-scale 2 noqte.ttf noqte.glyphs.json
    $ python3 tools/export_figfont.py noqte.glyphs.json noqte.flf

For a standalone model and FIGfont from another font:

    $ tools/build_ascii_font.sh /path/to/Vazirmatn-Regular.ttf vazirmatn-ascii

FIGlet cannot apply OpenType positioning. Contextual joining and ligatures work
through its compatibility wrapper, but combining-mark offsets and cross-glyph
outline unions remain limitations of that backend. The native renderer handles
them as part of the complete shaped text run.

The specimen requires the HarfBuzz command-line tools (`hb-view`):

	$ make proof

## Bugs
Please report them on the repository or email me. The following problems are known to me:

- There is no kerning
- Arabic mark positioning currently covers the beh and heh contextual forms;
  other base letters, general mark stacking, and Latin combining marks remain
- Lookup tables are still incomplete; see [TODO.md](TODO.md) for the tested
  release checklist

## Test
The specimen covers Persian shaping, marks, punctuation, Latin coverage, and
known edge cases. To rebuild it whenever the font source or specimen text
changes, run:

    $ make watch

The watcher uses POSIX shell utilities and can be stopped with Ctrl-C.

## Aknowledgement
Credit when credit is due. I benefited from the work of others mentioned below.

- Typography by Farshid Mesghali (تایپوگرافی اثر فرشید مثقالی): on Persian typography
- [FontForge](https://fontforge.org/): I designed everything in it
- [Design with FontForge](http://designwithfontforge.com): the FontForge book
- [pixeldroid Console](https://github.com/pixeldroid/fonts/tree/master/console): learned from their design choices
- [شروع با FontForge](http://rastikerdar.github.io/getting-started-with-fontforge/): helped me to get started with FontForge
- [How To Make a Snap-to Grid In FontForge](https://namethattech.wordpress.com/2017/03/22/how-to-make-a-snap-to-grid-in-fontforge/): helped me to make a grid of my own

# License
Copyright 2022 Mehdi Sadeghi

Licensed under the [SIL Open Font License, Version 1.1](LICENSE), with Reserved Font Name Noqte.

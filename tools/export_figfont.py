#!/usr/bin/env python3
"""Export ascii-glyph-set-v1 JSON as a FIGlet FIGfont."""

import argparse
import json
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("output")
    return parser.parse_args()


def normalized_rows(glyph, height):
    rows = glyph.get("rows", [])
    if len(rows) != height:
        raise ValueError(f"{glyph['name']}: expected {height} rows, found {len(rows)}")
    width = max(1, int(glyph.get("width", 1)), *(len(row) for row in rows))
    return [row.ljust(width) for row in rows]


def emit_glyph(handle, rows):
    for index, row in enumerate(rows):
        handle.write(row)
        handle.write("@@\n" if index == len(rows) - 1 else "@\n")


def main():
    args = parse_args()
    model = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if model.get("format") != "ascii-glyph-set-v1":
        raise SystemExit("unsupported intermediate glyph format")

    height = int(model["metrics"]["height"])
    baseline = int(model["metrics"]["baseline"])
    glyphs = model["glyphs"]
    cmap = model.get("cmap", {})
    family = model.get("font", {}).get("family", "Generated font")
    blank = ["  "] * height
    rendered = {
        glyph["name"]: normalized_rows(glyph, height) for glyph in glyphs
    }
    max_length = max(
        2,
        *(len(row) + 2 for rows in rendered.values() for row in rows),
    )
    comments = [
        f"{family} ASCII contours generated from an outline font.",
        "Source model: ascii-glyph-set-v1.",
        "Private-use code points transport shaped glyph IDs to FIGlet.",
        "Generated file; edit the source font or generator, not this file.",
    ]
    # Horizontal fitting removes only blank columns. Universal smushing can
    # overlay unrelated Arabic contextual glyphs until whole letters vanish.
    old_layout = 0
    full_layout = 64
    codetag_count = len(glyphs)

    output = Path(args.output)
    with output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(
            f"flf2a$ {height} {baseline} {max_length} {old_layout} "
            f"{len(comments)} 0 {full_layout} {codetag_count}\n"
        )
        for comment in comments:
            handle.write(comment + "\n")

        # FIGfont requires glyphs for ASCII 32 through 126 in this order.
        for codepoint in range(32, 127):
            name = cmap.get(str(codepoint))
            emit_glyph(handle, rendered.get(name, blank))

        # FIGfont v2 retains these seven mandatory slots between ASCII and
        # code-tagged glyphs for compatibility with the original format.
        for codepoint in (196, 214, 220, 228, 246, 252, 223):
            name = cmap.get(str(codepoint))
            emit_glyph(handle, rendered.get(name, blank))

        for glyph in glyphs:
            handle.write(f"{glyph['pua']} 0x{glyph['pua']:04X} {glyph['name']}\n")
            emit_glyph(handle, rendered[glyph["name"]])


if __name__ == "__main__":
    main()

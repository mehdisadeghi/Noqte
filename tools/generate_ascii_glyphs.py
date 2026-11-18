#!/usr/bin/env python3
"""Trace a font's glyph outlines into a renderer-neutral ASCII model.

Run with FontForge's Python interpreter. Curves are flattened before being
mapped to _, |, / and \\, so the generator works with both Noqte's rectilinear
outlines and conventional Persian outline fonts.
"""

import argparse
import json
import math
from pathlib import Path

import fontforge


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("font", help="input TTF or OTF")
    parser.add_argument("output", help="output ascii-glyph-set-v1 JSON")
    parser.add_argument(
        "--cell-size",
        type=float,
        help="font units per text row (default: units-per-em / --em-rows)",
    )
    parser.add_argument(
        "--em-rows",
        type=float,
        default=10.0,
        help="target rows per em when --cell-size is omitted (default: 10)",
    )
    parser.add_argument(
        "--x-scale",
        type=float,
        default=2.0,
        help="terminal columns per square sampling cell (default: 2)",
    )
    parser.add_argument(
        "--pua-base",
        type=lambda value: int(value, 0),
        default=0xE000,
        help="first private-use transport code point (default: 0xE000)",
    )
    parser.add_argument(
        "--render-mode",
        choices=("auto", "contours", "filled-outline"),
        default="auto",
        help="ASCII conversion strategy (default: auto)",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=4,
        help="samples per axis for filled-outline coverage (default: 4)",
    )
    return parser.parse_args()


def polynomial(coefficients, value):
    a, b, c, d = coefficients
    return ((a * value + b) * value + c) * value + d


def flatten_contour(contour, tolerance):
    """Return points sampled from FontForge's polynomial spline segments."""
    result = []
    for index, point in enumerate(contour):
        if not point.on_curve:
            continue
        x_coefficients, y_coefficients = contour.getSplineAfterPoint(index)
        # The sum of non-constant coefficients is a safe, inexpensive upper
        # bound for how far a polynomial segment can travel.
        span = sum(abs(value) for value in x_coefficients[:3])
        span += sum(abs(value) for value in y_coefficients[:3])
        steps = max(1, min(96, int(math.ceil(span / tolerance))))
        for step in range(steps):
            t = step / steps
            sampled = (
                polynomial(x_coefficients, t),
                polynomial(y_coefficients, t),
            )
            if not result or sampled != result[-1]:
                result.append(sampled)
    if result:
        result.append(result[0])
    return result


def contours_for(glyph, tolerance):
    return [
        points
        for contour in glyph.foreground
        for points in [flatten_contour(contour, tolerance)]
        if len(points) >= 2
    ]


def font_is_rectilinear(glyphs):
    for glyph in glyphs:
        for contour in glyph.foreground:
            points = list(contour)
            for start, end in zip(points, points[1:] + points[:1]):
                if not start.on_curve or not end.on_curve:
                    return False
                if start.x != end.x and start.y != end.y:
                    return False
    return True


def point_in_contour(x, y, contour):
    inside = False
    previous = contour[-1]
    for current in contour:
        x1, y1 = previous
        x2, y2 = current
        if (y1 > y) != (y2 > y):
            crossing = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < crossing:
                inside = not inside
        previous = current
    return inside


def point_in_glyph(x, y, contours):
    inside = False
    for contour in contours:
        if point_in_contour(x, y, contour):
            inside = not inside
    return inside


def line_character(dx, dy):
    horizontal = abs(dx)
    vertical = abs(dy)
    if horizontal >= vertical * 2:
        return "_"
    if vertical >= horizontal * 2:
        return "|"
    return "\\" if dx * dy > 0 else "/"


CHAR_PRIORITY = {" ": 0, "_": 1, "/": 2, "\\": 2, "|": 3}


def put(canvas, row, column, char):
    if row < 0 or row >= len(canvas) or column < 0 or column >= len(canvas[0]):
        return
    current = canvas[row][column]
    if current == char or CHAR_PRIORITY[char] >= CHAR_PRIORITY[current]:
        canvas[row][column] = char


def draw_segment(canvas, start, end):
    x1, y1 = start
    x2, y2 = end
    dx = x2 - x1
    dy = y2 - y1
    steps = max(1, int(math.ceil(max(abs(dx), abs(dy)))))
    char = line_character(dx, dy)
    for step in range(steps + 1):
        ratio = step / steps
        put(
            canvas,
            int(round(y1 + dy * ratio)),
            int(round(x1 + dx * ratio)),
            char,
        )


def render_glyph(glyph, contours, cell_size, x_scale, top, bottom):
    x_min, _, x_max, _ = glyph.boundingBox()
    left = min(0.0, x_min)
    right = max(float(glyph.width), x_max, left + cell_size / x_scale)
    width = max(1, int(math.ceil((right - left) / cell_size * x_scale)) + 1)
    height = max(1, int(math.ceil((top - bottom) / cell_size)) + 1)
    canvas = [[" "] * width for _ in range(height)]

    def transform(point):
        x, y = point
        return ((x - left) / cell_size * x_scale, (top - y) / cell_size)

    for contour in contours:
        transformed = [transform(point) for point in contour]
        for start, end in zip(transformed, transformed[1:]):
            draw_segment(canvas, start, end)
    return left, ["".join(row) for row in canvas]


def render_filled_outline(
    glyph, contours, cell_size, x_scale, top, bottom, samples, smooth
):
    x_min, _, x_max, _ = glyph.boundingBox()
    left = math.floor(min(0.0, x_min) / cell_size) * cell_size
    right = math.ceil(max(float(glyph.width), x_max, left + cell_size) / cell_size)
    right *= cell_size
    columns = max(1, int(round((right - left) / cell_size)))
    rows = max(1, int(round((top - bottom) / cell_size)))
    mask = [[False] * columns for _ in range(rows)]
    for row in range(rows):
        y_top = top - row * cell_size
        for column in range(columns):
            x_left = left + column * cell_size
            covered = 0
            for sample_y in range(samples):
                y = y_top - (sample_y + 0.5) * cell_size / samples
                for sample_x in range(samples):
                    x = x_left + (sample_x + 0.5) * cell_size / samples
                    covered += point_in_glyph(x, y, contours)
            # Preserve any sampled coverage. Small Persian dots and combining
            # marks are semantically significant and must not be thresholded
            # away merely because they occupy less than one output cell.
            mask[row][column] = covered > 0

    width = columns * max(2, int(round(x_scale))) + 1
    canvas = [[" "] * width for _ in range(rows + 1)]
    horizontal_scale = max(2, int(round(x_scale)))

    def filled(row, column):
        return 0 <= row < rows and 0 <= column < columns and mask[row][column]

    for row in range(rows):
        for column in range(columns):
            if not mask[row][column]:
                continue
            x1 = column * horizontal_scale
            x2 = (column + 1) * horizontal_scale
            if not filled(row - 1, column):
                for x in range(x1 + 1, x2 + 1):
                    put(canvas, row, x, "_")
            if not filled(row + 1, column):
                for x in range(x1 + 1, x2 + 1):
                    put(canvas, row + 1, x, "_")
            if not filled(row, column - 1):
                put(canvas, row + 1, x1, "|")
            if not filled(row, column + 1):
                put(canvas, row + 1, x2, "|")

    if smooth:
        # Replace staircase corners with diagonal ASCII strokes. The four
        # values are the filled cells surrounding a boundary vertex.
        for row in range(rows + 1):
            for column in range(columns + 1):
                quadrants = (
                    filled(row - 1, column - 1),
                    filled(row - 1, column),
                    filled(row, column - 1),
                    filled(row, column),
                )
                count = sum(quadrants)
                if count not in (1, 3):
                    continue
                corner = quadrants.index(True) if count == 1 else quadrants.index(False)
                canvas[row][column * horizontal_scale] = "/" if corner in (0, 3) else "\\"
    return left, ["".join(row) for row in canvas]


def main():
    args = parse_args()
    font = fontforge.open(args.font)
    if args.em_rows <= 0:
        raise SystemExit("--em-rows must be positive")
    cell_size = args.cell_size or (float(font.em) / args.em_rows)
    if cell_size <= 0:
        raise SystemExit("--cell-size must be positive")
    if args.x_scale <= 0:
        raise SystemExit("--x-scale must be positive")
    if args.samples <= 0:
        raise SystemExit("--samples must be positive")

    glyphs = sorted(
        (glyph for glyph in font.glyphs() if glyph.originalgid >= 0),
        key=lambda glyph: glyph.originalgid,
    )
    for glyph in glyphs:
        if glyph.references:
            glyph.unlinkRef()

    rectilinear = font_is_rectilinear(glyphs)
    render_mode = args.render_mode
    if render_mode == "auto":
        render_mode = "filled-outline"

    tolerance = max(1.0, cell_size / 4.0)
    all_contours = {
        glyph.glyphname: contours_for(glyph, tolerance) for glyph in glyphs
    }
    all_points = [
        point
        for contours in all_contours.values()
        for contour in contours
        for point in contour
    ]
    if not all_points:
        raise SystemExit("font has no outlines")

    # Use the font's em metrics rather than extreme glyph bounds. A single
    # ornamental or malformed glyph must not make every FIGfont row enormous.
    # Bounds are rounded outwards to the selected text-cell grid.
    top = math.ceil(float(font.ascent) / cell_size) * cell_size
    bottom = math.floor(-float(font.descent) / cell_size) * cell_size
    height = int(math.ceil((top - bottom) / cell_size)) + 1
    baseline = int(round(top / cell_size)) + 1
    records = []
    cmap = {}

    if args.pua_base + len(glyphs) - 1 > 0xF8FF:
        raise SystemExit(
            "font has too many glyphs for BMP private-use transport; "
            "select a smaller font or a lower --pua-base"
        )

    for transport_index, glyph in enumerate(glyphs):
        renderer = render_filled_outline if render_mode == "filled-outline" else render_glyph
        render_arguments = (
            glyph,
            all_contours[glyph.glyphname],
            cell_size,
            args.x_scale,
            top,
            bottom,
        )
        if renderer is render_filled_outline:
            left, rows = renderer(*render_arguments, args.samples, not rectilinear)
        else:
            left, rows = renderer(*render_arguments)
        unicode_values = []
        if glyph.unicode >= 0:
            unicode_values.append(glyph.unicode)
        for alternate in glyph.altuni or ():
            if isinstance(alternate, tuple) and alternate[0] >= 0:
                unicode_values.append(alternate[0])
        unicode_values = sorted(set(unicode_values))
        for codepoint in unicode_values:
            cmap.setdefault(str(codepoint), glyph.glyphname)
        records.append(
            {
                "name": glyph.glyphname,
                "gid": glyph.originalgid,
                "pua": args.pua_base + transport_index,
                "unicodes": unicode_values,
                "advance": float(glyph.width),
                "left": left,
                "width": len(rows[0]),
                "rows": rows,
            }
        )

    model = {
        "format": "ascii-glyph-set-v1",
        "font": {
            "family": font.familyname,
            "fullname": font.fullname,
            "source": str(Path(args.font).resolve()),
            "units_per_em": font.em,
        },
        "metrics": {
            "height": height,
            "baseline": baseline,
            "cell_size": cell_size,
            "em_rows": args.em_rows,
            "x_scale": args.x_scale,
            "top": top,
            "bottom": bottom,
            "render_mode": render_mode,
            "source_is_rectilinear": rectilinear,
        },
        "transport": {
            "kind": "unicode-private-use-by-glyph-order",
            "pua_base": args.pua_base,
        },
        "cmap": cmap,
        "glyphs": records,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(model, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()

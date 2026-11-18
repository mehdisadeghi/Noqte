#!/usr/bin/env python3
"""Shape a complete text run and trace its joined silhouette as ASCII."""

import argparse
import subprocess
import sys


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", required=True)
    parser.add_argument("--height", type=int, default=14)
    parser.add_argument("--x-scale", type=int, default=2)
    parser.add_argument("--corners", choices=("square", "smooth"), default="smooth")
    parser.add_argument("--threshold", type=int, default=65)
    parser.add_argument("--hb-view", default="hb-view")
    parser.add_argument("--magick", default="magick")
    parser.add_argument("text")
    return parser.parse_args()


def run_pipeline(args):
    if args.height < 3:
        raise SystemExit("--height must be at least 3")
    if args.x_scale < 1:
        raise SystemExit("--x-scale must be at least 1")
    if not 1 <= args.threshold <= 99:
        raise SystemExit("--threshold must be between 1 and 99")

    shaped = subprocess.run(
        [
            args.hb_view,
            "--font-size=512",
            "--margin=0",
            "--background=ffffff",
            "--foreground=000000",
            "--output-format=png",
            "--output-file=-",
            args.font,
            args.text,
        ],
        check=True,
        stdout=subprocess.PIPE,
    )
    converted = subprocess.run(
        [
            args.magick,
            "png:-",
            "-alpha",
            "off",
            "-trim",
            "+repage",
            "-filter",
            "box",
            "-resize",
            f"x{args.height}",
            "-colorspace",
            "gray",
            "-threshold",
            f"{args.threshold}%",
            "-compress",
            "none",
            "pbm:-",
        ],
        check=True,
        input=shaped.stdout,
        stdout=subprocess.PIPE,
    )
    return converted.stdout


def parse_plain_pbm(data):
    tokens = []
    for line in data.decode("ascii").splitlines():
        line = line.split("#", 1)[0]
        tokens.extend(line.split())
    if len(tokens) < 3 or tokens[0] != "P1":
        raise ValueError("ImageMagick did not produce a plain PBM image")
    width = int(tokens[1])
    height = int(tokens[2])
    values = [value == "1" for value in tokens[3:]]
    if len(values) != width * height:
        raise ValueError("invalid PBM pixel count")
    return [values[offset : offset + width] for offset in range(0, len(values), width)]


def trace(mask, x_scale, smooth):
    rows = len(mask)
    columns = len(mask[0]) if rows else 0
    if not rows or not columns:
        return ""
    canvas = [[" "] * (columns * x_scale + 1) for _ in range(rows + 1)]

    def filled(row, column):
        return 0 <= row < rows and 0 <= column < columns and mask[row][column]

    def put(row, column, char):
        if char == "|" or canvas[row][column] == " ":
            canvas[row][column] = char

    for row in range(rows):
        for column in range(columns):
            if not mask[row][column]:
                continue
            left = column * x_scale
            right = (column + 1) * x_scale
            if not filled(row - 1, column):
                for x in range(left + 1, right + 1):
                    put(row, x, "_")
            if not filled(row + 1, column):
                for x in range(left + 1, right + 1):
                    put(row + 1, x, "_")
            if not filled(row, column - 1):
                put(row + 1, left, "|")
            if not filled(row, column + 1):
                put(row + 1, right, "|")

    if smooth:
        for row in range(rows + 1):
            for column in range(columns + 1):
                quadrants = (
                    filled(row - 1, column - 1),
                    filled(row - 1, column),
                    filled(row, column - 1),
                    filled(row, column),
                )
                count = sum(quadrants)
                if count in (1, 3):
                    corner = quadrants.index(True) if count == 1 else quadrants.index(False)
                    canvas[row][column * x_scale] = "/" if corner in (0, 3) else "\\"

    lines = ["".join(row).rstrip() for row in canvas]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def main():
    args = parse_args()
    try:
        mask = parse_plain_pbm(run_pipeline(args))
    except FileNotFoundError as error:
        raise SystemExit(f"required command not found: {error.filename}") from error
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from error
    art = trace(mask, args.x_scale, args.corners == "smooth")
    sys.stdout.write(art + "\n")


if __name__ == "__main__":
    main()

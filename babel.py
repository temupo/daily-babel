#!/usr/bin/env python3
"""
daily-babel: one exhibit a day from the gallery of every possible image.

Every image is a 30x30 grid of pixels, each one of 16 colours. That makes
16^900 possible images (about 5 x 10^1083). Each calendar date maps to
exactly one of them, so "today's exhibit" is the same for everyone, forever.

The exhibit ID *is* the image: 900 hex digits, one per pixel. Anyone can
rebuild an exhibit from its ID with `python babel.py decode <id>`.

No dependencies: standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import math
import secrets
import struct
import zlib
from pathlib import Path

# ---------------------------------------------------------------- settings --

GRID = 30                 # pixels per side of an exhibit
OUTPUT_PX = 1080          # Instagram's square size; 1080 / 30 = 36, so pixels stay crisp
START_DATE = dt.date(2027, 1, 1)   # the date of Exhibit #1; change to your first post
SALT = "daily-babel/v1"   # changing this changes every exhibit, so pick once and keep it

# 16 colours, one per hex digit 0-f. The order matters: it defines the IDs.
PALETTE = [
    (0x0b, 0x0b, 0x0f),  # 0 ink
    (0xf4, 0xf1, 0xea),  # 1 paper
    (0x5a, 0x5d, 0x66),  # 2 slate
    (0xa9, 0xac, 0xb3),  # 3 fog
    (0xd6, 0x2f, 0x2f),  # 4 red
    (0xf2, 0x8a, 0x1e),  # 5 orange
    (0xf6, 0xd1, 0x3a),  # 6 yellow
    (0x3f, 0xa3, 0x4d),  # 7 green
    (0x15, 0x5e, 0x45),  # 8 pine
    (0x3a, 0xc2, 0xc7),  # 9 cyan
    (0x2c, 0x5f, 0xd9),  # a blue
    (0x1b, 0x23, 0x5c),  # b navy
    (0x8e, 0x4c, 0xc9),  # c violet
    (0xe8, 0x7a, 0xb8),  # d pink
    (0x8a, 0x55, 0x2e),  # e brown
    (0xe9, 0xc0, 0x9b),  # f sand
]
COLOR_NAMES = ["ink", "paper", "slate", "fog", "red", "orange", "yellow", "green",
               "pine", "cyan", "blue", "navy", "violet", "pink", "brown", "sand"]

N_PIXELS = GRID * GRID
N_COLORS = len(PALETTE)
LOG10_TOTAL = N_PIXELS * math.log10(N_COLORS)   # log10 of the number of possible images

# --------------------------------------------------------------- generator --

def exhibit_for_date(day: dt.date) -> list[int]:
    """The 900 colour indices for a date. SHA-256 in counter mode: portable, exact, uniform."""
    seed = f"{SALT}:{day.isoformat()}".encode()
    nibbles: list[int] = []
    counter = 0
    while len(nibbles) < N_PIXELS:
        block = hashlib.sha256(seed + counter.to_bytes(4, "big")).digest()
        for byte in block:
            nibbles.append(byte >> 4)
            nibbles.append(byte & 0x0F)
        counter += 1
    return nibbles[:N_PIXELS]


def to_id(pixels: list[int]) -> str:
    return "".join("0123456789abcdef"[p] for p in pixels)


def from_id(exhibit_id: str) -> list[int]:
    exhibit_id = "".join(exhibit_id.split()).lower()
    if len(exhibit_id) != N_PIXELS:
        raise ValueError(f"an exhibit ID has {N_PIXELS} hex digits, this one has {len(exhibit_id)}")
    return [int(c, 16) for c in exhibit_id]


def day_number(day: dt.date) -> int:
    return (day - START_DATE).days + 1

# --------------------------------------------------------------- PNG writer --

def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path: Path, rows: list[bytes], palette: list[tuple[int, int, int]]) -> None:
    """Write an 8-bit palette PNG. rows: one bytes object of colour indices per row."""
    height, width = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + r for r in rows)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0))
    png += _chunk(b"PLTE", b"".join(bytes(c) for c in palette))
    png += _chunk(b"IDAT", zlib.compress(raw, 9))
    png += _chunk(b"IEND", b"")
    path.write_bytes(png)


def render(pixels: list[int], size: int = OUTPUT_PX) -> list[bytes]:
    """Nearest-neighbour upscale to size x size, centring if size isn't a multiple of GRID."""
    scale = size // GRID
    pad = (size - scale * GRID) // 2
    blank = bytes([0]) * size
    rows: list[bytes] = [blank] * pad
    for y in range(GRID):
        line = bytearray([0]) * pad
        for x in range(GRID):
            line += bytes([pixels[y * GRID + x]]) * scale
        line += bytes([0]) * (size - len(line))
        rows.extend([bytes(line)] * scale)
    rows.extend([blank] * (size - len(rows)))
    return rows

# ----------------------------------------------------------------- captions --

SUPERSCRIPT = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def sci(log10_value: float) -> str:
    """Format 10^log10_value as e.g. '5.3 × 10¹⁰⁸³'."""
    exp = math.floor(log10_value)
    mantissa = 10 ** (log10_value - exp)
    if round(mantissa, 1) >= 10:
        mantissa, exp = mantissa / 10, exp + 1
    head = "" if round(mantissa, 1) == 1.0 else f"{mantissa:.1f} × "
    return f"{head}10{str(exp).translate(SUPERSCRIPT)}"


def facts(day: dt.date, pixels: list[int]) -> list[str]:
    """Every fact is computed, not typed in, so the maths is always right for the current settings."""
    total_digits = len(str(N_COLORS ** N_PIXELS))
    counts = [pixels.count(c) for c in range(N_COLORS)]
    top = max(range(N_COLORS), key=lambda c: counts[c])
    rare = min(range(N_COLORS), key=lambda c: counts[c])
    yesterday = exhibit_for_date(day - dt.timedelta(days=1))
    same_as_yesterday = sum(a == b for a, b in zip(pixels, yesterday))

    # every atom in the observable universe (~10^80) as a computer making a billion images a second
    # since the Big Bang (~4.35 × 10^17 seconds ago)
    log_brute = 80 + 9 + math.log10(4.35e17)
    nest = math.ceil(LOG10_TOTAL / 80) - 1   # k nested universes hold 10^(80k) atoms; the first isn't "inside" anything
    days_universe = 13.8e9 * 365.25
    log_symmetric = (N_PIXELS - GRID * (GRID // 2)) * math.log10(N_COLORS)

    return [
        f"There are {sci(LOG10_TOTAL)} possible {GRID}×{GRID} images in {N_COLORS} colours. "
        f"Written out, that number is {total_digits:,} digits long.",

        f"The odds that today's exhibit is any particular image you have in mind: 1 in {sci(LOG10_TOTAL)}.",

        f"There are about 10⁸⁰ atoms in the observable universe. To get one atom per image here, you'd have to "
        f"put a whole universe inside every atom, then do it again, {nest} levels deep.",

        f"If every atom in the universe had been a computer showing a billion images a second since the Big Bang, "
        f"they'd have seen {sci(log_brute - LOG10_TOTAL)} of this gallery so far.",

        f"At one exhibit a day, seeing the whole gallery takes {sci(LOG10_TOTAL - math.log10(days_universe))} "
        f"times the age of the universe.",

        f"There are {N_PIXELS * (N_COLORS - 1):,} exhibits that differ from this one by a single pixel. "
        f"One of them is probably slightly better.",

        f"Today's most common colour is {COLOR_NAMES[top]} ({counts[top]} pixels). "
        f"The rarest is {COLOR_NAMES[rare]} ({counts[rare]}). "
        f"A perfectly even exhibit would have {N_PIXELS / N_COLORS:g} of each.",

        f"{same_as_yesterday} of today's {N_PIXELS} pixels are the same colour as yesterday's, "
        f"against an average of {N_PIXELS / N_COLORS:g}.",

        f"Only {N_COLORS} exhibits are a single solid colour. The chance of getting one on a given day: "
        f"1 in {sci(LOG10_TOTAL - math.log10(N_COLORS))}.",

        f"The chance today's exhibit is a perfect mirror image of itself: 1 in {sci(log_symmetric)}.",

        f"Somewhere in this gallery is a {GRID}×{GRID} portrait of you at every age, in every light, "
        f"from every angle. The odds that today is that day: 1 in {sci(LOG10_TOTAL)}.",

        f"Every frame of every film ever made, shrunk to {GRID}×{GRID}, is in here. So is every frame of every "
        f"film that will ever be made.",

        f"This exhibit's ID is {N_PIXELS} hex digits long, one per pixel. The ID isn't a pointer to the image. "
        f"It is the image.",

        f"Today's exhibit uses {sum(1 for c in counts if c)} of the {N_COLORS} colours.",
    ]


def caption(day: dt.date) -> str:
    pixels = exhibit_for_date(day)
    n = day_number(day)
    exhibit_id = to_id(pixels)
    fact_list = facts(day, pixels)
    fact = fact_list[(n - 1) % len(fact_list)]
    remaining = sci(LOG10_TOTAL)  # subtracting a few thousand doesn't change a 1,084-digit number
    return (
        f"Exhibit #{n:,} · {day.strftime('%A, %B')} {day.day}, {day.year}\n"
        f"\n"
        f"Every image that could ever exist is in here: your future, your past, and everything else. "
        f"This is the one for today.\n"
        f"\n"
        f"{fact}\n"
        f"\n"
        f"Shown so far: {n:,}\n"
        f"Still to come: about {remaining}\n"
        f"ID: {exhibit_id[:8]}…{exhibit_id[-8:]}\n"
        f"\n"
        f"#pixelart #generativeart #libraryofbabel #borges #infinity #randomness"
    )

# ---------------------------------------------------------------------- CLI --

def make_exhibit(day: dt.date, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    pixels = exhibit_for_date(day)
    stem = out / day.isoformat()
    write_png(stem.with_suffix(".png"), render(pixels), PALETTE)
    stem.with_suffix(".txt").write_text(caption(day) + "\n", encoding="utf-8")
    stem.with_suffix(".id").write_text(to_id(pixels) + "\n", encoding="utf-8")
    return stem.with_suffix(".png")


def make_grid(start: dt.date, out: Path, side: int = 3, tile: int = 360, gap: int = 12) -> Path:
    """A side × side preview of consecutive days, like an Instagram profile grid."""
    size = side * tile + (side - 1) * gap
    palette = PALETTE + [(255, 255, 255)]
    white = len(PALETTE)
    canvas = [bytearray([white]) * size for _ in range(size)]
    for i in range(side * side):
        rows = render(exhibit_for_date(start + dt.timedelta(days=i)), tile)
        ox = (i % side) * (tile + gap)
        oy = (i // side) * (tile + gap)
        for y, row in enumerate(rows):
            canvas[oy + y][ox:ox + tile] = row
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"grid-{start.isoformat()}.png"
    write_png(path, [bytes(r) for r in canvas], palette)
    return path


def parse_date(text: str) -> dt.date:
    return dt.date.fromisoformat(text)


def main() -> None:
    p = argparse.ArgumentParser(description="One exhibit a day from the gallery of every possible image.")
    sub = p.add_subparsers(dest="cmd")

    g = sub.add_parser("make", help="make the exhibit (PNG + caption + ID) for a date or a run of dates")
    g.add_argument("--date", type=parse_date, default=dt.date.today(), help="YYYY-MM-DD (default: today)")
    g.add_argument("--days", type=int, default=1, help="how many consecutive days to make (default: 1)")
    g.add_argument("--out", type=Path, default=Path("out"))

    d = sub.add_parser("decode", help="rebuild an exhibit PNG from its full ID")
    d.add_argument("id", help=f"the {N_PIXELS}-digit hex ID, or a path to a .id file")
    d.add_argument("-o", "--output", type=Path, default=Path("decoded.png"))

    gr = sub.add_parser("grid", help="preview a 3×3 run of days as a profile grid")
    gr.add_argument("--date", type=parse_date, default=START_DATE)
    gr.add_argument("--out", type=Path, default=Path("out"))

    sub.add_parser("caption", help="print today's caption").add_argument(
        "--date", type=parse_date, default=dt.date.today())

    r = sub.add_parser("random", help="make a brand-new random exhibit (not tied to any date)")
    r.add_argument("-o", "--output", type=Path, default=Path("random.png"))

    args = p.parse_args()
    if args.cmd == "random":
        pixels = [b >> s & 0x0F for b in secrets.token_bytes(N_PIXELS // 2) for s in (4, 0)]
        write_png(args.output, render(pixels), PALETTE)
        print(args.output)
        print(to_id(pixels))
    elif args.cmd == "decode":
        text = Path(args.id).read_text() if Path(args.id).is_file() else args.id
        write_png(args.output, render(from_id(text)), PALETTE)
        print(args.output)
    elif args.cmd == "grid":
        print(make_grid(args.date, args.out))
    elif args.cmd == "caption":
        print(caption(args.date))
    elif args.cmd == "make":
        for i in range(args.days):
            path = make_exhibit(args.date + dt.timedelta(days=i), args.out)
            if args.days <= 10:
                print(path)
        if args.days > 10:
            print(f"made {args.days} exhibits in {args.out}/")
    else:
        p.print_help()


if __name__ == "__main__":
    main()

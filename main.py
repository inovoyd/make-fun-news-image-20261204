#!/usr/bin/env python3
"""Deterministic renderer: 4 December 2026 world news, one image.

make.fun bounty: "Sum up 4 December's world news in one image"
Output: one 1024x1024 PNG (<= 1 MiB), no network, no AI image
generation, no system time (the date is hardcoded), byte-identical
across runs.

Layout: dark banner on top, 2x2 grid below. Each cell has one
program-drawn icon (burst / waves / flame / chart), a large
headline, a short subline and a city + source tag. All text is
large on purpose so nothing turns into small-print mush.

Stories (verified against public news sources on 2026-12-04;
full source list in sources.md):
  1. Syria navy chief killed - Houthi strike blamed for 4 Syrian
     officers dead at a Saudi naval base (AP/Reuters/AFP)
  2. Tankers hit mines - 3 tankers explode in the Strait of Hormuz,
     2 more turn back (Reuters/AP/IRNA)
  3. Papua riots kill 64 - 11,000+ displaced as unrest spreads
     (AP via Straits Times/Dawn/Kuwait Times)
  4. OECD lifts growth outlook - world growth now seen at 3.2% in
     2026, up from 2.9% (Reuters/OECD/Xinhua)
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

# --- fixed constants: no time, no randomness, no network -------------------
DATE_LABEL = "FRIDAY, 4 DECEMBER 2026"
W, H = 1024, 1024
BANNER_H = 118
CELL_W, CELL_H = 512, 453
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "news-2026-12-04.png")

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

NAVY = (14, 30, 51)
GOLD = (232, 179, 60)
WHITE = (255, 255, 255)
INK = (24, 24, 24)
GREY = (84, 84, 84)

# (background, accent, headline, subline, tag, icon, location)
STORIES = [
    {
        "bg": (245, 226, 220), "accent": (166, 30, 24),
        "headline": "SYRIA NAVY CHIEF KILLED",
        "sub": "4 officers dead at Saudi base; Houthis claim strike",
        "tag": "RIYADH  -  AP / REUTERS",
        "icon": "burst",
    },
    {
        "bg": (222, 233, 246), "accent": (18, 74, 138),
        "headline": "TANKERS HIT MINES",
        "sub": "3 tankers explode in Strait of Hormuz",
        "tag": "HORMUZ  -  REUTERS / AP",
        "icon": "waves",
    },
    {
        "bg": (250, 235, 214), "accent": (180, 83, 9),
        "headline": "PAPUA RIOTS KILL 64",
        "sub": "11,000 displaced as unrest spreads",
        "tag": "JAKARTA  -  AP / REUTERS",
        "icon": "flame",
    },
    {
        "bg": (226, 240, 232), "accent": (13, 102, 82),
        "headline": "OECD LIFTS GROWTH OUTLOOK",
        "sub": "World growth now seen at 3.2% in 2026",
        "tag": "PARIS  -  REUTERS / OECD",
        "icon": "chart",
    },
]


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap by pixel width; returns list of lines."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_burst(d, cx, cy, r, color):
    pts = []
    for i in range(16):
        ang = math.pi * i / 8.0
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=color)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=WHITE)


def draw_waves(d, x, y, w, color):
    for k in range(3):
        yy = y + k * 26
        pts = [(x + i, yy + 10 * math.sin(i / 22.0)) for i in range(0, w, 6)]
        d.line(pts, fill=color, width=7, joint="curve")


def draw_flame(d, x, y, color):
    # Layered teardrop flame: outer, mid, inner. Fixed coords.
    outer = [(x + 60, y + 8), (x + 96, y + 52), (x + 104, y + 84),
             (x + 82, y + 112), (x + 38, y + 112), (x + 16, y + 84),
             (x + 24, y + 52)]
    d.polygon(outer, fill=color)
    mid = [(x + 60, y + 46), (x + 82, y + 72), (x + 76, y + 100),
           (x + 44, y + 100), (x + 38, y + 72)]
    d.polygon(mid, fill=(255, 255, 255))
    inner = [(x + 60, y + 66), (x + 74, y + 84), (x + 68, y + 100),
             (x + 52, y + 100), (x + 46, y + 84)]
    d.polygon(inner, fill=color)


def draw_chart(d, x, y, color):
    # Rising bars with an up-arrow. Fixed coords.
    d.rectangle([x + 10, y + 74, x + 34, y + 112], fill=color)
    d.rectangle([x + 46, y + 52, x + 70, y + 112], fill=color)
    d.rectangle([x + 82, y + 30, x + 106, y + 112], fill=color)
    d.line([(x + 118, y + 66), (x + 140, y + 44), (x + 156, y + 54),
            (x + 184, y + 20)], fill=(166, 30, 24), width=7, joint="curve")
    d.polygon([(x + 172, y + 16), (x + 196, y + 16), (x + 184, y + 34)],
              fill=(166, 30, 24))


ICONS = {"burst": draw_burst, "waves": draw_waves,
         "flame": draw_flame, "chart": draw_chart}


def draw_cell(d, story, ox, oy):
    d.rectangle([ox, oy, ox + CELL_W, oy + CELL_H], fill=story["bg"])
    pad = 34
    accent = story["accent"]
    # icon row (fixed height 118)
    kind = story["icon"]
    if kind == "burst":
        draw_burst(d, ox + pad + 52, oy + 78, 52, accent)
    elif kind == "waves":
        draw_waves(d, ox + pad, oy + 48, 200, accent)
    elif kind == "flame":
        draw_flame(d, ox + pad, oy + 14, accent)
    elif kind == "chart":
        draw_chart(d, ox + pad, oy + 14, accent)
    # headline
    f_head = font(BOLD, 44)
    max_w = CELL_W - 2 * pad
    lines = wrap(d, story["headline"], f_head, max_w)
    y = oy + 168
    for ln in lines:
        d.text((ox + pad, y), ln, font=f_head, fill=INK)
        y += 52
    # subline
    f_sub = font(REG, 24)
    y += 10
    for ln in wrap(d, story["sub"], f_sub, max_w):
        d.text((ox + pad, y), ln, font=f_sub, fill=GREY)
        y += 32
    # tag, pinned to the bottom of the cell
    f_tag = font(BOLD, 20)
    d.text((ox + pad, oy + CELL_H - 42), story["tag"], font=f_tag,
           fill=accent)


def main():
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    # banner
    d.rectangle([0, 0, W, BANNER_H], fill=NAVY)
    d.rectangle([0, BANNER_H - 6, W, BANNER_H], fill=GOLD)
    f_title = font(BOLD, 62)
    d.text((W // 2, 16), "WORLD NEWS", font=f_title, fill=WHITE,
           anchor="ma")
    f_date = font(BOLD, 26)
    d.text((W // 2, 84), DATE_LABEL, font=f_date, fill=GOLD, anchor="ma")
    # 2x2 grid
    for i, story in enumerate(STORIES):
        ox = (i % 2) * CELL_W
        oy = BANNER_H + (i // 2) * CELL_H
        draw_cell(d, story, ox, oy)
    # gutters
    d.rectangle([CELL_W - 2, BANNER_H, CELL_W + 2, H], fill=WHITE)
    d.rectangle([0, BANNER_H + CELL_H - 2, W, BANNER_H + CELL_H + 2],
                fill=WHITE)
    img.save(OUT, format="PNG")
    print("wrote", OUT)


if __name__ == "__main__":
    main()

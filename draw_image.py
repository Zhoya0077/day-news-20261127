#!/usr/bin/env python3
"""Render the 27 November 2026 world-news front page as entry.png (1024x1024).

Pillow only, no external assets: every icon is drawn from primitives.
Layout: navy banner with the date, one full-width lead panel (the collapsed
EU summit), two rows of story panels, and a footer ticker.
"""

import math

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
NAVY = (13, 27, 42)
PAPER = (255, 255, 255)
INK = (13, 27, 42)
SUB_INK = (58, 71, 84)
RULE = (13, 27, 42)
FOOT_BG = (236, 239, 243)
RED = (198, 40, 40)

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

BANNER_H = 132
LEAD_TOP = BANNER_H + 2
LEAD_H = 236
GRID_TOP = LEAD_TOP + LEAD_H + 2
FOOTER_TOP = 900
GRID_BOTTOM = FOOTER_TOP - 2

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def text_w(draw, text, f):
    return draw.textlength(text, font=f)


def wrap(draw, text, f, max_w):
    """Greedy word wrap; returns lines that each fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(draw, trial, f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def tracked(draw, xy, text, f, fill, tracking=0.0):
    """Draw text with extra letter spacing; returns the width used."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=f, fill=fill)
        x += text_w(draw, ch, f) + tracking
    return x - xy[0]


def tracked_w(draw, text, f, tracking):
    return sum(text_w(draw, ch, f) for ch in text) + tracking * (len(text) - 1)


def fit_tracked(draw, text, path, max_w, hi, lo, tracking_ratio=0.14):
    for size in range(hi, lo - 1, -1):
        f = font(path, size)
        tracking = size * tracking_ratio
        if tracked_w(draw, text, f, tracking) <= max_w:
            return f, tracking
    f = font(path, lo)
    return f, lo * tracking_ratio


# ---------------------------------------------------------------- icons ----
# Each icon is a white glyph drawn inside a filled rounded square by panel().

def icon_stars(d, x, y, s):
    """Ring of twelve stars with a crack through the middle (EU summit)."""
    cx, cy = x + s / 2, y + s / 2
    r = s * 0.34
    for i in range(12):
        a = -math.pi / 2 + i * math.pi / 6
        sx, sy = cx + r * math.cos(a), cy + r * math.sin(a)
        d.polygon([(sx, sy - 4), (sx + 4, sy + 4), (sx - 4, sy + 4)], fill=(255, 255, 255))
    pts = [(cx - 8, y + 8), (cx + 2, cy - 6), (cx - 4, cy + 2), (cx + 6, y + s - 8)]
    d.line(pts, fill=(255, 255, 255), width=3)


def icon_drone(d, x, y, s):
    """Quadcopter drone: X arms, four rotor discs, camera body."""
    cx, cy = x + s / 2, y + s / 2 + 2
    for dx, dy in ((-13, -11), (13, -11), (-13, 11), (13, 11)):
        d.line([cx, cy, cx + dx, cy + dy], fill=(255, 255, 255), width=3)
        d.ellipse([cx + dx - 7, cy + dy - 3, cx + dx + 7, cy + dy + 3],
                  outline=(255, 255, 255), width=2)
    d.rounded_rectangle([cx - 7, cy - 6, cx + 7, cy + 6], radius=3, fill=(255, 255, 255))
    d.ellipse([cx - 3, cy + 6, cx + 3, cy + 12], fill=(255, 255, 255))


def icon_waves_drone(d, x, y, s):
    """Small drone over sea waves (Black Sea)."""
    cx = x + s / 2
    d.line([cx - 12, y + 12, cx + 12, y + 12], fill=(255, 255, 255), width=3)
    d.line([cx, y + 12, cx, y + 20], fill=(255, 255, 255), width=3)
    d.rounded_rectangle([cx - 6, y + 20, cx + 6, y + 28], radius=2, fill=(255, 255, 255))
    for wy in (y + 36, y + 43):
        pts = [(x + 4 + k, wy + (2 if (k // 5) % 2 == 0 else -2)) for k in range(0, s - 8, 3)]
        d.line(pts, fill=(255, 255, 255), width=2)


def icon_scales(d, x, y, s):
    """Scales of justice: post, beam, two pans, base."""
    cx = x + s / 2
    d.line([cx, y + 8, cx, y + s - 12], fill=(255, 255, 255), width=3)
    d.line([x + 9, y + 13, x + s - 9, y + 13], fill=(255, 255, 255), width=3)
    d.line([x + 12, y + s - 12, x + s - 12, y + s - 12], fill=(255, 255, 255), width=3)
    for px in (x + 10, x + s - 10):
        d.line([px, y + 13, px, y + 19], fill=(255, 255, 255), width=2)
        d.polygon([(px - 9, y + 19), (px + 9, y + 19), (px + 4, y + 31), (px - 4, y + 31)],
                  fill=(255, 255, 255))


def icon_snow_plane(d, x, y, s):
    """Snowflake above a simple plane silhouette."""
    cx, cy = x + s / 2, y + 16
    for a in (0, math.pi / 3, 2 * math.pi / 3):
        dx, dy = 9 * math.cos(a), 9 * math.sin(a)
        d.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=(255, 255, 255), width=2)
    d.polygon([(x + 8, y + s - 12), (x + s - 8, y + s - 18), (x + s - 14, y + s - 8),
               (x + 16, y + s - 5)], fill=(255, 255, 255))
    d.polygon([(x + 14, y + s - 12), (x + 20, y + s - 20), (x + 25, y + s - 19),
               (x + 22, y + s - 11)], fill=(255, 255, 255))


LEAD = ("LEAD · EUROPE · BRUSSELS", "EU SUMMIT COLLAPSES WITH NO DEAL",
        "Leaders end their special summit without agreement on the €1.78 trillion "
        "budget or the €45bn Ukraine loan. Seven frugal states revolt against "
        "Council President Costa and Friday's talks are cancelled. The day's only "
        "decision: Pablo Hernández de Cos named next ECB president.",
        (27, 79, 156))

STORIES = [
    ("MIDDLE EAST · KUWAIT", "TWO ITALIANS KILLED IN KUWAIT STRIKE",
     "Italy and Kuwait blame Iran for the attack; Tehran denies it and "
     "proposes joint fact-finding.",
     (170, 74, 28), icon_drone),
    ("WAR · UKRAINE", "ZELENSKY URGES US TO PRESS PUTIN",
     "Kyiv tables a Black Sea ceasefire offer and awaits Russia's answer "
     "after 155 drones overnight.",
     (141, 31, 43), icon_waves_drone),
    ("AFRICA · KENYA", "CULT LEADER GUILTY OVER 123 DEATHS",
     "Mombasa court convicts Paul Mackenzie over followers told to starve "
     "to meet Jesus.",
     (91, 58, 142), icon_scales),
    ("USA · WEATHER", "STORM LEAVES 800,000 WITHOUT POWER",
     "Thanksgiving storm: 400 flights cancelled and over 1,200 delayed "
     "at the peak of holiday travel.",
     (15, 95, 107), icon_snow_plane),
]


# ----------------------------------------------------------------- panel ---

def fit_deck(d, text, inner_w, max_h, hi=20, lo=15):
    """Largest deck size in [lo, hi] whose wrapped lines fit max_h."""
    for size in range(hi, lo - 1, -1):
        f = font(REG, size)
        lines = wrap(d, text, f, inner_w)
        if len(lines) * size * 1.32 <= max_h:
            return f, lines, size * 1.32
    f = font(REG, lo)
    return f, wrap(d, text, f, inner_w), lo * 1.32


def fit_headline(d, text, inner_w, avail_h, deck_h, hi, lo, gap=12):
    """Largest headline size whose block (headline + gap + deck) fits."""
    for size in range(hi, lo - 1, -1):
        f = font(BOLD, size)
        lines = wrap(d, text, f, inner_w)
        if len(lines) * size * 1.12 + gap + deck_h <= avail_h:
            return f, lines, size * 1.12
    f = font(BOLD, lo)
    return f, wrap(d, text, f, inner_w), lo * 1.12


def panel(d, box, kicker, headline, deck, accent, icon, overflow,
          icon_s=48, head_hi=40, deck_hi=20, pad_x=26):
    x0, y0, x1, y1 = box
    left, right = x0 + pad_x, x1 - pad_x
    top, bottom = y0 + 20, y1 - 20
    inner_w = right - left

    ix, iy = right - icon_s, top
    d.rounded_rectangle([ix, iy, ix + icon_s, iy + icon_s], radius=10, fill=accent)
    icon(d, ix, iy, icon_s)

    kf, ktrack = fit_tracked(d, kicker, BOLD, inner_w - icon_s - 16, 16, 10)
    kw = tracked(d, (left, top + 12), kicker, kf, accent, ktrack)
    if left + kw > right - icon_s - 8:
        overflow.append((kicker, "kicker", box))

    rule_y = top + icon_s + 7
    d.rectangle([left, rule_y, left + 44, rule_y + 3], fill=accent)
    head_top = rule_y + 14
    avail_h = bottom - head_top

    df, dlines, dline_h = fit_deck(d, deck, inner_w, avail_h * 0.5, hi=deck_hi)
    deck_h = len(dlines) * dline_h
    hf, hlines, hline_h = fit_headline(d, headline, inner_w, avail_h, deck_h,
                                       head_hi, 24)

    block_h = len(hlines) * hline_h + 12 + deck_h
    y = head_top + max(0.0, (avail_h - block_h) / 2)
    for line in hlines:
        d.text((left, y), line, font=hf, fill=INK)
        bb = d.textbbox((left, y), line, font=hf)
        if bb[2] > right + 1 or bb[3] > bottom + 2:
            overflow.append((line, "headline", box))
        y += hline_h
    y += 12
    for line in dlines:
        d.text((left, y), line, font=df, fill=SUB_INK)
        bb = d.textbbox((left, y), line, font=df)
        if bb[2] > right + 1 or bb[3] > bottom + 2:
            overflow.append((line, "deck", box))
        y += dline_h


def draw_banner(d):
    d.rectangle([0, 0, W, BANNER_H], fill=NAVY)
    d.rectangle([0, BANNER_H - 6, W, BANNER_H], fill=RED)

    small = font(BOLD, 19)
    tracked(d, (32, 22), "THE WORLD IN ONE DAY", small, (255, 255, 255), 5.4)

    strap = font(REG, 15)
    s = "MORNING EDITION"
    d.text((W - 32 - text_w(d, s, strap), 25), s, font=strap, fill=(150, 168, 186))

    date = "FRIDAY 27 NOVEMBER 2026"
    df, dtrack = fit_tracked(d, date, BOLD, W - 64, 66, 40, tracking_ratio=0.02)
    tw = tracked_w(d, date, df, dtrack)
    tracked(d, ((W - tw) / 2, 50), date, df, (255, 255, 255), dtrack)


def draw_lead(d, overflow):
    box = (0, LEAD_TOP, W, LEAD_TOP + LEAD_H)
    kicker, headline, deck, accent = LEAD
    panel(d, box, kicker, headline, deck, accent, icon_stars, overflow,
          icon_s=56, head_hi=48, deck_hi=20, pad_x=32)
    d.rectangle([0, LEAD_TOP + LEAD_H - 3, W, LEAD_TOP + LEAD_H], fill=RED)


def draw_grid(d, overflow):
    col_w = W // 2
    row_h = (GRID_BOTTOM - GRID_TOP) / 2.0
    for i, (kicker, headline, deck, accent, icon) in enumerate(STORIES):
        r, c = divmod(i, 2)
        x0 = c * col_w
        y0 = GRID_TOP + r * row_h
        panel(d, (x0, y0, x0 + col_w, y0 + row_h), kicker, headline, deck,
              accent, icon, overflow)

    d.line([col_w, GRID_TOP, col_w, GRID_BOTTOM], fill=RULE, width=2)
    y = round(GRID_TOP + row_h)
    d.line([0, y, W, y], fill=RULE, width=2)
    d.line([0, GRID_TOP, W, GRID_TOP], fill=RULE, width=2)
    d.line([0, GRID_BOTTOM, W, GRID_BOTTOM], fill=RULE, width=2)


FOOTER_ITEMS = [
    "ALSO:",
    "S&P cuts France's outlook to negative",
    "Canada's top court upholds Quebec religious-symbols ban",
    "OpenAI countersues Apple over trade secrets",
    "Cheaper HIV-prevention shot arrives in Zambia",
    "New Zealand election leaves coalition short of a majority, 65 of 130 seats",
    "Taiwan holds local elections",
    "Gunmen kill 17 in Nigeria's Plateau State",
    "14 found dead on migrant boat off the Canary Islands",
    "South Sudan lifts state of emergency in four states",
    "Myanmar rejects parts of ICJ genocide ruling",
    "Mexico files complaint over DEA tip line",
    "Black Friday: online sales rise as shoppers hunt discounts",
]


def draw_footer(d):
    d.rectangle([0, FOOTER_TOP, W, H], fill=FOOT_BG)
    d.line([0, FOOTER_TOP, W, FOOTER_TOP], fill=RULE, width=2)
    f = font(BOLD, 14)
    sep = " · "
    tokens = [it + (" " if i == 0 else sep) for i, it in enumerate(FOOTER_ITEMS)]
    tokens[-1] = FOOTER_ITEMS[-1]

    lines, cur = [], ""
    for tok in tokens:
        trial = cur + tok
        if not cur or text_w(d, trial.rstrip(), f) <= W - 64:
            cur = trial
        else:
            lines.append(cur.rstrip())
            cur = "   " + tok
    if cur.strip():
        lines.append(cur.rstrip())

    block_h = len(lines) * 20
    y = FOOTER_TOP + (H - FOOTER_TOP - block_h) / 2 - 2
    for line in lines:
        d.text((32, y), line, font=f, fill=INK)
        y += 20
    return lines


if __name__ == "__main__":
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_banner(d)
    overflow = []
    draw_lead(d, overflow)
    draw_grid(d, overflow)
    foot_lines = draw_footer(d)
    img.save("entry.png", format="PNG", optimize=True)

    print("footer lines:", len(foot_lines))
    for line in foot_lines:
        print("  |", line)
    print("overflow:", overflow if overflow else "none")

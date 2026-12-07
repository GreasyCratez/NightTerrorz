#!/usr/bin/env python3
"""Night Terrorz skin: writes Plugin Skins (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

The look is GreasyCratez "true colors", done clean: a graphite panel, bone print, red as the one accent, smooth black
knobs with a red arc, no textures. The motif is a small baku (the dream-eating tapir) in the header.

Two tabs (function keys):
  SKY     the face, in three Q-Link columns of four (read top to bottom, knobs above switches):
            ECHO   Time, Feedback, Mix, Sync
            STARS  Drift, Spread, Taps, Pattern
            CLOUD  Nebula, Dark, Level
  BENT    the circuit-bent board (tools/bent_board.py, shared by the family; tools/bent_spec.py), two columns of four.

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>] [--marker-font <path, mock-ups only>]
"""
import argparse
import json
import math
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action, knob_filmstrip_data,  # noqa: E402
                    button_data, knob_overlay_data, overlay_component)
import bent_board  # noqa: E402
import bent_spec   # noqa: E402

FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")

# ------------------------------------------------------------------------------------------------------------------
# Parameters: a mirror of src/nt_params.h (checked against build/params.json)
# ------------------------------------------------------------------------------------------------------------------
PARAMS = ["Level", "Time", "Taps", "Pattern", "Feedback", "Drift", "Dark", "Nebula", "Spread", "Mix", "Sync",
          "Walk", "Sweat", "Terror", "Gasp", "Finger", "Haze", "Diode", "Bend", "Engage"]
P = {n: i for i, n in enumerate(PARAMS)}
CHOICES = {"Taps": ["1", "2", "3", "4"], "Pattern": ["Even", "Dotted", "Golden"], "Diode": ["Si", "Ge", "LED"]}
BOOLS = ["Sync", "Bend", "Engage"]
BENT_PROGRAM_COLUMN = ["Walk", "Sweat", "Terror", "Gasp"]


def H(name):
    return "Parameter %d" % P[name]


# ------------------------------------------------------------------------------------------------------------------
# Palette: graphite, bone, red
# ------------------------------------------------------------------------------------------------------------------
BONE = (238, 236, 230)
BONE_DIM = (170, 168, 162)
RED = (226, 38, 43)
RED_HI = (250, 92, 94)
BG_TOP, BG_BOT = (34, 35, 39), (18, 19, 21)
CARD, CARD_LINE = (42, 43, 48), (66, 67, 73)
INSET = (24, 25, 28)
BTN_OFF, BTN_LINE = (50, 51, 57), (86, 87, 94)
W, HT = 1280, 628
SS = 4

KNOB = 84
CELL_W = 286                       # a knob row: the knob, then its name and value
VAL_X, VAL_W, VAL_H = 98, 188, 30
ROW_H, ROW_PITCH = 84, 100
CARD_W, CARD_GAP = 330, 40
FRAME_PAD = 12
CARD_TOP, TITLE_H = 98, 40
NAME_W = 98                        # the name of a button row, left of its buttons


def font(path, size):
    return ImageFont.truetype(path, size)


def rgba(rgb, a=255):
    return tuple(rgb) + (a,)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def tracked(d, xy, text, fnt, fill, track=1.5, anchor="mm"):
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else (xy[0] - total if anchor[0] == "r" else xy[0])
    asc, desc = fnt.getmetrics()
    y = xy[1] - (asc + desc) / 2 + desc * 0.35 if anchor[1] == "m" else xy[1]
    for ch, w_ in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill)
        x += w_ + track
    return total


def downsample(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def vgradient(w, h, c1, c2):
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=mix(c1, c2, y / max(1, h - 1)))
    return im


def radial(size, inner, outer, centre=(0.5, 0.5), power=1.0):
    im = Image.new("RGB", (size, size))
    px = im.load()
    cx, cy = centre[0] * size, centre[1] * size
    r = size / 2
    for y in range(size):
        for x in range(size):
            px[x, y] = mix(inner, outer, min(1.0, math.hypot(x - cx, y - cy) / r) ** power)
    return im


def circle_mask(size, r, cx, cy):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    return m


# ------------------------------------------------------------------------------------------------------------------
# Pieces
# ------------------------------------------------------------------------------------------------------------------
def knob_strip(size=KNOB, frames=127, sweep=300.0):
    """A smooth black knob with a bone indicator, inside a dim track with a red arc that grows with the value."""
    big = size * SS
    c = big / 2
    base = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([c - big * 0.30, c - big * 0.26, c + big * 0.30, c + big * 0.36], fill=(0, 0, 0, 170))
    base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(big * 0.03)))
    disc_r = big * 0.31
    base.paste(radial(big, (72, 73, 78), (12, 12, 14), centre=(0.40, 0.33), power=0.9), (0, 0), circle_mask(big, disc_r, c, c))
    d = ImageDraw.Draw(base)
    d.ellipse([c - disc_r, c - disc_r, c + disc_r, c + disc_r], outline=(104, 105, 112, 255), width=int(SS * 1.1))
    top_r = disc_r * 0.72
    base.paste(radial(big, (46, 47, 51), (18, 18, 20), centre=(0.42, 0.36), power=1.0), (0, 0), circle_mask(big, top_r, c, c))
    ImageDraw.Draw(base).ellipse([c - top_r, c - top_r, c + top_r, c + top_r], outline=(8, 8, 10, 255), width=SS)
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    ar = big * 0.455
    box = [c - ar, c - ar, c + ar, c + ar]
    start = 270.0 - sweep / 2
    for fi in range(frames):
        v = fi / (frames - 1)
        im = base.copy()
        dd = ImageDraw.Draw(im)
        dd.arc(box, start, start + sweep, fill=(84, 85, 92, 255), width=int(SS * 3))
        if v > 0.004:
            dd.arc(box, start, start + sweep * v, fill=rgba(RED), width=int(SS * 3.4))
        ang = math.radians(start + sweep * v)
        p0 = (c + math.cos(ang) * top_r * 0.28, c + math.sin(ang) * top_r * 0.28)
        p1 = (c + math.cos(ang) * top_r * 0.92, c + math.sin(ang) * top_r * 0.92)
        w_ = SS * 3.2
        dd.line([p0, p1], fill=rgba(BONE), width=int(w_))
        for q in (p0, p1):
            dd.ellipse([q[0] - w_ / 2, q[1] - w_ / 2, q[0] + w_ / 2, q[1] + w_ / 2], fill=rgba(BONE))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip


def label_button(text, on, w, h, size=17):
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if on:
        d.rounded_rectangle([SS, SS, w * SS - SS, h * SS - SS], radius=9 * SS, fill=rgba(RED), outline=rgba(RED_HI), width=SS)
    else:
        d.rounded_rectangle([SS, SS, w * SS - SS, h * SS - SS], radius=9 * SS, fill=rgba(BTN_OFF), outline=rgba(BTN_LINE), width=SS)
    tracked(d, (w * SS / 2, h * SS / 2), text, font(FONT_SEMI, size * SS), rgba((20, 20, 22) if on else BONE), track=1.4 * SS)
    return downsample(im, w, h)


def baku_head(d, ox, oy, s, col):
    """The header motif: a baku (tapir) head in profile, drawn simply: round head, drooping snout, ear, closed eye."""
    def e(cx, cy, rx, ry, fill=None, outline=None, width=2):
        d.ellipse([ox + (cx - rx) * s, oy + (cy - ry) * s, ox + (cx + rx) * s, oy + (cy + ry) * s], fill=fill, outline=outline, width=int(width * SS))
    e(30, 26, 18, 16, fill=col)                                  # head
    e(14, 36, 14, 8, fill=col)                                   # the snout
    e(5, 41, 6, 5, fill=col)                                     # its tip, hanging down
    e(38, 11, 6, 8, fill=col)                                    # ear
    e(26, 23, 2.4, 2.4, fill=(30, 31, 35))                       # eye
    e(42, 38, 11, 9, fill=col)                                   # neck
    for k in range(3):                                           # z z z: it eats the dream, you sleep
        d.text((ox + (52 + k * 9) * s, oy + (6 - k * 4) * s), "z", font=font(FONT_SEMI, int((12 + k * 3) * s)), fill=rgba(RED))


def linear(w, h, c1, c2, angle_deg=90):
    im = Image.new("RGB", (w, h))
    px = im.load()
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    proj = [x * dx + y * dy for x, y in ((0, 0), (w, 0), (0, h), (w, h))]
    lo, hi = min(proj), max(proj)
    for y in range(h):
        for x in range(w):
            px[x, y] = mix(c1, c2, (x * dx + y * dy - lo) / (hi - lo))
    return im


def circle_mask(size, r, cx=None, cy=None):
    m = Image.new("L", (size, size), 0)
    cx = size / 2 if cx is None else cx
    cy = size / 2 if cy is None else cy
    ImageDraw.Draw(m).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    return m


class Layer:
    """with Layer(im) as d: ... draws on a transparent layer that is alpha-composited onto im on exit."""

    def __init__(self, im):
        self.im = im
        self.lyr = Image.new("RGBA", im.size, (0, 0, 0, 0))

    def __enter__(self):
        return ImageDraw.Draw(self.lyr)

    def __exit__(self, *a):
        self.im.alpha_composite(self.lyr)


def chrome(big, r, cx, cy, light=(245, 245, 248), dark=(120, 118, 124), angle=60):
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    layer.paste(linear(big, big, light, dark, angle), (0, 0), circle_mask(big, r, cx, cy))
    return layer




def toggle_strip(size, positions):
    """Mini bat toggle seen from above (chrome nut and bat). positions: -1 left, 1 right per frame."""
    big = size * SS
    c = big / 2
    base = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([c - big * 0.30 + SS * 2, c - big * 0.30 + SS * 4, c + big * 0.30 + SS * 2, c + big * 0.30 + SS * 4],
                               fill=(0, 20, 20, 120))
    base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(SS * 3)))
    pts = [(c + big * 0.32 * math.cos(math.radians(60 * k + 30)), c + big * 0.32 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
    nut = linear(big, big, (236, 236, 240), (118, 118, 126), 50)
    m = Image.new("L", (big, big), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    base.paste(nut, (0, 0), m)
    ImageDraw.Draw(base).polygon(pts, outline=(80, 80, 88, 255), width=SS)
    base = Image.alpha_composite(base, chrome(big, big * 0.19, c, c, (214, 214, 220), (84, 84, 92)))
    ImageDraw.Draw(base).ellipse([c - big * 0.12, c - big * 0.12, c + big * 0.12, c + big * 0.12], fill=(30, 30, 34, 255))
    strip = Image.new("RGBA", (size, size * len(positions)), (0, 0, 0, 0))
    for fi, pos in enumerate(positions):
        im = base.copy()
        dd = ImageDraw.Draw(im)
        tip = (c + pos * big * 0.31, c)
        for k in range(14, 0, -1):
            t = k / 14
            w_ = big * (0.07 + 0.04 * (1 - t))
            px_ = c + (tip[0] - c) * t
            dd.ellipse([px_ - w_, c - w_, px_ + w_, c + w_], fill=rgba(mix((250, 250, 252), (128, 128, 136), 0.25 + 0.5 * (1 - t))))
        dd.ellipse([tip[0] - big * 0.10, tip[1] - big * 0.10, tip[0] + big * 0.10, tip[1] + big * 0.10], fill=(238, 238, 242, 255),
                   outline=(104, 104, 112, 255), width=SS)
        with Layer(im) as d2:
            d2.ellipse([tip[0] - big * 0.05, tip[1] - big * 0.07, tip[0] + big * 0.02, tip[1] - big * 0.01], fill=(255, 255, 255, 210))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip


def stomp(size, pressed=False):
    """Chrome footswitch from above: dark nut, chrome ring, domed cap."""
    big = size * SS
    c = big / 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([big * 0.04, big * 0.08, big * 0.98, big * 1.0], fill=(0, 20, 20, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(big * 0.03)))
    d = ImageDraw.Draw(im)
    pts = [(c + big * 0.47 * math.cos(math.radians(60 * k)), c + big * 0.47 * math.sin(math.radians(60 * k))) for k in range(6)]
    d.polygon(pts, fill=(36, 36, 40, 255))
    im = Image.alpha_composite(im, chrome(big, big * 0.39, c, c, (240, 240, 244), (92, 92, 100)))
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.39, c - big * 0.39, c + big * 0.39, c + big * 0.39], outline=(64, 64, 72, 255), width=SS)
    capr = big * (0.27 if not pressed else 0.255)
    im = Image.alpha_composite(im, chrome(big, capr, c, c + (SS * 2 if pressed else 0), (254, 254, 255), (136, 136, 146)))
    with Layer(im) as d:
        for k, a in enumerate((0.22, 0.16, 0.10)):
            d.ellipse([c - big * a, c - big * a, c + big * a, c + big * a], outline=(146, 146, 156, 150 - 35 * k), width=SS)
        d.ellipse([c - big * 0.15, c - big * 0.20, c - big * 0.02, c - big * 0.10], fill=(255, 255, 255, 170))
    return downsample(im, size, size)


def led_strip(size, colours):
    big = size * SS
    c = big / 2
    strip = Image.new("RGBA", (size, size * len(colours)), (0, 0, 0, 0))
    for fi, col in enumerate(colours):
        im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        if col:
            glow = Image.new("RGBA", (big, big), rgba(col, 0))
            ImageDraw.Draw(glow).ellipse([c - big * 0.48, c - big * 0.48, c + big * 0.48, c + big * 0.48], fill=rgba(col, 160))
            im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(big * 0.10)))
        im = Image.alpha_composite(im, chrome(big, big * 0.25, c, c, (240, 240, 244), (100, 98, 106)))
        d = ImageDraw.Draw(im)
        d.ellipse([c - big * 0.16, c - big * 0.16, c + big * 0.16, c + big * 0.16], fill=rgba(col if col else (84, 26, 30)))
        if col:
            d.ellipse([c - big * 0.08, c - big * 0.08, c + big * 0.08, c + big * 0.08], fill=rgba(mix(col, (255, 255, 255), 0.6)))
        with Layer(im) as d2:
            d2.ellipse([c - big * 0.10, c - big * 0.12, c - big * 0.01, c - big * 0.05], fill=(255, 255, 255, 150))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip




# ------------------------------------------------------------------------------------------------------------------
# Layout: an upright stompbox (two strips = two Q-Link columns) and an outboard panel beside it (a third column)
# ------------------------------------------------------------------------------------------------------------------
PX0, PY0, PW, PH = 230, 8, 480, 614            # the enclosure
COL_CX = (PX0 + 125, PX0 + 355)                # centres of the pedal's two strips
KCELL_W, KCELL_H = 130, 134                    # a pedal knob: name, knob, value
KNOB_Y, VAL_Y = 22, 110                        # inside the cell
TCELL_H = 102                                  # toggle / stepped-knob cell
LED_S, FOOT_S = 28, 86
PANEL_X, PANEL_W = 760, 290
ROW_X0 = PANEL_X + 20                          # outboard knob rows: knob, then name and value
PCELL_W, PVAL_X, PVAL_W = 250, 98, 152
PROW_Y0, PROW_PITCH = 156, 112
TAP_KNOB = 64
STRIP = {
    0: [("knob", "Time", 108), ("knob", "Feedback", 244), ("lever", "Pattern", 384), ("foot", "Engage", None)],
    1: [("knob", "Mix", 108), ("knob", "Drift", 244), ("steps", "Taps", 384), ("foot", "Sync", None)],
}
PANEL = ["Nebula", "Dark", "Spread", "Level"]
LED_Y, FOOT_Y = 506, 568                        # centres
CAPS = {"Pattern": ["EVEN", "DOT", "GOLD"]}
CAP_W, CAP_H = 43, 22
PARAM_LABEL = {"Time": "TIME", "Feedback": "FEEDBACK", "Mix": "MIX", "Drift": "DRIFT", "Spread": "SPREAD",
               "Nebula": "NEBULA", "Dark": "DARK", "Level": "LEVEL", "Pattern": "PATTERN", "Taps": "TAPS"}


def widgets():
    wg = []
    for ci in (0, 1):
        cx = COL_CX[ci]
        for kind, p, y in STRIP[ci]:
            if kind == "knob":
                wg.append(dict(kind="knob", param=p, x=cx - KCELL_W // 2, y=y, w=KCELL_W, h=KCELL_H, bank=ci))
            elif kind == "steps":
                wg.append(dict(kind="steps", param=p, x=cx - KCELL_W // 2, y=y, w=KCELL_W, h=TCELL_H, bank=ci))
            elif kind == "lever":
                wg.append(dict(kind="lever", param=p, x=cx - KCELL_W // 2, y=y, w=KCELL_W, h=TCELL_H, bank=ci))
                for k, t in enumerate(CAPS[p]):
                    wg.append(dict(kind="legend", param=p, idx=k, n=3, x=cx - 64 + k * CAP_W, y=y + 20 + 56 + 4, w=CAP_W, h=CAP_H,
                                   img="cap_%d" % k, text=t, bank=ci))
            else:
                wg.append(dict(kind="led", param=p, x=cx - 30 - LED_S // 2, y=LED_Y - LED_S // 2, w=LED_S, h=LED_S, bank=ci))
                wg.append(dict(kind="stomp", param=p, x=cx - FOOT_S // 2, y=FOOT_Y - FOOT_S // 2, w=FOOT_S, h=FOOT_S, bank=ci))
    for ri, p in enumerate(PANEL):
        wg.append(dict(kind="row", param=p, x=ROW_X0, y=PROW_Y0 + ri * PROW_PITCH, w=PCELL_W, h=KNOB, bank=2))
    return wg


def frame_rect(bank):
    boxes = [(w["x"], w["y"], w["w"], w["h"]) for w in widgets() if w["bank"] == bank]
    # the LED sits inside its strip's width: it never sets the frame's sides
    boxes = [b for b in boxes if b[2] != LED_S]
    l = min(b[0] for b in boxes) - FRAME_PAD
    t = min(b[1] for b in boxes) - FRAME_PAD
    r = max(b[0] + b[2] for b in boxes) + FRAME_PAD
    bt = max(b[1] + b[3] for b in boxes) + FRAME_PAD
    return (l, t, r - l, bt - t)


def qrects():
    return [frame_rect(b) for b in (0, 1, 2)]


def column_params(bank):
    return [w["param"] for w in widgets() if w["bank"] == bank and w["kind"] in ("knob", "row", "steps", "lever", "stomp")]


def enclosure(im, x0, y0, w, h, top, bot, outline, radius=34):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 3, y0 + 6, x0 + w + 3, y0 + h + 6], radius=radius, fill=(0, 0, 0, 160))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    body = linear(w, h, top, bot, 80).convert("RGBA")
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    im.paste(body, (x0, y0), m)
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([x0, y0, x0 + w - 1, y0 + h - 1], radius=radius, outline=rgba(outline, 210), width=2)
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).rounded_rectangle([x0 + 3, y0 + 3, x0 + w - 4, y0 + h - 4], radius=radius - 3, outline=(255, 255, 255, 40), width=1)
    im.alpha_composite(hl)


def jacks(im):
    """Jacks peeking over the top edge, with their small print: OUTPUT L R, 9VDC, INPUT L R."""
    d = ImageDraw.Draw(im, "RGBA")
    xs = (PX0 + 62, PX0 + 168, PX0 + 240, PX0 + 312, PX0 + 418)
    for x in xs:
        d.rounded_rectangle([x - 16, 0, x + 16, PY0 + 4], radius=3, fill=(14, 14, 16, 255))
        d.rectangle([x - 10, 0, x + 10, 3], fill=(120, 120, 128, 255))
    f = font(FONT_SEMI, 11)
    ink = rgba(BONE_DIM, 230)
    for x, t in ((xs[0], "L"), ((xs[0] + xs[1]) // 2, "OUTPUT"), (xs[1], "R"), (xs[2], "9VDC"), (xs[3], "L"), ((xs[3] + xs[4]) // 2, "INPUT"), (xs[4], "R")):
        tracked(d, (x, PY0 + 22), t, f, ink, track=1)


def screws(im):
    d = ImageDraw.Draw(im, "RGBA")
    for x, y in ((PX0 + 26, PY0 + 40), (PX0 + PW - 26, PY0 + 40), (PX0 + 26, PY0 + PH - 22), (PX0 + PW - 26, PY0 + PH - 22)):
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(88, 89, 96, 255), outline=(20, 20, 22, 255), width=1)
        d.line([(x - 5, y - 3), (x + 5, y + 3)], fill=(30, 30, 33, 255), width=2)


def draw_background():
    im = vgradient(W, HT, (22, 23, 26), (12, 12, 14)).convert("RGBA")
    enclosure(im, PX0, PY0, PW, PH, (56, 57, 63), (30, 31, 35), (104, 105, 112))
    jacks(im)
    screws(im)
    d = ImageDraw.Draw(im, "RGBA")
    # logo: the baku and the name, with the red rule under it
    baku = Image.new("RGBA", (120 * SS, 70 * SS), (0, 0, 0, 0))
    baku_head(ImageDraw.Draw(baku), 4, 14, SS * 0.8, rgba(BONE))
    im.alpha_composite(downsample(baku, 120, 70), (PX0 + 372, 28))
    tracked(d, (PX0 + 44, 62), "NIGHT TERRORZ", font(FONT_SEMI, 31), rgba(BONE), track=3.5, anchor="lm")
    d.line([(PX0 + 40, 82), (PX0 + PW - 40, 82)], fill=rgba(RED), width=2)
    fname, fsmall = font(FONT_SEMI, 16), font(FONT_SEMI, 14)
    for wd in widgets():
        k, p = wd["kind"], wd["param"]
        if k == "knob":
            tracked(d, (wd["x"] + wd["w"] / 2, wd["y"] + 10), PARAM_LABEL[p], fname, rgba(BONE), track=2.2)
            d.rounded_rectangle([wd["x"] + 5, wd["y"] + VAL_Y, wd["x"] + wd["w"] - 5, wd["y"] + VAL_Y + 24], radius=7, fill=rgba(INSET), outline=rgba((20, 20, 22)))
        elif k in ("lever", "steps"):
            tracked(d, (wd["x"] + wd["w"] / 2, wd["y"] + 10), PARAM_LABEL[p], fname, rgba(BONE), track=2.2)
            if k == "steps":
                cx, cy = wd["x"] + wd["w"] / 2, wd["y"] + 26 + TAP_KNOB / 2 + 2
                for i in range(4):
                    a = math.radians(120 + 300 * i / 3)
                    tracked(d, (cx + math.cos(a) * 46, cy + math.sin(a) * 46), str(i + 1), fname, rgba(BONE_DIM), track=0)
        elif k == "stomp":
            lbl = "ENGAGE" if p == "Engage" else "SYNC"
            tracked(d, (wd["x"] + wd["w"] / 2 - 12, LED_Y), lbl, fsmall, rgba(BONE_DIM), track=2.0, anchor="lm")
    # the outboard panel
    pr = frame_rect(2)
    box = (PANEL_X, 100, PANEL_X + PANEL_W, pr[1] + pr[3] + 10)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([box[0] + 2, box[1] + 4, box[2] + 2, box[3] + 5], radius=16, fill=(0, 0, 0, 100))
    ld.rounded_rectangle(box, radius=16, fill=rgba(CARD), outline=rgba(CARD_LINE), width=2)
    ld.rectangle([box[0] + 18, 114, box[0] + 24, 126], fill=rgba(RED))
    im.alpha_composite(lay)
    d = ImageDraw.Draw(im, "RGBA")
    tracked(d, (box[0] + 34, 121), "OUTBOARD", font(FONT_SEMI, 20), rgba(BONE), track=3.0, anchor="lm")
    tracked(d, (box[2] - 16, 121), "NOT ON THE PEDAL", font(FONT_MED, 11), rgba(BONE_DIM), track=1.5, anchor="rm")
    for wd in widgets():
        if wd["kind"] == "row":
            x, y = wd["x"], wd["y"]
            d.rounded_rectangle([x + PVAL_X, y + 44, x + PVAL_X + PVAL_W, y + 44 + VAL_H], radius=8, fill=rgba(INSET), outline=rgba((58, 59, 64)))
            tracked(d, (x + PVAL_X + 2, y + 24), PARAM_LABEL[wd["param"]], fname, rgba(BONE_DIM), track=2.4, anchor="lm")
    tracked(d, (W - 44, 40), "CRATE-DUG FILTH • MADE FOR MPC", font(FONT_MED, 16), rgba(BONE_DIM), track=3.0, anchor="rm")
    tracked(d, (W - 44, 64), "© GreasyCratez", font(FONT_MED, 14), rgba((110, 110, 106)), track=2.0, anchor="rm")
    return im


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
FONT_NAME = "Titillium Web"


def label(kind, colour, height, just="horizontallyCentred verticallyCentred", style="SemiBold", handle="Data"):
    return Obj([("version", 1),
                ("textStyle", obj(("version", 1),
                                  ("font", obj(("version", 1), ("name", FONT_NAME), ("style", style), ("height", float(height)))),
                                  ("colour", colour), ("justification", just), ("case", "Original"))),
                ("type", kind), ("handleName", handle)])


def focus_child(w, h):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "14ffffff"), ("outlineColour", argb(RED)),
                                       ("backgroundInset", 2.0), ("outlineThickness", 1.0)),
                 "0 0 %d %d" % (w, h), "No", "Show", "WhenFocussed")


def acts(overlay="knob overlay"):
    return [action("Mouse Down", "Q-Link", "Data", ""), action("Double Click", "Show Overlay", "Data", overlay),
            action("Enter Pressed", "Show Overlay", "Data", overlay)]


def defs_cells():
    kn = knob_filmstrip_data("knob_%d.png" % KNOB, 127)
    defs = []
    defs.append(("pedal_knob", component_definition(acts(), [
        focus_child(KCELL_W, KCELL_H),
        entry("knob", "Knob", kn, "%d %d %d %d" % ((KCELL_W - KNOB) // 2, KNOB_Y, KNOB, KNOB), "No", "Show", "Always"),
        entry("value", "Label", label("Value", argb(BONE), 20.0), "5 %d %d 24" % (VAL_Y, KCELL_W - 10), "No", "Show", "Always")],
        "00000000")))
    defs.append(("panel_row", component_definition(acts(), [
        focus_child(PCELL_W, KNOB),
        entry("knob", "Knob", kn, "0 0 %d %d" % (KNOB, KNOB), "No", "Show", "Always"),
        entry("value", "Label", label("Value", argb(BONE), 22.0, "horizontallyLeft verticallyCentred"),
              "%d 44 %d %d" % (PVAL_X + 10, PVAL_W - 14, VAL_H), "No", "Show", "Always")], "00000000")))
    defs.append(("steps_knob", component_definition(acts(), [
        focus_child(KCELL_W, TCELL_H),
        entry("knob", "Knob", knob_filmstrip_data("knob_%d.png" % TAP_KNOB, 127), "%d 28 %d %d" % ((KCELL_W - TAP_KNOB) // 2, TAP_KNOB, TAP_KNOB),
              "No", "Show", "Always")], "00000000")))
    defs.append(("lever3", component_definition(acts(), [
        focus_child(KCELL_W, 82),
        entry("lever", "Knob", knob_filmstrip_data("tog3.png", 3, drag="Horizontal"), "%d 20 56 56" % ((KCELL_W - 56) // 2),
              "No", "Show", "Always")], "00000000")))
    return defs


def rs(r):
    return "%d %d %d %d" % tuple(r)


def build_tui():
    bgc = "ff121316"
    defs = defs_cells()
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), bgc)))
    children = []
    for wd in widgets():
        p, k = wd["param"], wd["kind"]
        remap = [("Data", H(p))]
        box = "%d %d %d %d" % (wd["x"], wd["y"], wd["w"], wd["h"])
        hd = obj(("version", 1), ("handleName", "Data"))
        if k == "knob":
            children.append(entry(p, "pedal_knob", hd, box, "Yes", "Hide", "Always", remap=remap))
        elif k == "row":
            children.append(entry(p, "panel_row", hd, box, "Yes", "Hide", "Always", remap=remap))
        elif k == "steps":
            children.append(entry(p, "steps_knob", hd, box, "Yes", "Hide", "Always", remap=remap))
        elif k == "lever":
            children.append(entry(p + " lever", "lever3", hd, "%d %d %d 82" % (wd["x"], wd["y"], wd["w"]), "Yes", "Hide", "Always", remap=remap))
        elif k == "legend":
            children.append(entry("%s %d" % (p, wd["idx"]), "Button", button_data(wd["img"] + "_on.png", wd["img"] + "_off.png", wd["idx"], wd["n"]),
                                  box, "No", "Hide", "Always", remap=remap))
        elif k == "stomp":
            children.append(entry(p, "Button", button_data("stomp_on.png", "stomp_off.png", 1, 1), box, "No", "Hide", "Always", remap=remap))
        elif k == "led":
            strip = obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", "led_red.png"), ("numFrames", 2), ("handleName", "Data"))
            children.append(entry(p + " led", "Image", strip, box, "No", "Hide", "Always", remap=remap))
    bdefs, bchildren, brects = bent_board.tui_page(bent_spec.SPEC, H)
    defs.extend(bdefs.items())
    tabs = [obj(("version", 1), ("tabName", "PEDAL"), ("fnKeyIndex", 0), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], children, bgc, bg_image="bg_pedal.png")),
                ("qlinkBoundsData", [rs(r) for r in qrects()])),
            obj(("version", 1), ("tabName", "BENT"), ("fnKeyIndex", 1), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], bchildren, bgc, bg_image="bg_bent.png")),
                ("qlinkBoundsData", brects))]
    replacements = [obj(("key", H(n)), ("value", list(ch))) for n, ch in CHOICES.items()]
    replacements += [obj(("key", H(n)), ("value", ["Off", "On"])) for n in BOOLS]
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements),
               ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("tabs", tabs))
    return obj(("pageData", page))


def build_qlinks():
    def qmap_cols(cols):
        m = {}
        for g, params in enumerate(cols):
            for i, p in enumerate(params):
                m[13 + g - 4 * i] = P[p]
        return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))

    face = [column_params(b) for b in (0, 1, 2)]
    entries = [obj(("Tab", 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap_cols(face))),
               obj(("Tab", 2), ("SubTab", 1), ("Bank Direction", "Column"),
                   ("Q-Links", qmap_cols(bent_spec.qlink_columns(bent_spec.SPEC))))]
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))),
               ("Program Mode Q-Links", qmap_cols(face + [BENT_PROGRAM_COLUMN])))


def check_layout():
    errs = []
    wg = widgets()
    for i, a in enumerate(wg):
        if a["x"] < 0 or a["y"] < 0 or a["x"] + a["w"] > W or a["y"] + a["h"] > HT:
            errs.append("off page: %s" % a["param"])
        for b in wg[i + 1:]:
            if a["kind"] == "led" or b["kind"] == "led" or (a["kind"] == "legend" and b["kind"] == "lever") or (b["kind"] == "legend" and a["kind"] == "lever"):
                continue
            if a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]:
                errs.append("overlap: %s / %s" % (a["param"], b["param"]))
    for bank in (0, 1, 2):
        fx, fy, fw, fh = frame_rect(bank)
        for w in wg:
            inside = w["x"] >= fx and w["y"] >= fy and w["x"] + w["w"] <= fx + fw and w["y"] + w["h"] <= fy + fh
            touches = w["x"] < fx + fw and fx < w["x"] + w["w"] and w["y"] < fy + fh and fy < w["y"] + w["h"]
            if w["bank"] == bank and not inside:
                errs.append("bank %d: %s not inside its Q-Link frame" % (bank, w["param"]))
            if w["bank"] != bank and touches:
                errs.append("bank %d: frame touches %s" % (bank, w["param"]))
    if errs:
        sys.exit("make_skin layout check:\n  " + "\n  ".join(errs))


DEMO = {"Level": 0.8, "Time": 0.62, "Taps": 2, "Pattern": 2, "Feedback": 0.45, "Drift": 0.35, "Dark": 0.35, "Nebula": 0.3, "Spread": 0.6,
        "Mix": 0.35, "Sync": 0, "Engage": 1}
DEMO_TEXT = {"Level": "+0.0 dB", "Time": "482 ms", "Feedback": "45 %", "Mix": "35 %", "Drift": "35 %", "Dark": "11.6 kHz", "Nebula": "30 %",
             "Spread": "60 %"}


def frame(img, k, frames):
    hh = img.height // frames
    return img.crop((0, k * hh, img.width, (k + 1) * hh))


def render_preview(bg, assets, qrect):
    im = bg.copy()
    d = ImageDraw.Draw(im, "RGBA")
    vf = font(FONT_SEMI, 20)
    for wd in widgets():
        p, k = wd["param"], wd["kind"]
        if k == "knob":
            im.alpha_composite(frame(assets["knob_84.png"], int(round(DEMO[p] * 126)), 127), (wd["x"] + (KCELL_W - KNOB) // 2, wd["y"] + KNOB_Y))
            d.text((wd["x"] + wd["w"] / 2, wd["y"] + VAL_Y + 12), DEMO_TEXT[p], font=vf, fill=rgba(BONE), anchor="mm")
        elif k == "row":
            im.alpha_composite(frame(assets["knob_84.png"], int(round(DEMO[p] * 126)), 127), (wd["x"], wd["y"]))
            d.text((wd["x"] + PVAL_X + 10, wd["y"] + 44 + VAL_H / 2), DEMO_TEXT[p], font=font(FONT_SEMI, 22), fill=rgba(BONE), anchor="lm")
        elif k == "steps":
            im.alpha_composite(frame(assets["knob_64.png"], int(round(DEMO[p] / 3 * 126)), 127), (wd["x"] + (KCELL_W - TAP_KNOB) // 2, wd["y"] + 28))
        elif k == "lever":
            im.alpha_composite(frame(assets["tog3.png"], DEMO[p], 3), (wd["x"] + (KCELL_W - 56) // 2, wd["y"] + 20))
        elif k == "legend":
            im.alpha_composite(assets[wd["img"] + ("_on.png" if DEMO[p] == wd["idx"] else "_off.png")], (wd["x"], wd["y"]))
        elif k == "led":
            im.alpha_composite(frame(assets["led_red.png"], DEMO[p], 2), (wd["x"], wd["y"]))
        elif k == "stomp":
            im.alpha_composite(assets["stomp_on.png" if DEMO[p] else "stomp_off.png"], (wd["x"], wd["y"]))
    for r in qrect:
        x, y, w, h = r
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def check_params(params_json):
    with open(params_json, encoding="utf-8") as f:
        params = json.load(f)["params"]
    names = [p["name"] for p in params]
    if names != PARAMS:
        for i, (a, b) in enumerate(zip(names, PARAMS)):
            if a != b:
                sys.exit('make_skin: parameter %d is "%s", the skin expects "%s"' % (i, a, b))
        sys.exit("make_skin: the plugin has %d parameters, the skin expects %d" % (len(names), len(PARAMS)))
    for p in params:
        if p["name"] in CHOICES and p.get("choices") and p["choices"] != CHOICES[p["name"]]:
            sys.exit("make_skin: choices of %s differ: %s" % (p["name"], p["choices"]))


def cap_image(text, on, w, h):
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if on:
        d.rounded_rectangle([SS, SS, w * SS - SS, h * SS - SS], radius=h * SS // 2 - SS, fill=rgba(RED))
    tracked(d, (w * SS / 2, h * SS / 2), text, font(FONT_SEMI, 12 * SS), rgba((20, 20, 22) if on else BONE_DIM), track=0.8 * SS)
    return downsample(im, w, h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    ap.add_argument("--marker-font", default="sedgwick", help="sedgwick (ships) or a path to a font for mock-ups only")
    a = ap.parse_args()
    if a.marker_font != "sedgwick":
        bent_board.set_marker_font("slopdogz", a.marker_font)
    check_params(a.params)
    check_layout()
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    save("knob_84.png", knob_strip(84))
    save("knob_64.png", knob_strip(64))
    save("tog3.png", toggle_strip(56, [-1, 0, 1]))
    save("stomp_off.png", stomp(FOOT_S))
    save("stomp_on.png", stomp(FOOT_S, pressed=True))
    save("led_red.png", led_strip(LED_S, [None, RED]))
    for k, t in enumerate(CAPS["Pattern"]):
        for on in (0, 1):
            save("cap_%d_%s.png" % (k, "on" if on else "off"), cap_image(t, on, CAP_W, CAP_H))
    bg = draw_background()
    bg.convert("RGB").save(os.path.join(a.out, "bg_pedal.png"), optimize=True)
    bg_bent = bent_board.render_page(bent_spec.SPEC)
    bg_bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_tui()) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for n in os.listdir(a.preview):
            if n.endswith(".png"):
                os.remove(os.path.join(a.preview, n))
        render_preview(bg, assets, qrects()).convert("RGB").save(os.path.join(a.preview, "Night Terrorz - PEDAL.png"))
        bent_board.page_with_widgets(bg_bent, bent_spec.SPEC, assets, bent_spec.DEMO).convert("RGB").save(
            os.path.join(a.preview, "Night Terrorz - BENT.png"))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()

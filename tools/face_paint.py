"""The Night Terrorz face print (0.4.0): the flat artwork that is laid on the 3D box by tools/render_pedal.py.

    python tools/face_paint.py            writes tools/chassis/face.png (the texture)

Our own design, not a copy of any product: the freak-lab stompbox of the earlier skins as a midnight-indigo enamel box
under a gold and cream screen print.
- the Greasy.wtf mark in a banner at the top, the NIGHT TERRORZ wordmark in two lines with sparkles round it;
- seven knobs in three rows (red caps: MIX and DRIFT, gold caps: the rest), a printed scale round every knob and the
  name under it (a standing knob hides what is behind it, never what is under it);
- PATTERN, a 3-way toggle: even, dotted, golden;
- a picture window with the dream-eater (tools/fs_art.py, scene "baku"), a lamp and the ENGAGE footswitch.
TAPS and SYNC are on the control deck only. Everything is drawn from code with fixed seeds. Nothing is traced or
copied. MIT, (c) 2026 GreasyCratez.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_geom as G  # noqa: E402
import gc_mark  # noqa: E402
import fs_art  # noqa: E402

K = 5                                                # texture pixels per face unit
FONT_ARCHIVO = os.path.join(HERE, "fonts", "ArchivoBlack-Regular.ttf")
FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")

ENAMEL = (50, 52, 130)                               # the enamel (the 3D box uses the same colour)
CREAM = (240, 234, 214)
GOLD = (246, 208, 62)                                # the printed labels
PLUM = GOLD                                          # (label ink; name kept from the Weepz painter)
NAVY = (14, 14, 44)                                  # keylines and shadows
INK = (14, 12, 30)


def value_noise(w, h, cell, rng, sx=1.0):
    cw = max(1, int(cell * sx))
    small = rng.random((h // cell + 3, w // cw + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w + 2 * cw, h + 2 * cell), Image.BICUBIC)
    return np.asarray(im.crop((cw, cell, cw + w, cell + h)), np.float32) / 255.0


def font(path, size):
    return ImageFont.truetype(path, int(round(size * K)))


def P(pts):
    return [(x * K, y * K) for x, y in pts]


class Canvas:
    def __init__(self, base):
        self.im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def refresh(self):
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def text(self, xy, s, size, fill=CREAM, path=FONT_ARCHIVO, track=0.0, anchor="mm"):
        """Tracked text centred (or left / right anchored) on xy, in face units."""
        f = font(path, size)
        ws = [self.d.textlength(ch, font=f) for ch in s]
        total = sum(ws) + track * K * (len(s) - 1)
        x = xy[0] * K - (total / 2 if anchor[0] == "m" else (total if anchor[0] == "r" else 0))
        for ch, w_ in zip(s, ws):
            self.d.text((x, xy[1] * K), ch, font=f, fill=tuple(fill) + (255,), anchor="l" + anchor[1])
            x += w_ + track * K
        return total / K

    def line(self, pts, w=1.0, fill=CREAM, alpha=255):
        self.d.line(P(pts), fill=tuple(fill) + (alpha,), width=max(1, int(round(w * K))), joint="curve")

    def disc(self, cx, cy, r, fill, alpha=255):
        self.d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], fill=tuple(fill) + (alpha,))

    def ring(self, cx, cy, r, w, fill, alpha=255):
        self.d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], outline=tuple(fill) + (alpha,),
                       width=max(1, int(round(w * K))))

    def rrect(self, box, r, fill=None, outline=None, w=1.0, alpha=255):
        self.d.rounded_rectangle([v * K for v in box], radius=r * K, fill=None if fill is None else tuple(fill) + (alpha,),
                                 outline=None if outline is None else tuple(outline) + (alpha,), width=max(1, int(round(w * K))))

    def paste_mask(self, mask, xy, fill, alpha=255):
        layer = Image.new("RGBA", mask.size, tuple(fill) + (255,))
        layer.putalpha(mask.point(lambda v: v * alpha // 255))
        self.im.alpha_composite(layer, (int(round(xy[0])), int(round(xy[1]))))
        self.refresh()


# ----------------------------------------------------------------------------------------------------------------
# The ground: enamel with a faint orange peel
# ----------------------------------------------------------------------------------------------------------------
def ground():
    w, h = G.FW * K, G.FH * K
    rng = np.random.default_rng(3)
    peel = (value_noise(w, h, 3, rng) - 0.5) * 0.030 + (value_noise(w, h, 40 * K // 5 * 5 // 5, rng) - 0.5) * 0.05
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lum = 1.0 + peel - 0.05 * v
    return np.array(ENAMEL, np.float32)[None, None, :] * lum[..., None]


# ----------------------------------------------------------------------------------------------------------------
# Parts of the print
# ----------------------------------------------------------------------------------------------------------------
def banner(c):
    mw = 84
    m = gc_mark.mask(int(mw * K))
    c.paste_mask(m, ((G.FW / 2 - mw / 2) * K, (33 - m.height / K / 2) * K), CREAM)
    for side in (-1, 1):
        x0 = G.FW / 2 + side * 54
        x1 = G.FW / 2 + side * 128
        c.line([(x0, 33), (x1, 33)], w=0.7, fill=CREAM, alpha=210)
        c.disc(x1, 33, 1.8, CREAM, 230)
        c.line([(x0, 29), (x0 + side * 10, 29)], w=0.5, fill=CREAM, alpha=140)
        c.line([(x0, 37), (x0 + side * 10, 37)], w=0.5, fill=CREAM, alpha=140)


def pinstripe(c):
    c.rrect([19, 19, G.FW - 19, G.FH - 19], 15, outline=CREAM, w=0.9, alpha=230)


def sparkle(c, x, y, r, fill=GOLD, alpha=255):
    """A four-point star."""
    pts = []
    for k in range(8):
        a = math.pi / 4 * k
        rr = r if k % 2 == 0 else r * 0.28
        pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
    c.d.polygon(P(pts), fill=tuple(fill) + (alpha,))


def wordmark(c):
    f = font(FONT_ARCHIVO, 33)
    lines = (("NIGHT", G.WORD_BASE - 11, 5.0), ("TERRORZ", G.WORD_BASE + 19, 1.5))
    sh = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    placed = []
    for word, base, trk in lines:
        ws = [c.d.textlength(ch, font=f) for ch in word]
        track = trk * K
        total = sum(ws) + track * (len(word) - 1)
        x = G.FW * K / 2 - total / 2
        y = base * K
        for ch, w_ in zip(word, ws):
            sd.text((x + 2.2 * K, y + 2.6 * K), ch, font=f, fill=(4, 4, 24, 170), anchor="ls", stroke_width=int(1.8 * K))
            placed.append((x, y, ch))
            x += w_ + track
    c.im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(K * 1.0)))
    c.refresh()
    for x, y, ch in placed:
        c.d.text((x, y), ch, font=f, fill=NAVY + (255,), anchor="ls", stroke_width=int(2.2 * K))
    for x, y, ch in placed:
        c.d.text((x, y), ch, font=f, fill=GOLD + (255,), anchor="ls")
    # the stars round the lettering
    for (x, y, r) in ((34, 80, 5.5), (328, 76, 4.0), (322, 108, 6.0), (40, 112, 3.6), (292, 66, 3.0), (66, 68, 3.0)):
        sparkle(c, x, y, r, CREAM, 235)
    c.text((G.FW / 2, G.WORD_BASE + 31), "CONSTELLATION  DELAY", 9.5, CREAM, track=3.0, path=FONT_SEMI)


def scale_ticks(c, u, v, ink, kind):
    r0 = G.KNOB_R + 6.0
    n = {"dots": 9, "drops": 7}.get(kind, 11)
    for i in range(n):
        a = math.radians(-150 + 300 * i / (n - 1))
        end = i in (0, n - 1)
        x, y = u + r0 * math.sin(a), v - r0 * math.cos(a)
        if kind == "dots":
            c.disc(x, y, 1.5 if end else 1.15, ink, 235)
        elif kind == "drops":
            teardrop(c, x, y + 0.6, 1.3 + (0.9 if i / (n - 1) > 0.5 else 0.2) * i / (n - 1) * 2, ink, 235)
        else:
            rr = r0 + (4.4 if end else 2.6 if i == n // 2 else 1.6)
            c.line([(x, y), (u + rr * math.sin(a), v - rr * math.cos(a))], w=1.05 if end else 0.8, fill=ink, alpha=235)


SCALES = {"Time": ("TIME", "dots"), "Feedback": ("FEEDBACK", "ticks"), "Mix": ("MIX", "ticks"), "Drift": ("DRIFT", "dots"),
          "Nebula": ("NEBULA", "dots"), "Dark": ("DARK", "ticks"), "Spread": ("SPREAD", "ticks")}


def knob_scales(c):
    for name, (u, v) in G.KNOBS.items():
        label, kind = SCALES[name]
        ink = PLUM
        scale_ticks(c, u, v, ink, kind)
        c.text((u, v + 42), label, 12.0 if len(label) < 8 else 11.0, ink, path=FONT_ARCHIVO, track=1.2)


def pattern_labels(c):
    tx, ty = G.TOGGLE
    c.ring(tx, ty, 15.5, 0.9, PLUM, 200)
    for k, t in enumerate(("EVEN", "DOTTED", "GOLDEN")):
        c.text((tx + 25, ty - 21 + 21 * k), t, 8.5, PLUM, path=FONT_ARCHIVO, track=0.8, anchor="lm")
    c.text((tx, ty + 42), "PATTERN", 12.0, PLUM, track=1.2)


def plaque(c):
    u, v = G.PLAQUE
    c.rrect([u - 36, v - 26, u + 36, v + 20], 6, fill=NAVY)
    c.rrect([u - 33, v - 23, u + 33, v + 17], 4, outline=CREAM, w=0.6, alpha=210)
    c.text((u, v - 11), "GC-32", 13, CREAM, track=1.6)
    c.line([(u - 26, v + 1), (u + 26, v + 1)], w=0.5, fill=CREAM, alpha=150)
    c.text((u, v + 9), "CRATE-DUG FILTH", 5.2, CREAM, path=FONT_SEMI, track=0.9)


def picture(c):
    x0, y0, x1, y1 = G.WINDOW
    w, h = x1 - x0, y1 - y0
    art = fs_art.scene("baku", w, h, scale=K).convert("RGBA")
    mask = Image.new("L", art.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, art.width - 1, art.height - 1], radius=9 * K, fill=255)
    art.putalpha(mask)
    c.im.alpha_composite(art, (int(x0 * K), int(y0 * K)))
    c.refresh()
    c.rrect([x0, y0, x1, y1], 9, outline=NAVY, w=2.6)
    c.rrect([x0 - 3.5, y0 - 3.5, x1 + 3.5, y1 + 3.5], 12, outline=GOLD, w=0.8, alpha=220)


def footswitch_marks(c):
    u, v = G.FS
    c.ring(u, v, 40, 0.9, PLUM, 200)
    lu, lv = G.LED
    c.disc(lu, lv, G.LED_R + 2.6, (8, 8, 26), 255)
    c.ring(lu, lv, G.LED_R + 2.6, 0.7, CREAM, 230)
    c.text((lu - 30, lv), "BYPASS", 9.5, PLUM, track=1.4, anchor="rm", path=FONT_ARCHIVO)
    c.text((lu + 30, lv), "AWAKE", 9.5, PLUM, track=1.4, anchor="lm", path=FONT_ARCHIVO)
    c.text((u - 52, v), "ENGAGE", 11, PLUM, track=1.8, anchor="rm", path=FONT_ARCHIVO)
    c.text((u + 52, v), "TAP TO", 8, PLUM, track=1.4, anchor="lm", path=FONT_SEMI)
    c.text((u + 52, v + 10), "DREAM", 8, PLUM, track=1.4, anchor="lm", path=FONT_SEMI)


def paint():
    c = Canvas(ground())
    picture(c)
    wordmark(c)
    knob_scales(c)
    pattern_labels(c)
    plaque(c)
    footswitch_marks(c)
    pinstripe(c)
    c.rrect([108, 15, G.FW - 108, 24], 0, fill=ENAMEL)       # the stripe stops for the mark
    banner(c)
    return c.im.convert("RGB")


if __name__ == "__main__":
    out_dir = os.path.join(HERE, "chassis")
    os.makedirs(out_dir, exist_ok=True)
    im = paint()
    im.save(os.path.join(out_dir, "face.png"), optimize=True)
    print("face_paint: %dx%d -> %s" % (im.width, im.height, os.path.join(out_dir, "face.png")))

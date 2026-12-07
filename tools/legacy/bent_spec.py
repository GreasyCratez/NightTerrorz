"""bent_spec.py - Night Terrorz's BENT page: the constellation delay's board after a circuit bender got to it
(drawn by tools/bent_board.py, the family's shared board; this file only says what is on Night Terrorz's board).

The board is a four-tap delay: U1 is the delay line's RAM, U2 picks the taps (the constellation), the four film
capacitors C1-C4 and their resistors are the nebula allpasses, and Y1 is the clock crystal. The bends:
  WALK     a bodge wire hopping across the RAM's address lines      -> the read heads stumble: taps jump to new places
  SWEAT    two body contacts on a leaky electrolytic in the loop     -> hiss in the loop, the lows leak out
  TERROR   a red lead from the loop to an LED on a diode string      -> loop gain past unity into a harder clipper
  GASP     a cold joint on the tap selector's supply                 -> taps drop out at random
  FINGER   a finger on the crystal's timing cap                      -> slow wow and flutter on every tap
  HAZE     a trimmer on the allpass ladder, wired into the output    -> the smear leaks onto the wet signal too
  DIODE    three diodes taped above the switch: Si / Ge / LED        -> what the loop clips with
  BEND     the toggle that switches all of it in (down = the stock effect)
Midnight (grey-blue) solder mask, a baku (the dream-eating tapir) in the copper, REV GC-32.

Q-Links in COLUMNS (the house direction, 2026-12-05). The master bent_board.py draws two rows of four panels; this
file registers a two-column layout at run time (as The Lost Hertz does), so bent_board.py stays byte-identical to
MoodRing's master:
  left column  (Q-Link bank 1, spec "top")     Walk, Sweat, Terror, Gasp        (the four big bends)
  right column (Q-Link bank 2, spec "bottom")  Finger, Haze, Diode, BEND        (BEND last, bottom right)

The midnight mask and the baku are registered here, not in bent_board.py.
"""

import bent_board as bb

# ---- the two-column layout (registered into the shared board at import) --------------------------------------
COL_X = (40, 962)                 # left / right column of panels
ROW_Y = (44, 186, 328, 470)       # the four panels of a column, top to bottom


def _slot_box(row, col):
    """row 0 = the left column (spec "top"), row 1 = the right column (spec "bottom"); col = place, top to bottom."""
    return COL_X[row], ROW_Y[col], bb.SLOT_W, bb.SLOT_H


def _qlink_rects():
    """One tall rectangle per Q-Link bank (each column of four panels)."""
    return ["%d %d %d %d" % (x - 6, ROW_Y[0] - 6, bb.SLOT_W + 12, ROW_Y[3] + bb.SLOT_H - ROW_Y[0] + 12) for x in COL_X]


bb.slot_box = _slot_box
bb.qlink_rects = _qlink_rects
bb.SLOT_X = list(COL_X)           # the via stitching along the top and bottom edges skips these x ranges


def qlink_columns(spec):
    """The two Q-Link banks as columns, top to bottom (parameter names)."""
    return [[c["param"] for c in spec["top"]], [c["param"] for c in spec["bottom"]]]


LPAD = bb.SLOT_W + 14             # left column: gold pads sit 14 px right of the panel
RPAD = -14                        # right column: 14 px left of it


def lpad(k):
    return (COL_X[0] + LPAD, ROW_Y[k] + bb.SLOT_H + 14)


def rpad(k):
    return (COL_X[1] + RPAD, ROW_Y[k] - 14)


# ---- midnight mask and baku mascot (added to the shared board's tables at import) --------------------------------
bb.MASKS.setdefault("midnight", dict(sub=(12, 18, 32), pour=(40, 58, 88), hi=(50, 72, 106), hi2=(76, 102, 142),
                                     hatch=(72, 98, 138), panel=(8, 12, 22), line=(214, 222, 238), dim=(188, 200, 222),
                                     edge=(6, 10, 20), bevel=(62, 86, 122)))

_mascot_mask = bb.mascot_mask


def _baku_mask(kind, x, y, s=1.0):
    """A baku, the dream-eating tapir, with a little dream cloud in front of its snout (Night Terrorz's mascot)."""
    if kind != "baku":
        return _mascot_mask(kind, x, y, s)
    from PIL import Image, ImageDraw
    m = Image.new("L", (bb.W * bb.K, bb.H * bb.K), 0)
    d = ImageDraw.Draw(m)
    extras, dots = [], []

    def T(px, py):
        return (x + px * s, y + py * s)

    def ell(cx, cy, rx, ry, fill=255):
        ax, ay = T(cx, cy)
        bb._ell(d, ax, ay, rx * s, ry * s, fill)

    def rect(x0, y0, x1, y1, fill=255):
        (ax, ay), (bx, by) = T(x0, y0), T(x1, y1)
        d.rectangle([bb.P(ax), bb.P(ay), bb.P(bx), bb.P(by)], fill=fill)

    ell(130, 84, 72, 44)                                                   # the barrel body
    ell(74, 80, 34, 32)                                                    # shoulder and neck
    ell(52, 84, 30, 26)                                                    # head
    ell(24, 98, 22, 13)                                                    # the long, drooping snout
    ell(12, 108, 10, 8)                                                    # its tip
    ell(66, 56, 9, 14)                                                     # a round ear
    rect(76, 108, 94, 152); rect(100, 114, 116, 152)                       # front legs
    rect(146, 114, 162, 152); rect(168, 108, 186, 150)                     # back legs
    ell(202, 70, 7, 7)                                                     # the stub of a tail
    ell(44, 80, 3.6, 3.6, 0)                                               # a closed eye
    ell(40, 98, 4, 3, 0)                                                   # nostril
    for cx, cy, r in ((30, 38, 12), (48, 26, 15), (68, 34, 12)):           # the dream it is eating
        ell(cx, cy, r, r * 0.8)
    rect(24, 40, 76, 48)
    for k in range(3):                                                     # crumbs
        dots.append((T(10 + k * 14, 66 + k * 5)[0], T(10 + k * 14, 66 + k * 5)[1], 2.4 * s))
    extras.append(([T(140, 44), T(190, 44)], 2.0))                         # the pale saddle on its back
    return m, extras, dots


bb.mascot_mask = _baku_mask

# ---- the parts -------------------------------------------------------------------------------------------------
U1 = (478, 112)          # delay RAM
U2 = (790, 112)          # tap selector
Y1 = (852, 234)          # crystal
CONT = ((688, 232), (738, 232))   # body contacts on the leaky cap (SWEAT)
CAPS = ((560, 402), (632, 402), (704, 402), (776, 402))   # C1..C4: the nebula allpasses
VR1 = (888, 300)         # HAZE trimmer
FING = (906, 196)        # the finger's contact on the crystal's timing cap
DLED = (438, 336)        # TERROR: the LED on its diode string


def parts(d, lyr):
    _ = lyr
    bb.dip(d, U1[0], U1[1], 28, 196, 56, ["62256", "DELAY LINE"], print_size=14)
    bb.silk_text(d, (U1[0] - 98, U1[1] - 72), "U1  A0-A14  RAM", 13)
    bb.dip(d, U2[0], U2[1], 40, 236, 62, ["TAP-4", "CONSTELLATION"], print_size=15)
    bb.silk_text(d, (U2[0] - 118, U2[1] + 54), "U2  PATTERN  VCC", 13)
    bb.crystal(d, Y1[0], Y1[1], "24.576")
    bb.silk_text(d, (Y1[0] - 26, Y1[1] - 34), "Y1", 13)
    for x, y in CONT:
        bb.body_contact(d, x, y)
    bb.silk_text(d, (CONT[0][0] - 8, CONT[0][1] + 18), "C9 LEAKY", 13)
    bb.electrolytic(d, 402, 252, 15, "C4 47u")
    # the nebula: four allpass stages, film cap + resistor each
    for k, (cx, cy) in enumerate(CAPS):
        bb.film_box(d, cx, cy, 46, 22, "C%d 22n" % (k + 1))
        bb.resistor(d, cx - 30, cx + 6, cy + 40)
        bb.silk_text(d, (cx - 14, cy - 30), "AP%d" % (k + 1), 13)
    bb.silk_text(d, (CAPS[0][0] - 24, CAPS[0][1] + 56), "NEBULA  4 x ALLPASS", 13)
    bb.trimpot(d, VR1[0], VR1[1], 26, 30)
    bb.silk_text(d, (VR1[0] - 30, VR1[1] - 36), "VR1 SMEAR", 13)
    bb.body_contact(d, FING[0], FING[1])
    bb.ceramic(d, FING[0] - 36, FING[1] + 6, 9, "22p")
    # TERROR: an LED on a diode string off the loop
    bb.led(d, DLED[0], DLED[1], 11, (212, 40, 46))
    bb.glass_diode(d, DLED[0] + 52, DLED[1], (196, 150, 96), (30, 30, 30), length=40, height=13)
    bb.silk_text(d, (DLED[0] - 22, DLED[1] + 22), "D3  D4", 13)
    bb.resistor(d, 448, 524, 252)
    bb.silk_text(d, (472, 264), "R13", 13)


def on_tape(d, lyr):
    """Three diodes taped above the switch: Si / Ge / LED."""
    _ = lyr
    f = bb.sys_font("consolab.ttf", 13)
    for x, label, col in ((760, "Si", (40, 40, 44)), (842, "Ge", (150, 108, 62)), (924, "LED", (214, 52, 58))):
        x0, x1, y0, y1 = x - 30, x + 30, 448, 470
        d.rounded_rectangle([bb.P(x0), bb.P(y0), bb.P(x1), bb.P(y1)], radius=bb.P(9), fill=col, outline=(20, 20, 22), width=bb.PW(1))
        d.rectangle([bb.P(x1 - 10), bb.P(y0), bb.P(x1 - 6), bb.P(y1)], fill=(220, 220, 214))
        d.text((bb.P(x - 6), bb.P((y0 + y1) / 2)), label, font=f, fill=(238, 238, 232), anchor="mm")


SPEC = dict(
    mask="midnight",
    title="NIGHT TERRORZ",
    rev="REV GC-32",
    mascot=("baku", 826, 488, 0.46),
    seed=32,
    top=[
        dict(kind="knob", param="Walk", name="Walk", pad_dx=LPAD, to=(430, 152),
             path=bb.route_hv(lpad(0), (430, 152))),
        dict(kind="knob", param="Sweat", name="Sweat", pad_dx=LPAD, to=CONT[0],
             path=[lpad(1), (372, lpad(1)[1]), (388, lpad(1)[1] - 16), (388, 214), (404, 198), (672, 198),
                   (CONT[0][0], 214), CONT[0]]),
        dict(kind="knob", param="Terror", name="Terror", pad_dx=LPAD, to=(DLED[0] - 12, DLED[1]),
             path=bb.route_hv(lpad(2), (DLED[0] - 12, DLED[1]))),
        dict(kind="knob", param="Gasp", name="Gasp", pad_dx=LPAD, to=(U2[0] - 60, U2[1] + 43),
             path=[lpad(3), (460, lpad(3)[1]), (476, lpad(3)[1] - 16), (476, 440), (492, 424), (U2[0] - 60, 424),
                   (U2[0] - 60, U2[1] + 43)]),
    ],
    bottom=[
        dict(kind="knob", param="Finger", name="Finger", pad_dx=RPAD, to=(FING[0], FING[1] + 14),
             path=[rpad(0), (930, rpad(0)[1]), (930, 230), (FING[0], FING[1] + 14)]),
        dict(kind="knob", param="Haze", name="Haze", pad_dx=RPAD, to=(VR1[0], VR1[1] - 13),
             path=[rpad(1), (930, rpad(1)[1]), (930, 270), (914, 286), (VR1[0] + 10, 286), (VR1[0], VR1[1] - 13)]),
        dict(kind="seg", param="Diode", name="Diode", options=["Si", "Ge", "LED"]),
        dict(kind="toggle", param="Bend", name="BEND"),
    ],
    traces=[
        [(U1[0] + 108, U1[1] - 12), (U2[0] - 128, U2[1] - 12)],                  # RAM <-> tap selector bus
        [(U1[0] + 108, U1[1] + 2), (U2[0] - 128, U2[1] + 2)],
        [(U1[0] + 108, U1[1] + 16), (U2[0] - 128, U2[1] + 16)],
        [(U2[0] + 128, U2[1]), (930, U2[1]), (946, U2[1] + 16), (946, 200)],      # selector -> out
        [(CAPS[0][0] - 30, CAPS[0][1] - 4), (CAPS[3][0] + 30, CAPS[3][1] - 4)],   # the allpass ladder
        [(CAPS[3][0] + 30, CAPS[3][1] + 8), (840, CAPS[3][1] + 8), (856, CAPS[3][1] - 8), (856, 260)],   # ladder -> crystal side
    ],
    parts=parts,
    tape=[(520, 330, 58, 15, 32, 5), (850, 440, 48, 13, -24, 6), (500, 420, 38, 12, 68, 7)],
    on_tape=on_tape,
    wires=[
        ((432, 146), (440, 186), (500, 186), (508, 146), (240, 200, 40)),                  # WALK: A3 -> A4
        ((CONT[1][0], CONT[1][1] - 10), (742, 190), (716, 170), (700, 150), (236, 236, 236)),   # contact -> loop
        ((VR1[0] - 10, VR1[1] + 8), (850, 340), (820, 220), (U2[0] + 20, U2[1] + 44), (60, 160, 236)),   # VR1 -> out
    ],
    leads=[((DLED[0] + 20, DLED[1] + 12), (540, 262), 90, 200, (220, 40, 40), 60)],   # TERROR: loop -> diode string
    glue=[(Y1[0] + 40, Y1[1] - 24, 16, 11)],
    kapton=[(U1[0] + 70, U1[1] - 44, 40, 16, -14, 21)],
    sticker=(720, 488),
    notes=[
        (522, 158, "hop the address", 19, -3),
        (600, 268, "wet the cap", 19, 3),
        (330, 380, "feed it a nightmare", 19, -4),
        (560, 300, "cold joint", 19, 4),
        (770, 168, "finger on the xtal", 18, 4),
        (772, 290, "smear it", 19, 6),
        (836, 420, "what clips?", 18, -3),
        (872, 586, "wake it up", 20, -5),
    ],
    arrows=[[(918, 600), (938, 598), (954, 586)]],
    skulls=[(436, 300, 10)],
    stars=[(360, 300), (940, 520)],
    tag=(400, 452),
    legend=(360, 524),
)

PRODUCT = "Night Terrorz"
DEMO = {"Walk": (0.3, "30 %"), "Sweat": (0.2, "20 %"), "Terror": (0.55, "55 %"), "Gasp": (0.0, "Off"),
        "Finger": (0.4, "40 %"), "Haze": (0.35, "35 %"), "Diode": (2, ""), "Bend": (1, "")}

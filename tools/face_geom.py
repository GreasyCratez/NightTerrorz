"""Night Terrorz face geometry, shared by the painter (face_paint.py) and the 3D bake (render_pedal.py). No dependencies.

Face units: 360 wide x 620 tall, origin top left. Our own layout (the freak-lab stompbox of the 0.2 and 0.3 skins, now
a 3D box): the wordmark under the Greasy.wtf mark, seven knobs in three rows, the PATTERN 3-way toggle, a picture window
with the dream-eater, a lamp and the ENGAGE footswitch. TAPS and SYNC live on the control deck only.
Model space (Blender): inches, x to the right, y to the back (top of the pedal), z up, origin under the box's centre.
"""
FW, FH = 360, 620
PED_W = 2.90                         # inches across
PED_L = PED_W * FH / FW              # 4.99 long
PED_H = 1.40                         # box height
UNIT = PED_W / FW                    # inches per face unit

COLS = (70, 180, 290)
ROWS = (172, 264, 356)
KNOB_R = 28                          # face units (the cap's widest radius)
# name -> (u, v); MIX and DRIFT get red caps, the rest gold
KNOBS = {"Time": (COLS[0], ROWS[0]), "Feedback": (COLS[1], ROWS[0]), "Mix": (COLS[2], ROWS[0]),
         "Drift": (COLS[0], ROWS[1]), "Nebula": (COLS[1], ROWS[1]), "Dark": (COLS[2], ROWS[1]),
         "Spread": (COLS[0], ROWS[2])}
RED = ("Mix", "Drift")
TOGGLE = (COLS[1], ROWS[2])          # PATTERN: up = even, middle = dotted, down = golden
PLAQUE = (COLS[2], ROWS[2])          # a printed tag in the last slot
WINDOW = (26, 411, 334, 477)         # the picture window: x0, y0, x1, y1
FS = (180, 557)                      # the footswitch
LED = (180, 494)                     # its lamp
LED_R = 6.8
WORD_BASE, WORD_XH = 92, 40          # wordmark baseline and cap height
JACK_V = 340                         # the side jacks, face units from the top


def model_xy(u, v):
    """Face units -> model x, y."""
    return (u - FW / 2.0) * UNIT, (FH / 2.0 - v) * UNIT

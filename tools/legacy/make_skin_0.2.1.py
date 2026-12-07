#!/usr/bin/env python3
"""Night Terrorz skin (0.2.1, gothic Y2K futurism): the Freakshow wave's shared kit (tools/fs_y2k.py) fed this plugin's SPEC.

PEDAL  the pedal upright on the left (midnight translucent plastic, blue chrome rim, three lancet strips), the OUTBOARD window on
       the right (the baku on its CRT). Q-Link columns, top to bottom:
         A  TIME, FEEDBACK, PATTERN (3-way lever), ENGAGE (footswitch)
         B  MIX, DRIFT, TAPS (four gel buttons)
         C  NEBULA, DARK, SYNC (footswitch)
         D  SPREAD, LEVEL                         (outboard window)
BENT   the circuit-bent board (tools/bent_board.py + tools/bent_spec.py), unchanged.

The 0.2.0 skin script is kept in tools/legacy/ for reference.
Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>]
"""
import fs_y2k

SPEC = dict(
    product="Night Terrorz",
    params=["Level", "Time", "Taps", "Pattern", "Feedback", "Drift", "Dark", "Nebula", "Spread", "Mix", "Sync",
            "Walk", "Sweat", "Terror", "Gasp", "Finger", "Haze", "Diode", "Bend", "Engage"],
    choices={"Pattern": ["Even", "Dotted", "Golden"], "Diode": ["Si", "Ge", "LED"]},
    bools=["Sync", "Bend", "Engage"],
    paint=(18, 24, 56),                 # midnight
    accent=(112, 162, 255),             # ice blue
    mascot="baku",
    wordmark="Night Terrorz",
    tagline="CONSTELLATION DELAY",
    rev="GC-32",
    face=[dict(knobs=["Time", "Feedback"], toggle="Pattern", foot="Engage"),
          dict(knobs=["Mix", "Drift"], buttons="Taps"),
          dict(knobs=["Nebula", "Dark"], foot="Sync")],
    legends={"Pattern": ["EVEN", "DOTTED", "GOLDEN"], "Taps": ["1", "2", "3", "4"]},
    labels={"Engage": "ENGAGE", "Sync": "SYNC", "Taps": "TAPS"},
    outboard=dict(title="DREAMCATCHER.EXE",
                  display=dict(kind="art", caption="> DREAMS EATEN: 0001"),
                  columns=[dict(label="STEREO / OUT", items=["Spread", "Level"])]),
    status_l="GC-32 // CRATE-DUG FILTH",
    demo={"Time": (0.62, "482 ms"), "Taps": 2, "Pattern": 2, "Engage": 1, "Sync": 0},
)

if __name__ == "__main__":
    fs_y2k.run(SPEC)

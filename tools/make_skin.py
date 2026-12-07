#!/usr/bin/env python3
"""Night Terrorz skin (0.3.0, freak lab hardware): the Freakshow wave's shared kit (tools/fs_lab.py + tools/fs_art.py)
and its BENT page kit (tools/fs_bent.py), fed this plugin's SPEC.

PEDAL  the main unit on the left (cream box, midnight-indigo panel, the dream-eater in the picture window),
       the side module on the right (the dream-eater on its monitor, bar faders, its trunk hanging out).
       Q-Link columns, top to bottom:
         A  TIME (hero dial), FEEDBACK, PATTERN (3-way slide switch), ENGAGE (key)
         B  MIX, DRIFT, TAPS (4 keys)
         C  NEBULA, DARK, SYNC (key)
         D  SPREAD, LEVEL (side module, bar faders)
BENT   the mod bay (tools/fs_bent.py): the lid off, six bend knobs with label-maker notes, and the patch module.
       Q-Link columns, top to bottom:
         A  WALK, SWEAT, TERROR
         B  GASP, FINGER, HAZE
         C  DIODE (3-way slide switch), PATCH (the cable: NORM / PING / SWARM), BEND (the master, bottom right)

Older skin scripts are kept in tools/legacy/ for reference.
Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>] [--screenshot <png>]
"""
import fs_lab

SPEC = dict(
    product="Night Terrorz",
    params=["Level", "Time", "Taps", "Pattern", "Feedback", "Drift", "Dark", "Nebula", "Spread", "Mix", "Sync",
            "Walk", "Sweat", "Terror", "Gasp", "Finger", "Haze", "Diode", "Bend", "Engage", "Patch"],
    choices={"Pattern": ["Even", "Dotted", "Golden"], "Diode": ["Si", "Ge", "LED"], "Patch": ["Norm", "Ping", "Swarm"]},
    bools=["Sync", "Bend", "Engage"],
    theme=dict(body=(230, 224, 206), bezel=(36, 34, 48), panel=(56, 58, 136), ink_panel=(246, 208, 62), module=(122, 112, 152),
               hood=(28, 26, 40), lcd=(250, 214, 80), streaks=[(140, 90, 255), (250, 214, 80)], lamp=(250, 214, 80),
               lamps={"Sync": (120, 200, 255)}, icons="moons",
               knobs=[((236, 230, 212), (246, 208, 62)), ((40, 38, 52), (232, 70, 48)), ((40, 38, 52), (246, 208, 62))],
               hero=((246, 208, 62), (30, 28, 44)), crt=(200, 190, 255),
               creature=("trunk", [(98, 72, 178), (232, 70, 48)])),
    mascot="baku",
    wordmark="Night Terrorz",
    tagline="CONSTELLATION DELAY",
    bent=dict(
        rev="GC-32",
        cols=[["Walk", "Sweat", "Terror"], ["Gasp", "Finger", "Haze"]],
        notes={"Walk": "HOP THE ADDRESS", "Sweat": "WET THE CAP", "Terror": "FEED THE NIGHTMARE", "Gasp": "COLD JOINT", "Finger": "FINGER ON THE XTAL", "Haze": "SMEAR IT"},
        switch=dict(param="Diode", options=["SI", "GE", "LED"], note="WHAT CLIPS?"),
        patch=dict(param="Patch", options=["NORM", "PING", "SWARM"], jacks=[("L", "R"), ("TAPS", "LOOP")], note="SLEEPWALK",
                   screens=[
                       dict(chain=["IN", "LINE", "TAPS", "WET", "OUT"], arcs=[("TAPS", "LINE", "FB")], text=["LAST TAP", "FEEDS", "THE LOOP"]),
                       dict(chain=["IN", "LINE", "TAPS", "WET", "OUT"], arcs=[("TAPS", "LINE", "L/R", "hot")], text=["THE LOOP", "CROSSES", "L <-> R", "(NEEDS", "FEEDBACK)"]),
                       dict(chain=["IN", "LINE", "TAPS", "WET", "OUT"], arcs=[("TAPS", "LINE", "ALL", "hot")], text=["ALL TAPS", "FEED", "THE LOOP", "(NEEDS", "FEEDBACK)"])]),
        bend="Bend", bend_note="WAKE IT UP", tank="IT EATS DREAMS"),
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
    fs_lab.run(SPEC)

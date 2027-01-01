# Night Terrorz

A constellation delay for Akai MPC standalones, by GreasyCratez. One stereo delay line, up to four taps placed in a
pattern, drifting slowly like stars, with a dark loop filter, a nebula of allpasses smearing the repeats, tempo sync and
a circuit-bent BENT page. Effect (stereo in / out); also runs on the MPC Sample as Knob FX.

![Night Terrorz PEDAL page](docs/screenshots/night-terrorz.png)

Inspired by Freakshow Industries' Dream Eater: our own design, copying nothing from it.

Not affiliated with or endorsed by Freakshow Industries.

## Controls (PEDAL page: an upright stompbox and an outboard window, four Q-Link columns read top to bottom)

| Column | Controls |
|---|---|
| Pedal strip A | **Time** (loop length, 40 ms to 2 s), **Feedback**, **Pattern** (3-way lever: Even, Dotted, Golden-ratio gaps), **Engage** footswitch (off = true bypass, 5 ms ramp, the jewel shows the state) |
| Pedal strip B | **Mix**, **Drift** (slow random movement and twinkle of each tap), **Taps** (four buttons, 1 to 4) |
| Pedal strip C | **Nebula** (4 allpasses in the loop), **Dark** (low-pass in the loop), **Sync** footswitch (Time follows the MPC tempo as a beat division; falls back to the free time without a tempo) |
| Outboard window | **Spread** (taps panned across the stereo field), **Level** |

The longest tap sits at Time and feeds the loop, so every pass repaints the whole constellation. Engage is the last
parameter (added in 0.2.0, default On); with it On the sound is exactly the 0.1.0 sound.

## The bends (REV GC-32)

Walk (taps jump to new places), Sweat (hiss in the loop, lows leak out), Terror (loop gain past unity into a harder
clipper), Gasp (taps drop out at random), Finger (wow and flutter), Haze (the allpass smear also on the output),
Diode (Si stock / Ge / LED clipper), Bend (master; Off is bit-identical to the stock effect).

## Skin (3D pedal: PEDAL page 0.4.0, BENT page 0.3.0)

0.4.0 turns the PEDAL page into a 3D object, the route of Junkz, Howlz and Weepz (handbook `references/pedal-3d-process.md`).
The left of the screen is a path-traced render of our own model: a midnight-indigo enamel stompbox under a gold and cream
screen print, seven tall black knobs (red caps on Mix and Drift, gold on the rest), the Pattern 3-way toggle, a picture
window with the dream-eater, a lamp, the Engage footswitch and the Greasy.wtf mark. Time, Feedback, Mix, Drift, Nebula,
Dark and Spread (and Pattern, the lamp and the footswitch) are live on the pedal itself. The right of the screen is a
control deck that carries the Q-Link columns, with a card saying what each control does.
Skin only: parameters, ids, order, DSP and `Q-Links.json` are byte-identical to 0.3.1.
Q-Links, one column each, top to bottom:

| Column | Q-Links, top to bottom |
|---|---|
| A | Time, Feedback, Pattern (3-way: Even / Dotted / Golden), Engage |
| B | Mix, Drift, Taps (four keys, 1-4) |
| C | Nebula, Dark, Sync (key) |
| D | Spread, Level |

The plate (`tools/chassis/pedal.png`, `anchors.json`, `tog_pattern_*.png`) is baked once with Blender 5.1 by
`tools/render_pedal.py`; the print is `tools/face_paint.py`, positions are `tools/face_geom.py`. `tools/make_skin.py` needs only
Pillow and numpy. The BENT page is unchanged and still drawn by `tools/fs_bent.py` (with `tools/fs_lab.py` and `tools/fs_art.py`,
the kit shared by the seven Freakshow tributes: keep the copies identical); older skin scripts are in `tools/legacy/`.
Fonts: Barlow Condensed, Barlow Semi Condensed, Archivo Black, Bangers and Silkscreen (SIL OFL 1.1, `tools/fonts/`).
Tested on the MPC Key 61.

## BENT page (0.3.0, the mod bay)

The BENT page is no longer a circuit board. It is the same lab hardware with its lid off, drawn by `tools/fs_bent.py`
(the third file of the shared kit; keep the copies identical) from `SPEC["bent"]` in `tools/make_skin.py`:

* **The mod bay** on the left: a header strip in the pedal's panel colour, a hazard band, then a dark service plate
  with the six bend knobs. Each knob has its counter window and a strip of label-maker tape saying what the bend does.
* **The patch module** on the right: a ROUTING monitor that shows the signal path as it is patched now, a specimen
  tank with the pedal's creature in it, and three controls down the right edge.

Q-Links run in three vertical columns of three, read top to bottom:

| Column | Top | Middle | Bottom |
|---|---|---|---|
| A (mod bay) | Walk | Sweat | Terror |
| B (mod bay) | Gasp | Finger | Haze |
| C (patch module) | Diode (Si / Ge / LED), slide switch | Patch, the cable | Bend, the master (bottom right) |

**Patch** is new in 0.3.0: parameter 20 (`b_patch`), appended last, so nothing that came before it moved and a
project saved with 0.2.x loads with Patch on Norm. It re-patches the existing signal path and acts only while Bend is
on. Bend Off is still bit-identical to the stock pedal whatever Patch says (tested).

| Patch | What is rerouted |
|---|---|
| Norm | nothing: the stock wiring |
| Ping | the loop return crosses channels: the constellation ping-pongs. Needs Feedback above 0 |
| Swarm | the loop is fed from the sum of all the sounding taps instead of only the last one, scaled so the loop gain never exceeds Norm's. Needs Feedback above 0 and at least 2 taps |

On the page the cable (made of the pedal's own creature) moves between three pairs of jacks: drag it up or down, tap a
row's lamp, or turn its Q-Link. The ROUTING monitor is a film strip bound to Patch, and the cable drags vertically; these two
details were not checked one by one on the MPC.

## Programs

Init, Lucid Drift, Warm Bed, Falling Asleep, Bad Dream Loop, Night Shift Slap, Moonlit Dub, Constellation Pad,
Sleep Paralysis, Insomnia Eighths, Dust Mite Orbit, Bent: Sleepwalker, Bent: Cold Sweat, Bent: Night Terror, Bent: Ping Terror (0.3.0, uses Patch).

## Knob FX (MPC Sample), shortName "NIGHTTERROR"

Knobs: Time, Feedback, Mix. Shift: Drift, Nebula, Dark.

## CPU

About 0.3 % of one core on the PC with 4 taps and every bend on (about 0.25 % with Bend off). The MPC is slower;
not measured there.

## Status

0.3.0 was tested on the MPC Key 61 (MPC OS 3.10.1.12) on 2026-12-06; the release files contain the same plugin files as that tested build. Not tested on a 64-bit MPC or an MPC Sample. CPU use on the MPC was not measured.

Tempo sync is tested with a host that reports a tempo (`tests/program_test.cpp`).

## Requirements

* MPC OS 3.10.1 or later.
* On the MPC, go to **Preferences > Enhancements (Beta)**. Turn on **Enable Enhancements** and
  **External Plugin Support**. Restart the MPC.
* MPC Sample (Knob FX): firmware 1.4.0 or later, **MIDI Config > Dev Enhancements (Beta) > Custom Plug-In Support**.

## Install

**With the OpenMPC Plugin Manager.** The [OpenMPC catalog](https://open-mpc.github.io/) lists Night Terrorz (id
`night-terrorz`) after its entry is merged.

1. Install the Plugin Manager on the MPC. Follow [Install the Plugin Manager](https://open-mpc.github.io/install.html).
2. Open the Plugin Manager. Select Night Terrorz.
3. Push **Apply**. The MPC restarts one time.

**By hand.**

1. Download `Night-Terrorz-<version>-mpc-sdk.zip` from the [Releases](../../releases) page.
2. Unzip it.
3. Copy the folder `GreasyCratez - VST - Night Terrorz` into the folder `VST2 Plugins` at the root of an MPC drive.
4. Restart the MPC.
5. On a track, add an insert effect: **External VST Plugins > GreasyCratez > Night Terrorz**.

The same folder works on 32-bit and 64-bit MPCs. To remove the plugin, delete the folder.

## Tested on

From [tested.json](tested.json):

| Version | Device | MPC OS | Date |
|---|---|---|---|
| 0.3.0 | MPC Key 61 | 3.10.1.12 | 2026-12-06 |

## Build from source

Clone [Akai's MPC Plugin SDK](https://github.com/inmusic-software/mpc-plugin-builder-sdk), then clone this repo into
`plugins/Night Terrorz`. Run `python tools/build_all.py` (Python with Pillow).

The release steps are in [docs/RELEASING.md](docs/RELEASING.md).

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## Licence

MIT, Copyright (c) 2026 GreasyCratez ([LICENSE](LICENSE)).

* The DSP, artwork, creatures and programs are original work, written and drawn by code for this project. No code,
  graphics or data come from another product.
* The skin uses fonts under the SIL Open Font License, each with its licence text in [tools/fonts/](tools/fonts/).

## Changes

* **0.4.1** (2026-12-31): the PEDAL page lies on a butcher-block desk, with wood showing round the pedal and the deck. The four TAPS keys now have their list of choices, which they need to respond to touch. Skin only: the sound, the parameters, the Q-Links and the BENT page are unchanged.
* **0.4.0** (2026-12-14): the PEDAL page is redrawn as a 3D pedal (midnight-indigo enamel box, seven tall knobs, a 3-way Pattern toggle, the dream-eater picture window, a lamp and the Engage footswitch) with a control deck beside it. Skin only: the sound, the parameters, the Q-Links and the BENT page are unchanged.
* **0.3.1** (2026-12-12): picking a preset in the MPC's PRESET menu now moves the knobs on the screen to the preset's values. Before, the sound changed but the knobs kept showing the old settings. Sound and parameters unchanged.
* **0.3.0** (2026-12-06): first public release. The BENT page is redrawn as the mod bay, and a new Patch parameter
  (appended last) re-patches the signal path while Bend is on. Bend Off is bit-identical to the stock effect.
* **0.2.2** (2026-12-06): the freak lab hardware skin.
* **0.2.0**: upright stompbox face and an Engage footswitch parameter (appended).
* **0.1.0** (2026-12-05): first version.

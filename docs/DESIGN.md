# Night Terrorz: design notes

- Inspired by the concept of Freakshow Industries' Dream Eater ("cosmological multi-delay"); we have not heard it,
  have no manual and copied nothing. Names, skin and programs are our own.
- Taps: even gaps; dotted = gaps 3:1:3:1; golden = each gap 1.618 x the one before. The last tap is always at Time
  and feeds the loop. Positions are a pure function (`ntp::tapPositions`) and are measured in `tests/dsp_test.cpp`.
- Drift: per tap, a random target every 0.8 to 2.6 s, smoothed twice (about 0.35 s), +-5 ms and a level twinkle.
- Loop: Dark one-pole, Nebula 4 allpasses blended in, DC block, Pade-tanh clipper (unity small-signal gain).
- Output ceiling: transparent below 0.9, asymptote 0.99.
- Bends are our own inventions (own RNG, control-rate maths). Terror gives back part of the drive as makeup so the
  "Bent" program decays instead of running away; at full travel it saturates but stays bounded.
- Tempo: `ctx.transport.tempoValid` with a 20..400 bpm sanity range; divisions 1/16 to dotted 1/2, folded into 40 ms..2 s.
- Knob FX mapping (permanent once released): Time, Feedback, Mix / shift Drift, Nebula, Dark.
- Skin 0.4.0 (2026-12-14): PEDAL page is a Blender-baked 3D stompbox (indigo enamel, gold print, dream-eater window) plus a
  control deck with the Q-Link columns; same route as Weepz 0.4.0. Skin only: `Q-Links.json` byte-identical to 0.3.1, no DSP change.
  TAPS and SYNC exist on the deck only (the pedal has no room for four keys); the picture window motif is `fs_art` scene "baku".

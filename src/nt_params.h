// nt_params.h - Night Terrorz parameter list, and the value maps shared by the plugin, the screen and the tests.
//
// SPDX-License-Identifier: MIT
//
// PARAMETER ORDER IS FROZEN once released (saved projects, the skin, Q-Links and the Knob FX mapping depend on it).
// Only ever append.

#pragma once

#include <cmath>

namespace ntp {

enum P
{
    kLevel,                                   // output level (parameter 0: the host nudges it on load, harmless)
    // --- the face -------------------------------------------------------------------------------------------------
    kTime, kTaps, kPattern, kFeedback, kDrift, kDark, kNebula, kSpread, kMix,
    // --- secondary ------------------------------------------------------------------------------------------------
    kSync,                                    // Time follows the MPC's tempo (falls back to free ms without one)
    // --- BENT page: circuit bends, all inert while Bend is down -----------------------------------------------------
    kBWalk, kBSweat, kBTerror, kBGasp, kBFinger, kBHaze, kBDiode, kBend,
    kEngage,                                  // footswitch: Off = true bypass (appended in 0.2.0)
    kBPatch,                                  // BENT re-patch: Norm / Ping / Swarm (appended; acts only while Bend is up)
    kNumParams
};

enum Pattern { kEven = 0, kDotted = 1, kGolden = 2 };

constexpr int kNumDivs = 8;
// TIME in sync mode: the loop length (the last, longest tap) as a division of the beat
inline const char* divName(int i)
{
    static const char* const n[kNumDivs] = { "1/16", "1/8T", "1/8", "1/8.", "1/4", "1/4.", "1/2", "1/2." };
    return n[i < 0 ? 0 : (i >= kNumDivs ? kNumDivs - 1 : i)];
}
inline float divBeats(int i)
{
    static const float b[kNumDivs] = { 0.25f, 1.0f / 3.0f, 0.5f, 0.75f, 1.0f, 1.5f, 2.0f, 3.0f };
    return b[i < 0 ? 0 : (i >= kNumDivs ? kNumDivs - 1 : i)];
}
inline int divIndex(float c01)            // knob 0..1 -> division
{
    int i = (int)(c01 * (float)kNumDivs);
    return i < 0 ? 0 : (i >= kNumDivs ? kNumDivs - 1 : i);
}

constexpr float kMinTimeMs = 40.0f, kMaxTimeMs = 2000.0f;
inline float freeTimeMs(float c01) { return kMinTimeMs * std::pow(kMaxTimeMs / kMinTimeMs, c01); }
inline float feedbackAmt(float c01) { return 0.98f * c01; }
inline float darkHz(float c01) { return 20000.0f * std::pow(0.03f, c01); }       // 20 kHz .. 600 Hz (0 = open)

// Where the taps sit, as a fraction of TIME (the last tap is always at 1.0 and feeds the loop).
inline void tapPositions(int n, int pattern, float* pos)
{
    if (n < 1) n = 1;
    if (n > 4) n = 4;
    float gaps[4];
    for (int k = 0; k < n; ++k)
    {
        if (pattern == kDotted) gaps[k] = (k % 2 == 0) ? 3.0f : 1.0f;                           // dotted, short, dotted ...
        else if (pattern == kGolden) gaps[k] = std::pow(1.6180339887f, (float)k);              // each gap phi x the one before
        else gaps[k] = 1.0f;
    }
    float sum = 0.0f;
    for (int k = 0; k < n; ++k) sum += gaps[k];
    float acc = 0.0f;
    for (int k = 0; k < n; ++k) { acc += gaps[k]; pos[k] = acc / sum; }
    pos[n - 1] = 1.0f;
    for (int k = n; k < 4; ++k) pos[k] = 1.0f;
}

// Stereo positions of the taps, -1 .. +1 (SPREAD scales them)
inline float tapPan(int n, int k)
{
    static const float p2[2] = { -1.0f, 1.0f };
    static const float p3[3] = { -1.0f, 1.0f, 0.0f };
    static const float p4[4] = { -1.0f, 1.0f, -0.5f, 0.5f };
    if (n <= 1) return 0.0f;
    if (n == 2) return p2[k & 1];
    if (n == 3) return p3[k % 3];
    return p4[k & 3];
}

}  // namespace ntp

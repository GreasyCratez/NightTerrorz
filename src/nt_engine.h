// nt_engine.h - Night Terrorz DSP: a constellation delay (one stereo delay line, up to four taps).
//
// SPDX-License-Identifier: MIT (all DSP here is written for this project)
//
// Signal flow (stereo in / out; every stage runs on L and R):
//
//   in ─┬─────────────────────────────────────────────────────────────────────────────── DRY ──────┐
//       │                                                                                          │
//       └─(+)─► DELAY LINE (up to 2 s) ──┬─► tap 1 ─┐   Each tap reads the line at its place in the │
//          ▲                             ├─► tap 2 ─┤   constellation (PATTERN x TIME), wobbled by   │
//          │                             ├─► tap 3 ─┼─► SPREAD (pan) ─► sum ─► WET ─► ceiling ───────┤
//          │                             └─► tap 4 ─┘   DRIFT, gain-twinkled by DRIFT               │
//          │                                  │ (the last tap, at TIME, feeds the loop)               ▼
//          └─ x FEEDBACK ◄─ sat ◄─ DC block ◄─ NEBULA (4 allpasses, blended) ◄─ DARK (1-pole LP) ◄──┘   out = (DRY cos + WET sin) x LEVEL
//
// TIME is the loop length (the longest tap). PATTERN picks the other taps' places: EVEN (equal gaps), DOTTED
// (long, short, long, short gaps) or GOLDEN (each gap 1.618 x the one before). Every pass round the loop paints the
// whole constellation again. DRIFT slowly and smoothly moves every tap in time by a few milliseconds (+-5 ms at 100 %) (random, each tap
// on its own schedule) and twinkles its level. TIME changes glide, like a chip clock.
//
// BENT (all inert while Bend is down; own RNG, control-rate maths every 32 samples):
//   Walk    the read heads stumble: every tap jumps to a random place now and then
//   Sweat   condensation on the board: hiss in the loop and the lows leak out of it
//   Terror  loop gain past unity and driven into the clipper
//   Gasp    cold joints: taps drop out at random
//   Finger  a finger on the timing cap: slow wow and flutter on every tap
//   Haze    the nebula allpasses are wired into the output too
//   Diode   the loop clipper: Si (stock) / Ge (asymmetric, soft) / LED (hard)
//   Patch   re-patches the loop (needs Feedback > 0 to be heard):
//             Norm   stock wiring
//             Ping   the loop return crosses channels: left's return is written into the right line and the other way
//                    round (both returns are from the same sample, so no extra delay), the constellation ping-pongs
//             Swarm  the loop is fed from the sum of all sounding taps (unpanned, each at its own level) instead of
//                    only the last one; the taps are scaled by sqrt(n)/n so the loop's gain never exceeds Norm's
//
// Realtime: every buffer is allocated in the constructor (sized for 96 kHz); process() allocates nothing.

#pragma once

#include "nt_params.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace nt {

constexpr float kPi = 3.14159265358979f;
constexpr int kLineBits = 18;                       // 262144 samples = 2.7 s at 96 kHz
constexpr uint32_t kLineLen = 1u << kLineBits, kLineMask = kLineLen - 1;
constexpr int kCtl = 32;                            // control rate: every 32 samples
constexpr int kMaxTaps = 4;

struct Rng
{
    uint32_t s = 1;
    uint32_t next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
    float uni() { return (float)(next() >> 8) * (1.0f / 16777216.0f); }       // 0 .. 1
    float bi() { return uni() * 2.0f - 1.0f; }                                   // -1 .. 1
};

struct Settings
{
    float levelDb = 0.0f;
    float timeMs = 500.0f;          // the loop length, already resolved from free / synced
    int taps = 3, pattern = 0;
    float feedback = 0.45f;         // 0 .. 1 (knob), scaled by feedbackAmt
    float drift = 0.3f, dark = 0.3f, nebula = 0.3f, spread = 0.5f, mix = 0.4f;
    bool bend = false;
    float bWalk = 0.0f, bSweat = 0.0f, bTerror = 0.0f, bGasp = 0.0f, bFinger = 0.0f, bHaze = 0.0f;
    int bDiode = 0;
    int bPatch = 0;                 // 0 Norm, 1 Ping, 2 Swarm (acts only while bend is up)
    bool engage = true;            // footswitch: off = true bypass (dry), with a ~5 ms ramp
};

// the loop clipper: unity gain for small signals, bounded by 1 (a Pade tanh)
inline float satSi(float x)
{
    x = std::max(-3.0f, std::min(3.0f, x));
    return x * (27.0f + x * x) / (27.0f + 9.0f * x * x);
}
inline float satGe(float x)           // germanium: the positive half squashes sooner and harder than the negative
{
    return x >= 0.0f ? satSi(x * 1.6f) * (1.0f / 1.6f) : satSi(x * 0.8f) * (1.0f / 0.8f);
}
inline float satLed(float x)          // an LED across the loop: a hard knee at about 0.55
{
    const float k = 0.55f;
    const float c = std::max(-k, std::min(k, x));
    return c + 0.25f * satSi((x - c) * 2.0f);
}

class Allpass
{
public:
    Allpass() : buf_(4096, 0.0f) {}
    void setup(int len) { len_ = std::max(2, std::min((int)buf_.size(), len)); i_ = 0; std::fill(buf_.begin(), buf_.end(), 0.0f); }
    void clear() { std::fill(buf_.begin(), buf_.end(), 0.0f); i_ = 0; }
    float process(float x, float g)
    {
        const float b = buf_[(size_t)i_];
        const float y = b - g * x;
        buf_[(size_t)i_] = x + g * y;
        if (++i_ >= len_) i_ = 0;
        return y;
    }
private:
    std::vector<float> buf_;
    int len_ = 2, i_ = 0;
};

class Engine
{
public:
    Engine() : lineL_(kLineLen, 0.0f), lineR_(kLineLen, 0.0f) { prepare(48000.0f); }

    void prepare(float fs)
    {
        fs_ = fs < 8000.0f ? 48000.0f : (fs > 96000.0f ? 96000.0f : fs);
        static const int kApLen[4] = { 142, 211, 307, 421 };            // at 48 kHz; R is a little longer
        for (int k = 0; k < 4; ++k)
        {
            const float sc = fs_ / 48000.0f;
            apL_[k].setup((int)((float)kApLen[k] * sc));
            apR_[k].setup((int)((float)(kApLen[k] + 13 + 5 * k) * sc));
            hzL_[k].setup((int)((float)(kApLen[k] + 31) * sc));
            hzR_[k].setup((int)((float)(kApLen[k] + 47 + 3 * k) * sc));
        }
        engStep_ = 1.0f / (0.005f * fs_);
        slew_ = 1.0f - std::exp(-1.0f / (0.012f * fs_));
        gslew_ = 1.0f - std::exp(-1.0f / (0.004f * fs_));
        dcR_ = 1.0f - 125.6f / fs_;
        reset();
    }

    void reset()
    {
        std::fill(lineL_.begin(), lineL_.end(), 0.0f);
        std::fill(lineR_.begin(), lineR_.end(), 0.0f);
        for (int k = 0; k < 4; ++k) { apL_[k].clear(); apR_[k].clear(); hzL_[k].clear(); hzR_[k].clear(); }
        w_ = 0;
        lpL_ = lpR_ = dcxL_ = dcxR_ = dcyL_ = dcyR_ = shL_ = shR_ = 0.0f;
        driftRng_.s = 0x9E3779B9u; bendRng_.s = 0x2545F491u; hissRng_.s = 0x1234567u;
        for (int k = 0; k < kMaxTaps; ++k)
        {
            dNow_[k] = dTgt_[k] = 0.0f;
            gNow_[k] = 0.0f;
            panNow_[k] = 0.0f;
            dr1_[k] = dr2_[k] = dg1_[k] = dg2_[k] = 0.0f;
            drTgt_[k] = driftRng_.bi(); dgTgt_[k] = driftRng_.uni();
            drLeft_[k] = 1 + (int)(driftRng_.uni() * 1.0f * fs_ / kCtl);
            walkOff_[k] = 0.0f; gate_[k] = 1.0f; gateLeft_[k] = 0;
        }
        walkLeft_ = 0; wowPh_ = 0.0f; flutPh_ = 0.0f; ctlCount_ = 0; first_ = true;
    }

    void set(const Settings& s)
    {
        s_ = s;
        engT_ = s.engage ? 1.0f : 0.0f;
        if (first_) eng_ = engT_;          // the very first block starts in the right state, no ramp
    }

    void process(const float* inL, const float* inR, float* outL, float* outR, int n)
    {
                for (int i = 0; i < n; ++i)
        {
            if (ctlCount_ == 0) control();
            if (++ctlCount_ >= kCtl) ctlCount_ = 0;

            const float xl = inL[i], xr = inR[i];
            const int nTaps = std::max(1, std::min(kMaxTaps, s_.taps));

            // ---- read the taps
            float wl = 0.0f, wr = 0.0f, fl = 0.0f, fr = 0.0f, sl = 0.0f, sr = 0.0f;
            const bool swarm = bPatch_ == 2;
            for (int k = 0; k < kMaxTaps; ++k)
            {
                dNow_[k] += (dTgt_[k] - dNow_[k]) * slew_;
                gNow_[k] += (gTgt_[k] - gNow_[k]) * gslew_;
                panNow_[k] += (panTgt_[k] - panNow_[k]) * gslew_;
                const float d = dNow_[k];
                const int di = (int)d;
                const float fr_ = d - (float)di;
                const uint32_t i0 = (w_ - (uint32_t)di) & kLineMask, i1 = (i0 - 1u) & kLineMask;
                const float tl = lineL_[i0] + (lineL_[i1] - lineL_[i0]) * fr_;
                const float tr = lineR_[i0] + (lineR_[i1] - lineR_[i0]) * fr_;
                if (k == nTaps - 1) { fl = tl; fr = tr; }
                const float p = panNow_[k];
                const float gl = 1.0f - std::max(0.0f, p), gr = 1.0f + std::min(0.0f, p);
                wl += tl * gNow_[k] * gl;
                wr += tr * gNow_[k] * gr;
                if (swarm) { sl += tl * gNow_[k]; sr += tr * gNow_[k]; }
            }
            if (swarm) { fl = sl * swarmK_; fr = sr * swarmK_; }       // SWARM: every sounding tap feeds the loop

            // ---- the loop: DARK, NEBULA, DC block, FEEDBACK, clipper
            float yl = fl, yr = fr;
            lpL_ += (yl - lpL_) * darkA_; yl = lpL_;
            lpR_ += (yr - lpR_) * darkA_; yr = lpR_;
            {
                float al = yl, ar = yr;
                for (int k = 0; k < 4; ++k) { al = apL_[k].process(al, apG_); ar = apR_[k].process(ar, apG_); }
                yl += (al - yl) * nebula_;
                yr += (ar - yr) * nebula_;
            }
            if (bSweat_ > 0.0f)
            {
                shL_ += (yl - shL_) * sweatA_; shR_ += (yr - shR_) * sweatA_;     // the lows leak away
                yl -= shL_; yr -= shR_;
                yl += hissRng_.bi() * bSweat_ * 0.012f; yr += hissRng_.bi() * bSweat_ * 0.012f;
            }
            {
                const float ol = yl - dcxL_ + dcR_ * dcyL_; dcxL_ = yl; dcyL_ = ol; yl = ol;
                const float orr = yr - dcxR_ + dcR_ * dcyR_; dcxR_ = yr; dcyR_ = orr; yr = orr;
            }
            yl *= fb_; yr *= fb_;
            if (bDiode_ == 1) { yl = satGe(yl * drive_) * post_; yr = satGe(yr * drive_) * post_; }
            else if (bDiode_ == 2) { yl = satLed(yl * drive_) * post_; yr = satLed(yr * drive_) * post_; }
            else { yl = satSi(yl * drive_) * post_; yr = satSi(yr * drive_) * post_; }
            if (std::fabs(yl) < 1e-15f) yl = 0.0f;
            if (std::fabs(yr) < 1e-15f) yr = 0.0f;
            if (bPatch_ == 1) { lineL_[w_] = xl + yr; lineR_[w_] = xr + yl; }     // PING: the loop returns cross channels
            else { lineL_[w_] = xl + yl; lineR_[w_] = xr + yr; }
            w_ = (w_ + 1u) & kLineMask;

            // ---- the wet bus
            if (bHaze_ > 0.0f)
            {
                float al = wl, ar = wr;
                for (int k = 0; k < 4; ++k) { al = hzL_[k].process(al, 0.62f); ar = hzR_[k].process(ar, 0.62f); }
                wl += (al - wl) * bHaze_; wr += (ar - wr) * bHaze_;
            }
            const float ol = (xl * dryG_ + wl * wetG_) * levelG_;
            const float orr = (xr * dryG_ + wr * wetG_) * levelG_;
            if (eng_ < engT_) eng_ = std::min(engT_, eng_ + engStep_);
            else if (eng_ > engT_) eng_ = std::max(engT_, eng_ - engStep_);
            if (eng_ >= 1.0f) { outL[i] = ceiling(ol); outR[i] = ceiling(orr); }
            else { outL[i] = xl + (ceiling(ol) - xl) * eng_; outR[i] = xr + (ceiling(orr) - xr) * eng_; }
        }
    }

private:
    // transparent below 0.9, tends to 1.0 above and never reaches it
    static float ceiling(float x)
    {
        const float a = std::fabs(x);
        if (a <= 0.9f) return x;
        const float y = 0.9f + 0.09f * satSi((a - 0.9f) * 10.0f);
        return x < 0.0f ? -y : y;
    }

    // every 32 samples: targets for the delay times, gains and pans, and the loop's coefficients
    void control()
    {
        const Settings& s = s_;
        const float fs = fs_;
        const bool bend = s.bend;
        const float bWalk = bend ? s.bWalk : 0.0f, bFinger = bend ? s.bFinger : 0.0f, bGasp = bend ? s.bGasp : 0.0f;
        bSweat_ = bend ? s.bSweat : 0.0f;
        bHaze_ = bend ? s.bHaze : 0.0f;
        bDiode_ = bend ? s.bDiode : 0;
        const float terror = bend ? s.bTerror : 0.0f;
        bPatch_ = bend ? std::max(0, std::min(2, s.bPatch)) : 0;
        // SWARM scale: each tap gain is <= 1/sqrt(n); times 1/sqrt(n) the n taps sum to at most 1 (Norm's loop gain)
        swarmK_ = 1.0f / std::sqrt((float)std::max(1, std::min(kMaxTaps, s.taps)));

        // loop coefficients
        const float dark = std::max(0.0f, std::min(1.0f, s.dark));
        darkA_ = dark < 0.001f ? 1.0f : 1.0f - std::exp(-2.0f * kPi * ntp::darkHz(dark) / fs);
        nebula_ = std::max(0.0f, std::min(1.0f, s.nebula));
        apG_ = 0.5f + 0.2f * nebula_;
        fb_ = ntp::feedbackAmt(std::max(0.0f, std::min(1.0f, s.feedback))) * (1.0f + 0.18f * terror);
        drive_ = 1.0f + 3.0f * terror;
        post_ = 1.0f / (1.0f + 1.8f * terror);       // TERROR drives the clipper harder but gives back part of the gain
        if (bSweat_ > 0.0f) sweatA_ = 1.0f - std::exp(-2.0f * kPi * (60.0f + 500.0f * bSweat_) / fs);

        // mix / level
        const float m = std::max(0.0f, std::min(1.0f, s.mix));
        dryG_ = std::cos(m * 0.5f * kPi);
        wetG_ = std::sin(m * 0.5f * kPi);
        levelG_ = std::pow(10.0f, std::max(-60.0f, std::min(12.0f, s.levelDb)) * 0.05f);

        // taps
        const int n = std::max(1, std::min(kMaxTaps, s.taps));
        float pos[4];
        ntp::tapPositions(n, s.pattern, pos);
        const float T = std::max(ntp::kMinTimeMs, std::min(ntp::kMaxTimeMs, s.timeMs)) * 0.001f * fs;
        const float sp = std::max(0.0f, std::min(1.0f, s.spread));
        const float dr = std::max(0.0f, std::min(1.0f, s.drift));
        const float ctlSec = (float)kCtl / fs;

        // walk: every so often every tap picks a new place to stand
        if (bWalk > 0.0f)
        {
            if (--walkLeft_ <= 0)
            {
                walkLeft_ = (int)((0.25f + 1.2f * (1.0f - bWalk) + 0.4f * bendRng_.uni()) / ctlSec);
                for (int k = 0; k < kMaxTaps; ++k) walkOff_[k] = bendRng_.bi() * bWalk * 0.30f;     // up to +-30 % of the tap's place
            }
        }
        else for (int k = 0; k < kMaxTaps; ++k) walkOff_[k] = 0.0f;
        // finger: wow (0.5 Hz) and flutter (6 Hz) on every tap
        wowPh_ += 0.5f * ctlSec; if (wowPh_ >= 1.0f) wowPh_ -= 1.0f;
        flutPh_ += 6.3f * ctlSec; if (flutPh_ >= 1.0f) flutPh_ -= 1.0f;
        const float wow = bFinger > 0.0f ? std::sin(2.0f * kPi * wowPh_) : 0.0f;
        const float flut = bFinger > 0.0f ? std::sin(2.0f * kPi * flutPh_) : 0.0f;
        const float wowK = 1.0f - std::exp(-ctlSec / 0.35f);       // the drift's smoothing: ~0.35 s two-pole

        for (int k = 0; k < kMaxTaps; ++k)
        {
            // drift: a random target every 0.8 .. 2.6 s per tap, smoothed twice
            if (--drLeft_[k] <= 0)
            {
                drLeft_[k] = (int)((0.8f + 1.8f * driftRng_.uni()) / ctlSec);
                drTgt_[k] = driftRng_.bi();
                dgTgt_[k] = driftRng_.uni();
            }
            dr1_[k] += (drTgt_[k] - dr1_[k]) * wowK; dr2_[k] += (dr1_[k] - dr2_[k]) * wowK;
            dg1_[k] += (dgTgt_[k] - dg1_[k]) * wowK; dg2_[k] += (dg1_[k] - dg2_[k]) * wowK;

            const int kk = std::min(k, n - 1);
            float d = pos[kk] * T;
            d += dr * dr2_[k] * 0.005f * fs;                                  // +- 5 ms at DRIFT 100 %
            d += walkOff_[k] * pos[kk] * T;
            if (bFinger > 0.0f)
                d += bFinger * (wow * 0.012f + flut * 0.0012f) * fs * (0.6f + 0.2f * (float)k);
            d = std::max(64.0f, std::min(d, (float)kLineLen - 64.0f));
            dTgt_[k] = d;

            // gate (GASP): cold joints
            if (bGasp > 0.0f)
            {
                if (gateLeft_[k] > 0) { if (--gateLeft_[k] == 0) gate_[k] = 1.0f; }
                else if (bendRng_.uni() < bGasp * 0.012f) { gate_[k] = 0.0f; gateLeft_[k] = 1 + (int)((0.02f + 0.16f * bendRng_.uni()) / ctlSec); }
            }
            else { gate_[k] = 1.0f; gateLeft_[k] = 0; }

            const float base = k < n ? 1.0f / std::sqrt((float)n) : 0.0f;
            const float twinkle = 1.0f - 0.45f * dr * dg2_[k];                 // drift also breathes each tap's level
            gTgt_[k] = base * twinkle * gate_[k];
            panTgt_[k] = k < n ? ntp::tapPan(n, k) * sp : 0.0f;
        }
        if (first_)
        {
            for (int k = 0; k < kMaxTaps; ++k) { dNow_[k] = dTgt_[k]; gNow_[k] = gTgt_[k]; panNow_[k] = panTgt_[k]; }
            first_ = false;
        }
    }

    Settings s_;
    float fs_ = 48000.0f, slew_ = 0.002f, gslew_ = 0.005f, dcR_ = 0.997f;
    std::vector<float> lineL_, lineR_;
    uint32_t w_ = 0;
    Allpass apL_[4], apR_[4], hzL_[4], hzR_[4];
    float lpL_ = 0, lpR_ = 0, dcxL_ = 0, dcxR_ = 0, dcyL_ = 0, dcyR_ = 0, shL_ = 0, shR_ = 0;
    float darkA_ = 1.0f, nebula_ = 0.0f, apG_ = 0.5f, fb_ = 0.0f, drive_ = 1.0f, post_ = 1.0f, sweatA_ = 0.01f;
    float dryG_ = 1.0f, wetG_ = 0.0f, levelG_ = 1.0f;
    float bSweat_ = 0.0f, bHaze_ = 0.0f;
    int bDiode_ = 0, bPatch_ = 0;
    float swarmK_ = 1.0f;
    float dNow_[4] = {}, dTgt_[4] = {}, gNow_[4] = {}, gTgt_[4] = {}, panNow_[4] = {}, panTgt_[4] = {};
    float dr1_[4] = {}, dr2_[4] = {}, dg1_[4] = {}, dg2_[4] = {}, drTgt_[4] = {}, dgTgt_[4] = {};
    int drLeft_[4] = {};
    float walkOff_[4] = {}, gate_[4] = { 1, 1, 1, 1 };
    int gateLeft_[4] = {}, walkLeft_ = 0;
    float wowPh_ = 0.0f, flutPh_ = 0.0f;
    int ctlCount_ = 0;
    bool first_ = true;
    float eng_ = 1.0f, engT_ = 1.0f, engStep_ = 0.004f;
    Rng driftRng_, bendRng_, hissRng_;
};

}  // namespace nt

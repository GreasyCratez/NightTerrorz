// NightTerrorz.cpp - Night Terrorz: a constellation delay insert effect for standalone MPCs, with a circuit-bent
// BENT page.
//
// SPDX-License-Identifier: MIT
//
// The DSP lives in src/nt_engine.h and the parameter list in src/nt_params.h (both shared with the tests). This file
// feeds the engine, resolves TIME (free milliseconds, or a beat division of the MPC's tempo) and formats values.
//
// The controls:
//   TIME       length of the loop (the last, longest tap): 40 ms .. 2 s free, or a division of the beat with SYNC
//   TAPS       1 .. 4 taps, placed by PATTERN: EVEN, DOTTED or GOLDEN (golden-ratio gaps)
//   FEEDBACK   how much of the last tap goes round again (every pass repaints the constellation)
//   DRIFT      slow, smooth random movement of each tap in time (and a twinkle in its level)
//   DARK       low-pass in the loop: each pass is darker
//   NEBULA     four allpasses in the loop: each pass is smeared
//   SPREAD     pans the taps across the stereo field
//   MIX        dry / wet, LEVEL  output level
//   SYNC       TIME follows the MPC's tempo; without a tempo from the host it falls back to the free time
//   ENGAGE     the footswitch: off = true bypass, 5 ms ramp (appended last in 0.2.0)
//   BENT       eight appended parameters, inert while Bend is down (BENT tab), plus PATCH (Norm / Ping / Swarm)
//
// Threads: no host calls (except after a preset pick, gc_preset_report.h), no threads, and the plugin never writes its own parameters. prepare() and reset() only
// raise flags; the engine is prepared on the audio thread.
//
// MIDI: the MPC gives effects no MIDI, so there is none.

#include "mpc_plugin.h"
#include "gc_preset_report.h"   // the MPC's knobs follow a preset pick
#include "nt_engine.h"
#include "nt_params.h"

#include <atomic>
#include <cmath>
#include <cstdio>
#include <memory>
#include <string>
#include <vector>

using namespace ntp;

class NightTerrorz : public mpc::Plugin
{
public:
    NightTerrorz() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        auto pct = [&](const char* id, const char* name, float def) { addParam(floatParam(id, name, 0.0f, 100.0f, def, "%", 0)); };
        addParam(floatParam("level", "Level", -24.0f, 6.0f, 0.0f, "dB", 1));
        // the face
        pct("time", "Time", 50.0f);
        addParam(choiceParam("taps", "Taps", { "1", "2", "3", "4" }, 2));
        addParam(choiceParam("pattern", "Pattern", { "Even", "Dotted", "Golden" }, 2));
        pct("feedback", "Feedback", 45.0f);
        pct("drift", "Drift", 35.0f);
        pct("dark", "Dark", 35.0f);
        pct("nebula", "Nebula", 30.0f);
        pct("spread", "Spread", 60.0f);
        pct("mix", "Mix", 35.0f);
        // secondary
        addParam(boolParam("sync", "Sync", false));
        // BENT page: circuit bends, inert while Bend is down (the stock pedal, bit for bit)
        pct("b_walk", "Walk", 0.0f);
        pct("b_sweat", "Sweat", 0.0f);
        pct("b_terror", "Terror", 0.0f);
        pct("b_gasp", "Gasp", 0.0f);
        pct("b_finger", "Finger", 0.0f);
        pct("b_haze", "Haze", 0.0f);
        addParam(choiceParam("b_diode", "Diode", { "Si", "Ge", "LED" }, 0));
        addParam(boolParam("b_bend", "Bend", false));
        addParam(boolParam("engage", "Engage", true));         // the footswitch (0.2.0, appended)
        addParam(choiceParam("b_patch", "Patch", { "Norm", "Ping", "Swarm" }, 0));   // BENT re-patch (appended last)
        if (numParams() != kNumParams) mpc::log("NightTerrorz: parameter count mismatch");

        addPrograms();
        engine_.reset(new nt::Engine());
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        pendingFs_.store(sampleRate > 1000.0 ? sampleRate : 48000.0, std::memory_order_release);
    }

    void reset() override { resetPending_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        const double newFs = pendingFs_.exchange(0.0, std::memory_order_acq_rel);
        if (newFs > 0.0) { engine_->prepare((float)newFs); resetPending_.store(false); }
        if (resetPending_.exchange(false, std::memory_order_acq_rel)) engine_->reset();
        const int n = ctx.numFrames;

        // TIME: free milliseconds, or a beat division of the MPC's tempo (falls back to free without a tempo)
        const float c = get(kTime) / 100.0f;
        float ms = freeTimeMs(c);
        const bool haveTempo = ctx.transport.valid && ctx.transport.tempoValid && ctx.transport.bpm >= 20.0 && ctx.transport.bpm <= 400.0;
        tempoOk_.store(haveTempo, std::memory_order_relaxed);
        if (getBool(kSync) && haveTempo)
        {
            ms = (float)(divBeats(divIndex(c)) * 60000.0 / ctx.transport.bpm);
            while (ms > kMaxTimeMs) ms *= 0.5f;
            while (ms < kMinTimeMs) ms *= 2.0f;
        }
        shownMs_.store(ms, std::memory_order_relaxed);

        nt::Settings s;
        s.levelDb = get(kLevel);
        s.timeMs = ms;
        s.taps = getInt(kTaps) + 1;
        s.pattern = getInt(kPattern);
        s.feedback = get(kFeedback) / 100.0f;
        s.drift = get(kDrift) / 100.0f;
        s.dark = get(kDark) / 100.0f;
        s.nebula = get(kNebula) / 100.0f;
        s.spread = get(kSpread) / 100.0f;
        s.mix = get(kMix) / 100.0f;
        s.bend = getBool(kBend);
        s.bWalk = get(kBWalk) / 100.0f; s.bSweat = get(kBSweat) / 100.0f; s.bTerror = get(kBTerror) / 100.0f;
        s.bGasp = get(kBGasp) / 100.0f; s.bFinger = get(kBFinger) / 100.0f; s.bHaze = get(kBHaze) / 100.0f;
        s.bDiode = getInt(kBDiode);
        s.bPatch = std::max(0, std::min(2, getInt(kBPatch)));
        s.engage = getBool(kEngage);
        engine_->set(s);

        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];
        engine_->process(inL, inR, outL, outR, n);
    }

    bool formatValue(int index, float v, std::string& out) override
    {
        char buf[40];
        auto put = [&](const char* fmt, double x) { std::snprintf(buf, sizeof buf, fmt, x); out = buf; return true; };
        auto pctOff = [&](float x) { if (x < 0.5f) { out = "Off"; return true; } return put("%.0f %%", (double)x); };
        switch (index)
        {
            case kLevel: return put("%+.1f dB", (double)v);
            case kTime:
            {
                const float c = v / 100.0f;
                if (getBool(kSync) && tempoOk_.load(std::memory_order_relaxed))
                {
                    const float ms = shownMs_.load(std::memory_order_relaxed);
                    std::snprintf(buf, sizeof buf, ms >= 1000.0f ? "%s  %.2f s" : "%s  %.0f ms", divName(divIndex(c)),
                                  ms >= 1000.0f ? (double)ms * 0.001 : (double)ms);
                    out = buf;
                    return true;
                }
                const float ms = freeTimeMs(c);
                return ms >= 1000.0f ? put("%.2f s", (double)ms * 0.001) : put("%.0f ms", (double)ms);
            }
            case kFeedback: case kDrift: case kNebula: case kSpread: case kMix: return put("%.0f %%", (double)v);
            case kDark:
            {
                if (v < 0.5f) { out = "Open"; return true; }
                const float hz = darkHz(v / 100.0f);
                return hz < 1000.0f ? put("%.0f Hz", (double)hz) : put("%.1f kHz", (double)hz * 0.001);
            }
            case kBWalk: case kBSweat: case kBTerror: case kBGasp: case kBFinger: case kBHaze: return pctOff(v);
            default: break;
        }
        return false;
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Night Terrorz";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('N', 't', 'T', 'z');   // == "uid" in plugin.json
        i.version = 3010;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.sendsMidi = false;
        i.wantsMidi = false;
        i.tailSamples = 0;
        return i;
    }

    // ----- factory programs ------------------------------------------------------------------------------------------
    void addPrograms()
    {
        std::vector<float> def((size_t)numParams());
        for (int i = 0; i < numParams(); ++i) def[(size_t)i] = param(i).def;
        struct KV { int p; float v; };
        auto prog = [&](const char* name, std::initializer_list<KV> kv) {
            std::vector<float> v = def;
            for (const KV& x : kv) v[(size_t)x.p] = x.v;
            addProgram(name, v);
        };
        auto tp = [](float ms) { return 100.0f * std::log(ms / kMinTimeMs) / std::log(kMaxTimeMs / kMinTimeMs); };   // ms -> TIME knob %
        auto dv = [](int i) { return (i + 0.5f) / (float)kNumDivs * 100.0f; };                                          // division -> TIME knob %
        prog("Init", {});
        prog("Lucid Drift", { { kTime, tp(520) }, { kTaps, 2 }, { kPattern, 2 }, { kFeedback, 45 }, { kDrift, 40 }, { kDark, 35 },
                              { kNebula, 30 }, { kSpread, 55 }, { kMix, 35 } });
        prog("Warm Bed", { { kTime, tp(380) }, { kTaps, 1 }, { kPattern, 0 }, { kFeedback, 35 }, { kDrift, 15 }, { kDark, 55 },
                           { kNebula, 15 }, { kSpread, 40 }, { kMix, 30 } });
        prog("Falling Asleep", { { kTime, tp(900) }, { kTaps, 3 }, { kPattern, 2 }, { kFeedback, 62 }, { kDrift, 40 }, { kDark, 60 },
                                 { kNebula, 55 }, { kSpread, 70 }, { kMix, 40 } });
        prog("Bad Dream Loop", { { kTime, tp(1400) }, { kTaps, 2 }, { kPattern, 1 }, { kFeedback, 72 }, { kDrift, 55 }, { kDark, 45 },
                                 { kNebula, 60 }, { kSpread, 60 }, { kMix, 45 } });
        prog("Night Shift Slap", { { kTime, tp(120) }, { kTaps, 1 }, { kPattern, 0 }, { kFeedback, 20 }, { kDrift, 0 }, { kDark, 30 },
                                   { kNebula, 0 }, { kSpread, 70 }, { kMix, 30 } });
        prog("Moonlit Dub", { { kTime, dv(5) }, { kSync, 1 }, { kTaps, 2 }, { kPattern, 1 }, { kFeedback, 58 }, { kDrift, 20 },
                              { kDark, 70 }, { kNebula, 25 }, { kSpread, 50 }, { kMix, 40 } });
        prog("Constellation Pad", { { kTime, tp(1700) }, { kTaps, 3 }, { kPattern, 2 }, { kFeedback, 70 }, { kDrift, 70 }, { kDark, 50 },
                                    { kNebula, 85 }, { kSpread, 100 }, { kMix, 50 } });
        prog("Sleep Paralysis", { { kTime, tp(1900) }, { kTaps, 1 }, { kPattern, 0 }, { kFeedback, 80 }, { kDrift, 30 }, { kDark, 65 },
                                  { kNebula, 75 }, { kSpread, 30 }, { kMix, 50 } });
        prog("Insomnia Eighths", { { kTime, dv(2) }, { kSync, 1 }, { kTaps, 3 }, { kPattern, 0 }, { kFeedback, 40 }, { kDrift, 5 },
                                   { kDark, 20 }, { kNebula, 10 }, { kSpread, 80 }, { kMix, 35 } });
        prog("Dust Mite Orbit", { { kTime, tp(260) }, { kTaps, 3 }, { kPattern, 2 }, { kFeedback, 50 }, { kDrift, 80 }, { kDark, 30 },
                                  { kNebula, 40 }, { kSpread, 90 }, { kMix, 35 } });
        prog("Bent: Sleepwalker", { { kTime, tp(600) }, { kTaps, 3 }, { kPattern, 2 }, { kFeedback, 55 }, { kDrift, 45 }, { kDark, 40 },
                                    { kNebula, 30 }, { kSpread, 70 }, { kMix, 40 }, { kBend, 1 }, { kBWalk, 60 }, { kBFinger, 20 } });
        prog("Bent: Cold Sweat", { { kTime, tp(750) }, { kTaps, 2 }, { kPattern, 1 }, { kFeedback, 68 }, { kDrift, 30 }, { kDark, 40 },
                                   { kNebula, 40 }, { kSpread, 60 }, { kMix, 40 }, { kBend, 1 }, { kBSweat, 70 }, { kBGasp, 30 },
                                   { kBHaze, 30 }, { kBDiode, 1 } });
        prog("Bent: Night Terror", { { kTime, tp(480) }, { kTaps, 2 }, { kPattern, 0 }, { kFeedback, 62 }, { kDrift, 25 }, { kDark, 35 },
                                     { kNebula, 35 }, { kSpread, 60 }, { kMix, 40 }, { kBend, 1 }, { kBTerror, 55 }, { kBGasp, 20 },
                                     { kBHaze, 40 }, { kBDiode, 2 } });
        prog("Bent: Ping Terror", { { kTime, tp(540) }, { kTaps, 2 }, { kPattern, 2 }, { kFeedback, 66 }, { kDrift, 30 }, { kDark, 40 },
                                    { kNebula, 35 }, { kSpread, 80 }, { kMix, 45 }, { kBend, 1 }, { kBTerror, 25 }, { kBPatch, 1 } });
    }

    std::unique_ptr<nt::Engine> engine_;
    std::atomic<double> pendingFs_{ 48000.0 };
    std::atomic<bool> resetPending_{ true };
    std::atomic<bool> tempoOk_{ false };
    std::atomic<float> shownMs_{ 500.0f };
};

GC_PLUGIN_ENTRY(NightTerrorz)

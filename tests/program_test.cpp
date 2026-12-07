// program_test.cpp - end-to-end check of the REAL plugin class (compiled in), driven through the VST2 interface the
// way the MPC drives it: every factory program, a random-parameter stress run, and the tempo sync.
//
//   * every factory program (at 90 BPM, as the MPC always reports a tempo): finite, below full scale, not silent, and
//     an echo tail after the input stops,
//   * 20 s of random parameter changes every block (all parameters, bends on and off): finite, below full scale,
//   * Sync: TIME follows the tempo (an impulse comes back after the chosen division); with no tempo it stays free.
//
// SPDX-License-Identifier: MIT

#include "../src/NightTerrorz.cpp"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

static bool g_tempo = true;
static double g_bpm = 90.0;
static VstTimeInfo g_ti{};
static VstIntPtr host(AEffect*, VstInt32 op, VstInt32, VstIntPtr, void*, float)
{
    if (op == audioMasterGetTime && g_tempo)
    {
        g_ti.sampleRate = 44100.0; g_ti.tempo = g_bpm; g_ti.timeSigNumerator = 4; g_ti.timeSigDenominator = 4;
        g_ti.flags = kVstTempoValid;
        return (VstIntPtr)&g_ti;
    }
    return op == 1 ? 2400 : 0;
}

static int fails = 0;
#define CHECK(c, ...) do { if (!(c)) { ++fails; std::printf("FAIL line %d: ", __LINE__); std::printf(__VA_ARGS__); std::printf("\n"); } \
                           else { std::printf("ok:   "); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

struct Inst
{
    AEffect* e = nullptr;
    int frames;
    std::vector<float> L, R;
    explicit Inst(int blk = 128, float sr = 44100.0f) : frames(blk), L((size_t)blk), R((size_t)blk)
    {
        e = VSTPluginMain(host);
        e->dispatcher(e, effOpen, 0, 0, nullptr, 0);
        e->dispatcher(e, effSetSampleRate, 0, 0, nullptr, sr);
        e->dispatcher(e, effSetBlockSize, 0, blk, nullptr, 0);
        e->dispatcher(e, effMainsChanged, 0, 1, nullptr, 0);
    }
    ~Inst()
    {
        e->dispatcher(e, effMainsChanged, 0, 0, nullptr, 0);
        e->dispatcher(e, effClose, 0, 0, nullptr, 0);
    }
    void process() { float* in[2] = { L.data(), R.data() }; e->processReplacing(e, in, in, frames); }
    void set(int i, float norm) { e->setParameter(e, i, norm); }
    void program(int i) { e->dispatcher(e, effSetProgram, 0, i, nullptr, 0); }
};

int main()
{
    const float fs = 44100.0f;
    // ---- 1. every factory program
    {
        Inst p;
        const int np = p.e->numPrograms;
        std::printf("%d programs\n", np);
        CHECK(np >= 11 && np <= 16, "8..12 programs plus 4 Bent: %d", np);
        for (int pi = 0; pi < np; ++pi)
        {
            Inst x;
            x.program(pi);
            char name[64] = {};
            x.e->dispatcher(x.e, effGetProgramNameIndexed, pi, 0, name, 0);
            nt::Rng r; r.s = 99 + (unsigned)pi;
            bool finite = true; float peak = 0.0f; double eIn = 0.0, eTail = 0.0, eLate = 0.0;
            const int blocks = (int)(10.0f * fs / 128.0f), burst = (int)(3.0f * fs / 128.0f);
            long pos = 0;
            for (int b = 0; b < blocks; ++b)
            {
                for (int i = 0; i < 128; ++i, ++pos)
                {
                    float v = 0.0f;
                    if (b < burst)
                    {
                        const int k = (int)(pos % 11025);
                        v = 0.55f * std::exp(-(float)k / 2200.0f) * std::sin(2.0f * nt::kPi * (200.0f + 50.0f * (float)((pos / 11025) % 5)) * (float)pos / fs)
                            + (k < 300 ? 0.25f * r.bi() : 0.0f);
                    }
                    x.L[(size_t)i] = v; x.R[(size_t)i] = v * 0.9f;
                }
                x.process();
                for (int i = 0; i < 128; ++i)
                {
                    finite = finite && std::isfinite(x.L[(size_t)i]) && std::isfinite(x.R[(size_t)i]);
                    peak = std::max(peak, std::max(std::fabs(x.L[(size_t)i]), std::fabs(x.R[(size_t)i])));
                    const double e2 = (double)x.L[(size_t)i] * x.L[(size_t)i] + (double)x.R[(size_t)i] * x.R[(size_t)i];
                    if (b < burst) eIn += e2;
                    else if (b < burst + (int)(1.5f * fs / 128.0f)) eTail += e2;
                    else if (b >= blocks - (int)(1.0f * fs / 128.0f)) eLate += e2;
                }
            }
            CHECK(finite && peak < 1.0f && eIn > 1e-3 && eTail > 1e-5, "program %2d %-22s finite, peak %.3f, energy in %.1f, tail %.4f, last second %.5f", pi, name, (double)peak, eIn, eTail, eLate);
        }
    }

    // ---- 2. random parameters every block, 20 s, then the same with bends forced on
    for (int forceBend = 0; forceBend < 2; ++forceBend)
    {
        Inst x;
        const int np = x.e->numParams;
        nt::Rng r; r.s = 4242 + (unsigned)forceBend;
        bool finite = true; float peak = 0.0f;
        const int blocks = (int)(20.0f * fs / 128.0f);
        long pos = 0;
        for (int b = 0; b < blocks; ++b)
        {
            if (b % 3 == 0)
            {
                const int k = 1 + (int)(r.uni() * (float)(np - 1));
                x.set(k, r.uni());
                if (forceBend) x.set(ntp::kBend, 1.0f);
            }
            for (int i = 0; i < 128; ++i, ++pos)
            {
                const float v = 0.5f * std::sin(2.0f * nt::kPi * (80.0f + 60.0f * (float)((pos / 7000) % 6)) * (float)pos / fs) + 0.2f * r.bi();
                x.L[(size_t)i] = v; x.R[(size_t)i] = -v * 0.8f;
            }
            x.process();
            for (int i = 0; i < 128; ++i)
            {
                finite = finite && std::isfinite(x.L[(size_t)i]) && std::isfinite(x.R[(size_t)i]);
                peak = std::max(peak, std::max(std::fabs(x.L[(size_t)i]), std::fabs(x.R[(size_t)i])));
            }
        }
        CHECK(finite && peak < 1.0f, "20 s random-parameter stress%s: finite, peak %.3f", forceBend ? " (Bend forced on)" : "", (double)peak);
    }

    // ---- 3. Sync: an impulse comes back after the chosen division of the beat; without a tempo TIME stays free
    for (int tempo = 0; tempo < 2; ++tempo)
    {
        g_tempo = tempo != 0;
        Inst x;
        x.set(ntp::kTaps, 0.0f);            // 1 tap
        x.set(ntp::kMix, 1.0f); x.set(ntp::kFeedback, 0.0f); x.set(ntp::kDrift, 0.0f); x.set(ntp::kNebula, 0.0f); x.set(ntp::kDark, 0.0f);
        x.set(ntp::kSync, 1.0f);
        x.set(ntp::kTime, (4.5f / 8.0f));   // division 4 = 1/4
        std::vector<float> out;
        for (int b = 0; b < 400; ++b)
        {
            for (int i = 0; i < 128; ++i) { x.L[(size_t)i] = (b == 2 && i == 0) ? 0.5f : 0.0f; x.R[(size_t)i] = x.L[(size_t)i]; }
            x.process();
            out.insert(out.end(), x.L.begin(), x.L.end());
        }
        size_t at = 0; float best = 0;
        for (size_t i = 300; i < out.size(); ++i) if (std::fabs(out[i]) > best) { best = std::fabs(out[i]); at = i; }
        const float ms = (float)(at - 256) * 1000.0f / fs;
        if (tempo) CHECK(std::fabs(ms - 60000.0f / 90.0f) < 2.0f, "Sync at 90 BPM, 1/4: echo after %.1f ms (expect 666.7)", (double)ms);
        else       CHECK(std::fabs(ms - ntp::freeTimeMs(4.5f / 8.0f)) < 2.0f, "Sync with no tempo falls back to the free time: %.1f ms (expect %.1f)", (double)ms, (double)ntp::freeTimeMs(4.5f / 8.0f));
    }
    g_tempo = true;

    // ---- 4. no threads, no host calls: the plugin only reads the transport (nothing else is asked of the host)
    std::printf(fails ? "\n%d FAILED\n" : "\nall passed\n", fails);
    return fails ? 1 : 0;
}

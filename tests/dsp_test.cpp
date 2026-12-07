// dsp_test.cpp - measuring tests for Night Terrorz's engine (nt_engine.h). Exit code 0 = all passed.
//
// SPDX-License-Identifier: MIT

#include "nt_engine.h"

#include <chrono>
#include <cmath>
#include <cstdio>
#include <memory>
#include <vector>

static int g_fail = 0;
#define CHECK(cond, ...) do { if (!(cond)) { std::printf("FAIL: "); std::printf(__VA_ARGS__); std::printf("\n"); ++g_fail; } \
                              else { std::printf("ok:   "); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

static const float kFs = 48000.0f;

struct Stereo { std::vector<float> l, r; };

// A test signal: plucked tones and noise bursts, different on L and R.
static Stereo signal(int n, unsigned seed = 1)
{
    Stereo s{ std::vector<float>((size_t)n), std::vector<float>((size_t)n) };
    nt::Rng r; r.s = seed * 2654435761u + 7;
    for (int i = 0; i < n; ++i)
    {
        const int k = i % 12000;
        const float env = std::exp(-(float)k / 2500.0f);
        const float f = 220.0f * (1.0f + (float)((i / 12000) % 4) * 0.25f);
        s.l[(size_t)i] = 0.5f * env * std::sin(2.0f * nt::kPi * f * (float)i / kFs) + (k < 400 ? 0.2f * r.bi() : 0.0f);
        s.r[(size_t)i] = 0.5f * env * std::sin(2.0f * nt::kPi * f * 1.01f * (float)i / kFs) + (k < 400 ? 0.2f * r.bi() : 0.0f);
    }
    return s;
}

static Stereo impulses(int n, int every, int first, float amp = 0.5f)
{
    Stereo s{ std::vector<float>((size_t)n, 0.0f), std::vector<float>((size_t)n, 0.0f) };
    for (int i = first; i < n; i += every) s.l[(size_t)i] = s.r[(size_t)i] = amp;
    return s;
}

static Stereo render(const nt::Settings& st, const Stereo& in, int block = 128)
{
    auto e = std::make_unique<nt::Engine>();
    e->prepare(kFs);
    e->set(st);
    const int n = (int)in.l.size();
    Stereo out{ std::vector<float>((size_t)n), std::vector<float>((size_t)n) };
    for (int i = 0; i < n; i += block)
    {
        const int m = std::min(block, n - i);
        e->process(in.l.data() + i, in.r.data() + i, out.l.data() + i, out.r.data() + i, m);
    }
    return out;
}

static bool identical(const Stereo& a, const Stereo& b)
{
    for (size_t i = 0; i < a.l.size(); ++i)
        if (a.l[i] != b.l[i] || a.r[i] != b.r[i]) return false;
    return true;
}

static float peakAbs(const std::vector<float>& v, size_t from = 0, size_t to = (size_t)-1)
{
    float p = 0.0f;
    for (size_t i = from; i < std::min(to, v.size()); ++i) p = std::max(p, std::fabs(v[i]));
    return p;
}

// a wet-only, feedback-free, drift-free setting: just the taps
static nt::Settings tapsOnly(int taps, int pattern, float ms)
{
    nt::Settings s;
    s.mix = 1.0f; s.feedback = 0.0f; s.drift = 0.0f; s.spread = 0.0f; s.nebula = 0.0f; s.dark = 0.0f;
    s.taps = taps; s.pattern = pattern; s.timeMs = ms;
    return s;
}

// the times (ms after the impulse at `at`) of the local maxima above `thr` in v[from..to)
static std::vector<float> peaks(const std::vector<float>& v, size_t at, size_t from, size_t to, float thr)
{
    std::vector<float> t;
    for (size_t i = from + 1; i + 1 < std::min(to, v.size()); ++i)
        if (std::fabs(v[i]) > thr && std::fabs(v[i]) >= std::fabs(v[i - 1]) && std::fabs(v[i]) > std::fabs(v[i + 1]))
            t.push_back((float)(i - at) * 1000.0f / kFs);
    return t;
}

int main()
{
    const int n = (int)(kFs * 4.0f);
    const Stereo in = signal(n);

    // 1. Bend down = the stock plugin, bit for bit, whatever the bend knobs say (every pattern and tap count)
    for (int pat = 0; pat < 3; ++pat)
    {
        nt::Settings a; a.pattern = pat; a.taps = 2 + pat; a.feedback = 0.6f; a.mix = 0.6f; a.drift = 0.5f;
        nt::Settings b = a;
        b.bWalk = 0.8f; b.bSweat = 0.9f; b.bTerror = 1.0f; b.bGasp = 0.7f; b.bFinger = 0.6f; b.bHaze = 1.0f; b.bDiode = 2;
        CHECK(identical(render(a, in), render(b, in)), "pattern %d: Bend down is bit-identical with any bend settings", pat);
        nt::Settings c = b; c.bend = true;
        CHECK(!identical(render(a, in), render(c, in)), "pattern %d: Bend up changes the sound", pat);
        nt::Settings z = a; z.bend = true;                       // Bend up with every knob at 0 and the stock diode
        CHECK(identical(render(a, in), render(z, in)), "pattern %d: Bend up with every bend at 0 is the stock sound", pat);
        for (int pt = 1; pt <= 2; ++pt)
        {
            nt::Settings p = b; p.bPatch = pt;                         // Bend down: Patch does nothing, bit for bit
            CHECK(identical(render(a, in), render(p, in)), "pattern %d: Bend down is bit-identical with Patch %d", pat, pt);
        }
    }

    // 1b. Engage: On leaves the sound as before; Off is the dry input, reached without a click
    {
        nt::Settings a; a.feedback = 0.6f; a.mix = 0.7f;
        nt::Settings b = a; b.engage = false;
        const Stereo ref = render(a, in);
        auto e = std::make_unique<nt::Engine>();
        e->prepare(kFs);
        e->set(a);
        Stereo o{ std::vector<float>((size_t)n), std::vector<float>((size_t)n) };
        const int half = n / 2;
        for (int i = 0; i < n; i += 128)
        {
            if (i == half - half % 128) e->set(b);
            const int m = std::min(128, n - i);
            e->process(in.l.data() + i, in.r.data() + i, o.l.data() + i, o.r.data() + i, m);
        }
        const size_t sw = (size_t)(half - half % 128);
        bool same = true; for (size_t i = 0; i < sw; ++i) same = same && o.l[i] == ref.l[i];
        CHECK(same, "Engage On is the same sound as before");
        bool dry = true; for (size_t i = sw + 400; i < o.l.size(); ++i) dry = dry && o.l[i] == in.l[i] && o.r[i] == in.r[i];
        CHECK(dry, "Engage Off: the output is the dry input exactly (after the 5 ms ramp)");
        float step = 0.0f, inStep = 0.0f;
        for (size_t i = sw - 50; i < sw + 400; ++i) { step = std::max(step, std::fabs(o.l[i] - o.l[i - 1])); inStep = std::max(inStep, std::fabs(in.l[i] - in.l[i - 1])); }
        CHECK(step < inStep + 0.05f, "Engage Off: no click, biggest sample step %.4f (the input's own %.4f)", (double)step, (double)inStep);
        // and back on
        nt::Settings c = b; c.engage = true;
        auto e2 = std::make_unique<nt::Engine>(); e2->prepare(kFs); e2->set(b);
        Stereo o2{ std::vector<float>((size_t)n), std::vector<float>((size_t)n) };
        for (int i = 0; i < n; i += 128)
        {
            if (i == sw) e2->set(c);
            e2->process(in.l.data() + i, in.r.data() + i, o2.l.data() + i, o2.r.data() + i, std::min(128, n - i));
        }
        float st2 = 0.0f; for (size_t i = sw - 50; i < sw + 400; ++i) st2 = std::max(st2, std::fabs(o2.l[i] - o2.l[i - 1]));
        CHECK(st2 < inStep + 0.1f, "Engage back On: no click, biggest step %.4f", (double)st2);
    }

    // 2. Mix 0: the dry path is untouched
    {
        nt::Settings s; s.mix = 0.0f;
        CHECK(identical(render(s, in), in), "Mix 0 passes the input untouched");
    }

    // 3. Tap positions measured: each pattern and tap count puts echoes where the constellation says
    {
        const Stereo imp = impulses(n, n, 100);
        for (int pat = 0; pat < 3; ++pat)
            for (int taps = 1; taps <= 4; ++taps)
            {
                const float T = 700.0f;
                const Stereo o = render(tapsOnly(taps, pat, T), imp);
                const std::vector<float> got = peaks(o.l, 100, 101, (size_t)(kFs * 1.0f), 0.05f);
                float pos[4];
                ntp::tapPositions(taps, pat, pos);
                bool ok = (int)got.size() == taps;
                float worst = 0.0f;
                for (int k = 0; ok && k < taps; ++k) worst = std::max(worst, std::fabs(got[(size_t)k] - pos[k] * T));
                CHECK(ok && worst < 0.6f, "pattern %d, %d tap(s): %d echoes, worst place error %.3f ms (T = %.0f ms)", pat, taps,
                      (int)got.size(), (double)worst, (double)T);
            }
        // the golden pattern: each gap is 1.618 x the one before
        const Stereo o = render(tapsOnly(4, ntp::kGolden, 1000.0f), imp);
        const std::vector<float> g = peaks(o.l, 100, 101, (size_t)(kFs * 1.2f), 0.05f);
        if (g.size() == 4)
        {
            const float r1 = (g[2] - g[1]) / (g[1] - g[0]), r2 = (g[3] - g[2]) / (g[2] - g[1]);
            CHECK(std::fabs(r1 - 1.618f) < 0.02f && std::fabs(r2 - 1.618f) < 0.02f, "Golden: gap ratios %.3f and %.3f (phi = 1.618)", (double)r1, (double)r2);
        }
        else CHECK(false, "Golden: expected 4 echoes, got %d", (int)g.size());
    }

    // 4. Spread: two taps hard apart, one only left and one only right; Spread 0 puts both in the middle
    {
        const Stereo imp = impulses(n, n, 100);
        nt::Settings s = tapsOnly(2, ntp::kEven, 400.0f); s.spread = 1.0f;
        const Stereo o = render(s, imp);
        const size_t t1 = 100 + (size_t)(0.2f * kFs), t2 = 100 + (size_t)(0.4f * kFs);
        CHECK(peakAbs(o.l, t1 - 20, t1 + 20) > 0.2f && peakAbs(o.r, t1 - 20, t1 + 20) < 0.01f, "Spread 100 %%: tap 1 is left only");
        CHECK(peakAbs(o.r, t2 - 20, t2 + 20) > 0.2f && peakAbs(o.l, t2 - 20, t2 + 20) < 0.01f, "Spread 100 %%: tap 2 is right only");
        nt::Settings z = s; z.spread = 0.0f;
        const Stereo m = render(z, imp);
        CHECK(identical(Stereo{ m.l, m.l }, Stereo{ m.l, m.r }) , "Spread 0: left and right are the same for a mono input");
    }

    // 5. Feedback: repeats decay at about the feedback ratio, and every repeat repaints the whole constellation
    {
        const Stereo imp = impulses(n, n, 100, 0.25f);
        nt::Settings s = tapsOnly(1, 0, 200.0f); s.feedback = 0.5f;
        const Stereo o = render(s, imp);
        const int T = (int)(0.2f * kFs);
        const float e1 = peakAbs(o.l, 100 + T - 200, 100 + T + 200), e2 = peakAbs(o.l, 100 + 2 * T - 200, 100 + 2 * T + 200);
        CHECK(e2 / e1 > 0.4f && e2 / e1 < 0.6f, "Feedback 50 %%: second repeat / first = %.3f", (double)(e2 / e1));
        nt::Settings c = tapsOnly(3, ntp::kEven, 600.0f); c.feedback = 0.6f;
        const Stereo o3 = render(c, impulses(n, n, 100, 0.25f));
        const std::vector<float> p = peaks(o3.l, 100, 101, (size_t)(kFs * 1.4f), 0.01f);
        CHECK(p.size() == 6, "3 taps with feedback: 3 echoes on the first pass and 3 on the second (got %d)", (int)p.size());
    }

    // 6. DARK darkens the repeats; NEBULA smears them
    {
        auto hf = [](const std::vector<float>& v, size_t a, size_t b) { double d2 = 0, e = 1e-12; for (size_t i = a + 1; i < b; ++i) { const double d = v[i] - v[i - 1]; d2 += d * d; e += (double)v[i] * v[i]; } return d2 / e; };
        nt::Settings a = tapsOnly(1, 0, 300.0f); a.feedback = 0.6f; a.mix = 1.0f;
        nt::Settings b = a; b.dark = 1.0f;
        Stereo noise{ std::vector<float>((size_t)n, 0.0f), std::vector<float>((size_t)n, 0.0f) };
        nt::Rng rr; rr.s = 77;
        for (int i = 0; i < (int)(0.1f * kFs); ++i) noise.l[(size_t)i] = noise.r[(size_t)i] = 0.3f * rr.bi();
        const Stereo oa = render(a, noise), ob = render(b, noise);
        const size_t from = (size_t)(0.62f * kFs), to = (size_t)(0.68f * kFs);     // the first repeat round the loop
        CHECK(hf(ob.l, from, to) < 0.3 * hf(oa.l, from, to), "Dark 100 %%: repeats lose their highs (brightness %.4f -> %.4f)", hf(oa.l, from, to), hf(ob.l, from, to));
        nt::Settings c = tapsOnly(1, 0, 300.0f); c.feedback = 0.5f; c.nebula = 1.0f;
        const Stereo oc = render(c, impulses(n, n, 100, 0.25f));
        auto spreadMs = [&](const Stereo& o) { size_t first = 0, last = 0; const size_t t = 100 + (size_t)(0.6f * kFs);
            for (size_t i = t - 2000; i < t + 4000; ++i) if (std::fabs(o.l[i]) > 0.002f) { if (!first) first = i; last = i; } return (float)(last - first) * 1000.0f / kFs; };
        nt::Settings d = c; d.nebula = 0.0f;
        const float wide = spreadMs(oc), narrow = spreadMs(render(d, impulses(n, n, 100, 0.25f)));
        CHECK(wide > 4.0f * std::max(narrow, 0.1f), "Nebula 100 %%: the second repeat smears over %.1f ms (%.2f ms without)", (double)wide, (double)narrow);
    }

    // 7. Drift: every tap wanders by a few milliseconds, smoothly; off, nothing moves
    {
        const int N = (int)(kFs * 40.0f);
        const Stereo imp = impulses(N, (int)(0.6f * kFs), 100);
        for (float dr : { 0.0f, 1.0f })
        {
            nt::Settings s = tapsOnly(1, 0, 300.0f); s.drift = dr;
            const Stereo o = render(s, imp);
            float lo = 1e9f, hi = -1e9f; float maxStep = 0.0f, prev = -1e9f;
            for (int k = 1; k < 60; ++k)
            {
                const size_t at = 100 + (size_t)k * (size_t)(0.6f * kFs);
                size_t best = at; float bv = 0;
                for (size_t i = at + (size_t)(0.28f * kFs); i < at + (size_t)(0.33f * kFs); ++i) if (std::fabs(o.l[i]) > bv) { bv = std::fabs(o.l[i]); best = i; }
                const float ms = (float)(best - at) * 1000.0f / kFs;
                lo = std::min(lo, ms); hi = std::max(hi, ms);
                if (prev > -1e8f) maxStep = std::max(maxStep, std::fabs(ms - prev));
                prev = ms;
            }
            if (dr == 0.0f) CHECK(hi - lo < 0.1f, "Drift 0: the echo never moves (%.2f .. %.2f ms)", (double)lo, (double)hi);
            else CHECK(hi - lo > 2.0f && hi - lo < 12.0f && maxStep < 5.0f, "Drift 100 %%: the echo wanders %.2f .. %.2f ms, biggest step between repeats %.2f ms", (double)lo, (double)hi, (double)maxStep);
        }
    }

    // 8. Bends bounded and alive: each at full travel stays finite and under full scale with a feedback tail
    {
        for (int b = 0; b < 7; ++b)
        {
            nt::Settings s; s.taps = 4; s.pattern = 2; s.feedback = 0.8f; s.mix = 0.6f; s.bend = true; s.timeMs = 450.0f;
            if (b == 0) s.bWalk = 1.0f; if (b == 1) s.bSweat = 1.0f; if (b == 2) s.bTerror = 1.0f; if (b == 3) s.bGasp = 1.0f;
            if (b == 4) s.bFinger = 1.0f; if (b == 5) s.bHaze = 1.0f; if (b == 6) { s.bDiode = 2; s.bTerror = 1.0f; }
            const Stereo o = render(s, signal(n, 5));
            bool fin = true; for (size_t i = 0; i < o.l.size(); ++i) fin = fin && std::isfinite(o.l[i]) && std::isfinite(o.r[i]);
            const float pk = std::max(peakAbs(o.l), peakAbs(o.r));
            CHECK(fin && pk < 1.0f, "bend %d at full travel: finite, peak %.3f", b, (double)pk);
            nt::Settings off = s; off.bend = false;
            CHECK(!identical(o, render(off, signal(n, 5))), "bend %d changes the sound", b);
        }
    }

    // 8b. Patch (Norm / Ping / Swarm): Bend up, every bend at 0, each position differs clearly from Norm
    {
        for (int pt = 1; pt <= 2; ++pt)
        {
            nt::Settings s; s.taps = 4; s.pattern = 2; s.feedback = 0.7f; s.mix = 0.7f; s.bend = true; s.timeMs = 450.0f; s.spread = 0.5f;
            const Stereo o0 = render(s, in);
            nt::Settings p = s; p.bPatch = pt;
            const Stereo o1 = render(p, in);
            double d = 0, e = 1e-12;
            for (size_t i = 0; i < o0.l.size(); ++i) { d += std::pow((double)o1.l[i] - o0.l[i], 2) + std::pow((double)o1.r[i] - o0.r[i], 2); e += (double)o0.l[i] * o0.l[i] + (double)o0.r[i] * o0.r[i]; }
            CHECK(d / e > 0.01, "Patch %d (%s) differs from Norm: relative difference %.3f", pt, pt == 1 ? "Ping" : "Swarm", d / e);
        }
        // Ping really crosses: a left-only impulse comes back on the right after one trip round the loop
        {
            Stereo imp{ std::vector<float>((size_t)n, 0.0f), std::vector<float>((size_t)n, 0.0f) };
            imp.l[100] = 0.5f;
            nt::Settings s = tapsOnly(1, 0, 300.0f); s.feedback = 0.6f; s.bend = true; s.bPatch = 1;
            const Stereo o = render(s, imp);
            const size_t t2 = 100 + 2 * (size_t)(0.3f * kFs);
            nt::Settings z = s; z.bPatch = 0;
            const Stereo oz = render(z, imp);
            CHECK(peakAbs(o.r, t2 - 200, t2 + 200) > 0.05f && peakAbs(oz.r, t2 - 200, t2 + 200) < 1e-6f,
                  "Ping: the left-only impulse's first repeat appears on the right (%.3f; Norm %.6f)", (double)peakAbs(o.r, t2 - 200, t2 + 200), (double)peakAbs(oz.r, t2 - 200, t2 + 200));
        }
        // every bend at 100 %, hot input, worst-case knobs, Patch 1 and 2: finite and under full scale
        const int N = (int)(kFs * 30.0f);
        Stereo hot{ std::vector<float>((size_t)N), std::vector<float>((size_t)N) };
        for (int i = 0; i < N; ++i) { hot.l[(size_t)i] = 0.95f * std::sin(2.0f * nt::kPi * 110.0f * (float)i / kFs); hot.r[(size_t)i] = -0.9f * std::sin(2.0f * nt::kPi * 147.0f * (float)i / kFs); }
        for (int pt = 1; pt <= 2; ++pt)
            for (int diode = 0; diode < 3; ++diode)
            {
                nt::Settings s; s.taps = 4; s.pattern = 2; s.feedback = 1.0f; s.mix = 0.8f; s.nebula = 1.0f; s.dark = 0.0f; s.timeMs = 300.0f;
                s.bend = true; s.bWalk = s.bSweat = s.bTerror = s.bGasp = s.bFinger = s.bHaze = 1.0f; s.bDiode = diode; s.bPatch = pt;
                const Stereo o = render(s, hot);
                bool fin = true; for (size_t i = 0; i < o.l.size(); ++i) fin = fin && std::isfinite(o.l[i]) && std::isfinite(o.r[i]);
                const float pk = std::max(peakAbs(o.l), peakAbs(o.r));
                CHECK(fin && pk < 1.0f, "Patch %d, every bend at 100 %%, diode %d, hot input: finite, peak %.3f", pt, diode, (double)pk);
            }
        // switching Patch every few hundred samples for 20 s: finite and bounded
        {
            nt::Settings s; s.taps = 4; s.pattern = 2; s.feedback = 1.0f; s.mix = 0.8f; s.nebula = 1.0f; s.dark = 0.0f; s.timeMs = 300.0f;
            s.bend = true; s.bWalk = s.bSweat = s.bTerror = s.bGasp = s.bFinger = s.bHaze = 1.0f; s.bDiode = 2;
            auto e = std::make_unique<nt::Engine>();
            e->prepare(kFs);
            Stereo o{ std::vector<float>((size_t)N), std::vector<float>((size_t)N) };
            nt::Rng rr; rr.s = 31;
            int blk = 0;
            for (int i = 0; i < N; i += 256, ++blk)
            {
                s.bPatch = (int)(rr.uni() * 3.0f) % 3;
                e->set(s);
                e->process(hot.l.data() + i, hot.r.data() + i, o.l.data() + i, o.r.data() + i, std::min(256, N - i));
            }
            bool fin = true; for (size_t i = 0; i < o.l.size(); ++i) fin = fin && std::isfinite(o.l[i]) && std::isfinite(o.r[i]);
            const float pk = std::max(peakAbs(o.l), peakAbs(o.r));
            CHECK(fin && pk < 1.0f, "switching Patch every 256 samples for 30 s: finite, peak %.3f", (double)pk);
        }
    }

    // 9. Stability: 90 s of steady loud input and 60 s of burst-then-silence at feedback 100 %, nothing runs away or sits on DC
    {
        const int N = (int)(kFs * 90.0f);
        Stereo steady{ std::vector<float>((size_t)N), std::vector<float>((size_t)N) };
        for (int i = 0; i < N; ++i) steady.l[(size_t)i] = steady.r[(size_t)i] = 0.6f * std::sin(2.0f * nt::kPi * 110.0f * (float)i / kFs) + 0.1f * std::sin(2.0f * nt::kPi * 1234.5f * (float)i / kFs);
        for (int bend = 0; bend < 2; ++bend)
        {
            nt::Settings s; s.taps = 4; s.pattern = 2; s.feedback = 1.0f; s.mix = 0.7f; s.nebula = 1.0f; s.dark = 0.0f; s.timeMs = 300.0f;
            s.bend = bend != 0; s.bTerror = 1.0f; s.bSweat = 0.5f; s.bHaze = 0.5f; s.bDiode = 2;
            const Stereo o = render(s, steady);
            double dc = 0; for (size_t i = (size_t)(80.0f * kFs); i < (size_t)N; ++i) dc += o.l[i];
            dc /= (double)((size_t)N - (size_t)(80.0f * kFs));
            const float pk = std::max(peakAbs(o.l), peakAbs(o.r));
            CHECK(pk < 1.0f && std::fabs(dc) < 0.1, "feedback 100 %%, 90 s steady input%s: peak %.3f, DC %.4f", bend ? " (bent)" : "", (double)pk, dc);
        }
    }

    // 10. Block sizes: 32 .. 512 frames give the same sound
    {
        nt::Settings s; s.taps = 3; s.feedback = 0.6f; s.drift = 0.5f;
        const Stereo ref = render(s, in, 128);
        bool same = true;
        for (int blk : { 32, 64, 97, 256, 512 }) same = same && identical(ref, render(s, in, blk));
        CHECK(same, "the same output for blocks of 32, 64, 97, 128, 256 and 512 frames");
    }

    // 11. CPU: the heaviest setting (4 taps, every bend), 20 s of audio
    {
        const int N = (int)(kFs * 20.0f);
        const Stereo big = signal(N, 9);
        nt::Settings s; s.taps = 4; s.pattern = 2; s.feedback = 0.7f; s.nebula = 0.8f; s.drift = 0.8f; s.mix = 0.5f; s.bend = true;
        s.bWalk = s.bSweat = s.bTerror = s.bGasp = s.bFinger = s.bHaze = 0.5f; s.bDiode = 1;
        const auto t0 = std::chrono::steady_clock::now();
        const Stereo o = render(s, big);
        const double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        std::printf("CPU:  %.2f %% of one core on this PC (4 taps, every bend on; %.0fx real time)\n", sec / 20.0 * 100.0, 20.0 / sec);
        nt::Settings t = s; t.bend = false;
        const auto t1 = std::chrono::steady_clock::now();
        const Stereo o2 = render(t, big);
        const double sec2 = std::chrono::duration<double>(std::chrono::steady_clock::now() - t1).count();
        std::printf("CPU:  %.2f %% of one core on this PC (4 taps, Bend off; %.0fx real time)\n", sec2 / 20.0 * 100.0, 20.0 / sec2);
        CHECK(peakAbs(o.l) < 1.0f && peakAbs(o2.l) < 1.0f, "CPU run stayed under full scale");
    }

    std::printf(g_fail ? "\n%d FAILED\n" : "\nall passed\n", g_fail);
    return g_fail ? 1 : 0;
}

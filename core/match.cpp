#include "match.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <numbers>

#include "fft.hpp"

namespace street {
namespace {

using Image = std::array<Complex, N * N>;

// Fades to zero at the patch's border, so the border itself isn't mistaken for an edge.
std::array<float, N> fading() {
    std::array<float, N> w;
    for (std::size_t i = 0; i < N; ++i)
        w[i] = static_cast<float>(0.5 - 0.5 * std::cos(2 * std::numbers::pi * static_cast<double>(i) / static_cast<double>(N)));
    return w;
}

// Edges as complex numbers (east + i south), with strong edges toned down.
void edges(Patch p, Image& out) {
    static const std::array<float, N> fade = fading();
    for (std::size_t r = 0; r < N; ++r)
        for (std::size_t c = 0; c < N; ++c) {
            const std::size_t at = (r + 1) * CUT + c + 1;
            const float gx = p[at + 1] - p[at - 1], gy = p[at + CUT] - p[at - CUT];
            const float strength = std::sqrt(gx * gx + gy * gy) + 1e-3f;
            out[r * N + c] = Complex(gx, gy) * (fade[r] * fade[c] / std::sqrt(strength));
        }
}

// How far the true top of a peak is from its highest sample, at most half a sample.
float parabola(float left, float mid, float right) {
    const float bend = left - 2 * mid + right;
    return std::abs(bend) < 1e-12f ? 0.0f : std::clamp(0.5f * (left - right) / bend, -0.5f, 0.5f);
}

// waves[f * N + k] turns wave k by a shift of `whole` pixels plus f tenths, counted from -1 pixel.
constexpr int STEPS = 2 * FINE + 1;
using Waves = std::array<Complex, STEPS * N>;

Waves turned(int whole) {
    Waves w;
    for (int f = 0; f < STEPS; ++f)
        for (int k = 0; k < WINDOW; ++k) {
            const int wave = k < WINDOW / 2 ? k : k - WINDOW;
            const double angle = 2 * std::numbers::pi * wave * (whole + static_cast<double>(f - FINE) / FINE) / WINDOW;
            w[static_cast<std::size_t>(f * WINDOW + k)] = {static_cast<float>(std::cos(angle)), static_cast<float>(std::sin(angle))};
        }
    return w;
}

// Read the score between pixels, every 0.1 pixel around the peak, then fit a parabola there.
void refine(const Image& cross, int east, int south, Match& m) {
    const Waves across = turned(east), down = turned(south);
    static_assert(STEPS == 21);
    std::array<Complex, N * STEPS> rows;  // for each row of waves, the score at each fine step east
    for (std::size_t r = 0; r < N; ++r)
        for (std::size_t f = 0; f < STEPS; ++f) {
            Complex sum = 0;
            for (std::size_t c = 0; c < N; ++c) sum += times(cross[r * N + c], across[f * N + c]);
            rows[r * STEPS + f] = sum;
        }
    std::array<float, STEPS * STEPS> score;
    for (std::size_t s = 0; s < STEPS; ++s)
        for (std::size_t f = 0; f < STEPS; ++f) {
            float sum = 0;
            for (std::size_t r = 0; r < N; ++r) sum += times(rows[r * STEPS + f], down[s * N + r]).real();
            score[s * STEPS + f] = sum;
        }
    std::size_t y = 1, x = 1;
    for (std::size_t s = 1; s + 1 < STEPS; ++s)
        for (std::size_t f = 1; f + 1 < STEPS; ++f)
            if (score[s * STEPS + f] > score[y * STEPS + x]) y = s, x = f;
    const std::size_t at = y * STEPS + x;
    const float dx = parabola(score[at - 1], score[at], score[at + 1]);
    const float dy = parabola(score[at - STEPS], score[at], score[at + STEPS]);
    m.east = static_cast<float>(east) + (static_cast<float>(x) - FINE + dx) / FINE;
    m.south = static_cast<float>(south) + (static_cast<float>(y) - FINE + dy) / FINE;
}

}  // namespace

Match match_patch(Patch a, Patch b) {
    Image fa, fb;
    edges(a, fa);
    edges(b, fb);
    fft2(fa, false);
    fft2(fb, false);

    Image& cross = fb;  // which waves the photos share, and how far each one is turned
    for (std::size_t i = 0; i < N * N; ++i) {
        const Complex both = times(fb[i], std::conj(fa[i]));
        const float size = std::sqrt(both.real() * both.real() + both.imag() * both.imag());
        cross[i] = both / std::pow(std::max(size, 1e-6f), 0.6f);  // keep strong waves from drowning the rest
    }
    Image& scores = fa;
    scores = cross;
    fft2(scores, true);
    const auto score = [&](int south, int east) {  // shifts wrap around: -1 is stored at 127
        return scores[static_cast<std::size_t>((south & (WINDOW - 1)) * WINDOW + (east & (WINDOW - 1)))].real();
    };

    float best = -std::numeric_limits<float>::infinity(), second = best;
    int east = 0, south = 0;
    for (int s = -SEARCH; s <= SEARCH; ++s)
        for (int e = -SEARCH; e <= SEARCH; ++e)
            if (score(s, e) > best) best = score(s, e), south = s, east = e;
    for (int s = -SEARCH; s <= SEARCH; ++s)
        for (int e = -SEARCH; e <= SEARCH; ++e)
            if (std::abs(s - south) > NEAR || std::abs(e - east) > NEAR) second = std::max(second, score(s, e));

    Match m{};
    if (!(best > 1e-9f)) return m;  // a blank patch: nothing to compare
    m.ratio = best / std::max(second, 0.01f * best);
    for (int s = 0; s < SIDE; ++s)
        for (int e = 0; e < SIDE; ++e)
            m.score[static_cast<std::size_t>(s * SIDE + e)] =
                std::clamp(score(south + s - SEARCH, east + e - SEARCH) / best, -1.0f, 1.0f);
    refine(cross, east, south, m);
    return m;
}

}  // namespace street

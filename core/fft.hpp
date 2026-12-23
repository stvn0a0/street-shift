// A 128-point Fourier transform, written out in full.
//
// It answers "how much of each wave is in this signal?". Done directly that takes 128 x 128 steps.
// Splitting the signal in halves again and again takes 7 rounds of 64 small steps instead.
#pragma once

#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <numbers>
#include <span>
#include <utility>

namespace street {

inline constexpr std::size_t N = 128;
inline constexpr std::size_t ROUNDS = 7;  // 2^7 = 128
using Complex = std::complex<float>;

// Plain complex product. The standard one also checks for infinities, which never occur here.
inline Complex times(Complex a, Complex b) {
    return {a.real() * b.real() - a.imag() * b.imag(), a.real() * b.imag() + a.imag() * b.real()};
}

struct Tables {
    std::array<Complex, N / 2> wave;     // one turn backward around the circle, in 128 steps, first half
    std::array<std::size_t, N> flipped;  // each index with its 7 bits read backward

    Tables() {
        for (std::size_t k = 0; k < N / 2; ++k) {
            const double angle = -2 * std::numbers::pi * static_cast<double>(k) / static_cast<double>(N);
            wave[k] = {static_cast<float>(std::cos(angle)), static_cast<float>(std::sin(angle))};
        }
        for (std::size_t i = 0; i < N; ++i) {
            std::size_t r = 0;
            for (std::size_t bit = 0; bit < ROUNDS; ++bit) r |= ((i >> bit) & 1) << (ROUNDS - 1 - bit);
            flipped[i] = r;
        }
    }
};

inline const Tables tables;

// In place. The inverse divides by 128, so going there and back returns the input.
inline void fft(std::span<Complex, N> v, bool inverse) {
    for (std::size_t i = 0; i < N; ++i)
        if (i < tables.flipped[i]) std::swap(v[i], v[tables.flipped[i]]);
    for (std::size_t half = 1; half < N; half *= 2) {
        const std::size_t stride = N / (2 * half);
        for (std::size_t start = 0; start < N; start += 2 * half)
            for (std::size_t k = 0; k < half; ++k) {
                const Complex w = tables.wave[k * stride];
                const Complex low = v[start + k];
                const Complex high = times(v[start + k + half], inverse ? std::conj(w) : w);
                v[start + k] = low + high;
                v[start + k + half] = low - high;
            }
    }
    if (inverse)
        for (Complex& x : v) x /= static_cast<float>(N);
}

// Every row, then every column.
inline void fft2(std::span<Complex, N * N> image, bool inverse) {
    for (std::size_t r = 0; r < N; ++r) fft(std::span<Complex, N>(image.data() + r * N, N), inverse);
    std::array<Complex, N> column;
    for (std::size_t c = 0; c < N; ++c) {
        for (std::size_t r = 0; r < N; ++r) column[r] = image[r * N + c];
        fft(column, inverse);
        for (std::size_t r = 0; r < N; ++r) image[r * N + c] = column[r];
    }
}

}  // namespace street

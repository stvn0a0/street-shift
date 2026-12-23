// The only functions Python and the browser may call.
#include <algorithm>

#include "fft.hpp"
#include "match.hpp"

#ifdef __wasm__
#define STREET_API extern "C" __attribute__((visibility("default")))
#elif defined(_WIN32)
#define STREET_API extern "C" __declspec(dllexport)
#else
#define STREET_API extern "C" __attribute__((visibility("default")))
#endif

STREET_API void street_fft2(street::Complex* image, int inverse) {
    street::fft2(std::span<street::Complex, street::N * street::N>(image, street::N * street::N), inverse != 0);
}

// Match n patches of two photos of the same size. (xs[i], ys[i]) is the top left corner of a 130 x 130 cut.
// The caller must keep every cut inside the photos.
STREET_API void street_match(const float* a, const float* b, int width, const int* xs, const int* ys, int n, street::Match* out) {
    std::array<float, street::CUT * street::CUT> pa, pb;
    for (int i = 0; i < n; ++i) {
        for (std::size_t r = 0; r < street::CUT; ++r) {
            const std::size_t from = (static_cast<std::size_t>(ys[i]) + r) * static_cast<std::size_t>(width) + static_cast<std::size_t>(xs[i]);
            std::copy_n(a + from, street::CUT, pa.begin() + static_cast<std::ptrdiff_t>(r * street::CUT));
            std::copy_n(b + from, street::CUT, pb.begin() + static_cast<std::ptrdiff_t>(r * street::CUT));
        }
        out[i] = street::match_patch(pa, pb);
    }
}
static_assert(sizeof(street::Match) == (3 + 41 * 41) * sizeof(float));

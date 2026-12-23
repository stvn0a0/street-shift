// The only functions Python and the browser may call.
#include "fft.hpp"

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

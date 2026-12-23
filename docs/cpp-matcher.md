# The C++ matcher

**It gives the same answers as the Python version.** All 11,552 patches of two real areas agree within 0.05 pixel. The largest gap is 0.0012 pixel, under a millimeter on the ground. The line was 99.9%. Ventura is included because the sun is on opposite sides in its two photos, which makes matching hard.

| Version, 5,776 patches | Time |
|---|---|
| PyTorch on the graphics card | 0.10 s |
| C++, 8 threads | 1.59 s |
| C++, 1 thread | 7.25 s |

One run each, on a shared PC. The graphics card is far faster, so C++ isn't here for speed. It's here because the same code runs in a visitor's browser, with no Python and no graphics card.

- `core/fft.hpp` is our own Fourier transform, checked against NumPy.
- `core/match.cpp` follows `streetshift/match.py` step by step.
- `core/build.py` builds both versions with one compiler that lives in the project's `.venv`.
- Run the comparison: `python -m eval.agree`. Last output: `docs/results/cpp-agree.txt`.

## In a browser

The same C++ becomes a 20 KB WebAssembly file (`web/match.mjs` loads it). On 50 real patches in Edge, shifts matched the PC version within 0.00001 pixel (`python -m eval.browser_check`, output in `docs/results/browser-check.txt`). It needs no permissions and its memory doesn't grow over 1,000 matches. Not checked yet: a real phone, and how long one match takes there. That belongs to the page (milestone 6). `web/check.html` is a bare test page.

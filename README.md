# How far did your street move?

Part of the Palos Verdes coast near Los Angeles is sliding toward the sea. This project measures how far from two free aerial photos taken two years apart. Every answer has an error bar, and where the photos aren't good enough, the answer is "cannot tell".

**[Try it: shift.stvn0a0.dev](https://shift.stvn0a0.dev)** matches real photo patches live in your browser and shows the whole slide on a map. The [case study](https://stvn0a0.dev/work/street-shift/) is a short read with pictures.

- **Main result:** 15 hidden GPS markers had moved over 1 m. The tool answered 13, all inside its error bar, with a middle error of 0.31 m, north-south only. It was a small test, with [limits](#the-tests).
- **The hard part** is knowing when a match is wrong, because a bad match still gives a number. The tool also measures ground that isn't sliding, in the same two photos, and uses the mistakes it sees there.
- **Built for this project:** the matcher (in Python, and again in C++20 with its own Fourier transform), the error bars, the scoring and the page.
- **Off the shelf:** PyTorch, scikit-learn, NumPy, SciPy and rasterio, and a pretrained RAFT network used only for comparison. The photos, survey and movement map come from public agencies.
- **Quickest check:** press "Next patch" in the demo. To check the code, see [Run it](#run-it).

## The tests

**On the landslide,** against the city's GPS survey markers. Half of the usable markers were locked away until the method was frozen, then scored once.

| Hidden markers that had moved over 1 m | 15 |
|---|---|
| Got a north-south answer | 13 |
| Inside the error bar | 13 of 13 |
| Middle error | 0.31 m |
| Guess "it all moved 4.1 m south", with the same bars | 8 of 13, middle error 0.59 m |
| Guess "nothing moved", with the same bars | 0 of 13 |

**On the 2019 Ridgecrest earthquake,** where nothing nearby stayed still, so one side of the fault is compared with the other. The answers were saved before a US Geological Survey (USGS) movement map was downloaded.

| | North-south | East-west |
|---|---|---|
| Inside the error bar | 38 of 38 | 36 of 36 |
| Middle difference from the USGS map | 0.11 m | 0.38 m |
| Guess "nothing moved", with the same bars | 1 of 38 | 13 of 36 |

These 74 answers come from 40 of the 54 places checked along the fault.

**What this doesn't show**

- The hidden markers weren't secret from the start: the research before this project had read the whole survey. Between locking them away and the test, only the other half was used.
- Thirteen markers are few, and they sit close together. A tool that is right only 80% of the time would do as well about once in 18 tries.
- The landslide result covers north-south movement only. East-west is much harder there, and the claim was narrowed before the hidden markers were opened.
- The USGS map also comes from matching photos, so that result is agreement, not proof.
- The error bars missed their own goal three times: twice too narrow, then slightly too wide.

This is not a safety or engineering tool. For official information, see the [City of Rancho Palos Verdes](https://www.rpvca.gov/1426/Landslide-Surveys-and-Mapping).

## How it works

1. **Match:** take the same 77 m patch from both photos, turn it into edges, and score every shift of up to 12 m with a Fourier transform.
2. **Correct:** the photos themselves are placed slightly wrong. Ground outside the slide shows by how much.
3. **Judge:** nine warning signs, such as a close second-best match, set the width of the error bar. How far off the tool is on still ground nearby widens it further.
4. **Answer or refuse:** if the bar would be wider than 1.5 m each way, or the best shift is over 9.6 m, it says "cannot tell". That's about a quarter of the slide.

The matcher is written twice, in Python and in C++20 with its own Fourier transform. The C++ one runs in the browser as 20 KB of WebAssembly. On 11,552 real patches the two agree within 0.0012 pixel.

**Did machine learning help?** Less than hoped. A model had to beat the best simple rule by 20% to be worth its complexity. Boosted trees managed 9.4% on four unseen areas. A small PyTorch network managed 17.2% on two others, and its two other training runs 12.2% and 13.0%. So the tool uses a small regression on the nine warning signs.

## The write-ups

| | Result |
|---|---|
| [Gate A](docs/gate-a.md): does a trained model help? | missed, twice |
| [Gate B](docs/gate-b.md) and [B2](docs/gate-b2.md): do the error bars keep their promise? | missed three times |
| [Gate C](docs/gate-c.md): the real slide | passed, in a small test |
| [Gate D](docs/gate-d.md): the earthquake | no pass line; all 74 answers that could be compared were inside their bars |

[docs/notes](docs/notes) explains the ideas from the basics in 14 short lessons. Raw outputs are in [docs/results](docs/results).

## Where things are

| | |
|---|---|
| `core/` | the matcher and the Fourier transform in C++20 |
| `streetshift/` | photos, matching, warning signs, error bars, the earthquake |
| `eval/` | the scripts that scored each test, and the page builder |
| `web/` | the page, plain HTML and TypeScript with no libraries |
| `tests/` | 269 Python tests and 8 for the page |

## Run it

You need Python 3.14 or newer, and Node (26 works, 18 is too old), which the tests use to run the browser version. No graphics card is needed. The C++ compiler comes with the `dev` install, and the first test run compiles the matcher.

```
git clone https://github.com/stvn0a0/street-shift.git
cd street-shift
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"        # on Mac or Linux: .venv/bin/python
.venv/Scripts/python -m pytest -q tests/test_slide.py  # small example: moves part of a made-up picture by 4 m and measures it back; ends with "14 passed"
.venv/Scripts/python -m pytest -q                      # everything: "269 passed"
node --test tests/*.test.ts                            # the page: "pass 8"
.venv/Scripts/python -m streetshift.get "Topanga"      # photos of one test hill, 171 MB on disk
```

On Windows, use PowerShell or Git Bash. The install takes 1.6 GB there. On Linux, pip picks PyTorch's graphics-card build, a 3.4 GB download. To avoid that, first run `.venv/bin/python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`. It hasn't been tried on a Mac. The full suite took 20 minutes on a busy desktop PC without its graphics card. The slowest test trains a small network, so a long pause is normal.

The tests use made-up ground, so they need no downloads. The photos, the city's survey and the USGS files aren't in this repository. The hills can be downloaded with the command above. There is no script for the slide's own inputs, so the page and gate C can't be rebuilt from a fresh copy; `docs/gate-c.md` lists the files used.

**About the history:** planning notes were taken out of every commit before publishing, so commit ids are different from the ones written in two saved results. `640a39a` in `gate-c-sealed.txt` is the tag `gate-c-frozen`, and `e050aa4` in `gate-d-score.txt` is the tag `gate-d-frozen`. The code at both tags is what was scored; only wording in comments and in one helper page's messages changed.

## Credit

- Photos: National Agriculture Imagery Program (NAIP). US Department of Agriculture, Farm Production and Conservation Business Center, Geospatial Enterprise Operations.
- Survey and slide boundary: [City of Rancho Palos Verdes](https://www.rpvca.gov/1426/Landslide-Surveys-and-Mapping).
- Earthquake: USGS [movement map](https://doi.org/10.5066/P9QRZ6NR) (Barnhart, Gold and Hollingsworth), and [fault map and field slips](https://doi.org/10.5066/P986ILE2) (DuRoss, Gold, Scharer and Dawson).
- Measuring this slide from above isn't new, and neither is training a matcher for ground motion. The [page](https://shift.stvn0a0.dev) lists the earlier work.

## License

The code is released under the [MIT License](LICENSE). The photos, survey and map data come from the agencies above and are not covered by it.

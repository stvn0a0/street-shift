# How far did your street move?

Part of the Palos Verdes coast near Los Angeles is sliding toward the sea. This project measures how far from two free aerial photos taken two years apart. Every answer has an error bar, and where the photos aren't good enough, the answer is "cannot tell".

**[Try it: shift.stvn0a0.dev](https://shift.stvn0a0.dev)** matches real photo patches live in your browser and shows the whole slide on a map.

## The tests

**On the landslide,** against the city's GPS survey markers. Half of the usable markers were locked away until the method was frozen, then scored once.

| Hidden markers that had moved over 1 m | 15 |
|---|---|
| Got a north-south answer | 13 |
| Inside the error bar | 13 of 13 |
| Middle error | 0.31 m |
| Guess "nothing moved", with the same bars | 0 of 13 |

**On the 2019 Ridgecrest earthquake,** where nothing nearby stayed still, so one side of the fault is compared with the other. The answers were saved before a US Geological Survey (USGS) movement map was downloaded.

| | North-south | East-west |
|---|---|---|
| Inside the error bar | 38 of 38 | 36 of 36 |
| Middle difference from the USGS map | 0.11 m | 0.38 m |

**What this doesn't show**

- Thirteen markers are few, and they sit close together. A tool that is right only 80% of the time would do as well about once in 18 tries.
- The landslide result covers north-south movement only. East-west is much harder there, and the claim was narrowed before the hidden markers were opened.
- The USGS map also comes from matching photos, so that result is agreement, not proof.
- The error bars missed their own goal three times: twice too narrow, then slightly too wide.

This is not a safety or engineering tool. For official information, see the [City of Rancho Palos Verdes](https://www.rpvca.gov/1426/Landslide-Surveys-and-Mapping).

## How it works

1. **Match:** take the same 77 m patch from both photos, turn it into edges, and score every shift of up to 12 m with a Fourier transform.
2. **Correct:** the photos themselves are placed slightly wrong. Ground outside the slide shows by how much.
3. **Judge:** nine warning signs, such as a close second-best match, set the width of the error bar. How far off the tool is on still ground nearby widens it further.
4. **Answer or refuse:** if the bar would be wider than 1.5 m each way, it says "cannot tell".

The matcher is written twice, in Python and in C++20 with its own Fourier transform. The C++ one runs in the browser as 20 KB of WebAssembly. On 11,552 real patches the two agree within 0.0012 pixel.

**Did machine learning help?** Less than hoped. A model had to beat the best simple rule by 20% to be worth its complexity. Boosted trees managed 9.4%, and a small PyTorch network 17.2%. The tool uses the simple rule.

## The write-ups

| | Result |
|---|---|
| [Gate A](docs/gate-a.md): does a trained model help? | missed, twice |
| [Gate B](docs/gate-b.md) and [B2](docs/gate-b2.md): do the error bars keep their promise? | missed three times |
| [Gate C](docs/gate-c.md): the real slide | passed, in a small test |
| [Gate D](docs/gate-d.md): the earthquake | no pass line; all 74 answers inside their bars |

[docs/notes](docs/notes) explains the ideas from the basics in 14 short lessons. Raw outputs are in [docs/results](docs/results).

## Where things are

| | |
|---|---|
| `core/` | the matcher and the Fourier transform in C++20 |
| `streetshift/` | photos, matching, warning signs, error bars, the earthquake |
| `eval/` | the scripts that scored each test, and the page builder |
| `web/` | the page, plain HTML and TypeScript with no libraries |
| `tests/` | 259 Python tests and 6 for the page's sentences |

## Run it

Python 3.14 or newer. The C++ compiler comes with the `dev` install.

```
python -m venv .venv
.venv/Scripts/python -m pip install -e .[dev]     # on Mac or Linux: .venv/bin/python
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m streetshift.get "Topanga"  # photos of one test hill
```

The tests use made-up ground, so they need no downloads. The photos, the city's survey and the USGS files aren't in this repository. The hills can be downloaded with the command above. There is no script for the slide's own inputs, so the page and gate C can't be rebuilt from a fresh copy; `docs/gate-c.md` lists the files used.

**About the history:** planning notes were taken out of every commit before publishing, so commit ids are different from the ones written in two saved results. `640a39a` in `gate-c-sealed.txt` is the tag `gate-c-frozen`, and `e050aa4` in `gate-d-score.txt` is the tag `gate-d-frozen`. The code at both tags is what was scored; only wording in comments changed.

## Credit

- Photos: National Agriculture Imagery Program (NAIP). US Department of Agriculture, Farm Production and Conservation Business Center, Geospatial Enterprise Operations.
- Survey and slide boundary: [City of Rancho Palos Verdes](https://www.rpvca.gov/1426/Landslide-Surveys-and-Mapping).
- Earthquake: USGS [movement map](https://doi.org/10.5066/P9QRZ6NR) (Barnhart, Gold and Hollingsworth), and [fault map and field slips](https://doi.org/10.5066/P986ILE2) (DuRoss, Gold, Scharer and Dawson).
- Measuring this slide from above isn't new, and neither is training a matcher for ground motion. The [page](https://shift.stvn0a0.dev) lists the earlier work.

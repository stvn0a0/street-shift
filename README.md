# Street Shift

Can two free aerial photos tell you how far a sliding hillside moved, and when should you not believe them? This project matches public USDA photos of the Portuguese Bend landslide near Los Angeles, and tests whether a small trained model knows better than simple rules when a match can be trusted.

**Result so far:** on the real slide, between May 2022 and May 2024, the tool gave a north-south answer at 13 of 15 sealed survey markers that had moved over 1 m. All 13 were inside their error bars, with a middle error of 0.31 m. That's a small test, not proof. It says "cannot tell" for about a quarter of the slide, and east-west movement is much harder. See [gate C](docs/gate-c.md), and the misses along the way: [gate A](docs/gate-a.md), [gate B](docs/gate-b.md) and [gate B2](docs/gate-b2.md).

Work in progress. This is not a safety or engineering tool. For official information, see the [City of Rancho Palos Verdes](https://www.rpvca.gov/1426/Landslide-Surveys-and-Mapping).

## The page

`python -m eval.make_page` builds it into `site/`, plus `build/preview.html`, one file that opens without a server. `node eval/page_check.mjs` uses the built page in Edge like a visitor would. It is online at https://shift.stvn0a0.dev, and `npx wrangler deploy` publishes `site/`.

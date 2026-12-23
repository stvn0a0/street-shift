# Gate A: the real test

Frozen before any test photo was downloaded:
- Decides: the boosted trees, trained on the six training areas. Fingerprint of their answers on Laguna Beach: 47b22386c1028684.
- Reported beside them, without a vote: three network runs. SHA-256 of their weights:
  - *seed0.pt: c9429dc14b112d95d95fe8ddd3a92bbc2a552bb7fd274f3f45ac93a6a01345b5
  - *seed1.pt: 9c09c7e00ea46a889e198ad0d6251c398c98561823901fb7f4621474c6db638f
  - *seed2.pt: 5248cb5ad0211997832818e9d8a8aa36b14ad03e1e6bb6128c55d10fb5c70443
- Command, run once: `python -m eval.run_gate_a "Malibu hills" "La Canada foothills" "San Clemente" "Pacifica"`
- Pass: trees at least 20% better than the best simple rule on all four areas together, with the 95% interval above zero.

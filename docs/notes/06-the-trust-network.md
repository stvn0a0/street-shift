# 6. The trust network

**The idea.** It sees what you'd want to see: the first patch, the second patch moved back into place, and the map of scores. It answers one question: how large is the error likely to be, sideways and north-south?

**How it learns without being told "good" or "bad".** It states a size for the error, and the loss asks: how surprising was the real error, given that size?
- Say "10 cm" and be 5 m off: very surprising, big penalty.
- Say "10 m" every time: never surprised, but every answer pays for being vague.

The cheapest strategy is to be honest.

**Why a heavy-tailed curve.** Most errors are about 30 cm, and a few are 10 m. A bell curve calls 10 m impossible, so a few bad matches would dominate training. A Student-t curve expects the odd disaster.

**Mirror, but never turn.** Training patches get mirrored for variety. Turning them by 90 degrees would swap sideways with north-south, and sideways errors are much larger, so the network would learn something false.

**Remember**
- Loss = log(size) + a penalty for surprise.
- Augment only in ways that keep the answer true.

**Try it.** Set `TAIL` to 100 in `net.py`, which is nearly a bell curve. What happens to the training loss?

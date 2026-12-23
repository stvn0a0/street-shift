# 5. The simple rules come first

**The idea.** A network is only worth having if it beats something simple. So five simple rules are built first, and tuned on the same training areas.

- **Fixed:** the same error bar for everyone. The floor.
- **Peak, backward, neighbors:** one warning sign each.
- **Logistic regression:** weighs all three signs. This is the real rival.

**How they're compared.** Each method ranks all matches by trust. Keep its favorite 60% and look at how bad the errors among them still get (the 90th percentile). Lower is better. This needs no agreement on units, only on order.

**Remember**
- A strong baseline is what makes a result believable.
- The network gets the same three signs, so a win must come from looking at the photos.

**Try it.** Add a rule that averages the ranks of "peak" and "neighbors". Does it beat logistic on Laguna Beach?

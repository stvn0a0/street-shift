# 11. Testing a tool where you already know the answer

**The idea.** You don't know how far the slide moved. You do know that the ground around it didn't. So measure that ground first. Anything the tool sees there is its own mistake, and it shows how wide the bars should be in these two photos. It's like checking a bathroom scale with a weight you already know.

**What happened.** On 12 new hills, 96% of the answers were right. Our line was 85 to 95%, so it missed by being too careful.

**Why have a top line at all?** Bars a kilometer wide are always right and never useful. "Right often enough" only means something next to "how wide" and "how many answers".

**The surprise.** We also ran the first version's repaired bars, the ones that had failed twice. On these hills they would have passed. The bars hadn't changed. The hills were easier. Without that comparison, we might have given the new idea credit it didn't earn.

**Where it can't help.** In La Canada the two photos disagree in a curve across the middle. The ground on the other sides doesn't show it. Checking nearby only finds problems that are also nearby.

**Remember**
- Look for places where you know the answer, and test there first.
- Always run the old method on the new test.
- A test on easy cases flatters everyone.
- Write the line down first, and call a miss a miss, even a good-looking one.

**Try it.** In `streetshift/nearby.py`, change `MIDDLE_M` from 750 to 500 and run `python -m eval.gate_b2 old`. A smaller square has more ground close by. Do Malibu and La Canada get better? Change it back afterwards.

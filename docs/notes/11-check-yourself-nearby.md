# 11. Testing a tool where you already know the answer

**The idea.** You don't know how far the slide moved. You do know that the ground around it didn't. So measure that ground first. Anything the tool sees there is its own mistake, and it shows how wide the bars should be in these two photos. It's like checking a bathroom scale with a weight you already know.

**What happened.** On 12 new hills, 96% of the answers were right, with 54% of patches answered. Our line was 85 to 95%, so it missed by being too careful.

**Why have a top line at all?** Bars a kilometer wide are always right and never useful. "Right often enough" only means something next to "how wide" and "how many answers".

**The surprise.** We also ran the first version's repaired bars, which had failed on two other hills. On these hills they would have passed. The bars hadn't changed. The hills were easier. Without that comparison, we might have given the new idea credit it didn't earn.

**Where it can't help.** In La Canada one of the photos seems to be made of strips that don't quite line up. The square sits on one strip and the ground beside it on others. Checking nearby only finds problems that the ground nearby shares.

**Remember**
- Ground on one side isn't enough. A ruler held at one end wobbles at the other.
- If the "still" ground is moving too, you can't tell from the photos.
- Look for places where you know the answer, and test there first.
- Always run the old method on the new test.
- A test on easy cases flatters everyone.
- Write the line down first, and call a miss a miss, even a good-looking one.

**Try it.** Open `eval/looks/which_sides.py` and add a line at the end: `score("west, bunched in 700 places", lambda t, n, w, e: nearest(t, w, 700))`. Guess the share that is right first, then run `python -m eval.looks.which_sides`. What does the stretch say?

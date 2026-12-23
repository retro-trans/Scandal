"""Autoplay every scene with random choices: tour.py FRAMES SEED [SCENES] -> work/source/tour_<seed>.txt, one screenshot per scene.
Every scene starts from the same saved game (en_ready, waiting at a choice). Never chain jumps: a forced jump while a flash effect runs freezes the
game, also the original one. "stopped" in the log needs a look at the screenshot work/ui/shots/t_tour_XXX.png."""
import sys, time
from kit import *
from emu import load_state
frames, seed = int(sys.argv[1]), int(sys.argv[2]); only = [int(x, 16) for x in sys.argv[3:]] or range(1, 14); d = Dbg(30)
sys.stdout = open(f'work/source/tour_{seed}.txt', 'a', encoding='utf-8')
for s in only:
    t = time.time(); print(f'=== SCN{s:03X}'); load_state(d, 'en_ready'); jump(d, s); d.press('circle', 2, 2); play(d, frames, seed * 100 + s, 0); d.shot(f't_tour_{s:03X}'); print(f'=== {time.time() - t:.0f}s', flush=True)

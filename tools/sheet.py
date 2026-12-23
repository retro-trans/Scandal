"""Contact sheet: sheet.py out.png cols cellw cellh files..."""
import sys
from PIL import Image, ImageDraw
out, W, tw, th = sys.argv[1], *map(int, sys.argv[2:5]); fs = sys.argv[5:]
sh = Image.new('RGB', (tw * W, (th + 12) * ((len(fs) + W - 1) // W)), (70, 0, 70)); d = ImageDraw.Draw(sh)
for k, f in enumerate(fs):
    i = Image.open(f).convert('RGBA'); i.thumbnail((tw - 4, th - 4)); x, y = k % W * tw, k // W * (th + 12)
    sh.paste(i, (x, y + 12), i); d.text((x, y), f.replace('\\', '/').split('/')[-1], fill='white')
sh.save(out)

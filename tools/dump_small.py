"""Extract every disc file under a size limit (skips audio/video streams)."""
import os, sys
from isofs import Iso
iso = Iso(sys.argv[1]); out = sys.argv[2]; lim = int(sys.argv[3])
n = 0
for f, (l, s) in iso.files.items():
    if s <= lim:
        p = os.path.join(out, f); os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
        open(p, 'wb').write(iso.read(f)); n += 1
print(n, 'files')

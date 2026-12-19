import sys, glob, numpy as np
from PIL import Image
d = sys.argv[1]
files = sorted(glob.glob(d + '/all/f_*.png'))
def ink_of(f):
    a = np.asarray(Image.open(f).convert('RGB')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g - r > 25) & (g - b > 45) & (g < 200)
totals = [int(ink_of(f).sum()) for f in files]
start = next(i for i, t in enumerate(totals) if t < 2000)
print('totals head', totals[:20], 'start', start)
first = None
for k, f in enumerate(files[start:], start):
    ink = ink_of(f)
    if first is None:
        first = np.full(ink.shape, -1, int)
    first[ink & (first < 0)] = k
np.save(d + '/first.npy', first)
np.save(d + '/start.npy', np.array([start]))
print('end ink', int((first >= 0).sum()))

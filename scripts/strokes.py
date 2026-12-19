"""Rebuild the writer's strokes from when each ink pixel first appears in the video."""
import sys, glob, json, numpy as np
from PIL import Image
from skimage.morphology import skeletonize, remove_small_objects, binary_closing, disk
from scipy import ndimage as ndi

d = sys.argv[1]
files = sorted(glob.glob(d + '/all/f_*.png'))
start = int(np.load(d + '/start.npy')[0])

def ink_of(f):
    a = np.asarray(Image.open(f).convert('RGB')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g - r > 12) & (g - b > 28) & (g < 225)

first = None
for k, f in enumerate(files[start:], start):
    ink = ink_of(f)
    if first is None:
        first = np.full(ink.shape, -1, int)
        background = ink.copy()  # already there when writing starts: the reference panel
    first[ink & (first < 0) & ~background] = k
mask = first > start
mask = binary_closing(mask, disk(1))
mask = remove_small_objects(mask, 12)
# Fill times for closed-in pixels from their neighbours.
t = first.astype(float)
t[~(first > start)] = np.nan
idx = ndi.distance_transform_edt(np.isnan(t), return_distances=False, return_indices=True)
t = t[tuple(idx)]
radius = ndi.distance_transform_edt(mask)
skel = skeletonize(mask)
ys, xs = np.nonzero(skel)
# Each skeleton pixel's time: the median first-seen time round it.
pts = []
for y, x in zip(ys, xs):
    r = max(2, int(radius[y, x]))
    win = t[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]
    m = mask[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]
    pts.append((float(np.median(win[m])), float(x), float(y), float(radius[y, x])))
pts.sort()
# Chain them into strokes: in time order, each next point the nearest of those at about the same
# time; a new stroke after a jump or a pause.
strokes, cur = [], []
remaining = pts[:]
while remaining:
    if not cur:
        cur = [remaining.pop(0)]
        continue
    last = cur[-1]
    # Candidates within a frame and a half of the last point's time.
    best, bi = None, -1
    for i, p in enumerate(remaining[:400]):
        if p[0] > last[0] + 1.5:
            break
        dist = np.hypot(p[1] - last[1], p[2] - last[2])
        if best is None or dist < best:
            best, bi = dist, i
    if best is not None and best <= 6:
        cur.append(remaining.pop(bi))
    else:
        nxt = remaining[0]
        dist = np.hypot(nxt[1] - last[1], nxt[2] - last[2])
        if dist <= 6 and nxt[0] - last[0] <= 4:
            cur.append(remaining.pop(0))
        else:
            strokes.append(cur)
            cur = []
if cur:
    strokes.append(cur)
strokes = [s for s in strokes if len(s) >= 6]
print('strokes', len(strokes), 'points', sum(len(s) for s in strokes), 'max radius', float(radius.max()))
json.dump({'start': start, 'fps': 30, 'width': int(mask.shape[1]), 'height': int(mask.shape[0]),
           'strokes': [[[round(x, 2), round(y, 2), round(r, 2), round(tt, 2)] for tt, x, y, r in s] for s in strokes]},
          open(d + '/strokes.json', 'w'))
# A picture of the strokes found, each its own colour, numbered by order.
img = np.full(mask.shape + (3,), 255, np.uint8)
img[mask] = [215, 230, 205]
rng = np.random.default_rng(3)
for s in strokes:
    c = rng.integers(0, 200, 3)
    for tt, x, y, r in s:
        img[int(y), int(x)] = c
Image.fromarray(img).resize((mask.shape[1] * 2, mask.shape[0] * 2), Image.NEAREST).save(d + '/strokes.png')

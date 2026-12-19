"""Strokes the tracker missed: ink in the target that the replay leaves uncovered, as strokes along
their centre lines, timed and directed by when the ink appeared in the video."""
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize

S = sys.argv[1]; M = S + '/match'; D = S + '/xpost'; name = sys.argv[2]
t = np.asarray(Image.open(M + '/target_mask.png')) > 0
r = np.asarray(Image.open(f'{M}/render_{name}.png').convert('RGB')).astype(int)
o = (r[..., 1] - r[..., 0] > 12) & (r[..., 1] - r[..., 2] > 28) & (r[..., 1] < 225)
left = ndi.binary_opening(t & ~ndi.binary_dilation(o, iterations=2), iterations=2)
dist = ndi.distance_transform_edt(t)
tg = json.load(open(M + '/target.json')); k, ox = tg['scale'], tg['ox']
first = np.load(D + '/first.npy').astype(float)          # 540-wide frames
start = int(np.load(D + '/start.npy')[0])
f2c = (1080 / first.shape[1]) * k
def when(x, y):
    fx, fy = int((x - ox) / f2c), int(y / f2c)
    win = first[max(0, fy - 3):fy + 4, max(0, fx - 3):fx + 4]
    v = win[win > start]
    return (float(np.median(v)) - start) * 1000 / 30 if v.size else None
data = json.load(open(M + '/strokes2k.json'))
lab, n = ndi.label(left)
added = 0
for i in range(1, n + 1):
    comp = lab == i
    if comp.sum() < 600:
        continue
    sk = skeletonize(comp & t)
    ys, xs = np.nonzero(sk)
    if len(xs) < 8:
        continue
    # The skeleton's longest path: from any point to the farthest, then to the farthest from that.
    pts = set(zip(ys.tolist(), xs.tolist()))
    def far(a):
        seen = {a: None}; q = [a]
        while q:
            nq = []
            for p in q:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        nb = (p[0] + dy, p[1] + dx)
                        if nb in pts and nb not in seen:
                            seen[nb] = p; nq.append(nb)
            if not nq: return p, seen
            q = nq
        return a, seen
    a, _ = far(next(iter(pts)))
    b, prev = far(a)
    path = [b]
    while prev[path[-1]] is not None:
        path.append(prev[path[-1]])
    path = path[::4]
    if len(path) < 3:
        continue
    times = [when(x, y) for y, x in path]
    known = [tt for tt in times if tt is not None]
    if not known:
        continue
    # Point the stroke the way its ink appeared.
    if times[0] is not None and times[-1] is not None and times[0] > times[-1]:
        path, times = path[::-1], times[::-1]
    t0, t1 = min(known), max(known) + 33
    stroke = [[float(x), float(y), 2 * float(dist[y, x]), t0 + (t1 - t0) * j / (len(path) - 1)] for j, (y, x) in enumerate(path)]
    data['strokes'].append(stroke); added += 1
# Keep the strokes in the order they were written.
data['strokes'].sort(key=lambda s: s[0][3])
json.dump(data, open(M + '/strokes2k.json', 'w'))
print('added', added, 'strokes now', len(data['strokes']))

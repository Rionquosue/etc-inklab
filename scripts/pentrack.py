"""The pen's path: in each frame, the centre of the ink that newly appeared; a pause or a jump lifts it."""
import sys, glob, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi

d = sys.argv[1]
files = sorted(glob.glob(d + '/all/f_*.png'))
start = int(np.load(d + '/start.npy')[0])

def ink_of(f):
    a = np.asarray(Image.open(f).convert('RGB')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g - r > 12) & (g - b > 28) & (g < 225)

seen = None
final = None
samples = []  # (frame, x, y, list of new pixel coords)
for k, f in enumerate(files[start:], start):
    ink = ink_of(f)
    if seen is None:
        seen = ink.copy()
        final = np.zeros_like(ink)
        continue
    new = ink & ~seen
    seen |= ink
    final |= new
    lab, n = ndi.label(new)
    if n == 0:
        samples.append((k, None))
        continue
    sizes = ndi.sum(new, lab, range(1, n + 1))
    blobs = [(int(sizes[i]), np.argwhere(lab == i + 1)) for i in range(n) if sizes[i] >= 6]
    samples.append((k, blobs))

radius = ndi.distance_transform_edt(ndi.binary_closing(final, iterations=1))
def width_at(x, y):
    y0, x0 = int(round(y)), int(round(x))
    win = radius[max(0, y0 - 4):y0 + 5, max(0, x0 - 4):x0 + 5]
    return float(win.max()) if win.size else 0.0

strokes, cur, idle = [], [], 0
for k, blobs in samples:
    if not blobs:
        idle += 1
        if idle >= 2 and cur:
            strokes.append(cur); cur = []
        continue
    idle = 0
    last = cur[-1] if cur else None
    # The blob the pen made: the largest, or near where it was.
    def score(b):
        size, px = b
        cy, cx = px.mean(axis=0)
        near = 0 if last is None else np.hypot(cx - last[1], cy - last[2])
        return size - 3 * near
    size, px = max(blobs, key=score)
    cy, cx = px.mean(axis=0)
    if last is not None and np.hypot(cx - last[1], cy - last[2]) > 45:
        strokes.append(cur); cur = []
        last = None
    if last is None:
        cur.append([k, float(cx), float(cy), px])
    else:
        cur.append([k, float(cx), float(cy), px])
if cur:
    strokes.append(cur)

out = []
for s in strokes:
    if len(s) < 2:
        continue
    pts = [[p[0], p[1], p[2]] for p in s]
    # Reach the stroke's ends: the farthest new pixel of the first and last patches.
    def far(px, fx, fy):
        dd = (px[:, 1] - fx) ** 2 + (px[:, 0] - fy) ** 2
        y, x = px[dd.argmax()]
        return float(x), float(y)
    sx, sy = far(s[0][3], s[1][1], s[1][2])
    ex, ey = far(s[-1][3], s[-2][1], s[-2][2])
    pts = [[s[0][0] - 0.5, sx, sy]] + pts + [[s[-1][0] + 0.5, ex, ey]]
    # Catmull-Rom through the samples, four steps a segment, times along with them.
    P = np.array([[p[1], p[2], p[0]] for p in pts])
    P = np.vstack([P[0], P, P[-1]])
    dense = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, 4, endpoint=False):
            t2, t3 = t * t, t * t * t
            q = 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            dense.append(q)
    dense.append(P[-2])
    out.append([[round(float(x), 2), round(float(y), 2), round(width_at(x, y), 2), round(float(t), 3)] for x, y, t in dense])
print('strokes', len(out), 'lengths', [len(s) for s in out])
json.dump({'start': start, 'fps': 30, 'width': int(final.shape[1]), 'height': int(final.shape[0]), 'strokes': out}, open(d + '/strokes.json', 'w'))
img = np.full(final.shape + (3,), 255, np.uint8)
img[final] = [215, 230, 205]
from PIL import ImageDraw
im = Image.fromarray(img).resize((final.shape[1] * 2, final.shape[0] * 2), Image.NEAREST)
dr = ImageDraw.Draw(im)
rng = np.random.default_rng(5)
for i, s in enumerate(out):
    c = tuple(int(v) for v in rng.integers(0, 200, 3))
    dr.line([(p[0] * 2, p[1] * 2) for p in s], fill=c, width=3)
    dr.text((s[0][0] * 2, s[0][1] * 2), str(i + 1), fill=(200, 0, 0))
im.save(d + '/strokes.png')

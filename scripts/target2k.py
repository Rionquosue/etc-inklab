"""The video's finished characters on a 2000 x 2000 canvas: the ink mask, the ink's luminance relative
to the paper, its colour, and the strokes recentred across their width with that width as pressure."""
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi

S = sys.argv[1]; D = S + '/xpost'; M = S + '/match'
N = 2000
full = np.asarray(Image.open(D + '/written_full.png').convert('RGB')).astype(float)
start = np.asarray(Image.open(D + '/start_full.png').convert('RGB')).astype(float)
H, W = full.shape[:2]                     # 1452 x 1080
k = N / H                                  # video pixels -> canvas points
ox = (N - W * k) / 2
def ink_mask(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g - r > 12) & (g - b > 28) & (g < 225)
panel = ndi.binary_dilation(ink_mask(start), iterations=3)   # the reference panel, there before writing
mask = ink_mask(full) & ~panel
mask = ndi.binary_opening(mask, iterations=1)
lab, n = ndi.label(mask)
sizes = ndi.sum(mask, lab, range(1, n + 1))
mask = np.isin(lab, 1 + np.nonzero(sizes >= 40)[0])
# Paper luminance: the median of what isn't ink near the characters.
lum = full @ np.array([0.299, 0.587, 0.114])
ys, xs = np.nonzero(mask)
box = (slice(ys.min(), ys.max()), slice(xs.min(), xs.max()))
paper = np.median(lum[box][~mask[box] & ~panel[box]])
ink_rgb = full[mask][lum[mask] <= np.percentile(lum[mask], 10)].mean(axis=0)
# To the canvas.
def to_canvas(img, resample):
    im = Image.fromarray(img)
    im = im.resize((round(W * k), N), resample)
    out = Image.new(im.mode, (N, N), 0 if im.mode in ('L', '1') else (255, 255, 255))
    out.paste(im, (round(ox), 0))
    return out
to_canvas((mask * 255).astype(np.uint8), Image.NEAREST).save(M + '/target_mask.png')
rel = np.clip(lum / paper, 0, 1)
to_canvas((rel * 255).astype(np.uint8), Image.BILINEAR).save(M + '/target_lum.png')
to_canvas(full.astype(np.uint8), Image.BILINEAR).save(M + '/target_rgb.png')
m = mask
print('paper', round(paper, 1), 'ink rgb', ink_rgb.round(1), 'ink lum rel mean', round(float(rel[m].mean()), 3), 'std', round(float(rel[m].std()), 3), 'pixels', int(m.sum()))
json.dump({'paper': float(paper), 'ink': [float(v) for v in ink_rgb], 'lum_mean': float(rel[m].mean()), 'lum_std': float(rel[m].std()), 'scale': k, 'ox': ox}, open(M + '/target.json', 'w'))

# Strokes: from the tracked pen path (540-wide frames), recentred across the stroke in the target mask.
tracked = json.load(open(D + '/strokes.json'))
f2v = W / tracked['width']                 # frame pixels -> video pixels
start_frame = tracked['start']
big = np.asarray(Image.open(M + '/target_mask.png')) > 0
bigdist = ndi.distance_transform_edt(big)
def dist_at(x, y):
    xi, yi = int(round(x)), int(round(y))
    return float(bigdist[yi, xi]) if 0 <= xi < N and 0 <= yi < N else 0.0
def inside(x, y):
    xi, yi = int(round(x)), int(round(y))
    return 0 <= xi < N and 0 <= yi < N and big[yi, xi]
out = []
for s in tracked['strokes']:
    P = np.array([[p[0], p[1]] for p in s]) * f2v * k + np.array([ox, 0])
    T = np.array([(p[3] - start_frame) * 1000 / 30 for p in s])
    pts = []
    for i, (x, y) in enumerate(P):
        a, b = P[max(0, i - 2)], P[min(len(P) - 1, i + 2)]
        tx, ty = b - a
        L = np.hypot(tx, ty)
        if L < 1e-6:
            continue
        nx, ny = -ty / L, tx / L
        # Across the stroke: from the point both ways to the mask's edges (or nothing if outside).
        if not inside(x, y):
            # Find the mask nearby across the stroke.
            found = None
            for dd in range(1, 40):
                for sgn in (1, -1):
                    if inside(x + sgn * dd * nx, y + sgn * dd * ny):
                        found = (x + sgn * dd * nx, y + sgn * dd * ny); break
                if found: break
            if not found:
                pts.append([x, y, 0.0, T[i]]); continue
            x, y = found
        lo = 0
        while lo < 200 and inside(x - (lo + 1) * nx, y - (lo + 1) * ny): lo += 1
        hi = 0
        while hi < 200 and inside(x + (hi + 1) * nx, y + (hi + 1) * ny): hi += 1
        width = lo + hi + 1
        cx, cy = x + (hi - lo) / 2 * nx, y + (hi - lo) / 2 * ny
        pts.append([cx, cy, float(width), T[i]])
    if len(pts) >= 3:
        # Smooth the recentred path a little.
        A = np.array(pts)
        for c in (0, 1):
            A[1:-1, c] = 0.25 * A[:-2, c] + 0.5 * A[1:-1, c] + 0.25 * A[2:, c]
        # Onto the stroke's centre line: each point climbs to the widest spot near it.
        for i in range(len(A)):
            x, y = A[i, 0], A[i, 1]
            for _ in range(12):
                xi, yi = int(round(x)), int(round(y))
                y0, x0 = max(0, yi - 3), max(0, xi - 3)
                win = bigdist[y0:yi + 4, x0:xi + 4]
                if win.size == 0 or win.max() <= dist_at(x, y):
                    break
                j = np.unravel_index(win.argmax(), win.shape)
                x, y = x0 + j[1], y0 + j[0]
            A[i, 0], A[i, 1] = x, y
        for c in (0, 1):
            A[1:-1, c] = 0.25 * A[:-2, c] + 0.5 * A[1:-1, c] + 0.25 * A[2:, c]
        # Width: the widest circle that fits in the ink there (never wider than the ink).
        A[:, 2] = [2 * dist_at(x, y) for x, y in A[:, :2]]
        # Reach the stroke's pointed ends: go on along the stroke while still in the ink.
        def extend(A, at_end):
            a, b = (A[-2], A[-1]) if at_end else (A[1], A[0])
            d = b[:2] - a[:2]; L = np.hypot(*d)
            if L < 1e-6: return A
            d = d / L
            dt_ms = (b[3] - a[3]) / max(L, 1e-6)
            extra, x, y, t = [], b[0], b[1], b[3]
            for _ in range(60):
                x, y = x + 4 * d[0], y + 4 * d[1]
                r = dist_at(x, y)
                if r < 1: break
                t = t + (4 * dt_ms if at_end else -4 * dt_ms)
                extra.append([x, y, 2 * r, t])
            if not extra: return A
            E = np.array(extra)
            return np.vstack([A, E]) if at_end else np.vstack([E[::-1], A])
        A = extend(extend(A, True), False)
        out.append(A.round(3).tolist())
wmax = float(np.percentile([p[2] for s in out for p in s], 98))
json.dump({'strokes': out, 'width_max': wmax, 'size': N}, open(M + '/strokes2k.json', 'w'))
print('strokes', len(out), 'points', sum(len(s) for s in out), 'width p98', round(wmax, 1))

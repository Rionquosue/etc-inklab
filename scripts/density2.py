# Per stroke: ink coverage measured only where that stroke alone covers the paper, so overlaps
# (which the replay composites itself) are not counted twice. Falls back to the overlapped median.
import json, sys, numpy as np
from PIL import Image, ImageDraw
M = sys.argv[1]; scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.15
d = json.load(open(M + '/strokes2k.json')); tg = json.load(open(M + '/target.json'))
lum = np.array(Image.open(M + '/target_lum.png')).astype(float) / 255
mask = np.array(Image.open(M + '/target_mask.png')) > 0
ok = ~(np.array(Image.open(M + '/exclude.png')) > 0)
ink_rel = float(np.dot(tg['ink'], [0.299, 0.587, 0.114]) / tg['paper'])
N = 2000
foot = []
for s in d['strokes']:
    im = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(im)
    for x, y, w, t in s:
        r = w / 2 * scale; dr.ellipse([x - r, y - r, x + r, y + r], fill=255)
    foot.append(np.array(im) > 0)
count = np.sum(foot, axis=0)
old = json.load(open(M + '/stroke_density.json'))
out = []; solo_n = []
for i, f in enumerate(foot):
    k = f & (count == 1) & mask & ok
    # stay off the stroke's soft edge: only pixels at least 3 px inside the ink
    from scipy import ndimage
    k &= ndimage.binary_erosion(mask, iterations=3)
    solo_n.append(int(k.sum()))
    if k.sum() >= 30:
        rel = np.median(lum[k]); out.append(float(np.clip((1 - rel) / (1 - ink_rel), 0.05, 1)))
    else:
        out.append(old[i])
json.dump(out, open(M + '/stroke_density_solo.json', 'w'))
print('changed', [(i, round(old[i], 2), round(out[i], 2), solo_n[i]) for i in range(len(out)) if abs(old[i] - out[i]) > 0.03])

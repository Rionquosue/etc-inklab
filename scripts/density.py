# Per stroke: the video's ink darkness along its path, as ink coverage t (0 paper .. 1 darkest ink).
import json, sys, numpy as np
from PIL import Image
M = sys.argv[1]
d = json.load(open(M + '/strokes2k.json')); tg = json.load(open(M + '/target.json'))
lum = np.array(Image.open(M + '/target_lum.png')).astype(float) / 255
mask = np.array(Image.open(M + '/target_mask.png')) > 0
ink_rel = float(np.dot(tg['ink'], [0.299, 0.587, 0.114]) / tg['paper'])
out = []
for s in d['strokes']:
    v = []
    for x, y, w, t in s:
        xi, yi = int(round(x)), int(round(y))
        r = max(1, int(w / 4))
        win = (slice(max(0, yi - r), yi + r + 1), slice(max(0, xi - r), xi + r + 1))
        k = mask[win]
        if k.any(): v.append(np.median(lum[win][k]))
    rel = np.median(v) if v else 0.6
    out.append(float(np.clip((1 - rel) / (1 - ink_rel), 0.05, 1)))
json.dump(out, open(M + '/stroke_density.json', 'w'))
print('ink_rel', round(ink_rel, 3), 'densities', [round(o, 2) for o in out])

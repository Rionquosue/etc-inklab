# Combined score of a lab replay vs the video: mean of shape IoU, tone match, edge profile match,
# diffusion over time. Also counts high-contrast specks (the "bacteria" look), replay vs video.
import json, sys, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
M, name = sys.argv[1], sys.argv[2]
S = M.rsplit('/', 1)[0]
tg = json.load(open(M + '/target.json'))
N = 2000
def green(rgb):
    r, g, b = [rgb[..., i].astype(int) for i in range(3)]
    return (g - r > 12) & (g - b > 28) & (g < 225)
def lumrel(rgb, paper): return np.clip(rgb.astype(float) @ [0.299, 0.587, 0.114] / paper, 0, 1)
vid = np.array(Image.open(M + '/target_rgb.png').convert('RGB'))
vm = np.array(Image.open(M + '/target_mask.png')) > 0
vl = np.array(Image.open(M + '/target_lum.png')).astype(float) / 255
lab_img = Image.open(M + f'/lab_{name}.ppm').convert('RGB')
# the video's capture: 1080 x 1452 frames upscaled to the canvas; the replay goes through the same resampling
lab_img = lab_img.resize((1452, 1452), Image.BOX).resize((N, N), Image.BILINEAR)
lab = np.array(lab_img)
lm = green(lab); ll = lumrel(lab, tg['paper'])
ok = ~(np.array(Image.open(M + '/exclude.png')) > 0)   # not part of the drawing: panel, label, finger
vm_full, lm_full = vm, lm
vm, lm = vm & ok, lm & ok
# 1. shape
iou = (vm & lm).sum() / max((vm | lm).sum(), 1)
# 2. tone: luminance histograms of the ink
bins = np.linspace(0, 1, 33)
hv = np.histogram(vl[vm], bins)[0] / max(vm.sum(), 1); hl = np.histogram(ll[lm], bins)[0] / max(lm.sum(), 1)
tone = np.minimum(hv, hl).sum()
# 3. edge profile: mean darkness by signed distance to each one's own ink edge (-8 inside .. +12 outside)
def profile(mask, l):
    din = ndimage.distance_transform_edt(mask); dout = ndimage.distance_transform_edt(~mask)
    sd = np.where(mask, -din, dout); sd[~ok] = 99
    return np.array([(1 - l[(sd >= a) & (sd < a + 1)]).mean() if ((sd >= a) & (sd < a + 1)).any() else 0 for a in range(-8, 12)])
pv, pl = profile(vm_full, vl), profile(lm_full, ll)
edge = max(0.0, 1 - np.abs(pv - pl).sum() / max(np.abs(pv).sum(), 1e-6))
# 4. diffusion: delay between the pen passing and the pixel turning to ink, cumulative curve 0..1000 ms
st = json.load(open(M + '/strokes2k.json'))['strokes']
pts = np.array([[p[0], p[1]] for s in st for p in s]); pt = np.array([p[3] for s in st for p in s])
tree = cKDTree(pts)
def delays(tmap, mask):
    ys, xs = np.nonzero(mask & (tmap >= 0))
    _, i = tree.query(np.c_[xs, ys]); return tmap[ys, xs] - pt[i]
first = np.load(S + '/xpost/first.npy').astype(float); start = int(np.load(S + '/xpost/start.npy')[0])
vt = np.where(first >= 0, (first - start) * 1000 / 30, -1)
k2 = 2 * tg['scale']                       # frame px -> canvas
h, w = first.shape
yy, xx = np.mgrid[0:N, 0:N]
fx = np.clip(((xx - tg['ox']) / k2).astype(int), 0, w - 1); fy = np.clip((yy / k2).astype(int), 0, h - 1)
vtc = vt[fy, fx]
lt = np.fromfile(M + f'/lab_{name}.first', dtype='<u2').reshape(N, N).astype(float)
lt[lt >= 65535] = -1
dv, dl = delays(vtc, vm), delays(lt, lm)
g = np.linspace(0, 1000, 101)
cv = np.searchsorted(np.sort(dv), g) / max(len(dv), 1); cl = np.searchsorted(np.sort(dl), g) / max(len(dl), 1)
diff = 1 - np.abs(cv - cl).mean()
# specks: ink pixels far off their 5x5 median
def specks(l, mask):
    med = ndimage.median_filter(l, 5)
    return float(((np.abs(l - med) > 0.12) & mask).sum() / max(mask.sum(), 1))
spv, spl = specks(vl, vm), specks(ll, lm)
score = (iou + tone + edge + diff) / 4
r = dict(name=name, score=round(float(score), 4), iou=round(float(iou), 4), tone=round(float(tone), 4), edge=round(float(edge), 4), diffusion=round(float(diff), 4),
         specks_video=round(spv, 4), specks_lab=round(spl, 4), lum_lab=round(float(ll[lm].mean()), 3), lum_video=round(float(vl[vm].mean()), 3),
         delay_med_video=round(float(np.median(dv)), 0), delay_med_lab=round(float(np.median(dl)), 0) if len(dl) else None,
         prof_video=[round(float(v), 3) for v in pv], prof_lab=[round(float(v), 3) for v in pl])
if "--raw" in sys.argv:
    print(json.dumps(dict(iou=float(iou), tone=float(tone), edge=float(edge), diffusion=float(diff))))
    sys.exit()
print(json.dumps(r))
open(M + '/scores.jsonl', 'a').write(json.dumps(r) + '\n')

import sys, numpy as np
from PIL import Image
M = sys.argv[1]; name = sys.argv[2]
r = np.asarray(Image.open(f'{M}/render_{name}.png').convert('RGB')).astype(int)
o = (r[..., 1] - r[..., 0] > 12) & (r[..., 1] - r[..., 2] > 28) & (r[..., 1] < 225)
t = np.asarray(Image.open(f'{M}/target_mask.png')) > 0
img = np.full(t.shape + (3,), 255, np.uint8)
img[o & t] = [90, 170, 90]
img[o & ~t] = [220, 40, 40]
img[~o & t] = [60, 90, 220]
Image.fromarray(img).resize((800, 800)).save(f'{M}/diff_{name}.png')

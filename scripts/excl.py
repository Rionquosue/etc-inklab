# Canvas pixels that are not part of the drawing: the reference panel (there before writing), the
# text label, and the finger. Excluded from scoring in both the video and the replay.
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
S = sys.argv[1]; M = S + '/match'; N = 2000
st = np.asarray(Image.open(S + '/xpost/start_full.png').convert('RGB')).astype(float)
r, g, b = st[..., 0], st[..., 1], st[..., 2]
panel = ndi.binary_dilation((g - r > 12) & (g - b > 28) & (g < 225), iterations=8)
H, W = panel.shape; k = N / H; ox = (N - W * k) / 2
im = Image.fromarray((panel * 255).astype(np.uint8)).resize((round(W * k), N), Image.NEAREST)
out = Image.new('L', (N, N), 0); out.paste(im, (round(ox), 0)); ex = np.asarray(out) > 0
ex = ex.copy()
for x0, y0, x1, y1 in [(950, 1190, 1130, 1330), (1040, 1330, 1380, 1450), (1370, 1450, 1760, 1760)]:
    ex[y0:y1, x0:x1] = True
Image.fromarray((ex * 255).astype(np.uint8)).save(M + '/exclude.png')
print('excluded px', int(ex.sum()))

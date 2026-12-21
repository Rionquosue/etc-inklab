import numpy as np,json
from PIL import Image
a=json.load(open('guided_etc.json'))
np.savetxt('path.txt',[[i,*p] for i,s in enumerate(a) for p in s],fmt='%.8f')
# The app tiles the baked stock. Use those exact bytes for engine comparisons.
import sys
from pathlib import Path
if len(sys.argv) == 2:
    Path("etc-display").touch()
    crates = Path(sys.argv[1])
    paper = crates / 'doc/src/paper'
    maps = crates / 'engine/src/cmd/rasterpaint/inkflow/maps'
    def tile(file, n, channels):
        a = np.fromfile(file, 'u1').reshape(n, n, channels)
        return np.tile(a, (2000 // n + 1, 2000 // n + 1, 1))[:2000,:2000]
    (tile(paper / 'xuan.bin', 512, 2)[:,:,1].astype('<f4') / 255).tofile('paper.bin')
    tile(maps / 'xuan.bin', 512, 4).tofile('grain.bin')
    tile(paper / 'gold.rgb', 1024, 3).tofile('rgb')
    sys.exit()
(np.array(Image.open('rice-height.png'),np.float32)/65535).astype('<f4').tofile('paper.bin')

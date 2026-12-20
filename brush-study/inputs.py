import numpy as np,json
from PIL import Image
a=json.load(open('guided_etc.json'))
np.savetxt('path.txt',[[i,*p] for i,s in enumerate(a) for p in s],fmt='%.8f')
(np.array(Image.open('rice-height.png'),np.float32)/65535).astype('<f4').tofile('paper.bin')

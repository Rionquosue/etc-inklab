import numpy as np
from PIL import Image
paper=np.array(Image.open('rice-paper.png'),np.float32)
g=np.fromfile('paper.bin','<f4').reshape(2000,2000)
for k in ['layered','full','sealed','uniform','meld']:
 m=np.fromfile(k+'.f32','<f4').reshape(g.shape)
 t=1-np.exp(-1.98*m*(1+.42*(g-.5)))
 rgb=paper+(np.array([41,71,3],np.float32)-paper)*t[:,:,None]
 im=Image.fromarray(rgb.round().astype('uint8'));im.save(k+'.png');im.resize((420,420)).save('s_'+k+'.png')

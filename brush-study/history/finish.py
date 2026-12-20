from PIL import Image
import numpy as np
paper=np.array(Image.open('rice-paper.png'),np.float32)
g=np.fromfile('paper.bin','<f4').reshape(2000,2000)
for k in ['wick','drydown']:
 m=np.fromfile(k+'.f32','<f4').reshape(g.shape)
 tex=np.clip(1+1.12*(g-.5),.3,1.6)
 t=1-np.exp(-2.55*m*tex)
 rgb=paper+(np.array([41,71,3],np.float32)-paper)*t[:,:,None]
 im=Image.fromarray(rgb.round().astype('uint8'));im.save(k+'.png')
 im.resize((500,500)).save('s_'+k+'.png')
 a=np.loadtxt(k+'_profile.csv',delimiter=',',skiprows=1)
 print(k,a[:,3:7].min(0),a[:,3:7].max(0),a[-1])

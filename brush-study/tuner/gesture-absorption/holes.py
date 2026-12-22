from scipy.ndimage import gaussian_filter
import numpy as np,sys
def alpha(f):return 1-np.fromfile(f+'.raw','u1').reshape(640,640)/255
inside=(gaussian_filter(alpha('mass0'),6)>.58)
for n in sys.argv[1:]:
 a=alpha(n);m=np.fromfile(n+'.raw.mass','f').reshape(a.shape)
 gap=inside&(a<.25)
 print(n, 'gaps',gap.sum(),'low mass',sum(m[gap]<.115),'zero',sum(m[gap]==0),'gap mass median',np.median(m[gap]),'roughness',(a-gaussian_filter(a,1.5))[inside].std(), 'mean',a[inside].mean())

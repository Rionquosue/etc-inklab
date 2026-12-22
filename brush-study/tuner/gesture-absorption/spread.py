import numpy as np,sys
m=np.load('motion.npz')
r=m['ref']
for name,a in [('source',r)]+[(n,np.fromfile(n+'.bin','u1')[m['maps']]/255) for n in sys.argv[1:]]:
 print(name,'positive/negative crossings',[(sum((a[0]<t)&(a[1]>=t)),sum((a[0]>=t)&(a[1]<t))) for t in (.15,.22,.4,.65)],'mean positive/negative',np.round([np.maximum(x,0).mean() for x in (a[1]-a[0],a[0]-a[1])],4))

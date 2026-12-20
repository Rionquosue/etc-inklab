import numpy as np,json
a=np.loadtxt('timing.csv',delimiter=',')
v=a[np.isfinite(a[:,[2,4,7]]).all(1)]
print('fixed set',len(v),np.percentile(v[:,[2,4,7]],[50,90],axis=0))
orig=json.load(open('original_etc.json'))
print('times reversing or equal',sum(np.sum(np.diff(np.array(r)[:,3])<=0) for r in orig))
print('late',sum(p[3]>5200 for r in orig for p in r))
print('sample mean flat',json.load(open('flat_etc.json'))[0][0][2])
print('usable',sum(np.loadtxt('nib.csv',delimiter=',')[:,4]>=.5))

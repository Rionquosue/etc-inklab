import unittest
import numpy as np
from surrogate import features, fit, candidates, distance

class Interactions(unittest.TestCase):
    def test_bias_and_interaction(self):
        z=np.random.default_rng(15).random((140,16))
        y=np.column_stack([.7+.2*z[:,0]*z[:,1],np.full(len(z),.84)])
        c,w,b=fit(z,y,92)
        out=features(z,c)@w+b
        np.testing.assert_allclose(out.mean(0),y.mean(0),atol=1e-10)
        self.assertLess(np.mean(abs(out[:,0]-y[:,0])),.002)
        self.assertEqual(w.shape,(200,2))

    def test_single_parent_and_duplicate_detection(self):
        x=np.full((1,16),.5)
        for level in range(3):
            q=candidates(x,np.ones((1,4)),x[0],np.random.default_rng(123),level)
            self.assertTrue(((q>=0)&(q<=1)).all())
            self.assertEqual(np.count_nonzero(q[0]!=x[0]),1)
            self.assertLess(distance(q[:1],q[:2])[0],1e-5)

class Contact(unittest.TestCase):
    def test_upgrade_preserves_old_trials(self):
        from contact import upgrade,local_probes
        row=dict(settings=[1.]*16)
        data=dict(count=500,rows=[row],best=row)
        upgrade(data)
        upgrade(data)
        self.assertEqual(row['settings'],[1.]*16+[0.]*4)
        self.assertEqual(data['contact_start'],500)
        q=np.zeros((1024,20))
        local_probes(q,np.full(20,.5),np.random.default_rng(2))
        self.assertTrue((q[192:384,:16]==.5).all())
        self.assertTrue((q[192:384,16:]!=.5).any())

    def test_bristles_and_specialist_recombination(self):
        from inherit import extend, specialist, brush_trial, retain
        best=dict(settings=[.5]*20,trial=1,loss=.2,scores=dict(iou=.78,tone=.84,edge=.86))
        donor=dict(settings=[.2]*20,trial=2,loss=.4,scores=dict(iou=.81,tone=.71,edge=.79))
        data=dict(rows=[best,donor],best=best,contact_start=2,count=20)
        extend(data)
        extend(data)
        for j in range(14):
            v=brush_trial(data,j)
            self.assertEqual(len(v),27)
            self.assertEqual(np.flatnonzero(np.array(v)!=best['settings']).tolist(),[20+j%7])
        v,origin=specialist(data['rows'],best,[],0)
        self.assertEqual(origin['source'],2)
        self.assertEqual(v[:16],best['settings'][:16])
        self.assertEqual(v[16:18],donor['settings'][16:18])
        self.assertEqual(v[18],best['settings'][18])
        w,_=specialist(data['rows'],best,[v],0)
        self.assertNotEqual(w,v)
        rows=[best,donor]+[dict(best,trial=i) for i in range(3,520)]
        kept=retain(rows,best)
        self.assertIn(donor,kept)
        self.assertEqual(len(kept),512)

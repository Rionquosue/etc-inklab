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
        self.assertTrue((q[128:384,:16]==.5).all())
        self.assertTrue((q[128:384,16:]!=.5).any())

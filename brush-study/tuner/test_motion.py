import unittest
import numpy as np
from motion import agreement,changes
from guard import objective as loss, eligible, BLOCKED
from validate import signals

class Movement(unittest.TestCase):
    def test_signed_transfer(self):
        # One patch loses pigment and its neighbour gains it.
        values=np.array([[.8,.8,0,0],[0,0,.8,.8]])
        for v in changes(values,np.array([0,0,1,1])):
            self.assertLess(v[0],0)
            self.assertGreater(v[1],0)
            self.assertEqual(agreement(v,v),1)
            self.assertEqual(agreement(v,-v),0)
            self.assertEqual(agreement(v,v*0),0)
            self.assertEqual(agreement(v*0,v*0),0)

    def test_no_false_movement_for_uniform_darkening(self):
        xy=np.indices((6,6)).reshape(2,-1).T.astype(float)
        a=np.where(xy[:,0]<4,.4,.1)
        growth,shift=signals(np.stack([a,a*1.5]),np.zeros(len(a),int),xy)
        np.testing.assert_allclose(growth,0)
        np.testing.assert_allclose(shift,0,atol=1e-12)
        b=np.full(36,.45); b[xy[:,0]>3]=.8
        _,shift=signals(np.stack([b,b[::-1]]),np.zeros(36,int),xy)
        self.assertLess(shift[0,0],0)

    def test_protect_appearance(self):
        self.assertEqual(len(BLOCKED),2)
        base=dict(iou=.77,tone=.78,edge=.82)
        self.assertFalse(eligible(dict(iou=.81,tone=.85,edge=.81),base))
        self.assertFalse(eligible(dict(iou=.76,tone=.99,edge=.9),base))
        self.assertFalse(eligible(dict(iou=.99,tone=.77,edge=.9),base))
        self.assertTrue(eligible(base,base))
        self.assertEqual(loss(np.array([.9]*4+[0,0])),0)

        self.assertEqual(loss(np.full(6,.9)),0)
        self.assertGreater(loss(np.array([1,1,1,.89999])),0)

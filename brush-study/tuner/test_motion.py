import unittest
import numpy as np
from motion import agreement,changes
from train import loss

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

    def test_each_metric_matters(self):
        self.assertEqual(loss(np.full(6,.9)),0)
        self.assertGreater(loss(np.array([1,1,1,1,1,.89999])),0)

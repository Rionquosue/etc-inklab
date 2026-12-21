import unittest
from copy import deepcopy
from unittest.mock import patch
import numpy as np
from blend import qualifies,proposal

class Blend(unittest.TestCase):
    def setUp(self):
        self.base=dict(settings=[.5]*29,scores=dict(tone=.76,iou=.81),
                       detail=dict(width=1.915,sharpness=.777,grain=.833),pool_error=.018)

    def test_no_sharpness_trade(self):
        candidate=deepcopy(self.base)
        candidate['scores']['tone']=.95
        self.assertTrue(qualifies(candidate,self.base))
        for k,change in [('width',.001),('sharpness',-.001),('grain',-.001)]:
            trial=deepcopy(candidate)
            trial['detail'][k]+=change
            self.assertFalse(qualifies(trial,self.base))
        candidate['pool_error']+=.001
        self.assertFalse(qualifies(candidate,self.base))

    @patch('blend.os.replace')
    @patch('blend.np.savez')
    def test_fixed_settings_during_exploration(self,*_):
        data=dict(best=self.base,rows=[self.base],
                  blend=dict(start=0,seed=self.base['settings'],tone=.85))
        for j in [0,12,14,50,127]:
            v=proposal(data,j,np.zeros(29),np.ones(29),[],2,7)
            for k in [1,4,6,12,27,28]:self.assertEqual(v[k],.5)

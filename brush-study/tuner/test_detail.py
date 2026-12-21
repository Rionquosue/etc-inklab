import unittest
import numpy as np
from scipy.ndimage import gaussian_filter
from detail import metrics, fidelity
from finish import protects, detail_proposal, upgrade_detail

class Detail(unittest.TestCase):
    def test_blurring_widens_the_transition(self):
        y,x=np.mgrid[:160,:160]
        ink=(x-80)**2+(y-80)**2<50**2
        def measure(sigma):
            d=gaussian_filter(ink.astype(float)*.65,sigma)
            return metrics(1-d,d>.15,np.ones_like(ink))
        crisp=measure(.6)
        soft=measure(2.5)
        self.assertLess(crisp['width'][1],soft['width'][1]/2)
        self.assertAlmostEqual(fidelity(crisp['width'],crisp['width']),1)
        self.assertLess(fidelity(crisp['width'],soft['width']),.5)

    def test_texture_and_contour_are_independent_guards(self):
        def row(sharp,grain):
            return {'detail':dict(sharpness=sharp,grain=grain)}
        self.assertFalse(protects(row(.7,.8),row(.8,.7)))
        self.assertFalse(protects(row(.9,.6),row(.8,.7)))
        self.assertTrue(protects(row(.9,.8),row(.8,.7)))

    def test_stored_contact_settings_remain_valid(self):
        row=dict(settings=[.5]*27,detail=dict(width=3.))
        d=dict(count=3010,brush_start=50,best=row,rows=[row])
        upgrade_detail(d)
        upgrade_detail(d)
        self.assertEqual(row['settings'][-2:],[0.,0.])
        self.assertEqual(len(row['settings']),29)
        self.assertEqual(detail_proposal(d,3010,np.zeros(29),np.ones(29),[])[-2:],[1.,0.])

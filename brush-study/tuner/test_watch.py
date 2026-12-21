import unittest
from watch import action

class Watch(unittest.TestCase):
    def test_progress_and_recovery(self):
        rows=[dict(loss=1.,trial=i) for i in range(1,121)]
        data=dict(count=120,rows=rows,best=rows[0])
        self.assertEqual(action(data,0,'active',{}),('reseed',2))
        rows[49]['loss']=.98
        data['best']=rows[49]
        self.assertEqual(action(data,0,'active',{}),('diversify',1))
        data['best']=dict(trial=120,loss=.95)
        self.assertEqual(action(data,599,'active',{}),('normal',0))
        self.assertEqual(action(data,600,'active',{}),('restart',0))
        self.assertEqual(action(data,601,'inactive',{}),('idle',0))
        self.assertEqual(action(data,1,'failed',{}),('restart',0))

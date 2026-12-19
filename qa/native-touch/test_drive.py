import unittest
from drive import Trial, samples, Sample


class TrialTests(unittest.TestCase):
    def setUp(self):
        self.t = Trial()
        self.seq = 0

    def step(self,state,edges,frames=0,x=640):
        rows = [Sample(self.seq+i,state,x,300,1280,720,edges,edges,frames+i) for i in (1,2)]
        self.seq += 2
        return self.t.decide(rows,(1280,720))

    def test_real_edge_order(self):
        self.assertEqual(self.step('OPEN',0)[0],'swipe')
        self.assertIsNone(self.step('NAME',0))
        self.assertEqual(self.step('NAME',1)[0],'swipe')
        self.assertEqual(self.step('TYPE',2)[0],'text')
        self.assertEqual(self.step('FINISH',2)[0],'keyevent')
        self.assertIsNone(self.step('FINISH',2))
        self.assertEqual(self.step('CREATE',2)[0],'swipe')
        self.assertIsNone(self.step('PLAYABLE',2,10))
        self.assertEqual(self.step('PLAYABLE',3,12),('capture',))
        with self.assertRaisesRegex(RuntimeError,'camera'):
            self.step('PLAYABLE',3,12)

    def test_gameplay_touch(self):
        self.t.phase,self.t.edges,self.t.frames = 'SHOW',3,35
        self.assertIsNone(self.step('PLAYABLE',3,36,x=0))
        self.assertEqual(self.step('PLAYABLE',3,38)[0],'swipe')
        self.assertIsNone(self.step('LOOK',3,40))
        move=self.step('LOOK',4,42)
        self.assertLess(move[3],move[1])
        self.assertIsNone(self.step('TURNED',4,48))
        self.assertIsNone(self.step('CONTROL',5,50))
        self.assertEqual(self.step('TURNED',5,52),('confirmed',))

    def test_no_shortcut(self):
        self.assertIsNone(self.step('PLAYABLE',0,100))
        self.assertIsNone(self.step('CREATE',0))
        with self.assertRaisesRegex(RuntimeError,'tap_bounds'):
            self.step('OPEN',0,x=1280)

    def test_log_binding(self):
        line='RAFT_TRIAL ab 1 OPEN 640 300 1280 720 0 0 0'
        self.assertEqual(samples(line,'ab')[0].x,640)
        for bad in [line.replace('ab','xx'),line.replace('OPEN','ONLINE'),line+'\\n'+line]:
            with self.assertRaises(RuntimeError):
                samples(bad,'ab')


if __name__=='__main__':
    unittest.main()

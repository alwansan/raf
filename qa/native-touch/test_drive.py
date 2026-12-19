import unittest
from drive import Trial, samples, Sample


class DiagnosticTests(unittest.TestCase):
    def test_world_material_observation(self):
        from drive import material_sample
        row='RAFT_MATERIALS nonce 1 4 0 0 0'
        self.assertIsNone(material_sample('no observation','nonce'))
        self.assertEqual(material_sample(row,'nonce'),(1,4,0,0,0))
        self.assertEqual(material_sample('RAFT_MATERIALS nonce 1 4 0 2 1','nonce')[-1],1)
        for bad in [row.replace('nonce','stale'),row+'\n'+row,'RAFT_MATERIALS nonce 1 0 1 0 0']:
            with self.assertRaises(RuntimeError):
                material_sample(bad,'nonce')

    def test_session_and_redaction(self):
        from diagnostics import summarize
        import json
        def record(area,op,detail,session='s'):
            return json.dumps(dict(area=area,operation=op,detail=detail,session=session))
        rows,counts=summarize([
            record('water','active_shader_passes','sceneIndex=1; depth=6; fft=7; foam=unsupported; blur=hidden'),
            record('render','scene_shader_snapshot','scene=private; material_slots=172; internal_error_shaders=1'),
            record('unity','Error','Invalid pass number (3) for Graphics.Blit'),
            record('unity','Log','RAFT_TOUCH_BINDING scene=1 state=ARMED\nstack'),
            record('unity','Error','Shader error','stale'),'{'], 's')
        self.assertEqual(rows,['active_shader_passes sceneIndex=1 depth=6 fft=7 foam=unsupported',
                                'scene_shader_snapshot material_slots=172 internal_error_shaders=1'])
        self.assertEqual(dict(counts),{'pass':1,'binding_ARMED':1})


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
        for bad in [line.replace('ab','xx'),line.replace('OPEN','ONLINE'),line+'\n'+line]:
            with self.assertRaises(RuntimeError):
                samples(bad,'ab')


if __name__=='__main__':
    unittest.main()

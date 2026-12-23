import unittest
from drive import Trial, samples, Sample


class MenuTimingTests(unittest.TestCase):
    def test_stable_open_then_unconsumed_press(self):
        from drive import menu_ready
        trial=Trial()
        rows=[Sample(i,'OPEN',640,300,1280,720,0,0,0) for i in range(1,7)]
        self.assertFalse(menu_ready(trial,rows[:5]))
        self.assertFalse(menu_ready(trial,[rows[0]._replace(x=641)]+rows[1:]))
        self.assertTrue(menu_ready(trial,rows))
        self.assertEqual(trial.decide(rows,(1280,720))[0],'swipe')
        after=[rows[-1]._replace(seq=i,down=1,up=1) for i in range(7,37)]
        self.assertTrue(menu_ready(trial,after[:-1]))
        for event in (dict(state='WAIT'),dict(x=641),dict(up=0),dict(seq=1)):
            self.assertTrue(menu_ready(trial,[after[0]._replace(**event)]+after[1:]))
        with self.assertRaisesRegex(RuntimeError,'open_delivered_no_dialog'):
            menu_ready(trial,after)
        self.assertEqual((trial.phase,trial.edges),('NAME',1))
        self.assertEqual(trial.decide([r._replace(state='NAME') for r in after[-2:]],(1280,720))[0],'swipe')


class DiagnosticTests(unittest.TestCase):
    def test_foam_pair_evidence(self):
        import json
        from diagnostics import summarize
        def capture(counts,session='a'):
            line=json.dumps(dict(area='unity',operation='Log',session=session,
                                 detail='RAFT_FOAM_PAIR '+counts))
            return [x for x in summarize([line],'a')[0] if 'foam_pairs=' in x]
        self.assertEqual(capture('12 11 12'),[
            'foam_pairs=12 adjacent_exchanges=11 supported_global=12 draw_proven=false'])
        self.assertIn('adjacent_exchanges=0',capture('0 0 0')[0])
        self.assertFalse(capture('12 11 12','other'))
        for invalid in ('1 1 1','13 0 0','2 0 13','0 1 0','1 0 0 extra','2 -1 1'):
            self.assertFalse(capture(invalid))


    def test_surface_summary(self):
        from drive import surface_summary
        row = 'RAFT_SURFACE nonce 48 99 0 1024 1024 11 2 0 2 4 1 1'
        self.assertIn('source_shape_linear=1',surface_summary(row,'nonce'))
        self.assertIn('quality=2',surface_summary(row,'nonce'))
        for other in (row.replace('99 0','99 1'),row.replace('11 2','10 2')):
            self.assertIn('source_shape_linear=0',surface_summary(other,'nonce'))
        for bad in ('',row+'\n'+row,row.replace('nonce','wrong'),row+' extra',
                    row.replace('11 2','12 2'),row.replace('99 0','99 3')):
            self.assertIsNone(surface_summary(bad,'nonce'))

    def test_depth_route_boundaries(self):
        import json
        from diagnostics import summarize
        for path,fmt,last in [('module',1,4),('module',14,1),('deferred',1,5),('deferred',15,2)]:
            for passes in (last,last+1):
                line=json.dumps(dict(area='unity',operation='Log',session='a',
                                    detail='RAFT_DEPTH_ROUTE %s %d %d'%(path,fmt,passes)))
                rows,_=summarize([line],'a')
                self.assertIn('required_index=%d compatible=%d draw_proven=false'%(last,passes>last),rows[0])

    def test_review_ciphertext_only(self):
        from drive import seal_world, Image
        image = Image.new('RGB',(640,360),'teal')
        with self.assertRaisesRegex(RuntimeError,'capture_phase'):
            seal_world(image,'menu')
        first = seal_world(image,'world1')
        self.assertNotEqual(first,seal_world(image,'world1'))
        self.assertNotIn(b'PNG\r\n',first)


    def test_fft_across_segments(self):
        import json
        from diagnostics import summarize, dispatch_summary, fft
        def event(op,detail,session='one'):
            return json.dumps(dict(area='water',operation=op,session=session,
                                   detail='sequence=1; gpu_result=unverified; '+detail))
        before=event(fft.BEFORE,'source_sha_prefix=8aa32937d423; original_findkernel_callsite_present=false; '
                     'original_runtime_mapping=unverified; numeric_kernel_argument=4; original_exponent=7; '
                     'shader_instance_session_local=11; pass_offset=0; group_xyz=1,128,1')
        events=[]
        summarize([before,event(fft.AFTER,'managed_dispatch_call_returned=true','other')],'one',events)
        self.assertEqual(dispatch_summary(events)['incomplete'],1)
        summarize([event(fft.AFTER,'managed_dispatch_call_returned=true')],'one',events)
        result=dispatch_summary(events)
        self.assertEqual(result['paired_count'],1)
        self.assertFalse(result['gpu_execution_proven'])
        self.assertFalse(result['runtime_kernel_identity_proven'])
        self.assertGreater(dispatch_summary(events+[events[-1]])['invalid'],0)
        events.pop()
        summarize([event(fft.THREW,'managed_dispatch_threw=true; exception_kind=argument; '
                         'original_runtime_mapping=unverified; water_rendering=unverified')],'one',events)
        self.assertEqual(dispatch_summary(events)['synchronous_thrown_count'],1)
        self.assertEqual(dispatch_summary([])['paired_count'],0)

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
    def test_display_owner(self):
        from unittest.mock import patch
        from drive import PACKAGE as PKG, focused
        row='  mCurrentFocus=Window{ef11 u0 '+PKG+'/com.unity3d.player.UnityPlayerActivity}'
        for dump in (row,'mFocusedApp='+PKG+'/Activity','mCurrentFocus=null',
                     row.replace(PKG,'other.'+PKG),row.replace('u0','u10'),row+'\n'+row,''):
            with patch('drive.adb',return_value=dump) as adb:
                self.assertEqual(focused(),dump==row)
                adb.assert_called_once_with('shell','dumpsys','window','displays')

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

    def test_native_dialog_while_unity_silent(self):
        self.step('OPEN',0)
        self.step('NAME',1)
        row=Sample(19,'NAME',640,300,1280,720,2,2,0)
        for change in (dict(seq=4),dict(down=1,up=1),dict(up=1),dict(state='CREATE')):
            self.assertIsNone(self.t.native_editor(row._replace(**change),''))
        self.assertIsNone(self.t.native_editor(row,None))
        self.assertEqual(self.t.native_editor(row,''),('text','RaftProof'))
        self.assertIsNone(self.t.native_editor(row,''))
        self.assertIsNone(self.t.native_editor(row,'Raft'))
        self.assertEqual(self.t.native_editor(row,'RaftProof'),('keyevent','KEYCODE_ENTER'))
        self.assertIsNone(self.t.native_editor(row,'RaftProof'))
        self.seq=19
        self.assertEqual(self.step('CREATE',2)[0],'swipe')
        self.assertEqual(self.t.edges,3)

    def test_native_editor_ownership(self):
        from drive import PACKAGE,editor_value
        node='<node class="android.widget.EditText" package="'+PACKAGE+'" focused="true" enabled="true" password="false" text=""/>'
        xml='<hierarchy>'+node+'</hierarchy>'
        self.assertEqual(editor_value(xml+'UI hierarchy dumped'), '')
        self.assertEqual(editor_value(xml.replace('text=""','text="RaftProof"')),'RaftProof')
        for bad in (xml.replace(PACKAGE,'other'),xml.replace('false','true'),xml.replace('true','false'),
                    xml.replace(node,node+node),xml.replace('text=""','text="private"'),xml[:-1],''):
            self.assertIsNone(editor_value(bad))

    def test_unobserved_open(self):
        self.assertEqual(self.step('OPEN',0)[-1],1000)
        rows=[Sample(i,'OPEN',640,300,1280,720,0,0,0) for i in range(3,9)]
        for change in (dict(x=641),dict(state='NAME'),dict(down=1),dict(down=1,up=1)):
            self.assertFalse(self.t.missed_open([rows[0]._replace(**change)]+rows[1:]))
        self.assertFalse(self.t.missed_open(rows[1:]))
        self.assertTrue(self.t.missed_open(rows))
        self.assertEqual(self.t.decide(rows,(1280,720)),('swipe',640,300,640,300,2400))
        self.assertEqual(self.t.edges,1)
        self.assertFalse(self.t.missed_open([r._replace(seq=r.seq+6) for r in rows]))
        self.seq=14
        self.assertEqual(self.step('NAME',1)[0],'swipe')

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

    def test_walk_requires_release_and_camera(self):
        self.t.phase,self.t.edges,self.t.frames = 'TURNED',5,32
        ready = Sample(8,'TURNED',205,570,1280,720,5,5,40)
        self.assertIsNone(self.step('WALKED',5,35))
        self.assertIsNone(self.step('TURNED',5,37,x=0))
        self.seq=8
        self.assertEqual(self.t.walk(ready),('swipe',205,570,205,450,650))
        with self.assertRaisesRegex(RuntimeError,'walk_order'):
            self.t.walk(ready)
        self.assertIsNone(self.step('WALKED',5,44))
        self.assertIsNone(self.step('CONTROL',6,48))
        with self.assertRaisesRegex(RuntimeError,'walking_camera'):
            self.step('WALKED',6,39)
        self.assertEqual(self.step('WALKED',6,52),('walked',))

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

import unittest
from drive import observe, difference
from PIL import Image

R='123-1'
READY='RAFT_PROOF_RECEIVER_READY run='+R
ENTRY='RAFT_PROOF_RECEIVER_ENTRY run='+R+' count=1 exact_argument=true phase=0'
def row(i,state,down=0):
    return f'RAFT_PAD run={R} seq={i} state={state} pad=1 down={down}'
PRE=[READY,row(1,'NONE'),row(2,'TARGET'),row(3,'TARGET')]
EDGE='RAFT_PAD_EDGE run='+R+' phase=MENU'
POST=[row(4,'TARGET',1),ENTRY,row(5,'OPEN'),row(6,'OPEN')]

class Pad(unittest.TestCase):
    def test_display_owner(self):
        from unittest.mock import patch
        from drive import PKG, focused
        row='  mCurrentFocus=Window{ef11 u0 '+PKG+'/com.unity3d.player.UnityPlayerActivity}'
        for dump in (row,'mFocusedApp='+PKG+'/Activity','mCurrentFocus=null',
                     row.replace(PKG,'other.'+PKG),row.replace('u0','u10'),row+'\n'+row,''):
            with patch('drive.adb',return_value=dump) as adb:
                self.assertEqual(focused(),dump==row)
                adb.assert_called_once_with('shell','dumpsys','window','displays')

    def test_world_render_order(self):
        from drive import world_rows, active_render
        log='\n'.join('RAFT_WORLD run=%s seq=%d state=%s frames=%d'%(R,i,state,frames)
                      for i,(state,frames) in enumerate([('SUBMIT',0),('LOADING',0),('PLAYABLE',5),('PLAYABLE',7)],1))
        rows=world_rows(log,R)
        self.assertTrue(active_render(rows,1))
        for state in ('RENDERED','OVERLAY','CAMERA'):
            self.assertFalse(active_render(world_rows(log.replace('PLAYABLE',state),R),1))
        for history,submit in [(rows,0),(rows,3),(rows[:-1],1),(rows[:-1]+[(4,'PLAYABLE',5)],1),
                               (rows[:-1]+[(4,'SCENE',7)],1)]:
            self.assertFalse(active_render(history,submit))
        for bad in (log.replace(R,'9-9'),log.replace('seq=3','seq=5'),log.replace('LOADING','ONLINE'),
                    log.replace('LOADING','BINDING')):
            with self.assertRaises(RuntimeError): world_rows(bad,R)
    def test_offline_flow(self):
        import io
        from unittest.mock import patch, Mock
        from drive import world_game
        pad=Mock()
        pad.poll.return_value=None
        pad.stdin=io.BytesIO()
        history=[]
        states=iter(['FOCUS','TYPE','FINISH','down','CREATE','SUBMIT','LOADING','OVERLAY']+['PLAYABLE']*3)
        keys=[]
        def adb(*args):
            if args[0]=='logcat':
                state=next(states)
                for n in range(2 if state!='SUBMIT' else 1):
                    history.append('RAFT_WORLD run=%s seq=%d state=%s frames=%d'%(R,len(history)+1,state,5+len(history) if state=='PLAYABLE' else 0))
                return '\n'.join(history)
            if args[1]=='pidof':return '123'
            keys.append(args)
        gradient=Image.linear_gradient('L').resize((160,90))
        frames=[Image.merge('RGB',(gradient,gradient.point(lambda x:min(255,x+i)),gradient)) for i in (36,56,76)]
        with patch('drive.adb',side_effect=adb),patch('drive.time.sleep'),patch('drive.screen',side_effect=frames),patch('builtins.print'):
            world_game(R,'123',pad,Image.new('RGB',(160,90),'black'))
        self.assertEqual(pad.stdin.getvalue(),b'a\ndown\na\n')
        self.assertEqual(keys,[('shell','input','text','RaftProof'),('shell','input','keyevent','KEYCODE_ENTER')])
    def test_adb_binary_capture(self):
        import io
        from unittest.mock import patch
        from drive import screen, PKG
        raw=io.BytesIO()
        Image.new('RGB',(640,360),'blue').save(raw,format='PNG')
        focus='mCurrentFocus=Window{abc u0 '+PKG+'/Activity}'
        with patch('drive.adb',side_effect=['123',focus]*2), patch('drive.sp.check_output',return_value=raw.getvalue()) as capture:
            self.assertEqual(screen('123').getpixel((0,0)),(0,0,255))
            capture.return_value=b'bad signature'
            with self.assertRaisesRegex(RuntimeError,'screencap'): screen('123')
    def test_observed(self):
        self.assertEqual(observe(PRE,R,False,0),('TARGET',3))
        self.assertEqual(observe(PRE+[EDGE]+POST,R,True,3),('VERIFIED',6))
    def test_native_event_required_before_sample(self):
        for history in (PRE+POST,PRE+[EDGE,EDGE]+POST,PRE+[POST[0],EDGE]+POST[1:],
                        PRE+[EDGE.replace(R,'8-1')]+POST,PRE+[EDGE.replace('MENU','WORLD')]+POST):
            with self.assertRaises(RuntimeError):observe(history,R,True,3)
        self.assertEqual(observe(PRE+[EDGE],R,True,3),('WAIT',3))
        self.assertEqual(observe(PRE+[EDGE]+POST[:1],R,True,3),('WAIT',4))
    def test_transient_panel(self):
        self.assertEqual(observe(PRE+[EDGE]+POST[:-1],R,True,3)[0],'WAIT')
    def test_reject(self):
        for log in (PRE+[EDGE]+POST+[ENTRY],PRE+[EDGE]+POST[1:],PRE+[EDGE]+[POST[1],POST[0]]+POST[2:],
                    PRE+[EDGE]+[POST[0],ENTRY.replace('true','false')]+POST[2:],
                    PRE+[EDGE]+[POST[0].replace('pad=1','pad=0')]+POST[1:],
                    PRE+[EDGE]+[row(4,'INVALID',1)],PRE+[EDGE]+POST[:1]+POST[2:],
                    PRE+[EDGE]+[row(4,'TARGET',1),row(5,'TARGET',1)],
                    PRE+[EDGE]+[POST[0].replace('123-1','123-2')],PRE+[EDGE]+POST[:-1]+[row(7,'OPEN')]):
            with self.subTest(log=log), self.assertRaises(RuntimeError): observe(log,R,True,3)
    def test_no_early_activation(self):
        with self.assertRaises(RuntimeError): observe(PRE+[EDGE]+POST,R,False,0)
    def test_pixel_threshold(self):
        a=Image.new('RGB',(160,90),'black')
        self.assertEqual(difference(a,a),0)
        b=a.copy()
        b.paste('white',(0,0,20,12))
        self.assertEqual(difference(a,b),240)

if __name__=='__main__': unittest.main()

import unittest
from drive import observe, difference
from PIL import Image

R='123-1'
READY='RAFT_PROOF_RECEIVER_READY run='+R
ENTRY='RAFT_PROOF_RECEIVER_ENTRY run='+R+' count=1 exact_argument=true phase=0'
def row(i,state,down=0):
    return f'RAFT_PAD run={R} seq={i} state={state} pad=1 down={down}'
PRE=[READY,row(1,'NONE'),row(2,'TARGET'),row(3,'TARGET')]
POST=[row(4,'TARGET',1),ENTRY,row(5,'OPEN'),row(6,'OPEN')]

class Pad(unittest.TestCase):
    def test_adb_binary_capture(self):
        import io
        from unittest.mock import patch
        from drive import screen, PKG
        raw=io.BytesIO()
        Image.new('RGB',(640,360),'blue').save(raw,format='PNG')
        focus='mCurrentFocus=Window{ '+PKG+'/Activity}'
        with patch('drive.adb',side_effect=['123',focus]*2), patch('drive.sp.check_output',return_value=raw.getvalue()) as capture:
            self.assertEqual(screen('123').getpixel((0,0)),(0,0,255))
            capture.return_value=b'bad signature'
            with self.assertRaisesRegex(RuntimeError,'screencap'): screen('123')
    def test_observed(self):
        self.assertEqual(observe(PRE,R,False,0),('TARGET',3))
        self.assertEqual(observe(PRE+POST,R,True,3),('VERIFIED',6))
    def test_transient_panel(self):
        self.assertEqual(observe(PRE+POST[:-1],R,True,3)[0],'WAIT')
    def test_reject(self):
        for log in (PRE+POST+[ENTRY],PRE+POST[1:],PRE+[POST[1],POST[0]]+POST[2:],
                    PRE+[POST[0],ENTRY.replace('true','false')]+POST[2:],
                    PRE+[POST[0].replace('pad=1','pad=0')]+POST[1:],
                    PRE+[row(4,'INVALID',1)],PRE+POST[:1]+POST[2:],
                    PRE+[row(4,'TARGET',1),row(5,'TARGET',1)],
                    PRE+[POST[0].replace('123-1','123-2')],PRE+POST[:-1]+[row(7,'OPEN')]):
            with self.subTest(log=log), self.assertRaises(RuntimeError): observe(log,R,True,3)
    def test_no_early_activation(self):
        with self.assertRaises(RuntimeError): observe(PRE+POST,R,False,0)
    def test_pixel_threshold(self):
        a=Image.new('RGB',(160,90),'black')
        self.assertEqual(difference(a,a),0)
        b=a.copy()
        b.paste('white',(0,0,20,12))
        self.assertEqual(difference(a,b),240)

if __name__=='__main__': unittest.main()

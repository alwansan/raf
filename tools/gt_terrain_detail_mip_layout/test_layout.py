import hashlib
import json
import unittest
from collections import Counter
import layout as a


def extent(w,h,m,fmt):
    rows=[]; off=0
    for i in range(m):
        x,y=max(1,w>>i),max(1,h>>i)
        n=((x+3)//4)*((y+3)//4)*({10:8,12:16}[fmt])
        rows.append((x,y,off,n));off+=n
    return rows


def fixture(w=7,h=3,m=3,fmt=12):
    raw=bytes((i%251 for i in range(sum(x[3] for x in extent(w,h,m,fmt)))))
    f={'m_Width':w,'m_Height':h,'m_MipCount':m,'m_TextureFormat':fmt,'m_ImageCount':1,'m_CompleteImageSize':len(raw)}
    d={**f,'image data':raw,'m_MipsStripped':0,'m_TextureDimension':2,'m_LightmapFormat':0,'m_ColorSpace':1}
    return d,(len(raw),hashlib.sha256(raw).digest(),f)


class Controls(unittest.TestCase):
    def test_odd_dimensions_and_small_blocks(self):
        for fmt,block in ((10,8),(12,16)):
            d,r=fixture(fmt=fmt)
            state,strip,route,chain=a.observe(d,r,extent)
            self.assertEqual((state,strip),('extent_equal','zero'))
            self.assertEqual([x[0] for x in chain],[2*block,block,block])
            self.assertEqual(chain[-1][1],hashlib.sha256(d['image data'][-block:]).digest())

    def test_unknown_and_stripped(self):
        d,r=fixture();r[2]['m_TextureFormat']=99
        self.assertEqual(a.observe(d,r,extent)[0],'unsupported_format')
        for value in (True,1,-1,None):
            d,r=fixture();d['m_MipsStripped']=value
            self.assertEqual(a.observe(d,r,extent)[0],'stripped_mips_unproven')
        d,r=fixture();del d['m_MipsStripped']
        self.assertEqual(a.observe(d,r,extent)[1],'absent')

    def test_descriptor_and_extent(self):
        for field,value in (('m_ImageCount',2),('m_Width',0),('m_MipCount',99)):
            d,r=fixture();r[2][field]=value
            self.assertEqual(a.observe(d,r,extent)[0],'descriptor_unproven')
        d,r=fixture();d['m_TextureDimension']=True
        self.assertEqual(a.observe(d,r,extent)[0],'descriptor_unproven')
        d,r=fixture();r[2]['m_CompleteImageSize']+=1
        self.assertEqual(a.observe(d,r,extent)[0],'extent_mismatch')
        d,r=fixture();r[2]['m_MipCount']=2
        self.assertEqual(a.observe(d,r,extent)[0],'extent_mismatch')

    def test_corrupt_reader_or_layout(self):
        d,r=fixture();d['image data']=bytes(len(d['image data']))
        with self.assertRaises(ValueError):a.observe(d,r,extent)
        d,r=fixture()
        def wrong(*args):
            rows=extent(*args);x,y,o,n=rows[-1];rows[-1]=(x,y,o+1,n);return rows
        with self.assertRaises(ValueError):a.observe(d,r,wrong)

    def test_aggregate_no_leak(self):
        t=Counter({('private-owner',123456789000+i):15 for i in range(13)});t[next(iter(t))]+=1
        d,r=fixture();records={k:r for k in t};obs={k:a.observe(d,r,extent) for k in t}
        q=a.summarize(t,records,obs)
        self.assertEqual(q['status'],a.PASS);self.assertEqual(q['interpreted_levels'],39)
        self.assertEqual(q['interpreted_lower_levels'],26);self.assertEqual(q['interpreted_payload_bytes'],13*r[0])
        self.assertFalse(q['native_mip_order_independently_proven']);self.assertFalse(q['texture_payload_verified'])
        s=json.dumps(q);self.assertNotIn('private-owner',s);self.assertNotIn('123456789000',s)
        k=next(iter(t));obs[k]=('unsupported_format','zero','unproven',())
        self.assertEqual(a.summarize(t,records,obs)['status'],a.PARTIAL)
        del obs[k]
        with self.assertRaises(ValueError):a.summarize(t,records,obs)


if __name__ == '__main__':unittest.main()

import struct,unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_samplerless import history,source,image_accesses,check_table,calibrate_control

def mod(images,samplers,pairs,access):
    d=[dict(kind="separate_images",name=n,type=t,set=s,binding=b,array=[]) for n,t,s,b in images]
    d.extend(dict(kind="separate_samplers",name=n,type="sampler",set=s,binding=b,array=[]) for n,s,b in samplers)
    return dict(descriptors=d,sampled_pairs=dict(pairs=pairs,unknown=0,total=len(pairs)),image_accesses=dict(rows=access,unknown=0,total=len(access)))
class MultiUnitySamplerless(unittest.TestCase):
    def test_history(self):history()
    def test_source(self):
        for mode in ("dxc","default"):
            s=source(mode);self.assertIn(b"_Cal2D.Load",s);self.assertNotIn(b"sampler_Cal2D",s)
            self.assertEqual(s.count(b".Sample("),2)
    def test_fetch_provenance(self):
        w=[0x07230203,0x10000,0,20,0,(4<<16)|71,1,34,0,(4<<16)|71,1,33,4,(4<<16)|61,3,5,1,(5<<16)|95,2,6,5,7]
        self.assertEqual(image_accesses(struct.pack("<"+"I"*len(w),*w)),dict(rows=[["OpImageFetch",[0,4]]],unknown=0,total=1))
    def test_authored_sentinel_oracle(self):
        m=mod([(None,"texture2D",0,0),(None,"texture3D",0,2),(None,"textureCube",0,4)],[(None,0,3),(None,0,5)],[[[0,2],[0,3]],[[0,4],[0,5]]],[["OpImageFetch",[0,0]]])
        t={0x08000000:("_Cal2D",-1),0x08000002:("_Cal3D",0x08000003),0x08000004:("_CalCube",0x08000005)}
        self.assertEqual(calibrate_control([t],[m])["sentinel"],-1)
        t[0x08000000]=("_Cal2D",0x08000001)
        with self.assertRaises(ValueError):calibrate_control([t],[m])
    def test_original_fetch_and_sampling_exact(self):
        orig=mod([("a","texture2D",1,0),("b","texture2D",1,1)],[("s",2,3)],[[[1,1],[2,3]]],[["OpImageFetch",[1,0]]])
        act=mod([(None,"texture2D",0,4),(None,"texture2D",0,5)],[(None,0,6)],[[[0,5],[0,6]]],[["OpImageFetch",[0,4]]])
        t={0x08000004:("a",-1),0x08000005:("b",0x08000006)}
        r=check_table(t,act,orig,-1);self.assertTrue(r["extended_metadata_map_exact"]);self.assertTrue(r["original_named_access_exact"])
        t[0x08000004]=("b",-1);t[0x08000005]=("a",0x08000006)
        r=check_table(t,act,orig,-1);self.assertTrue(r["extended_metadata_map_exact"]);self.assertFalse(r["original_named_access_exact"])
    def test_no_guessed_sentinel_or_unproven_read(self):
        m=mod([("a","texture2D",0,4)],[],[],[["OpImageFetch",[0,4]]])
        r=check_table({0x08000004:("a",-2)},m,m,-1);self.assertEqual(r["unsupported_sampler_rows"],1)
        m["image_accesses"]["rows"]=[]
        self.assertFalse(check_table({0x08000004:("a",-1)},m,m,-1)["extended_metadata_map_exact"])

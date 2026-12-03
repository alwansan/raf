import unittest
from tools.gt_terrain_alpha_local_file_census import audit as c
from tools.gt_terrain_alpha_local_file_census import broad as b
from tools.gt_terrain_alpha_local_file_census.test_audit import raw,G
def node(s):
    return c.mapping(c.tree(s))
class Controls(unittest.TestCase):
    def test_guid_only(self):
        self.assertEqual(b.unknown_reason(node("{guid: "+G+"}")),"guid_only_hex")
        self.assertEqual(b.unknown_reason(node("{guid: "+"0"*32+"}")),"guid_only_zero")
        self.assertEqual(b.unknown_reason(node("{guid: {x: 0}}")),"guid_only_other_value")
    def test_zero_fileid_extra(self):
        self.assertEqual(b.unknown_reason(node("{fileID: 0, guid: "+G+", type: 2}")),"zero_fileid_extra_keys")
    def test_bad_fileid(self):
        self.assertEqual(b.unknown_reason(node("{fileID: 01}")),"fileid_scalar_unproven")
    def test_type_values(self):
        for v,w in [(0,"external_type0_unadmitted"),(1,"external_type1_unadmitted"),(4,"external_type_other_unadmitted")]:
            self.assertEqual(b.unknown_reason(node("{fileID: 7, guid: "+G+", type: "+str(v)+"}")),w)
    def test_bad_guid(self):
        self.assertEqual(b.unknown_reason(node("{fileID: 7, guid: bad, type: 2}")),"guid_value_unproven")
    def test_no_relaxation(self):
        with self.assertRaises(ValueError):b.unknown_reason(node("{fileID: 7, guid: "+G+", type: 2}"))
    def test_fixed_locations_and_partition(self):
        x=raw("    m_Tag: {guid: "+G+"}\n  m_Heightmap:\n    m_Tag: {guid: "+G+"}\n")
        _,c0,_=c.file_census(x,156,[28,29]);u,v,w=b.unknowns(x,156)
        self.assertEqual(u,{"guid_only_hex":2})
        self.assertEqual(v,{"splat_database":1,"heightmap":1})
        self.assertEqual(w["other"],c0["other"]["unproven"])
    def test_exact_order(self):
        t=("owner",1);x=("owner",2);tex={t:(G,2800000,3),x:("b"*32,2800000,3)}
        p=lambda g:{"fileID":2800000,"guid":g,"type":3}
        body={"m_DetailDatabase":{"m_DetailPrototypes":[{"prototypeTexture":p(G)},{"prototypeTexture":p("b"*32)}],"m_PreloadTextureAtlasData":[p(G),p("b"*32)]}}
        a,z=b.ordered_detail(body,[t,x],[t,x],("c"*32,156,2),tex)
        self.assertEqual(a,z);self.assertEqual(a,{"external_type3":2})
        with self.assertRaises(ValueError):b.ordered_detail(body,[x,t],[t,x],("c"*32,156,2),tex)
        with self.assertRaises(ValueError):b.ordered_detail(body,[t,x],[x,t],("c"*32,156,2),tex)
    def test_missing_preload(self):
        with self.assertRaises(ValueError):b.ordered_detail({"m_DetailDatabase":{"m_DetailPrototypes":[]}},[],[],(G,156,2),{})
if __name__=="__main__":unittest.main()

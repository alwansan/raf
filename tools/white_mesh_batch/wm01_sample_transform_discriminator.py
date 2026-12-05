"""Source-vs-export Transform discriminator; never alters or admits an asset.
Only anonymous counts and bounded magnitude classes leave private staging.
The existing exact-bit and world-tolerance gates remain authoritative.
"""
import math,struct,unittest
from collections import Counter
from tools.white_mesh_batch import wm01_scene_export_hierarchy as hierarchy
from tools.gt_distinct_rank_scene_draw import audit as draw
need=hierarchy.need

def bits(v):
    return struct.unpack("<I",struct.pack("<f",hierarchy.f32(v)))[0]

def ulp_rank(v):
    u=bits(v)
    return (0x80000000-(u&0x7fffffff)) if u&0x80000000 else (0x80000000+u)

def ulp_distance(a,b):
    return abs(ulp_rank(a)-ulp_rank(b))

def float_class(a,b):
    if bits(a)==bits(b):return "bit_exact"
    if a==b:return "signed_zero_only"
    d=ulp_distance(a,b)
    if d==1:return "one_ulp"
    if d<=4:return "two_to_four_ulp"
    if d<=16:return "five_to_sixteen_ulp"
    return "over_sixteen_ulp"

def matrix_close(a,b):
    return len(a)==len(b)==16 and all(math.isfinite(x) and math.isfinite(y) and math.isclose(x,y,rel_tol=1e-6,abs_tol=1e-5) for x,y in zip(a,b,strict=True))

def quaternion_class(a,b):
    if all(bits(x)==bits(y) for x,y in zip(a,b,strict=True)):return "bit_exact"
    if a==b:return "signed_zero_only"
    if all(x==-y for x,y in zip(a,b,strict=True)):return "opposite_sign_exact_rotation"
    na=math.sqrt(sum(x*x for x in a));nb=math.sqrt(sum(x*x for x in b))
    need(math.isfinite(na) and math.isfinite(nb) and na>1e-12 and nb>1e-12)
    x=[v/na for v in a];y=[v/nb for v in b]
    d=sum(v*w for v,w in zip(x,y,strict=True))
    if d<0:y=[-v for v in y]
    # Chord length is stable near identical rotations; no acos cancellation.
    chord=math.sqrt(sum((v-w)**2 for v,w in zip(x,y,strict=True)))
    angle=4*math.asin(min(1.0,chord/2))
    if chord==0:return "normalized_equivalent_rotation"
    if angle<=1e-6:return "rotation_delta_le_1e-6_rad"
    if angle<=1e-4:return "rotation_delta_le_1e-4_rad"
    return "rotation_delta_gt_1e-4_rad"

def compare(source,exported):
    base=hierarchy.compare(source,exported)
    out=dict(source_depth=base["source_chain_depth"],export_depth=base["export_chain_depth"],depth_exact=base["depth_exact"],active_hierarchy_exact=base["active_hierarchy_exact"],layer_exact=base["layer_exact"],local_vectors_expected=base["local_trs_vectors_expected"],local_vectors_bit_exact=base["local_trs_vectors_exact"],world_within_existing_tolerance=base["world_matrix_within_tolerance"],ancestor_source_id_trace_verified=False,local_matrices_within_existing_tolerance=0,field_vectors={},scalar_bit_difference_classes={},rotation_equivalence_classes={},prefixes_within_existing_tolerance=0,aligned_comparison_complete=False,transform_repair_verified=False)
    if not (base["depth_exact"] and base["active_hierarchy_exact"] and base["layer_exact"]):return out
    sc=source["chain"];ec=[d for _,d in exported["chain"]]
    fields={f:Counter() for f,_ in hierarchy.FIELDS}
    scalars={f:Counter() for f,_ in hierarchy.FIELDS};rot=Counter()
    for aa,bb in zip(sc,ec,strict=True):
        a=hierarchy.local_trs(aa);b=hierarchy.local_trs(bb)
        for f,keys in hierarchy.FIELDS:
            x=[a[f][k] for k in keys];y=[b[f][k] for k in keys]
            classes=[float_class(v,w) for v,w in zip(x,y,strict=True)]
            scalars[f].update(classes)
            if all(c=="bit_exact" for c in classes):kind="bit_exact"
            elif all(v==w for v,w in zip(x,y,strict=True)):kind="signed_zero_only"
            else:kind="numeric_difference"
            fields[f][kind]+=1
            if f=="m_LocalRotation":rot[quaternion_class(x,y)]+=1
        out["local_matrices_within_existing_tolerance"]+=matrix_close(draw.matrix(a),draw.matrix(b))
    for i in range(len(sc)):
        x=draw.world([(True,"",d) for d in sc[i:]])
        y=draw.world([(True,"",d) for d in ec[i:]])
        out["prefixes_within_existing_tolerance"]+=matrix_close(x,y)
    out["field_vectors"]={f:dict(c) for f,c in fields.items()}
    out["scalar_bit_difference_classes"]={f:dict(c) for f,c in scalars.items()}
    out["rotation_equivalence_classes"]=dict(rot)
    need(sum(c["bit_exact"] for c in fields.values())==base["local_trs_vectors_exact"])
    out["aligned_comparison_complete"]=True
    return out

def observe(source,raw,go,rid,fid):
    return compare(source,hierarchy.SceneDocs(raw).ancestry(go,rid,fid))

class Controls(unittest.TestCase):
    def fixture(self):return hierarchy.Controls().fixture()
    def test_exact(self):
        s,b=self.fixture();r=observe(s,b,1,3,4)
        self.assertTrue(r["aligned_comparison_complete"])
        self.assertEqual(r["local_vectors_bit_exact"],6)
        self.assertEqual(r["local_matrices_within_existing_tolerance"],2)
        self.assertEqual(r["prefixes_within_existing_tolerance"],2)
    def test_signed_zero(self):
        s,b=self.fixture();s["chain"][0]["m_LocalPosition"]["y"]=-0.0
        r=observe(s,b,1,3,4)
        self.assertEqual(r["field_vectors"]["m_LocalPosition"]["signed_zero_only"],1)
        self.assertEqual(r["scalar_bit_difference_classes"]["m_LocalPosition"]["signed_zero_only"],1)
        self.assertTrue(r["world_within_existing_tolerance"])
        self.assertEqual(r["local_vectors_bit_exact"],5)
    def test_quaternion_sign(self):
        s,b=self.fixture();s["chain"][0]["m_LocalRotation"]["w"]=-1.0
        r=observe(s,b,1,3,4)
        self.assertEqual(r["rotation_equivalence_classes"]["opposite_sign_exact_rotation"],1)
        self.assertEqual(r["local_matrices_within_existing_tolerance"],2)
        self.assertEqual(r["local_vectors_bit_exact"],5)
    def test_float_ulp(self):
        self.assertEqual(float_class(1.,struct.unpack("<f",struct.pack("<I",bits(1.)+1))[0]),"one_ulp")
        self.assertEqual(float_class(-1.,struct.unpack("<f",struct.pack("<I",bits(-1.)+4))[0]),"two_to_four_ulp")
        self.assertEqual(ulp_distance(-0.,0.),0)
        self.assertEqual(ulp_distance(-2**-149,2**-149),2)
    def test_canceling_local_drift(self):
        s,b=self.fixture()
        s["chain"][0]["m_LocalPosition"]["x"]=4.
        s["chain"][1]["m_LocalPosition"]["x"]=1.
        r=observe(s,b,1,3,4)
        self.assertTrue(r["world_within_existing_tolerance"])
        self.assertEqual(r["local_matrices_within_existing_tolerance"],0)
        self.assertEqual(r["prefixes_within_existing_tolerance"],1)
        self.assertEqual(r["field_vectors"]["m_LocalPosition"]["numeric_difference"],2)
        self.assertFalse(r["transform_repair_verified"])
    def test_inactive_no_alignment(self):
        s,b=self.fixture();r=observe(s,b.replace(b"m_IsActive: 1",b"m_IsActive: 0",1),1,3,4)
        self.assertFalse(r["aligned_comparison_complete"])
    def test_reject_invalid_rotation(self):
        with self.assertRaises(ValueError):quaternion_class([0.,0.,0.,0.],[0.,0.,0.,1.])

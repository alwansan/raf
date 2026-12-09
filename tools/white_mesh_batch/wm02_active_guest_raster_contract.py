"""WM02 variable-depth single-material guest raster bridge (source-free controls).

Only previously admitted serialized A/B/A bundles may be used. This adapter
keeps the proven Vulkan MT-OFF player/dual-background raster protocol, changes
the explicit material cardinality, and does not require a particular normal
slot. No guest run, original scene lighting or repair claim at preparation.
"""
import json,math,re,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_scene_bundle_aba as aba
from tools.white_mesh_batch import wm02_active_bundle_aba_contract as contract
from tools.white_mesh_batch import wm01_new_material_shader_raster as old
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage
from tools.white_mesh_batch import wm01_astc_shader_factorial_runtime as factor
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior

need=aba.need;sha=aba.sha
NAMES=contract.NAMES;FILES=("bundle","integrated-bundle","mesh-bundle")
CANDIDATE=aba.router.NAME
HEX=re.compile(r"[0-9a-f]{64}")

def player_source():
    s=old.player_source()
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    r('row.slots.Length==9','row.slots.Length==5')
    r('x.textures.Length>=1&&x.textures.Length<=8','x.textures.Length==3&&x.materials[0].slots.Length==5')
    r('q.case_index<3','q.case_index==0')
    r('x.shaders[0]=="Hidden/WM01/FifthFullDiagnostic"','x.shaders[0]=="Hidden/WM02/ExactFourPassDiagnostic"')
    # This cohort has no source-proven mandatory _BumpMap slot. Do not
    # manufacture a normal texture or require an unrelated ASTC override.
    start='   var bump=input.materials[0].slots.Single(s=>s.name=="_BumpMap");'
    end='   Need(arm.shader_names_exact==1&&arm.shader_supported_rows==1);'
    need(s.count(start)==s.count(end)==1)
    a=s.index(start);b=s.index(end,a);need(a<b)
    s=s[:a]+s[b:]
    r('arm.exposed_slot_rows==9&&arm.uv_exact==9','arm.exposed_slot_rows==5&&arm.uv_exact==5')
    need('Need(r.astc4_texture_supported&&r.astc4_sample_supported);' not in s and 'NativeOn={false,false,false}' in s)
    return s

def binding_plan(slots,signatures,*,batch=False):
    # Keys include file ID as well as GUID; a shared texture may be used by
    # several slots, but two distinct source identities may never alias.
    need(type(slots) is list and len(slots)==5 and len({v["name"] for v in slots})==5)
    keys=sorted({(x["guid"],x["file_id"]) for x in slots if x["file_id"]})
    need((1<=len(keys)<=5 if batch else len(keys)==3) and set(keys)==set(signatures))
    rows=[]
    for x in slots:
        fid=x["file_id"];g=x["guid"]
        need(type(x["name"]) is str and bool(x["name"]) and type(fid) is int and fid in (0,2800000))
        need(type(g) is str and re.fullmatch(r"[0-9a-f]{32}",g) and (g=="0"*32)==(fid==0))
        uv=x["scale"]+x["offset"];need(len(x["scale"])==len(x["offset"])==2 and all(type(v) in (int,float) and math.isfinite(v) for v in uv))
        rows.append(dict(name=x["name"],texture=keys.index((g,fid)) if fid else -1,scale=x["scale"],offset=x["offset"]))
    # The binary signature contains a six-field texture payload signature and
    # a canonical sampler/settings record. Guest checks observable dimensions
    # and format, not a claim that non-readable runtime bytes were rehashed.
    specs=[factor.texture_spec(signatures[k][0]) for k in keys]
    return specs,rows

def arm_plan(oracle,arms,digests,*,case_index=0):
    admission=contract.compare_arms(arms)
    need(admission["shader_binding_changed_only_in_checked_scope"] and len(digests)==3 and all(type(x) is str and HEX.fullmatch(x) for x in digests))
    p=oracle["packet"];need(type(case_index) is int and 0<=case_index<=11 and len(p["slots"])==5)
    need((1<=p["depth"]<=256 and p["retained_documents"]==2*p["depth"]+2) if case_index else (p["depth"]==9 and p["retained_documents"]==20))
    need(type(p["layer"]) is int and 0<=p["layer"]<=31 and len(p["world"])==16 and all(type(x) in (float,int) and math.isfinite(x) for x in p["world"]))
    need(type(p["vertex_count"]) is int and 0<p["vertex_count"]<=1000000 and type(p["index_count"]) is int and 0<p["index_count"]<=6000000)
    plan=[]
    for n,fn,z,h in zip(NAMES,FILES,arms,digests,strict=True):
        need(z["name"]==n and (z["shader"][0]==CANDIDATE)==(n=="B"))
        if n!="B":need(z["shader"][0]==oracle["shader_name"])
        tex,slots=binding_plan(p["slots"],z["texture_signatures"],batch=case_index!=0)
        need(z["texture_partition"]=={v["name"]:(v["guid"],v["file_id"]) if v["file_id"] else None for v in p["slots"]})
        need(z["keywords"]==oracle["keywords"])
        plan.append(dict(name=n,file=fn,sha256=h,shaders=[z["shader"][0]],
            materials=[dict(ordinal=0,keywords=sorted(z["keywords"]),slots=slots)],textures=tex,
            normal_native=False,shader_candidate=n=="B"))
    need(plan[0]["textures"]==plan[1]["textures"]==plan[2]["textures"] and plan[0]["materials"]==plan[1]["materials"]==plan[2]["materials"])
    return dict(run_id=p["run_id"],case_index=case_index,scene=p["scene"],layer=p["layer"],world=p["world"],depth=p["depth"],
        vertex_count=p["vertex_count"],index_count=p["index_count"],arms=plan)

def stage_player(out):
    aba.history();coverage.stage_runtime(out)
    (out/prior.PLAYER).write_text(player_source())

class Controls(unittest.TestCase):
    def test_history(self):aba.history()
    def fixture(self):
        keys=[("a"*32,2800000),("b"*32,2800000),("c"*32,2800000)]
        slots=[dict(name="_T"+str(i),guid=k[0],file_id=k[1],scale=[1.,1.],offset=[0.,0.]) for i,k in enumerate([*keys,keys[0],("0"*32,0)])]
        sig={k:((16,16,1,4,1024,("a"*64)),"{}") for k in keys}
        part={x["name"]:(x["guid"],x["file_id"]) if x["file_id"] else None for x in slots}
        p=dict(run_id="1-1",depth=9,retained_documents=20,layer=0,scene="Assets/Wm02ActiveSourceSubset.unity",world=[float(i%5==0) for i in range(16)],vertex_count=3,index_count=3,slots=slots)
        oracle=dict(packet=p,keywords=frozenset(),shader_name="Dummy")
        base=dict(mesh=(1,),chain=(1,),numeric={"x":1},keywords=frozenset(),texture_signatures=sig,texture_partition=part,material_render_state="m",renderer_state="r",geometry_exact=True,all_packet_checks_exact=True)
        arms=[dict(base,name=n,shader=(CANDIDATE,4,"b") if n=="B" else ("Dummy",1,"a"),candidate_catalog_exact=n=="B") for n in NAMES]
        return oracle,arms,["a"*64,"b"*64,"c"*64]
    def test_alias_preserved_and_null_distinct(self):
        o,a,h=self.fixture();q=arm_plan(o,a,h)
        slots=q["arms"][0]["materials"][0]["slots"]
        self.assertEqual([s["texture"] for s in slots],[0,1,2,0,-1]);self.assertEqual(len(q["arms"][0]["textures"]),3)
        self.assertTrue(q["arms"][1]["shader_candidate"]);self.assertFalse(q["arms"][1]["normal_native"])
    def test_no_admission_no_guest_plan(self):
        o,a,h=self.fixture();a[1]["geometry_exact"]=False
        with self.assertRaises(ValueError):arm_plan(o,a,h)
        o,a,h=self.fixture();a[1]["texture_partition"]=dict(a[1]["texture_partition"],_T0=("b"*32,2800000))
        with self.assertRaises(ValueError):arm_plan(o,a,h)
    def test_wrong_slot_count_or_missing_identity_rejected(self):
        o,a,h=self.fixture();p=o["packet"];p["slots"].pop()
        with self.assertRaises(ValueError):arm_plan(o,a,h)
        o,a,h=self.fixture();p=o["packet"];p["slots"][0]["guid"]="d"*32
        with self.assertRaises(ValueError):arm_plan(o,a,h)
    def test_player_specialization(self):
        s=player_source();self.assertIn("row.slots.Length==5",s);self.assertIn("x.textures.Length==3",s)
        self.assertIn('Hidden/WM02/ExactFourPassDiagnostic',s)
        self.assertIn("stream.Length==48L*Size*Size*4",s)
        self.assertNotIn('Single(s=>s.name=="_BumpMap")',s)
        self.assertIn("!r.graphics_multi_threaded",s);self.assertIn('r.backend=="Vulkan"',s)

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=dict(status="AUTHORED_WM02_ACTIVE_GUEST_RASTER_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),
        actual_bundle_admitted=False,actual_guest_draw=False,actual_route_capture=False,game_runtime=False,white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_ACTIVE_GUEST_RASTER_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2

if __name__=="__main__":raise SystemExit(main())

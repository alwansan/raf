"""Join exact authored module identity, reflected UBO ABI, stage visibility and recorded draws.
The older strict replay independently verifies submission and reset generations.
No original data, generic lifetime or original binding claim.
"""
import argparse,collections,json,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_multiset_observer_canary.verify import Replay,parse
from tools.gt_full_b46_native_arrays.sh_multiset_secondary_canary.verify import abi,expected,pixels,CLEAR
def need(v,why):
    if not v:raise ValueError(why)
def reflected(q,stage):
    need(q.get("entryPoints")==[{"name":"main","mode":stage}],"entry_point")
    rows={}
    for x in q.get("ubos",[]):
        key=(x["set"],x["binding"]);need(key not in rows,"reflection_duplicate")
        need(x["block_size"]==32,"block_extent")
        need([(r["type"],r["offset"]) for r in q["types"][x["type"]]["members"]]==[("vec4",0),("vec4",16)],"member_abi")
        a=x.get("array",[]);need(a in ([],[2]),"array_shape")
        rows[key]=a[0] if a else 1
    return rows
def join(requirements,layouts,bound):
    """Strict same generation and count: stage/coordinates never stand in for semantic identity."""
    counts=collections.Counter()
    for stage,req in requirements.items():
        need(stage in (1,16),"stage")
        for (s,b),n in req.items():
            need(s in layouts and b in layouts[s],"missing_binding")
            kind,count,mask,generation=layouts[s][b]
            need(kind==8 and count==n,"descriptor_shape")
            need(mask&stage==stage,"stage_visibility")
            need(s in bound and bound[s]==generation,"set_generation")
            counts[stage]+=n
    return dict(counts)
REQ={1:{(0,5):1},16:{(0,2):2,(0,5):1,(1,3):1}}
class StageReplay(Replay):
    def __init__(self):
        super().__init__();self.mods={};self.stages={};self.stage_flags={};self.extra=collections.Counter();self.stage_draws=0;self.stage_slots=collections.Counter()
    def event(self,op,v):
        if op=="MOD":
            h,stage=v;need(stage in (1,16) and stage not in self.mods.values(),"module_class")
            self.add(self.mods,h,stage);self.extra[op]+=1;return
        if op=="MOD_DROP":
            h,=v;need(h in self.mods and not self.pipe,"module_drop")
            del self.mods[h];self.extra[op]+=1;return
        if op=="SLOT_STAGE":
            h,b,mask=v;need(h in self.dsl and b in self.dsl[h]["slots"],"slot_stage_binding")
            need((h,b) not in self.stage_flags and mask in (16,17),"slot_stage_duplicate")
            self.stage_flags[h,b]=mask;self.extra[op]+=1;return
        if op=="PIPE_STAGE":
            h,stage,m=v;need(h in self.pipe and m in self.mods and self.mods[m]==stage and stage not in self.stages[h],"pipeline_module")
            self.stages[h][stage]=m;self.extra[op]+=1;return
        if op=="PIPE":
            h,l=v;super().event(op,v);self.stages[h]={};return
        if op=="PIPE_DROP":
            h,=v;need(set(self.stages[h])=={1,16},"pipeline_stages");del self.stages[h]
        if op=="DSL_DROP":
            h,=v;need(set(b for l,b in self.stage_flags if l==h)==set(self.dsl[h]["slots"]),"layout_stage_coverage")
            for key in [k for k in self.stage_flags if k[0]==h]:del self.stage_flags[key]
        if op=="DRAW":
            c,*_=v;q=self.command(c,"recording");p=q["pipeline"]
            need(p in self.pipe and set(self.stages[p])=={1,16},"draw_stage_identity")
            layouts={}
            for s,l in enumerate(self.pl[self.pipe[p]]):
                layouts[s]={b:(8,n,self.stage_flags[l,b],l) for b,n in self.dsl[l]["slots"].items()}
            bound={s:self.ds[x[0]]["layout"] for s,x in q["bound"].items()}
            counts=join(REQ,layouts,bound)
            need(counts=={1:1,16:4},"draw_stage_slots")
            self.stage_slots.update(counts);self.stage_draws+=1
        super().event(op,v)
    def finish(self):
        q=super().finish()
        need(not self.mods and not self.stages and not self.stage_flags,"stage_cleanup")
        need(dict(self.extra)==dict(SLOT_STAGE=3,MOD=2,MOD_DROP=2,PIPE_STAGE=20),"stage_population")
        need(self.stage_draws==9 and self.stage_slots=={1:9,16:36},"draw_stage_total")
        return q
def read_json(p):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=1048576,"json_file")
    return json.loads(p.read_text())
def read_pixels(d):
    out={}
    for i,t in expected():
        p=d/f"case-{i}-{t}.bin";need(p.is_file() and not p.is_symlink() and p.stat().st_size==1024,"pixel_file")
        out[i,t]=p.read_bytes()
    need({p.name for p in d.iterdir()}=={f"case-{i}-{t}.bin" for i,t in out},"pixel_population")
    return out
class Controls(unittest.TestCase):
    def setUp(self):
        self.l={0:{2:(8,2,16,1),5:(8,1,17,1)},1:{3:(8,1,16,2)}};self.b={0:1,1:2}
    def bad(self):
        with self.assertRaises(ValueError):join(REQ,self.l,self.b)
    def test_exact(self):self.assertEqual(join(REQ,self.l,self.b),{1:1,16:4})
    def test_vertex_denied(self):self.l[0][5]=(8,1,16,1);self.bad()
    def test_fragment_denied(self):self.l[0][5]=(8,1,1,1);self.bad()
    def test_wrong_type(self):self.l[0][5]=(6,1,17,1);self.bad()
    def test_array_count(self):self.l[0][2]=(8,1,16,1);self.bad()
    def test_absent_binding(self):del self.l[0][5];self.bad()
    def test_absent_set(self):del self.b[1];self.bad()
    def test_stale_layout(self):self.b[0]=3;self.bad()
    def test_wrong_stage(self):
        with self.assertRaises(ValueError):join({32:{(0,5):1}},self.l,self.b)
    def test_module_unknown(self):
        with self.assertRaises(ValueError):StageReplay().event("MOD",(1,0))
    def test_duplicate_module_class(self):
        r=StageReplay();r.event("MOD",(1,1))
        with self.assertRaises(ValueError):r.event("MOD",(2,1))
    def test_pipeline_stage_mismatch(self):
        r=StageReplay();r.pipe={3:4};r.stages={3:{}};r.mods={1:16}
        with self.assertRaises(ValueError):r.event("PIPE_STAGE",(3,1,1))
    def test_duplicate_stage(self):
        r=StageReplay();r.pipe={3:4};r.stages={3:{1:1}};r.mods={1:1}
        with self.assertRaises(ValueError):r.event("PIPE_STAGE",(3,1,1))
    def test_wrong_draw_stage(self):
        r=StageReplay();r.cmd={1:{"phase":"recording","pipeline":3}};r.pipe={3:4};r.stages={3:{1:1}}
        with self.assertRaises(ValueError):r.event("DRAW",(1,3,1,0,0))
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("trace","vert","frag","positive","negative","restored","prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_STAGE_LAYOUT_LINK_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    v=read_json(a.vert);f=read_json(a.frag);abi(f);need({1:reflected(v,"vert"),16:reflected(f,"frag")}==REQ,"stage_reflection")
    need(a.trace.is_file() and not a.trace.is_symlink() and 0<a.trace.stat().st_size<=1048576,"trace_file")
    r=StageReplay()
    for op,args in parse(a.trace.read_text(encoding="ascii")):r.event(op,args)
    old=r.finish()
    prior=read_json(a.prior)
    need(prior["run"]==48135390407 and prior["conclusion"]=="success" and prior["cleanup_pass"] and prior["independent_aggregate_pass"],"prior_pin")
    need(all(prior["observed"][k]==val for k,val in old.items()),"prior_event_replay")
    pos=read_pixels(a.positive);neg=read_pixels(a.negative);rest=read_pixels(a.restored)
    need(pos==expected() and rest==pos,"positive_restore")
    need(all(v==pixels(CLEAR) for v in neg.values()),"vertex_intervention_clear")
    need(sum(pos[k]!=neg[k] for k in pos)==16,"changed_attachments")
    q=dict(scope="authored_cpu_vulkan_stage_module_layout_link_and_vertex_intervention",exact_module_byte_matches=2,pipeline_stage_rows=20,recorded_draws=9,submitted_draws=8,discarded_reset_draws=1,recorded_vertex_slot_joins=9,recorded_fragment_slot_joins=36,submitted_vertex_slot_joins=8,submitted_fragment_slot_joins=32,stage_reflection_verified=True,exact_layout_generation_verified=True,stage_visibility_verified=True,prior_generation_replay_exact=True,positive_exact_float_lanes=5120,negative_exact_clear_float_lanes=5120,restored_exact_float_lanes=5120,changed_attachments=16,same_shader_and_layout_three_arms=True,vertex_intervention_authored_only=True,original_source_acquired=False,original_binding_verified=False,original_runtime_descriptor_values_verified=False,complete_api_coverage_verified=False,general_command_lifetime_verified=False,private_identifiers_exported=False,mapped_memory_bytes_read=False,production=False,device=False,XAPK=False)
    with a.out.open("x") as h:json.dump(q,h,sort_keys=True)
    print("GT_SH_STAGE_LAYOUT_LINK "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()

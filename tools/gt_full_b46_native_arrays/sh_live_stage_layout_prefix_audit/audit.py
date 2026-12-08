"""Independent count-only reflection of the exact nine captured module pairs.
Private shader names/coordinates remain in-process. Never emit reflection JSON.
"""
import argparse,collections,json,re,subprocess,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_live_stage_layout_prefix.verify import parse,read
LIMIT=1048576
def need(v,why):
    if not v:raise ValueError(why)
def reflected(q,mode,entry):
    need(isinstance(q,dict) and q.get("entryPoints")==[{"name":entry,"mode":mode}],"reflection_entry")
    u=q.get("ubos",[])
    need(isinstance(u,list) and len(u)<=256,"reflection_extent")
    keys=[]
    for x in u:
        need(isinstance(x,dict),"reflection_row")
        k=x.get("set"),x.get("binding")
        need(all(type(v) is int and 0<=v<2**32 for v in k),"coordinate_shape")
        keys.append(k)
    c=collections.Counter(keys)
    return len(keys),sum(n for n in c.values() if n>1)
def reconcile(q,observed,unavailable):
    need(len(observed)+unavailable==q["STAGES"]==18,"stage_population")
    roots=sum(x[0] for x in observed);collisions=sum(x[1] for x in observed)
    full=unavailable==0
    exact=full and q["PARSE_UNSUPPORTED"]==0
    if full:
        need(q["ROOTS"]<=roots and q["ROOT_COLLISION"]<=collisions,"declaration_bounds")
    if q["PARSE_UNSUPPORTED"]==0:
        need(exact and roots==q["ROOTS"] and collisions==q["ROOT_COLLISION"],"all_parsed_independent_mismatch")
    return dict(reflected_stages=len(observed),reflection_unavailable_stages=unavailable,reflected_declared_ubo_roots=roots,reflected_coordinate_collision_roots=collisions,all_declared_root_counts_cross_checked=exact,all_coordinate_collision_counts_cross_checked=exact,partial_reflection_is_not_exact=not exact)
def capture(root):
    need(root.is_dir() and not root.is_symlink() and not any((root/x).exists() for x in ("capture-error","capture.marker","capture.marker.tmp")),"capture_boundary")
    files=sorted(root.glob("*.meta"));need(len(files)==9,"capture_population")
    seen=set();expected=set();out=[]
    for p in files:
        m=re.fullmatch(r"(w[0-2]-a[01]-draw)-([0-8])\.meta",p.name)
        need(m is not None and int(m[2]) not in seen,"capture_label")
        seen.add(int(m[2]));row=read(p,1024).split()
        need(len(row)==6 and row[0]==m[1] and row[1]=="draw_indexed","capture_meta")
        for suffix,mode,entry in (("vert","vert",row[4]),("frag","frag",row[5])):
            f=p.with_suffix("."+suffix+".spv")
            need(f.is_file() and not f.is_symlink() and 20<=f.stat().st_size<=LIMIT and f.stat().st_size%4==0,"module_extent")
            expected.add(f.name);out.append((f,mode,entry))
    need(seen==set(range(9)) and {p.name for p in root.glob("*.spv")}==expected,"module_population")
    return out
class Controls(unittest.TestCase):
    def data(self,keys):
        return {"entryPoints":[{"name":"main","mode":"vert"}],"ubos":[{"set":s,"binding":b} for s,b in keys]}
    def test_empty(self):self.assertEqual(reflected(self.data([]),"vert","main"),(0,0))
    def test_collision(self):self.assertEqual(reflected(self.data([(0,1),(0,1),(1,1)]),"vert","main"),(3,2))
    def test_wrong_mode(self):
        with self.assertRaises(ValueError):reflected(self.data([]),"frag","main")
    def test_coordinate(self):
        with self.assertRaises(ValueError):reflected(self.data([(True,0)]),"vert","main")
    def test_exact(self):
        self.assertTrue(reconcile(dict(STAGES=18,PARSE_UNSUPPORTED=0,ROOTS=36,ROOT_COLLISION=0),[(2,0)]*18,0)["all_declared_root_counts_cross_checked"])
    def test_mismatch(self):
        with self.assertRaises(ValueError):reconcile(dict(STAGES=18,PARSE_UNSUPPORTED=0,ROOTS=35,ROOT_COLLISION=0),[(2,0)]*18,0)
    def test_partial(self):
        self.assertFalse(reconcile(dict(STAGES=18,PARSE_UNSUPPORTED=1,ROOTS=34,ROOT_COLLISION=0),[(2,0)]*18,0)["all_declared_root_counts_cross_checked"])
    def test_missing(self):
        with self.assertRaises(ValueError):reconcile(dict(STAGES=18,PARSE_UNSUPPORTED=0,ROOTS=34,ROOT_COLLISION=0),[(2,0)]*17,1)
    def test_collision_mismatch(self):
        with self.assertRaises(ValueError):reconcile(dict(STAGES=18,PARSE_UNSUPPORTED=0,ROOTS=36,ROOT_COLLISION=2),[(2,0)]*18,0)
    def test_subset_bounds(self):
        with self.assertRaises(ValueError):reconcile(dict(STAGES=18,PARSE_UNSUPPORTED=1,ROOTS=37,ROOT_COLLISION=0),[(2,0)]*18,0)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("capture","raw","prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_STAGE_PREFIX_REFLECTION_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=parse(read(a.raw));prior=json.loads(read(a.prior,65536))
        need(prior["run"]==48170328847 and prior["actual_observed"] and prior["independent_aggregate_pass"] and prior["cleanup_pass"],"prior_pin")
        need(prior["observed"]["metrics"]["ROOT_MATCH"]==36 and prior["observed"]["metrics"]["MATCH_SLOTS"]==45,"prior_preflight")
        rows=capture(a.capture);observed=[];unavailable=0
        for f,mode,entry in rows:
            try:
                r=subprocess.run(["spirv-cross",str(f),"--reflect"],capture_output=True,timeout=30,check=False)
                need(r.returncode==0 and 0<len(r.stdout)<=4*LIMIT,"reflection_tool")
                observed.append(reflected(json.loads(r.stdout),mode,entry))
            except (ValueError,KeyError,TypeError,UnicodeError,subprocess.SubprocessError,OSError):
                unavailable+=1
        report=reconcile(q,observed,unavailable)
        report.update(scope="original_derived_isolated_ninth_capture_independent_declaration_reflection",recorded_capture_draws=9,validated_stage_population=18,observer_metrics=q,original_identifiers_exported=False,original_payload_exported=False,descriptor_payload_read=False,mapped_memory_bytes_read=False,offset_values_read=False,shader_static_use_verified=False,semantic_identity_verified=False,original_binding_verified=False,submitted_draw_attribution_verified=False,complete_api_coverage_verified=False,production=False,device=False,XAPK=False)
        with a.out.open("x") as h:json.dump(report,h,sort_keys=True)
        print("GT_SH_STAGE_PREFIX_REFLECTION "+json.dumps(report,sort_keys=True))
    except (ValueError,KeyError,TypeError,UnicodeError,subprocess.SubprocessError,OSError):
        print("GT_SH_STAGE_PREFIX_REFLECTION_INCONCLUSIVE")
        raise SystemExit(2) from None
if __name__=="__main__":main()

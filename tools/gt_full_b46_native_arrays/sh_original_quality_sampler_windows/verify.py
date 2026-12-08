"""Validate private temporal sampler counter rows; publish no window labels/identifiers."""
from pathlib import Path
import json,sys,itertools,re,unittest,tempfile
from tools.gt_full_b46_native_arrays.sh_live_sampler_prefix.verify import NAMES
K=NAMES[:-1]
assert NAMES[-1]=="LIVE_SAMPLERS" and len(K)==31
TAGS=("first","changed","changed-repeat","restore")
def need(b,reason):
    if not b:raise ValueError(reason)
def key(w,b,a,s,t):return f"{w}-{b}-{a}-{s}-{t}"
def keys(authored):
    if authored:return [key(0,1,a,0,t) for a in range(2) for t in TAGS]
    return [key(w,b,a,s,t) for w,b,a,s,t in itertools.product(range(3),range(1,3),range(2),range(3),TAGS)]
def zero():return dict.fromkeys(K,0)
def add(a,b):
    for k in K:a[k]+=b[k]
def check(q):
    need(q["ERROR"]==0,"observer_error")
    need(q["CREATE"]==sum(q[k] for k in ("CREATE_ENABLED","CREATE_DISABLED","CREATE_UNSUPPORTED")),"create_partition")
    need(q["BIND_SLOTS"]==sum(q[k] for k in K if k.startswith("ROUTE_")),"route_partition")
    need(q["BIND_SLOTS"]==sum(q[k] for k in ("KNOWN_ENABLED","KNOWN_DISABLED","UNKNOWN_ANISO")),"aniso_partition")
    need(q["SKIPPED_DIRECT"]==q["DIRECT_SLOTS"] and q["ROUTE_DIRECT"]==q["ROUTE_COPY"]==0,"privacy_boundary")
def read(root,authored=False):
    need(root.is_dir() and not root.is_symlink(),"window_root")
    ks=keys(authored);expected={k+".done" for k in ks}|{"events.tsv"}
    need({p.name for p in root.iterdir()}==expected,"window_population")
    for k in ks:
        p=root/(k+".done");need(p.is_file() and not p.is_symlink() and p.read_bytes()==b"\x01","window_done")
    p=root/"events.tsv";need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=8*1024*1024,"trace_extent")
    result={k:zero() for k in ks};last=-1;rows=0
    indexes={k:i for i,k in enumerate(ks)}
    with p.open(encoding="ascii") as f:
        for line in f:
            rows+=1;need(rows<=65536 and len(line)<=1024 and line.endswith("\n"),"row_extent")
            parts=line[:-1].split(" ");need(len(parts)==len(K)+1 and parts[0] in indexes,"row_shape")
            i=indexes[parts[0]];need(i>=last,"window_order");last=i
            need(all(re.fullmatch(r"[0-9]{1,10}",s) for s in parts[1:]),"row_numeric")
            vals=list(map(int,parts[1:]));need(any(vals) and max(vals)<=2147483647,"row_bounds")
            q=dict(zip(K,vals,strict=True));check(q);add(result[parts[0]],q)
    need(rows>0,"empty_trace")
    return result,rows
def authored(root):
    rows,n=read(root,True);need(n==8,"fixture_rows")
    expected=[(3,0,0),(0,3,0),(2,1,0),(0,1,2),(1,1,1),(0,3,0),(3,0,0),(3,0,0)]
    for q,(unwritten,direct_unknown,template_unknown) in zip(rows.values(),expected,strict=True):
        e=zero();e.update(BIND_CALLS=1,BIND_SETS=1,BIND_SLOTS=5,KNOWN_ENABLED=1,KNOWN_DISABLED=1,UNKNOWN_ANISO=3,ROUTE_IMMUTABLE=2,ROUTE_UNWRITTEN=unwritten,ROUTE_DIRECT_UNKNOWN=direct_unknown,ROUTE_TEMPLATE_UNKNOWN=template_unknown)
        need(q==e,"fixture_exact")
    print("GT_SH_QUALITY_SAMPLER_WINDOW_NATIVE_PREFLIGHT_PASS=8")
def actual(root,quality,prior,out):
    rows,n=read(root);need(len(rows)==144,"frame_count")
    q=json.loads(quality.read_text());old=json.loads(prior.read_text())
    need(old["run"]==48177523006 and old["actual_observed"],"prior_run")
    need(q["frames"]==36 and q["arms"]==12 and q["bit_exact_repeat_vectors"]==q["bit_exact_restore_vectors"]==147456,"pixel_replay")
    p=old["observed"]
    compare=("changed_frames","rgb_changed_frames","rgba_changed","rgb_changed","coverage_added","coverage_removed","changed_coverage_outside_geometry","max_quality_intervention_error","original_quality_histogram")
    exact=all(q[k]==p[k] for k in compare)
    phases={t:zero() for t in TAGS};observed=dict.fromkeys(TAGS,0)
    for k,row in rows.items():
        tag=k.split("-",4)[4];add(phases[tag],row);observed[tag]+=int(row["BIND_CALLS"]>0)
    need(sum(observed.values())>0,"no_bind_observation")
    paired=changed=restored=repeat=0
    for w,b,a,s in itertools.product(range(3),range(1,3),range(2),range(3)):
        f,g,h,j=[rows[key(w,b,a,s,t)] for t in TAGS]
        if all(x["BIND_CALLS"]>0 for x in (f,g,h,j)):
            paired+=1
            changed+=int(f["KNOWN_ENABLED"]!=g["KNOWN_ENABLED"])
            repeat+=int(g["KNOWN_ENABLED"]==h["KNOWN_ENABLED"])
            restored+=int(f["KNOWN_ENABLED"]==j["KNOWN_ENABLED"])
    result=dict(scope="original_derived_quality_temporal_sampler_recording_windows",windows=144,frames=36,private_counter_rows=n,windows_with_ordinary_bind=observed,phase_aggregate=phases,complete_recording_window_observation=sum(observed.values())==144,fully_observed_frame_quads=paired,known_enabled_count_changed_frames=changed,known_enabled_count_repeat_frames=repeat,known_enabled_count_restore_frames=restored,prior_quality_effect_exact=exact,prior_quality_pixel_result_replayed=True,original_source_acquired=True,recording_only=True,temporal_window_not_per_draw=True,original_direct_payload_read=False,template_payload_read=False,original_resource_binding_verified=False,original_output_causality_verified=False,original_identifiers_exported=False,original_payload_exported=False,game_render_verified=False,production=False,device=False,XAPK=False)
    with out.open("x") as f:json.dump(result,f,sort_keys=True)
    print("GT_SH_ORIGINAL_QUALITY_SAMPLER_WINDOWS "+json.dumps(result,sort_keys=True))
class Controls(unittest.TestCase):
    def make(self,root):
        ks=keys(True)
        for k in ks:(root/(k+".done")).write_bytes(b"\x01")
        x=zero();x.update(BIND_CALLS=1,BIND_SETS=1,BIND_SLOTS=1,ROUTE_UNWRITTEN=1,UNKNOWN_ANISO=1)
        lines=[k+" "+" ".join(str(x[v]) for v in K)+"\n" for k in ks]
        (root/"events.tsv").write_text("".join(lines));return lines
    def test_population(self):self.assertEqual(len(keys(False)),144)
    def test_read(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);self.make(r);self.assertEqual(read(r,True)[1],8)
    def test_missing(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);self.make(r);(r/(keys(True)[0]+".done")).unlink()
            with self.assertRaises(ValueError):read(r,True)
    def test_reorder(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);lines=self.make(r);(r/"events.tsv").write_text("".join(reversed(lines)))
            with self.assertRaises(ValueError):read(r,True)
    def test_privacy(self):
        x=zero();x.update(DIRECT_SLOTS=1)
        with self.assertRaises(ValueError):check(x)
    def test_unknown_partition(self):
        x=zero();x.update(BIND_SLOTS=1)
        with self.assertRaises(ValueError):check(x)
    def test_error(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);self.make(r);(r/"window-error").write_bytes(b"1")
            with self.assertRaises(ValueError):read(r,True)
    def test_extra(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);lines=self.make(r);(r/"events.tsv").write_text("bad "+lines[0])
            with self.assertRaises(ValueError):read(r,True)
if __name__=="__main__":
    mode,*args=sys.argv[1:]
    if mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_QUALITY_SAMPLER_WINDOW_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    if mode=="authored":assert len(args)==1;authored(Path(args[0]))
    elif mode=="actual":assert len(args)==4;actual(*map(Path,args))
    else:raise ValueError("mode")

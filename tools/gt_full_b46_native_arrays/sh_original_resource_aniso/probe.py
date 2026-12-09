"""Isolated texture-local anisotropy A/B/A. No original descriptor payload or identifiers."""
import argparse,json,re,struct,tempfile,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.priority_native_sh_pass0_target_swap import pixels,same,N
from tools.gt_full_b46_native_arrays.sh_original_quality_aba.probe import meta
ACT=Path("clients/GT/sessions/20261209-sh-original-quality-sampler-windows-actual-48190996394.json")
def need(ok,code):
    if not ok:raise ValueError(code)
def once(s,a,b):
    need(s.count(a)==1,"patch_anchor");return s.replace(a,b,1)
def patch(s,inc):
    need("SHResourceAnisoProbe(" not in s and inc.count("static void SHResourceAnisoProbe(")==1,"patch_identity")
    s=once(s,"    static int SHQualityWitness=-1;",inc+"\n    static int SHQualityWitness=-1;")
    s=once(s,"bool Stable()=>cam.targetTexture==rt&&","bool Stable(bool ignoreAniso=false)=>cam.targetTexture==rt&&")
    s=once(s,"SHQualityTexState(textures[i])==states[i]","(ignoreAniso?SHResourceOtherState(textures[i])==string.Join(\"|\",states[i].Split('|').Where((v,j)=>j!=1).ToArray()):SHQualityTexState(textures[i])==states[i])")
    a='                f.Write(string.Join(" ",new[]{(int)original,(int)alternate,names.Length,bound,point,linear,trilinear,other,aniso0,aniso1,anisoHigh}.Select(x=>x.ToString(System.Globalization.CultureInfo.InvariantCulture))));'
    return once(s,a,a+"\n            SHResourceAnisoProbe(cam,a,b,native,read,band,arm,step,textures,()=>Stable(),()=>Stable(true));")
def diff(a,b,n=4):
    return sum(not same(x,y,n) for x,y in zip(a,b,strict=True))
def read_frame(root,qroot,w,arm):
    key=f"{w}-{arm}";qkey=f"{w}-1-{arm}-0"
    mpath=root/(key+"-done.txt")
    need(mpath.is_file() and not mpath.is_symlink() and 0<mpath.stat().st_size<=16,"marker")
    m=mpath.read_text();need(re.fullmatch(r"[0-9]{1,3} [0-9]",m) is not None,"marker")
    bound,count=map(int,m.split());need(1<=count<=8 and count<=bound<=128,"population")
    qp=qroot/(qkey+"-done.txt");need(qp.is_file() and not qp.is_symlink() and qp.stat().st_size<=128,"quality_marker")
    qm=meta(qp.read_text())
    need(qm[0:2]==[2,0] and qm[3]==bound and qm[8:11]==[0,bound,0],"source_levels")
    names={"enable","enable-repeat","all","all-repeat","all-restore","force-restore"}
    for i in range(count):names.update(f"{tag}-{i}" for tag in ("single","single-repeat","single-restore"))
    v={k:pixels(root/(key+"-"+k+".bin")) for k in names}
    orig={tag:pixels(qroot/(qkey+"-"+tag+".bin")) for tag in ("first","changed","clear","geometry")}
    a=v["enable"];high=v["all"];force=orig["first"];disable=orig["changed"]
    need(a[0]==v["enable-repeat"][0]==v["all-restore"][0],"enable_restore")
    need(high[0]==v["all-repeat"][0] and force[0]==v["force-restore"][0],"all_or_force_restore")
    positive=matches_high=matches_force=0;rgb=rgba=0;outside=0
    # Only count actual effects above the prior tolerance; require exact bit restoration.
    for i in range(count):
        b=v[f"single-{i}"]
        need(b[0]==v[f"single-repeat-{i}"][0] and a[0]==v[f"single-restore-{i}"][0],"single_restore")
        d=diff(a[1],b[1]);rgb+=diff(a[1],b[1],3);rgba+=d
        positive+=int(d>0);matches_high+=int(d>0 and b[0]==high[0]);matches_force+=int(d>0 and b[0]==force[0])
        outside+=sum(not same(x,z) and same(g,z) for x,z,g in zip(b[1],orig["clear"][1],orig["geometry"][1],strict=True))
    changed_high=diff(a[1],high[1]);force_diff=diff(high[1],force[1])
    expected={key+"-"+k+".bin" for k in names}|{key+"-done.txt"}
    return dict(bound=bound,count=count,positive=positive,matches_high=matches_high,matches_force=matches_force,
        rgb=rgb,rgba=rgba,outside=outside,enable_equals_disable=a[0]==disable[0],enable_equals_force=a[0]==force[0],
        all_high_changed=changed_high,all_high_equals_force=high[0]==force[0],all_high_force_difference=force_diff,raw_vectors=len(names)*N,
        exact_restore_vectors=(count+2)*N,exact_repeat_vectors=(count+2)*N),expected
def history():
    p=json.loads(ACT.read_bytes());q=p["observed"];quality=p["quality"]
    need(p["run"]==48190996394 and p["actual_observed"] and p["independent_aggregate_pass"] and p["cleanup_pass"],"prior")
    need(q["complete_recording_window_observation"] and q["fully_observed_frame_quads"]==36 and q["prior_quality_effect_exact"],"prior_windows")
    need(all(x["BIND_SLOTS"]==x["ROUTE_TEMPLATE_UNKNOWN"]==x["UNKNOWN_ANISO"]==324 for x in q["phase_aggregate"].values()),"prior_boundary")
    need(quality["texture_property_occurrence_counts"][6:9]==[0,96,0],"prior_texture_levels")
    return p
def audit(root,qroot,current):
    p=history();need(current==p["quality"],"exact_quality_replay")
    need(root.is_dir() and not root.is_symlink() and qroot.is_dir() and not qroot.is_symlink(),"root")
    records=[];expected=set()
    for w in range(3):
        for arm in range(2):
            r,n=read_frame(root,qroot,w,arm);records.append(r);expected.update(n)
    need({p.name for p in root.iterdir()}==expected,"frame_population")
    sums={k:sum(r[k] for r in records) for k in ("bound","count","positive","matches_high","matches_force","rgb","rgba","outside","all_high_changed","all_high_force_difference","raw_vectors","exact_restore_vectors","exact_repeat_vectors")}
    return dict(scope="original_derived_isolated_per_texture_aniso_discrimination",frames=6,witnesses=3,
        bound_texture_occurrences=sums["bound"],distinct_resource_trials=sums["count"],positive_resource_trials=sums["positive"],
        affected_frames=sum(r["positive"]>0 for r in records),single_matches_all_high_trials=sums["matches_high"],
        single_matches_force_trials=sums["matches_force"],frames_with_single_matches_all_high=sum(r["matches_high"]>0 for r in records),
        frames_with_single_matches_force=sum(r["matches_force"]>0 for r in records),single_rgb_changed=sums["rgb"],single_rgba_changed=sums["rgba"],
        single_coverage_outside_geometry=sums["outside"],enable_equals_disable_frames=sum(r["enable_equals_disable"] for r in records),
        enable_equals_force_frames=sum(r["enable_equals_force"] for r in records),all_high_changed_frames=sum(r["all_high_changed"]>0 for r in records),
        all_high_equals_force_frames=sum(r["all_high_equals_force"] for r in records),all_high_force_difference_vectors=sums["all_high_force_difference"],
        raw_vectors=sums["raw_vectors"],exact_restore_vectors=sums["exact_restore_vectors"],exact_repeat_vectors=sums["exact_repeat_vectors"],
        exact_prior_quality_replayed=True,source_managed_levels_restored=True,source_asset_files_modified=False,
        exact_original_resource_binding_verified=False,original_descriptor_payload_read=False,original_identifiers_exported=False,
        original_payload_exported=False,game_render_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def make(self,t):
        root=Path(t)/"resource";qroot=Path(t)/"quality";root.mkdir();qroot.mkdir()
        def vec(v):return struct.pack("<4f",v,0.,0.,1.)+struct.pack("<4f",0.,0.,0.,0.)*(N-1)
        a,b,c=vec(1),vec(2),vec(0)
        for tag,data in (("enable",a),("enable-repeat",a),("all",b),("all-repeat",b),("all-restore",a),("force-restore",b),("single-0",b),("single-repeat-0",b),("single-restore-0",a)):
            (root/("0-0-"+tag+".bin")).write_bytes(data)
        (root/"0-0-done.txt").write_text("2 1")
        (qroot/"0-1-0-0-done.txt").write_text("2 0 2 2 0 2 0 0 0 2 0")
        for tag,data in (("first",b),("changed",a),("clear",c),("geometry",a)):(qroot/("0-1-0-0-"+tag+".bin")).write_bytes(data)
        return root,qroot
    def test_history(self):history()
    def test_frame(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=self.make(t);q,_=read_frame(a,b,0,0)
            self.assertEqual((q["bound"],q["count"],q["positive"],q["matches_force"],q["matches_high"]),(2,1,1,1,1))
            self.assertTrue(q["enable_equals_disable"] and q["all_high_equals_force"])
    def test_no_effect(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=self.make(t);data=(a/"0-0-enable.bin").read_bytes()
            for tag in ("single-0","single-repeat-0"):(a/("0-0-"+tag+".bin")).write_bytes(data)
            self.assertEqual(read_frame(a,b,0,0)[0]["positive"],0)
    def reject(self,tag):
        with tempfile.TemporaryDirectory() as t:
            a,b=self.make(t);p=a/("0-0-"+tag+".bin");p.write_bytes(struct.pack("<f",99.)+p.read_bytes()[4:])
            with self.assertRaises(ValueError):read_frame(a,b,0,0)
    def test_single_restore(self):self.reject("single-restore-0")
    def test_single_repeat(self):self.reject("single-repeat-0")
    def test_all_restore(self):self.reject("all-restore")
    def test_force_restore(self):self.reject("force-restore")
    def test_alias_count(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=self.make(t);(a/"0-0-done.txt").write_text("2 3")
            with self.assertRaises(ValueError):read_frame(a,b,0,0)
    def test_wrong_source_levels(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=self.make(t);(b/"0-1-0-0-done.txt").write_text("2 0 2 2 0 2 0 0 0 1 1")
            with self.assertRaises(ValueError):read_frame(a,b,0,0)
    def test_composed_patch(self):
        from tools.gt_full_b46_native_arrays.sh_original_quality_aba.probe import patch as quality_patch, BASE
        tools=Path(BASE).parent
        src=Path(BASE).read_text()
        quality=(tools/"sh_original_quality_aba/quality.inc").read_text()
        resource=(tools/"sh_original_resource_aniso/resource.inc").read_text()
        composed=quality_patch(src,quality)
        self.assertEqual(composed.count("bool Stable()=>"),2)
        result=patch(composed,resource)
        self.assertEqual(result.count("bool Stable()=>RenderSettings.sun==sun"),1)
        self.assertEqual(result.count("bool Stable(bool ignoreAniso=false)=>cam.targetTexture==rt&&"),1)
        call="SHResourceAnisoProbe(cam,a,b,native,read,band,arm,step,textures,()=>Stable(),()=>Stable(true));"
        self.assertEqual(result.count(call),1)
        self.assertIn(call+"\n        }finally{",result)
    def test_patch_duplicate_exact_anchor(self):
        from tools.gt_full_b46_native_arrays.sh_original_quality_aba.probe import patch as quality_patch, BASE
        tools=Path(BASE).parent
        composed=quality_patch(Path(BASE).read_text(),(tools/"sh_original_quality_aba/quality.inc").read_text())
        resource=(tools/"sh_original_resource_aniso/resource.inc").read_text()
        with self.assertRaisesRegex(ValueError,"patch_anchor"):
            patch(composed+"\nbool Stable()=>cam.targetTexture==rt&&",resource)
    def test_patch_reject(self):
        with self.assertRaises(ValueError):patch("","static void SHResourceAnisoProbe(")
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("selftest","patch","audit"));a.add_argument("args",nargs="*");q=a.parse_args()
    if q.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_RESOURCE_ANISO_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        history()
        if q.mode=="patch":
            src,dst,inc=map(Path,q.args);dst.write_text(patch(src.read_text(),inc.read_text()));return 0
        raw,qualityraw,quality,out=map(Path,q.args);r=audit(raw,qualityraw,json.loads(quality.read_bytes()))
        with out.open("x") as f:json.dump(r,f,sort_keys=True)
        print("GT_SH_ORIGINAL_RESOURCE_ANISO "+json.dumps(r,sort_keys=True));return 0
    except (ValueError,OSError,KeyError,TypeError) as e:
        code=str(e);print("GT_SH_ORIGINAL_RESOURCE_ANISO_INCONCLUSIVE="+(code if code.isidentifier() else "other"));return 2
if __name__=="__main__":raise SystemExit(main())

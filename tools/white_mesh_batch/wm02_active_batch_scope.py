"""Bounded active WM02 representative batch: 56 renderers, 12 mesh/material pairs.
The historical successful renderer is excluded from new trial candidates.
Only seal new packets after same-export geometry, ancestry, texture semantics
and pointer closure. No production or original whole-game repair admission.
"""
import argparse,contextlib,json,shutil,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm02_active_source_import as active
from tools.white_mesh_batch import wm02_active_bundle_aba_contract as contract
from tools.white_mesh_batch import wm02_guest_route_transport as route
from tools.white_mesh_batch import wm02_active_guest_transport as guest

need=active.need;load=active.load;sha=active.sha
ROOT=Path("wm02-active-batch-private")
REFERENCE=Path("wm02-active-batch-reference")
REFERENCE_PROJECT=Path("wm02-active-batch-reference-project")
STATUS="PREPARED_WM02_ACTIVE_REPRESENTATIVE_BATCH"
GOOD={"RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH"}
MAX_COORDINATES=64*1024**2
MAX_PACKET_BYTES=2*1024**3

def history():
    route.actual_raster_history()
    q=load(Path("clients/WHITE_MESH/actual-48339450856.json"))["stage_observation"]
    need(q["wm02_same_export_candidate_resource_geometry_exact"] and q["wm02_full_texture_closure_verified"])
    need(q["wm02_active_ancestry_census"]["source_active"]==56 and q["wm02_active_ancestry_census"]["exact_reduced_pairs"]==12)
    need(q["wm02_active_pixel_selection"]["textures_measured"]==3 and q["wm02_active_pixel_selection"]["top_coordinate_budget_charged"]==6291456)
    return q

def representative_plan(ready,selected,ranked,chosen):
    groups=defaultdict(list)
    for rk in selected:
        mk,_,mat=ready[rk];groups[(mk,mat)].append(rk)
    need(len(selected)==56 and len(groups)==12 and len({m for _,m in groups})==7 and len({k for k,_ in groups})==12)
    mat,rk=chosen;need(rk in selected and ready[rk][2]==mat)
    prior=(ready[rk][0],mat)
    rank={m:i for i,(m,_,_) in enumerate(ranked)}
    need(len(rank)==7 and set(rank)=={m for _,m in groups})
    others=sorted((p for p in groups if p!=prior),key=lambda p:(rank[p[1]],-len(groups[p]),p))
    keys=[prior,*others];rows=[]
    for i,k in enumerate(keys):
        ids=sorted(groups[k]);r=rk if i==0 else ids[0]
        need(r in ids)
        rows.append(dict(ordinal=i,mesh=k[0],material=k[1],renderer=r,represented_renderers=len(ids)))
    need(len(rows)==12 and sum(x["represented_renderers"] for x in rows)==56 and len({x["renderer"] for x in rows})==12)
    return rows

def measure_textures(material_order,refs,dimensions,initial,measure,*,budget=MAX_COORDINATES):
    tested=dict(initial);need(set(tested)<=set(dimensions) and all(v in GOOD for v in tested.values()))
    charged=sum(dimensions[k] for k in tested)
    need(type(budget) is int and 0<charged<=budget<=MAX_COORDINATES)
    result={}
    for mat in material_order:
        wanted=refs[mat];need(bool(wanted) and wanted<=set(dimensions))
        missing=wanted-set(tested)
        extra=sum(dimensions[k] for k in missing)
        if charged+extra>budget:
            result[mat]="budget_deferred";continue
        for k in sorted(missing):
            label=measure(k);tested[k]=label if label in GOOD else "unproved_or_mismatch"
            charged+=dimensions[k]
        result[mat]="top_pixels_exact" if all(tested[k] in GOOD for k in wanted) else "texture_unproved"
    need(charged==sum(dimensions[k] for k in tested) and charged<=budget)
    return result,tested,charged

def observe(source,new_source,project,w,t,ready,exact,refs,weights,o,run,chains,selected,ix,ranked,all_trace,texture_ix,tested,chosen):
    historical=history()
    for k in ("wm02_active_ancestry_census","wm02_active_pixel_selection","wm02_active_packet_depth","wm02_active_packet_texture_count","wm02_active_packet_files","wm02_active_packet_retained_documents"):
        need(o[k]==historical[k])
    need(not ROOT.exists());ROOT.mkdir(mode=0o700)
    rows=representative_plan(ready,selected,ranked,chosen)
    mats=list(dict.fromkeys(x["material"] for x in rows));keys=set().union(*(refs[k] for k in mats));dimensions={}
    need(len(mats)==7 and 3<=len(keys)<=21 and set(all_trace)=={(28,*k) for k in keys})
    for k in sorted(keys):
        tr=new_source.obj(k,"Texture2D").read_typetree(check_read=False)
        width,height=tr["m_Width"],tr["m_Height"]
        need(type(width) is int and type(height) is int and 0<width*height<=MAX_COORDINATES)
        dimensions[k]=width*height
    def measure(k):
        try:
            fid,g,kind=all_trace[(28,*k)];need(fid==2800000 and str(kind)=="3")
            path,meta=texture_ix[g];need(path.suffix.lower()==".png")
            q=active.tx.resources.texture_check(new_source,k,path,meta,fid,int(kind),semantic_observation=True)
            return q["source_declared_export_semantics"]["status"]
        except Exception:return "unproved_or_mismatch"
    labels,measured,charged=measure_textures(mats,refs,dimensions,tested,measure)
    need(labels[chosen[0]]=="top_pixels_exact")
    base=contract.packet_oracle(REFERENCE,o["wm02_active_packet_input_sha256"])
    bp=base["packet"];need(bp["run_id"]==run)
    expected_shader=(bp["shader_guid"],bp["shader_id"],base["shader_name"])
    private_rows=[];safe_rows=[];total=0
    for row in rows:
        i=row["ordinal"];mat=row["material"];rk=row["renderer"]
        status="historical_representative" if i==0 else labels[mat]
        observation=dict(ordinal=i,represented_renderers=row["represented_renderers"],depth=len(chains[rk]["chain"]),material_rank=mats.index(mat),
            source_top_pixels_exact=labels[mat]=="top_pixels_exact",status=status)
        private=dict(row)
        if i==0:
            private.update(status=status,input_sha256=o["wm02_active_packet_input_sha256"])
        elif status=="top_pixels_exact":
            private_root=ROOT/("case-%02d"%i);editor_root=ROOT/("project-%02d"%i)
            p={}
            try:
                active.seal_selected(source,project,w,exact,refs,chains,selected,ix,all_trace,texture_ix,(mat,rk),p,run,private=private_root,editor_project=editor_root)
                oracle=contract.packet_oracle(private_root,p["wm02_active_packet_input_sha256"]);q=oracle["packet"]
                need((q["shader_guid"],q["shader_id"],oracle["shader_name"])==expected_shader and q["run_id"]==run)
                need(len(q["slots"])==5 and len({(x["guid"],x["file_id"]) for x in q["slots"] if x["file_id"]})==len(refs[mat]))
                size=sum((private_root/"payload"/x["path"]).stat().st_size for x in q["files"])
                if total+size>MAX_PACKET_BYTES:raise ValueError("packet_budget")
                total+=size
                private.update(status="packet_ready",input_sha256=p["wm02_active_packet_input_sha256"],packet_bytes=size)
                observation.update(status="packet_ready",slots=len(q["slots"]),textures=len(refs[mat]),files=len(q["files"]),documents=q["retained_documents"])
            except Exception as e:
                for d in (private_root,editor_root):
                    if d.exists():shutil.rmtree(d)
                private.update(status="packet_unproved")
                observation.update(status="packet_unproved",failure_type=type(e).__name__)
        else:private.update(status=status)
        private_rows.append(private);safe_rows.append(observation)
    need(len(safe_rows)==12 and safe_rows[0]["status"]=="historical_representative")
    ready_rows=[x for x in safe_rows if x["status"]=="packet_ready"]
    need(total<=MAX_PACKET_BYTES and sum(x["represented_renderers"] for x in safe_rows)==56)
    (ROOT/"batch-input.json").write_text(json.dumps(dict(run_id=run,rows=private_rows),sort_keys=True)+"\n")
    o.update(wm02_active_batch_staged=True,wm02_active_batch_run_id=run,wm02_active_batch_pairs=12,wm02_active_batch_active_renderers=56,
        wm02_active_batch_materials=7,wm02_active_batch_prior_representatives=1,wm02_active_batch_new_packets=len(ready_rows),
        wm02_active_batch_new_represented_renderers=sum(x["represented_renderers"] for x in ready_rows),
        wm02_active_batch_packet_bytes=total,wm02_active_batch_top_coordinates=charged,wm02_active_batch_texture_results=dict(Counter(measured.values())),
        wm02_active_batch_material_results=dict(Counter(labels.values())),wm02_active_batch_cases=safe_rows,
        wm02_active_batch_input_sha256=sha((ROOT/"batch-input.json").read_bytes()),wm02_active_batch_actual_unity_bundles=0,
        wm02_active_batch_actual_guest_draws=0,wm02_active_batch_full_game_verified=False)

def control_history():
    history()
    p=load(Path("clients/WHITE_MESH/actual-48350031630.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48350031630,148467693788,"b78f430e227d81f2996f2097a5cb80b1c5c0c29d","success",7,4))
    need(p["cleanup_success"] and q["status"]=="AUTHORED_WM02_ACTIVE_BATCH_SCOPE_CONTROLS" and q["errors"]==q["failures"]==0 and q["controls"]==4 and q["actual_new_scene_packets"]==0)

def stage(run,*,baseline_hook=None,status=STATUS,marker="WM02_ACTIVE_BATCH_SCOPE"):
    control_history()
    def packet(*args):
        old=(active.PRIVATE,active.PROJECT)
        try:
            active.PRIVATE,active.PROJECT=REFERENCE,REFERENCE_PROJECT
            active.seal_packet(*args,run,cohort_hook=observe)
        finally:active.PRIVATE,active.PROJECT=old
    return active.joint.resources.main(baseline_hook=baseline_hook,integrated_hook=lambda *xs:active.joint.observe(*xs,packet_hook=packet),status=status,marker=marker)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        # 12 distinct mesh/material pairs, 56 renderers, 7 materials;
        # ensure the already proven renderer is excluded even when not first.
        ready={};selected={};groups=defaultdict(list)
        for i in range(56):
            mesh=i%12;mat=mesh%7;ready[i]=(mesh,i,mat);selected[i]=None;groups[mat].append(i)
        ranked=[(m,ks,1) for m,ks in sorted(groups.items())]
        return ready,selected,ranked,(0,12)
    def test_exact_pair_partition_and_exclusion(self):
        a,b,c,d=self.fixture();rows=representative_plan(a,b,c,d)
        self.assertEqual(len(rows),12);self.assertEqual(rows[0]["renderer"],12)
        self.assertEqual(sum(x["represented_renderers"] for x in rows),56)
        self.assertNotIn(0,[x["mesh"] for x in rows[1:]])
        b.pop(55)
        with self.assertRaises(ValueError):representative_plan(a,b,c,d)
    def test_unique_texture_budget_and_reuse(self):
        refs={0:{1,2},1:{2,3},2:{4},3:{2}}
        labels,seen,n=measure_textures([0,1,2,3],refs,{1:3,2:3,3:3,4:7},{1:"RAW_MATCH"},lambda k:"RAW_MATCH",budget=10)
        self.assertEqual(n,9);self.assertEqual(len(seen),3);self.assertEqual(labels,{0:"top_pixels_exact",1:"top_pixels_exact",2:"budget_deferred",3:"top_pixels_exact"})
    def test_mismatch_never_admitted(self):
        labels,seen,n=measure_textures([0,1],{0:{1,2},1:{2}},{1:3,2:3},{1:"RAW_MATCH"},lambda k:"MISMATCH",budget=6)
        self.assertEqual(labels,{0:"texture_unproved",1:"texture_unproved"});self.assertEqual(n,6)
        with self.assertRaises(ValueError):measure_textures([0],{0:{1}},{1:5},{1:"RAW_MATCH"},lambda k:"RAW_MATCH",budget=4)

def main():
    import sys
    if "--manifest" in sys.argv:return stage(sys.argv[sys.argv.index("--run-id")+1])
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=dict(status="AUTHORED_WM02_ACTIVE_BATCH_SCOPE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_new_scene_packets=0,actual_guest_draw=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_ACTIVE_BATCH_SCOPE_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())

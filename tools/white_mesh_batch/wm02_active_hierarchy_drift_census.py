"""WM02 active ancestry drift census, no extra stream providers.

Reproduce the 180 inline candidates and 56 active source chains. Explain
strict float32 failures without waiving nonzero local or world differences.
Only bit equality or signed-zero-only with numerically exact matrices may
be a bounded reduced-scene candidate. No textures, Unity, guest or game proof.
"""
import gc,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm02_active_source_import as active
from tools.white_mesh_batch import wm01_preserved_consumer_hierarchy_gap as gap
from tools.white_mesh_batch import wm01_preserved_consumer_scene_import as old_admission

geom=active.geom;base=active.base;hier=active.hier;need=active.need;load=active.load
STATUS="OBSERVED_WM02_ACTIVE_HIERARCHY_DRIFT_CENSUS"

def history():
    active.history()
    p=load(Path("clients/WHITE_MESH/actual-48317775076.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48317775076,148351729021,"df739986a5ef4da9aff5563ca8b60d7c4b6ed6de","failure",16,14))
    need(p["cleanup_success"] and p["failed_steps"]==[11] and 12 in p["skipped_steps"] and 13 in p["skipped_steps"])
    need(q["status"]=="INCONCLUSIVE" and q["phase"]=="wm02_active_candidate_top_texture_semantics")
    need(q["wm02_active_ancestry_census"]["results"]=={"transform_drift":56} and q["wm02_active_ancestry_census"]["source_trs_unproved"]==0)
    need(q["wm02_active_ancestry_census"]["exact_reduced_pairs"]==0 and not q["wm02_active_pixel_selection"]["selected"])
    need(q["wm02_same_export_candidate_resource_geometry_exact"] and not q["white_mesh_repair_verified"])
    return q

def classify(src,exp):
    # Depth/layer/activity are non-negotiable, not float encoding issues.
    if len(src["chain"])!=len(exp["chain"]):
        return "depth_mismatch",None
    if not all(a is True for a,_ in exp["chain"]):
        return "export_inactive",None
    if src["layer"]!=exp["layer"]:
        return "layer_mismatch",None
    old=hier.compare(src,exp);detail=gap.classify(src,exp,old)
    if old_admission.zero_only(detail):
        return ("bit_exact" if detail["strict_hierarchy_exact"] else "signed_zero_only_exact_matrices"),detail
    # Never admit one-ULP, normalized quaternion, or approximate matrices.
    if detail["world_matrix"] is None:return "world_unproved",detail
    if not detail["world_matrix"]["within_prior_tolerance"]:return "world_outside_tolerance",detail
    if not detail["all_local_matrices_within_prior_tolerance"]:return "local_matrix_outside_tolerance",detail
    return "nonzero_or_nonidentical_matrix_difference",detail

def external_exact(external,material,mesh):
    fid,g,k=material;mg,mf=mesh
    return ({(g,fid),(mg,mf)}=={x[:2] for x in external}
            and all(x==(g,fid,int(k)) or (x[:2]==(mg,mf) and x[2] in (2,3)) for x in external))

def measure(project,t,ready,exact,chains):
    keys=set(chains)|{ready[k][1] for k in chains}|{(43,*ready[k][0]) for k in chains}
    traced=geom.unique_traces(t,keys);need(set(traced)==keys)
    ix=geom.tx.resources.file_index(project,{v[0] for v in traced.values()})
    groups=defaultdict(list)
    for rk in chains:groups[traced[rk][0]].append(rk)
    result=Counter();vec=defaultdict(Counter);depth=Counter();matrix=Counter();reduction=Counter()
    strict_pairs=set();zero_pairs=set();eligible=set();total=0
    for owner,ks in sorted(groups.items()):
        try:
            path=ix[owner][0];need(path.suffix.lower() in (".unity",".prefab",".asset"))
            raw=geom.bounded_read(path,active.MAX_YAML-total);total+=len(raw);d=hier.SceneDocs(raw)
        except Exception:result["scene_unproved"]+=len(ks);continue
        for rk in sorted(ks):
            rr=traced[rk];ff=traced[ready[rk][1]];mm=traced[(43,*ready[rk][0])]
            try:
                need(rr[0]==ff[0]==owner)
                cls,strip,lo,hi=d.rows[rr[1]];need(cls==23 and not strip and hi-lo<=4*1024**2)
                r=active.strict_mapping(d.text[lo:hi]);need(set(r)=={"MeshRenderer"})
                go=hier.local_id(r["MeshRenderer"]["m_GameObject"])
                exp=d.ancestry(go,rr[1],ff[1]);src=chains[rk]
                depth[(len(src["chain"]),len(exp["chain"]))]+=1
                label,q=classify(src,exp)
            except Exception:result["hierarchy_unproved"]+=1;continue
            result[label]+=1
            if q is not None:
                matrix["detail_measured"]+=1
                for field,classes in q["vector_classes"].items():vec[field].update(classes)
                matrix["all_local_within_prior_tolerance"]+=q["all_local_matrices_within_prior_tolerance"]
                matrix["all_local_numeric_exact"]+=all(x["local_matrix_max_absolute_error"]==0 for x in q["levels"])
                world=q["world_matrix"]
                if world is not None:
                    matrix["world_measured"]+=1
                    matrix["world_within_prior_tolerance"]+=world["within_prior_tolerance"]
                    matrix["world_numeric_exact"]+=world["exact_components"]==16 and world["max_absolute_error"]==0
            pair=(ready[rk][0],ready[rk][2])
            if label=="bit_exact":strict_pairs.add(pair)
            elif label=="signed_zero_only_exact_matrices":zero_pairs.add(pair)
            else:continue
            try:
                subset,obs,external,cut=active.stage.reduce_scene(raw,go,rr[1],ff[1],expected_depth=len(src["chain"]),documents=d)
                need(obs==exp and external_exact(external,exact[ready[rk][2]],mm))
                need(cut["scene_documents"]==2*len(src["chain"])+2 and cut["renderer_filter_yaml_exact"])
                reduction["closed"]+=1;eligible.add(rk)
            except Exception:reduction["unproved"]+=1
        del raw,d;gc.collect()
    need(sum(result.values())==len(chains)==56 and total<=active.MAX_YAML)
    need(sum(reduction.values())==result["bit_exact"]+result["signed_zero_only_exact_matrices"])
    need(sum(sum(v.values()) for v in vec.values())%3==0)
    pairs={(ready[k][0],ready[k][2]) for k in eligible}
    return dict(source_active=56,results=dict(result),depth_pairs=[dict(source=a,exported=b,count=n) for (a,b),n in sorted(depth.items())],
        local_vector_classes={k:dict(v) for k,v in sorted(vec.items())},matrix_results=dict(matrix),
        strict_distinct_pairs=len(strict_pairs),signed_zero_only_distinct_pairs=len(zero_pairs),reduction_results=dict(reduction),
        eligible_reduced_renderers=len(eligible),eligible_reduced_pairs=len(pairs),eligible_reduced_materials=len({p[1] for p in pairs}),
        eligible_reduced_meshes=len({p[0] for p in pairs}),yaml_bytes_read=total,
        independent_ancestor_source_id_trace=False,nonzero_difference_admitted=False,source_texture_closure_same_export=False,
        actual_unity_import=False,actual_guest_draw=False)

def observe(source,project,w,t,hits,links,descriptors,admitted,exact,o):
    previous=history()
    geom.observe(source,project,w,t,hits,links,descriptors,admitted,exact,o)
    need(active.joint.strict_candidate_gate(o["wm02_candidate_geometry_gate"]))
    ready=geom.candidates(hits,links,descriptors,admitted)
    o["phase"]="wm02_active_source_chains"
    chains,c=active.active_source_chains(source,ready)
    need((c["active"],c["inactive"],c["unproved"],c["active_trs_unproved"],len(chains))==(56,124,0,0,56))
    o["phase"]="wm02_active_export_transform_discriminator"
    o["wm02_active_hierarchy_drift_census"]=measure(project,t,ready,exact,chains)
    o.update(wm02_active_hierarchy_drift_measurement_complete=True,wm02_additional_texture_providers_acquired=0,
        wm02_source_scope_expanded=False,wm02_candidate_runtime_ready=False,wm02_candidate_draw_verified=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        src,raw=hier.Controls().fixture();exp=hier.SceneDocs(raw).ancestry(1,3,4);return src,exp
    def test_strict_and_signed_zero(self):
        src,exp=self.fixture();self.assertEqual(classify(src,exp)[0],"bit_exact")
        exp["chain"][0][1]["m_LocalPosition"]["y"]=-0.
        self.assertEqual(classify(src,exp)[0],"signed_zero_only_exact_matrices")
    def test_nonzero_never_admitted(self):
        src,exp=self.fixture();exp["chain"][0][1]["m_LocalPosition"]["y"]=1e-8
        self.assertEqual(classify(src,exp)[0],"nonzero_or_nonidentical_matrix_difference")
        exp["chain"][0][1]["m_LocalPosition"]["y"]=1.
        self.assertEqual(classify(src,exp)[0],"world_outside_tolerance")
    def test_structure_and_activity_not_float(self):
        src,exp=self.fixture();exp["layer"]+=1
        self.assertEqual(classify(src,exp)[0],"layer_mismatch")
        exp["chain"][0]=(False,exp["chain"][0][1])
        self.assertEqual(classify(src,exp)[0],"export_inactive")
        exp["chain"].pop()
        self.assertEqual(classify(src,exp)[0],"depth_mismatch")
    def test_external_closure(self):
        g,m="1"*32,"2"*32;mat=(2100000,g,"2");mesh=(m,4300000)
        self.assertTrue(external_exact({(g,2100000,2),(m,4300000,2)},mat,mesh))
        self.assertFalse(external_exact({(g,2100000,3),(m,4300000,2)},mat,mesh))
        self.assertFalse(external_exact({(g,2100000,2),(m,4300000,2),("3"*32,1,2)},mat,mesh))

if __name__=="__main__":
    history()
    raise SystemExit(base.main(candidate_hook=observe,status=STATUS,marker="WM02_ACTIVE_HIERARCHY_DRIFT_CENSUS"))

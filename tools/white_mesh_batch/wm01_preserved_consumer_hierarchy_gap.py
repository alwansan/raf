"""Explain fifth scene hierarchy gaps without weakening strict admission.
Measure float32 drift, orientation equivalence, local/world matrix tolerance
and available independent ancestor lineage. No private coordinates published.
"""
import argparse,json,math,struct,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_preserved_consumer_scene_scope as scope
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_scene_export_hierarchy as hier

need=tx.need;load=tx.load;draw=hier.draw
FIELDS=hier.FIELDS
CLASSES={"m_LocalPosition":"position","m_LocalRotation":"rotation","m_LocalScale":"scale"}

def history():
    scope.history()
    p=load(Path("clients/WHITE_MESH/actual-48011250902.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(48011250902,147289461357,"56465ca16f55075c4e54af26613d49ce0e03b73b","success",16,52))
    need(q["status"]=="OBSERVED_PRESERVED_CONSUMER_BOUNDED_SCENE_SCOPE" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need(q["mesh_geometry_exact"]==q["ordered_material_graphs_exact"]==q["reduced_scene_closure_exact"]==3 and q["hierarchy_exact"]==q["single_material_scene_ready"]==0 and not q["scene_packet_ready"])
    need([r["local_trs_vectors_exact"] for r in q["renderer_rows"]]==[21,21,16] and [r["local_trs_vectors_expected"] for r in q["renderer_rows"]]==[24,24,21])
    need(q["fifth_material"]["material_saved_values_and_texture_edges_exact"] and q["fifth_material"]["texture_top_exact"]==4 and q["mesh_missing_provider_count"]==q["fifth_material"]["texture_missing_provider_count"]==0)

def bits(x):return struct.unpack("<I",struct.pack("<f",x))[0]
def monotone(x):
    n=bits(x)
    return 0x80000000-(n&0x7fffffff) if n&0x80000000 else 0x80000000+n
def vector_class(a,b,rotation=False):
    need(len(a)==len(b) and all(math.isfinite(x) for x in a+b))
    if all(bits(x)==bits(y) for x,y in zip(a,b,strict=True)):return "bit_exact"
    if all(x==y for x,y in zip(a,b,strict=True)):return "signed_zero_only"
    if rotation and all(x==-y for x,y in zip(a,b,strict=True)):return "quaternion_sign_only"
    if all(abs(monotone(x)-monotone(y))<=1 for x,y in zip(a,b,strict=True)):return "one_ulp"
    if all(abs(monotone(x)-monotone(y))<=4 for x,y in zip(a,b,strict=True)):return "up_to_four_ulp"
    if all(math.isclose(x,y,rel_tol=1e-6,abs_tol=1e-5) for x,y in zip(a,b,strict=True)):return "within_numeric_tolerance"
    if rotation:
        na=math.sqrt(sum(x*x for x in a));nb=math.sqrt(sum(x*x for x in b));need(na>1e-12 and nb>1e-12)
        ua=tuple(x/na for x in a);ub=tuple(x/nb for x in b)
        if any(all(math.isclose(x,sign*y,rel_tol=1e-6,abs_tol=1e-6) for x,y in zip(ua,ub,strict=True)) for sign in (1,-1)):return "normalized_rotation_equivalent"
    return "outside_local_numeric_tolerance"

def matrix_gap(a,b):
    need(len(a)==len(b)==16 and all(math.isfinite(x) for x in a+b))
    ds=[abs(x-y) for x,y in zip(a,b,strict=True)]
    return dict(exact_components=sum(x==y for x,y in zip(a,b,strict=True)),within_prior_tolerance=all(math.isclose(x,y,rel_tol=1e-6,abs_tol=1e-5) for x,y in zip(a,b,strict=True)),outside_prior_tolerance=sum(not math.isclose(x,y,rel_tol=1e-6,abs_tol=1e-5) for x,y in zip(a,b,strict=True)),max_absolute_error=max(ds),max_translation_error=max(ds[i] for i in (3,7,11)),max_linear_error=max(ds[i] for i in (0,1,2,4,5,6,8,9,10)))

def classify(orig,h,old):
    sc,ec=orig["chain"],h["chain"];need(len(sc)==len(ec) and bool(sc))
    fields={label:Counter() for label in CLASSES.values()};levels=[];exact=0
    for depth,(a,(active,b)) in enumerate(zip(sc,ec,strict=True)):
        cc={}
        for f,keys in FIELDS:
            va=tuple(a[f][k] for k in keys);vb=tuple(b[f][k] for k in keys)
            c=vector_class(va,vb,f=="m_LocalRotation");fields[CLASSES[f]][c]+=1
            cc[CLASSES[f]]=c;exact+=c=="bit_exact"
        m=matrix_gap(draw.matrix(a),draw.matrix(b))
        levels.append(dict(depth_from_renderer=depth,active=active,vector_classes=cc,local_matrix_within_prior_tolerance=m["within_prior_tolerance"],local_matrix_max_absolute_error=m["max_absolute_error"]))
    need(exact==old["local_trs_vectors_exact"] and len(sc)*3==old["local_trs_vectors_expected"])
    world=None
    if all(active for active,_ in ec):
        x=draw.world([(True,"",d) for d in sc]);y=draw.world([(True,"",d) for _,d in ec]);world=matrix_gap(x,y)
        need(world["within_prior_tolerance"]==old["world_matrix_within_tolerance"])
    return dict(depth_exact=old["depth_exact"],active_hierarchy_exact=old["active_hierarchy_exact"],layer_exact=old["layer_exact"],strict_hierarchy_exact=old["exported_world_transform_verified"],local_trs_vectors_exact=exact,local_trs_vectors_expected=len(sc)*3,vector_classes={k:dict(v) for k,v in fields.items()},levels=levels,all_local_matrices_within_prior_tolerance=all(r["local_matrix_within_prior_tolerance"] for r in levels),world_matrix=world,actual_unity_world_verified=False)

def ancestor_lineage(G,go,d,ego,owner,guid,t):
    # Align by the already joined renderer GameObject and reciprocal chain.
    # The position in the chain is not, by itself, proof of identity.
    pairs=[];i=G.transform_for(go);j=d.transform(ego)
    while i is not None and j:
        sg,_,_,parent,_,_=G.node(i);b=d.body(j,{4,224})
        eg=hier.local_id(b["m_GameObject"]);c=scope.kind(G.table[i])[1]
        need(c in (4,224) and d.rows[j][0] in (4,224))
        pairs.extend([((1,owner,sg),(guid,eg)),((c,owner,i),(guid,j))])
        i=parent;j=hier.local_id(b["m_Father"],True)
    need(i is None and j==0 and 0<len(pairs)<=512 and len({k for k,v in pairs})==len(pairs))
    wanted=dict(pairs);actual,stats=tx.prior.trace_targets(t,set(wanted))
    return dict(ancestor_documents_requested=len(wanted),unique_physical_trace=len(actual),exact_trace=sum(actual[k]==v for k,v in wanted.items() if k in actual),different_trace=sum(actual[k]!=v for k,v in wanted.items() if k in actual),unproved_trace=len(wanted)-len(actual),trace_classes=stats,all_independent_ancestor_identities_exact=actual==wanted)

def observe(source,chosen):
    rows=[]
    def hook(G,go,d,ego,owner,guid,t,orig,h,c):
        q=classify(orig,h,c);q["ancestor_lineage"]=ancestor_lineage(G,go,d,ego,owner,guid,t);rows.append(q)
    base=scope.observe(source,chosen,hierarchy_hook=hook)
    need(len(rows)==3 and base["mesh_geometry_exact"]==base["ordered_material_graphs_exact"]==base["reduced_scene_closure_exact"]==3 and base["hierarchy_exact"]==0 and base["inventory_unchanged"])
    need([r["local_trs_vectors_exact"] for r in rows]==[21,21,16] and [r["local_trs_vectors_expected"] for r in rows]==[24,24,21])
    counts=Counter()
    for r in rows:
        for c in r["vector_classes"].values():counts.update(c)
    need(sum(counts.values())==69 and counts["bit_exact"]==58)
    return dict(renderer_count=3,mesh_geometry_exact=3,material_graph_exact=3,reduced_scene_closure_exact=3,material_and_texture_exact=base["fifth_material"]["material_saved_values_and_texture_edges_exact"] and base["fifth_material"]["texture_top_exact"]==4,strict_hierarchy_exact=0,local_vector_classes=dict(counts),world_matrices_within_existing_tolerance=sum(r["world_matrix"] is not None and r["world_matrix"]["within_prior_tolerance"] for r in rows),all_local_matrices_within_existing_tolerance=sum(r["all_local_matrices_within_prior_tolerance"] for r in rows),rows=rows,inventory_unchanged=True,hierarchy_gate_weakened=False,scene_packet_admitted=False,preserved_consumer_admitted_for_repair=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);result["phase"]="fifth_hierarchy_discriminator"
        try:captured.update(observe(src,chosen))
        except Exception as e:result["hierarchy_failure_type"]=type(e).__name__;raise
        return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True)
        result.update(captured,status="OBSERVED_PRESERVED_CONSUMER_HIERARCHY_GAP",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_FIFTH_HIERARCHY_GAP "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_float32_distinctions(self):
        self.assertEqual(vector_class((0.,1.,2.),(-0.,1.,2.)),"signed_zero_only")
        self.assertEqual(vector_class((1.,0.,0.),(struct.unpack("<f",struct.pack("<I",bits(1.)+1))[0],0.,0.)),"one_ulp")
        self.assertEqual(vector_class((1.,0.,0.),(3.,0.,0.)),"outside_local_numeric_tolerance")
        self.assertEqual(vector_class((0.,0.,0.,1.),(0.,0.,0.,-1.),True),"quaternion_sign_only")
    def test_matrix_translation_not_rotation(self):
        a=[float(i%5==0) for i in range(16)];b=list(a);b[3]=1.
        q=matrix_gap(a,b);self.assertEqual(q["max_translation_error"],1.);self.assertEqual(q["max_linear_error"],0.);self.assertFalse(q["within_prior_tolerance"])
if __name__=="__main__":raise SystemExit(main())

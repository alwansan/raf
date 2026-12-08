"""Read-only bounded export census of the preserved fifth normal-map consumer.

Do not rewrite it. This is a decision aid for a future private replay, not
complete original-game fanout, shader execution, or installation admission.
The typed name/UV view independently corroborates the existing pointer
multiset. Only aggregate relation classes may leave the private runner.
"""
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
import yaml
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_astc_selective_binding as binding
from tools.gt_shader_fanout import audit as fanout
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
need=tx.need;load=tx.load;sha=tx.sha
REG=tx.transfer.reg

def history():
    a=load(Path("clients/WHITE_MESH/actual-47961858339.json"));q=a["observation"]
    need(a["run_id"]==47961858339 and a["job_id"]==147125983452 and a["head_sha"]=="7cf2e8bebdbd44d89604cb7300933fec80ffe172" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_BOUNDED_ORIGINAL_NORMAL_NATIVE_TRANSFER_ABA" and q["original_normal_consumer_slots"]==5 and q["material_pointer_changes"]==4 and q["bounded_material_slots_scanned"]==7454 and q["protected_existing_asset_files"]==27078 and q["material_consumer_multiset_exact"] and q["exact_rollback"] and q["other_files_unchanged"])
    need(q["full_game_fanout_verified"] is q["game_runtime"] is q["production_modified"] is False)
    b=load(Path("clients/WHITE_MESH/actual-47978034443.json"));z=b["observation"]
    need(b["run_id"]==47978034443 and b["job_id"]==147180207716 and b["head_sha"]=="6c08510372f7a99962770969996ba42c3357d3d4" and b["conclusion"]=="success")
    need(z["status"]=="OBSERVED_SAME_SOURCE_FACTORIAL_SCENE_ANDROID_BUNDLES" and z["completed_scene_bundles"]==28 and z["normal_native_scene_bindings"]==8 and z["source_shader_identity_exact"] and z["exact_rollback"])
    need(z["full_game_fanout_verified"] is z["game_runtime"] is False)

def shader_pointer(value):
    # Canonical serialized comparison only, not source graph identity.
    need(type(value) is dict and "fileID" in value and set(value)<={"fileID","guid","type"})
    f=value["fileID"];g=value.get("guid","0"*32);t=value.get("type",0)
    need(type(f) is int and -(2**63)<=f<2**63 and type(g) is str and re.fullmatch("[0-9a-fA-F]{32}",g) is not None and type(t) is int and 0<=t<=3)
    need(f!=0 or (g=="0"*32 and t==0))
    return f,g.lower(),t

def canonical_pointer(p):
    f,g,t=p
    return (f,g or "0"*32,t or 0)

def typed_hits(doc,targets):
    refs=REG.texenv(doc);parsed=yaml.load(doc,Loader=fanout.UniqueLoader)
    need(type(parsed) is dict and set(parsed)=={"Material"})
    # BaseLoader deliberately keeps all scalars as strings; use the existing
    # independent typed material reader for PPtr/UV values.
    m=tx.candidate.typed_material(doc);slots=normalize_texenvs(m["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(list(p for p,uv in slots.values())==[canonical_pointer(p) for p in refs])
    rows=[]
    for i,(name,(p,uv)) in enumerate(slots.items()):
        if p[1] not in targets:continue
        need(p[0]==2800000 and p[2]==3 and uv is not None)
        raw_shader=parsed["Material"]["m_Shader"]
        need(type(raw_shader) is dict and set(raw_shader) in ({"fileID"},{"fileID","guid","type"}))
        typed_shader=shader_pointer(m["m_Shader"])
        need(typed_shader==(fanout.integer(raw_shader["fileID"]),raw_shader.get("guid","0"*32).lower(),fanout.integer(raw_shader.get("type","0"))))
        rows.append(dict(slot_index=i,slot=name,texture_guid=p[1],pointer=p,uv=uv,shader=typed_shader))
    return rows

def classify(plan,rows):
    need([x["case_index"] for x in plan]==list(range(4)))
    selected={x["material"] for x in plan};targets={x["texture_guid"] for x in plan}
    need(len(selected)==len(targets)==4 and all(binding.guid(g) for g in targets))
    need(len(rows)==5 and len({(x["material"],x["doc_index"],x["slot_index"]) for x in rows})==5)
    need(all(x["texture_guid"] in targets and x["pointer"]==(2800000,x["texture_guid"],3) and type(x["uv"]) is tuple and len(x["uv"])==4 for x in rows))
    found=[]
    for p in plan:
        z=[x for x in rows if x["material"]==p["material"] and x["texture_guid"]==p["texture_guid"] and x["slot"]=="_BumpMap"]
        need(len(z)==1);found.append(z[0])
    extras=[x for x in rows if x not in found];need(len(extras)==1)
    extra=extras[0];i=next(i for i,p in enumerate(plan) if p["texture_guid"]==extra["texture_guid"])
    paired=found[i]
    # No path, private property name, source key, GUID, shader pointer, UV
    # coordinates, original asset bytes, or raw hashes in the public result.
    return dict(selected_normal_consumers=4,preserved_consumers=1,shared_normal_case_index=i,preserved_material_is_selected=extra["material"] in selected,preserved_slot_is_bump_map=extra["slot"]=="_BumpMap",preserved_uv_matches_selected=extra["uv"]==paired["uv"],preserved_serialized_shader_pointer_matches_selected=extra["shader"]==paired["shader"],selected_shader_pointer_count=len({x["shader"] for x in found}),all_target_pointers_png_type3=True,typed_occurrence_count=5,preserved_consumer_admitted_for_repair=False)

def scan(project,plan):
    snap=tx.transfer.inventory(project);files,dirs=snap
    need(plan["inventory_sha"]==sha(json.dumps([files,sorted(dirs)],sort_keys=True,separators=(",",":")).encode()))
    selected=plan["rows"];idx=tx.transfer.meta_index(project,files,dirs)
    targets={p["texture_guid"] for p in selected}
    for p in selected:
        need(idx[p["material_guid"]]==(p["material"],False) and idx[p["texture_guid"]]==(p["texture"],False))
        need(files[p["material"]][1]==p["material_sha"])
    refs,total=tx.target_occurrences(project,files,targets)
    need(sum(refs.values())==5 and total==7454 and len(files)==27078)
    rows=[];independent=Counter()
    for rel in sorted({k[0] for k in refs}):
        docs,_=REG.material_docs(REG.read(tx.transfer.path(project,rel)))
        for di,doc in enumerate(docs):
            if not any(p[1] in targets for p in REG.texenv(doc)):continue
            for z in typed_hits(doc,targets):
                k=(rel,di,z["slot_index"],*z["pointer"]);independent[k]+=1
                rows.append(dict(material=rel,doc_index=di,**z))
    need(independent==refs)
    result=classify(selected,rows)
    need(tx.transfer.inventory(project)==snap)
    result.update(bounded_material_slots_scanned=total,protected_existing_asset_files=len(files),typed_vs_existing_pointer_multiset_exact=True,exact_inventory_unchanged=True)
    return result

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        plan=[dict(case_index=i,material="Assets/"+str(i)+".mat",texture_guid=format(i+1,"032x")) for i in range(4)]
        rows=[dict(material=p["material"],doc_index=0,slot_index=0,slot="_BumpMap",texture_guid=p["texture_guid"],pointer=(2800000,p["texture_guid"],3),uv=(1.,1.,0.,0.),shader=(46,"0"*32,0)) for p in plan]
        rows.append(dict(rows[2],material="Assets/fifth.mat",slot="_Other",uv=(2.,1.,0.,0.)))
        return plan,rows
    def test_preserved_scope(self):
        p,r=self.fixture();o=classify(p,r)
        self.assertEqual(o["shared_normal_case_index"],2);self.assertFalse(o["preserved_slot_is_bump_map"]);self.assertFalse(o["preserved_uv_matches_selected"])
        self.assertTrue(o["preserved_serialized_shader_pointer_matches_selected"]);self.assertFalse(o["preserved_consumer_admitted_for_repair"])
        self.assertNotIn("fifth.mat",json.dumps(o));self.assertNotIn("_Other",json.dumps(o))
        r[-1]=dict(r[-1],material=p[0]["material"],slot_index=1,slot="_BumpMap",shader=(47,"0"*32,0))
        o=classify(p,r);self.assertTrue(o["preserved_material_is_selected"]);self.assertTrue(o["preserved_slot_is_bump_map"]);self.assertFalse(o["preserved_serialized_shader_pointer_matches_selected"])
    def test_reject_wrong_population_or_pointer(self):
        p,r=self.fixture()
        for rows in (r[:-1],r+[dict(r[-1],slot_index=8)],r[:4]+[r[2]],r[:4]+[dict(r[-1],pointer=(2800000,p[2]["texture_guid"],2))]):
            with self.assertRaises(ValueError):classify(p,rows)
        with self.assertRaises(ValueError):classify(p,[dict(r[0],slot="_Wrong")]+r[1:])
    def test_typed_pointer_slot_and_uv(self):
        raw=binding.fixture().decode().replace("Material:\n","Material:\n  m_Shader: {fileID: 46}\n")
        docs,_=REG.material_docs(raw)
        r=typed_hits(docs[0],{binding.G});self.assertEqual(len(r),1)
        self.assertEqual(r[0]["slot"],"_BumpMap");self.assertEqual(r[0]["pointer"],(2800000,binding.G,3));self.assertEqual(r[0]["uv"],(2.,3.,0.25,-0.5))
        with self.assertRaises(ValueError):typed_hits(docs[0].replace("type: 3","type: 2"),{binding.G})
        with self.assertRaises((ValueError,yaml.YAMLError)):typed_hits(docs[0].replace("  m_Shader: {fileID: 46}","  m_Shader: {fileID: 46, fileID: 47}"),{binding.G})

def main():
    p=argparse.ArgumentParser();p.add_argument("--run-id",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",run_id=a.run_id,full_game_fanout_verified=False,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    try:
        history();plan=load(tx.ROOT/"plan.json");n=load(tx.native.ROOT/"input.json")
        need(plan["run_id"]==n["run_id"]==a.run_id and plan["native_input_sha"]==sha((tx.native.ROOT/"input.json").read_bytes()))
        w=load(tx.ROOT/"w1.json");b=load(tx.ROOT/"b02.json");tx.traces.trace_indexes(w,b);need(w["export_instance"]==plan["export_instance"])
        o.update(scan(tx.PROJECT,plan));o["status"]="OBSERVED_BOUNDED_PRESERVED_NORMAL_CONSUMER_CENSUS"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_PRESERVED_NORMAL_CONSUMER "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())

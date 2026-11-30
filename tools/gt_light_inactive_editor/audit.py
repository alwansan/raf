"""G6: native level24 inactive Light hierarchy, same-instance export and
read-only Unity Editor observation. No source object IDs or values published."""
import argparse
from collections import Counter,defaultdict
from contextlib import contextmanager
import json
import math
from pathlib import Path
from tools.gt_light_same_export import audit as same,stage_import as old
from tools.gt_original_light_hierarchy.audit import Graph,kind,local,ref,qnorm
from tools.gt_ambient_same_export.audit import PINS,SCENE
from tools.gt_light_fresh_editor import audit as fresh

STATUS="PASS_LEVEL24_INACTIVE_LIGHT_SAME_INSTANCE_EDITOR"
STAGE="PASS_LEVEL24_INACTIVE_LIGHT_STAGED"
require=same.require
sha=fresh.sha
write=fresh.write
HERE=Path(__file__).parent
SOURCE_SHA=PINS[SCENE][1]
EXPECTED={"disabled_active_hierarchy":6,"enabled_inactive_self":3}
HIST=Path("clients/GT/sessions/20261128-original-light-hierarchy/evidence.json")
TOGGLE=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46398031855.json")

def history():
    h=json.loads(HIST.read_text());q=json.loads(TOGGLE.read_text())
    level=h["actual_report"]["levels"]["24"];c=level["counts"]
    require(h["run"]==46091060299 and h["execution_head"]=="308492e0b5fc28b5696ce672d80cfe58ab258269"
        and level["sha256"]==SOURCE_SHA and level["source_verified"] is True and c["light_headers"]==9
        and c["light_enabled_no"]==6 and c["light_enabled_yes"]==3
        and c["hierarchy_active_no"]==3 and c["hierarchy_active_yes"]==6
        and c["owner_self_active_no"]==3 and c["serialized_light_and_hierarchy_inactive"]==9
        and c["hierarchy_node_active_schema_bool"]==43,"previous_source_census")
    require(q["run"]==46398031855 and q["head"]=="955d2ca6b36322004bfb43d316aba761f817f42a"
        and q["status"]=="OBSERVED_REVERSIBLE_TOGGLE_DRAWER_COUNTERFACTUAL"
        and q["exact_counterfactual_pixel_cases"]==q["exact_restored_pixel_cases"]==4
        and q["editor_rollback_exact"] is True and q["strict_original_batch_accepted"] is False,
        "previous_toggle_actual")

def category(enabled,self_active,hierarchy_active):
    require(all(type(x) is bool for x in (enabled,self_active,hierarchy_active))
            and (self_active or not hierarchy_active),"activation_schema")
    if enabled and hierarchy_active:return "enabled_active_hierarchy"
    if not enabled and hierarchy_active:return "disabled_active_hierarchy"
    if not enabled:return "disabled_inactive_hierarchy"
    if not self_active:return "enabled_inactive_self"
    return "enabled_inactive_ancestor"

def source_model(objects):
    g=Graph(objects)
    ids=sorted(i for i,o in g.table.items() if kind(o)==("Light",108))
    require(len(ids)==9,"source_light_population")
    out={};chains=set();owned=defaultdict(list);depths=Counter();classes=Counter();visits=0
    for lid in ids:
        d=g.body(lid);owner=local(d["m_GameObject"],g.table,{("GameObject",1)})
        require(lid in g.ids(owner),"source_light_reciprocity")
        t=g.transform_for(owner);chain=g.chain(t,owner)
        require(all(type(x[0]) is bool for x in chain),"source_active_unknown")
        visits+=len(chain);depths[str(len(chain)-1)]+=1
        fields=same.light(d)
        classes[category(fields["m_Enabled"],chain[0][0],all(x[0] for x in chain))]+=1
        out[lid]={"class":108,"owner":owner,"fields":fields};owned[owner].append(lid)
        i=t
        while i is not None:
            chains.add(i);i=g.node(i)[3]
    require(visits==43 and depths=={"3":6,"5":2,"6":1} and classes==EXPECTED
            and len(owned)==9,"source_activation_population")
    # Union the exact chains first; shared ancestors are never duplicated or
    # overwritten by a weaker adjacent-child record.
    for i in sorted(chains):
        go,active,schema,parent,kids,d=g.node(i)
        require(type(active) is bool and schema=="bool","source_active_unknown")
        ordered=[ref(x) for x in d["m_Children"]]
        require(len(ordered)==len(kids) and set(ordered)==kids,"source_children_schema")
        trs={k:same.vector(d[k],keys) for k,keys in same.FIELDS.items()}
        qnorm(trs["m_LocalRotation"])
        require(go not in out and i not in out,"source_identity_alias")
        out[go]={"class":1,"active":active,"components":[i]+sorted(owned[go])}
        out[i]={"class":kind(g.table[i])[1],"owner":go,"parent":parent,"children":ordered,"trs":trs}
    for i in sorted(chains):
        for child in out[i]["children"]:
            require(g.node(child)[3]==i,"source_child_parent_not_reciprocal")
            if child not in out:out[child]={"class":kind(g.table[child])[1],"parent":i}
    require(9+2*len(chains)<=len(out)<=10000,"selected_object_budget")
    return out

@contextmanager
def scope():
    # This standalone diagnostic reuses pinned, reviewed comparison/staging
    # functions without altering the original level38 scripts or their proofs.
    original=(same.SCENE,same.PINS,same.source_model)
    same.SCENE,same.PINS,same.source_model=SCENE,PINS,source_model
    try:yield
    finally:same.SCENE,same.PINS,same.source_model=original

def authenticate(source,destination):
    history()
    with scope():return same.authenticate(source,destination)

def same_export(x):
    history()
    with scope():return same.run(x)

def world_rows(manifest):
    nodes=manifest["nodes"];index={n["id"]:n for n in nodes}
    require(len(index)==len(nodes) and 0<len(nodes)<=10000,"world_identity_population")
    chain={n["id"]:n for n in nodes if n["hasTRS"]}
    require(0<len(chain)<=43 and all(n["cid"] in (4,224) for n in chain.values()),"world_chain_population")
    owner_chain={n["owner"]:i for i,n in chain.items()}
    require(len(owner_chain)==len(chain),"world_owner_identity")
    cache={}
    def compute(i,seen=()):
        require(i in chain and i not in seen,"world_chain_missing_or_cycle")
        if i in cache:return cache[i]
        n=chain[i];local=fresh.trs(n);q=fresh.normq(n["rotation"]);owner=index[n["owner"]]
        require(owner["cid"]==1 and owner["hasActive"] and type(owner["active"]) is bool,"world_owner")
        active=owner["active"]
        if n["parent"]!="0":
            m,p,a=compute(n["parent"],(*seen,i));local=fresh.product(m,local);q=fresh.qmul(p,q);active=active and a
        require(all(math.isfinite(x) for x in local),"world_matrix_nonfinite")
        cache[i]=(local,q,active);return cache[i]
    rows=[]
    for i,n in chain.items():
        matrix,q,active=compute(i);x,y,z,w=q
        index[n["owner"]]["activeHierarchy"]=active
        rows.append(dict(id=i,matrix=matrix,position=[matrix[3],matrix[7],matrix[11]],
                         direction=[2*(x*z+y*w),2*(y*z-x*w),1-2*(x*x+y*y)],active=active))
    lights=[];categories=Counter()
    for n in nodes:
        if not n["hasLight"]:continue
        owner=index[n["owner"]];i=owner_chain[n["owner"]];active=compute(i)[2]
        n["effectiveActive"]=n["enabled"] and active
        categories[category(n["enabled"],owner["active"],active)]+=1
        lights.append(dict(id=n["id"],transform_id=i,owner_id=n["owner"],enabled=n["enabled"],
                           self_active=owner["active"],hierarchy_active=active,effective_active=n["effectiveActive"]))
    require(len(lights)==9 and categories==EXPECTED,"world_activation_population")
    return dict(rows=rows,lights=lights),dict(categories)

def editor_check_count(nodes):
    return sum(2+int(n["hasOwner"])+int(n["hasParent"])+int(n["hasChildren"])
            +(2+len(n["components"]) if n["hasActive"] else 0)
            +3*int(n["hasTRS"])+6*int(n["hasLight"]) for n in nodes)

def stage(x):
    result=dict(status="INCONCLUSIVE",Unity_import_verified=False,player_built=False,XAPK=False)
    try:
        history();require(fresh.run_token(x.run_id) and not x.private.exists(),"run_identity")
        s=json.loads(x.same_export.read_text())
        require(s["status"]=="PASS_SAME_EXPORT" and s["source_export_mapping_proven"] is True
                and s["same_export_hierarchy_parity"] is True and not s["mismatches"]
                and s["selected_source_lights"]==9 and s["scene_sha256"]==SOURCE_SHA,"same_export_gate")
        with scope():old.stage(x.source,x.project,x.trace,x.w1,x.b02,x.dest,x.raw_stage)
        raw=json.loads(x.raw_stage.read_text())
        require(raw["source_scene_sha256"]==SOURCE_SHA and raw["selected_objects"]==s["mapped_objects"]
             and raw["same_export_scene_copy_exact"] is True and raw["other_original_assets_staged"]==0,
             "scene_stage_scope")
        x.private.mkdir(mode=0o700)
        for name in ("PrivateScene.unity","PrivateScene.unity.meta"):
            (x.dest/"Assets"/name).rename(x.private/name)
        manifest=x.dest/"expected-private.json";expected=json.loads(manifest.read_text())
        world,categories=world_rows(expected)
        require(len(expected["nodes"])==raw["selected_objects"],"scene_stage_scope")
        write(x.private/"expected-private.json",expected);manifest.unlink()
        write(x.private/"expected-world.json",world)
        checks=editor_check_count(expected["nodes"])
        hashes={name:sha(x.private/name) for name in ("PrivateScene.unity","PrivateScene.unity.meta","expected-private.json","expected-world.json")}
        require(hashes["PrivateScene.unity"]==raw["scene_sha256"] and hashes["PrivateScene.unity.meta"]==raw["scene_meta_sha256"],"private_scene_copy_drift")
        commit=dict(run_id=x.run_id,scene=hashes["PrivateScene.unity"],meta=hashes["PrivateScene.unity.meta"],
                    expected=hashes["expected-private.json"],world=hashes["expected-world.json"],
                    same_export=sha(x.same_export),raw_stage=sha(x.raw_stage))
        write(x.private/"commitment.json",commit)
        editor=x.dest/"Assets/Editor/PrivateLightImport.cs"
        helper=(HERE/"InactiveLightImport.cs").read_text()
        text=fresh.compose_editor(editor.read_text(),helper)
        def once(a,b):
            nonlocal text
            require(text.count(a)==1,"editor_source_anchor");text=text.replace(a,b)
        once("public string[] children, components;","public bool activeHierarchy, effectiveActive;\n        public string[] children, components;")
        once("go.activeInHierarchy==n.active","go.activeInHierarchy==n.activeHierarchy")
        once("l.isActiveAndEnabled==n.enabled","l.isActiveAndEnabled==n.effectiveActive")
        editor.write_text(text);(editor.parent/"InactiveLightImport.cs").write_text(helper)
        result.update(status=STAGE,selected_objects=len(expected["nodes"]),selected_light_count=9,
                      source_scene_sha256=SOURCE_SHA,expected_editor_checks=checks,
                      expected_world_rows=len(world["rows"]),expected_activation_categories=categories,
                      same_export_checks=sum(s["checks"].values()),current_scene_sha256=hashes["PrivateScene.unity"],
                      current_meta_sha256=hashes["PrivateScene.unity.meta"],
                      current_same_instance_commitment_sha256=sha(x.private/"commitment.json"),
                      private_scene_withheld_before_guard=True,full_scene_provider_closure_proven=False)
    except same.Rejected as e:result["reason"]=str(e)
    except Exception as e:result["reason"]=type(e).__name__
    write(x.report,result);print("GT_LIGHT_INACTIVE_STAGE "+json.dumps(result,sort_keys=True))
    return 0 if result["status"]==STAGE else 2

def verify(x):
    out=dict(status="INCONCLUSIVE",phase="handoff",Unity_import_verified=False,world_transform_verified=False,
             inactive_light_hierarchy_verified=False,player_built=False,XAPK=False,device_pixels_proven=False,
             original_game_runtime_verified=False,full_scene_provider_closure_proven=False,
             original_identifiers_or_values_exported=False,production=False)
    try:
        require(x.handoff_outcome=="success","runner_ownership_handoff_failed")
        out["phase"]="commitment";p=x.private;s=json.loads(x.raw_stage.read_text());st=json.loads(x.stage_report.read_text())
        doc=json.loads((p/"commitment.json").read_text());commit=sha(p/"commitment.json")
        require(st["status"]==STAGE and commit==st["current_same_instance_commitment_sha256"] and fresh.run_token(x.run_id)
                and doc["run_id"]==x.run_id and sha(x.same_export)==doc["same_export"] and sha(x.raw_stage)==doc["raw_stage"]
                and doc["scene"]==s["scene_sha256"] and doc["meta"]==s["scene_meta_sha256"],"commitment_drift")
        require((p/"editor-output-private").read_text().strip()==x.run_id and (p/"editor.log").is_file(),"private_log_guard")
        for name,key in (("PrivateScene.unity","scene"),("PrivateScene.unity.meta","meta"),("expected-private.json","expected"),("expected-world.json","world")):
            require(sha(p/name)==doc[key],"private_input_changed")
        require(sha(x.dest/"expected-private.json")==doc["expected"],"editor_manifest_drift")
        expected=json.loads((p/"expected-private.json").read_text());world,categories=world_rows(expected)
        require(world==json.loads((p/"expected-world.json").read_text()) and categories==EXPECTED
                and st["expected_editor_checks"]==editor_check_count(expected["nodes"])
                and st["expected_world_rows"]==len(world["rows"]),"independent_world_expectation")
        out["phase"]="editor_receipt"
        old.verify(x.dest,x.raw_stage,x.outcome,x.raw_import)
        raw=json.loads(x.raw_import.read_text());out["current_import_receipt"]=raw
        editor=raw.get("editor_report",{})
        require(raw["Unity_import_verified"] is True and editor.get("matchedObjects")==st["selected_objects"]
                and editor.get("checks")==st["expected_editor_checks"] and editor.get("mismatches")==0,"editor_identity_drift")
        out["phase"]="activation_world_receipt"
        rr=json.loads((p/"world-safe.json").read_text())
        fields={"run_id","commitment_sha256","private_guard","world_rows","world_checks","world_mismatches",
                "light_checks","light_mismatches","light_rows","disabled_active_hierarchy","enabled_inactive_self",
                "other_activation","effective_active","status"}
        require(set(rr)==fields and rr["run_id"]==x.run_id and rr["commitment_sha256"]==commit
                and rr["private_guard"] is True and rr["status"] in ("PASS","FAIL","INCONCLUSIVE")
                and all(type(rr[k]) is int and 0<=rr[k]<=100000 for k in fields-{"run_id","commitment_sha256","private_guard","status"}),
                "world_receipt_schema")
        out["world_receipt"]=rr
        require(rr["status"]=="PASS" and rr["world_rows"]==st["expected_world_rows"]
                and rr["world_checks"]==4*st["expected_world_rows"] and rr["world_mismatches"]==0
                and rr["light_rows"]==9 and rr["light_checks"]==54 and rr["light_mismatches"]==0
                and rr["disabled_active_hierarchy"]==6 and rr["enabled_inactive_self"]==3
                and rr["other_activation"]==rr["effective_active"]==0,"world_activation_drift")
        out.update(status=STATUS,phase="complete",Unity_import_verified=True,world_transform_verified=True,
                   inactive_light_hierarchy_verified=True,selected_lights=9,disabled_active_hierarchy=6,
                   enabled_inactive_self=3,effective_active=0,matched_objects=editor["matchedObjects"],
                   exact_editor_checks=editor["checks"],world_matrix_rows=rr["world_rows"],
                   world_checks=rr["world_checks"],light_checks=rr["light_checks"],
                   current_scene_and_meta_unchanged=True,original_scene_sha256=SOURCE_SHA)
    except same.Rejected as e:out["reason"]=str(e)
    except Exception as e:out["reason"]=type(e).__name__
    write(x.report,out);print("GT_LIGHT_INACTIVE_EDITOR "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    s=sub.add_parser("same-export")
    for k in ("source","project","trace","w1","b02","output"):s.add_argument("--"+k,type=Path,required=True)
    s=sub.add_parser("stage")
    for k in ("source","project","trace","w1","b02","dest","private","same-export","raw-stage","report"):s.add_argument("--"+k,type=Path,required=True)
    s.add_argument("--run-id",required=True)
    v=sub.add_parser("verify")
    for k in ("dest","private","same-export","stage-report","raw-stage","raw-import","report"):v.add_argument("--"+k,type=Path,required=True)
    for k in ("run-id","outcome","handoff-outcome"):v.add_argument("--"+k,required=True)
    x=p.parse_args();return {"same-export":same_export,"stage":stage,"verify":verify}[x.action](x)
if __name__=="__main__":raise SystemExit(main())

"""G6: full selected level30 original Light hierarchy, split-source authentication,
bounded streaming same-instance scene comparison and isolated Unity observation."""
import argparse
from collections import Counter,defaultdict
from contextlib import contextmanager
import json
import math
from pathlib import Path
from subprocess import check_output
import tempfile
import re
from tools.gt_light_same_export import audit as same,stage_import as old
from tools.gt_original_light_hierarchy.audit import Graph,kind,local,ref,qnorm
from tools.gt_light_inactive_editor.audit import PINS as SMALL_PINS
from tools.gt_remaining_scene_lighting.audit import load_pins,verified_scene,hash_file
from scripts.w1_stage_zip2_owners import stage as stage_pins,ZIP2_SHA
SCENE="level30"
PINS={k:v for k,v in SMALL_PINS.items() if k in ('globalgamemanagers','globalgamemanagers.assets','sharedassets6.assets')}
PINS.update({
    'level30':(70435196,'53eb88c75c3a7d63333536e26b199dbfdcfd5ba8fb656ce843f24e45c3d9c94f',None),
    'sharedassets30.assets':(19568972,'0cacdad92d1f1c94e9b8f4c971619851908a0305a0d32f66e6d67b8068320b26','cef8baf613ee0434db3d96b59d351dced6d8d5c1'),
    'sharedassets31.assets':(4124548,'00f686f4f6e62d9059a47edd24434954f4d0b081b8205c9847e2e08ce93ab955','834b3e30ed8ec28fd8c3a1a6315e67e99c979c2b')})
MAX_SCENE_YAML=512*1024*1024
MAX_DOCUMENT=4*1024*1024
MAX_SELECTED=20000
MAX_CHAINS=1092
LIGHTS=107
from tools.gt_light_fresh_editor import audit as fresh

STATUS="PASS_LEVEL30_LIGHT_SAME_INSTANCE_EDITOR"
STAGE="PASS_LEVEL30_LIGHT_STAGED"
require=same.require
sha=fresh.sha
write=fresh.write
HERE=Path(__file__).parent
SOURCE_SHA=PINS[SCENE][1]
EXPECTED={"disabled_active_hierarchy":1,"enabled_active_hierarchy":106}
HIST=Path("clients/GT/sessions/20261128-original-light-hierarchy/evidence.json")
PREVIOUS=Path("clients/GT/sessions/20261128-original-light-hierarchy/actual-46401186808.json")
SCENE_PINS=Path("tools/gt_remaining_scene_lighting/pins.json")

def history():
    h=json.loads(HIST.read_text());q=json.loads(PREVIOUS.read_text())
    level=h["actual_report"]["levels"]["30"];c=level["counts"]
    require(h["run"]==46091060299 and h["execution_head"]=="308492e0b5fc28b5696ce672d80cfe58ab258269"
        and level["sha256"]==SOURCE_SHA and level["source_verified"] is True and c["light_headers"]==107
        and c["light_enabled_no"]==1 and c["light_enabled_yes"]==106 and c["hierarchy_active_yes"]==107
        and c["owner_self_active_yes"]==107 and c["serialized_light_and_hierarchy_active"]==106
        and c["hierarchy_node_active_schema_bool"]==1092 and c["nonuniform_scale_on_chain"]==10,
        "previous_source_census")
    require(q["run"]==46401186808 and q["head"]=="5a700606ad48eb4d4921b87a85cf39c4afe71634"
        and q["status"]=="PASS_LEVEL24_INACTIVE_LIGHT_SAME_INSTANCE_EDITOR"
        and q["matched_objects"]==268 and q["exact_editor_checks"]==1007 and q["world_checks"]==80
        and q["light_checks"]==54 and q["current_scene_and_meta_unchanged"] is True,"previous_level24_actual")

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
    require(len(ids)==LIGHTS,"source_light_population")
    out={};chains=set();owned=defaultdict(list);depths=Counter();classes=Counter();visits=0;nonuniform=0
    for lid in ids:
        d=g.body(lid);owner=local(d["m_GameObject"],g.table,{("GameObject",1)})
        require(lid in g.ids(owner),"source_light_reciprocity")
        t=g.transform_for(owner);chain=g.chain(t,owner)
        require(all(type(x[0]) is bool for x in chain),"source_active_unknown")
        visits+=len(chain);depths[str(len(chain)-1)]+=1
        fields=same.light(d)
        scales=[same.vector(x[2]["m_LocalScale"],same.XYZ) for x in chain]
        nonuniform+=any(max(v)-min(v)>1e-6 for v in scales)
        classes[category(fields["m_Enabled"],chain[0][0],all(x[0] for x in chain))]+=1
        out[lid]={"class":108,"owner":owner,"fields":fields};owned[owner].append(lid)
        i=t
        while i is not None:
            chains.add(i);i=g.node(i)[3]
    require(visits==1092 and depths=={"6":3,"7":2,"9":68,"10":33,"11":1} and classes==EXPECTED
            and nonuniform==10 and 1<=len(owned)<=LIGHTS,"source_activation_population")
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
    require(LIGHTS+2*len(chains)<=len(out)<=MAX_SELECTED,"selected_object_budget")
    return out


def selected_docs(path,targets):
    """Streaming bounded scan of all document anchors; parse selected YAML only."""
    import yaml
    class StrictLoader(yaml.SafeLoader):pass
    def mapping(loader,node):
        out={}
        for k,v in node.value:
            key=loader.construct_object(k,deep=True)
            require(key not in out,"duplicate_yaml_field")
            out[key]=loader.construct_object(v,deep=True)
        return out
    StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=MAX_SCENE_YAML,"scene_yaml_budget")
    seen=set();out={};active=None;body=[];size=0
    def finish():
        if active is None:return
        cid,i=active
        d=yaml.load("".join(body),Loader=StrictLoader)
        require(isinstance(d,dict) and set(d)=={same.CLASSES[cid]} and isinstance(d[same.CLASSES[cid]],dict),"actual_yaml_class")
        out[i]=(cid,d[same.CLASSES[cid]])
    with path.open(encoding="utf-8-sig") as f:
        require(f.readline(MAX_DOCUMENT+1).startswith("%YAML"),"scene_not_yaml")
        while True:
            line=f.readline(MAX_DOCUMENT+1)
            if not line:break
            require(len(line)<=MAX_DOCUMENT,"scene_yaml_line_budget")
            if line.startswith("--- !u!"):
                finish();active=None;body=[];size=0
                h=same.DOC.fullmatch(line.rstrip("\n"))
                require(h is not None,"scene_yaml_anchor_schema")
                cid,i=int(h[1]),int(h[2])
                require(same.pid(i) and i not in seen and len(seen)<500000,"duplicate_or_invalid_yaml_anchor")
                seen.add(i)
                if i in targets:
                    require(cid in same.CLASSES and "stripped" not in h[0],"wrong_or_stripped_yaml_document")
                    active=(cid,i)
            elif active is not None:
                size+=len(line.encode("utf8"));require(size<=MAX_DOCUMENT,"selected_yaml_document_budget")
                body.append(line)
        finish()
    require(set(out)==set(targets),"selected_export_yaml_document_missing")
    return out

def yaml_docs(project,guid,targets):
    assets=same.safe_root(project/"Assets");hits=[]
    for meta in assets.rglob("*.meta"):
        require(not meta.is_symlink() and meta.is_file() and meta.stat().st_size<=1024*1024,"unsafe_export_meta")
        gids=same.META_GUID.findall(meta.read_text(encoding="utf-8-sig"))
        if guid in [x.lower() for x in gids]:
            require(len(gids)==1,"ambiguous_export_meta");hits.append(Path(str(meta)[:-5]))
    require(len(hits)==1 and hits[0].suffix==".unity","missing_or_duplicate_export_guid")
    return selected_docs(hits[0],targets)

@contextmanager
def scope():
    # This standalone diagnostic reuses pinned, reviewed comparison/staging
    # functions without altering the original level38 scripts or their proofs.
    original=(same.SCENE,same.PINS,same.source_model,same.yaml_docs)
    same.SCENE,same.PINS,same.source_model,same.yaml_docs=SCENE,PINS,source_model,yaml_docs
    try:yield
    finally:same.SCENE,same.PINS,same.source_model,same.yaml_docs=original

def authenticate(source,destination):
    history()
    require(check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==ZIP2_SHA,"source_commit")
    row=next(r for r in load_pins(SCENE_PINS,source) if r["level"]==30)
    require(row["kind"]=="split" and row["git_object"]=="98524751ba2370e7248c5f8d7a6a0fc49cee4519"
        and row["bytes"]==PINS[SCENE][0] and row["sha256"]==SOURCE_SHA
        and check_output(["git","-C",str(source),"rev-parse",ZIP2_SHA+":Raft/Raft_Data/level30"],text=True).strip()==row["git_object"],"split_scene_pin")
    with tempfile.TemporaryDirectory(prefix="gt-level30-pin-") as td:
        with verified_scene(source,row,Path(td)) as verified:
            require(hash_file(verified,row["bytes"])==SOURCE_SHA,"split_scene_sha")
    for name,(size,sha0,blob) in PINS.items():
        if name!=SCENE:require(hash_file(source/"Raft/Raft_Data"/name,size,blob)==sha0,"support_provider_pin")
    staged=stage_pins(source,destination,{"Raft_Data/"+k:v[:2] for k,v in PINS.items()})
    require(not staged["lfs_used"] and len(staged["owners"])==6,"source_stage")
    return dict(source_commit=ZIP2_SHA,manifest_blob=same.MANIFEST,verified_files=6,verified_bytes=staged["verified_bytes"],scene_sha256=SOURCE_SHA,split_parts_verified=2,split_tree_verified=True)

def same_export(x):
    history()
    with scope():return same.run(x)

def world_rows(manifest):
    nodes=manifest["nodes"];index={n["id"]:n for n in nodes}
    require(len(index)==len(nodes) and 0<len(nodes)<=MAX_SELECTED,"world_identity_population")
    chain={n["id"]:n for n in nodes if n["hasTRS"]}
    require(0<len(chain)<=MAX_CHAINS and all(n["cid"] in (4,224) for n in chain.values()),"world_chain_population")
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
    lights=[];categories=Counter();nonuniform_count=0
    for n in nodes:
        if not n["hasLight"]:continue
        owner=index[n["owner"]];i=owner_chain[n["owner"]];active=compute(i)[2]
        n["effectiveActive"]=n["enabled"] and active
        categories[category(n["enabled"],owner["active"],active)]+=1
        j=i;nonuniform=False
        while j!="0":
            scale=chain[j]["scale"];nonuniform|=max(scale)-min(scale)>1e-6;j=chain[j]["parent"]
        nonuniform_count+=nonuniform
        lights.append(dict(id=n["id"],transform_id=i,owner_id=n["owner"],enabled=n["enabled"],
                           self_active=owner["active"],hierarchy_active=active,effective_active=n["effectiveActive"],nonuniform_chain=nonuniform))
    require(len(lights)==LIGHTS and categories==EXPECTED and nonuniform_count==10,"world_activation_population")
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
                and s["selected_source_lights"]==LIGHTS and s["scene_sha256"]==SOURCE_SHA,"same_export_gate")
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
        checks=editor_check_count(expected["nodes"]);require(checks<=100000,"editor_check_budget")
        hashes={name:sha(x.private/name) for name in ("PrivateScene.unity","PrivateScene.unity.meta","expected-private.json","expected-world.json")}
        require(hashes["PrivateScene.unity"]==raw["scene_sha256"] and hashes["PrivateScene.unity.meta"]==raw["scene_meta_sha256"],"private_scene_copy_drift")
        commit=dict(run_id=x.run_id,scene=hashes["PrivateScene.unity"],meta=hashes["PrivateScene.unity.meta"],
                    expected=hashes["expected-private.json"],world=hashes["expected-world.json"],
                    same_export=sha(x.same_export),raw_stage=sha(x.raw_stage))
        write(x.private/"commitment.json",commit)
        editor=x.dest/"Assets/Editor/PrivateLightImport.cs"
        helper=(HERE/"Level30LightImport.cs").read_text()
        text=fresh.compose_editor(editor.read_text(),helper)
        def once(a,b):
            nonlocal text
            require(text.count(a)==1,"editor_source_anchor");text=text.replace(a,b)
        once("public string[] children, components;","public bool activeHierarchy, effectiveActive;\n        public string[] children, components;")
        once("go.activeInHierarchy==n.active","go.activeInHierarchy==n.activeHierarchy")
        once("l.isActiveAndEnabled==n.enabled","l.isActiveAndEnabled==n.effectiveActive")
        editor.write_text(text);(editor.parent/"Level30LightImport.cs").write_text(helper)
        result.update(status=STAGE,selected_objects=len(expected["nodes"]),selected_light_count=LIGHTS,
                      source_scene_sha256=SOURCE_SHA,expected_editor_checks=checks,
                      expected_world_rows=len(world["rows"]),expected_activation_categories=categories,expected_nonuniform_light_chains=10,
                      same_export_checks=sum(s["checks"].values()),current_scene_sha256=hashes["PrivateScene.unity"],
                      current_meta_sha256=hashes["PrivateScene.unity.meta"],
                      current_same_instance_commitment_sha256=sha(x.private/"commitment.json"),
                      private_scene_withheld_before_guard=True,full_scene_provider_closure_proven=False)
    except same.Rejected as e:result["reason"]=str(e)
    except Exception as e:result["reason"]=type(e).__name__
    write(x.report,result);print("GT_LIGHT_LEVEL30_STAGE "+json.dumps(result,sort_keys=True))
    return 0 if result["status"]==STAGE else 2

def verify(x):
    out=dict(status="INCONCLUSIVE",phase="handoff",Unity_import_verified=False,world_transform_verified=False,
             level30_light_hierarchy_verified=False,player_built=False,XAPK=False,device_pixels_proven=False,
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
                "light_checks","light_mismatches","light_rows","disabled_active_hierarchy","enabled_active_hierarchy",
                "nonuniform_light_chains","other_activation","effective_active","status"}
        require(set(rr)==fields and rr["run_id"]==x.run_id and rr["commitment_sha256"]==commit
                and rr["private_guard"] is True and rr["status"] in ("PASS","FAIL","INCONCLUSIVE")
                and all(type(rr[k]) is int and 0<=rr[k]<=100000 for k in fields-{"run_id","commitment_sha256","private_guard","status"}),
                "world_receipt_schema")
        out["world_receipt"]=rr
        require(rr["status"]=="PASS" and rr["world_rows"]==st["expected_world_rows"]
                and rr["world_checks"]==4*st["expected_world_rows"] and rr["world_mismatches"]==0
                and rr["light_rows"]==LIGHTS and rr["light_checks"]==7*LIGHTS and rr["light_mismatches"]==0
                and rr["disabled_active_hierarchy"]==1 and rr["enabled_active_hierarchy"]==106
                and rr["nonuniform_light_chains"]==10 and rr["other_activation"]==0 and rr["effective_active"]==106,"world_activation_drift")
        out.update(status=STATUS,phase="complete",Unity_import_verified=True,world_transform_verified=True,
                   level30_light_hierarchy_verified=True,selected_lights=LIGHTS,disabled_active_hierarchy=1,
                   enabled_active_hierarchy=106,effective_active=106,nonuniform_light_chains=10,matched_objects=editor["matchedObjects"],
                   exact_editor_checks=editor["checks"],world_matrix_rows=rr["world_rows"],
                   world_checks=rr["world_checks"],light_checks=rr["light_checks"],
                   current_scene_and_meta_unchanged=True,original_scene_sha256=SOURCE_SHA)
    except same.Rejected as e:out["reason"]=str(e)
    except Exception as e:out["reason"]=type(e).__name__
    write(x.report,out);print("GT_LIGHT_LEVEL30_EDITOR "+json.dumps(out,sort_keys=True))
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

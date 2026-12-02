"""G6: final early level0/1 original Light hierarchies, bounded CPU same-export only."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager, redirect_stdout, redirect_stderr
import hashlib
import json
import os
from pathlib import Path
from subprocess import check_output

from scripts.w1_stage_zip2_owners import stage, fingerprint, safe, ZIP2_SHA
from tools.gt_light_same_export import audit as same
from tools.gt_original_light_hierarchy.audit import Graph, kind, local, ref, qnorm
from tools.gt_remaining_scene_lighting.audit import hash_file

require=same.require
MAX_SELECTED=20000
SPECS={
    "level0":{"lights":1,"activation":{"enabled_active_hierarchy":1},
               "visits":2,"depths":{"1":1},"nonuniform":0},
    "level1":{"lights":1,"activation":{"enabled_active_hierarchy":1},
               "visits":3,"depths":{"2":1},"nonuniform":0},
}
PINS={k:v for k,v in same.PINS.items()
      if k in ("globalgamemanagers","globalgamemanagers.assets","sharedassets6.assets")}
PINS.update({
    "level0":(3927436,"33e7855a700ae0d90d04f50d8ea75ab6f14e9d5aa0314a32e91b96fb1f6a3a62","2aec4377058baf72656a2ba0daea9aefc67fcb7e"),
    "level1":(2001504,"9ca3a83f4d8841d4052a4899d0855a2bb0fcc87d5378b8c50fb17902cd2418a0","1944f11673108f8db2084906ff5899003c97fc4a"),
    "sharedassets0.assets":(115978112,"0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3",None),
    "sharedassets1.assets":(34888388,"c6bdf49f7d38ab060872fcb298770bc7113959f85ea2fd1a42dc663323d7660a","348fbbaaf5253e783b424096832ce663bc66048a"),
    "sharedassets2.assets":(260488,"eddf1dd6d3ef1da79c9ac216365203b9c9ba2e672a3a9d8cb83ba055edeb6aa8","85bc1ddfbdab0d8b318bef357b35e0f022b38939"),
})
SPLIT="sharedassets0.assets"
SPLIT_TREE="c162118818a1e7377eeee6032d39fac4f977d80f"
PARTS={
    "part-00000":(47185920,"ea227b69f100f7ca50a11d552420a489ace214ce"),
    "part-00001":(47185920,"18e669b8d56ccb28d6dd2dda88deac66baf5f289"),
    "part-00002":(21606272,"0f4a5a6f015c644220d65619693cf4b49e7e8a7f"),
}
HISTORY=Path("clients/GT/sessions/20261202-early-light-hierarchy/actual-46820114597.json")
HISTORY_BLOB="cfd7b7d15d9709361bd0f1e6c1bb6aae371b2cdb"

def sparse_counter_matches(counts,key,expected):
    value=counts.get(key,0)
    return type(value) is int and value==expected

def history():
    raw=HISTORY.read_bytes()
    require(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==HISTORY_BLOB,"history_pin")
    h=json.loads(raw)
    require(h["run"]==46820114597 and h["job"]==143251439642,"history_run")
    for scene,spec in SPECS.items():
        l=h["official_aggregate"]["levels"][scene.removeprefix("level")]; c=l["counts"]
        require(l["source_verified"] is True and l["status"]=="PASS_COMPLETE_SOURCE_HIERARCHY" and
                l["sha256"]==PINS[scene][1] and l["bytes"]==PINS[scene][0] and
                c["light_headers"]==c["light_enabled_yes"]==spec["lights"] and
                c["serialized_light_and_hierarchy_active"]==spec["activation"]["enabled_active_hierarchy"] and
                sparse_counter_matches(c,"serialized_light_and_hierarchy_inactive",spec["lights"]-spec["activation"]["enabled_active_hierarchy"]) and
                sparse_counter_matches(c,"owner_self_active_no",spec["activation"].get("enabled_inactive_self",0)) and
                sparse_counter_matches(c,"self_active_but_ancestor_inactive",spec["activation"].get("enabled_inactive_ancestor",0)) and
                c["hierarchy_node_active_schema_bool"]==spec["visits"] and
                sparse_counter_matches(c,"nonuniform_scale_on_chain",spec["nonuniform"]) and l["root_depth_histogram"]==spec["depths"],
                "history_population")

def verify_staged(destination):
    root=destination/"Raft_Data"
    safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()}==set(PINS),"staged_provider_population")
    for name,(size,digest,blob) in PINS.items():
        path=root/name; safe(path)
        require(path.is_file() and path.stat().st_size==size,"staged_provider_size")
        if blob is None:
            require(fingerprint(path)==(size,digest),"staged_split_digest")
        else:
            require(hash_file(path,size,blob)==digest,"staged_provider_pin")

def authenticate(source,destination):
    history()
    require(check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==ZIP2_SHA,"source_commit")
    manifest=source/"RAFT_FILE_MANIFEST.tsv"
    hash_file(manifest,manifest.stat().st_size,same.MANIFEST)
    root=source/"Raft"/"Raft_Data";safe(root)
    require({p.name for p in root.iterdir()}==set(PINS),"source_provider_population")
    for name,(size,digest,blob) in PINS.items():
        if name!=SPLIT:
            require(hash_file(root/name,size,blob)==digest,"source_file_hash")
    split=root/SPLIT;safe(split)
    require(split.is_dir() and {p.name for p in split.iterdir()}==set(PARTS),"split_population")
    require(check_output(["git","-C",str(source),"rev-parse",ZIP2_SHA+":Raft/Raft_Data/"+SPLIT],text=True).strip()==SPLIT_TREE,"split_tree")
    for name,(size,blob) in PARTS.items():
        hash_file(split/name,size,blob)
    require(sum(s for s,_ in PARTS.values())==PINS[SPLIT][0],"split_extent")
    result=stage(source,destination,{"Raft_Data/"+k:v[:2] for k,v in PINS.items()})
    require(not result["lfs_used"] and len(result["owners"])==len(PINS)
            and result["verified_bytes"]==166335968,"source_stage")
    verify_staged(destination)
    return {"source_commit":ZIP2_SHA,"manifest_blob":same.MANIFEST,"verified_files":len(PINS),
            "verified_bytes":result["verified_bytes"],"split_parts_verified":3,"split_tree_verified":True,
            "full_scene_provider_closure_proven":False}

def category(enabled,self_active,hierarchy_active):
    require(all(type(x) is bool for x in (enabled,self_active,hierarchy_active))
            and (self_active or not hierarchy_active),"activation_schema")
    if enabled and hierarchy_active:return "enabled_active_hierarchy"
    if not enabled and hierarchy_active:return "disabled_active_hierarchy"
    if not enabled:return "disabled_inactive_hierarchy"
    if not self_active:return "enabled_inactive_self"
    return "enabled_inactive_ancestor"

def source_model(objects, spec):
    LIGHTS=spec['lights']; EXPECTED=spec['activation']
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
    require(visits==spec["visits"] and depths==spec["depths"] and classes==EXPECTED
            and nonuniform==spec["nonuniform"] and 1<=len(owned)<=LIGHTS,"source_activation_population")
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


@contextmanager
def scope(scene):
    original=same.SCENE
    same.SCENE=scene
    try:
        yield
    finally:
        same.SCENE=original

def partition(trace):
    require(isinstance(trace,dict) and isinstance(trace.get("objects"),list),"trace_schema")
    groups={s:[] for s in SPECS}
    targets=set()
    for row in trace["objects"]:
        require(isinstance(row,dict) and isinstance(row.get("source"),dict) and isinstance(row.get("export"),dict),"trace_row")
        scene=row["source"].get("owner"); p=row["export"]
        require(isinstance(scene,str) and scene in groups,"unexpected_trace_owner")
        guid=p.get("guid"); fid=p.get("file_id")
        require(isinstance(guid,str) and same.GUID.fullmatch(guid.lower()) and guid!="0"*32 and same.pid(fid),"trace_pointer")
        key=(guid.lower(),fid)
        require(key not in targets,"cross_scene_collapsed_trace")
        targets.add(key); groups[scene].append(row)
    require(all(groups.values()),"missing_trace_scene")
    return {s:{**trace,"objects":rows} for s,rows in groups.items()}

def compare_scenes(models,trace,w1,b02,reader):
    groups=partition(trace)
    require(set(models)==set(SPECS),"model_population")
    reports={}; guids=set()
    for scene in SPECS:
        model=models[scene]
        with scope(scene):
            mapping=same.trace_map(model,groups[scene],w1,b02)
            guid=next(iter(mapping.values()))[0]
            require(guid not in guids,"cross_scene_guid_alias")
            guids.add(guid)
            docs=reader(guid,{p[1] for p in mapping.values()})
            row=same.compare(model,mapping,docs)
        require(row["selected_source_lights"]==SPECS[scene]["lights"] and
                row["mapped_objects"]==row["selected_source_objects"] and
                row["same_export_hierarchy_parity"] is True and not row["mismatches"],"scene_field_drift")
        reports[scene]=row
    return reports

def run(a):
    import UnityPy
    result={"status":"INCONCLUSIVE","source_commit":ZIP2_SHA,
            "Unity_import_verified":False,"Android_device":False,"XAPK":False,
            "full_scene_provider_closure_proven":False,"raw_assets_published":False}
    phase="source"
    try:
        history();verify_staged(a.source)
        models={}
        with open(os.devnull,"w") as q,redirect_stdout(q),redirect_stderr(q):
            for scene,spec in SPECS.items():
                env=UnityPy.load(str(a.source/"Raft_Data"/scene))
                models[scene]=source_model(list(env.file.objects.values()),spec)
        phase="trace_yaml"
        reports=compare_scenes(models,*[same.read_trace(p) for p in (a.trace,a.w1,a.b02)],
                               lambda guid,ids:same.yaml_docs(a.project,guid,ids))
        phase="source_recheck"
        verify_staged(a.source)
        checks=sum(sum(r["checks"].values()) for r in reports.values())
        result.update(status="PASS_EARLY_SCENE_LIGHT_SAME_EXPORT",levels=reports,source_export_mapping_proven=True,
                      same_export_hierarchy_parity=True,distinct_scene_guids=True,source_unchanged=True,
                      lights=sum(r["selected_source_lights"] for r in reports.values()),
                      mapped_objects=sum(r["mapped_objects"] for r in reports.values()),checks=checks)
    except Exception as exc:
        result.update(phase=phase,reason=type(exc).__name__ if type(exc).__name__ in
                      {"Rejected","Unresolved","AuditError","ValueError","OSError","FileNotFoundError","KeyError"} else "Other")
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("GT_LIGHT_EARLY_SCENE_EXPORT "+json.dumps(result,sort_keys=True,separators=(",",":")))
    return 0 if result["status"]=="PASS_EARLY_SCENE_LIGHT_SAME_EXPORT" else 2

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","project","trace","w1","b02","output"):
        p.add_argument("--"+k,type=Path,required=True)
    raise SystemExit(run(p.parse_args()))

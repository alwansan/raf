"""G6: thirteen original single-Light scenes, one bounded actual export, no Unity or Player."""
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
  "level8": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level9": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level10": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level12": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level25": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 6,
    "depths": {
      "5": 1
    },
    "nonuniform": 1
  },
  "level26": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level27": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level28": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level31": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 4,
    "depths": {
      "3": 1
    },
    "nonuniform": 0
  },
  "level32": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level33": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level37": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  },
  "level39": {
    "lights": 1,
    "activation": {
      "enabled_active_hierarchy": 1
    },
    "visits": 3,
    "depths": {
      "2": 1
    },
    "nonuniform": 0
  }
}
PINS={
  "globalgamemanagers": [
    1914356,
    "6d1288cd08b91d8c321ed2526503404b64b978819985b9b7fa5a9a146c29a8f5",
    "ca92aec8af79dc1d315e5df4ccaafa4f6fe0898f"
  ],
  "globalgamemanagers.assets": [
    758412,
    "b549af329d48244d80f28cb3cce6cd0b17769176081c249dc4646e1d62c58e28",
    "4eabb7cb093ead2f2b0c8f3451dd953a9f5ff0c9"
  ],
  "sharedassets6.assets": [
    6607272,
    "0476792cfeffac19d16e920011ed8d2fb2da62973c2f09a8689bc59e1ac4b632",
    "abfd708f9bb5f5b7287ce4e1df524f816ed5d456"
  ],
  "level8": [
    3432968,
    "1e20c7c3508f03f3736c2b685e51359d7ef4ef59144bce695d7654c7ef8882ae",
    "a52d2085d59a937bdfeb6ca18506e829a3179176"
  ],
  "sharedassets8.assets": [
    9257796,
    "55477662f824670d0e38e8b9811e55850c7d25bb4e6aff837d08d933aa3e1823",
    "d62cc0bee5eec0d49de128a05813e4e4c5b1bf57"
  ],
  "sharedassets9.assets": [
    4442272,
    "a7ce9c85095d19712100c61329f198a54ff0c8a077426c2acc4f2b96af13c54c",
    "6816a6d8d4e374865462b6af4c25b11aa7ab1259"
  ],
  "level9": [
    4370048,
    "2d53731b5645722d985b3108e6714f5f56b65c2fddb4de33730fdbdd98cea46f",
    "a1579c5cc601c263f73611d05960c1ebab35fbf7"
  ],
  "sharedassets10.assets": [
    4912068,
    "acf445834adf92c0c9720055624a941270f3d728a4aca0264d736afb8358a313",
    "223010c6276a6642e40dbfb8245975f4fb7e8e50"
  ],
  "level10": [
    4915736,
    "2f058038da957e7ccd120767c6431b05331da694a1328d760ff5c60e52e6522b",
    "a6d98f7f7ed213f140edfcd14575a7d80d4cba83"
  ],
  "sharedassets11.assets": [
    3818268,
    "c29b47be055642500406c7f6e0cfad386a92875492406d1a848b68aa941ba7d6",
    "b0f43d175331c3d0ff12bffad8e334b37041d6c8"
  ],
  "level12": [
    6408532,
    "99529b95eb7231351604790f6c280bd48814c1b55d932d5ea77d33fe379f9542",
    "debdbd0177738ca7a0377dbbf3ba148a4760e3e7"
  ],
  "sharedassets12.assets": [
    4352984,
    "af58ae345e4e5f4e2bc49c21deb364f6c89acef8a4205b57133bf8d2790bad77",
    "148cbd5f89c756ff13637d38e3b33ca2395a14d2"
  ],
  "sharedassets13.assets": [
    5001500,
    "c40e4bb2372b01d32a4edb199990a6f4e613e860816288e5fa8cd4e30a8d0188",
    "cbad8069c439f87c563ef880b8703858a3fa1cfc"
  ],
  "level25": [
    8507616,
    "a1f194f103818a855ceabf317e333081517e3c6ad2b2e6b1611af2d69453dd31",
    "44585cde1ebe61d24f3222a317fcda8fe467b569"
  ],
  "sharedassets25.assets": [
    17611892,
    "b29ec028607fe74f9b0ac6fe55d0e565e26b29ac520bd80732c5a3bc851f7f67",
    "20b830a4e809d94b53e2620f1de77b8d42731fa3"
  ],
  "sharedassets26.assets": [
    4715876,
    "ced979b94e37e2b53704ee452e89300e447f95a0b8375ce23450139a48f6c783",
    "4c4bccabdaafc939cde4422663f49fbe00fc570b"
  ],
  "level26": [
    1153248,
    "e6b40ae4a8f86cbcef553230bd25e40b589e5b885adb49bf18644f37091f76cd",
    "3071a3dbe60aea27b276cd8a4f5f3b5faf2c304b"
  ],
  "sharedassets27.assets": [
    4915836,
    "24314ead4fe4255e15a818b5d162f1db6ff316ac3e28794409ebc6ee55e9d796",
    "9f853aadbabff4d851d3b06f3a0201d0760d03af"
  ],
  "level27": [
    1306904,
    "5e12b60b087367f3aa19ad66a906385bf4b592867bb7e7721e53997c847815be",
    "e452b6ece8d34fe82fe4533b56710b7f72330ee5"
  ],
  "sharedassets28.assets": [
    4214456,
    "8e520c05c667aab52cb816fbedd57d42eb23f078df7fdfeebc18457b79fbcbd9",
    "10eec1d7484ff384b3335698f7e2e845c51b3e8e"
  ],
  "level28": [
    994008,
    "033ca631126eb09672d722deac7e2ce78f406c14bd131c6c886e99325d2f8fbe",
    "c15f0269a74139271c5ebd830501bfb11b2afa1a"
  ],
  "sharedassets29.assets": [
    9198256,
    "1d1e3e9047e5d67df2dade7f85e32ff2873f1d07dc75611ade3e7d4be2bd8e8e",
    "f4a5eed14c659e03475adf9b7cd0b56a16062a7f"
  ],
  "level31": [
    2428320,
    "240fa2926afce581b03ae85cc09601c6ad8aec6aad9e2666253cb98bae3dfe2e",
    "92884377e1ac4dc5a5100840ad32069a1320f047"
  ],
  "sharedassets31.assets": [
    4124548,
    "00f686f4f6e62d9059a47edd24434954f4d0b081b8205c9847e2e08ce93ab955",
    "834b3e30ed8ec28fd8c3a1a6315e67e99c979c2b"
  ],
  "sharedassets32.assets": [
    3909716,
    "8d472472cdc88e5c5d5436392418b53fce6286fd4aed38d24b4fc953f4d824bc",
    "e7f10216a6931c2db96e1eee3068e88dd2c6e645"
  ],
  "level32": [
    1317544,
    "c527c55f9ee411b9db8d36cb4ab5d0b7f2e82a5f8c99388a1ef8b11307ea8da6",
    "2fad8fa6ff3cd1ba6fa0f226749d0e7a1476e566"
  ],
  "sharedassets33.assets": [
    3867576,
    "4f0da67bb1594da4a529d598ce914ced3b0116e29ebdef0095d090035b6cc051",
    "26f84d7d5b690d9c010914282b81239243cc0eb8"
  ],
  "level33": [
    2507592,
    "859a97705cb0570fcd8d4bd894c5b87e6b4c4f8e1e92752a16a43a7518b8126c",
    "cdecb01d905be51a4662db92edc9a9516fa2dc20"
  ],
  "sharedassets34.assets": [
    13612772,
    "c422af7ca6e4153ef9abe8e6522123ee089b82b90d85b29223db011987dcdb9e",
    "d81c08bef3ea921e06a36224f0e44565ba27d81b"
  ],
  "level37": [
    293840,
    "6b6276d92ef94d7729239c730525721e392e551c0d23a40cdb3b103e2cf3e1a6",
    "95054d2b997614cd42bbb622626e74f65991a74c"
  ],
  "sharedassets37.assets": [
    5464060,
    "c93e4b7e9579a5385835b3b0fd85611402622f2f20d9b37e6171904202d1dd3f",
    "677d3b682b933b45a2d1da6f5bdf5244e82eebd0"
  ],
  "sharedassets38.assets": [
    4444508,
    "c9f6f9e5f2910ed830f7e4bd24a67729303cf878da4e2078f587c6568b596012",
    "32a88441422fec1f031635d0d5f4dff335c7684e"
  ],
  "level39": [
    202252,
    "8be4fd42f444ab37c58a4eef9ddb7e196bfde7ad186d9edf5cd2d9d4b2e0cf07",
    "88f2030a20371db3aabe6eeaeaacdc0d7eba4776"
  ],
  "sharedassets39.assets": [
    4309804,
    "218564a191697b42304780da2499b35aa923bebaf49cd4010c8e867dbcde793d",
    "c6fa3f4f60274692390900a4b8a63493a3eee97e"
  ]
}
HISTORY=Path("clients/GT/sessions/20261202-final-light-hierarchy/actual-46819000207.json")
HISTORY_BLOB="94ce95dfbae8951d128ca3cd6d93db15b854a3e6"

def sparse_counter_matches(counts, key, expected):
    value = counts.get(key, 0)
    return type(value) is int and value == expected

def history():
    raw=HISTORY.read_bytes()
    require(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==HISTORY_BLOB,"history_pin")
    h=json.loads(raw)
    require(h["run"]==46819000207 and h["job"]==143247711470,"history_run")
    for scene,spec in SPECS.items():
        l=h["official_aggregate"]["levels"][scene.removeprefix("level")]; c=l["counts"]
        require(l["source_verified"] is True and l["status"]=="PASS_COMPLETE_SOURCE_HIERARCHY" and
                l["sha256"]==PINS[scene][1] and l["bytes"]==PINS[scene][0] and
                c["light_headers"]==c["light_enabled_yes"]==spec["lights"] and
                c["serialized_light_and_hierarchy_active"]==spec["activation"]["enabled_active_hierarchy"] and
                sparse_counter_matches(c,"serialized_light_and_hierarchy_inactive",spec["lights"]-spec["activation"]["enabled_active_hierarchy"]) and
                c.get("owner_self_active_no",0)==spec["activation"].get("enabled_inactive_self",0) and
                c.get("self_active_but_ancestor_inactive",0)==spec["activation"].get("enabled_inactive_ancestor",0) and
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

def stage_pins(pins):
    return {"Raft_Data/"+k:(v[0],v[1]) for k,v in pins.items()}

def authenticate(source,destination):
    history()
    require(check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==ZIP2_SHA,"source_commit")
    manifest=source/"RAFT_FILE_MANIFEST.tsv"
    hash_file(manifest,manifest.stat().st_size,same.MANIFEST)
    root=source/"Raft"/"Raft_Data";safe(root)
    require({p.name for p in root.iterdir()}==set(PINS),"source_provider_population")
    for name,(size,digest,blob) in PINS.items():
        require(hash_file(root/name,size,blob)==digest,"source_file_hash")
    result=stage(source,destination,stage_pins(PINS))
    require(not result["lfs_used"] and len(result["owners"])==len(PINS)
            and result["verified_bytes"]==159292836,"source_stage")
    verify_staged(destination)
    return {"source_commit":ZIP2_SHA,"manifest_blob":same.MANIFEST,"verified_files":len(PINS),
            "verified_bytes":result["verified_bytes"],"split_parts_verified":0,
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
        result.update(status="PASS_THIRTEEN_SCENE_LIGHT_SAME_EXPORT",levels=reports,source_export_mapping_proven=True,
                      same_export_hierarchy_parity=True,distinct_scene_guids=True,source_unchanged=True,
                      lights=sum(r["selected_source_lights"] for r in reports.values()),
                      mapped_objects=sum(r["mapped_objects"] for r in reports.values()),checks=checks)
    except Exception as exc:
        result.update(phase=phase,reason=type(exc).__name__ if type(exc).__name__ in
                      {"Rejected","Unresolved","AuditError","ValueError","OSError","FileNotFoundError","KeyError"} else "Other")
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("GT_LIGHT_THIRTEEN_SCENE_EXPORT "+json.dumps(result,sort_keys=True,separators=(",",":")))
    return 0 if result["status"]=="PASS_THIRTEEN_SCENE_LIGHT_SAME_EXPORT" else 2

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","project","trace","w1","b02","output"):
        p.add_argument("--"+k,type=Path,required=True)
    raise SystemExit(run(p.parse_args()))

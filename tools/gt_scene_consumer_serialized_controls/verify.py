"""Independently validate the source-free Unity scene consumer controls.

Only aggregate counts are emitted. No original acquisition or runtime claims.
"""
import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path

VARIANTS=("base","type2","repaired","missing","wronglocal","decoy")
MISSING="abcdef0123456789abcdef0123456789"
RUN=re.compile(r"[0-9]+-[0-9]+-[0-9a-f]{40}")
GUID=re.compile(r"[0-9a-f]{32}")
SHA=re.compile(r"[0-9a-f]{64}")

def need(condition):
    if not condition:
        raise ValueError("GT_SCENE_CONTROL_INCONCLUSIVE")

def data(path,limit=1024*1024):
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=limit)
    raw=path.read_bytes()
    need(0<len(raw)<=limit)
    return raw

def slot(guid,local=7200000,kind=3):
    return f"  slot: {{fileID: {local}, guid: {guid}, type: {kind}}}".encode("ascii")

def variants(raw,target,decoy,script,ids):
    base=slot(target)
    need(raw.count(base)==3)
    need(raw.count(f"  m_Script: {{fileID: 11500000, guid: {script}, type: 3}}".encode("ascii"))==3)
    headers=re.findall(rb"(?m)^--- !u!114 &(-?[0-9]+)\r?$",raw)
    need(len(headers)==3 and len(set(headers))==3)
    need({str(int(h)%(1<<64)) for h in headers}==set(ids) and len(ids)==3)
    alt=raw.replace(base,slot(target,kind=2))
    repaired=alt.replace(slot(target,kind=2),base)
    need(repaired==raw and len(alt)==len(raw) and sum(x!=y for x,y in zip(alt,raw))==3)
    return (raw,alt,repaired,raw.replace(base,slot(MISSING)),
            raw.replace(base,slot(target,local=7200001)),raw.replace(base,slot(decoy)))

def load(path):
    return json.loads(data(path,65536))

def verify(project,private,run):
    need(RUN.fullmatch(run))
    q=load(private/"fixture.json")
    need(set(q)=={"runId","scriptGuid","targetGuid","decoyGuid","shaderGuids","componentIds","sceneHashes"})
    need(q["runId"]==run and data(private/"editor-output-private",1024).decode().strip()==run)
    gs=q["shaderGuids"];ids=q["componentIds"];hashes=q["sceneHashes"]
    need(type(gs) is list and len(gs)==7 and all(type(g) is str and GUID.fullmatch(g) and int(g,16)>0 for g in gs))
    need(len(set(gs))==7 and MISSING not in gs and gs[:2]==[q["targetGuid"],q["decoyGuid"]])
    need(GUID.fullmatch(q["scriptGuid"]) and q["scriptGuid"] not in gs)
    need(len(ids)==9 and all(type(x) is str and x.isdecimal() and 0<int(x)<1<<64 for x in ids))
    need(len(hashes)==18 and all(type(x) is str and SHA.fullmatch(x) for x in hashes))
    root=project/"Assets/Probe"
    need(root.is_dir() and not root.is_symlink())
    need({p.name for p in root.glob("*.unity")}=={f"{v}{i}.unity" for v in VARIANTS for i in range(3)})
    need({p.name for p in root.glob("*.compute")}=={f"shader{i}.compute" for i in range(7)})
    for i,g in enumerate(gs):
        meta=data(root/f"shader{i}.compute.meta",65536)
        need(re.findall(rb"(?m)^guid: ([a-f0-9]{32})\r?$",meta)==[g.encode()])
        need(b"ComputeShaderImporter:" in meta)
    scriptmeta=data(project/"Assets/GTSceneConsumer.cs.meta",65536)
    need(re.findall(rb"(?m)^guid: ([a-f0-9]{32})\r?$",scriptmeta)==[q["scriptGuid"].encode()])
    for i in range(3):
        base=data(root/f"base{i}.unity")
        expected=variants(base,gs[0],gs[1],q["scriptGuid"],ids[3*i:3*i+3])
        for j,v in enumerate(VARIANTS):
            actual=data(root/f"{v}{i}.unity")
            need(actual==expected[j] and hashlib.sha256(actual).hexdigest()==hashes[6*i+j])
    a=load(private/"result.json");b=load(private/"restart-result.json")
    need(a==b)
    keys={"runId","unityVersion","phase","guardVerified","vulkan","authoredOnly","sourceFilesUnchanged","importedShaders","exactScriptObjects","sceneOpens","objectIds","serializedFields","exactTarget","nullValue","exactDecoy","other","production","device","XAPK","dispatchExecuted","originalSceneLoaded","runtimeBindingVerified"}
    need(set(a)==keys and a["runId"]==run and a["unityVersion"]=="2021.3.45f2" and a["phase"]=="complete")
    need(all(a[k] is True for k in ("guardVerified","vulkan","authoredOnly","sourceFilesUnchanged")))
    need(all(a[k] is False for k in ("production","device","XAPK","dispatchExecuted","originalSceneLoaded","runtimeBindingVerified")))
    counts={"importedShaders":7,"exactScriptObjects":54,"sceneOpens":18,"objectIds":54,"serializedFields":54}
    need(all(type(a[k]) is int and a[k]==v for k,v in counts.items()))
    names=("exactTarget","nullValue","exactDecoy","other")
    need(all(type(a[k]) is list and len(a[k])==6 and all(type(x) is int and 0<=x<=9 for x in a[k]) for k in names))
    rows=[[a[k][i] for k in names] for i in range(6)]
    need(all(sum(row)==9 for row in rows))
    need(rows[0]==rows[2]==[9,0,0,0] and rows[3]==[0,9,0,0] and rows[5]==[0,0,9,0])
    return dict(status="OBSERVED_AUTHORED_SCENE_SERIALIZED_CONSUMER_CONTROLS",unity=True,source_free=True,
        variants=list(VARIANTS),partition_columns=list(names),partition=rows,editor_processes=2,
        imported_compute_candidates=7,scene_opens_per_process=18,serialized_field_rows_per_process=54,
        exact_script_component_rows_per_process=54,exact_local_component_id_rows_per_process=54,
        exact_type_byte_edits=9,exact_repaired_bytes=True,all_scene_bytes_unchanged=True,fresh_editor_exact_replay=True,
        original_scene_loaded=False,original_semantic_binding_verified=False,dispatch_executed=False,production=False,device=False,XAPK=False)

def selftest():
    target="a"*32;decoy="b"*32;script="c"*32
    raw=b"%YAML 1.1\n"+b"".join(f"--- !u!114 &{i}\nMonoBehaviour:\n  m_Script: {{fileID: 11500000, guid: {script}, type: 3}}\n".encode()+slot(target)+b"\n" for i in (1,2,3))
    ids=["1","2","3"]
    a=variants(raw,target,decoy,script,ids)
    need(a[0]==a[2] and a[1].count(slot(target,kind=2))==3)
    need(a[3].count(slot(MISSING))==3 and a[4].count(slot(target,local=7200001))==3 and a[5].count(slot(decoy))==3)
    cases=((raw.replace(slot(target),slot(target,kind=2),1),script,ids),
           (raw.replace(b"&2\n",b"&1\n"),script,ids),
           (raw,decoy,ids),
           (raw,script,["1","2","4"]))
    for text,s,i in cases:
        try:variants(text,target,decoy,s,i)
        except ValueError:pass
        else:raise ValueError("GT_SCENE_CONTROL_NEGATIVE_ACCEPTED")
    print("GT_SCENE_CONTROL_VERIFIER_SELFTEST_PASS=6")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for name in ("project","private","output"):p.add_argument("--"+name,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.selftest:selftest();return
    try:r=verify(a.project,a.private,a.run)
    except Exception:raise SystemExit("GT_SCENE_CONTROL_INDEPENDENT_INCONCLUSIVE") from None
    with a.output.open("x",encoding="utf-8") as f:json.dump(r,f,sort_keys=True)
    print("GT_SCENE_CONSUMER_CONTROL "+json.dumps(r,sort_keys=True))
if __name__=="__main__":main()

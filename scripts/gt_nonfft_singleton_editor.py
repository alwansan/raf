"""Private singleton original DXBC -> Unity ComputeShader import witness (no dispatch)."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,chain,PHASES,command,module,is_compute,reflect
from scripts.gt_zip2_payloads import fingerprint,safe

RUN=re.compile(r"[0-9]+-[0-9]+-[0-9a-f]{40}")
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}")
def need(ok):
    if not ok:raise ValueError("contract")
def read(p,limit):
    safe(p);need(p.is_file() and 0<p.stat().st_size<=limit)
    return json.loads(p.read_text(encoding="utf-8"))
def write(p,content):
    safe(p)
    with p.open("xb") as f:f.write(content)
def rename_entry(hlsl,name):
    need(type(name) is str and IDENT.fullmatch(name))
    need(type(hlsl) is str and 0<len(hlsl)<=1024*1024)
    # Strict entrypoint-only rewrite; never globally rename arbitrary tokens.
    need(len(re.findall(r"\bmain\b",hlsl))==1)
    need(len(re.findall(r"\bvoid\s+main\s*\(",hlsl))==1)
    need(name=="main" or re.search(r"\b"+re.escape(name)+r"\b",hlsl) is None)
    return re.sub(r"\bmain\b",name,hlsl,count=1)
def candidate_source(raw,group,name,scratch):
    need(chain(raw,group,scratch)==PHASES[11])
    hlsl=rename_entry((scratch/"converted.comp.hlsl").read_text(encoding="utf-8"),name)
    p=scratch/"renamed.comp.hlsl";p.write_text(hlsl,encoding="utf-8")
    out=scratch/"renamed.spv"
    need(command(["glslangValidator","-V","-D","-S","comp","-e",name,"-o",str(out),str(p)]))
    need(command(["spirv-val","--target-env","vulkan1.1",str(out)]))
    need(is_compute(module(out),group) and reflect(out)==reflect(scratch/"direct.spv"))
    return ("#pragma kernel "+name+"\n#pragma only_renderers vulkan\n#pragma target 5.0\n"+hlsl).encode()
def prepare(root,prior,private,state,scratch,run):
    import UnityPy
    need(RUN.fullmatch(run) and not private.exists() and not state.exists())
    r=read(prior,65536)
    need(r["actual_run"]==47155635689 and r["conclusions"]["actual"]=="success")
    a=r["observed"];need(a["indexQueries"]==22 and a["indexReturned"]==0 and a["findReturned"]==14)
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    private.mkdir(mode=0o700);seen=set();rows=[]
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id));need(key in PINS and key not in seen)
            seen.add(key);digest,num=PINS[key];raw=obj.get_raw_data()
            need(hashlib.sha256(raw).hexdigest()==digest)
            tree=obj.read_typetree();ks=entries(tree,num)
            if key==FFT or num!=1:continue
            a=classify_object(tree,raw,num)
            need(tuple(a[k] for k in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(1,1,1,0,0))
            binary,group=exact_program(ks[0]);name=ks[0]["name"]
            with tempfile.TemporaryDirectory(prefix="gt-singleton-",dir=scratch) as t:
                source=candidate_source(binary,group,name,Path(t))
            file=str(len(rows))+".compute";write(private/file,source)
            rows.append(dict(file=file,name=name,x=group[0],y=group[1],z=group[2],
                             sha=fingerprint(private/file)[1]))
        del env
    need(seen==set(PINS) and len(rows)==4)
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    write(private/"query.json",(json.dumps({"rows":rows},sort_keys=True)+"\n").encode())
    write(state,(json.dumps(dict(run=run,inputs={p.name:list(fingerprint(p)) for p in private.iterdir()}),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_SINGLETON_STAGE_PASS objects=4 renamed_roundtrip=4",flush=True)
COUNTERS=("admitted","imported","importerMatches","hasKernel","findIndexZero","workgroupReturned","workgroupExact","sourceUnchanged")
FLAGS=("guardVerified","vulkan","controlPass","targetsRemoved","dispatchExecuted","gamePlayerBuilt","deviceTested")
def validate(r,run):
    need(type(r) is dict and set(r)=={"runId","unityVersion","phase",*COUNTERS,*FLAGS})
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["phase"]=="complete")
    need(all(type(r[k]) is int and 0<=r[k]<=4 for k in COUNTERS))
    need(all(type(r[k]) is bool for k in FLAGS))
    need(all(r[k] for k in FLAGS[:4]) and not any(r[k] for k in FLAGS[4:]))
    need(r["admitted"]==r["sourceUnchanged"]==4)
    need(r["workgroupExact"]<=r["workgroupReturned"]<=r["findIndexZero"]<=r["imported"]<=4)
    need(r["hasKernel"]<=r["imported"] and r["importerMatches"]<=r["imported"])
    return {k:r[k] for k in COUNTERS}
def verify(root,private,state,editor,run,outcome,output):
    saved=read(state,65536);need(saved["run"]==run and RUN.fullmatch(run))
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    need(all(list(fingerprint(private/n))==v for n,v in saved["inputs"].items()))
    need((private/"editor-output-private").read_text().strip()==run and outcome=="success")
    need(not (editor/"Assets/Probe").exists() and not (editor/"Assets/Probe.meta").exists())
    need(not any((editor/"Assets").rglob("*.compute")))
    c=validate(read(private/"result.json",8192),run)
    r=dict(status="COMPLETE_NONFFT_SINGLETON_TRANSLATED_UNITY_IMPORT_OBSERVATION",**c,
           authenticated_single_entry_objects=4,renamed_hlsl_roundtrip_structural_match=4,
           vulkan_editor_control_pass=True,source_rehash_verified=True,private_inputs_unchanged=True,
           original_guid_installed=False,original_resource_bindings_verified=False,
           original_runtime_indices_verified=False,semantic_or_numeric_parity=False,
           dispatch_executed=False,full_dependency_closure=False,production=False,unity=True,device=False,XAPK=False)
    write(output,(json.dumps(r,sort_keys=True)+"\n").encode());print("GT_NONFFT_SINGLETON_EDITOR "+json.dumps(r,sort_keys=True),flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","scratch","editor","output"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome")
    a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a.root,a.prior,a.private,a.state,a.scratch,a.run)
        else:verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,a.output)
    except Exception:
        print("GT_NONFFT_SINGLETON_EDITOR_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

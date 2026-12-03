"""Private distinct-name object assembly; retain conflict object outside assembly."""
import argparse,hashlib,json,re,tempfile
from collections import Counter
from pathlib import Path
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program
from scripts.gt_nonfft_joint_editor import stage,calibrate
from scripts.gt_nonfft_selected_directive_editor import selected
from scripts.gt_nonfft_dxc_directive_ab import variant,DIRECTIVE
from scripts.gt_nonfft_singleton_editor import RUN,need,read,write
from scripts.gt_zip2_payloads import fingerprint

IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}")
def admit(r):
    need(r["actual_run"]==47219898726 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"] is True and r["independent_verifier_passed"] is True)
    o=r["observed"]
    need(o["object_counts"]==[4,3,1] and o["entry_counts"]==[4,6,12] and o["pair_count"]==12 and o["pair_difference_counts"]==[0,0,12,12,12] and o["selector_mask_counts"]==[12,0,0,0])
    need(o["key_shapes_unique_repeated"]==[[10,0,0,0,0,0],[12,0,0,0,0,0]] and o["source_rehash_verified"] is True)
    need(o["multi_entry_object_assembly_verified"] is False and o["original_runtime_indices_verified"] is False)

def layout(root):
    import UnityPy
    seen=set();groups=[];total=0
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            k=(owner,int(obj.path_id));need(k in PINS and k not in seen);seen.add(k)
            digest,n=PINS[k];raw=obj.get_raw_data();need(hashlib.sha256(raw).hexdigest()==digest)
            t=obj.read_typetree();ks=entries(t,n)
            if k==FFT:continue
            c=classify_object(t,raw,n);need(c["joined"]==c["typed"]==c["raw_executable"]==n and c["typed_unmatched"]==c["raw_unmatched"]==0)
            freq=Counter(x["name"] for x in ks);r=[]
            for e in ks:
                _,g=exact_program(e);r.append((e["name"],tuple(g),freq[e["name"]]>1));total+=1
            groups.append(r)
        del env
    need(seen==set(PINS) and total==22 and sorted(map(len,groups))==[1,1,1,1,2,2,2,12])
    need(sum(any(x[2] for x in g) for g in groups)==1)
    return groups

def body(raw,name):
    need(type(raw) is bytes and IDENT.fullmatch(name) is not None)
    header=("#pragma kernel "+name+"\n#pragma only_renderers vulkan\n#pragma target 5.0\n").encode()
    need(raw.startswith(header) and len(raw)<=1024*1024+512)
    b=raw[len(header):]
    need(b and not re.search(rb"(?m)^[ \t]*#[ \t]*pragma\b",b))
    return b

def assemble(rows):
    need(len(rows) in (1,2) and len({r[0] for r in rows})==len(rows))
    need(all(type(r[2]) is bool for r in rows))
    blocks=[];pragmas=[]
    for i,(name,raw,dxc) in enumerate(rows):
        token=("GT_OBJECT_SLOT_"+str(i)).encode();b=body(raw,name)
        need(token not in b and not re.search(rb"GT_OBJECT_SLOT_[01]\b",b))
        pragmas.append(b"#pragma kernel "+name.encode()+b" "+token+b"\n")
        prefix=b"#if defined("+token+b")\n";suffix=b"\n#endif\n"
        block=prefix+b+suffix;need(block[len(prefix):-len(suffix)]==b);blocks.append(block)
    use_dxc=any(r[2] for r in rows)
    header=b"".join(pragmas)+b"#pragma only_renderers vulkan\n#pragma target 5.0\n"+(DIRECTIVE if use_dxc else b"")
    out=header+b"".join(blocks);need(len(out)<=2*1024*1024+2048)
    return out,use_dxc,sum(use_dxc and not r[2] for r in rows)

def prepare(a):
    need(RUN.fullmatch(a.run) and not a.private.exists() and not a.state.exists())
    admit(read(a.prior,65536));need(calibrate(a.scratch)==4)
    groups=layout(a.root);a.private.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(prefix="gt-assembly-stage-",dir=a.scratch) as td:
        base=Path(td)/"base";m=stage(a.root,a.helper,a.compiler,a.scratch,base)
        rows=read(base/"query.json",65536)["rows"];ids=set(selected(rows))
        need(m["offline_image_signatures_exact"]==80 and m["offline_admitted_source_final_names_exact"]==58)
        pos=0;objects=[];excluded=0;targeted=0;collateral=0;dxc_objects=0
        for g in groups:
            r=rows[pos:pos+len(g)]
            need(len(r)==len(g))
            for j,(x,(name,group,rep)) in enumerate(zip(r,g)):
                need(x["file"]==str(pos+j)+".compute" and x["name"]==name and tuple(x[k] for k in ("x","y","z"))==group and x["repeated"]==rep)
                need(fingerprint(base/x["file"])[1]==x["sha"])
            if any(x[2] for x in g):
                need(len(g)==12 and all(x[2] for x in g) and not any(pos+j in ids for j in range(len(g))))
                excluded+=len(g);pos+=len(g);continue
            data=[(x["name"],(base/x["file"]).read_bytes(),pos+j in ids) for j,x in enumerate(r)]
            if len(data)==1:
                name,raw,dxc=data[0];payload=variant(raw) if dxc else raw;use=dxc;extra=0
            else:payload,use,extra=assemble(data)
            file=str(len(objects))+".compute";write(a.private/file,payload)
            objects.append(dict(file=file,sha=fingerprint(a.private/file)[1],kernels=[dict(name=x["name"],x=x["x"],y=x["y"],z=x["z"]) for x in r],directive=use,collateral=extra))
            targeted+=sum(v[2] for v in data);collateral+=extra;dxc_objects+=int(use);pos+=len(g)
        need(pos==22 and excluded==12 and len(objects)==7 and sum(len(x["kernels"]) for x in objects)==10 and targeted==2)
    write(a.private/"query.json",(json.dumps(dict(objects=objects),sort_keys=True)+"\n").encode())
    write(a.state,(json.dumps(dict(run=a.run,inputs={p.name:list(fingerprint(p)) for p in a.private.iterdir()},targeted=targeted,collateral=collateral,dxc_objects=dxc_objects),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_DISTINCT_OBJECT_STAGE_PASS objects=7 entries=10 excluded=12",flush=True)

def verify(a):
    saved=read(a.state,65536);need(saved["run"]==a.run and RUN.fullmatch(a.run) and saved["targeted"]==2)
    need(all(fingerprint(a.root/k)==v for k,v in OWNERS.items()) and all(list(fingerprint(a.private/k))==v for k,v in saved["inputs"].items()))
    need((a.private/"editor-output-private").read_text().strip()==a.run and a.outcome=="success")
    need(not (a.editor/"Assets/Probe").exists() and not (a.editor/"Assets/Probe.meta").exists() and not any((a.editor/"Assets").rglob("*.compute")))
    r=read(a.private/"result.json",8192)
    yes=("guardVerified","vulkan","controlPass","targetsRemoved"); counts=("objects","importedObjects","importerMatches","entries","hasKernel","indexExact","workgroupReturned","workgroupExact","sourceUnchanged","singletonExact","multiExact")
    need(set(r)=={"runId","unityVersion","phase",*yes,*counts} and r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2" and r["phase"]=="complete" and all(r[k] is True for k in yes))
    need(all(type(r[k]) is int and 0<=r[k]<=10 for k in counts))
    need(r["objects"]==r["sourceUnchanged"]==7 and r["entries"]==10 and r["importerMatches"]<=r["importedObjects"]<=7)
    need(r["workgroupExact"]<=r["workgroupReturned"]<=r["indexExact"]<=r["hasKernel"]<=10 and r["singletonExact"]<=4 and r["multiExact"]<=6 and r["singletonExact"]+r["multiExact"]==r["workgroupExact"])
    exact=r["importedObjects"]==r["importerMatches"]==7 and r["hasKernel"]==r["indexExact"]==r["workgroupExact"]==10
    out=dict(status="COMPLETE_NONFFT_DISTINCT_OBJECT_EDITOR",**{k:r[k] for k in counts},isolated_distinct_object_assembly_exact=exact,excluded_conflicting_entries=12,targeted_directive_entries=2,collateral_directive_entries=saved["collateral"],directive_objects=saved["dxc_objects"],source_rehash_verified=True,private_inputs_unchanged=True,original_runtime_indices_verified=False,original_resource_bindings_verified=False,semantic_or_numeric_parity=False,actual_compiler_backend_verified=False,dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)
    write(a.output,(json.dumps(out,sort_keys=True)+"\n").encode());print("GT_NONFFT_DISTINCT_OBJECT_EDITOR "+json.dumps(out,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a)
        else:verify(a)
    except Exception as e:
        k=type(e).__name__;print("GT_NONFFT_DISTINCT_OBJECT_INCONCLUSIVE "+(k if k in ("ValueError","TypeError","KeyError","OSError","RuntimeError") else "Other"),flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

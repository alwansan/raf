"""Private exact kernel-name/ordinal query for static managed-call evidence.

No execution of original code, no printed names, no inferred receiver or selector.
"""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_compute_managed_query import DLL_PIN
from scripts.gt_zip2_payloads import fingerprint,safe

def need(ok):
    if not ok:raise ValueError("kernel_call_gate")

def partition(objects):
    need(len(objects)==9 and set(objects)==set(PINS))
    result=[]
    for k in sorted(objects):
        names=objects[k]
        need(len(names)==PINS[k][1] and all(type(n) is str and 0<len(n)<=256 and not any(c in n for c in ("\0","\r","\n")) for n in names))
        counts=Counter(names)
        for n in dict.fromkeys(names):
            ordinals=[i for i,v in enumerate(names) if v==n]
            cat=0 if k==FFT else 1 if counts[n]==1 else 2
            result.append(dict(name=n,category=cat,object_index=sorted(objects).index(k),ordinals=ordinals))
    need(sum(x["category"]==1 for x in result)==10 and sum(x["category"]==2 for x in result)==4)
    need(all(len(x["ordinals"])==3 for x in result if x["category"]==2))
    return result

def query(root):
    import UnityPy
    objects={}
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            k=(owner,int(obj.path_id));need(k in PINS and k not in objects)
            digest,n=PINS[k];raw=obj.get_raw_data()
            need(hashlib.sha256(raw).hexdigest()==digest)
            t=obj.read_typetree();ks=entries(t,n)
            if k!=FFT:
                r=classify_object(t,raw,n);need(r["typed"]==r["joined"]==r["raw_executable"]==n and r["typed_unmatched"]==r["raw_unmatched"]==0)
            objects[k]=[x["name"] for x in ks]
        del env
    return partition(objects)

def admit(r):
    need(r["actual_run"]==47221754686 and r["conclusions"]["actual"]=="success" and r["conclusions"]["plan"]=="success" and r["private_cleanup_success"] is True and r["independent_verifier_passed"] is True)
    o=r["observed"]
    need(o["isolated_distinct_object_assembly_exact"] is True and o["importedObjects"]==7 and o["indexExact"]==o["workgroupExact"]==10 and o["excluded_conflicting_entries"]==12)
    need(o["original_runtime_indices_verified"] is False and o["original_resource_bindings_verified"] is False and o["dispatch_executed"] is False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","dll","receipt","output"):p.add_argument(k,type=Path)
    a=p.parse_args()
    try:
        safe(a.output);need(not a.output.exists() and not a.output.is_relative_to(a.root) and fingerprint(a.dll)==DLL_PIN)
        admit(json.loads(a.receipt.read_text()))
        rows=query(a.root)
        need(fingerprint(a.dll)==DLL_PIN and all(fingerprint(a.root/n)==v for n,v in OWNERS.items()))
        with a.output.open("x",encoding="utf-8") as f:json.dump(dict(rows=rows),f)
        print("GT_NONFFT_KERNEL_CALL_QUERY_PASS objects=9 nonfft_groups=14 repeated_groups=4",flush=True)
    except Exception:
        print("GT_NONFFT_KERNEL_CALL_QUERY_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

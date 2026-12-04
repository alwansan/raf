"""Classify authored Unity Vulkan compiler API binary layout, without guessing.
Recognize raw SPIR-V, exact bounded Unity snippet table, or existing Unity
serialized subprogram wrapper. Decode pinned SMOL-V only through its public
decoder and validate every recovered module. Unknown layouts stay unknown.
"""
import argparse, json, os, struct, subprocess, tempfile, unittest
from collections import Counter
from pathlib import Path
from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
MAGIC=b"\x03\x02\x23\x07"
SMOL=b"LOMS"
def need(b,m):
    if not b:raise ValueError(m)
def snippets(data):
    # Use the same six-slot table contract as the existing serialized reader,
    # but for a bare compiler result. Every range must be valid and disjoint.
    need(len(data)>=12,"snippet_short")
    spans=[];boundary=len(data)
    for pos in range(4,52,8):
        if pos+8>boundary:break
        off,n=struct.unpack_from("<II",data,pos)
        if not n:continue
        need(off>=pos+8 and off+n<=len(data),"snippet_extent")
        need(data[off:off+4] in (MAGIC,SMOL),"snippet_magic")
        spans.append((off,off+n));boundary=min(boundary,off)
    need(spans and all(a>=4 for a,b in spans),"snippet_empty")
    ordered=sorted(spans)
    need(all(b<=c for (_,b),(c,_) in zip(ordered,ordered[1:])),"snippet_overlap")
    need(all(data[a:a+4] in (MAGIC,SMOL) for a,b in ordered),"snippet_magic")
    return [data[a:b] for a,b in spans]
def extract(data):
    if not data:return "empty",[]
    if data.startswith(MAGIC):return "raw_spirv",[data]
    if data.startswith(SMOL):return "raw_smolv",[data]
    try:
        mods=list(unity_vulkan_modules(data))
        if mods and all(x[:4] in (MAGIC,SMOL) for x in mods):return "serialized_subprogram",mods
    except (ValueError,struct.error):pass
    try:return "bare_snippet_table",snippets(data)
    except (ValueError,struct.error):return "unrecognized",[]
def decode(mod,decoder,folder,index):
    if mod.startswith(SMOL):
        q=subprocess.run([str(decoder)],input=mod,capture_output=True,timeout=30)
        need(q.returncode==0 and 20<=len(q.stdout)<=16*1024*1024,"smolv_decode")
        mod=q.stdout
    models=spirv_execution_models(mod)
    need(len(models)==1 and models<={0,4},"unexpected_execution_model")
    p=folder/("module-%d.spv"%index);p.write_bytes(mod)
    q=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(p)],capture_output=True,timeout=30)
    need(q.returncode==0,"spirv_validation")
    return next(iter(models))
class Controls(unittest.TestCase):
    def test_raw(self):self.assertEqual(extract(MAGIC+b"\0"*16),("raw_spirv",[MAGIC+b"\0"*16]))
    def test_empty(self):self.assertEqual(extract(b""),("empty",[]))
    def test_unknown(self):self.assertEqual(extract(b"bad!"),("unrecognized",[]))
    def test_two_snippets(self):
        a=MAGIC+b"\0"*16;b=SMOL+b"\0"*16
        d=struct.pack("<IIIII",0,20,len(a),20+len(a),len(b))+a+b
        self.assertEqual(snippets(d),[a,b])
    def test_overlap(self):
        a=MAGIC+b"\0"*16
        with self.assertRaises(ValueError):snippets(struct.pack("<IIIII",0,20,20,20,20)+a)
    def test_invalid_range(self):
        with self.assertRaises(ValueError):snippets(struct.pack("<III",0,12,99)+MAGIC)
def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--decoder",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=json.loads((a.private/"api-result.json").read_text())
    need(r["runId"]==os.environ["GT_MIP_RUN_ID"] and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True,"guard")
    need(r["phase"]=="complete" and r["editorVulkan"] is True and r["shaderScope"] is True and len(r["rows"])==16,"environment")
    rows=[];expected=set()
    with tempfile.TemporaryDirectory(prefix="gt-api-authored-",dir=a.private) as tmp:
        folder=Path(tmp)
        for i,q in enumerate(r["rows"]):
            key=(i//8,(i//4)%2,(i//2)%2,i%2)
            fields={"target":1,"route":1,"stage":1,"external":1,"preprocessLength":1024*1024,"markerCount":2,"byteCount":16*1024*1024,"errors":1024}
            flags=("preprocessSuccess","markerExact","compileSuccess","exception")
            need(tuple(q[k] for k in ("target","route","stage","external"))==key and all(type(q[k]) is int and 0<=q[k]<=n for k,n in fields.items()) and all(type(q[k]) is bool for k in flags),"row_shape")
            name="api-"+"".join(map(str,key))+".bin";f=a.private/name
            raw=f.read_bytes() if q["byteCount"] else b""
            if raw:expected.add(name)
            need(len(raw)==q["byteCount"] and (bool(raw)==f.is_file()),"byte_count")
            kind,mods=extract(raw);models=Counter();fail=0
            for j,m in enumerate(mods):
                try:models[str(decode(m,a.decoder,folder,j))]+=1
                except Exception:fail+=1
            rows.append({**{k:q[k] for k in fields},**{k:q[k] for k in flags},"format":kind,"module_count":len(mods),"validated_vertex_modules":models["0"],"validated_fragment_modules":models["4"],"decode_or_validation_failures":fail})
        need({p.name for p in a.private.glob("api-*.bin")}==expected,"binary_population")
    # Only authored safe bounded aggregate rows; do not emit raw bytes or names.
    out=dict(status="OBSERVED_AUTHORED_UNITY_VARIANT_API",prior_actual_run=47378923576,rows=rows,source_free=True,original_payload_exported=False,production=False,device=False,XAPK=False)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_UNITY_VARIANT_API "+json.dumps(out,sort_keys=True))
    return 0
if __name__=="__main__":raise SystemExit(main())

"""Authored-only Unity compiler SPIR-V debug-name retention witness.
No original acquisition, inferred alias, binding identity, or runtime claim.
Compare ordinary combined API versus external individual stage returns and
same-module stripped-debug negative controls. Exact known authored names only.
"""
import argparse,json,os,struct,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import unity_variant_api_audit as api
from tools.gt_full_b46_native_arrays import direct_array_unity_resource_reflection as resource
from scripts.t3_spirv_interface_name_drift import read_reflection
EXPECTED={"_GTAuthoredTexA","_GTAuthoredTexB","sampler_GTAuthoredTexA","sampler_GTAuthoredTexB","GTAuthoredBlockA","GTAuthoredBlockB","gtAuthoredTintA","gtAuthoredTintB"}
def need(ok):
    if not ok:raise ValueError("authored_name_contract")
def literal(words):
    raw=struct.pack("<"+"I"*len(words),*words)
    p=raw.find(b"\0");need(p>=0 and not any(raw[p:]))
    return raw[:p].decode("utf8")
def scan(raw):
    need(type(raw) is bytes and 20<=len(raw)<=2*1024*1024 and len(raw)%4==0)
    w=struct.unpack("<"+"I"*(len(raw)//4),raw);need(w[0]==0x07230203 and 0<w[3]<10000000)
    names={};members={};bindings={};sets={};variables={};pointers={};pos=5
    def valid(i):return 0<i<w[3]
    while pos<len(w):
        n=w[pos]>>16;op=w[pos]&65535;need(n and pos+n<=len(w));a=w[pos+1:pos+n];pos+=n
        if op==5:
            need(len(a)>=2 and valid(a[0]) and a[0] not in names);names[a[0]]=literal(a[1:])
        elif op==6:
            need(len(a)>=3 and valid(a[0]) and (a[0],a[1]) not in members);members[a[0],a[1]]=literal(a[2:])
        elif op==32:
            need(len(a)==3 and valid(a[0]) and valid(a[2]) and a[0] not in pointers);pointers[a[0]]=a[2]
        elif op==59:
            need(len(a) in (3,4) and valid(a[0]) and valid(a[1]) and a[1] not in variables);variables[a[1]]=a[0]
        elif op==71 and len(a)>=2 and a[1] in (33,34):
            need(len(a)==3 and valid(a[0]));d=bindings if a[1]==33 else sets;need(a[0] not in d);d[a[0]]=a[2]
        elif op in (73,74,75):
            raise ValueError("group_decorations_unproved")
    need(set(bindings)==set(sets) and set(bindings)<=set(variables) and all(variables[i] in pointers for i in bindings))
    types={pointers[variables[i]] for i in bindings}
    return {"op_names":len(names),"op_member_names":len(members),"descriptor_variables":len(bindings),
        "explicit_descriptor_variable_names":sum(bool(names.get(i)) for i in bindings),
        "explicit_descriptor_pointee_type_names":sum(bool(names.get(i)) for i in types),
        "explicit_descriptor_member_names":sum(bool(v) for (i,_),v in members.items() if i in types),
        "exact_authored_names":len(EXPECTED&(set(names.values())|set(members.values())))}
def module_summary(path):
    q=scan(path.read_bytes());ref=resource.snapshot(read_reflection(path))
    q["reflection_resources"]=ref["counts"].get("total_resources",0)
    q["reflection_unsupported_rows"]=ref["counts"].get("unsupported_resource_rows",0)
    q["reflection_unsupported_groups"]=ref["counts"].get("unsupported_reflection_groups",0)
    q["reflected_exact_authored_resource_names"]=sum(r["name"] in EXPECTED for r in ref["rows"])
    return q,ref
def main():
    p=argparse.ArgumentParser()
    for k in ("private","decoder","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();r=json.loads((a.private/"api-result.json").read_text())
    need(r["runId"]==os.environ["GT_MIP_RUN_ID"] and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["phase"]=="complete" and r["editorVulkan"] is True and r["shaderScope"] is True and len(r["rows"])==16)
    rows=[];files=set();snapshots={};summaries={}
    with tempfile.TemporaryDirectory(prefix="gt-authored-names-",dir=a.private) as tmp:
        folder=Path(tmp)
        for i,q in enumerate(r["rows"]):
            key=(i//8,(i//4)%2,(i//2)%2,i%2)
            need(tuple(q[k] for k in ("target","route","stage","external"))==key and q["compileSuccess"] is True and q["preprocessSuccess"] is True and q["errors"]==0 and q["exception"] is False)
            name="api-"+"".join(map(str,key))+".bin";f=a.private/name
            raw=f.read_bytes() if q["byteCount"] else b""
            need(len(raw)==q["byteCount"] and len(raw)<=16*1024*1024 and bool(raw)==f.is_file())
            if raw:files.add(name)
            kind,mods=api.extract(raw);t,k,stage,ext=key
            need((stage==1 and ext==0 and kind=="empty" and not mods) or (stage==0 and ext==0 and kind=="bare_snippet_table" and len(mods)==2) or (ext==1 and kind=="raw_spirv" and len(mods)==1))
            if stage==0:need(q["markerExact"] is True)
            found=set();mr=[]
            for j,m in enumerate(mods):
                model=api.decode(m,a.decoder,folder,j);need(model not in found);found.add(model)
                path=folder/("module-%d.spv"%j);n,ref=module_summary(path)
                stripped=folder/"stripped.spv";cmd=["spirv-opt","--strip-debug",str(path),"-o",str(stripped)]
                need(subprocess.run(cmd,capture_output=True,timeout=30).returncode==0)
                need(subprocess.run(["spirv-val","--target-env","vulkan1.1",str(stripped)],capture_output=True,timeout=30).returncode==0)
                z,negative=module_summary(stripped);need(z["op_names"]==z["op_member_names"]==0 and z["descriptor_variables"]==n["descriptor_variables"] and z["reflection_resources"]==n["reflection_resources"])
                _,c=resource.compare(ref,negative)
                need(c["shape_multiset_cpu_only"]==c["shape_multiset_unity_only"]==0)
                mk=(t,k,model,ext);need(mk not in snapshots);snapshots[mk]=ref;summaries[mk]=n
                mr.append({"execution_model":model,"encoding":"SMOLV" if m.startswith(api.SMOL) else "SPIRV","observed":n,"strip_debug_negative":z})
            need(found==({0,4} if stage==0 and ext==0 else {0 if stage==0 else 4} if ext==1 else set()))
            rows.append({"target":t,"route":k,"stage":stage,"external":ext,"format":kind,"modules":mr})
        need(files=={p.name for p in a.private.glob("api-*.bin")} and len(snapshots)==16)
        pairs=[]
        for t in range(2):
            for k in range(2):
                for m in (0,4):
                    x,y=(t,k,m,0),(t,k,m,1);state,c=resource.compare(snapshots[x],snapshots[y])
                    pairs.append({"target":t,"route":k,"execution_model":m,"state":state,"comparison":dict(c),
                                  "ordinary_explicit_names":summaries[x]["explicit_descriptor_variable_names"],"external_explicit_names":summaries[y]["explicit_descriptor_variable_names"],
                                  "ordinary_authored_names":summaries[x]["exact_authored_names"],"external_authored_names":summaries[y]["exact_authored_names"]})
    out=dict(status="OBSERVED_AUTHORED_UNITY_RESOURCE_NAME_RETENTION",prior_actual_run=47393217299,source_free=True,rows=rows,ordinary_vs_external=pairs,
        original_payload_exported=False,original_resource_binding_verified=False,original_runtime_keyword_selection_verified=False,production=False,device=False,XAPK=False)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_AUTHORED_UNITY_RESOURCE_NAMES "+json.dumps(out,sort_keys=True))
    return 0
class Controls(unittest.TestCase):
    def fixture(self,names=True):
        w=[0x07230203,0x10000,0,32,0]
        def op(code,*a):w.extend([(len(a)+1)<<16|code,*a])
        if names:
            string=b"_GTAuthoredTexA\0";string+=b"\0"*((-len(string))%4)
            op(5,3,*struct.unpack("<"+"I"*(len(string)//4),string))
        op(32,2,0,1);op(59,2,3,0);op(71,3,33,4);op(71,3,34,0)
        return struct.pack("<"+"I"*len(w),*w)
    def test_named(self):
        x=scan(self.fixture());self.assertEqual(x["explicit_descriptor_variable_names"],1);self.assertEqual(x["exact_authored_names"],1)
    def test_stripped(self):
        x=scan(self.fixture(False));self.assertEqual(x["descriptor_variables"],1);self.assertEqual(x["explicit_descriptor_variable_names"],0)
    def test_truncated(self):
        with self.assertRaises(ValueError):scan(self.fixture()[:-4])
    def test_bad_literal(self):
        with self.assertRaises(ValueError):literal([0x41414141])
if __name__=="__main__":raise SystemExit(main())

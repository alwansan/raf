"""Private Unity compiler API combined-module SH census.
Never identify anonymous offsets by guessing. Counts cover direct named loads
and bounded nested resource shapes, not actual runtime descriptor values.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_public_engine_route_probe as base
from tools.gt_full_b46_native_arrays import priority_native_sh_compiled_loads as loads
from tools.gt_full_b46_native_arrays import direct_array_projected_unity_audit as binary
from tools.gt_full_b46_native_arrays import unity_variant_api_audit as api
from scripts.t3_spirv_interface_name_drift import read_reflection

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
need=loads.need
MASKS=(3,19)
def read(p):return json.loads(p.read_text(encoding="utf8"))
def priors():
    q=read(BASE/"priority-original-sh-compiled-load-actual-47565837736.json")
    p=read(BASE/"priority-public-engine-route-probe-actual-47516486589.json")
    r=read(BASE/"priority-native-sh-pass0-scope-actual-47562137962.json")
    need(q["run"]==47565837736 and q["conclusion"]=="success" and q["observed"]["source_unchanged"] is True and q["observed"]["paired_stage_count"]==4 and q["observed"]["stages_with_unresolved_uniform_pointer_uses"]==0,"unity_sh_prior_cpu")
    old={(x["mask"],x["stage"]):x["compiled_load_census"]["named_sh_loads"] for x in q["observed"]["paired_stage_reports"]}
    need(old=={(3,"vertex"):15,(3,"fragment"):12,(19,"vertex"):0,(19,"fragment"):0},"unity_sh_cpu_partition")
    need(p["actual_run"]==47516486589 and p["job_conclusion"]=="success" and p["observed"]["common_exact_interface_routes"]==16,"unity_sh_prior_api")
    need(r["run"]==47562137962 and r["conclusion"]=="success" and r["accepted_pairs"]==r["full_rgba_and_effect_equal_pairs"]==12 and r["valid_frames"]==72 and r["direct_original_sh_consumption_verified"] is False,"unity_sh_prior_pixels")
    return old

def resource_shape(text):
    need(len(text)<=16*1024*1024,"resource_shape_bound")
    structs={};arrays={};ptr={};roots={};names={};offsets=set();decs={}
    for raw in text.splitlines():
        line=raw.strip()
        m=re.fullmatch(r'OpMemberName (%[0-9]+) ([0-9]+) "([^"]*)"',line)
        if m:
            k=(m[1],int(m[2]));need(k not in names,"resource_member_name");names[k]=m[3];continue
        a=line.split()
        if len(a)==4 and a[0]=="OpDecorate" and a[2] in ("Binding","DescriptorSet"):
            need(re.fullmatch(r"[0-9]+",a[3]) is not None,"resource_descriptor")
            k=(a[1],a[2]);need(k not in decs,"resource_descriptor_duplicate");decs[k]=int(a[3]);continue
        if len(a)==5 and a[0]=="OpMemberDecorate" and a[3]=="Offset":
            k=(a[1],int(a[2]));need(k not in offsets,"resource_offset_duplicate");offsets.add(k);continue
        if len(a)<4 or a[1]!="=":continue
        dst,op=a[0],a[2];v=a[3:]
        if op=="OpTypeStruct":structs[dst]=v
        elif op in ("OpTypeArray","OpTypeRuntimeArray"):arrays[dst]=v[0]
        elif op=="OpTypePointer" and len(v)==2:ptr[dst]=tuple(v)
        elif op=="OpVariable" and len(v)>=2 and v[1] in ("Uniform","StorageBuffer"):roots[dst]=(v[0],v[1])
    need(len(roots)<=256 and len(structs)<=8192 and len(arrays)<=8192,"resource_population")
    keys=set();nested=0;unknown=0;descriptor=0;uniform=0;storage=0;direct_structs=0
    for root,(p,sc) in roots.items():
        need(p in ptr and ptr[p][0]==sc,"resource_pointer")
        ty=ptr[p][1];uniform+=int(sc=="Uniform");storage+=int(sc=="StorageBuffer")
        descriptor+=int(all((root,k) in decs for k in ("Binding","DescriptorSet")))
        direct_structs+=int(ty in structs)
        visited=set();todo=[(ty,0)]
        while todo:
            t,depth=todo.pop()
            need(depth<=32 and len(visited)<=8192,"resource_graph")
            if t in visited:continue
            visited.add(t)
            if t in arrays:
                nested+=1;todo.append((arrays[t],depth+1))
            elif t in structs:
                for i,child in enumerate(structs[t]):
                    keys.add((t,i))
                    if child in structs or child in arrays:todo.append((child,depth+1))
                    elif child in ptr:unknown+=1
            elif depth==0:unknown+=1
        need(len(keys)<=65536,"resource_member_budget")
    named=sum(k in names and bool(names[k]) for k in keys)
    return dict(uniform_resource_roots=uniform,storage_buffer_resource_roots=storage,descriptor_decorated_roots=descriptor,
        direct_struct_roots=direct_structs,nested_array_paths=nested,unresolved_resource_shapes=unknown,
        distinct_resource_struct_members=len(keys),named_resource_struct_members=named,
        offset_decorated_resource_struct_members=sum(k in offsets for k in keys),
        named_sh_resource_struct_members=sum(names.get(k) in loads.SH for k in keys))

def classify(d,s):
    if d["named_sh_loads"]>0:return "direct_named_sh_load_observed"
    if s["named_resource_struct_members"]<s["distinct_resource_struct_members"]:return "member_names_incomplete_no_absence_inference"
    if s["nested_array_paths"] or s["storage_buffer_resource_roots"] or s["unresolved_resource_shapes"] or d["unresolved_uniform_loads"] or d["unsupported_uniform_pointer_uses"]:
        return "nested_or_unresolved_resource_access_no_absence_inference"
    if s["named_sh_resource_struct_members"]:return "named_sh_declaration_no_direct_load_observed"
    return "no_named_sh_member_observed_no_absence_inference"

def actual(a,out):
    prior=priors()
    proof={}
    base.audit(a,proof)
    need(proof["all_engine_routes_compiler_and_interface_verified"] is True and proof["common_exact_interface_routes"]==16 and proof["source_unchanged"] is True,"unity_sh_replay")
    plan=read(a.editor_private/"compile-plan.json");gpu=read(a.editor_private/"gpu-result.json")
    reports=[]
    with tempfile.TemporaryDirectory(prefix="unity-sh-load-private-",dir=a.editor_private) as tmp:
        root=Path(tmp)
        for i,(arm,g) in enumerate(zip(plan["shaders"],gpu["rows"],strict=True)):
            for mask in MASKS:
                j=arm["masks"].index(mask);need(j<8,"unity_sh_original_paired")
                q=g["routes"][j]
                need(q["mask"]==mask and base.combined_gate(q),"unity_sh_route")
                path=a.editor_private/("combined-%02d-00-%04d.bin"%(i,j))
                need(path.is_file() and not path.is_symlink() and path.stat().st_size==q["bytes"],"unity_sh_payload")
                raw=path.read_bytes();need(hashlib.sha256(raw).hexdigest()==q["sha256"],"unity_sh_payload_hash")
                kind,mods=api.extract(raw);need(kind=="bare_snippet_table" and len(mods)==2,"unity_sh_combined")
                interfaces={};stages={}
                for k,m in enumerate(mods):
                    model=api.decode(m,a.decoder,root,k)
                    need(model in (0,4) and model not in interfaces,"unity_sh_stage_population")
                    spv=root/("module-%d.spv"%k)
                    r=read_reflection(spv);interfaces[model]=binary.candidate.interface(r,"outputs" if model==0 else "inputs")
                    text=loads.run(["spirv-dis","--raw-id",str(spv)]).decode("utf8")
                    d=loads.census(text);s=resource_shape(text)
                    label="vertex" if model==0 else "fragment"
                    stages[model]=dict(arm="engine_pragma" if i else "explicit_selector",mask=mask,stage=label,partition="paired",
                        cpu_named_sh_load_count=prior[(mask,label)],unity_direct_load_census=d,unity_resource_shape=s,observation=classify(d,s))
                need(set(interfaces)=={0,4},"unity_sh_stage_population")
                state,_=binary.compare(interfaces[0],interfaces[4],arm["expected_interfaces"][j])
                need(state=="unity_pair_exact_source_interface","unity_sh_interface")
                reports.extend(stages[k] for k in (0,4))
    need(len(reports)==8 and len({(r["arm"],r["mask"],r["stage"]) for r in reports})==8,"unity_sh_report_population")
    out.update(status="OBSERVED_UNITY_API_PAIRED_SH_LOAD_CENSUS",phase="complete",source_unchanged=True,
        full_prior_interface_routes_reproduced=16,compiled_stage_reports=reports,
        named_direct_load_stages=sum(r["unity_direct_load_census"]["named_sh_loads"]>0 for r in reports),
        incomplete_member_name_stages=sum(r["unity_resource_shape"]["named_resource_struct_members"]<r["unity_resource_shape"]["distinct_resource_struct_members"] for r in reports),
        negative_absence_proven=False,actual_runtime_module_identity_verified=False,actual_runtime_descriptor_values_verified=False,
        original_unity_binary_identity_verified=False)

class Controls(unittest.TestCase):
    FIX='''OpMemberName %1 0 "unity_SHAr"
OpMemberDecorate %1 0 Offset 0
OpDecorate %4 DescriptorSet 0
OpDecorate %4 Binding 1
%1 = OpTypeStruct %2
%3 = OpTypePointer Uniform %1
%4 = OpVariable %3 Uniform
'''
    def test_prior(self):self.assertEqual(len(priors()),4)
    def test_direct_shape(self):
        q=resource_shape(self.FIX);self.assertEqual((q["uniform_resource_roots"],q["descriptor_decorated_roots"],q["named_sh_resource_struct_members"]),(1,1,1))
    def test_stripped_names(self):
        q=resource_shape(self.FIX.split("\n",1)[1]);self.assertEqual(q["named_resource_struct_members"],0);self.assertEqual(q["distinct_resource_struct_members"],1)
        self.assertEqual(classify(loads.census(""),q),"member_names_incomplete_no_absence_inference")
    def test_nested(self):
        q=resource_shape(self.FIX.replace("%1 = OpTypeStruct %2","%1 = OpTypeStruct %5\n%5 = OpTypeArray %6 %8\n%6 = OpTypeStruct %2"))
        self.assertEqual((q["distinct_resource_struct_members"],q["nested_array_paths"]),(2,1))
    def test_storage(self):
        q=resource_shape(self.FIX.replace("Uniform","StorageBuffer"))
        self.assertEqual(q["storage_buffer_resource_roots"],1);self.assertEqual(classify(loads.census(""),q),"nested_or_unresolved_resource_access_no_absence_inference")
    def test_duplicate(self):
        with self.assertRaises(ValueError):resource_shape(self.FIX+"OpDecorate %4 Binding 2\n")
    def test_named_declaration(self):
        self.assertEqual(classify(loads.census(""),resource_shape(self.FIX)),"named_sh_declaration_no_direct_load_observed")
    def test_empty(self):
        self.assertEqual(classify(loads.census(""),resource_shape("")),"no_named_sh_member_observed_no_absence_inference")

def main():
    p=argparse.ArgumentParser()
    for k in ("private","editor-private","project","decoder","receipt","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE_UNITY_API_PAIRED_SH_LOAD_CENSUS",phase="start",original_identifiers_exported=False,original_payload_exported=False,original_runtime_keyword_route_verified=False,direct_original_sh_consumption_verified=False,production=False,device=False,XAPK=False)
    try:
        with (a.editor_private/"unity-sh-load-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_contract_unproved"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_UNITY_API_PAIRED_SH_LOAD_CENSUS "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

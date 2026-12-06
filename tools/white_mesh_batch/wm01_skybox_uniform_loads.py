"""Calibrated Unity combined numeric metadata -> actual SPIR-V descriptor/member
loads, with before/after aggressive dead-code elimination.

Only exact metadata name, calibrated descriptor encoding, offset, and type
shape admit a source-name mapping. Remaining loads after an optimizer pass
are static evidence, not proof of runtime execution or pixel influence.
"""
import argparse,contextlib,json,re,subprocess,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_numeric_stage_metadata as stage
from tools.white_mesh_batch import wm01_skybox_combined_numeric_metadata as combined
from tools.white_mesh_batch import wm01_skybox_black_inputs as black
from tools.white_mesh_batch import wm01_skybox_binding_drift as binding
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as encoding
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.w1_recover_depth_passes import stage_variants
ROOT=stage.ROOT;need=stage.need
SIDES=("vertex","fragment")
def history():
    old=stage.history()
    r=binding.native.load(Path("clients/WHITE_MESH/actual-47645831463.json"));q=r["observation"]
    need(r["run_id"]==47645831463 and r["job_id"]==146070424811 and r["head_sha"]=="5caa32521a72ecb249d46921d8485f2aab227fac" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_SKYBOX_NUMERIC_STAGE_METADATA" and q["stage_calibration"]["stage_anchor_calibrated"] is True)
    return q

def binding_tables(label):
    import UnityPy
    r=binding.native.load(ROOT/"compiler-receipt.json");row=next(x for x in r["rows"] if x["label"]==label)
    data=(ROOT/label/"wm01-skybox").read_bytes();need(binding.native.sha(data)==row["bundle_sha256"])
    env=UnityPy.load(data);sh=[x for x in env.objects if x.type.name=="Shader"];need(len(sh)==1)
    tree=sh[0].read_typetree();p=tree["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]
    (platform,segments),=list(binding.native.pair.prior.decoded_platforms(tree));need(platform==18)
    entries=binding.native.pair.prior.records(segments);names=original_name_registry(p["m_NameIndices"])
    prog=p["progVertex"];need(not stage_variants(p["progFragment"]));out=[]
    for bucket,ordinal,_ in stage_variants(prog):
        table=defaultdict(set);common=prog["m_CommonParameters"]
        for b in common["m_ConstantBufferBindings"]:
            table[names[b["m_NameIndex"]]].add(b["m_Index"])
        ix=prog["m_ParameterBlobIndices"][bucket][ordinal];need(type(ix) is int and 0<=ix<len(entries))
        d={};parse_parameter_blob(entries[ix][1],private_layout=d)
        for x in d["resources"]:
            if x["kind"]==1:table[x["name"]].add(x["index"])
        need(all(type(k) is str and all(type(i) is int and 0<=i<2**32 for i in v) for k,v in table.items()))
        out.append(dict(table))
    return out

def reflected_blocks(ref):
    out={}
    for u in ref.get("ubos",[]):
        coord=(u["set"],u["binding"]);need(coord not in out and all(type(x) is int and x>=0 for x in coord))
        t=ref["types"][u["type"]];rows=defaultdict(list)
        for m in t["members"]:
            need(type(m["offset"]) is int and m["offset"]>=0)
            rows[m["offset"]].append(m)
        out[coord]=dict(name=u["name"],members=dict(rows))
    return out

def matches(row,bind,blocks,fmt,mapping):
    block,shape,offset=row
    if len(bind.get(block,()))!=1:return []
    ix=next(iter(bind[block]));out=[]
    for coord,b in blocks.items():
        if encoding.encode(fmt,coord)!=ix:continue
        for m in b["members"].get(offset,[]):
            if not m.get("array") and m["type"] in mapping and tuple(shape)==mapping[m["type"]]:
                out.append((coord,offset))
    return out

def calibrate(tables,binds,refs,mapping):
    blocks={s:reflected_blocks(refs[s]) for s in SIDES};formats=[];census={}
    need(len(tables)==len(binds)==3)
    for fmt in encoding.FORMATS:
        c=Counter()
        for (table,_),bind in zip(tables,binds,strict=True):
            for name,(side,typ) in combined.CONTROL.items():
                expected=SIDES if side=="shared" else (side,)
                rows=table.get(name,[])
                for s in expected:
                    c["expected"]+=1
                    # The authored stage-exclusive names identify stage; a
                    # shared name needs a unique matching metadata occurrence.
                    hits=[(i,x) for i,row in enumerate(rows) if tuple(row[1])==mapping[typ] for x in matches(row,bind,blocks[s],fmt,mapping)]
                    if len(hits)==1:c["unique"]+=1
                    elif hits:c["ambiguous"]+=1
                    else:c["missing"]+=1
                if side=="shared":
                    hs=[[i for i,row in enumerate(rows) if len(matches(row,bind,blocks[s],fmt,mapping))==1] for s in SIDES]
                    c["shared_distinct_occurrences"]+=all(len(h)==1 for h in hs) and hs[0]!=hs[1]
        if c["expected"]==21 and c["unique"]==21 and c["shared_distinct_occurrences"]==3:formats.append(fmt)
        census[fmt]=dict(c)
    return formats,census

def disassemble(path):
    p=subprocess.run(["spirv-dis","--raw-id",str(path)],capture_output=True,text=True,timeout=30)
    need(p.returncode==0 and 0<len(p.stdout)<=8*1024**2);return p.stdout

def loads(text):
    """Direct UBO root + constant top-level member index; unknown pointer
    forms are counted. Lower-level component/array indices are not guessed."""
    dec=defaultdict(dict);offsets={};ptrtypes={};roots={};const={};chains={};copies={};reads=[];unknown_ops=Counter()
    for line in text.splitlines():
        line=line.split(";",1)[0].strip()
        if not line:continue
        a=line.split()
        result=None
        if len(a)>=3 and a[1]=="=":result=a[0];a=a[2:]
        op,*v=a
        if op=="OpDecorate" and len(v)==3 and v[1] in ("DescriptorSet","Binding"):
            dec[v[0]][v[1]]=int(v[2])
        elif op=="OpMemberDecorate" and len(v)==4 and v[2]=="Offset":
            offsets[(v[0],int(v[1]))]=int(v[3])
        elif op=="OpTypePointer" and len(v)==2:ptrtypes[result]=tuple(v)
        elif op=="OpVariable" and len(v)>=2 and v[1]=="Uniform":roots[result]=v[0]
        elif op=="OpConstant" and len(v)==2:
            try:const[result]=int(v[1],0)
            except ValueError:pass
        elif op in ("OpAccessChain","OpInBoundsAccessChain") and len(v)>=3:chains[result]=(v[1],v[2:])
        elif op=="OpCopyObject" and len(v)==2:copies[result]=v[1]
        elif op=="OpLoad" and len(v)>=2:reads.append(v[1])
        elif op in ("OpPtrAccessChain","OpInBoundsPtrAccessChain","OpCopyMemory","OpCopyMemorySized","OpFunctionCall"):unknown_ops[op]+=1
    def resolve(p,seen):
        if p in seen or len(seen)>24:return None
        if p in roots:return p,[]
        if p in copies:return resolve(copies[p],seen|{p})
        if p in chains:
            base,index=chains[p];q=resolve(base,seen|{p})
            if q is not None:return q[0],q[1]+index
        return None
    out=Counter();summary=Counter()
    for p in reads:
        q=resolve(p,set())
        if q is None:
            summary["other_or_unresolved_loads"]+=1;continue
        root,index=q;d=dec[root];storage,typ=ptrtypes[roots[root]]
        if storage!="Uniform" or set(d)!={"DescriptorSet","Binding"} or not index or index[0] not in const or (typ,const[index[0]]) not in offsets:
            summary["unresolved_uniform_member_loads"]+=1;continue
        out[((d["DescriptorSet"],d["Binding"]),offsets[(typ,const[index[0]])])]+=1
    summary["direct_uniform_member_load_sites"]=sum(out.values())
    summary["distinct_direct_uniform_members"]=len(out)
    summary["potential_other_pointer_or_call_sites"]=sum(unknown_ops.values())
    return out,dict(summary)

def optimized(path,folder):
    target=folder/(path.stem+"-dead-code.spv")
    p=subprocess.run(["spirv-opt","--eliminate-dead-branches","--eliminate-dead-code-aggressive",str(path),"-o",str(target)],capture_output=True,timeout=60)
    need(p.returncode==0 and target.is_file() and 0<target.stat().st_size<=2*1024**2)
    p=subprocess.run(["spirv-val",str(target)],capture_output=True,timeout=30);need(p.returncode==0)
    return target

def original_inventory(ref,saved):
    out={}
    for coord,b in reflected_blocks(ref).items():
        for off,rows in b["members"].items():
            for m in rows:
                name=m["name"];cls=black.classification(name,saved)
                if cls=="generated_padding":continue
                need(name not in out);out[name]=(coord,off,m,cls)
    return out

def source_compare(ref,live,table,bind,mapping,formats,before,after,old_before,old_after,saved):
    c=defaultdict(Counter);blocks=reflected_blocks(live)
    for name,(coord,off,m,cls) in original_inventory(ref,saved).items():
        q=c[cls];q["original_named_rows"]+=1
        q["original_direct_load"]+=(coord,off) in old_before
        q["original_retained_direct_load"]+=(coord,off) in old_after
        if m.get("array") or m["type"] not in mapping:
            q["unsupported_shape"]+=1;continue
        if not formats:q["encoding_unproved"]+=1;continue
        rows=table.get(name,[])
        candidates=[]
        for fmt in formats:
            hits={x for row in rows if tuple(row[1])==mapping[m["type"]] for x in matches(row,bind,blocks,fmt,mapping)}
            candidates.append(hits)
        if not all(len(x)==1 and x==candidates[0] for x in candidates):
            q["descriptor_member_unresolved"]+=1;continue
        hit=next(iter(candidates[0]));q["descriptor_member_mapped"]+=1
        q["actual_direct_load"]+=hit in before;q["actual_retained_direct_load"]+=hit in after
        q["direct_load_presence_equal"]+=((coord,off) in old_before)==(hit in before)
        q["retained_load_presence_equal"]+=((coord,off) in old_after)==(hit in after)
    return {k:dict(v) for k,v in c.items()}

def verify(a,o):
    old=history();proof={};stage.verify(a,proof)
    need(proof["status"]=="OBSERVED_SKYBOX_NUMERIC_STAGE_METADATA" and proof["stage_comparisons"]==old["stage_comparisons"] and proof["stage_calibration"]==old["stage_calibration"])
    controls=combined.tables_for("binding_control");cal,mapping=stage.calibrate(controls);need(cal==old["stage_calibration"])
    live_control={s:read_reflection(binding.stage_binary(ROOT/"audit-binding_control",m)) for s,m in zip(SIDES,(0,4))}
    formats,c=calibrate(controls["vertex"],binding_tables("binding_control"),live_control,mapping)
    o["phase"]="descriptor_encoding_calibration";o["descriptor_encoding_candidates"]=formats;o["authored_calibration_counts"]=c
    source=combined.tables_for("raw_default");binds=binding_tables("raw_default");need(len(source["vertex"])==len(binds)==3)
    p=binding.native.load(ROOT/"input.json");saved={x["name"] for x in p["colors"]+p["floats"]}
    o["phase"]="uniform_member_loads";o["stage_loads"]={};o["source_comparisons"]={}
    for s,model,suffix in (("vertex",0,"vert"),("fragment",4,"frag")):
        orig=ROOT/"compiler-baseline"/(suffix+".spv");actual=binding.stage_binary(ROOT/"audit-raw_default",model)
        ref,live=read_reflection(orig),read_reflection(actual)
        with tempfile.TemporaryDirectory(prefix="uniform-loads-",dir=a.out.parent) as td:
            root=Path(td);(root/"orig").mkdir();(root/"actual").mkdir()
            x,xc=loads(disassemble(orig));y,yc=loads(disassemble(optimized(orig,root/"orig")))
            u,uc=loads(disassemble(actual));v,vc=loads(disassemble(optimized(actual,root/"actual")))
        o["stage_loads"][s]=dict(original_before=xc,original_after=yc,actual_before=uc,actual_after=vc)
        o["source_comparisons"][s]=[source_compare(ref,live,t,b,mapping,formats,u,v,x,y,saved) for (t,_),b in zip(source["vertex"],binds,strict=True)]
    o.update(status="OBSERVED_SKYBOX_UNIFORM_MEMBER_LOADS",phase="complete",measurement_complete=True,descriptor_encoding_calibrated=bool(formats),
        actual_uniform_delivery_verified=False,actual_numeric_values_verified=False,output_dependency_or_runtime_reachability_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--layout",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_UNIFORM_LOADS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_UNIFORM_MEMBER_LOADS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_loads(self):
        text="""OpDecorate %10 DescriptorSet 0
OpDecorate %10 Binding 3
OpMemberDecorate %4 0 Offset 16
%5 = OpTypePointer Uniform %4
%10 = OpVariable %5 Uniform
%1 = OpConstant %2 0
%11 = OpAccessChain %7 %10 %1
%12 = OpCopyObject %7 %11
%13 = OpLoad %6 %12
%14 = OpLoad %4 %10
"""
        q,c=loads(text);self.assertEqual(q,{((0,3),16):1});self.assertEqual(c["unresolved_uniform_member_loads"],1)
    def test_binding_reject(self):
        s=(0,1,1,False,0);m={"float":s};r=("B",s,16);blocks={(0,3):{"members":{16:[{"type":"float"}]}}}
        self.assertEqual(matches(r,{"B":{0x08000003}},blocks,"tag08_set0_low8",m),[((0,3),16)])
        self.assertEqual(matches(r,{"B":{0x08000003,4}},blocks,"tag08_set0_low8",m),[])
    def test_compiled_live_dead(self):
        # CI installs glslang and spirv-tools after Python-only controls.
        if __import__("shutil").which("glslangValidator") is None:self.skipTest("compiler control runs after install")
        if __import__("shutil").which("spirv-opt") is None:self.skipTest("optimizer control runs after install")
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);src=d/"control.frag";raw=d/"control.spv"
            src.write_text("#version 450\nlayout(set=0,binding=3) uniform B {vec4 liveValue;vec4 deadValue;} b;layout(location=0) out vec4 c;void main(){vec4 unused=b.deadValue;c=b.liveValue;}\n")
            p=subprocess.run(["glslangValidator","-V","-Od",str(src),"-o",str(raw)],capture_output=True,timeout=30);need(p.returncode==0)
            a,_=loads(disassemble(raw));b,_=loads(disassemble(optimized(raw,d)))
            self.assertIn(((0,3),0),a);self.assertIn(((0,3),16),a)
            self.assertIn(((0,3),0),b);self.assertNotIn(((0,3),16),b)
if __name__=="__main__":raise SystemExit(main())

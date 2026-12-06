"""Static byte-lane access diagnostic, following calibrated stage-tagged
source members. Source paths, names, values, and actual offsets stay private.
Coverage of physical lanes is not proof of matrix orientation, arithmetic,
execution, correct uniform upload, or rendering parity.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_stage_tagged_uniforms as tagged
from scripts.t3_spirv_interface_name_drift import read_reflection

prior=tagged.prior;binding=tagged.binding;stage=tagged.stage
combined=tagged.combined;ROOT=tagged.ROOT;need=tagged.need;SIDES=tagged.SIDES

def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47651375846.json").read_text());q=r["observation"]
    need(r["run_id"]==47651375846 and r["job_id"]==146087981779
         and r["head_sha"]=="ce7b796fc34b892b1e244cc025a3fdc266d3c16f" and r["conclusion"]=="success"
         and q["status"]=="OBSERVED_SKYBOX_STAGE_TAGGED_UNIFORMS" and q["same_run_candidate_calibration_exact"] is True)
    for side,total,matched,mat in (("vertex",15,15,9),("fragment",30,29,0)):
        rows=q["source_candidate_counts"][side];need(len(rows)==3)
        for row in rows:
            sums=Counter()
            for c in row.values():sums.update(c)
            need(sums["original_named_rows"]==total and sums["unique_stage_tagged_member_candidate"]==matched
                 and sums["both_direct_load"]==matched and sums["matrix_representation_candidate"]==mat)
    return q

def load_paths(text):
    dec=defaultdict(dict);offsets={};ptr={};roots={};const={};chains={};copies={};loads=[]
    for line in text.splitlines():
        a=line.split(";",1)[0].split()
        if not a:continue
        result=None
        if len(a)>=3 and a[1]=="=":result=a[0];a=a[2:]
        op,*v=a
        if op=="OpDecorate" and len(v)==3 and v[1] in ("DescriptorSet","Binding"):
            dec[v[0]][v[1]]=int(v[2])
        elif op=="OpMemberDecorate" and len(v)==4 and v[2]=="Offset":
            offsets[(v[0],int(v[1]))]=int(v[3])
        elif op=="OpTypePointer" and len(v)==2:ptr[result]=tuple(v)
        elif op=="OpVariable" and len(v)>=2 and v[1]=="Uniform":roots[result]=v[0]
        elif op=="OpConstant" and len(v)==2:
            try:const[result]=int(v[1],0)
            except ValueError:pass
        elif op in ("OpAccessChain","OpInBoundsAccessChain") and len(v)>=3:chains[result]=(v[1],v[2:])
        elif op=="OpCopyObject" and len(v)==2:copies[result]=v[1]
        elif op=="OpLoad" and len(v)>=2:loads.append(v[1])
    def resolve(p,seen):
        if p in seen or len(seen)>24:return None
        if p in roots:return p,[]
        if p in copies:return resolve(copies[p],seen|{p})
        if p in chains:
            base,ix=chains[p];q=resolve(base,seen|{p})
            if q is not None:return q[0],q[1]+ix
        return None
    out=defaultdict(list)
    for p in loads:
        q=resolve(p,set())
        if q is None:continue
        root,ix=q;storage,typ=ptr[roots[root]];d=dec[root]
        if storage!="Uniform" or set(d)!={"DescriptorSet","Binding"} or not ix or ix[0] not in const or (typ,const[ix[0]]) not in offsets:continue
        key=((d["DescriptorSet"],d["Binding"]),offsets[(typ,const[ix[0]])])
        out[key].append(tuple(const.get(i) for i in ix[1:]))
    need(Counter({k:len(v) for k,v in out.items()})==prior.loads(text)[0])
    return dict(out)

def lane_coverage(m,paths):
    """For only full 32-bit 4x4 matrices or a vec4[4] representation,
    compute relative byte addresses. Dynamic/unsupported indices fail closed."""
    is_mat=m["type"]=="mat4" and not m.get("array")
    is_array=m["type"]=="vec4" and m.get("array")==[4] and m.get("array_stride")==16
    if not(is_mat or is_array) or (is_mat and m.get("matrix_stride")!=16):
        return None,dict(unsupported_layout=1)
    out=set();c=Counter()
    for ix in paths:
        c["load_sites"]+=1
        if len(ix)>2 or any(type(i) is not int or not 0<=i<4 for i in ix):
            c["dynamic_or_unsupported_path"]+=1;continue
        c[("whole","vector","scalar")[len(ix)]]+=1
        xs=[ix[0]] if ix else range(4)
        ys=[ix[1]] if len(ix)==2 else range(4)
        for a in xs:
            for b in ys:
                out.add((b*16+a*4) if is_mat and m.get("row_major",False) else (a*16+b*4))
    c["static_lane_count"]=len(out)
    return (None if c["dynamic_or_unsupported_path"] else out),dict(c)

def shape(m):
    # Fixed structural categories only; do not emit source identifiers.
    typ=m["type"];allowed={"float","vec2","vec3","vec4","mat2","mat3","mat4","int","ivec2","ivec3","ivec4","uint","uvec2","uvec3","uvec4","bool","bvec2","bvec3","bvec4"}
    dims=m.get("array",[])
    return dict(type=typ if typ in allowed else "other",array_rank=len(dims),
        array_lengths=[x if type(x) is int and 0<=x<=4096 else "other" for x in dims[:4]],
        array_stride=m.get("array_stride"),matrix_stride=m.get("matrix_stride"),row_major=bool(m.get("row_major",False)))

def unsupported_row(rows,bind,blocks,side,m,paths):
    # Census exact stage/index/offset independently of shape. No admission.
    c=Counter();candidate_shapes=[];metadata_shapes=[]
    for group,raw,off in rows:
        c["metadata_occurrences"]+=1
        metadata_shapes.append(list(raw))
        ix=bind.get(group,set())
        if len(ix)!=1:c["binding_missing_or_conflicting"]+=1;continue
        for coord,b in blocks.items():
            if tagged.encoded(side,coord)!=next(iter(ix)):continue
            c["stage_descriptor_candidates"]+=1
            for actual in b["members"].get(off,[]):
                c["offset_member_candidates"]+=1
                c["static_direct_load_candidate"]+=(coord,off) in paths
                c["same_reflected_shape"]+=shape(m)==shape(actual)
                candidate_shapes.append(shape(actual))
    return dict(source_shape=shape(m),metadata_shapes=metadata_shapes,
        actual_candidate_shapes=candidate_shapes,counts=dict(c),admitted=False)

def audit(a,o):
    old=history();proof={};tagged.verify(a,proof)
    need(proof["source_candidate_counts"]==old["source_candidate_counts"]
         and proof["authored_control_tables"]==old["authored_control_tables"]
         and proof["same_run_candidate_calibration_exact"] is True)
    cal,mapping=stage.calibrate(combined.tables_for("binding_control"));need(cal["stage_anchor_calibrated"])
    tables=combined.tables_for("raw_default")["vertex"];binds=prior.binding_tables("raw_default")
    p=binding.native.load(ROOT/"input.json");saved={x["name"] for x in p["colors"]+p["floats"]};need(len(saved)==26)
    # Authored matrix has deliberately unique metadata identity; inspect direct
    # path coverage with the same parser, independently of source matrices.
    cp=binding.stage_binary(ROOT/"audit-binding_control",0)
    cb=prior.reflected_blocks(read_reflection(cp));cl=load_paths(prior.disassemble(cp))
    o["authored_matrix_controls"]=[]
    matrix_names=[n for n,(s,t) in combined.CONTROL.items() if s=="vertex" and t=="mat4"];need(len(matrix_names)==1)
    for (t,n),b in zip(combined.tables_for("binding_control")["vertex"],prior.binding_tables("binding_control"),strict=True):
        hits=[h for row in t[matrix_names[0]] for h in tagged.candidates(row,b,cb,"vertex","mat4",mapping)]
        need(len(hits)==1)
        coord,off=hits[0];m=cb[coord]["members"][off][0];lanes,q=lane_coverage(m,cl.get(hits[0],[]))
        o["authored_matrix_controls"].append(dict(coverage=q,all16_static_lanes=lanes==set(range(0,64,4))))
    o["source_tables"]={}
    for s,model,suffix in zip(SIDES,(0,4),("vert","frag")):
        orig=ROOT/"compiler-baseline"/(suffix+".spv");live=binding.stage_binary(ROOT/"audit-raw_default",model)
        ref=read_reflection(orig);blocks=prior.reflected_blocks(read_reflection(live))
        op=load_paths(prior.disassemble(orig));lp=load_paths(prior.disassemble(live));out=[]
        for (table,nested),bind in zip(tables,binds,strict=True):
            need(not nested);counts=Counter();missing=[];mat=[]
            for name,(coord,off,m,cls) in prior.original_inventory(ref,saved).items():
                if m.get("array") or m["type"] not in mapping:
                    missing.append(unsupported_row(table.get(name,[]),bind,blocks,s,m,lp))
                    continue
                if m["type"]!="mat4":continue
                hits=[h for row in table.get(name,[]) for h in tagged.candidates(row,bind,blocks,s,"mat4",mapping)]
                need(len(hits)==1)
                d,j=hits[0];actual=blocks[d]["members"][j][0]
                x,xc=lane_coverage(m,op.get((coord,off),[]));y,yc=lane_coverage(actual,lp.get(hits[0],[]))
                counts["matrix_members"]+=1
                counts["both_static_coverage_resolved"]+=x is not None and y is not None
                counts["static_physical_lane_coverage_equal"]+=x is not None and y is not None and x==y
                counts["both_all16_static_lanes"]+=x==y==set(range(0,64,4))
                mat.append(dict(original_shape=shape(m),actual_shape=shape(actual),original_coverage=xc,
                    actual_coverage=yc,physical_lane_coverage_equal=x is not None and y is not None and x==y))
            need(counts["matrix_members"]==(9 if s=="vertex" else 0) and len(missing)==(0 if s=="vertex" else 1))
            out.append(dict(counts=dict(counts),matrix_census=mat,unsupported_rows=missing))
        o["source_tables"][s]=out
    o.update(status="OBSERVED_SKYBOX_MATRIX_ACCESS",phase="complete",measurement_complete=True,
        prior_stage_tag_results_reproduced=True,matrix_orientation_verified=False,
        actual_uniform_delivery_verified=False,original_numeric_values_verified=False,exact_source_buffer_layout_verified=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--layout",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            audit(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_SKYBOX_MATRIX_ACCESS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_MATRIX_ACCESS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_row_vs_column(self):
        m={"type":"mat4","matrix_stride":16};a={"type":"vec4","array":[4],"array_stride":16}
        self.assertEqual(lane_coverage(m,[(1,)])[0],{16,20,24,28})
        self.assertEqual(lane_coverage(dict(m,row_major=True),[(1,)])[0],{4,20,36,52})
        self.assertEqual(lane_coverage(a,[(1,)])[0],{16,20,24,28})
        self.assertEqual(lane_coverage(a,[()])[0],set(range(0,64,4)))
    def test_dynamic_fail_closed(self):
        m={"type":"mat4","matrix_stride":16}
        self.assertIsNone(lane_coverage(m,[(None,1)])[0])
        self.assertIsNone(lane_coverage(m,[(4,)])[0])
        self.assertIsNone(lane_coverage(dict(m,matrix_stride=32),[()])[0])
    def test_load_path(self):
        text="""OpDecorate %10 DescriptorSet 0
OpDecorate %10 Binding 3
OpMemberDecorate %4 0 Offset 16
%5 = OpTypePointer Uniform %4
%10 = OpVariable %5 Uniform
%1 = OpConstant %2 0
%2 = OpConstant %3 2
%11 = OpAccessChain %7 %10 %1 %2
%12 = OpCopyObject %7 %11
%13 = OpLoad %6 %12
%14 = OpLoad %4 %10
"""
        self.assertEqual(load_paths(text),{((0,3),16):[(2,)]})
    def test_unsupported_not_admitted(self):
        m={"type":"vec4","array":[2],"array_stride":16}
        q=unsupported_row([("B",(0,1,4,False,2),0)],{"B":{0x08010000}},
            {(1,0):{"members":{0:[m]}}},"fragment",m,{((1,0),0):[()]})
        self.assertEqual(q["counts"]["same_reflected_shape"],1);self.assertFalse(q["admitted"])

if __name__=="__main__":raise SystemExit(main())

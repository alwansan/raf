"""Classify the exact two source OpLoads of the six output-member lanes.

No executable, historical analyzer, or diagnostic edge changes. The
accepted local-writer scan is replayed exactly, and only anonymous
typed pointer/path and first possible memory boundary counts leave CI.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import HEADER
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index
from tools.gt_volumetric_unity.authored_private_arithmetic_boundary import import_index, arithmetic_kind
from tools.gt_volumetric_unity.authored_private_vector_boundary import composite_kind
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_pointer_call_structure import shape, index_roots
from tools.gt_volumetric_unity.original_private_caller_interval_census import positions
from tools.gt_volumetric_unity.original_private_output_store_frontier_census import definitions
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.original_output_struct_local_writer_census import observe as prior_observe, scan as prior_scan, authored as local_authored
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"
STORAGE={0:"UniformConstant",1:"Input",2:"Uniform",3:"Output",4:"Workgroup",5:"CrossWorkgroup",6:"Private",7:"Function",8:"Generic",9:"PushConstant",10:"AtomicCounter",11:"Image",12:"StorageBuffer"}


class Index:
    def __init__(self,rows,complete,defs):
        self.rows,self.complete,self.defs=rows,complete,defs
        self.m=SwitchModule(rows)
        need(all(complete.get(i)==t for i,t in self.m.values.items()),"source_type_index")
        self.m.values.update(complete)
        self.variables,self.loads,self.stores,self.calls,_,_=positions(rows)
        self.roots,_,self.callers=index_roots(self.m,rows)
        self.imports=import_index(rows)
        self.pointer_defs={}
        for op,a in rows:
            if op in (65,66,83) and len(a)>=2 and self.pointee(a[1]) is not None:
                need(a[1] not in self.pointer_defs and complete.get(a[1])==a[0],"source_pointer_index")
                self.pointer_defs[a[1]]=(op,a)

    def pointee(self,p):
        k,a=self.m.types.get(self.complete.get(p),(0,()))
        return a if k==32 and len(a)==2 else None

    def resolve(self,p,seen=()):
        pt=self.pointee(p)
        if pt is None or p in seen or len(seen)>=32:return None
        if p in self.roots:
            return (p,(),pt[1]) if self.roots[p][1]==pt[0] else None
        op,a=self.pointer_defs.get(p,(0,()))
        if op==83 and len(a)==3:
            base=self.resolve(a[2],seen+(p,))
            return base if base and self.pointee(a[2])==pt else None
        if op not in (65,66) or len(a)<4:return None
        base=self.resolve(a[2],seen+(p,))
        if base is None or self.pointee(a[2])[0]!=pt[0]:return None
        t=base[2];path=list(base[1])
        for i in a[3:]:
            literal=self.m.int_constants.get(i)
            if literal is None or not 0<=literal[1]<2**31:return None
            n=literal[1];t=self.m.child(t,n)
            if t is None:return None
            path.append(n)
        if t!=pt[1] or len(path)>32:return None
        return base[0],tuple(path),t

    def root_kind(self,root,owner):
        fn,sc,kind=self.roots[root]
        if fn is None:return "global_variable" if kind=="variable" else "unresolved"
        if fn!=owner:return "foreign"
        return "formal" if kind=="formal" else "local_variable"

    def relation(self,p,root,target,owner):
        q=self.resolve(p)
        if q is None:return "unresolved",None
        r,path,t=q
        if r==root:
            if target[:len(path)]==path:return "covers",q
            if path[:len(target)]==target:return "overlap",q
            return "disjoint_path",q
        f,sc,k=self.roots[root];g,sd,l=self.roots[r]
        # Only concrete variables in the same Function activation are
        # independently known distinct. Never assume formal/global aliases.
        if f==g==owner and sc==sd==7 and k==l=="variable":
            return "distinct_local",q
        return "possible_alias",q

    def no_write(self,op,a):
        if op in (0,317):return not a
        if op==8:return len(a)==3
        if op==59 and len(a)==3:
            return a[2]==7 and self.pointee(a[1]) is not None and self.pointee(a[1])[0]==7
        if op==61 and len(a)==3:
            pt=self.pointee(a[2])
            return pt is not None and pt[1]==a[0] and self.complete.get(a[1])==a[0]
        if op==83 and len(a)==3:
            return self.complete.get(a[1])==self.complete.get(a[2])==a[0]
        if op in (65,66) and len(a)>=4:
            # Even a dynamic chain is pointer computation, not a write.
            return self.pointee(a[1]) is not None and self.complete.get(a[1])==a[0]
        return bool(arithmetic_kind(op,a,self.m.types,self.imports,self.complete) or
                    composite_kind(op,a,self.m.types,self.complete))

    def backward(self,owner,block,at,root,target):
        start=next(i for i in range(at-1,-1,-1) if self.rows[i][0]==248)
        need(self.rows[start][1][0]==block,"source_block")
        skipped=0
        for i in range(at-1,start,-1):
            op,a=self.rows[i]
            if op==62:
                if len(a)!=2:return "unsupported_store_operands",None,None,skipped
                relation,q=self.relation(a[0],root,target,owner)
                if q is None:return "unresolved_store",None,None,skipped
                if self.complete.get(a[1])!=q[2]:
                    return "untyped_store",None,None,skipped
                if relation=="covers":return "covering_store",a,q,skipped
                if relation=="overlap":return "overlapping_store",a,q,skipped
                if relation=="possible_alias":return "possible_alias_store",None,None,skipped
                skipped+=1;continue
            if op==57:
                return "call_barrier",None,None,skipped
            if op==59 and len(a)>=2 and a[1]==root:
                return ("root_initializer" if len(a)==4 else "entry_without_writer"),None,None,skipped
            if not self.no_write(op,a):
                return "opaque_instruction",None,None,skipped
            skipped+=1
        return "entry_without_writer",None,None,skipped

    def classify(self,lid,lane):
        owner,block,at,a=self.loads[lid];width=self.m.width(a[0])
        need(len(a)==3 and width in (2,4) and 0<=lane<width,"source_load_shape")
        pt=self.pointee(a[2])
        need(pt is not None and pt[1]==a[0] and self.complete.get(lid)==a[0],"source_load_type")
        pointer=self.resolve(a[2])
        out=dict(load_width=width,storage=STORAGE.get(pt[0],"other"),
                 root_kind="unresolved",root_shape="unknown_or_other",path_depth=None,
                 pointer_form="unresolved",first_boundary="unresolved_pointer",
                 writer_shape="not_resolved",writer_definition="not_resolved",
                 typed_covering_store=False,skipped_instructions=0)
        if pointer is None:return out
        root,path,t=pointer
        kind=self.root_kind(root,owner)
        root_type=self.pointee(root)
        need(root_type is not None and t==a[0],"source_root_type")
        out.update(root_kind=kind,root_shape=shape(self.m,root_type[1]),path_depth=len(path),
                   pointer_form="direct" if a[2]==root else "derived")
        if kind in ("foreign","unresolved"):
            out["first_boundary"]="unsupported_root_owner";return out
        boundary,store,q,skipped=self.backward(owner,block,at,root,path+(lane,))
        out.update(first_boundary=boundary,skipped_instructions=skipped)
        if store is not None:
            out.update(writer_shape=shape(self.m,q[2]),writer_definition=self.defs.get(store[1],"unknown"),
                       typed_covering_store=boundary=="covering_store")
        return out

    def source_lanes(self,endpoints):
        result={}
        for (lid,lane),(outer_root,path,store) in sorted(endpoints.items()):
            need(len(path)==1 and len(store)==2 and store[1] in self.callers,"source_outer_endpoint")
            width=self.m.width(self.loads[lid][3][0])
            owner,call=self.callers[store[1]]
            st,params,body=self.m.signature(call[2])
            need(st==call[0] and sum(op==248 for op,_ in body)==1 and body[-1][0]==254 and len(body[-1][1])==1,"source_return")
            rv=body[-1][1][0];fn,block,at,a=self.loads[rv]
            need(fn==call[2] and len(a)==3 and a[0]==st,"source_return_load")
            q=self.resolve(a[2])
            need(q is not None and q[1]==() and q[2]==st and self.root_kind(q[0],fn)=="local_variable","source_return_root")
            member=path[0]
            need(self.m.child(st,member)==self.loads[lid][3][0],"source_member_type")
            boundary,writer,dest,_=self.backward(fn,block,at,q[0],(member,lane))
            need(boundary=="covering_store" and dest[1]==(member,) and self.complete.get(writer[1])==self.loads[lid][3][0],"source_member_writer")
            source=writer[1]
            need(source in self.loads and self.defs.get(source)=="OpLoad" and self.loads[source][0]==fn and self.loads[source][1]==block,"source_writer_load")
            need(self.loads[source][2]<at and self.m.width(self.complete[source])==width,"source_writer_order")
            # The exact member writer's source is an SSA load; compare its
            # lexical definition with the unique matching store before return.
            need(sum(1 for f,b,p,s in self.stores if f==fn and b==block and p>self.loads[source][2] and p<at and s==writer)==1,"source_writer_site")
            result[(lid,lane)]=(source,lane)
        need(len(result)==6 and len(set(result.values()))==6 and len({s for s,_ in result.values()})==2,"source_lane_partition")
        return result


def aggregate(index,lanes):
    counts=Counter(json.dumps(index.classify(lid,lane),sort_keys=True) for lid,lane in sorted(lanes))
    return dict(lanes=len(lanes),distinct_loads=len({lid for lid,_ in lanes}),
                groups=[dict(lanes=n,observation=json.loads(k)) for k,n in sorted(counts.items())],
                typed_covering_store_lanes=sum(n for k,n in counts.items() if json.loads(k)["typed_covering_store"]))


def fixtures():
    header=HEADER.replace("%20 = OpVariable","%40 = OpTypePointer Function %4\n%41 = OpTypePointer Function %13\n%42 = OpTypeStruct %4 %4\n%43 = OpTypePointer Function %42\n%44 = OpConstant %13 1\n%45 = OpConstant %13 2\n%46 = OpTypeArray %4 %45\n%47 = OpTypePointer Function %46\n%48 = OpTypeFunction %1 %40 %40\n%20 = OpVariable",1)
    v="%200 = OpVariable %40 Function\n"
    write="OpStore %200 %11\n"
    load="%300 = OpLoad %4 %200"
    return {
        "direct":(header+function(100,v+write+load),{"covering_store":4}),
        "distinct_local":(header+function(100,v+"%201 = OpVariable %40 Function\n"+write+"OpStore %201 %12\n"+load),{"covering_store":4}),
        "disjoint_path":(header+function(100,"%200 = OpVariable %43 Function\n%210 = OpAccessChain %40 %200 %14\n%211 = OpAccessChain %40 %200 %44\nOpStore %210 %11\nOpStore %211 %12\n%300 = OpLoad %4 %210"),{"covering_store":4}),
        "component":(header+function(100,v+write+"%210 = OpAccessChain %15 %200 %14\nOpStore %210 %9\n"+load),{"covering_store":4}),
        "copy":(header+function(100,v+write+"%210 = OpCopyObject %40 %200\n%300 = OpLoad %4 %210"),{"covering_store":4}),
        "call":(header+function(100,v+write+"%210 = OpFunctionCall %1 %220\n"+load)+function(220,""),{"call_barrier":4}),
        "formal_alias":(header+function(100,v+write+"%110 = OpFunctionCall %1 %220 %200 %200")+
            "%220 = OpFunction %1 None %48\n%221 = OpFunctionParameter %40\n%222 = OpFunctionParameter %40\n%223 = OpLabel\nOpStore %222 %12\n%300 = OpLoad %4 %221\nOpReturn\nOpFunctionEnd\n",{"possible_alias_store":4}),
        "dynamic":(header+function(100,"%200 = OpVariable %47 Function\n%201 = OpVariable %41 Function\nOpStore %201 %14\n%210 = OpLoad %13 %201\n%211 = OpAccessChain %40 %200 %210\n%300 = OpLoad %4 %211"),{"unresolved_pointer":4}),
        "entry":(header+function(100,v+load),{"entry_without_writer":4}),
    }


def calibrate(output):
    global phase
    phase="authored_source_loads"
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-output-source-load-") as d:
        tmp=Path(d)
        for name,(source,expected) in fixtures().items():
            asm=tmp/(name+".spvasm");binary=tmp/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes());types=validated_index(binary,rows)
            index=Index(rows,types,definitions(binary,types))
            result=aggregate(index,{(300,i) for i in range(4)})
            actual=Counter()
            for group in result["groups"]:actual[group["observation"]["first_boundary"]]+=group["lanes"]
            need(dict(actual)==expected,"source_authored_boundary")
            cases[name]=result
        source=local_authored("members")
        a="%203 = OpVariable %42 Function\n"
        b="OpStore %210 %11\nOpStore %211 %47"
        need(source.count(a)==1 and source.count(b)==1,"source_authored_struct_anchor")
        source=source.replace(a,a+"%205 = OpVariable %43 Function\n%206 = OpVariable %44 Function\n")
        source=source.replace(b,"OpStore %205 %11\nOpStore %206 %47\n%213 = OpLoad %4 %205\n%214 = OpLoad %40 %206\nOpStore %210 %213\nOpStore %211 %214")
        asm=tmp/"struct.spvasm";binary=tmp/"struct.spv"
        asm.write_text(source,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
        rows=instructions(binary.read_bytes());types=validated_index(binary,rows)
        index=Index(rows,types,definitions(binary,types))
        endpoints={(lid,lane):(310,(member,),(310,110)) for lid,member,width in ((300,0,4),(301,1,2)) for lane in range(width)}
        mapped=index.source_lanes(endpoints)
        need(mapped=={(lid,lane):(src,lane) for lid,src,width in ((300,213,4),(301,214,2)) for lane in range(width)},"source_authored_struct_mapping")
        result=aggregate(index,set(mapped.values()))
        need(result["distinct_loads"]==2 and result["lanes"]==6 and result["typed_covering_store_lanes"]==6,"source_authored_struct_partition")
        cases["struct_mapping"]=result
    o=dict(status="AUTHORED_OUTPUT_SOURCE_LOAD_CENSUS_PASS",validated_vulkan11=len(cases),cases=cases,
           original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_SOURCE_LOAD_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    receipt=json.loads(read(a.local_writer_actual,256*1024))
    cal=json.loads(read(a.source_load_calibration,256*1024))
    need(receipt["run"]==48468779065 and receipt["conclusion"]=="success" and all(receipt[k] for k in ("independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass","runner_guard_pass")),"source_actual")
    expected=receipt["observed"]
    need(expected["diagnostic_overlay_edges"]==48 and expected["opaque_wrapper_lanes"]==6 and expected["additional_edges_applied"]==0 and expected["exact_direct_member_or_component_candidate_lanes"]==6 and all(g["observation"]["writer_definition"]=="OpLoad" and g["observation"]["writer_type_exact"] for g in expected["groups"]),"source_actual_scope")
    need(cal["status"]=="AUTHORED_OUTPUT_SOURCE_LOAD_CENSUS_PASS" and cal["validated_vulkan11"]==10 and set(cal["cases"])==set(fixtures())|{"struct_mapping"} and not cal["original_read"] and not cal["original_edges_admitted"],"source_calibration")
    phase="exact_local_writer_replay"
    captured=[]
    def capture(rows,complete,defs,endpoints):
        need(not captured,"source_capture")
        result=prior_scan(rows,complete,defs,endpoints)
        captured.append((rows,complete,defs,endpoints))
        return result
    need(prior_observe.__globals__["scan"] is prior_scan,"source_global_identity")
    need(clone(prior_observe,{"scan":capture})(a)==expected and len(captured)==1 and prior_observe.__globals__["scan"] is prior_scan,"source_exact_replay")
    phase="source_load_census"
    rows,complete,defs,endpoints=captured[0]
    binary=a.private/"1/named.spv";raw=read(binary,1024*1024)
    need(instructions(raw)==rows and typed_disassembly(binary,rows)==complete and definitions(binary,complete)==defs,"source_binary_identity")
    index=Index(rows,complete,defs)
    lanes=index.source_lanes(endpoints)
    result=aggregate(index,set(lanes.values()))
    need(read(binary,1024*1024)==raw,"source_binary_identity")
    return dict(status="OBSERVED_ORIGINAL_OUTPUT_SOURCE_LOAD_CENSUS",prior_run=48468779065,
        exact_local_writer_replay=True,exact_source_load_lane_partition=True,original_binary_unchanged=True,
        **result,diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,
        static_boundary_census_only=True,original_edges_admitted=False,aggregate_edges_added=False,
        call_return_edges_added=False,original_tracer_changed=False,executable_binary_changed=False,
        original_production_gate_changed=False,private_names_or_payload_exported=False,
        negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
        production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--calibrate",action="store_true")
    for k in ("prior","calibration","private","integration","integration-prior","census-prior","whole-prior",
              "branch-prior","structure-prior","switch-prior","original-switch-prior","shadow-prior",
              "reference-shadow-prior","frontier-prior","terminal-actual","authored-actual","census-actual",
              "predicate-actual","typed-actual","typed-census-actual","arithmetic-calibration","arithmetic-actual",
              "vector-calibration","vector-actual","diagnostic-failure","profile-control","root-actual",
              "interval-calibration","interval-actual","declaration-calibration","declaration-actual",
              "overlay-calibration","overlay-failure","parity-failure","overlay-actual","output-calibration",
              "frontier-actual","struct-calibration","struct-actual","local-writer-calibration",
              "local-writer-actual","source-load-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("source_type_index source_pointer_index source_block source_load_shape source_load_type source_root_type source_outer_endpoint source_return source_return_load source_return_root source_member_type source_member_writer source_writer_load source_writer_order source_writer_site source_lane_partition source_authored_boundary source_authored_struct_anchor source_authored_struct_mapping source_authored_struct_partition source_actual source_actual_scope source_calibration source_capture source_global_identity source_exact_replay source_binary_identity".split())
    try:
        if a.calibrate:calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"source_calibration")
        result=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_OUTPUT_SOURCE_LOAD_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_SOURCE_LOAD_CENSUS "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    main()

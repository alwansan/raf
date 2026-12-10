"""Bounded identification of direct typed Input vector endpoints of the 62-edge graph.

Only anonymous counts and decoration categories are exported. Interface
membership and lane coordinates are not runtime vertex binding or values.
"""
import argparse
import json
import struct
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_formal_member_edge_overlay as overlay
from tools.gt_volumetric_unity import original_output_formal_member_lane_transfer as transfer
from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-formal-member-edge-overlay-actual-48525980814.json")


def interfaces(rows):
    result=[]
    for op,a in rows:
        if op!=15:continue
        need(len(a)>=3,"input_entry_shape")
        s=struct.pack("<"+"I"*len(a[2:]),*a[2:])
        end=s.find(b"\0")
        need(end>0 and all(x==0 for x in s[end:((end//4)+1)*4]),"input_entry_string")
        ids=tuple(a[2+end//4+1:])
        need(len(ids)==len(set(ids)),"input_entry_duplicate")
        result.append((a[0],a[1],ids))
    need(len(result)<=32,"input_entry_bound")
    return result


def decorations(rows,root):
    d={}
    for op,a in rows:
        if op==74 and root in a[1:]:return None,"group_decorate"
        if op==332 and a and a[0]==root:return None,"decorate_id"
        if op==71 and len(a)>=2 and a[0]==root and a[1] in (11,30,31):
            if len(a)!=3 or a[1] in d:return None,"duplicate_or_malformed_decoration"
            d[a[1]]=a[2]
    return d,None


def reachable_function(ix,entry,owner):
    graph={}
    for f,b,p,a in ix.calls:
        graph.setdefault(f,set()).add(a[2])
    todo=[entry];seen=set()
    while todo:
        f=todo.pop()
        if f in seen:continue
        seen.add(f)
        need(len(seen)<=10000,"input_call_graph_bound")
        todo.extend(graph.get(f,()))
    return owner in seen


def identify(ix,lid,lane,rows=None):
    rows=ix.rows if rows is None else rows
    f,b,p,a=ix.loads[lid]
    q=ix.resolve(a[2]);pt=ix.pointee(a[2]);t=a[0]
    result=dict(decision="not_direct_input",vector_width=None,entry_stage=None,decoration_kind=None,
                explicit_component=False,coordinate_exact=False,entry_interface_exact=False,load_type_exact=False)
    if len(a)!=3 or q is None or pt!=(1,t) or q!=(a[2],(),t) or ix.roots.get(a[2])!=(None,1,"variable"):
        return result,None
    root=a[2]
    op,ta=ix.m.types.get(t,(0,()))
    if op!=23 or len(ta)!=2 or ix.m.types.get(ta[0])!=(22,(32,)) or not 0<=lane<ta[1] or ta[1] not in (2,3,4) or ix.complete.get(lid)!=t:
        result["decision"]="unsupported_input_type";return result,None
    result.update(vector_width=ta[1],load_type_exact=True)
    decls=[v for op,v in rows if op==59 and len(v)>=2 and v[1]==root]
    if len(decls)!=1 or len(decls[0])!=3 or decls[0][2]!=1 or ix.complete.get(root)!=decls[0][0]:
        result["decision"]="input_variable_mismatch";return result,None
    entries=[(stage,fn,ids) for stage,fn,ids in interfaces(rows) if root in ids and reachable_function(ix,fn,f)]
    if len(entries)!=1:
        result["decision"]="missing_or_ambiguous_entry_interface";return result,None
    stage,fn,ids=entries[0]
    result["entry_interface_exact"]=True
    result["entry_stage"]={0:"vertex",4:"fragment",1:"tess_control",2:"tess_eval",3:"geometry",5:"compute"}.get(stage,"other")
    d,error=decorations(rows,root)
    if error:
        result["decision"]=error;return result,None
    if 30 in d and 11 not in d:
        component=d.get(31,0)
        if not 0<=component<=3 or component+ta[1]>4:
            result["decision"]="unsupported_component_range";return result,None
        result.update(decoration_kind="location",explicit_component=31 in d,coordinate_exact=True,decision="exact_input_location_lane")
        # Exact private identity is entry, variable, location and component.
        return result,(fn,root,"location",d[30],component+lane)
    if 11 in d and 30 not in d and 31 not in d:
        result.update(decoration_kind="builtin",coordinate_exact=True,decision="exact_input_builtin_lane")
        return result,(fn,root,"builtin",d[11],lane)
    result["decision"]="missing_or_conflicting_coordinate"
    return result,None


def inspect(ix,types,ops,constants,imports,seeds,targets,edges,classes,stats):
    old=dict(edges);oldtargets=dict(targets)
    _,bs,_,loads,calls=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes)
    need(bs==stats,"input_baseline")
    mapping={}
    for i,n in sorted(loads):
        profile=frontier.load_profile(ix,i,{n},classes)
        if profile["typed_pointer_storage"]!=7 or profile["root_kind"]!="formal":continue
        dst,_=transfer.transfer(ix,i,n)
        if dst is not None:mapping[i,n]=dst
    new=overlay.merge(types,ops,constants,imports,targets,edges,classes,mapping)
    _,s,_,after,ac=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,new,classes)
    src=set(mapping.values())
    need(all(k in after for k in src),"input_source_reach")
    # Every direct source must be reached by the exact union of its prior
    # caller-side sink sets, plus any previous source use.
    for k in src:
        expected=set(loads.get(k,set()))
        for f,v in mapping.items():
            if v==k:expected.update(loads[f])
        need(after[k]==expected,"input_sink_identity")
    rows=[];identities=set();counts=Counter();visits=Counter()
    for lid,n in sorted(src):
        o,identity=identify(ix,lid,n)
        rows.append(o);counts[o["decision"]]+=1
        if identity is not None:identities.add(identity)
        for label,_ in after[lid,n]:visits[label]+=1
    private={k:v for k,v in loads.items() if (lambda q:q["typed_pointer_storage"]==6 and q["root_kind"]=="global_variable")(frontier.load_profile(ix,k[0],{k[1]},classes))}
    need(all(after.get(k,set())==v for k,v in private.items()) and calls==ac,"input_frontier_preservation")
    need(edges==old and targets==oldtargets and component_trace(types,ops,constants,imports,seeds,targets,edges,classes)[1]==stats,"input_unchanged")
    return dict(prior_edges=len(old),diagnostic_overlay_edges=len(new),source_loads=len({i for i,n in src}),
        source_lanes=len(src),source_visits=sum(visits.values()),visits_by_sink=dict(sorted(visits.items())),
        partition=dict(sorted(counts.items())),exact_identity_lanes=len(identities),
        groups=frontier.count_groups(rows),private_lanes_preserved=len(private),call_lanes_preserved=len(calls),
        call_visits_preserved=sum(map(len,calls.values())),terminal_lanes=len(after),terminal_visits=sum(map(len,after.values())),
        exact_sink_identity=True,prior_graph_unchanged=True,additional_memory_edges=0)


def fixture(mode):
    if mode=="local":return transfer.fixture("vector_exact")
    s=transfer.fixture("source_component" if mode=="partial" else "vector_exact")
    entry='OpEntryPoint GLCompute %100 "main"\nOpExecutionMode %100 LocalSize 1 1 1\n'
    if mode=="builtin":
        replacement='OpEntryPoint Fragment %100 "main" %400 %402\nOpExecutionMode %100 OriginUpperLeft\nOpDecorate %400 BuiltIn FragCoord\nOpDecorate %402 Location 0\n'
    else:
        replacement='OpEntryPoint Vertex %100 "main" %400 %402\nOpDecorate %400 Location 0\n'+('OpDecorate %400 Component 0\n' if mode=="component" else '')+'OpDecorate %402 BuiltIn Position\n'
    need(s.count(entry)==1,"input_fixture")
    s=s.replace(entry,replacement,1)
    s=s.replace("%20 = OpVariable","%401 = OpTypePointer Input %4\n%403 = OpTypePointer Output %4\n%400 = OpVariable %401 Input\n%402 = OpVariable %403 Output\n%20 = OpVariable",1)
    s=s.replace("%203 = OpLoad %4 %202","%203 = OpLoad %4 %400",1)
    s=s.replace("%211 = OpFunctionCall %1 %220 %201","%211 = OpFunctionCall %1 %220 %201\nOpStore %402 %203",1)
    return s


EXPECTED={"location":("exact_input_location_lane",4),"component":("exact_input_location_lane",4),
          "builtin":("exact_input_builtin_lane",4),"partial":("exact_input_location_lane",3),
          "local":("not_direct_input",4)}


def calibrate(out):
    cases={};neg={}
    with tempfile.TemporaryDirectory(prefix="gt-input-interface-") as d:
        for mode,(decision,n) in EXPECTED.items():
            i=selection.build_index(fixture(mode),Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
            seeds=[("position",300,0)]
            _,s=component_trace(ix.m.types,ops,{}, {},seeds,{}, {},{})
            r=inspect(ix,ix.m.types,ops,{}, {},seeds,{}, {},{},s)
            need(r["partition"]=={decision:n} and r["source_lanes"]==n and r["exact_identity_lanes"]==(n if mode!="local" else 0),"input_authored_partition")
            for lane in range(4):
                o,k=identify(ix,203,lane)
                need(o["decision"]==decision,"input_authored_identity")
                if mode=="local":need(k is None,"input_authored_local")
                else:need(k==(100,400,"builtin" if mode=="builtin" else "location",15 if mode=="builtin" else 0,lane),"input_authored_coordinate")
            if mode=="location":
                cases0={
                    "missing_location":([r for r in ix.rows if r!=(71,(400,30,0))],"missing_or_conflicting_coordinate"),
                    "duplicate_location":(ix.rows+[(71,(400,30,0))],"duplicate_or_malformed_decoration"),
                    "conflicting_builtin":(ix.rows+[(71,(400,11,15))],"missing_or_conflicting_coordinate"),
                    "component_overflow":(ix.rows+[(71,(400,31,1))],"unsupported_component_range"),
                    "group_applied":(ix.rows+[(74,(999,400))],"group_decorate"),
                    "entry_missing":([r for r in ix.rows if r[0]!=15],"missing_or_ambiguous_entry_interface")}
                for name,(rows,want) in cases0.items():
                    o,k=identify(ix,203,0,rows)
                    need(o["decision"]==want and k is None,"input_metadata_reject")
                    neg[name]=want
            cases[mode]=r
    report=dict(status="AUTHORED_INPUT_INTERFACE_IDENTITY_PASS",controls=len(cases)+len(neg),validated_vulkan11_modules=len(cases),negative_metadata_controls=neg,cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_INPUT_INTERFACE_IDENTITY "+json.dumps(report,sort_keys=True),flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48525980814 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"input_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"input-interface-identity-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_INPUT_INTERFACE_IDENTITY_PASS" and cal["controls"]==11 and cal["validated_vulkan11_modules"]==5 and len(cal["negative_metadata_controls"])==6 and not cal["original_read"],"input_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"input_capture")
        captures.append(args)
        return overlay.inspect(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(overlay.observe,{"inspect":capture})(a)
    need(len(captures)==1 and json.loads(read(a.output.parent/"formal-member-edge-overlay.json",256*1024))==old["observed"],"input_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"input_binary")
    before=(dict(edges),dict(targets))
    c=inspect(*captures[0])
    need((c["prior_edges"],c["diagnostic_overlay_edges"],c["source_loads"],c["source_lanes"],c["source_visits"],c["private_lanes_preserved"],c["call_lanes_preserved"],c["call_visits_preserved"],c["terminal_lanes"],c["terminal_visits"])==(60,62,1,2,8,3,32,80,5,14),"input_original_population")
    need(c["visits_by_sink"]=={"position":8} and (edges,targets)==before and read(p,1024*1024)==raw,"input_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_INPUT_INTERFACE_IDENTITY",prior_run=48525980814,exact_prior_replay=True,prior_exact_uniform_lanes=32,**c,original_binary_unchanged=True,original_edges_admitted=False,runtime_vertex_binding_verified=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"input-interface-identity.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_INPUT_INTERFACE_IDENTITY "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--input-calibrate" in sys.argv:
        p=argparse.ArgumentParser()
        p.add_argument("--input-calibrate",action="store_true")
        p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:return observe(a)
            except ValueError as exc:
                msg=str(exc)
                print("GT_INPUT_INTERFACE_IDENTITY_GATE "+(msg if msg.startswith("input_") and msg.replace("_","").isalnum() and len(msg)<80 else "other_value_error"),flush=True)
                raise
        clone(join.main,{"observe":diagnosed})()

"""Authored-only shadow replay of exact known returning read-only switch calls.

The binary, production shader and historical memory tracer remain unchanged.
Only a separate in-memory instruction view substitutes certified call rows with
an already admitted no-memory-write marker for the backward store scan.
No call-return dependency edges are introduced.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity.audit import need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import FIXTURE, SwitchModule, classify, calibrate
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges


def shadow_view(rows, m, requested):
    calls={}
    owner=None
    for op,a in rows:
        if op==54:owner=a[1]
        elif op==56:owner=None
        elif op==57:
            need(owner is not None and a[1] not in calls,"call_site")
            calls[a[1]]=(owner,a)
    need(set(requested)<=set(calls),"requested_call_population")
    decisions={}
    for cid in sorted(requested):
        owner,call=calls[cid]
        c=classify(m,owner,call);o=c["observation"]
        selected=(o or {}).get("selected_return_lanes") or []
        ok=(c["classification"]=="read_only_switch_structure" and
            o["callee_memory_write_free_in_whitelist"] and
            o["selector_evidence"]=="literal_same_block_store" and
            o["selected_kind"]=="case" and o["all_switch_targets_return"] and
            o["selected_return_provenance_admitted"] and len(selected)==4 and
            all(x[0]=="uniform" for x in selected))
        decisions[cid]=("certified_known_uniform_case" if ok else
                        c["classification"] if o is None else
                        "nonadmitted_"+o["selected_kind"] if o["all_switch_targets_return"] else
                        "nonadmitted_unreachable_arm")
    allowed={i for i,v in decisions.items() if v=="certified_known_uniform_case"}
    # OpNoLine is already in the historical helper's safe set. This view is
    # NOT an executable module, never serialized or used for call result SSA.
    view=[(317,()) if op==57 and a[1] in allowed else (op,a) for op,a in rows]
    need(len(view)==len(rows) and sum(x!=y for x,y in zip(view,rows,strict=True))==len(allowed),"view_delta")
    return view,decisions,allowed


def fixture():
    s=FIXTURE
    def change(old,new):
        nonlocal s
        need(s.count(old)==1,"fixture_anchor");s=s.replace(old,new)
    change("%15 = OpTypeFunction %1","%15 = OpTypeFunction %1\n%16 = OpTypePointer Function %4")
    change("%903 = OpVariable %11 Function","%903 = OpVariable %11 Function\n%906 = OpVariable %16 Function\n%907 = OpVariable %16 Function\n%908 = OpVariable %16 Function")
    def probes(call,selector,before,after):
        old=f"OpStore %902 %{selector}\n%{call} = OpFunctionCall %4 "
        need(s.count(old)==1,"probe_anchor")
        change(old,before+old)
        line=next(x for x in s.splitlines() if x.startswith(f"%{call} = OpFunctionCall"))
        change(line,line+"\n"+after)
    pre="OpStore %31 %21\nOpStore %906 %22\n"
    probes(920,42,pre+"OpStore %907 %22\n","%5100 = OpLoad %3 %31\n%5101 = OpLoad %4 %906\n%5102 = OpLoad %4 %908")
    probes(921,60,pre,"%5103 = OpLoad %3 %31\n%5104 = OpLoad %4 %906\n%5105 = OpLoad %4 %907")
    probes(922,64,pre,"%5106 = OpLoad %3 %31\n%5107 = OpLoad %4 %906")
    change("%923 = OpFunctionCall %4 %1000 %902","%923 = OpFunctionCall %4 %1000 %902\n%5108 = OpLoad %3 %31\n%5109 = OpLoad %4 %906")
    probes(925,41,pre,"%5110 = OpLoad %3 %31\n%5111 = OpLoad %4 %906")
    probes(929,40,pre,"%5112 = OpLoad %3 %31\n%5113 = OpLoad %4 %906")
    probes(930,40,pre,"%5114 = OpLoad %3 %31\n%5115 = OpLoad %4 %906")
    probes(934,65,pre,"%5116 = OpLoad %3 %31\n%5117 = OpLoad %4 %906\nOpStore %31 %20\n%5118 = OpLoad %3 %31\nOpStore %906 %22\n%5119 = OpLoad %4 %906")
    return s


def analyze(raw):
    rows=list(instructions(raw));m=SwitchModule(rows)
    types=m.types;variables={};chains={};copies={};ops={}
    value_ops={1,12,41,42,43,44,45,46,61,77,79,80,81,82,83,127,129,131,133,136,142,143,144,145,146,148,169,245,57}
    for op,a in rows:
        if op in value_ops and len(a)>=2:ops[a[1]]=(op,a[0],a[2:])
        if op==59 and len(a)>=3:variables[a[1]]=(a[0],a[2])
        elif op in (65,66) and len(a)>=4:chains[a[1]]=(a[2],a[3:])
        elif op==83 and len(a)==3:copies[a[1]]=a[2]
    def ptr(i,seen=()):
        if i in seen or len(seen)>=32:return None
        if i in variables:return i,()
        if i in copies:return ptr(copies[i],seen+(i,))
        if i in chains:
            base,indices=chains[i];p=ptr(base,seen+(i,))
            if p is not None:return p[0],p[1]+tuple(m.int_constants.get(x,(None,None))[1] for x in indices)
        return None
    def replay(view):
        return same_block_memory_edges(view,types,ops,variables,ptr,{})
    before,base_counts=replay(rows)
    view,decisions,allowed=shadow_view(rows,m,set(range(920,935)))
    after,shadow_counts=replay(view)
    need(allowed=={920,921,934},"certified_population")
    need(all(after.get(k)==v for k,v in before.items()),"baseline_edge_preservation")
    def lanes(e,id_):
        return [[lane,*e[id_,lane]] for lane in range(4) if (id_,lane) in e]
    probes={str(i):dict(baseline=lanes(before,i),shadow=lanes(after,i)) for i in range(5100,5120)}
    scalar=[[0,21,0]];vector=[[i,22,i] for i in range(4)]
    positives={5100:scalar,5101:vector,5103:scalar,5104:vector,5105:vector,5116:scalar,5117:vector}
    blocked={5102,5106,5107,5108,5109,5110,5111,5112,5113,5114,5115}
    for i,e in positives.items():need(probes[str(i)]==dict(baseline=[],shadow=e),"positive_"+str(i))
    for i in blocked:need(probes[str(i)]==dict(baseline=[],shadow=[]),"negative_"+str(i))
    need(probes["5118"]==dict(baseline=[[0,20,0]],shadow=[[0,20,0]]) and
         probes["5119"]==dict(baseline=vector,shadow=vector),"direct_edges")
    limited,_,limited_allowed=shadow_view(rows,m,{920,934})
    le,_=replay(limited)
    need(limited_allowed=={920,934} and not any(lanes(le,i) for i in (5103,5104,5105)),"explicit_site_scope")
    empty,_,a=shadow_view(rows,m,set())
    need(not a and empty==rows and replay(empty)==(before,base_counts),"empty_scope")
    try:shadow_view(rows,m,{999999})
    except Exception:pass
    else:raise ValueError("unknown_site_accepted")
    return dict(status="AUTHORED_SWITCH_SHADOW_MEMORY_PASS",certified_sites=sorted(allowed),
                decisions={str(k):v for k,v in decisions.items()},probes=probes,
                baseline_edges=len(before),shadow_edges=len(after),
                baseline_preserved=True,new_edges=len(after)-len(before),
                positive_probe_lanes=sum(len(v) for v in positives.values()),
                positive_probes=len(positives),blocked_probes=len(blocked),unchanged_probes=2,
                explicit_scope_pass=True,empty_scope_pass=True,unknown_site_rejected=True,
                original_read=False,original_tracer_changed=False,executable_binary_changed=False,
                call_return_edges_added=False,runtime=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser();p.add_argument("--output",required=True,type=Path);p.add_argument("--calibration",required=True,type=Path);a=p.parse_args()
    c=json.loads(a.calibration.read_text())
    need(c["run"]==48376951031 and c["conclusion"]=="success" and c["independent_aggregate_pass"],"prior_receipt")
    def run_fixture(root,name,s):
        asm=root/(name+".spvasm");binary=root/(name+".spv")
        asm.write_text(s,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
        subprocess.run(["spirv-val","--target-env","vulkan1.1",str(binary)],check=True)
        return binary.read_bytes()
    with tempfile.TemporaryDirectory(prefix="gt-authored-shadow-") as d:
        root=Path(d)
        need(calibrate(run_fixture(root,"prior",FIXTURE))==c["observed"],"prior_calibration_exact")
        o=analyze(run_fixture(root,"shadow",fixture()))
    o["prior_calibration_exact"]=True
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_SWITCH_SHADOW_MEMORY "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()

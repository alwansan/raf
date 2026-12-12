"""Bounded private symbolic output DAG, with independent endpoint parity.

Retain exact ordered scalar operands and literal bits only in runner memory.
Publish anonymous counts, never source expressions, IDs, coordinates or bits.
This is not numerical evaluation, source reconstruction, or a production gate.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from tools.gt_volumetric_unity import original_output_private_input_edge_overlay as prior
from tools.gt_volumetric_unity import original_output_formal_member_edge_overlay as overlay
from tools.gt_volumetric_unity import original_output_selected_uniform_join as uniform
from tools.gt_volumetric_unity import original_output_input_interface_identity as interface
from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import authored_switch_uniform_accessor as switch
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-original-output-private-input-edge-overlay-actual-48947443254.json")
LIMIT=100000
ARITH={129:"fadd",131:"fsub",133:"fmul",136:"fdiv"}
NAMES=set("input uniform literal memory copy negate fadd fsub fmul fdiv dot vector_scalar fma construct shuffle extract insert selected_uniform unsupported undefined".split())


class Dag:
    def __init__(self,ix,types,ops,constants,imports,targets,edges):
        self.ix,self.types,self.ops,self.constants,self.imports,self.targets,self.edges=ix,types,ops,constants,imports,targets,edges
        self.nodes={};self.active=set();self.returns={};self.leaves={}

    def width(self,i):
        return frontier.width(self.types,self.ops[i][1]) if i in self.ops else 0

    def scalar(self,t):
        op,a=self.types.get(t,(0,()))
        return a[0] if op==23 else t

    def float32(self,i):
        return i in self.ops and self.types.get(self.scalar(self.ops[i][1]))==(22,(32,))

    def node(self,k):
        if k in self.nodes:return
        need(k not in self.active and len(self.active)<256 and len(self.nodes)<LIMIT,"symbolic_dag_bound")
        self.active.add(k)
        i,n=k
        tag="unsupported";children=();leaf=None
        if i in self.ops and 0<=n<self.width(i):
            op,t,a=self.ops[i];w=self.width(i)
            scalar=self.scalar(t)
            def same(v):
                return v in self.ops and self.scalar(self.ops[v][1])==scalar
            def sw(v):
                return same(v) and self.width(v)==w
            if k in self.targets:
                origin=uniform.target_origin(self.ix,self.ops,k)
                tag="uniform";leaf=("target",k,origin)
            elif op==61:
                if k in self.edges:
                    dst=self.edges[k]
                    need(dst[0] in self.ops and 0<=dst[1]<self.width(dst[0]) and same(dst[0]),"symbolic_memory_type")
                    tag="memory";children=(dst,)
                else:
                    profile,identity=interface.identify(self.ix,i,n)
                    if identity is not None and profile["entry_stage"]=="vertex":
                        tag="input";leaf=("load",k,identity)
                    else:leaf=("load",k,None)
            elif op==57:
                if i not in self.returns:self.returns[i]=uniform.selected(self.ix,i) or {}
                x=self.returns[i].get(k)
                if x is not None:
                    j,m,origin=x
                    dst=(j,m)
                    if dst in self.targets and j in self.ops and same(j) and uniform.target_origin(self.ix,self.ops,dst)==origin:
                        tag="selected_uniform";leaf=("call",k,dst);children=(dst,)
                    else:leaf=("call",k,None)
                else:leaf=("call",k,None)
            elif op in (43,46):
                if self.types.get(scalar,(0,()))[0] in (21,22) and self.types[scalar][1][0]==32:
                    if op==43 and w==1 and len(a)==1:
                        tag="literal";leaf=("bits",scalar,a[0])
                    elif op==46 and not a:
                        tag="literal";leaf=("bits",scalar,0)
            elif op==44 and len(a)==w and all(self.width(v)==1 and same(v) for v in a):
                tag="construct";children=((a[n],0),)
            elif op in (1,45):
                tag="undefined"
            elif op==83 and len(a)==1 and sw(a[0]):
                tag="copy";children=((a[0],n),)
            elif op==127 and len(a)==1 and sw(a[0]) and self.float32(i):
                tag="negate";children=((a[0],n),)
            elif op in ARITH and len(a)==2 and all(sw(v) for v in a) and self.float32(i):
                tag=ARITH[op];children=tuple((v,n) for v in a)
            elif op==148 and len(a)==2 and w==1 and all(same(v) for v in a) and self.width(a[0])==self.width(a[1]) in (2,3,4) and self.float32(i):
                tag="dot";children=tuple((v,j) for j in range(self.width(a[0])) for v in a)
            elif op==142 and len(a)==2 and sw(a[0]) and same(a[1]) and self.width(a[1])==1 and self.float32(i):
                tag="vector_scalar";children=((a[0],n),(a[1],0))
            elif op==12 and len(a)==5 and self.imports.get(a[0])=="GLSL.std.450" and a[1]==50 and all(sw(v) for v in a[2:]) and self.float32(i):
                tag="fma";children=tuple((v,n) for v in a[2:])
            elif op==80 and a and all(same(v) and self.width(v)>0 for v in a) and sum(self.width(v) for v in a)==w:
                q=n
                for v in a:
                    if q<self.width(v):tag="construct";children=((v,q),);break
                    q-=self.width(v)
            elif op==79 and len(a)==2+w and all(same(v) and self.width(v)>0 for v in a[:2]):
                s=a[n+2]
                if s==0xffffffff:tag="undefined"
                elif 0<=s<self.width(a[0]):tag="shuffle";children=((a[0],s),)
                elif self.width(a[0])<=s<self.width(a[0])+self.width(a[1]):tag="shuffle";children=((a[1],s-self.width(a[0])),)
            elif op in (77,81) and len(a)==2 and w==1 and same(a[0]):
                q=a[1] if op==81 else self.constants.get(a[1])
                if type(q) is int and 0<=q<self.width(a[0]):tag="extract";children=((a[0],q),)
            elif op==82 and len(a)==3 and self.width(a[0])==1 and same(a[0]) and sw(a[1]) and 0<=a[2]<w:
                tag="insert";children=((a[0],0),) if n==a[2] else ((a[1],n),)
        need(tag in NAMES,"symbolic_tag")
        self.nodes[k]=(tag,children,leaf)
        for dst in children:self.node(dst)
        self.active.remove(k)

    def walk(self,k):
        self.node(k);todo=[k];seen=set()
        while todo:
            v=todo.pop()
            if v in seen:continue
            seen.add(v);todo.extend(self.nodes[v][1])
            need(len(seen)<=LIMIT,"symbolic_walk_bound")
        return seen


def inspect(ix,types,ops,constants,imports,seeds,targets,edges,classes):
    old=dict(edges);old_targets=dict(targets)
    bh,bs,bp,bl,bc=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes)
    d=Dag(ix,types,ops,constants,imports,targets,edges)
    direct=defaultdict(set);loads=defaultdict(set);calls=defaultdict(set);projected=defaultdict(set)
    identities=set();rows=[];seen_sinks=set();unresolved=set();undefined=set();fma={}
    for label,i,base in seeds:
        for n in range(d.width(i)):
            sink=(label,base+n);need(sink not in seen_sinks,"symbolic_sink_collision");seen_sinks.add(sink)
            nodes=d.walk((i,n));bad=set();undef=set();inputs=set();uniforms=set()
            # Direct endpoint parity stops at a selected call. The DAG also
            # includes its independently authenticated Uniform target child.
            todo=[(i,n)];seen=set()
            while todo:
                k=todo.pop()
                if k in seen:continue
                seen.add(k);tag,children,leaf=d.nodes[k]
                if k in targets:direct[k].add(sink);continue
                if leaf and leaf[0]=="call":calls[k].add(sink);continue
                if leaf and leaf[0]=="load":loads[k].add(sink);continue
                todo.extend(children)
            for k in nodes:
                tag,children,leaf=d.nodes[k]
                if tag=="input":
                    identities.add(leaf[2]);inputs.add(leaf[2])
                elif tag=="uniform":
                    uniforms.add(leaf[1]);projected[leaf[1]].add(sink)
                elif tag=="unsupported":bad.add(k)
                elif tag=="undefined":undef.add(k)
                elif tag=="fma":
                    need(len(children)==3,"symbolic_fma_arity")
                    fma[k]=tuple(d.nodes[x][0] for x in children)
            unresolved.update(bad);undefined.update(undef)
            rows.append(dict(sink=label,input_lanes=len(inputs),uniform_lanes=len(uniforms),
                unresolved_nodes=len(bad),undefined_nodes=len(undef),node_count=len(nodes),
                fma_nodes=sum(d.nodes[k][0]=="fma" for k in nodes)))
    need(dict(loads)==bl and dict(calls)==bc and dict(direct)=={k:v for k,v in bh.items() if v},"symbolic_endpoint_parity")
    expected={k:set(v) for k,v in bh.items()}
    selected_count=0;selected_visits=0
    for k,sinks in bc.items():
        tag,_,leaf=d.nodes[k]
        if tag=="selected_uniform":
            expected[leaf[2]].update(sinks);selected_count+=1;selected_visits+=len(sinks)
    need(dict(projected)=={k:v for k,v in expected.items() if v},"symbolic_uniform_projection")
    need(edges==old and targets==old_targets,"symbolic_unchanged")
    tags=Counter(t for t,_,_ in d.nodes.values())
    out=dict(diagnostic_edges=len(edges),sink_lanes=len(seen_sinks),unique_nodes=len(d.nodes),
        node_kinds=dict(sorted(tags.items())),unresolved_nodes=len(unresolved),undefined_nodes=len(undefined),
        complete_sink_lanes=sum(not r["unresolved_nodes"] and not r["undefined_nodes"] for r in rows),
        exact_input_identity_lanes=len(identities),terminal_load_lanes=len(bl),terminal_load_visits=sum(map(len,bl.values())),
        selected_uniform_call_lanes=selected_count,selected_uniform_call_visits=selected_visits,
        projected_uniform_target_lanes=len(projected),call_lanes=len(bc),call_visits=sum(map(len,bc.values())),
        fma_lanes=len(fma),fma_operand_groups=frontier.count_groups([dict(operands=list(v)) for v in fma.values()]),
        sink_groups=frontier.count_groups(rows),exact_endpoint_parity=True,exact_projection_parity=True,baseline_unchanged=True)
    return out


def private_graph(ix,types,ops,constants,imports,seeds,targets,edges,classes):
    _,_,_,loads,_=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes)
    mapping={}
    for k in loads:
        profile=frontier.load_profile(ix,k[0],{k[1]},classes)
        if profile["typed_pointer_storage"]==6 and profile["root_kind"]=="global_variable":
            o,dst,identity=prior.classify(ix,*k)
            if dst is not None: mapping[k]=dst
    return overlay.merge(types,ops,constants,imports,targets,edges,classes,mapping)


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-symbolic-output-") as d:
        for mode in ("location","partial","local","prior_call","fma"):
            s=prior.fixture("location" if mode=="fma" else mode)
            seed=320
            if mode=="fma":
                s=s.replace("OpMemoryModel Logical GLSL450","%500 = OpExtInstImport \"GLSL.std.450\"\nOpMemoryModel Logical GLSL450",1)
                s=s.replace("%320 = OpLoad %4 %22","%320 = OpLoad %4 %22\n%321 = OpVectorShuffle %4 %320 %320 0 0 0 0\n%322 = OpExtInst %4 %500 Fma %320 %321 %320\n%323 = OpFAdd %4 %322 %320",1);seed=323
            x=selection.build_index(s,Path(d),mode);ix=join.Refined(x.rows,x.complete,x.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (1,12,43,44,45,46,57,61,77,79,80,81,82,83,127,129,131,133,136,142,148)}
            classes={i:ix.pointee(a[2])[0] for i,(f,b,p,a) in ix.loads.items() if ix.pointee(a[2]) is not None}
            imports={500:"GLSL.std.450"} if mode=="fma" else {}
            seeds=[("position",seed,0)]
            edges=private_graph(ix,ix.m.types,ops,{},imports,seeds,{}, {},classes)
            r=inspect(ix,ix.m.types,ops,{},imports,seeds,{},edges,classes)
            n={"location":4,"partial":3,"local":0,"prior_call":0,"fma":4}[mode]
            need(r["complete_sink_lanes"]==n and r["exact_input_identity_lanes"]==n and r["diagnostic_edges"]==n,"symbolic_private_control")
            if mode=="fma":
                need(r["fma_lanes"]==4 and r["node_kinds"]["fma"]==4 and r["node_kinds"]["shuffle"]==4
                    and r["fma_operand_groups"]==[{"count":4,"observation":{"operands":["memory","shuffle","memory"]}}],"symbolic_fma_control")
                need(sorted((g["observation"]["input_lanes"],g["count"]) for g in r["sink_groups"])==[(1,1),(2,3)],"symbolic_broadcast_control")
            cases[mode]=r
        x=selection.build_index(switch.FIXTURE,Path(d),"uniform");ix=join.Refined(x.rows,x.complete,x.defs)
        ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
        target={(i,0):(0,(2,n)) for n,i in enumerate((1075,1077,1079,1081))}
        for mode,seed,n in (("uniform",920,4),("unmatched_uniform",921,0),("unsupported_call",922,0)):
            r=inspect(ix,ix.m.types,ops,{}, {},[("position",seed,0)],target,{}, {})
            need(r["complete_sink_lanes"]==r["selected_uniform_call_lanes"]==r["projected_uniform_target_lanes"]==n
                and r["call_lanes"]==4,"symbolic_uniform_control")
            cases[mode]=r
    data=dict(status="AUTHORED_SYMBOLIC_OUTPUT_DAG_PASS",controls=len(cases),validated_vulkan11_modules=6,cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_SYMBOLIC_OUTPUT_DAG_PASS",flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48947443254 and old["conclusion"]=="success" and old["artifact_digest_locally_verified"]
        and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"symbolic_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"symbolic-output-dag-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_SYMBOLIC_OUTPUT_DAG_PASS" and cal["controls"]==8 and cal["validated_vulkan11_modules"]==6 and not cal["original_read"] and not cal["original_edges_admitted"],"symbolic_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"symbolic_capture");captures.append(args)
        return prior.inspect(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(prior.observe,{"inspect":capture})(a)
    previous=json.loads(read(a.output.parent/"private-input-edge-overlay.json",256*1024))
    need(len(captures)==1 and previous==old["observed"],"symbolic_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes=captures[0]
    need(len(edges)==62 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"symbolic_binary")
    new=private_graph(ix,types,ops,constants,imports,seeds,targets,edges,classes)
    need(len(new)==65,"symbolic_overlay")
    c=inspect(ix,types,ops,constants,imports,seeds,targets,new,classes)
    need((c["terminal_load_lanes"],c["terminal_load_visits"],c["exact_input_identity_lanes"],c["call_lanes"],c["call_visits"],c["selected_uniform_call_lanes"],c["selected_uniform_call_visits"],c["projected_uniform_target_lanes"])==(5,14,5,32,80,32,80,32)
         and read(p,1024*1024)==raw,"symbolic_original_population")
    data=dict(status="OBSERVED_ORIGINAL_SYMBOLIC_OUTPUT_DAG",prior_run=48947443254,exact_prior_replay=True,
        **c,original_binary_unchanged=True,original_edges_admitted=False,runtime_vertex_binding_verified=False,
        complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"symbolic-output-dag.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_SYMBOLIC_OUTPUT_DAG_PASS",flush=True)
    return result


if __name__=="__main__":
    if "--symbolic-output-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--symbolic-output-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()

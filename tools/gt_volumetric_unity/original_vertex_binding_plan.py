"""Private vertex ABI plan for isolated synthetic replay, not runtime binding proof."""
import argparse
import copy
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_numeric_output_replay as numeric
from tools.gt_volumetric_unity import original_output_symbolic_output_dag as symbolic
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_input_interface_identity as interface
from tools.gt_volumetric_unity import authored_switch_uniform_accessor as switch
from tools.gt_volumetric_unity.authored_vertex_xfb.fixture import assembly
from tools.gt_volumetric_unity.compiled_reflection import reflect
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

RECEIPTS=Path("clients/GT/sessions")
NUMERIC=RECEIPTS/"20261212-volumetric-original-output-numeric-output-replay-actual-48949238182.json"
FMA=RECEIPTS/"20261212-volumetric-authored-vertex-fma-modes-actual-48957238722.json"

class Rejected(ValueError):
    pass

def req(ok,code):
    if not ok:raise Rejected(code)

class Layout:
    """Independent raw declaration/decoration census, joined to reflection."""
    def __init__(self,rows,reflection):
        self.rows=rows
        self.ref=reflection
        self.types={}
        self.constants={}
        self.variables={}
        self.dec={}
        self.members={}
        self.group_targets=set()
        self.group_members=set()
        self.dec_id_targets=set()
        for op,a in rows:
            a=tuple(a)
            if op in (21,22,23,24,28,29,30,32):
                req(a[0] not in self.types,"duplicate_type")
                self.types[a[0]]=(op,a[1:])
            elif op==43 and len(a)==3:
                self.constants[a[1]]=(a[0],a[2])
            elif op==59 and len(a)>=3:
                req(a[1] not in self.variables,"duplicate_variable")
                self.variables[a[1]]=(a[0],a[2],len(a))
            elif op==71 and len(a)>=2:
                self.dec.setdefault(a[0],[]).append(a[1:])
            elif op==72 and len(a)>=3:
                self.members.setdefault((a[0],a[1]),[]).append(a[2:])
            elif op==74:
                self.group_targets.update(a[1:])
            elif op==75:
                self.group_members.update(zip(a[1::2],a[2::2]))
            elif op==332 and a:
                self.dec_id_targets.add(a[0])
        self.entries=interface.interfaces(rows)
        self.ubos={}
        for b in reflection.get("ubos",[]):
            c=(b.get("set"),b.get("binding"))
            req(all(type(x) is int and 0<=x<4096 for x in c) and c not in self.ubos,"reflection_descriptor_collision")
            self.ubos[c]=b

    def ty(self,t,op=None):
        q=self.types.get(t)
        req(q is not None and (op is None or q[0]==op),"raw_type")
        return q[1]

    def decorations(self,root):
        req(root not in self.group_targets and root not in self.dec_id_targets,"unsupported_group_decoration")
        return self.dec.get(root,[])

    def member_decorations(self,st,i):
        req((st,i) not in self.group_members,"unsupported_group_member")
        return self.members.get((st,i),[])

    def one(self,ds,code,arity,optional=False):
        hit=[a for a in ds if a[0]==code]
        if optional and not hit:return None
        req(len(hit)==1 and len(hit[0])==arity+1,"missing_or_duplicate_decoration")
        return hit[0][1] if arity==1 else True

    def pointer(self,root,storage):
        req(root in self.variables,"missing_variable")
        t,sc,n=self.variables[root]
        a=self.ty(t,32)
        req(sc==storage and n==3 and len(a)==2 and a[0]==storage,"variable_pointer")
        return a[1]

    def float_width(self,t):
        op,a=self.types.get(t,(0,()))
        if (op,a)==(22,(32,)):return 1
        req(op==23 and len(a)==2 and 2<=a[1]<=4 and self.types.get(a[0])==(22,(32,)),"unsupported_float_interface_type")
        return a[1]

    def coord(self,ds,w):
        loc=self.one(ds,30,1,True)
        comp=self.one(ds,31,1,True)
        builtin=self.one(ds,11,1,True)
        req((loc is None)!=(builtin is None),"interface_coordinate")
        if loc is not None:
            comp=0 if comp is None else comp
            req(0<=loc<4096 and 0<=comp<4 and comp+w<=4,"component_range")
            return "location",loc,comp
        req(comp is None,"builtin_component")
        return "builtin",builtin,0

    def reflected_port(self,kind,loc,w,comp):
        rows=[r for r in self.ref.get(kind,[]) if r.get("location")==loc]
        name="float" if w==1 else "vec"+str(w)
        rows=[r for r in rows if r.get("type")==name and r.get("component",comp)==comp and not r.get("array")]
        req(len(rows)==1,"reflection_port")

    def input_port(self,entry,root,ids):
        req(root in ids,"input_entry")
        w=self.float_width(self.pointer(root,1))
        kind,loc,comp=self.coord(self.decorations(root),w)
        req(kind=="location","unsupported_input_builtin")
        self.reflected_port("inputs",loc,w,comp)
        return (entry,root,kind,loc,comp),w

    def descriptor(self,root):
        st=self.pointer(root,2)
        self.ty(st,30)
        self.one(self.decorations(st),2,0)
        req(not any(a[0]==3 for a in self.decorations(st)),"buffer_block")
        d=self.decorations(root)
        binding=self.one(d,33,1);set_=self.one(d,34,1)
        req(0<=set_<4096 and 0<=binding<4096,"descriptor_range")
        coord=(set_,binding)
        b=self.ubos.get(coord)
        req(b is not None and not b.get("array"),"reflection_ubo")
        size=b.get("block_size")
        req(type(size) is int and 0<size<=1024*1024,"ubo_size_bound")
        return st,coord,b,size

    def uniform_lane(self,root,path):
        req(len(path)==3 and all(type(i) is int and i>=0 for i in path),"uniform_path")
        m,j,k=path
        st,coord,b,size=self.descriptor(root)
        members=self.ty(st,30)
        req(m<len(members),"member_index")
        ds=self.member_decorations(st,m)
        offset=self.one(ds,35,1)
        req(offset%4==0 and offset>=0,"member_offset")
        rm=[r for r in self.ref.get("types",{}).get(b.get("type"),{}).get("members",[]) if r.get("offset")==offset]
        req(len(rm)==1,"reflection_member")
        rm=rm[0]
        t=members[m]
        op,a=self.types.get(t,(0,()))
        req(len(a)==2 and self.float_width(a[0])==4 and 0<=k<4,"uniform_vector")
        if op==28:
            ct=self.constants.get(a[1])
            req(ct is not None and self.types.get(ct[0],(0,()))[0]==21 and 0<ct[1]<=4096 and j<ct[1],"array_length")
            stride=self.one(self.decorations(t),6,1)
            req(stride>=16 and stride%16==0,"array_stride")
            req(rm.get("type")=="vec4" and rm.get("array")==[ct[1]] and rm.get("array_stride")==stride and not rm.get("matrix_stride"),"reflection_array")
            byte=offset+j*stride+k*4
            end=offset+(ct[1]-1)*stride+16
            kind="vec4_array"
        elif op==24:
            req(a[1]==4 and j<4,"matrix_shape")
            stride=self.one(ds,7,1)
            col=self.one(ds,5,0,True);row=self.one(ds,4,0,True)
            req(bool(col)!=bool(row) and stride>=16 and stride%16==0,"matrix_layout")
            req(rm.get("type")=="mat4" and rm.get("matrix_stride")==stride and bool(rm.get("row_major",False))==bool(row) and not rm.get("array"),"reflection_matrix")
            byte=offset+(k if row else j)*stride+(j if row else k)*4
            end=offset+3*stride+16
            kind="row_major_mat4" if row else "column_major_mat4"
        else:raise Rejected("unsupported_uniform_member")
        req(offset<=byte and byte+4<=end<=size,"uniform_block_bounds")
        # Reject overlapping independently reflected member offsets inside the selected member.
        other=[r.get("offset") for r in self.ref["types"][b["type"]]["members"] if r is not rm]
        req(all(type(o) is int and not offset<=o<end for o in other),"member_overlap")
        return (coord[0],coord[1],byte),kind,size

    def output_port(self,root,path,ids):
        req(root in ids,"output_entry")
        t=self.pointer(root,3)
        ds=self.decorations(root)
        if path:
            req(len(path)==1,"output_member_path")
            mem=self.ty(t,30)
            req(path[0]<len(mem),"output_member_index")
            ds=self.member_decorations(t,path[0]);t=mem[path[0]]
        w=self.float_width(t)
        kind,loc,comp=self.coord(ds,w)
        if kind=="builtin":req(loc==0 and w==4,"unsupported_output_builtin")
        else:self.reflected_port("outputs",loc,w,comp)
        return (kind,loc,comp),w,t

def capture_plan(ix,types,ops,constants,imports,seeds,targets,edges,classes,path):
    raw=read(path,1024*1024)
    layout=Layout(ix.rows,reflect(path,0))
    entries=[(f,ids) for model,f,ids in layout.entries if model==0]
    need(len(entries)==1,"binding_vertex_entry")
    entry,ids=entries[0]
    graph=symbolic.Dag(ix,types,ops,constants,imports,targets,edges)
    for label,i,n in seeds:
        for lane in range(graph.width(i)):graph.walk((i,lane))
    keys=sorted({numeric.leaf_key(tag,leaf) for tag,_,leaf in graph.nodes.values() if tag in ("input","uniform")})
    need(len(keys)==37 and len(graph.nodes)==176 and len(edges)==65,"binding_prior_graph")
    ins=[k[1] for k in keys if k[0]=="input"];uns=[k[1] for k in keys if k[0]=="uniform"]
    need(len(ins)==5 and len(uns)==32,"binding_prior_population")
    rejected=Counter();input_coords=set();uniform_coords=set();port_coords=set();resources=set();kinds=Counter()
    input_ok=0;uniform_ok=0;output_ok=0
    input_ports={}
    declared_input_roots=[r for r in ids if layout.variables.get(r,(None,None,None))[1]==1]
    for r in declared_input_roots:
        try:
            identity,w=layout.input_port(entry,r,ids)
            coords={(identity[3],identity[4]+k) for k in range(w)}
            req(not port_coords&coords,"input_location_collision")
            port_coords.update(coords)
            input_ports[r]=(identity,w)
        except Rejected as e:rejected["declared_input_"+str(e)]+=1
    for ident in ins:
        try:
            fn,r,kind,loc,comp=ident
            req(r in input_ports,"input_port_unadmitted")
            a,w=input_ports[r]
            req((fn,r,kind,loc)==a[:4] and a[4]<=comp<a[4]+w,"input_identity")
            req((loc,comp) not in input_coords,"input_lane_collision")
            input_coords.add((loc,comp));input_ok+=1
        except Rejected as e:rejected["input_"+str(e)]+=1
    all_uniform_roots=[r for r,(_,sc,_) in layout.variables.items() if sc==2]
    for r in all_uniform_roots:
        try:
            st,coord,b,size=layout.descriptor(r)
            req(coord not in resources,"descriptor_slot_collision")
            resources.add(coord)
        except Rejected as e:rejected["declared_uniform_"+str(e)]+=1
    for root,full in uns:
        try:
            coord,kind,size=layout.uniform_lane(root,full)
            req(coord not in uniform_coords,"uniform_byte_collision")
            uniform_coords.add(coord);uniform_ok+=1;kinds[kind]+=1
        except Rejected as e:rejected["uniform_"+str(e)]+=1
    output_coords=set();output_store_count=0;output_ports=set()
    declared_output_roots=[r for r in ids if layout.variables.get(r,(None,None,None))[1]==3]
    stores=[]
    for f,b,pos,a in ix.stores:
        if len(a)<2 or not ix.pointee(a[0]) or ix.pointee(a[0])[0]!=3:continue
        stores.append((f,a,ix.resolve(a[0])))
    for label,i,base in seeds:
        w=graph.width(i)
        try:
            hits=[(f,a,q) for f,a,q in stores if a[1]==i]
            req(len(hits)==1 and len(hits[0][1])==2 and hits[0][2] is not None,"output_store_unique")
            f,a,(root,subpath,t)=hits[0]
            req(interface.reachable_function(ix,entry,f) and ix.complete.get(i)==t,"output_store_type")
            coord,width,decl=layout.output_port(root,subpath,ids)
            req(width==w and decl==t and base==0,"output_whole_port")
            req((label=="position" and coord[:2]==("builtin",0)) or (label=="varying" and coord[0]=="location"),"output_sink_identity")
            lanes={(coord[0],coord[1],coord[2]+k) for k in range(width)}
            req(not output_coords&lanes,"output_lane_collision")
            output_coords.update(lanes);output_ports.add((root,tuple(subpath)))
            output_ok+=w;output_store_count+=1
        except Rejected as e:rejected["output_"+str(e)]+=w
    fmas=Counter()
    for (i,n),(tag,_,_) in graph.nodes.items():
        if tag!="fma":continue
        d=layout.dec.get(i,[])
        fmas["lanes"]+=1
        fmas["no_contraction_lanes"]+=any(x[0]==42 for x in d)
        fmas["relaxed_precision_lanes"]+=any(x[0]==0 for x in d)
        fmas["fast_math_mode_lanes"]+=any(x[0]==40 for x in d)
        fmas["group_or_decorate_id_lanes"]+=int(i in layout.group_targets or i in layout.dec_id_targets)
    other_resources=sum(sc in (0,9,12,5349) for _,sc,_ in layout.variables.values())
    extra_ref=sum(len(layout.ref.get(k,[])) for k in ("textures","separate_images","separate_samplers","images","ssbos","push_constants","subpass_inputs","acceleration_structures"))
    all_descriptors=len(resources)==len(all_uniform_roots)==len(layout.ubos) and other_resources==extra_ref==0
    unmatched_stores=len(stores)-output_store_count
    need(read(path,1024*1024)==raw,"binding_original_unchanged")
    need(fmas["lanes"]==20,"binding_prior_fma")
    return dict(input_identities=5,uniform_identities=32,output_lanes=6,exact_input_lanes=input_ok,
                exact_uniform_byte_lanes=uniform_ok,exact_output_lanes=output_ok,uniform_layout_kinds=dict(kinds),
                declared_input_roots=len(declared_input_roots),admitted_input_roots=len(input_ports),
                admitted_input_components=len(port_coords),uniform_roots=len(all_uniform_roots),
                reflected_ubo_slots=len(layout.ubos),admitted_ubo_slots=len(resources),
                other_resource_roots=other_resources,other_reflected_resources=extra_ref,
                declared_output_roots=len(declared_output_roots),output_store_events=len(stores),
                exact_output_store_events=output_store_count,unmatched_output_store_events=unmatched_stores,
                unique_output_ports=len(output_ports),rejections=dict(rejected),
                all_descriptor_resources_accounted=all_descriptors,
                selected_abi_ready=(input_ok,uniform_ok,output_ok)==(5,32,6),
                replay_layout_ready=(input_ok,uniform_ok,output_ok)==(5,32,6) and len(input_ports)==len(declared_input_roots) and all_descriptors and unmatched_stores==0 and not rejected,
                fma_decorations=dict(fmas),original_binary_unchanged=True)

def calibrate(out):
    checks=[]
    with tempfile.TemporaryDirectory(prefix="gt-vertex-binding-") as d:
        tmp=Path(d)
        vi=selection.build_index(assembly(),tmp,"vertex")
        vl=Layout(vi.rows,reflect(tmp/"vertex.spv",0))
        _,entry,ids=next(x for x in vl.entries if x[0]==0)
        ips={vl.input_port(entry,r,ids)[0][3]:r for r in ids if vl.variables.get(r,(None,None,None))[1]==1}
        need(set(ips)=={2,5},"cal_input_locations")
        need(vl.input_port(entry,ips[2],ids)[1]==4 and vl.input_port(entry,ips[5],ids)==((entry,ips[5],"location",5,1),1),"cal_input_component")
        checks.append("location_component")
        root=next(r for r,(_,sc,_) in vl.variables.items() if sc==2)
        need(vl.uniform_lane(root,(0,7,3))==((0,3,140),"vec4_array",144) and vl.uniform_lane(root,(0,0,0))[0]==(0,3,16),"cal_ubo_offset_stride")
        checks.append("nonzero_array_offset_stride")
        op=[vl.output_port(r,(),ids)[:2] for r in ids if vl.variables.get(r,(None,None,None))[1]==3]
        need(set(op)=={(("builtin",0,0),4),(("location",0,0),2)},"cal_output_ports")
        checks.append("position_varying_ports")
        for mode in ("col","row"):
            src=switch.FIXTURE if mode=="col" else switch.FIXTURE.replace(" ColMajor"," RowMajor",1)
            q=selection.build_index(src,tmp,mode);l=Layout(q.rows,reflect(tmp/(mode+".spv"),5))
            want=440 if mode=="col" else 428
            need(l.uniform_lane(30,(1,3,2))[0]==(0,0,want),"cal_matrix_orientation")
            checks.append(mode+"_major_address")
        def rejects(label,fn):
            try:fn()
            except Rejected:checks.append(label);return
            raise ValueError("cal_negative_not_rejected")
        rejects("array_index_oob",lambda:vl.uniform_lane(root,(0,8,0)))
        rejects("lane_oob",lambda:vl.uniform_lane(root,(0,0,4)))
        bad=copy.deepcopy(vl);bad.ubos[(0,3)]["block_size"]=140
        rejects("ubo_range",lambda:bad.uniform_lane(root,(0,7,3)))
        bad=copy.deepcopy(vl);bad.dec[root].append((33,3))
        rejects("duplicate_binding",lambda:bad.uniform_lane(root,(0,0,0)))
        bad=copy.deepcopy(vl);bad.group_targets.add(ips[5])
        rejects("unsupported_decoration_group",lambda:bad.input_port(entry,ips[5],ids))
    need(len(checks)==10,"cal_controls")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(status="AUTHORED_VERTEX_BINDING_PLAN_PASS",controls=len(checks),validated_vulkan11_modules=3,checks=checks,original_read=False),sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_VERTEX_BINDING_PLAN_PASS",flush=True)

def observe(a):
    old=json.loads(read(NUMERIC,256*1024))
    fma=json.loads(read(FMA,256*1024))
    need(old["run"]==48949238182 and old["artifact_digest_locally_verified"] and old["conclusion"]=="success","binding_numeric_receipt")
    need(fma["run"]==48957238722 and fma["artifact_digest_locally_verified"] and fma["conclusion"]=="success","binding_fma_receipt")
    fm=fma["observed"]
    need(fm["transport_controls_pass"] and fm["explicit_split_control_pass"] and fm["arms"]["legacy_fma"]["categories"]["outside_models"]==192 and fm["cross_arm_bit_matches"]["decorated_fma__explicit_split"]==1008,"binding_fma_observation")
    cal=json.loads(read(a.private_call_join_calibration.parent/"vertex-binding-plan-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_VERTEX_BINDING_PLAN_PASS" and cal["controls"]==10 and cal["validated_vulkan11_modules"]==3 and not cal["original_read"],"binding_calibration")
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    observations=[]
    def replay(*args):
        result=numeric.replay(*args)
        need(not observations,"binding_capture_once")
        observations.append(capture_plan(*args,p))
        return result
    result=clone(numeric.observe,{"replay":replay})(a)
    need(len(observations)==1 and json.loads(read(a.output.parent/"numeric-output-replay.json",256*1024))==old["observed"] and read(p,1024*1024)==raw,"binding_exact_prior_replay")
    data=dict(status="OBSERVED_ORIGINAL_VERTEX_BINDING_PLAN",prior_numeric_run=48949238182,prior_fma_run=48957238722,
              exact_prior_numeric_replay=True,**observations[0],original_spirv_executed=False,original_shader_mutated=False,
              runtime_vertex_binding_verified=False,runtime_descriptor_binding_verified=False,
              final_output_verified=False,numeric_equivalence_verified=False,production=False,game=False,device=False,XAPK=False)
    (a.output.parent/"vertex-binding-plan.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_VERTEX_BINDING_PLAN_OBSERVED",flush=True)
    return result

if __name__=="__main__":
    if "--binding-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--binding-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()

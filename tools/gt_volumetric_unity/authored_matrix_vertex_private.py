"""Authored vertex matrix: exact same-block Private, Function and Output reload calibration."""
import argparse,contextlib,io,json,struct,tempfile,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,module_records
from tools.gt_volumetric_unity.compiled_reflection import reflect,paired
from tools.gt_volumetric_unity.authored_name_canary import name_table,blob_rows
from tools.gt_volumetric_unity.compiled_serialized_binding_join import serialized_members,decode
from tools.gt_volumetric_unity.authored_packed_shader_batch import admitted_editor,diagnostic
from tools.gt_volumetric_unity.authored_packed_binding_canary import instructions
from tools.gt_volumetric_unity.authored_matrix_layout_canary import names
from tools.gt_volumetric_unity.byte_provenance import STAGES
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants

ARMS=("column_major float4x4","row_major float4x4","column_major float4x4","row_major float4x4")
ELEMENTS={0:(1,2),4:(2,1)}

def fixture(i):
    s='Shader "Hidden/GTPackedBatch'+str(i)+'" {\nSubShader { Pass {\nZWrite Off Cull Off\nHLSLPROGRAM\n#pragma target 3.5\n#pragma vertex vert\n#pragma fragment frag\n#pragma only_renderers vulkan\n'
    for model in (0,4):
        b,m,bias=names(model)
        declaration=f"{ARMS[i]} {m}"
        s+=f"cbuffer {b} {{ {declaration}; float4 {bias}; }};\n"
    s+="struct V { float4 p : POSITION; float2 uv : TEXCOORD0; };\nstruct F { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };\n"
    def expr(model):
        _,m,b=names(model);i,j=ELEMENTS[model]
        return f"{m}[{i}][{j}]+{b}.x"
    body="o.p=v.p+float4(e,e*2.0,e*3.0,0.0); o.uv=v.uv;" if i<2 else "o.p=v.p; o.uv=float2(e,v.uv.y);"
    s+="F vert(V v) { F o; float e="+expr(0)+"; "+body+" return o; }\n"
    s+="float4 frag(F f) : SV_Target { float e="+expr(4)+"; return float4(e,f.uv.x,f.uv.y,1.0); }\nENDHLSL\n} }\n}\n"
    return s
FIXTURES=tuple(fixture(i) for i in range(4))

def snapshots(p):
    root=p/"batch-snapshots"
    need(root.is_dir() and not root.is_symlink() and {x.name for x in root.iterdir()}==set(STAGES),"snapshot_population")
    for stage in STAGES:
        d=root/stage
        need(d.is_dir() and not d.is_symlink(),"snapshot_directory")
        need({x.name for x in d.iterdir()}=={"complete"}|{f"{k}-{i}.bytes" for i in range(4) for k in ("input","asset")},"snapshot_members")
        need(read(d/"complete",32)==b"complete","snapshot_complete")
        for i,s in enumerate(FIXTURES):
            need(read(d/f"input-{i}.bytes",65536)==read(d/f"asset-{i}.bytes",65536)==s.encode(),"snapshot_drift")

def value_width(types,t):
    row=types.get(t)
    if row is None:return None
    op,a=row
    if op in (21,22):return 1
    if op==23 and len(a)==2 and a[1] in (2,3,4) and value_width(types,a[0])==1:return a[1]
    return None

def same_block_memory_edges(ins,types,ops,variables,ptr,imports=None,allowed=(3,6,7)):
    """Positive only: exact scalar/vector lane, prior same-block store, no intervening
    possibly aliasing write or opaque side effect. No CFG, calls, general alias or
    final-output semantics. Unsupported memory transfers are diagnostics."""
    # Instructions with no memory writes in the allowed typed instruction set.
    imports=imports or {}
    safe={1,8,41,42,43,44,45,46,59,61,65,66,77,79,80,81,82,83,
          127,129,131,133,136,142,143,144,145,146,148,169,245,317}
    def width(id_):
        return value_width(types,ops[id_][1]) if id_ in ops else None
    def path_lanes(root,path,expected):
        w=value_width(types,expected)
        if w is None or any(x is None for x in path):return None
        t=types.get(variables[root][0])
        if not t or t[0]!=32 or t[1][0]!=variables[root][1]:return None
        t=t[1][1]
        for index in path:
            a=types.get(t)
            if a is None:return None
            op,fields=a
            if op==30 and 0<=index<len(fields):t=fields[index]
            elif op in (23,24) and 0<=index<fields[1]:t=fields[0]
            else:return None
        if t!=expected or value_width(types,t)!=w:return None
        return tuple(path+(i,) for i in range(w)) if w>1 else (path,)
    def overlap(a,b):
        n=min(len(a),len(b))
        return a[:n]==b[:n]
    edges={};counts={};block_start=None
    def bump(k):counts[k]=counts.get(k,0)+1
    for i,(op,a) in enumerate(ins):
        if op==248:block_start=i
        elif op in (54,56,249,250,251,252,253,254,255):block_start=None
        if op!=61 or len(a)<3:continue
        t,id_,p=a[:3];x=ptr(p)
        if x is None:bump("unresolved_load_pointer");continue
        root,path=x;sc=variables[root][1];bump("load_storage_"+str(sc))
        if sc not in allowed:continue
        lp=path_lanes(root,path,t)
        if block_start is None or lp is None:
            bump("unadmitted_local_or_output_load");bump("unadmitted_storage_"+str(sc));continue
        for lane,target in enumerate(lp):
            admitted=False;reason="no_prior_same_block_store"
            for op2,a2 in reversed(ins[block_start+1:i]):
                if op2==62:
                    if len(a2)<2:reason="invalid_store";break
                    y=ptr(a2[0])
                    if y is None:reason="unresolved_store_pointer";break
                    if y[0]!=root:continue
                    if any(z is None for z in y[1]):reason="dynamic_alias";break
                    st=ops[a2[1]][1] if a2[1] in ops else None;sp=path_lanes(root,y[1],st)
                    if sp is None:
                        if overlap(target,y[1]):reason="unsupported_overlapping_store";break
                        continue
                    if target not in sp:continue
                    edges[(id_,lane)]=(a2[1],sp.index(target));bump("admitted_storage_"+str(sc));admitted=True;break
                elif op2==12 and len(a2)>=4 and imports.get(a2[2])=="GLSL.std.450" and a2[3]==50:
                    continue
                elif op2 not in safe:
                    reason="opaque_barrier_"+str(op2);break
            if not admitted:bump(reason);bump("unadmitted_storage_"+str(sc));bump("storage_"+str(sc)+"_"+reason)
    return edges,counts

def component_trace(types,ops,constants,imports,seeds,targets,memory_edges=None,load_classes=None):
    """Typed scalar/vector lanes and optional conservative same-block memory edges."""
    memory_edges=memory_edges or {};load_classes=load_classes or {};terminal_loads={};followed_loads={}
    def lanes(t):
        row=types.get(t)
        if row is None:return None
        op,a=row
        if op in (21,22):return 1
        if op==23 and len(a)==2 and a[1] in (2,3,4) and lanes(a[0])==1:return a[1]
        return None
    def width(id_):
        return lanes(ops[id_][1]) if id_ in ops else None
    def next_lanes(id_,lane):
        row=ops.get(id_)
        if row is None:return None
        op,t,a=row
        w=width(id_)
        if op==61:return (memory_edges[(id_,lane)],) if (id_,lane) in memory_edges else ()
        if op in (1,41,42,43,44,45,46):return ()
        if op in (83,127) and len(a)==1 and width(a[0])==w:return ((a[0],lane),)
        if op in (129,131,133,136) and len(a)==2 and all(width(x)==w for x in a):
            return tuple((x,lane) for x in a)
        if op==148 and len(a)==2 and w==1 and width(a[0])==width(a[1]) and width(a[0]) in (2,3,4):
            return tuple((x,l) for x in a for l in range(width(x)))
        if op==142 and len(a)==2 and width(a[0])==w and width(a[1])==1:
            return ((a[0],lane),(a[1],0))
        if op==12 and len(a)==5 and imports.get(a[0])=="GLSL.std.450" and a[1]==50 and all(width(x)==w for x in a[2:]):
            return tuple((x,lane) for x in a[2:])
        if op==80 and a and all(width(x) is not None for x in a):
            ws=[width(x) for x in a]
            if sum(ws)!=w:return None
            for x,k in zip(a,ws,strict=True):
                if lane<k:return ((x,lane),)
                lane-=k
            return None
        if op==79 and len(a)>=3:
            x,y,*selectors=a;wx,wy=width(x),width(y)
            if wx is None or wy is None or len(selectors)!=w:return None
            k=selectors[lane]
            if k==0xffffffff:return ()
            if k<wx:return ((x,k),)
            if k<wx+wy:return ((y,k-wx),)
            return None
        if op==81 and len(a)==2 and w==1 and width(a[0]) is not None and 0<=a[1]<width(a[0]):
            return ((a[0],a[1]),)
        if op==77 and len(a)==2 and w==1 and a[1] in constants and width(a[0]) is not None:
            i=constants[a[1]]
            if 0<=i<width(a[0]):return ((a[0],i),)
        if op==82 and len(a)==3 and width(a[0])==1 and width(a[1])==w and 0<=a[2]<w:
            return ((a[0],0),) if lane==a[2] else ((a[1],lane),)
        return None
    reached={x:set() for x in targets};frontier={};used={};sink_rows=[]
    for seed in seeds:
        label,id_=seed[:2];base_lane=seed[2] if len(seed)==3 else 0
        w=width(id_)
        if w is None:
            sink_rows.append(dict(sink=label,lanes=0,unadmitted=True))
            continue
        sink_rows.append(dict(sink=label,lanes=w,base_lane=base_lane,unadmitted=False))
        for out_lane in range(w):
            todo=[(id_,out_lane)];seen=set()
            while todo:
                x,l=todo.pop()
                if (x,l) in seen:continue
                seen.add((x,l));need(len(seen)<=100000,"component_graph_bound")
                wx=width(x)
                if wx is None or not 0<=l<wx:
                    frontier["unknown_or_invalid_lane"]=frontier.get("unknown_or_invalid_lane",0)+1;continue
                if x in targets:
                    reached[x].add((label,base_lane+out_lane));continue
                row=ops.get(x);op=row[0] if row else None
                children=next_lanes(x,l)
                if children is None:
                    key=str(op) if op is not None else "unknown"
                    frontier[key]=frontier.get(key,0)+1;continue
                if op==61:
                    dest=followed_loads if children else terminal_loads
                    k=label+":storage:"+str(load_classes.get(x,"unknown"));dest[k]=dest.get(k,0)+1
                if children:used[str(op)]=used.get(str(op),0)+1
                todo.extend(children)
    return reached,dict(sinks=sink_rows,frontier_opcodes=frontier,traversed_opcodes=used,terminal_loads=terminal_loads,followed_loads=followed_loads)

def trace(raw,reflection):
    """Only direct Uniform roots, integer constant access chains and explicit extraction.
    Unsupported pointers/indices are counted, never guessed; output reachability is a
    positive-only certificate through a small allowlist of typed SSA operations."""
    types={};const_raw={};variables={};decor={};offsets={};strides={};chains={};copies={};loads={};extracts={};defs={};stores=[];result_types={};ops={};imports={};sink_decor={};member_sink_decor={}
    value_ops={1,12,41,42,43,44,45,46,61,77,79,80,81,82,83,127,129,131,133,136,142,143,144,145,146,148,169,245,57}
    for op,a in instructions(raw):
        if op in value_ops and len(a)>=2:ops[a[1]]=(op,a[0],tuple(a[2:]))
        if op==11 and len(a)>=2:
            b=struct.pack("<"+"I"*len(a[1:]),*a[1:]);need(b"\0" in b,"ext_import");imports[a[0]]=b.split(b"\0",1)[0].decode("ascii",errors="replace")
        elif op==71 and len(a)==3 and a[1] in (11,30):sink_decor.setdefault(a[0],{})[a[1]]=a[2]
        elif op==72 and len(a)==4 and a[2] in (11,30):member_sink_decor.setdefault((a[0],a[1]),{})[a[2]]=a[3]
    for op,a in instructions(raw):
        if op in (21,22,23,24,28,29,30,32):
            types[a[0]]=(op,tuple(a[1:]))
        elif op==43:
            if len(a)==3:const_raw[a[1]]=(a[0],a[2])
        elif op==46:
            if len(a)==2:const_raw[a[1]]=(a[0],0)
        elif op==59:
            variables[a[1]]=(a[0],a[2]);result_types[a[1]]=a[0]
        elif op==71 and len(a)==3:
            if a[1] in (33,34):
                d=decor.setdefault(a[0],{});need(a[1] not in d,"duplicate_descriptor");d[a[1]]=a[2]
            elif a[1]==6:
                need(a[0] not in strides,"duplicate_stride");strides[a[0]]=a[2]
        elif op==72 and len(a)==4 and a[2]==35:
            key=(a[0],a[1]);need(key not in offsets,"duplicate_offset");offsets[key]=a[3]
        elif op in (65,66):
            chains[a[1]]=(a[2],tuple(a[3:]));result_types[a[1]]=a[0]
        elif op in (67,70,245,169,57):
            if len(a)>=2:result_types[a[1]]=a[0]
        elif op==83 and len(a)==3:
            copies[a[1]]=a[2];result_types[a[1]]=a[0];defs[a[1]]=(a[2],)
        elif op==61 and len(a)>=3:
            loads[a[1]]=(a[0],a[2]);result_types[a[1]]=a[0]
        elif op==81 and len(a)>=4:
            extracts[a[1]]=(a[2],tuple(a[3:]),False,a[0]);defs[a[1]]=(a[2],)
        elif op==77 and len(a)==4:
            extracts[a[1]]=(a[2],(a[3],),True,a[0]);defs[a[1]]=(a[2],)
        elif op==80 and len(a)>=3:defs[a[1]]=tuple(a[2:])
        elif op==79 and len(a)>=4:defs[a[1]]=tuple(a[2:4])
        elif op in (127,129,131,133,136,142,143,144,145,146,148) and len(a)>=3:
            defs[a[1]]=tuple(a[2:])
        elif op==62 and len(a)>=2:stores.append((a[0],a[1]))
    def integer(id_):
        row=const_raw.get(id_)
        if row is None:return None
        t=types.get(row[0]);return row[1] if t in ((21,(32,0)),(21,(32,1))) and row[1]<2**31 else None
    def ptr(id_,seen=()):
        if id_ in seen or len(seen)>=32:return None
        if id_ in variables:return (id_,())
        if id_ in copies:return ptr(copies[id_],seen+(id_,))
        if id_ in chains:
            root=ptr(chains[id_][0],seen+(id_,))
            indices=tuple(integer(x) for x in chains[id_][1])
            return (root[0],root[1]+indices) if root else None
        return None
    def uniform_pointer(id_):
        t=types.get(result_types.get(id_))
        return t is not None and t[0]==32 and t[1][0]==2
    ubos=reflection.get("ubos",[]);need(len(ubos)==1,"ubo_population")
    u=ubos[0];coord=(u["set"],u["binding"])
    roots=[id_ for id_,(_,storage) in variables.items() if storage==2 and decor.get(id_)=={33:coord[1],34:coord[0]}]
    need(len(roots)==1,"raw_ubo_root")
    root=roots[0];pt=types[variables[root][0]]
    need(pt[0]==32 and pt[1][0]==2,"ubo_pointer")
    st=pt[1][1];struct_type=types[st];need(struct_type[0]==30,"ubo_struct")
    members=struct_type[1];ref_members=reflection["types"][u["type"]]["members"]
    need(len(members)==len(ref_members) and 0<len(members)<=64,"raw_member_population")
    by_offset={m["offset"]:m for m in ref_members}
    need(len(by_offset)==len(ref_members),"reflection_offset_collision")
    need({offsets.get((st,i)) for i in range(len(members))}==set(by_offset),"raw_reflected_offsets")
    storage_rows=[]
    for i,t in enumerate(members):
        m=by_offset[offsets[st,i]];rt=types[t]
        raw_vec4_array=False
        if rt[0]==28 and len(rt[1])==2:
            v=types[rt[1][0]]
            raw_vec4_array=v[0]==23 and v[1][1]==4 and types[v[1][0]]==(22,(32,)) and integer(rt[1][1])==4 and strides.get(t)==16
        reflected_vec4_array=m.get("type")=="vec4" and m.get("array")==[4] and m.get("array_stride")==16
        need(raw_vec4_array==reflected_vec4_array,"raw_reflected_array")
        storage_rows.append(dict(member=i,offset=m["offset"],type=m["type"],array=m.get("array"),array_stride=m.get("array_stride"),vec4_array4=raw_vec4_array))
    def type_at(path):
        t=st
        for index in path:
            if index is None:return None
            op,a=types.get(t,(0,()))
            if op==30 and index<len(a):t=a[index]
            elif op==28 and integer(a[1]) is not None and index<integer(a[1]):t=a[0]
            elif op in (23,24) and index<a[1]:t=a[0]
            else:return None
        return t
    uniform_loads={};unknown=0;other_uniform=0
    for id_,(t,p) in loads.items():
        x=ptr(p)
        if x is None:
            if uniform_pointer(p):unknown+=1
            continue
        if x[0]!=root:
            if variables[x[0]][1]==2:other_uniform+=1
            continue
        if type_at(x[1])!=t:unknown+=1;continue
        uniform_loads[id_]=x[1]
    def origin(id_,seen=()):
        if id_ in seen or len(seen)>=32:return None
        if id_ in uniform_loads:return uniform_loads[id_]
        if id_ in copies:return origin(copies[id_],seen+(id_,))
        if id_ in extracts:
            base,idx,dyn,t=extracts[id_];p=origin(base,seen+(id_,))
            ix=tuple(integer(x) for x in idx) if dyn else idx
            if p is not None and type_at(p+ix)==t:return p+ix
        return None
    # Positive-only SSA use certificate from output stores; unrecognized instructions
    # terminate traversal and cannot establish reachability or prove non-use.
    frontier=[]
    for p,id_ in stores:
        x=ptr(p)
        if x is not None and variables[x[0]][1]==3:frontier.append(id_)
    seen=set()
    while frontier:
        id_=frontier.pop()
        if id_ in seen:continue
        seen.add(id_);need(len(seen)<=100000,"output_graph_bound")
        frontier.extend(defs.get(id_,()))
    ins=list(instructions(raw))
    memory_edges,memory_diagnostics=same_block_memory_edges(ins,types,ops,variables,ptr,imports)
    old_edges,old_diagnostics=same_block_memory_edges(ins,types,ops,variables,ptr,imports,allowed=(3,7))
    load_classes={}
    for id_,(_,p) in loads.items():
        x=ptr(p)
        if x is not None:load_classes[id_]=variables[x[0]][1]
    need(all(memory_edges.get(k)==v for k,v in old_edges.items()),"prior_edge_drift")
    seeds=[]
    for p,id_ in stores:
        x=ptr(p)
        if x is None or variables[x[0]][1]!=3:continue
        d=sink_decor.get(x[0],{});subpath=x[1]
        ptype=types[variables[x[0]][0]][1][1]
        if subpath and subpath[0] is not None and (ptype,subpath[0]) in member_sink_decor:
            d=member_sink_decor[(ptype,subpath[0])];subpath=subpath[1:]
        label="position" if d.get(11)==0 else "location:"+str(d[30]) if 30 in d else "other_output"
        if len(subpath)>1 or any(z is None for z in subpath):continue
        seeds.append((label,id_,subpath[0] if subpath else 0))
    scalar_origins={}
    for id_ in set(uniform_loads)|set(extracts):
        path=origin(id_)
        if path is not None and types[type_at(path)]==(22,(32,)):scalar_origins[id_]=path
    constants={id_:integer(id_) for id_ in const_raw if integer(id_) is not None}
    previous,old_component=component_trace(types,ops,constants,imports,seeds,scalar_origins)
    prior_memory,prior_memory_component=component_trace(types,ops,constants,imports,seeds,scalar_origins,old_edges,load_classes)
    reached,component=component_trace(types,ops,constants,imports,seeds,scalar_origins,memory_edges,load_classes)
    component["prior_memory_terminal_loads"]=prior_memory_component["terminal_loads"]
    component["prior_memory_followed_loads"]=prior_memory_component["followed_loads"]
    component["new_private_edge_count"]=len(memory_edges)-len(old_edges)
    component["memory_diagnostics"]=memory_diagnostics
    component["memory_edge_count"]=len(memory_edges)
    leaves=[]
    for id_,path in scalar_origins.items():
        leaves.append(dict(path=list(path),legacy_output_reachable=id_ in seen,output_reachable=bool(reached[id_]),
                           prior_component_output_lanes=[list(x) for x in sorted(previous[id_])],
                           prior_memory_output_lanes=[list(x) for x in sorted(prior_memory[id_])],
                           output_lanes=[list(x) for x in sorted(reached[id_])],kind="load" if id_ in uniform_loads else "extract"))
    leaves.sort(key=lambda r:(r["path"],r["kind"],r["output_reachable"]))
    return dict(coordinate=list(coord),block_size=u["block_size"],storage=storage_rows,
        uniform_load_paths=sorted([list(p) for p in uniform_loads.values()]),scalar_leaves=leaves,
        unknown_uniform_loads=unknown,other_uniform_loads=other_uniform,component_trace=component)

def classify_paths(paths,expected):
    rows={tuple(p) for p in paths}
    if not rows:return "none"
    if len(rows)!=1:return "multiple"
    if rows=={tuple(expected)}:return "direct"
    if rows=={tuple(reversed(expected))}:return "transposed"
    return "other"

def stage_row(raw,q,serial,model,arm):
    r=trace(raw,q);block,m,bias=names(model);sr=serial.get(m,[])
    r.update(model=model,arm=arm,authored_index=list(ELEMENTS[model]),serialized_name_population=len(sr),serialized=None,serialized_coordinate_equal=False)
    candidates=[x for x in r["storage"] if x["vec4_array4"]]
    if len(sr)==1:
        s=sr[0];r["serialized"]={k:s[k] for k in ("block","offset","type","dim","matrix","array_size","block_size","words")}
        d=decode(s["words"][0],model,"ubo") if len(s["words"])==1 else None
        r["serialized_coordinate_equal"]=bool(s["block"]==block and s["block_size"]==r["block_size"] and d and list(d[0])==r["coordinate"] and d[1])
        candidates=[x for x in candidates if x["offset"]==s["offset"]]
    r["storage_candidate_count"]=len(candidates)
    r["storage_member"]=candidates[0]["member"] if len(candidates)==1 else None
    idx=r["storage_member"];leaves=[x for x in r["scalar_leaves"] if idx is not None and x["path"][:1]==[idx]]
    exact=[x for x in leaves if len(x["path"])==3]
    r["element_paths"]=sorted({tuple(x["path"][1:]) for x in exact})
    r["output_element_paths"]=sorted({tuple(x["path"][1:]) for x in exact if x["output_reachable"]})
    r["relation"]=classify_paths(r["element_paths"],ELEMENTS[model])
    r["output_relation"]=classify_paths(r["output_element_paths"],ELEMENTS[model])
    r["legacy_output_element_paths"]=sorted({tuple(x["path"][1:]) for x in exact if x["legacy_output_reachable"]})
    r["element_output_lanes"]=sorted({tuple(y) for x in exact for y in x["output_lanes"]})
    r["named_storage_candidate"]=bool(len(sr)==1 and r["serialized_coordinate_equal"] and len(candidates)==1 and sr[0]["type"]==0)
    r["bounded_positive_access"]=bool(r["named_storage_candidate"] and r["relation"] in ("direct","transposed") and r["output_relation"]==r["relation"] and not r["unknown_uniform_loads"] and not r["other_uniform_loads"])
    return r

def observe(a):
    import UnityPy
    p=a.private
    need(read(p/"editor-output-private",256).decode().strip()==a.run,"run_guard")
    need(read(p/"editor-exit-code",32).decode().strip()=="0","editor_exit")
    admitted_editor(json.loads(read(p/"batch-result.json",16384)),a.run)
    for i,s in enumerate(FIXTURES):need(read(p/f"input-{i}.shader",65536)==s.encode(),"source")
    snapshots(p)
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(p/"bundle/gtprobe")).objects if o.type.name=="Shader"]
    by={}
    for t in trees:
        n=t["m_ParsedForm"]["m_Name"]
        if n.startswith("Hidden/GTPackedBatch"):
            need(n not in by,"duplicate_shader");by[n]=t
    need(set(by)=={f"Hidden/GTPackedBatch{i}" for i in range(4)},"target_population")
    out=[];validated=set()
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        for i,arm in enumerate(ARMS):
            t=by[f"Hidden/GTPackedBatch{i}"];subs=t["m_ParsedForm"]["m_SubShaders"]
            need(list(t["platforms"])==[18] and len(subs)==1 and len(subs[0]["m_Passes"])==1,"topology")
            tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform")
            entries=records(tables[0][1]);pas=subs[0]["m_Passes"][0];nt=name_table(pas["m_NameIndices"])
            v=stage_variants(pas["progVertex"]);f=stage_variants(pas["progFragment"]);cache={};refs=[];stages=[]
            for model,rs,prog in ((0,v,pas["progVertex"]),(4,f or v,pas["progFragment"] if f else pas["progVertex"])):
                need(len(rs)==3,"route_population")
                unique={};join=None;routes=[]
                for bucket,j,meta in rs:
                    need(not any(meta.get(k) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")),"keywords")
                    idx=meta["m_BlobIndex"];need(type(idx) is int and 0<=idx<len(entries),"blob_index")
                    if idx not in cache:cache[idx]=module_records(entries[idx][1],a.decoder)
                    found=[m for models,m in cache[idx] if model in models];need(len(found)==1,"stage_module")
                    raw=found[0]
                    if raw not in unique:
                        target=Path(tmp)/f"{i}-{model}-{len(unique)}.spv";target.write_bytes(raw)
                        unique[raw]=reflect(target,model);validated.add(raw)
                    row=stage_row(raw,unique[raw],serialized_members(prog,nt),model,arm)
                    if join is None:join=row
                    else:need(join==row,"route_drift")
                    b=blob_rows(entries,prog,bucket,j);need(b is not None,"parameter_blob")
                    routes.append(dict(bucket=bucket,index=j,blob_counts=[sum(map(len,x.values())) for x in b]))
                need(len(unique)==1 and join is not None,"unique_stage")
                refs.append(next(iter(unique.values())))
                stages.append(dict(scope="combined_vertex_table" if model==4 and not f else "stage",routes=routes,**join))
            pair=paired(*refs);need(pair["matched"] and pair["fragment_inputs"]>0,"paired_interface")
            out.append(dict(ordinal=i,stages=stages,paired_interface=pair))
    rows=[r for p in out for r in p["stages"]];need(len(rows)==8,"row_population")
    return dict(status="OBSERVED_AUTHORED_MATRIX_VERTEX_PRIVATE",run=a.run,source_free=True,accepted_shaders=4,
        source_snapshots_exact=24,stage_routes=24,validated_unique_modules=len(validated),pass_rows=out,
        vertex_named_positive=sum(r["model"]==0 and r["bounded_positive_access"] for r in rows),
        fragment_named_positive=sum(r["model"]==4 and r["bounded_positive_access"] for r in rows),
        position_named_positive=sum(r["model"]==0 and r["bounded_positive_access"] and any(l[0]=="position" for l in r["element_output_lanes"]) for r in rows),
        memory_edge_count=sum(r["component_trace"]["memory_edge_count"] for r in rows),
        private_edge_count=sum(r["component_trace"]["new_private_edge_count"] for r in rows),
        named_storage_candidates=sum(r["named_storage_candidate"] for r in rows),
        bounded_positive_accesses=sum(r["bounded_positive_access"] for r in rows),
        direct=sum(r["bounded_positive_access"] and r["relation"]=="direct" for r in rows),
        transposed=sum(r["bounded_positive_access"] and r["relation"]=="transposed" for r in rows),
        original_binding_verified=False,runtime_parameter_semantics_verified=False,general_matrix_decoder_proven=False,
        production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self,kind="scalar",transposed=False,dynamic=False,dead=False,duplicate=False):
        def op(n,*a):return [(len(a)+1)<<16|n,*a]
        # Deliberately minimal instruction fixture, not a valid executable module.
        w=[0x07230203,0x00010000,0,100,0]
        for n,a in ((21,(1,32,0)),(22,(2,32)),(23,(3,2,4)),(43,(1,4,4)),(28,(5,3,4)),(30,(6,5,3)),(32,(7,2,6)),(32,(8,2,2)),(32,(9,3,2)),(32,(10,2,3)),(32,(11,2,5)),(43,(1,12,0)),(43,(1,13,1)),(43,(1,14,2)),(71,(5,6,16)),(71,(20,34,1)),(71,(20,33,1)),(72,(6,0,35,0)),(72,(6,1,35,64)),(59,(7,20,2)),(59,(9,21,3))):w+=op(n,*a)
        i,j=(14,13) if transposed else (13,14)
        if kind=="scalar":
            w+=op(65,8,30,20,12,99 if dynamic else i,j)+op(61,2,31,30)
        elif kind=="vector":
            w+=op(65,10,30,20,12,i)+op(61,3,32,30)+op(81,2,31,32,1 if transposed else 2)
        else:
            w+=op(65,11,30,20,12)+op(61,5,32,30)+op(81,2,31,32,2 if transposed else 1,1 if transposed else 2)
        if duplicate:w+=op(65,8,40,20,12,14,14)+op(61,2,41,40)
        if not dead:w+=op(129,2,50,31,31)+op(62,21,50)
        q=dict(ubos=[dict(set=1,binding=1,block_size=80,type="_1")],types={"_1":{"members":[dict(name="a",offset=0,type="vec4",array=[4],array_stride=16),dict(name="b",offset=64,type="vec4")]}})
        b,m,_=names(0);s={m:[dict(block=b,offset=0,type=0,dim=4,matrix=True,array_size=0,block_size=80,words=[0x04010001])]}
        return struct.pack("<"+"I"*len(w),*w),q,s
    def row(self,**kw):
        w,q,s=self.fixture(**kw);return stage_row(w,q,s,0,ARMS[0])
    def test_direct(self):
        r=self.row();self.assertTrue(r["bounded_positive_access"]);self.assertEqual(r["relation"],"direct")
    def test_transposed(self):
        r=self.row(transposed=True);self.assertTrue(r["bounded_positive_access"]);self.assertEqual(r["relation"],"transposed")
    def test_vector_extract(self):self.assertTrue(self.row(kind="vector")["bounded_positive_access"])
    def test_array_extract(self):self.assertTrue(self.row(kind="array")["bounded_positive_access"])
    def test_dynamic(self):
        r=self.row(dynamic=True);self.assertEqual(r["unknown_uniform_loads"],1);self.assertFalse(r["bounded_positive_access"])
    def test_dead(self):
        r=self.row(dead=True);self.assertEqual(r["relation"],"direct");self.assertEqual(r["output_relation"],"none");self.assertFalse(r["bounded_positive_access"])
    def test_multiple(self):
        r=self.row(duplicate=True);self.assertEqual(r["relation"],"multiple");self.assertFalse(r["bounded_positive_access"])
    def test_missing_serial(self):
        w,q,s=self.fixture();r=stage_row(w,q,{},0,ARMS[0]);self.assertEqual(r["storage_candidate_count"],1);self.assertFalse(r["bounded_positive_access"])
    def test_wrong_word(self):
        w,q,s=self.fixture();s[names(0)[1]][0]["words"]=[0x08010001];self.assertFalse(stage_row(w,q,s,0,ARMS[0])["bounded_positive_access"])
    def test_wrong_offset(self):
        w,q,s=self.fixture();s[names(0)[1]][0]["offset"]=64;self.assertEqual(stage_row(w,q,s,0,ARMS[0])["storage_candidate_count"],0)
    def test_wrong_reflection(self):
        w,q,s=self.fixture();q["types"]["_1"]["members"][0]["array_stride"]=32
        with self.assertRaises(ValueError):trace(w,q)
    def test_array_control(self):
        w,q,s=self.fixture();s[names(0)[1]][0].update(matrix=False,array_size=4)
        r=stage_row(w,q,s,0,ARMS[2]);self.assertFalse(r["serialized"]["matrix"]);self.assertTrue(r["bounded_positive_access"])
    def test_fixtures(self):
        self.assertEqual(len(set(FIXTURES)),4)
        self.assertIn("o.uv=float2(e,v.uv.y)",FIXTURES[2]);self.assertIn("o.p=v.p+float4(e,e*2.0,e*3.0,0.0)",FIXTURES[0])
        self.assertIn("_GTMatrixVValue[1][2]",FIXTURES[0])
        self.assertIn("_GTMatrixFValue[2][1]",FIXTURES[1])

    def component_fixture(self,op,a,imports=None):
        types={1:(22,(32,)),2:(23,(1,4))}
        ops={10:(61,1,(99,)),11:(61,1,(98,)),12:(61,2,(97,)),13:(43,1,(0,)),20:(op,2,a)}
        return component_trace(types,ops,{},imports or {},[("position",20)],{10,11})
    def test_construct_component(self):
        r,d=self.component_fixture(80,(10,11,13,13))
        self.assertEqual(r[10],{("position",0)});self.assertEqual(r[11],{("position",1)})
    def test_insert_component(self):
        r,d=self.component_fixture(82,(10,12,2))
        self.assertEqual(r[10],{("position",2)});self.assertFalse(r[11])
    def test_shuffle_projection(self):
        types={1:(22,(32,)),2:(23,(1,4)),3:(23,(1,2))}
        ops={10:(61,1,(99,)),11:(61,1,(98,)),12:(43,1,(0,)),20:(80,2,(10,11,12,12)),21:(79,3,(20,20,1,3))}
        r,d=component_trace(types,ops,{}, {},[("location:0",21)],{10,11})
        self.assertFalse(r[10]);self.assertEqual(r[11],{("location:0",0)})
    def test_fma_import(self):
        types={1:(22,(32,))}
        ops={10:(61,1,(99,)),11:(43,1,(0,)),20:(12,1,(4,50,10,11,11))}
        r,d=component_trace(types,ops,{}, {4:"GLSL.std.450"},[("position",20)],{10})
        self.assertEqual(r[10],{("position",0)})
        r,d=component_trace(types,ops,{}, {4:"unknown"},[("position",20)],{10})
        self.assertFalse(r[10]);self.assertEqual(d["frontier_opcodes"],{"12":1})
    def test_unknown_opcode_stops(self):
        r,d=self.component_fixture(999,(10,11))
        self.assertFalse(r[10]);self.assertFalse(r[11]);self.assertEqual(d["frontier_opcodes"],{"999":4})
    def test_whole_vector_overwrite(self):
        types={1:(22,(32,)),2:(23,(1,4))}
        ops={10:(61,1,(99,)),11:(43,1,(0,)),20:(80,2,(10,11,11,11)),21:(82,2,(11,20,0))}
        r,d=component_trace(types,ops,{}, {},[("position",21)],{10})
        self.assertFalse(r[10])

    def mem_fixture(self,sc=7,extra=(),load_path=(2,),load_type=1):
        types={1:(22,(32,)),2:(23,(1,4)),3:(32,(sc,2))}
        ops={10:(61,1,(99,)),11:(43,1,(0,)),20:(80,2,(10,11,11,10)),21:(61,load_type,(51,)),22:(61,1,(51,))}
        variables={50:(3,sc),60:(3,sc)}
        paths={50:(50,()),51:(50,load_path),52:(50,(2,)),53:(50,(None,)),60:(60,())}
        ins=[(248,[9]),(62,[50,20]),*extra,(61,[load_type,21,51])]
        return same_block_memory_edges(ins,types,ops,variables,paths.get)
    def test_memory_vector_to_scalar(self):
        e,d=self.mem_fixture();self.assertEqual(e,{(21,0):(20,2)})
        self.assertEqual(d["admitted_storage_7"],1)
    def test_memory_output_reload(self):
        e,d=self.mem_fixture(sc=3);self.assertEqual(e,{(21,0):(20,2)})
        self.assertEqual(d["admitted_storage_3"],1)
    def test_memory_overwrite(self):
        e,d=self.mem_fixture(extra=[(62,[52,11])]);self.assertEqual(e,{(21,0):(11,0)})
    def test_memory_unrelated(self):
        e,d=self.mem_fixture(extra=[(62,[60,20])]);self.assertEqual(e,{(21,0):(20,2)})
    def test_memory_dynamic_alias(self):
        e,d=self.mem_fixture(extra=[(62,[53,11])]);self.assertFalse(e);self.assertEqual(d["dynamic_alias"],1)
    def test_memory_call_barrier(self):
        e,d=self.mem_fixture(extra=[(57,[1,70,71])]);self.assertFalse(e);self.assertEqual(d["opaque_barrier_57"],1)
    def test_memory_unknown_extension_barrier(self):
        e,d=self.mem_fixture(extra=[(12,[1,70,71,50,10,10,10])]);self.assertFalse(e);self.assertEqual(d["opaque_barrier_12"],1)
    def test_memory_block_boundary(self):
        e,d=self.mem_fixture(extra=[(249,[90]),(248,[90])]);self.assertFalse(e);self.assertEqual(d["no_prior_same_block_store"],1)
    def test_memory_vector_lanes(self):
        e,d=self.mem_fixture(load_path=(),load_type=2,extra=[(62,[52,11])])
        self.assertEqual(e,{(21,0):(20,0),(21,1):(20,1),(21,2):(11,0),(21,3):(20,3)})
    def test_memory_component_dependency(self):
        types={1:(22,(32,)),2:(23,(1,4))}
        ops={10:(61,1,(99,)),11:(43,1,(0,)),20:(80,2,(11,11,10,11)),21:(61,1,(51,))}
        r,d=component_trace(types,ops,{}, {},[("position",21,2)],{10},{(21,0):(20,2)})
        self.assertEqual(r[10],{("position",2)})
        r,d=component_trace(types,ops,{}, {},[("position",21,2)],{10})
        self.assertFalse(r[10])

    def test_private_same_block(self):
        e,d=self.mem_fixture(sc=6);self.assertEqual(e,{(21,0):(20,2)})
        self.assertEqual(d["admitted_storage_6"],1)
    def test_private_overwrite(self):
        e,d=self.mem_fixture(sc=6,extra=[(62,[52,11])]);self.assertEqual(e,{(21,0):(11,0)})
    def test_private_call_barrier(self):
        e,d=self.mem_fixture(sc=6,extra=[(57,[1,70,71])]);self.assertFalse(e)
        self.assertEqual(d["storage_6_opaque_barrier_57"],1)
    def test_private_dynamic_alias(self):
        e,d=self.mem_fixture(sc=6,extra=[(62,[53,11])]);self.assertFalse(e)
        self.assertEqual(d["storage_6_dynamic_alias"],1)
    def test_private_cross_block_rejected(self):
        e,d=self.mem_fixture(sc=6,extra=[(249,[90]),(248,[90])]);self.assertFalse(e)
        self.assertEqual(d["storage_6_no_prior_same_block_store"],1)
    def test_private_wrong_load_type(self):
        e,d=self.mem_fixture(sc=6,load_path=(2,),load_type=2);self.assertFalse(e)
        self.assertEqual(d["unadmitted_storage_6"],1)
    def test_private_unknown_store_barrier(self):
        e,d=self.mem_fixture(sc=6,extra=[(62,[77,11])]);self.assertFalse(e)
        self.assertEqual(d["storage_6_unresolved_store_pointer"],1)
    def test_terminal_load_class(self):
        types={1:(22,(32,))}
        ops={10:(61,1,(99,)),11:(61,1,(98,))}
        r,d=component_trace(types,ops,{}, {},[("position",11)],{10},{},{11:6})
        self.assertFalse(r[10]);self.assertEqual(d["terminal_loads"],{"position:storage:6":1})
        r,d=component_trace(types,ops,{}, {},[("position",11)],{10},{(11,0):(10,0)},{11:6})
        self.assertEqual(r[10],{("position",0)});self.assertEqual(d["followed_loads"],{"position:storage:6":1})

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true");ap.add_argument("--emit-shaders",type=Path)
    for k in ("private","project","decoder","output"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run");a=ap.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_MATRIX_VERTEX_PRIVATE_CONTROLS_PASS="+str(r.testsRun));return
    if a.emit_shaders:
        for i,s in enumerate(FIXTURES):
            with (a.emit_shaders/f"input-{i}.shader").open("x") as f:f.write(s)
        return
    d=diagnostic(a.private,a.run);print("GT_MATRIX_VERTEX_PRIVATE_EDITOR "+json.dumps(d,sort_keys=True))
    try:q=observe(a)
    except Exception as e:q=dict(status="INCONCLUSIVE_AUTHORED_MATRIX_VERTEX_PRIVATE",category=type(e).__name__,reason=str(e)[:120],editor=d,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_MATRIX_VERTEX_PRIVATE "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

"""Original ordinal12 anonymous named square-matrix lane to output store-event audit."""
import argparse,contextlib,io,json,struct,tempfile,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records
from tools.gt_volumetric_unity.hybrid_preupgraded_bundle import observe as observe_hybrid
from tools.gt_volumetric_unity.compiled_reflection import reflect,members,resources,interface_join,paired,FAMILIES
from tools.gt_volumetric_unity.authored_name_canary import name_table,common_rows,blob_rows
from tools.gt_volumetric_unity.authored_packed_binding_canary import instructions
from tools.gt_volumetric_unity.compiled_serialized_binding_join import decode,serialized_members,member_join_bounded,resource_join_bounded,maybe_graph
from tools.gt_volumetric_unity.compiled_matrix_storage_reconciled import matrix_join,observed_domain
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges,value_width
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants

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
                if (x,l) in targets:
                    reached[(x,l)].add((label,base_lane+out_lane));continue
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


def trace_side(raw,reflection,targets):
    # targets: private (descriptor,offset,layout) tuples, independently matched beforehand.
    # Returned rows contain counts and output categories only, no original identities or offsets.
    ins=list(instructions(raw));need(len(ins)<=500000,"instruction_bound")
    types={};const_raw={};variables={};decor={};offsets={};strides={};matrix_strides={};chains={};copies={};loads={};extracts={};ops={};imports={};sink_decor={};member_sink_decor={};stores=[]
    value_ops={1,12,41,42,43,44,45,46,61,77,79,80,81,82,83,127,129,131,133,136,142,143,144,145,146,148,169,245,57}
    for op,a in ins:
        if op in value_ops and len(a)>=2:ops[a[1]]=(op,a[0],tuple(a[2:]))
        if op in (21,22,23,24,28,29,30,32):types[a[0]]=(op,tuple(a[1:]))
        elif op==43 and len(a)==3:const_raw[a[1]]=(a[0],a[2])
        elif op==46 and len(a)==2:const_raw[a[1]]=(a[0],0)
        elif op==59 and len(a)>=3:variables[a[1]]=(a[0],a[2])
        elif op==11 and len(a)>=2:
            b=struct.pack("<"+"I"*len(a[1:]),*a[1:]);need(b"\0" in b,"ext_import");imports[a[0]]=b.split(b"\0",1)[0].decode("ascii",errors="replace")
        elif op==71 and len(a)==3:
            if a[1] in (33,34):
                d=decor.setdefault(a[0],{});need(a[1] not in d,"descriptor_duplicate");d[a[1]]=a[2]
            elif a[1]==6:need(a[0] not in strides,"array_stride_duplicate");strides[a[0]]=a[2]
            elif a[1] in (11,30):sink_decor.setdefault(a[0],{})[a[1]]=a[2]
        elif op==72 and len(a)==4:
            key=(a[0],a[1])
            if a[2]==35:need(key not in offsets,"offset_duplicate");offsets[key]=a[3]
            elif a[2]==7:need(key not in matrix_strides,"matrix_stride_duplicate");matrix_strides[key]=a[3]
            elif a[2] in (11,30):member_sink_decor.setdefault(key,{})[a[2]]=a[3]
        elif op in (65,66) and len(a)>=4:chains[a[1]]=(a[2],tuple(a[3:]))
        elif op==83 and len(a)==3:copies[a[1]]=a[2]
        elif op==61 and len(a)>=3:loads[a[1]]=(a[0],a[2])
        elif op==81 and len(a)>=4:extracts[a[1]]=(a[2],tuple(a[3:]),False,a[0])
        elif op==77 and len(a)==4:extracts[a[1]]=(a[2],(a[3],),True,a[0])
        elif op==62 and len(a)>=2:stores.append((a[0],a[1]))
    def integer(id_):
        row=const_raw.get(id_)
        if row is None:return None
        t,v=row;return v if types.get(t) in ((21,(32,0)),(21,(32,1))) and v<2**31 else None
    def ptr(id_,seen=()):
        if id_ in seen or len(seen)>=32:return None
        if id_ in variables:return id_,()
        if id_ in copies:return ptr(copies[id_],seen+(id_,))
        if id_ in chains:
            base,idx=chains[id_];p=ptr(base,seen+(id_,))
            if p is not None:return p[0],p[1]+tuple(integer(x) for x in idx)
        return None
    def type_at(t,path):
        for i in path:
            if i is None or i<0:return None
            op,a=types.get(t,(0,()))
            if op==30 and i<len(a):t=a[i]
            elif op==28 and integer(a[1]) is not None and i<integer(a[1]):t=a[0]
            elif op in (23,24) and i<a[1]:t=a[0]
            else:return None
        return t
    def vec4(t):
        op,a=types.get(t,(0,()))
        return op==23 and len(a)==2 and a[1]==4 and types.get(a[0])==(22,(32,))
    def layout_ok(t,st,i,layout):
        op,a=types.get(t,(0,()))
        if len(a)!=2 or not vec4(a[0]):return False
        if layout=="square_mat4":return op==24 and a[1]==4 and matrix_strides.get((st,i))==16
        if layout=="vec4_array4":return op==28 and integer(a[1])==4 and strides.get(t)==16
        return False
    roots={};ref_ubos={}
    for b in reflection.get("ubos",[]):
        c=(b["set"],b["binding"]);need(c not in ref_ubos,"reflection_coord_collision");ref_ubos[c]=b
    for id_,(p,sc) in variables.items():
        if sc!=2 or set(decor.get(id_,{}))!={33,34}:continue
        d=decor[id_];c=(d[34],d[33]);need(c not in roots,"raw_coord_collision")
        op,a=types.get(p,(0,()));need(op==32 and len(a)==2 and a[0]==2,"uniform_pointer");roots[c]=(id_,a[1])
    targets_by_root={};out=[]
    for ordinal,(coord,off,layout) in enumerate(targets):
        row=dict(raw_layout_admitted=False,typed_load_events=0,typed_value_lane_count=0,reachable_load_lanes=0,reachable_storage_elements=0,positive_store_event=False,position_store_event=False,varying_store_event=False,other_store_event=False,position_lanes=[],varying_lanes=[],unresolved_member_loads=0)
        out.append(row)
        if coord not in roots or coord not in ref_ubos:continue
        root,st=roots[coord];op,ms=types.get(st,(0,()))
        if op!=30:continue
        ix=[i for i,t in enumerate(ms) if offsets.get((st,i))==off and layout_ok(t,st,i,layout)]
        ru=ref_ubos[coord];rm=[m for m in reflection["types"][ru["type"]]["members"] if m["offset"]==off]
        if len(ix)!=1 or len(rm)!=1:continue
        m=rm[0]
        ok=(m["type"]=="mat4" and m.get("matrix_stride")==16 and not m.get("array")) if layout=="square_mat4" else (m["type"]=="vec4" and m.get("array")==[4] and m.get("array_stride")==16)
        if not ok:continue
        key=(root,ix[0]);need(key not in targets_by_root,"target_collision")
        targets_by_root[key]=(ordinal,st);row["raw_layout_admitted"]=True
    origins={};load_classes={}
    for id_,(t,p) in loads.items():
        x=ptr(p)
        if x is None:continue
        root,path=x;load_classes[id_]=variables[root][1]
        if not path or (root,path[0]) not in targets_by_root:continue
        n,st=targets_by_root[root,path[0]]
        if type_at(st,path)!=t:out[n]["unresolved_member_loads"]+=1;continue
        origins[id_]=(n,st,path);out[n]["typed_load_events"]+=1
    def origin(id_,seen=()):
        if id_ in seen or len(seen)>=32:return None
        if id_ in origins:return origins[id_]
        if id_ in copies:return origin(copies[id_],seen+(id_,))
        if id_ in extracts:
            base,idx,dyn,t=extracts[id_];x=origin(base,seen+(id_,))
            if x is not None:
                n,st,p=x;ix=tuple(integer(k) for k in idx) if dyn else idx
                if type_at(st,p+ix)==t:return n,st,p+ix
        return None
    leaves={}
    for id_ in sorted(set(origins)|set(extracts)):
        x=origin(id_)
        if x is None:continue
        n,st,p=x;t=type_at(st,p)
        if len(p)==2 and vec4(t):
            for l in range(4):leaves[id_,l]=(n,p[1:]+(l,))
        elif len(p)==3 and types.get(t)==(22,(32,)):leaves[id_,0]=(n,p[1:])
    need(len(leaves)<=16384,"lane_bound")
    for n,_ in leaves.values():out[n]["typed_value_lane_count"]+=1
    seeds=[]
    for p,id_ in stores:
        x=ptr(p)
        if x is None or variables[x[0]][1]!=3:continue
        d=sink_decor.get(x[0],{});subpath=x[1];ptype=types[variables[x[0]][0]][1][1]
        if subpath and subpath[0] is not None and (ptype,subpath[0]) in member_sink_decor:
            d=member_sink_decor[ptype,subpath[0]];subpath=subpath[1:]
        # Only scalar/vector direct output or exactly typed component store.
        if len(subpath)>1 or any(z is None for z in subpath):continue
        if id_ not in ops or type_at(ptype,x[1])!=ops[id_][1]:continue
        label="position" if d.get(11)==0 else "varying" if 30 in d else "other_output"
        seeds.append((label,id_,subpath[0] if subpath else 0))
    constants={id_:integer(id_) for id_ in const_raw if integer(id_) is not None}
    memory_edges,mem=same_block_memory_edges(ins,types,ops,variables,ptr,imports)
    reached,component=component_trace(types,ops,constants,imports,seeds,leaves,memory_edges,load_classes)
    elements=[set() for _ in out];sinks=[set() for _ in out]
    for key,rs in reached.items():
        if not rs:continue
        n,p=leaves[key];out[n]["reachable_load_lanes"]+=1;elements[n].add(p);sinks[n].update(rs)
    for n,row in enumerate(out):
        row.update(reachable_storage_elements=len(elements[n]),positive_store_event=bool(sinks[n]),
                   position_store_event=any(k=="position" for k,l in sinks[n]),varying_store_event=any(k=="varying" for k,l in sinks[n]),
                   other_store_event=any(k=="other_output" for k,l in sinks[n]),
                   position_lanes=sorted({l for k,l in sinks[n] if k=="position"}),varying_lanes=sorted({l for k,l in sinks[n] if k=="varying"}))
    return dict(rows=out,typed_memory_edges=len(memory_edges),memory_diagnostics=mem,component=component,
                positive_store_events=sum(x["positive_store_event"] for x in out),position_store_events=sum(x["position_store_event"] for x in out))

def matrix_dependencies(ref,act,serial,model,reference_raw,raw,storage):
    # Same sorted private member order as matrix_join, no names/coords emitted.
    exp,_=members(ref,True);rs=storage["rows"];need(len(exp)==len(rs),"join_population")
    a=[];b=[]
    for (name,(r,)),q in zip(sorted(exp.items()),rs,strict=True):
        if not q["storage_candidate"]:continue
        s,=serial[name];d=decode(s["words"][0],model,"ubo");need(d is not None,"candidate_word")
        a.append((tuple(r["descriptor"]),r["offset"],q["reference_layout"]))
        b.append((d[0],s["offset"],"vec4_array4"))
    need(len(a)==len(b)==storage["storage_candidates"],"candidate_population")
    if not a:return dict(admitted_matrix_population=0,scope="no_square_matrix_candidate",orientation_verified=False,final_output_verified=False)
    r=trace_side(reference_raw,ref,a);v=trace_side(raw,act,b)
    pairs=[dict(reference=x,actual=y,both_positive_store_event=x["positive_store_event"] and y["positive_store_event"],
                both_position_store_event=x["position_store_event"] and y["position_store_event"],
                position_lane_set_equal=bool(x["position_lanes"]) and x["position_lanes"]==y["position_lanes"]) for x,y in zip(r["rows"],v["rows"],strict=True)]
    # Same sink category/lane sets are not value or orientation equivalence.
    return dict(admitted_matrix_population=len(a),pairs=pairs,reference_trace={k:x for k,x in r.items() if k!="rows"},
                actual_trace={k:x for k,x in v.items() if k!="rows"},
                both_positive_store_events=sum(p["both_positive_store_event"] for p in pairs),
                both_position_store_events=sum(p["both_position_store_event"] for p in pairs),
                orientation_verified=False,final_output_verified=False,numeric_equivalence_verified=False)

def observe(a):
    import UnityPy
    domain=observed_domain(json.loads(read(a.calibration,256*1024)))
    gate=observe_hybrid(a)
    need(gate["candidate_accepted"] and gate["stable_all_stages"] and gate["selected_original_derived_bytes_unchanged"],"hybrid")
    p=a.private;rec=json.loads(read(p/"reference-digests-private.json",4096))
    need(set(rec)=={"run","digests"} and rec["run"]==a.run and set(rec["digests"])=={"1","0"},"reference_manifest")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(p/"bundle/gtprobe")).objects if o.type.name=="Shader"]
    t=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    need(len(t)==1 and list(t[0]["platforms"])==[18],"shader")
    t=t[0];subs=t["m_ParsedForm"]["m_SubShaders"]
    need(len(subs)==1 and len(subs[0]["m_Passes"])==13,"passes")
    tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform")
    entries=records(tables[0][1]);pass_=subs[0]["m_Passes"][12];names=name_table(pass_["m_NameIndices"])
    v=stage_variants(pass_["progVertex"]);f=stage_variants(pass_["progFragment"])
    rows=[];refs=[];acts=[];cache={}
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        for model,stage,route_list,prog,expected_m,expected_i,expected_s in (
            (0,1,v,pass_["progVertex"],2,0,0),(4,0,f or v,pass_["progFragment"] if f else pass_["progVertex"],1,2,2)):
            rp=p/f"reference-{stage}.spv";need(sha(rp,16*1024**2)==rec["digests"][str(stage)],"reference_digest")
            ref=reflect(rp,model);reference_raw=read(rp,16*1024**2);ref_graph=maybe_graph(reference_raw,ref)
            need(len(members(ref,True)[0])==expected_m and len(resources(ref,"separate_images"))==expected_i and len(resources(ref,"separate_samplers"))==expected_s,"reference_population")
            need(all(not resources(ref,k) for k in FAMILIES[2:]),"reference_other_family")
            need(len(route_list)==3,"route_population")
            unique={};metadata=None;blob_counts=[];join=None
            for bucket,i,meta in route_list:
                need(not any(meta.get(k) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")),"keywords")
                idx=meta["m_BlobIndex"];need(type(idx) is int and 0<=idx<len(entries),"index")
                if idx not in cache:cache[idx]=module_records(entries[idx][1],a.decoder)
                found=[m for models,m in cache[idx] if model in models];need(len(found)==1,"stage_module")
                raw=found[0]
                if raw not in unique:
                    target=Path(tmp)/f"{stage}-{len(unique)}.spv";target.write_bytes(raw);unique[raw]=reflect(target,model)
                q=unique[raw]
                _,tex=common_rows(prog,names);sm=serialized_members(prog,names)
                b=blob_rows(entries,prog,bucket,i)
                need(b is not None,"parameter_blob")
                blob_counts.append(dict(bucket=bucket,index=i,counts=[sum(map(len,x.values())) for x in b]))
                current=(sm,tex)
                if metadata is not None:need(metadata==current,"metadata_route_drift")
                else:metadata=current
                act_graph=maybe_graph(raw,q)
                j=dict(members=member_join_bounded(ref,q,sm,model),resources=resource_join_bounded(ref,q,tex,model,ref_graph,act_graph),
                    inputs=interface_join(ref,q,"inputs"),outputs=interface_join(ref,q,"outputs"),
                    matrix_storage=matrix_join(ref,q,sm,model,raw,domain))
                j["matrix_output_dependency"]=matrix_dependencies(ref,q,sm,model,reference_raw,raw,j["matrix_storage"])
                if join is not None:need(j==join,"join_route_drift")
                else:join=j
            need(len(unique)==1 and join is not None,"unique_stage")
            refs.append(ref);acts.append(next(iter(unique.values())))
            rows.append(dict(model=model,scope="combined_vertex_table" if model==4 and not f else "stage",routes=3,parameter_routes=blob_counts,**join))
    return dict(status="OBSERVED_ORIGINAL_MATRIX_OUTPUT_DEPENDENCY",run=a.run,selected_ordinal=12,hybrid_candidate_accepted=True,
                empirical_calibration_run=48350270664,empirical_domain=[list(x) for x in sorted(domain)],
                reference_digests_preserved=True,selected_modules_validated=2,stage_rows=rows,reference_pair=paired(*refs),actual_pair=paired(*acts),
                matrix_orientation_verified=False,matrix_output_dependency_verified=False,general_decoder_proven=False,runtime_parameter_semantics_verified=False,original_numeric_visual_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)



class Controls(unittest.TestCase):
    def fixture(self,kind="array",projection=2,dynamic=False,two=False):
        def op(n,*a):return [(len(a)+1)<<16|n,*a]
        w=[0x07230203,0x00010000,0,100,0]
        for n,a in ((21,(1,32,0)),(22,(2,32)),(23,(3,2,4)),(43,(1,4,4)),(28,(5,3,4)),(24,(15,3,4)),(30,(6,5 if kind=="array" else 15)),(32,(7,2,6)),(32,(8,2,2)),(32,(9,3,2)),(32,(10,2,3)),(32,(11,2,5 if kind=="array" else 15)),(43,(1,12,0)),(43,(1,13,1)),(43,(1,14,2)),(71,(5,6,16)),(71,(20,34,1)),(71,(20,33,1)),(72,(6,0,35,0)),(72,(6,0,7,16)),(59,(7,20,2)),(59,(9,21,3)),(71,(21,11,0)),(248,(99,))):w+=op(n,*a)
        if kind=="matrix":
            w+=op(65,11,30,20,12)+op(61,15,31,30)+op(81,3,32,31,1)
        else:
            w+=op(65,10,30,20,12,99 if dynamic else 13)+op(61,3,32,30)
        w+=op(81,2,33,32,projection)+op(62,21,33)
        m=dict(type="vec4",array=[4],array_stride=16,offset=0) if kind=="array" else dict(type="mat4",matrix_stride=16,offset=0)
        q=dict(ubos=[dict(set=1,binding=1,block_size=64,type="_1")],types={"_1":{"members":[m]}})
        targets=[((1,1),0,"vec4_array4" if kind=="array" else "square_mat4")]
        if two:
            w+=op(71,40,34,1)+op(71,40,33,2)+op(59,7,40,2)+op(65,10,41,40,12,13)+op(61,3,42,41)+op(81,2,43,42,1)+op(62,21,43)
            q["ubos"].append(dict(set=1,binding=2,block_size=64,type="_1"));targets.append(((1,2),0,targets[0][2]))
        return struct.pack("<"+"I"*len(w),*w),q,targets
    def test_vector_projection(self):
        q=trace_side(*self.fixture())["rows"][0];self.assertEqual(q["typed_value_lane_count"],5)
        self.assertEqual(q["reachable_storage_elements"],1);self.assertTrue(q["position_store_event"])
    def test_matrix_extract(self):
        q=trace_side(*self.fixture(kind="matrix"))["rows"][0]
        self.assertTrue(q["raw_layout_admitted"]);self.assertEqual(q["reachable_storage_elements"],1)
    def test_dynamic_pointer(self):
        q=trace_side(*self.fixture(dynamic=True))["rows"][0]
        self.assertEqual(q["unresolved_member_loads"],1);self.assertFalse(q["positive_store_event"])
    def test_two_blocks(self):
        q=trace_side(*self.fixture(two=True));self.assertEqual(q["positive_store_events"],2)
        self.assertEqual([x["reachable_storage_elements"] for x in q["rows"]],[1,1])
    def test_missing_coordinate(self):
        w,q,t=self.fixture();t[0]=((1,9),0,"vec4_array4")
        self.assertFalse(trace_side(w,q,t)["rows"][0]["raw_layout_admitted"])
    def test_wrong_layout(self):
        w,q,t=self.fixture();t[0]=((1,1),0,"square_mat4")
        self.assertFalse(trace_side(w,q,t)["rows"][0]["raw_layout_admitted"])
    def test_exact_lane_target(self):
        types={1:(22,(32,)),2:(23,(1,4))}
        ops={10:(61,2,(99,)),11:(81,1,(10,2))}
        r,d=component_trace(types,ops,{}, {},[("position",11)],{(10,0),(10,2)})
        self.assertFalse(r[10,0]);self.assertEqual(r[10,2],{("position",0)})
    def test_private_lane_edge(self):
        types={1:(22,(32,)),2:(23,(1,4))}
        ops={10:(61,2,(99,)),11:(61,1,(98,))}
        r,d=component_trace(types,ops,{}, {},[("position",11)],{(10,0),(10,2)},{(11,0):(10,2)},{11:6})
        self.assertFalse(r[10,0]);self.assertEqual(r[10,2],{("position",0)})
    def test_unrecognized_matrix_op(self):
        types={1:(22,(32,)),2:(23,(1,4))}
        ops={10:(61,2,(99,)),11:(145,2,(10,10))}
        r,d=component_trace(types,ops,{}, {},[("position",11)],{(10,0)})
        self.assertFalse(r[10,0]);self.assertEqual(d["frontier_opcodes"],{"145":4})

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","project","decoder","output","calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("hybrid",));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_ORIGINAL_MATRIX_OUTPUT_CONTROLS_PASS="+str(r.testsRun));return
    try:q=observe(a)
    except Exception as e:q=dict(status="INCONCLUSIVE_ORIGINAL_MATRIX_OUTPUT_DEPENDENCY",error_category=type(e).__name__,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_ORIGINAL_MATRIX_OUTPUT "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

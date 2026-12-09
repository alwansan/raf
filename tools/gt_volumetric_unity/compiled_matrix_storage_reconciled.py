"""Original ordinal12 square matrix storage with authenticated empirical multi-UBO domain."""
import argparse,contextlib,io,json,tempfile,struct,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records
from tools.gt_volumetric_unity.hybrid_preupgraded_bundle import observe as observe_hybrid
from tools.gt_volumetric_unity.compiled_reflection import reflect,members,resources,interface_join,paired,FAMILIES
from tools.gt_volumetric_unity.authored_name_canary import name_table,common_rows,blob_rows
from tools.gt_volumetric_unity.authored_packed_binding_canary import instructions
from tools.gt_volumetric_unity.compiled_serialized_binding_join import decode,serialized_members,member_join_bounded,resource_join_bounded,maybe_graph
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants

def raw_storage(raw):
    """Independent raw block/member decoration and constant-index Uniform load audit.
    No dataflow, name inference, indirect pointer or matrix orientation proof."""
    types={};constants={};variables={};descriptors={};offsets={};strides={};chains={};copies={};loads=[]
    for op,a in instructions(raw):
        if op in (21,22,23,24,28,29,30,32):types[a[0]]=(op,tuple(a[1:]))
        elif op==43 and len(a)==3:constants[a[1]]=(a[0],a[2])
        elif op==46 and len(a)==2:constants[a[1]]=(a[0],0)
        elif op==59 and len(a)>=3: variables[a[1]]=(a[0],a[2])
        elif op==71 and len(a)==3 and a[1] in (33,34):
            d=descriptors.setdefault(a[0],{});need(a[1] not in d,"duplicate_descriptor");d[a[1]]=a[2]
        elif op==71 and len(a)==3 and a[1]==6:
            need(a[0] not in strides,"duplicate_stride");strides[a[0]]=a[2]
        elif op==72 and len(a)==4 and a[2]==35:
            k=(a[0],a[1]);need(k not in offsets,"duplicate_offset");offsets[k]=a[3]
        elif op in (65,66) and len(a)>=4:chains[a[1]]=(a[2],tuple(a[3:]))
        elif op==83 and len(a)==3:copies[a[1]]=a[2]
        elif op==61 and len(a)>=3:loads.append((a[0],a[2]))
    def integer(id_):
        t,v=constants.get(id_,(None,None))
        return v if types.get(t) in ((21,(32,0)),(21,(32,1))) and v<2**31 else None
    def ptr(id_,seen=()):
        if id_ in seen or len(seen)>=32:return None
        if id_ in variables:return (id_,())
        if id_ in copies:return ptr(copies[id_],seen+(id_,))
        if id_ in chains:
            base,ids=chains[id_];p=ptr(base,seen+(id_,))
            if p is not None:return p[0],p[1]+tuple(integer(x) for x in ids)
        return None
    def vec4_array(t):
        op,a=types.get(t,(0,()))
        if op!=28 or len(a)!=2:return False
        vo,va=types.get(a[0],(0,()))
        return vo==23 and len(va)==2 and va[1]==4 and types.get(va[0])==(22,(32,)) and integer(a[1])==4 and strides.get(t)==16
    def type_at(t,path):
        for i in path:
            if i is None or i<0:return None
            op,a=types.get(t,(0,()))
            if op==30 and i<len(a):t=a[i]
            elif op==28 and integer(a[1]) is not None and i<integer(a[1]):t=a[0]
            elif op in (23,24) and i<a[1]:t=a[0]
            else:return None
        return t
    out={}
    for id_,(p,storage) in variables.items():
        if storage!=2:continue
        d=descriptors.get(id_,{})
        if set(d)!={33,34}:continue
        coord=(d[34],d[33]);need(coord not in out,"duplicate_uniform_coordinate")
        op,a=types.get(p,(0,()))
        need(op==32 and len(a)==2 and a[0]==2,"uniform_pointer")
        st=a[1];op,ms=types.get(st,(0,()))
        if op!=30:continue
        need(len(ms)<=4096,"raw_member_bound")
        rows={}
        for idx,t in enumerate(ms):
            off=offsets.get((st,idx))
            if off is None:continue
            need(off not in rows,"duplicate_uniform_offset")
            rows[off]=dict(vec4_array4=vec4_array(t),member=idx,typed_constant_loads=set(),unresolved_member_loads=0)
        by_idx={v["member"]:v for v in rows.values()}
        for t,p in loads:
            x=ptr(p)
            if x is None or x[0]!=id_ or not x[1]:continue
            path=x[1]
            if path[0] not in by_idx:continue
            row=by_idx[path[0]]
            if type_at(st,path)!=t:row["unresolved_member_loads"]+=1;continue
            row["typed_constant_loads"].add(tuple(path[1:]))
        for row in rows.values():row["typed_constant_loads"]=sorted(row["typed_constant_loads"])
        out[coord]=rows
    return out

EXPECTED_DOMAIN=frozenset((0,1,b) for b in (1,2,3,4))|frozenset({(4,1,0)})
LEGACY_DOMAIN=frozenset({(0,1,1),(4,1,0)})
PREFIX={0:0x04000000,4:0x08000000}

def observed_domain(receipt):
    """Derive only from actual independently anchored authored blocks, not a range."""
    need(receipt["run"]==48350270664 and receipt["conclusion"]=="success" and receipt["private_cleanup_pass"] and receipt["actual_observed"],"actual_receipt")
    q=receipt["observed"]
    need(q["status"]=="OBSERVED_AUTHORED_MULTI_MATRIX_UBO" and q["source_free"] and q["accepted_shaders"]==4 and q["source_snapshots_exact"]==q["stage_routes"]==24,"authored_scope")
    need(not q["general_decoder_proven"] and not q["original_binding_verified"] and not q["runtime_parameter_semantics_verified"],"scope")
    need(q["expected_blocks"]==q["calibrated_blocks"]==14 and q["all_expected_blocks_calibrated"],"population")
    domain=set();total=0;words=0
    need([p["ordinal"] for p in q["pass_rows"]]==[0,1,2,3],"ordinals")
    for p in q["pass_rows"]:
        need([s["model"] for s in p["stages"]]==[0,4],"stages")
        for s in p["stages"]:
            model=s["model"];n=p["ordinal"]+1 if model==0 else 1
            need(s["expected_ubo_population"]==s["actual_ubo_population"]==len(s["blocks"])==n and s["identity_collisions"]==0,"stage_population")
            seen=set()
            for b in s["blocks"]:
                coord=b["coordinate"];need(len(coord)==2 and all(type(x) is int for x in coord) and coord[0]==1,"coordinate")
                key=(model,*coord);need(key not in seen and b["model"]==model,"unique_coordinate")
                seen.add(key);domain.add(key);total+=1
                count=b["authored_bias_count"]
                need(type(count) is int and 1<=count<=4 and b["authored_size"]==64+16*count,"authored_layout")
                need(b["calibrated"] and b["independent_block_matches"]==1 and b["raw_matrix_storage_equal"] and b["raw_offset_population_equal"] and b["raw_matrix_load_count"]>0 and b["raw_matrix_unresolved_load_count"]==0 and b["raw_bias_storage_and_loads"]==count,"raw_layout")
                need(b["serialized_matrix_population"]==1 and b["serialized_bias_population"]==[1]*count and b["serialized_matrix_layout_equal"] and b["serialized_bias_layout_equal"] and b["serialized_block_size_name_equal"] and b["stage_set_binding_relation_equal"],"serialized_layout")
                need(b["packed_words"]==[[PREFIX[model]+coord[0]*65536+coord[1]]]*(count+1),"raw_word")
                words+=count+1
    need(total==14 and words==38 and domain==EXPECTED_DOMAIN,"observed_domain")
    need(sorted(domain)==[tuple(x) for x in q["observed_stage_set_binding"]],"domain_summary")
    return frozenset(domain)

def matrix_join(ref,act,serial,model,raw,domain=LEGACY_DOMAIN):
    expected,_=members(ref,True);actual,_=members(act)
    need(all(len(v)==1 for v in expected.values()),"reference_ambiguity")
    rows=[v for vv in actual.values() for v in vv]
    sizes={}
    for b in act.get("ubos",[]):
        c=(b["set"],b["binding"]);need(c not in sizes,"block_coordinate_collision");sizes[c]=b["block_size"]
    raw_rows=raw_storage(raw)
    out=[];claimed=[]
    for _,(r,) in sorted(expected.items()):
        sr=serial.get(_,[])
        q=dict(reference_layout="square_mat4" if r["type"]=="mat4" and not r["array"] and r["matrix_stride"]==16 else
               "vec4_array4" if r["type"]=="vec4" and r["array"]==[4] and r["array_stride"]==16 else "other",
               serialized_population=len(sr),status="missing_name" if not sr else "ambiguous_name",storage_candidate=False)
        if len(sr)!=1:out.append(q);continue
        s=sr[0]
        q.update(serialized_matrix=s["matrix"],serialized_dim=s["dim"],serialized_type=s["type"],serialized_array_size=s["array_size"],
                 reference_block_name_equal=s["block"]==r["block"],reference_offset_equal=s["offset"]==r["offset"])
        # Exact authored square domain only, not rectangular or inferred array lengths.
        if not (s["matrix"] and s["type"]==0 and s["dim"]==4 and s["array_size"]==0):
            q["status"]="serialized_outside_square_domain";out.append(q);continue
        if q["reference_layout"]=="other" or not q["reference_offset_equal"]:
            q["status"]="reference_layout_or_offset_unadmitted";out.append(q);continue
        if len(s["words"])!=1 or (d:=decode(s["words"][0],model,"ubo")) is None:
            q["status"]="packed_word_unadmitted";out.append(q);continue
        coord,legacy_inside=d
        inside=(model,*coord) in domain
        q.update(coordinate_in_observed_domain=inside,coordinate_in_legacy_domain=legacy_inside,reference_coordinate_equal=tuple(r["descriptor"])==coord,
                 block_size_equal=s["block_size"]==sizes.get(coord))
        hits=[v for v in rows if tuple(v["descriptor"])==coord and v["offset"]==s["offset"]]
        q["reflected_offset_population"]=len(hits)
        if len(hits)!=1:q["status"]="reflected_offset_not_unique";out.append(q);continue
        a=hits[0];b=raw_rows.get(coord,{}).get(s["offset"])
        q["reflected_vec4_array4"]=a["type"]=="vec4" and a["array"]==[4] and a["array_stride"]==16 and a["matrix_stride"] is None
        q["raw_vec4_array4"]=bool(b and b["vec4_array4"])
        q["typed_constant_load_path_count"]=len(b["typed_constant_loads"]) if b else 0
        q["unresolved_member_load_count"]=b["unresolved_member_loads"] if b else 0
        # Report extrapolation separately; never treat outside-domain word as calibrated.
        if all((inside,q["reference_block_name_equal"],q["block_size_equal"],q["reflected_vec4_array4"],q["raw_vec4_array4"],
                q["typed_constant_load_path_count"]>0,q["unresolved_member_load_count"]==0)):
            q["status"]="bounded_square_storage_candidate";q["storage_candidate"]=True;claimed.append((coord,s["offset"]))
        else:q["status"]="unadmitted_storage_or_domain"
        out.append(q)
    collisions=len(claimed)-len(set(claimed))
    if collisions:
        for q in out:
            if q["storage_candidate"]:q.update(status="identity_collision_unadmitted",storage_candidate=False)
    # No private member/block names, offsets, words, identifiers or payloads exported.
    return dict(expected=len(expected),rows=out,storage_candidates=sum(q["storage_candidate"] for q in out),
                identity_collisions=collisions,orientation_verified=False,output_dependency_verified=False)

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
            ref=reflect(rp,model);ref_graph=maybe_graph(read(rp,16*1024**2),ref)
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
                if join is not None:need(j==join,"join_route_drift")
                else:join=j
            need(len(unique)==1 and join is not None,"unique_stage")
            refs.append(ref);acts.append(next(iter(unique.values())))
            rows.append(dict(model=model,scope="combined_vertex_table" if model==4 and not f else "stage",routes=3,parameter_routes=blob_counts,**join))
    return dict(status="OBSERVED_ORIGINAL_MATRIX_STORAGE_RECONCILED",run=a.run,selected_ordinal=12,hybrid_candidate_accepted=True,
                empirical_calibration_run=48350270664,empirical_domain=[list(x) for x in sorted(domain)],
                reference_digests_preserved=True,selected_modules_validated=2,stage_rows=rows,reference_pair=paired(*refs),actual_pair=paired(*acts),
                matrix_orientation_verified=False,matrix_output_dependency_verified=False,general_decoder_proven=False,runtime_parameter_semantics_verified=False,original_numeric_visual_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)


class Controls(unittest.TestCase):
    def f(self):
        def ins(n,*a):return [(len(a)+1)<<16|n,*a]
        w=[0x07230203,0x00010000,0,100,0]
        for n,a in ((21,(1,32,0)),(22,(2,32)),(23,(3,2,4)),(43,(1,4,4)),(28,(5,3,4)),(30,(6,5,3)),(32,(7,2,6)),(32,(8,2,2)),(43,(1,12,0)),(43,(1,13,1)),(43,(1,14,2)),(71,(5,6,16)),(71,(20,34,1)),(71,(20,33,1)),(72,(6,0,35,0)),(72,(6,1,35,64)),(59,(7,20,2)),(65,(8,30,20,12,13,14)),(61,(2,31,30))):w+=ins(n,*a)
        raw=struct.pack("<"+"I"*len(w),*w)
        ref={"ubos":[dict(name="Block",type="_1",set=0,binding=3,block_size=80)],"types":{"_1":{"members":[dict(name="Matrix",type="mat4",offset=0,matrix_stride=16)]}}}
        act={"ubos":[dict(name="Anon",type="_2",set=1,binding=1,block_size=80)],"types":{"_2":{"members":[dict(name="X",type="vec4",offset=0,array=[4],array_stride=16),dict(name="Y",type="vec4",offset=64)]}}}
        sr={"Matrix":[dict(offset=0,type=0,dim=4,array_size=0,matrix=True,block="Block",block_size=80,words=[0x04010001])]}
        return ref,act,sr,raw
    def test_square(self):
        r,a,s,w=self.f();q=matrix_join(r,a,s,0,w)
        self.assertEqual(q["storage_candidates"],1);self.assertEqual(q["rows"][0]["typed_constant_load_path_count"],1)
        self.assertFalse(q["orientation_verified"]);self.assertFalse(q["output_dependency_verified"])
    def test_reference_array(self):
        r,a,s,w=self.f();m=r["types"]["_1"]["members"][0];m.update(type="vec4",array=[4],array_stride=16);m.pop("matrix_stride")
        self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],1)
    def test_missing_name(self):
        r,a,s,w=self.f();self.assertEqual(matrix_join(r,a,{},0,w)["rows"][0]["status"],"missing_name")
    def test_ambiguous_name(self):
        r,a,s,w=self.f();s["Matrix"]*=2;self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],0)
    def test_vector_not_matrix(self):
        r,a,s,w=self.f();s["Matrix"][0]["matrix"]=False;self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],0)
    def test_array_size(self):
        r,a,s,w=self.f();s["Matrix"][0]["array_size"]=2;self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],0)
    def test_reference_offset(self):
        r,a,s,w=self.f();s["Matrix"][0]["offset"]=16;self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],0)
    def test_wrong_block_size(self):
        r,a,s,w=self.f();s["Matrix"][0]["block_size"]=96;self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],0)
    def test_extrapolation(self):
        r,a,s,w=self.f();s["Matrix"][0]["words"]=[0x04010002];a["ubos"][0]["binding"]=2
        q=matrix_join(r,a,s,0,w);self.assertFalse(q["rows"][0]["coordinate_in_observed_domain"]);self.assertEqual(q["storage_candidates"],0)
    def test_wrong_prefix(self):
        r,a,s,w=self.f();s["Matrix"][0]["words"]=[0x08010001];self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],0)
    def test_wrong_array_stride(self):
        r,a,s,w=self.f();a["types"]["_2"]["members"][0]["array_stride"]=32;self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],0)
    def test_raw_reflection_disagreement(self):
        r,a,s,w=self.f();b=list(struct.unpack("<"+"I"*(len(w)//4),w))
        for j in range(5,len(b)-3):
            if b[j:j+4]==[(4<<16)|71,5,6,16]:b[j+3]=32;break
        q=matrix_join(r,a,s,0,struct.pack("<"+"I"*len(b),*b));self.assertFalse(q["rows"][0]["raw_vec4_array4"]);self.assertEqual(q["storage_candidates"],0)
    def test_collision(self):
        r,a,s,w=self.f();r["types"]["_1"]["members"].append(dict(name="Other",type="mat4",offset=0,matrix_stride=16));s["Other"]=s["Matrix"]
        q=matrix_join(r,a,s,0,w);self.assertEqual(q["identity_collisions"],1);self.assertEqual(q["storage_candidates"],0)

    def change_binding(self,r,a,s,w,binding):
        a["ubos"][0]["binding"]=binding;s["Matrix"][0]["words"]=[0x04010000+binding]
        b=list(struct.unpack("<"+"I"*(len(w)//4),w))
        hits=0
        for j in range(5,len(b)-3):
            if b[j:j+4]==[(4<<16)|71,20,33,1]:b[j+3]=binding;hits+=1
        self.assertEqual(hits,1)
        return struct.pack("<"+"I"*len(b),*b)
    def test_calibrated_extension(self):
        for binding in (2,3,4):
            r,a,s,w=self.f();w=self.change_binding(r,a,s,w,binding)
            self.assertEqual(matrix_join(r,a,s,0,w)["storage_candidates"],0)
            q=matrix_join(r,a,s,0,w,EXPECTED_DOMAIN)
            self.assertEqual(q["storage_candidates"],1)
            self.assertTrue(q["rows"][0]["coordinate_in_observed_domain"])
            self.assertFalse(q["rows"][0]["coordinate_in_legacy_domain"])
    def test_unmeasured_coordinate(self):
        r,a,s,w=self.f();w=self.change_binding(r,a,s,w,5)
        self.assertEqual(matrix_join(r,a,s,0,w,EXPECTED_DOMAIN)["storage_candidates"],0)
    def test_wrong_block_name(self):
        r,a,s,w=self.f();s["Matrix"][0]["block"]="Other"
        self.assertEqual(matrix_join(r,a,s,0,w,EXPECTED_DOMAIN)["storage_candidates"],0)
    def test_no_typed_load(self):
        r,a,s,w=self.f();b=list(struct.unpack("<"+"I"*(len(w)//4),w))
        self.assertEqual(b[-4:],[(4<<16)|61,2,31,30]);b=b[:-4]
        self.assertEqual(matrix_join(r,a,s,0,struct.pack("<"+"I"*len(b),*b),EXPECTED_DOMAIN)["storage_candidates"],0)
    def test_invalid_receipt(self):
        with self.assertRaises((KeyError,ValueError)):observed_domain({"run":48350270663})

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","project","decoder","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--calibration",type=Path);p.add_argument("--arm",choices=("hybrid",));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_MATRIX_STORAGE_RECONCILED_CONTROLS_PASS="+str(r.testsRun));return
    try:q=observe(a)
    except Exception as e:q=dict(status="INCONCLUSIVE_ORIGINAL_MATRIX_STORAGE_RECONCILED",error_category=type(e).__name__,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_MATRIX_STORAGE_RECONCILED "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

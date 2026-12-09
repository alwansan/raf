"""Private original ordinal12: bounded calibrated coordinate candidates, not semantic proof."""
import argparse,contextlib,io,json,tempfile,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records
from tools.gt_volumetric_unity.hybrid_preupgraded_bundle import observe as observe_hybrid
from tools.gt_volumetric_unity.compiled_reflection import reflect,members,resources,interface_join,paired,LAYOUT,FAMILIES
from tools.gt_volumetric_unity.authored_name_canary import name_table,arrays,common_rows,blob_rows
from tools.gt_volumetric_unity.authored_packed_binding_canary import instructions,u32
from tools.gt_volumetric_unity.authored_same_type_lod_dataflow import coordinates
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants

PREFIX={0:0x04000000,4:0x08000000}
# No extrapolation across stage, descriptor set, or upper marker. Binding range
# beyond observed values is explicitly tagged as a candidate, not calibrated proof.
DOMAIN={(0,"image"):{6,7},(0,"sampler"):{4,5},(0,"ubo"):{1},
        (4,"image"):{1,2,3},(4,"sampler"):{0,1},(4,"ubo"):{0}}
DIM={2:"texture2D",4:"textureCube"}
def decode(value,model,family):
    if type(value) is not int or not -(1<<31)<=value<1<<32 or (model,family) not in DOMAIN:return None
    w=u32(value);set_=1 if family=="ubo" else 0
    base=PREFIX[model]+set_*65536
    if not base<=w<base+65536:return None
    binding=w-base
    return (set_,binding),binding in DOMAIN[(model,family)]

def graph(raw,q):
    """Direct sampled-image graph, allow repeated use and shared sampler.
    Reject indirect or unreflected descriptor roots; count unique edges only."""
    ds={};var=set();loads={};copies={};pairs=[]
    for op,a in instructions(raw):
        if op==71 and len(a)>=2 and a[1] in (33,34):
            need(len(a)==3,"decoration");d=ds.setdefault(a[0],{});need(a[1] not in d,"duplicate_decoration");d[a[1]]=a[2]
        elif op==59:
            need(len(a)>=3,"variable")
            if a[2]==0:var.add(a[1])
        elif op==61:
            need(len(a)>=3,"load");loads[a[1]]=a[2]
        elif op==83:
            need(len(a)==3,"copy");copies[a[1]]=a[2]
        elif op==86:
            need(len(a)==4,"sampled_image");pairs.append((a[2],a[3]))
    def root(x):
        seen=set()
        while x in copies or x in loads:
            need(x not in seen and len(seen)<32,"root_cycle");seen.add(x);x=copies[x] if x in copies else loads[x]
        need(x in var and set(ds.get(x,{}))=={33,34},"direct_descriptor")
        return ds[x][34],ds[x][33]
    images=coordinates(q,"separate_images");samplers=coordinates(q,"separate_samplers")
    need(not set(images)&set(samplers),"descriptor_collision")
    out={(root(x),root(y)) for x,y in pairs}
    need({i for i,_ in out}==set(images) and {s for _,s in out}==set(samplers),"graph_population")
    return out

def resource_join_bounded(ref,act,tex,model,ref_edges,actual_edges):
    ri=resources(ref,"separate_images");rs=resources(ref,"separate_samplers")
    need(all(len(v)==1 for v in list(ri.values())+list(rs.values())),"reference_resource_ambiguity")
    ai=coordinates(act,"separate_images");as_=coordinates(act,"separate_samplers")
    q=dict(expected_images=len(ri),expected_samplers=len(rs),serialized_image_name_exact=0,missing_image_name=0,ambiguous_image_name=0,
           image_word_admitted=0,sampler_word_admitted=0,image_word_in_observed_domain=0,sampler_word_in_observed_domain=0,
           image_coordinate_type_exact=0,sampler_coordinate_type_exact=0,reference_image_coordinate_equal=0,
           actual_image_population=len(ai),actual_sampler_population=len(as_),reference_edges=None,actual_edges=None,
           named_edge_candidates=0,named_edge_unique_matches=0,named_sampler_identities=0,reference_sampler_coordinate_equal=0,
           image_coordinate_collisions=0,sampler_identity_collisions=0,graph_status="unsupported",complete_named_coordinate_candidate=False)
    i_candidates={};s_candidates={};accepted_pairs={}
    for n,(r,) in ri.items():
        rows=tex.get(n,[])
        if not rows:q["missing_image_name"]+=1;continue
        if len(rows)!=1:q["ambiguous_image_name"]+=1;continue
        q["serialized_image_name_exact"]+=1
        x,y,dim=rows[0];di,ds=decode(x,model,"image"),decode(y,model,"sampler")
        if di is not None:
            c,inside=di;q["image_word_admitted"]+=1;q["image_word_in_observed_domain"]+=inside
            a=ai.get(c)
            if a and DIM.get(dim)==r[2]==a["type"] and not r[3] and not a.get("array"):
                q["image_coordinate_type_exact"]+=1;i_candidates[n]=c
                q["reference_image_coordinate_equal"]+=tuple(r[:2])==c
        if ds is not None:
            c,inside=ds;q["sampler_word_admitted"]+=1;q["sampler_word_in_observed_domain"]+=inside
            a=as_.get(c)
            if a and a["type"]=="sampler" and not a.get("array"):
                q["sampler_coordinate_type_exact"]+=1;s_candidates[n]=c
    q["image_coordinate_collisions"]=len(i_candidates)-len(set(i_candidates.values()))
    if ref_edges is None or actual_edges is None:return q
    q["graph_status"]="direct_supported";q["reference_edges"]=len(ref_edges);q["actual_edges"]=len(actual_edges)
    by_ref_img={tuple(r[0][:2]):n for n,r in ri.items()}
    by_ref_samp={tuple(r[0][:2]):n for n,r in rs.items()}
    need(len(by_ref_img)==len(ri) and len(by_ref_samp)==len(rs),"reference_coordinate_collision")
    sampler_map={}
    for old_i,old_s in ref_edges:
        n=by_ref_img[old_i];sn=by_ref_samp[old_s]
        if n not in i_candidates or n not in s_candidates:continue
        new_i,new_s=i_candidates[n],s_candidates[n]
        q["named_edge_candidates"]+=1
        if (new_i,new_s) in actual_edges:
            q["named_edge_unique_matches"]+=1
            accepted_pairs[(old_i,old_s)]=(new_i,new_s)
            sampler_map.setdefault(sn,set()).add(new_s)
    unique={n:next(iter(v)) for n,v in sampler_map.items() if len(v)==1}
    q["named_sampler_identities"]=len(unique)
    q["sampler_identity_collisions"]=len(unique)-len(set(unique.values()))+sum(len(v)!=1 for v in sampler_map.values())
    q["reference_sampler_coordinate_equal"]=sum(tuple(rs[n][0][:2])==c for n,c in unique.items())
    q["complete_named_coordinate_candidate"]=(
        q["image_coordinate_type_exact"]==len(ri)==len(ai)
        and q["named_sampler_identities"]==len(rs)==len(as_)
        and q["image_coordinate_collisions"]==q["sampler_identity_collisions"]==0
        and len(accepted_pairs)==len(ref_edges)==len(actual_edges)
        and set(accepted_pairs.values())==actual_edges)
    return q

def serialized_members(prog,names):
    """Read exact vector and matrix rows, no inferred member names or offsets."""
    p=prog["m_CommonParameters"];blocks={};out={}
    for b in arrays(p,"m_ConstantBufferBindings"):
        blocks.setdefault(names[b["m_NameIndex"]],[]).append(b["m_Index"])
    for b in arrays(p,"m_ConstantBuffers"):
        n=names[b["m_NameIndex"]];size=b["m_Size"]
        for key,matrix in (("m_VectorParams",False),("m_MatrixParams",True)):
            for v in arrays(b,key):
                out.setdefault(names[v["m_NameIndex"]],[]).append(dict(
                    offset=v["m_Index"],type=v["m_Type"],dim=v["m_RowCount" if matrix else "m_Dim"],
                    array_size=v["m_ArraySize"],matrix=matrix,block=n,block_size=size,words=blocks.get(n,[])))
    return out

def member_join_bounded(ref,act,serialized,model):
    expected,excluded=members(ref,True);actual,_=members(act)
    need(all(len(v)==1 for v in expected.values()),"reference_member_ambiguity")
    actual_rows=[r for vals in actual.values() for r in vals]
    block_sizes={}
    for b in act.get("ubos",[]):
        c=(b["set"],b["binding"])
        need(c not in block_sizes,"actual_block_collision");block_sizes[c]=b.get("block_size")
    q=dict(expected=len(expected),reference_generated_excluded=excluded,serialized_name_exact=0,missing=0,ambiguous=0,
           serialized_layout_supported=0,serialized_offset_type_equal=0,serialized_block_name_equal=0,word_admitted=0,
           word_in_observed_domain=0,reflected_coordinate_layout_unique=0,reflected_coordinate_layout_missing=0,
           reflected_coordinate_layout_ambiguous=0,reflected_member_identity_collisions=0,reference_coordinate_equal=0,
           reflected_block_size_equal=0,matrix_or_other_unadmitted=0,complete_named_coordinate_candidate=False)
    claimed=[]
    for n,(r,) in expected.items():
        rows=serialized.get(n,[])
        if not rows:q["missing"]+=1;continue
        if len(rows)!=1:q["ambiguous"]+=1;continue
        q["serialized_name_exact"]+=1;s=rows[0]
        q["serialized_block_name_equal"]+=s["block"]==r["block"]
        # Authored calibration covered non-array float4 only. Do not silently
        # convert matrix, scalar, vector width, array or stride metadata.
        if s["matrix"] or s["type"]!=0 or s["dim"]!=4 or s["array_size"] not in (0,1) or r["type"]!="vec4" or r["array"]:
            q["matrix_or_other_unadmitted"]+=1;continue
        q["serialized_layout_supported"]+=1
        if s["offset"]!=r["offset"]:continue
        q["serialized_offset_type_equal"]+=1
        if len(s["words"])!=1:continue
        d=decode(s["words"][0],model,"ubo")
        if d is None:continue
        c,inside=d;q["word_admitted"]+=1;q["word_in_observed_domain"]+=inside
        matches=[v for v in actual_rows if tuple(v["descriptor"])==c and all(v[k]==r[k] for k in LAYOUT)]
        if not matches:q["reflected_coordinate_layout_missing"]+=1;continue
        if len(matches)!=1:q["reflected_coordinate_layout_ambiguous"]+=1;continue
        q["reflected_coordinate_layout_unique"]+=1
        q["reference_coordinate_equal"]+=tuple(r["descriptor"])==c
        q["reflected_block_size_equal"]+=s["block_size"]==block_sizes[c]
        claimed.append((c,s["offset"]))
    q["reflected_member_identity_collisions"]=len(claimed)-len(set(claimed))
    q["complete_named_coordinate_candidate"]=(q["reflected_coordinate_layout_unique"]==q["reflected_block_size_equal"]==len(expected) and q["reflected_member_identity_collisions"]==0)
    return q

def maybe_graph(raw,q):
    try:return graph(raw,q)
    except (ValueError,KeyError,TypeError,IndexError):return None

def observe(a):
    import UnityPy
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
                    inputs=interface_join(ref,q,"inputs"),outputs=interface_join(ref,q,"outputs"))
                if join is not None:need(j==join,"join_route_drift")
                else:join=j
            need(len(unique)==1 and join is not None,"unique_stage")
            refs.append(ref);acts.append(next(iter(unique.values())))
            rows.append(dict(model=model,scope="combined_vertex_table" if model==4 and not f else "stage",routes=3,parameter_routes=blob_counts,**join))
    return dict(status="OBSERVED_ORIGINAL_SERIALIZED_BINDING_CANDIDATES",run=a.run,selected_ordinal=12,hybrid_candidate_accepted=True,
                reference_digests_preserved=True,selected_modules_validated=2,stage_rows=rows,reference_pair=paired(*refs),actual_pair=paired(*acts),
                general_decoder_proven=False,runtime_parameter_semantics_verified=False,original_numeric_visual_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_vertex(self):self.assertEqual(decode(0x04000006,0,"image"),((0,6),True))
    def test_fragment(self):self.assertEqual(decode(0x08000002,4,"image"),((0,2),True))
    def test_ubo(self):self.assertEqual(decode(0x04010001,0,"ubo"),((1,1),True))
    def test_extrapolation(self):self.assertEqual(decode(0x08000007,4,"image"),((0,7),False))
    def test_wrong_prefix(self):self.assertIsNone(decode(0x04000002,4,"image"))
    def test_wrong_set(self):self.assertIsNone(decode(0x08010002,4,"image"))
    def test_unknown_bits(self):self.assertIsNone(decode(0x18000002,4,"image"))
    def test_missing_sampler(self):self.assertIsNone(decode(-1,4,"sampler"))
    def resources_fixture(self):
        r={"separate_images":[dict(name="A",type="texture2D",set=0,binding=8)],"separate_samplers":[dict(name="S",type="sampler",set=0,binding=9)]}
        a={"separate_images":[dict(name="x",type="texture2D",set=0,binding=2)],"separate_samplers":[dict(name="y",type="sampler",set=0,binding=0)]}
        t={"A":[(0x08000002,0x08000000,2)]}
        return r,a,t,{((0,8),(0,9))},{((0,2),(0,0))}
    def test_resource(self):
        r,a,t,x,y=self.resources_fixture()
        q=resource_join_bounded(r,a,t,4,x,y)
        self.assertTrue(q["complete_named_coordinate_candidate"]);self.assertEqual(q["reference_image_coordinate_equal"],0)
    def test_resource_name(self):
        r,a,t,x,y=self.resources_fixture();t["Other"]=t.pop("A")
        self.assertFalse(resource_join_bounded(r,a,t,4,x,y)["complete_named_coordinate_candidate"])
    def test_resource_wrong_type(self):
        r,a,t,x,y=self.resources_fixture();a["separate_images"][0]["type"]="textureCube"
        self.assertFalse(resource_join_bounded(r,a,t,4,x,y)["complete_named_coordinate_candidate"])
    def test_resource_wrong_edge(self):
        r,a,t,x,y=self.resources_fixture()
        self.assertFalse(resource_join_bounded(r,a,t,4,x,set())["complete_named_coordinate_candidate"])
    def test_graph_unadmitted(self):
        r,a,t,x,y=self.resources_fixture()
        self.assertFalse(resource_join_bounded(r,a,t,4,None,y)["complete_named_coordinate_candidate"])
    def members_fixture(self):
        r={"ubos":[dict(name="Block",type="_1",set=0,binding=3,block_size=16)],"types":{"_1":{"members":[dict(name="M",type="vec4",offset=0)]}}}
        a={"ubos":[dict(name="Anon",type="_2",set=1,binding=0,block_size=16)],"types":{"_2":{"members":[dict(name="X",type="vec4",offset=0)]}}}
        s={"M":[dict(offset=0,type=0,dim=4,array_size=0,matrix=False,block="Block",block_size=16,words=[0x08010000])]}
        return r,a,s
    def test_member(self):
        r,a,s=self.members_fixture();self.assertTrue(member_join_bounded(r,a,s,4)["complete_named_coordinate_candidate"])
    def test_member_offset(self):
        r,a,s=self.members_fixture();s["M"][0]["offset"]=4
        self.assertFalse(member_join_bounded(r,a,s,4)["complete_named_coordinate_candidate"])
    def test_member_matrix(self):
        r,a,s=self.members_fixture();s["M"][0]["matrix"]=True
        self.assertEqual(member_join_bounded(r,a,s,4)["matrix_or_other_unadmitted"],1)
    def test_member_block_size(self):
        r,a,s=self.members_fixture();s["M"][0]["block_size"]=32
        self.assertFalse(member_join_bounded(r,a,s,4)["complete_named_coordinate_candidate"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","project","decoder","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("hybrid",));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_SERIALIZED_BINDING_JOIN_CONTROLS_PASS="+str(r.testsRun));return
    try:q=observe(a)
    except Exception as e:
        # Exception text can contain private identifiers. Never publish it.
        q=dict(status="INCONCLUSIVE_ORIGINAL_SERIALIZED_BINDING",error_category=type(e).__name__,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SERIALIZED_BINDING_JOIN "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

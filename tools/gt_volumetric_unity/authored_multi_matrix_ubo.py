"""Authored multi-UBO calibration: independently anchor each block by unique authored shape/size."""
import argparse,contextlib,io,json,tempfile,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,module_records
from tools.gt_volumetric_unity.compiled_reflection import reflect,paired
from tools.gt_volumetric_unity.authored_name_canary import name_table,blob_rows
from tools.gt_volumetric_unity.compiled_serialized_binding_join import serialized_members,decode
from tools.gt_volumetric_unity.compiled_matrix_storage_join import raw_storage
from tools.gt_volumetric_unity.authored_packed_shader_batch import admitted_editor,diagnostic
from tools.gt_volumetric_unity.byte_provenance import STAGES
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants

ARMS=(1,2,3,4)
PREFIX={0:0x04000000,4:0x08000000}

def spec(model,ordinal):
    stage="V" if model==0 else "F"
    stem=f"GTMulti{stage}{ordinal}"
    count=ordinal+1
    return dict(block=stem,matrix="_"+stem+"Matrix",biases=["_"+stem+"Bias"+str(j) for j in range(count)],size=64+16*count)

def specs(model,arm):
    return [spec(model,j) for j in range(arm if model==0 else 1)]

def fixture(i):
    arm=ARMS[i]
    s='Shader "Hidden/GTPackedBatch'+str(i)+'" {\nSubShader { Pass {\nZWrite Off Cull Off\nHLSLPROGRAM\n#pragma target 3.5\n#pragma vertex vert\n#pragma fragment frag\n#pragma only_renderers vulkan\n'
    for model in (0,4):
        ss=specs(model,arm)
        if i%2:ss=list(reversed(ss))
        for b in ss:
            s+="cbuffer "+b["block"]+" { column_major float4x4 "+b["matrix"]+"; "
            s+=" ".join("float4 "+x+";" for x in b["biases"])+" };\n"
    def expr(model):
        terms=[]
        for j,b in enumerate(specs(model,arm)):
            terms.append(f'{b["matrix"]}[{(j+1)%4}][{(j+2)%4}]')
            terms.extend(f"dot({x},float4(0.13,0.27,0.41,0.59))" for x in b["biases"])
        return "+".join(terms)
    s+="struct V { float4 p:POSITION; float2 uv:TEXCOORD0; };\nstruct F { float4 p:SV_POSITION; float2 uv:TEXCOORD0; };\n"
    s+="F vert(V v) { F o; o.p=v.p; o.uv=float2("+expr(0)+",v.uv.y); return o; }\n"
    s+="float4 frag(F f) : SV_Target { return float4("+expr(4)+",f.uv.x,f.uv.y,1.0); }\nENDHLSL\n} }\n}\n"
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
        for i,s in enumerate(FIXTURES):need(read(d/f"input-{i}.bytes",65536)==read(d/f"asset-{i}.bytes",65536)==s.encode(),"snapshot_drift")

def layout(q,b):
    u=q["types"][b["type"]]["members"]
    mats=[m for m in u if m.get("type")=="vec4" and m.get("array")==[4] and m.get("array_stride")==16 and m.get("matrix_stride") is None]
    vecs=[m for m in u if m.get("type")=="vec4" and not m.get("array")]
    return mats,vecs,len(u)

def reconcile(q,raw,serial,model,arm):
    """Do not select a reflected block by decoded packed word or serialized size.
    First use authored member count and total size, then corroborate all metadata."""
    ss=specs(model,arm);actual=q.get("ubos",[])
    need(len(actual)<=64,"ubo_bound")
    coords=[(x["set"],x["binding"]) for x in actual];need(len(set(coords))==len(coords),"coordinate_collision")
    out=[];claimed=[]
    for b in ss:
        n=len(b["biases"])
        hit=[]
        for u in actual:
            mats,vecs,total=layout(q,u)
            if u["block_size"]==b["size"] and len(mats)==1 and len(vecs)==n and total==n+1:hit.append((u,mats[0],vecs))
        r=dict(model=model,authored_block=b["block"],authored_size=b["size"],authored_bias_count=n,independent_block_matches=len(hit),
            coordinate=None,calibrated=False,status="missing_or_ambiguous_authored_layout")
        if len(hit)!=1:out.append(r);continue
        u,m,vs=hit[0];coord=(u["set"],u["binding"]);r["coordinate"]=list(coord)
        need(all(type(x) is int and 0<=x<=65535 for x in coord),"coordinate")
        r["reflected_matrix_offset"]=m["offset"];r["reflected_bias_offsets"]=sorted(x["offset"] for x in vs)
        rb=raw.get(coord,{});rm=rb.get(m["offset"])
        r["raw_matrix_storage_equal"]=bool(rm and rm["vec4_array4"])
        r["raw_matrix_load_count"]=len(rm["typed_constant_loads"]) if rm else 0
        r["raw_matrix_unresolved_load_count"]=rm["unresolved_member_loads"] if rm else 0
        r["raw_bias_storage_and_loads"]=sum(x["offset"] in rb and not rb[x["offset"]]["vec4_array4"] and bool(rb[x["offset"]]["typed_constant_loads"]) and not rb[x["offset"]]["unresolved_member_loads"] for x in vs)
        r["raw_offset_population_equal"]=set(rb)=={m["offset"],*(x["offset"] for x in vs)}
        r["serialized_matrix_population"]=len(serial.get(b["matrix"],[]))
        r["serialized_bias_population"]=[len(serial.get(x,[])) for x in b["biases"]]
        if r["serialized_matrix_population"]!=1 or r["serialized_bias_population"]!=[1]*n:
            r["status"]="serialized_name_unadmitted";out.append(r);continue
        sm=serial[b["matrix"]][0];sv=[serial[x][0] for x in b["biases"]]
        r["serialized_matrix_layout_equal"]=bool(sm["matrix"] and sm["type"]==0 and sm["dim"]==4 and sm["array_size"]==0 and sm["offset"]==m["offset"])
        r["serialized_bias_layout_equal"]=all(not x["matrix"] and x["type"]==0 and x["dim"]==4 and x["array_size"] in (0,1) for x in sv) and sorted(x["offset"] for x in sv)==r["reflected_bias_offsets"]
        r["serialized_block_size_name_equal"]=all(x["block"]==b["block"] and x["block_size"]==b["size"] for x in [sm,*sv])
        r["packed_words"]=[x["words"] for x in [sm,*sv]]
        r["stage_set_binding_relation_equal"]=coord[0]==1 and all(x["words"]==[PREFIX[model]+coord[0]*65536+coord[1]] for x in [sm,*sv])
        old=decode(sm["words"][0],model,"ubo") if len(sm["words"])==1 else None
        r["within_prior_domain"]=bool(old and old[0]==coord and old[1])
        r["calibrated"]=all((r["raw_matrix_storage_equal"],r["raw_matrix_load_count"]>0,r["raw_matrix_unresolved_load_count"]==0,
            r["raw_bias_storage_and_loads"]==n,r["raw_offset_population_equal"],r["serialized_matrix_layout_equal"],
            r["serialized_bias_layout_equal"],r["serialized_block_size_name_equal"],r["stage_set_binding_relation_equal"]))
        r["status"]="calibrated_authored_block" if r["calibrated"] else "metadata_or_raw_layout_unadmitted"
        if r["calibrated"]:claimed.append(coord)
        out.append(r)
    collisions=len(claimed)-len(set(claimed))
    if collisions or len(actual)!=len(ss):
        for r in out:
            if r["calibrated"]:r.update(calibrated=False,status="stage_population_or_collision_unadmitted")
    return dict(model=model,expected_ubo_population=len(ss),actual_ubo_population=len(actual),identity_collisions=collisions,blocks=out)

def stage_row(raw,q,serial,model,arm):
    return reconcile(q,raw_storage(raw),serial,model,arm)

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
    blocks=[b for r in rows for b in r["blocks"]]
    admitted=[b for b in blocks if b["calibrated"]]
    observed=sorted({(b["model"],*b["coordinate"]) for b in admitted})
    return dict(status="OBSERVED_AUTHORED_MULTI_MATRIX_UBO",run=a.run,source_free=True,accepted_shaders=4,
        source_snapshots_exact=24,stage_routes=24,validated_unique_modules=len(validated),pass_rows=out,
        expected_blocks=len(blocks),calibrated_blocks=len(admitted),observed_stage_set_binding=[list(x) for x in observed],
        all_expected_blocks_calibrated=len(admitted)==len(blocks),
        general_decoder_proven=False,original_binding_verified=False,runtime_parameter_semantics_verified=False,
        production=False,device=False,XAPK=False)


class Controls(unittest.TestCase):
    def f(self):
        q=dict(ubos=[],types={});raw={};serial={}
        for j in range(2):
            b=spec(0,j);coord=(1,j+1);key="_"+str(j)
            q["ubos"].append(dict(set=1,binding=j+1,block_size=b["size"],type=key))
            offsets=list(range(64,b["size"],16))
            q["types"][key]={"members":[dict(type="vec4",array=[4],array_stride=16,offset=0)]+[dict(type="vec4",offset=x) for x in offsets]}
            raw[coord]={0:dict(vec4_array4=True,typed_constant_loads=[(2,1)],unresolved_member_loads=0)}
            for x in offsets:raw[coord][x]=dict(vec4_array4=False,typed_constant_loads=[()],unresolved_member_loads=0)
            def sr(off,mat):return dict(matrix=mat,type=0,dim=4,array_size=0,offset=off,block=b["block"],block_size=b["size"],words=[0x04010000+j+1])
            serial[b["matrix"]]=[sr(0,True)]
            for name,x in zip(b["biases"],offsets,strict=True):serial[name]=[sr(x,False)]
        return q,raw,serial
    def runf(self,q,raw,s):return reconcile(q,raw,s,0,2)["blocks"]
    def test_two_blocks(self):
        q,r,s=self.f();rows=self.runf(q,r,s)
        self.assertTrue(all(x["calibrated"] for x in rows));self.assertEqual([x["within_prior_domain"] for x in rows],[True,False])
    def test_order_independent(self):
        q,r,s=self.f();q["ubos"].reverse();self.assertEqual([x["coordinate"] for x in self.runf(q,r,s)],[[1,1],[1,2]])
    def test_swapped_word(self):
        q,r,s=self.f();s[spec(0,0)["matrix"]][0]["words"]=[0x04010002];self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_wrong_stage(self):
        q,r,s=self.f();s[spec(0,0)["matrix"]][0]["words"]=[0x08010001];self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_missing_serial(self):
        q,r,s=self.f();s.pop(spec(0,0)["matrix"]);self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_matrix_flag(self):
        q,r,s=self.f();s[spec(0,0)["matrix"]][0]["matrix"]=False;self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_wrong_array_size(self):
        q,r,s=self.f();s[spec(0,0)["matrix"]][0]["array_size"]=2;self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_raw_mismatch(self):
        q,r,s=self.f();r[(1,1)][0]["vec4_array4"]=False;self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_missing_load(self):
        q,r,s=self.f();r[(1,1)][0]["typed_constant_loads"]=[];self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_bias_word(self):
        q,r,s=self.f();s[spec(0,0)["biases"][0]][0]["words"]=[0x04010002];self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_wrong_block_size(self):
        q,r,s=self.f();q["ubos"][0]["block_size"]=96;self.assertFalse(self.runf(q,r,s)[0]["calibrated"])
    def test_extra_block(self):
        q,r,s=self.f();q["ubos"].append(dict(q["ubos"][0],binding=5));self.assertFalse(any(x["calibrated"] for x in self.runf(q,r,s)))
    def test_fixtures(self):
        self.assertEqual([s.count("cbuffer ") for s in FIXTURES],[2,3,4,5])
        self.assertEqual(len(set(FIXTURES)),4)
        self.assertLess(FIXTURES[1].index("cbuffer GTMultiV1"),FIXTURES[1].index("cbuffer GTMultiV0"))

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true");ap.add_argument("--emit-shaders",type=Path)
    for k in ("private","project","decoder","output"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run");a=ap.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_MULTI_MATRIX_UBO_CONTROLS_PASS="+str(r.testsRun));return
    if a.emit_shaders:
        for i,s in enumerate(FIXTURES):
            with (a.emit_shaders/f"input-{i}.shader").open("x") as f:f.write(s)
        return
    d=diagnostic(a.private,a.run);print("GT_MULTI_MATRIX_UBO_EDITOR "+json.dumps(d,sort_keys=True))
    try:q=observe(a)
    except Exception as e:q=dict(status="INCONCLUSIVE_AUTHORED_MULTI_MATRIX_UBO",category=type(e).__name__,reason=str(e)[:120],editor=d,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_MULTI_MATRIX_UBO "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

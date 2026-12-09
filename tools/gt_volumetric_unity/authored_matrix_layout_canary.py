"""Source-free matrix layout observation. Shape/coordinate candidates, not runtime proof."""
import argparse, contextlib, io, json, tempfile, unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need, read, module_records
from tools.gt_volumetric_unity.compiled_reflection import reflect, paired, members
from tools.gt_volumetric_unity.authored_name_canary import name_table, blob_rows
from tools.gt_volumetric_unity.compiled_serialized_binding_join import serialized_members, decode
from tools.gt_volumetric_unity.authored_packed_shader_batch import admitted_editor, diagnostic
from tools.gt_volumetric_unity.byte_provenance import STAGES
from scripts.w1_recover_graphics_programs import decoded_platforms, records
from scripts.w1_recover_depth_passes import stage_variants

# Two square controls differing in major qualifier, then rectangular controls.
ARMS=(("column_major",4,4,False),("row_major",4,4,False),
      ("column_major",3,4,True),("row_major",4,3,True))
def names(model):
    s="V" if model==0 else "F"
    return "GTMatrix"+s, "_GTMatrix"+s+"Value", "_GTMatrix"+s+"Bias"

def fixture(i):
    major,rows,cols,reverse=ARMS[i]
    s='Shader "Hidden/GTPackedBatch'+str(i)+'" {\nSubShader { Pass {\nZWrite Off Cull Off\nHLSLPROGRAM\n#pragma target 3.5\n#pragma vertex vert\n#pragma fragment frag\n#pragma only_renderers vulkan\n'
    for model in (0,4):
        block,m,b=names(model)
        fields=[f"float4 {b};",f"{major} float{rows}x{cols} {m};"]
        if reverse:fields.reverse()
        s+=f"cbuffer {block} {{ "+ " ".join(fields)+" };\n"
    s+="struct V { float4 p : POSITION; float2 uv : TEXCOORD0; };\nstruct F { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };\n"
    def expr(model,inp):
        _,m,b=names(model)
        v=f"mul({m},{inp}{'.xyz' if cols==3 else ''})"
        if rows==3:v=f"float4({v},0.0)"
        return v+"+"+b
    s+="F vert(V v) { F o; o.p=v.p+0.01*("+expr(0,"v.p")+"); o.uv=v.uv; return o; }\n"
    s+="float4 frag(F f) : SV_Target { float4 q=float4(f.uv,0.31,0.67); return "+expr(4,"q")+"; }\nENDHLSL\n} }\n}\n"
    return s
FIXTURES=tuple(fixture(i) for i in range(4))

def snapshots(p):
    root=p/"batch-snapshots"
    need(root.is_dir() and not root.is_symlink() and {x.name for x in root.iterdir()}==set(STAGES),"snapshot_population")
    for stage in STAGES:
        d=root/stage
        need(d.is_dir() and not d.is_symlink(),"snapshot_directory")
        expected={"complete"}|{f"{kind}-{i}.bytes" for i in range(4) for kind in ("input","asset")}
        need({x.name for x in d.iterdir()}==expected and read(d/"complete",32)==b"complete","snapshot_members")
        for i,s in enumerate(FIXTURES):
            need(read(d/f"input-{i}.bytes",65536)==read(d/f"asset-{i}.bytes",65536)==s.encode(),"snapshot_drift")

def shape(t):
    # SPIRV-Cross matCxR spelling; retain direct vs transposed separately.
    if t in ("mat2","mat3","mat4"):return (int(t[-1]),int(t[-1]))
    if isinstance(t,str) and len(t)==6 and t[:3]=="mat" and t[3] in "234" and t[4]=="x" and t[5] in "234":
        return int(t[3]),int(t[5])
    return None

def layout_row(model,arm,serial,q):
    block,m,b=names(model)
    major,rows,cols,reverse=arm
    # The only active reflected block is independently anchored by the single
    # stage-specific authored cbuffer, not by a decoded packed coordinate.
    ubos=q.get("ubos",[])
    need(len(ubos)==1,"stage_ubo_population")
    u=ubos[0]; coord=(u["set"],u["binding"])
    need(all(type(x) is int and 0<=x<=65535 for x in coord),"coordinate")
    rr,_=members(q);actual=[v for vv in rr.values() for v in vv]
    need(len(actual)>0 and len(actual)<=64,"member_population")
    out=dict(model=model,authored_major=major,authored_rows=rows,authored_columns=cols,
             reversed_declaration=reverse,reflected_coordinate=list(coord),
             reflected_block_size=u.get("block_size"),reflected_members=len(actual),rows=[])
    for role,n in (("matrix",m),("bias",b)):
        sr=serial.get(n,[])
        row=dict(role=role,serialized_population=len(sr),match="missing" if not sr else "ambiguous")
        if len(sr)!=1:
            out["rows"].append(row);continue
        s=sr[0]
        need(s["block"]==block,"serialized_block_name")
        row.update(serialized={k:s[k] for k in ("offset","type","dim","array_size","matrix","block_size")},
                   words=s["words"],block_size_equal=s["block_size"]==u.get("block_size"))
        d=decode(s["words"][0],model,"ubo") if len(s["words"])==1 else None
        row["word_coordinate_equal"]=bool(d is not None and d[0]==coord)
        row["word_in_prior_domain"]=bool(d is not None and d[1])
        hits=[v for v in actual if v["offset"]==s["offset"] and tuple(v["descriptor"])==coord]
        row["offset_candidates"]=len(hits)
        row["match"]="missing_offset" if not hits else "ambiguous_offset" if len(hits)!=1 else "unique_offset"
        if len(hits)==1:
            a=hits[0];row["reflection"]={k:a[k] for k in ("type","offset","array","array_stride","matrix_stride","row_major")}
            dims=shape(a["type"])
            if role=="matrix":
                row["shape_relation"]=("square" if rows==cols else "direct") if dims==(cols,rows) else "transposed" if dims==(rows,cols) else "other"
                row["matrix_layout_candidate"]=bool(s["matrix"] and s["type"]==0 and s["array_size"] in (0,1)
                    and s["dim"] in (rows,cols) and dims in ((cols,rows),(rows,cols))
                    and not a["array"] and type(a["matrix_stride"]) is int and a["matrix_stride"]>0
                    and row["block_size_equal"] and row["word_coordinate_equal"])
            else:
                row["vec4_control"]=bool(not s["matrix"] and s["type"]==0 and s["dim"]==4
                    and s["array_size"] in (0,1) and a["type"]=="vec4" and not a["array"]
                    and row["block_size_equal"] and row["word_coordinate_equal"])
        out["rows"].append(row)
    # Do not admit two serialized names as the same reflected member.
    joined=[r["reflection"]["offset"] for r in out["rows"] if r["match"]=="unique_offset"]
    out["offset_collision"]=len(joined)!=len(set(joined))
    if out["offset_collision"]:
        for row in out["rows"]:
            if row["role"]=="matrix":row["matrix_layout_candidate"]=False
            if row["role"]=="bias":row["vec4_control"]=False
    return out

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
                    row=layout_row(model,arm,serialized_members(prog,nt),unique[raw])
                    if join is None:join=row
                    else:need(join==row,"route_drift")
                    b=blob_rows(entries,prog,bucket,j);need(b is not None,"parameter_blob")
                    routes.append(dict(bucket=bucket,index=j,blob_counts=[sum(map(len,x.values())) for x in b]))
                need(len(unique)==1 and join is not None,"unique_stage")
                refs.append(next(iter(unique.values())))
                stages.append(dict(scope="combined_vertex_table" if model==4 and not f else "stage",routes=routes,**join))
            pair=paired(*refs);need(pair["matched"] and pair["fragment_inputs"]>0,"paired_interface")
            out.append(dict(ordinal=i,stages=stages,paired_interface=pair))
    rows=[r for p in out for s in p["stages"] for r in s["rows"]]
    need(len(rows)==16,"row_population")
    return dict(status="OBSERVED_AUTHORED_MATRIX_LAYOUT",run=a.run,source_free=True,accepted_shaders=4,
                source_snapshots_exact=24,stage_routes=24,validated_unique_modules=len(validated),pass_rows=out,
                matrix_rows=8,unique_matrix_layout_candidates=sum(r.get("matrix_layout_candidate",False) for r in rows),
                vector_controls_equal=sum(r.get("vec4_control",False) for r in rows),
                general_matrix_decoder_proven=False,original_binding_verified=False,runtime_parameter_semantics_verified=False,
                production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def f(self):
        block,m,b=names(0)
        q=dict(ubos=[dict(name="anon",type="_1",set=1,binding=1,block_size=80)],
               types={"_1":{"members":[dict(name="x",type="vec4",offset=0),
                                          dict(name="y",type="mat4",offset=16,matrix_stride=16,row_major=True)]}})
        def r(off,matrix):return dict(offset=off,type=0,dim=4,array_size=0,matrix=matrix,block=block,block_size=80,words=[0x04010001])
        return {m:[r(16,True)],b:[r(0,False)]},q
    def test_square(self):
        s,q=self.f();r=layout_row(0,ARMS[0],s,q)
        self.assertTrue(r["rows"][0]["matrix_layout_candidate"]);self.assertTrue(r["rows"][1]["vec4_control"])
    def test_wrong_offset(self):
        s,q=self.f();s[names(0)[1]][0]["offset"]=32
        self.assertEqual(layout_row(0,ARMS[0],s,q)["rows"][0]["match"],"missing_offset")
    def test_wrong_word(self):
        s,q=self.f();s[names(0)[1]][0]["words"]=[0x08010001]
        self.assertFalse(layout_row(0,ARMS[0],s,q)["rows"][0]["matrix_layout_candidate"])
    def test_wrong_block_size(self):
        s,q=self.f();s[names(0)[1]][0]["block_size"]=96
        self.assertFalse(layout_row(0,ARMS[0],s,q)["rows"][0]["matrix_layout_candidate"])
    def test_duplicate_name(self):
        s,q=self.f();s[names(0)[1]]*=2
        self.assertEqual(layout_row(0,ARMS[0],s,q)["rows"][0]["match"],"ambiguous")
    def test_missing_name(self):
        s,q=self.f();s.pop(names(0)[1])
        self.assertEqual(layout_row(0,ARMS[0],s,q)["rows"][0]["match"],"missing")
    def test_missing_stride(self):
        s,q=self.f();q["types"]["_1"]["members"][1].pop("matrix_stride")
        self.assertFalse(layout_row(0,ARMS[0],s,q)["rows"][0]["matrix_layout_candidate"])
    def test_vector_array_not_matrix(self):
        s,q=self.f();q["types"]["_1"]["members"][1].update(type="vec4",array=[4])
        self.assertFalse(layout_row(0,ARMS[0],s,q)["rows"][0]["matrix_layout_candidate"])
    def test_rectangular_shape(self):
        s,q=self.f();q["types"]["_1"]["members"][1]["type"]="mat4x3"
        self.assertEqual(layout_row(0,ARMS[2],s,q)["rows"][0]["shape_relation"],"direct")
        q["types"]["_1"]["members"][1]["type"]="mat3x4"
        self.assertEqual(layout_row(0,ARMS[2],s,q)["rows"][0]["shape_relation"],"transposed")
    def test_collision(self):
        s,q=self.f();s[names(0)[2]][0]["offset"]=16
        self.assertTrue(layout_row(0,ARMS[0],s,q)["offset_collision"])
        self.assertFalse(layout_row(0,ARMS[0],s,q)["rows"][0]["matrix_layout_candidate"])
    def test_ambiguous_offset(self):
        s,q=self.f();q["types"]["_1"]["members"].append(dict(name="z",type="mat4",offset=16,matrix_stride=16))
        self.assertEqual(layout_row(0,ARMS[0],s,q)["rows"][0]["match"],"ambiguous_offset")
    def test_fixtures(self):
        self.assertEqual(len(set(FIXTURES)),4)
        for i,s in enumerate(FIXTURES):
            self.assertIn(f"Hidden/GTPackedBatch{i}",s);self.assertEqual(s.count("HLSLPROGRAM"),1)
            self.assertEqual(s.count("mul("),2)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true");ap.add_argument("--emit-shaders",type=Path)
    for k in ("private","project","decoder","output"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run");a=ap.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_MATRIX_LAYOUT_CONTROLS_PASS="+str(r.testsRun));return
    if a.emit_shaders:
        for i,s in enumerate(FIXTURES):
            with (a.emit_shaders/f"input-{i}.shader").open("x") as f:f.write(s)
        return
    d=diagnostic(a.private,a.run);print("GT_MATRIX_LAYOUT_EDITOR "+json.dumps(d,sort_keys=True))
    try:q=observe(a)
    except Exception as e:q=dict(status="INCONCLUSIVE_AUTHORED_MATRIX_LAYOUT",category=type(e).__name__,reason=str(e)[:120],editor=d,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_MATRIX_LAYOUT "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

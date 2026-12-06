"""Calibrate combined Unity Vulkan numeric parameter metadata with distinct
authored vertex-only, fragment-only and shared globals; compare exact original
numeric names and supported scalar/vector/matrix dimensions. This is not
GPU uniform delivery, actual runtime values, or a visual repair proof.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_black_inputs as black
from tools.white_mesh_batch import wm01_skybox_binding_drift as binding
from scripts.t3_spirv_interface_name_drift import read_reflection

ROOT=binding.ROOT;need=binding.need
CONTROL={
    "_Wm01NumVScalar":("vertex","float"),
    "_Wm01NumVMatrix":("vertex","mat4"),
    "_Wm01NumFScalar":("fragment","float"),
    "_Wm01NumFPair":("fragment","vec2"),
    "_Wm01NumFTriple":("fragment","vec3"),
    "_Wm01NumShared":("shared","vec4"),
}
DECL="""float _Wm01NumVScalar;
float4x4 _Wm01NumVMatrix;
float _Wm01NumFScalar;
float2 _Wm01NumFPair;
float3 _Wm01NumFTriple;
float4 _Wm01NumShared;
"""
OLD_SOURCE=binding.varying_binding_source

def history():
    black.history()
    r=binding.native.load(Path("clients/WHITE_MESH/actual-47625556911.json"));q=r["observation"]
    need(r["run_id"]==47625556911 and r["conclusion"]=="success" and q["status"]=="OBSERVED_SKYBOX_BLACK_INPUT_CONTRACT")
    need(q["metadata_comparison"]["fragment"]==[] and len(q["metadata_comparison"]["vertex"])==3 and all(x["counts"]["metadata_numeric_rows"]==45 for x in q["metadata_comparison"]["vertex"]))
    r2=binding.native.load(Path("clients/WHITE_MESH/actual-47641458739-attempt2.json"));v=r2["observation"]
    need(r2["run_id"]==47641458739 and r2["run_attempt"]==2 and r2["job_id"]==146061832857 and r2["head_sha"]=="dbb51ccde915c9876054aff604f22f0286cb61ef" and r2["conclusion"]=="success")
    need(v["status"]=="OBSERVED_SKYBOX_NUMERIC_CANDIDATE_ANDROID" and v["textures_only_rollback_exact"] is v["combined_repeat_exact"] is v["numeric_restore_exact"] is True)
    need(all(x["finite_both_pixels"]==1536 and x["finite_changed_pixels"]==x["new_finite_nonblack_pixels"]==0 for x in v["numeric_candidate_contrasts"].values()))
    return q

def add_control(raw):
    text=raw.decode()
    def once(a,b):
        nonlocal text
        need(text.count(a)==1);text=text.replace(a,b,1)
    need(all(n not in text for n in CONTROL))
    once("struct V {",DECL+"struct V {")
    once("o.pos=p;","o.pos=mul(_Wm01NumVMatrix,p)+_Wm01NumShared+float4(_Wm01NumVScalar,0,0,0);")
    once("+ _CalCube.Sample(sampler_CalCube,uv)*0.5;","+ _CalCube.Sample(sampler_CalCube,uv)*0.5\n      + float4(_Wm01NumFPair,_Wm01NumFScalar,0) + float4(_Wm01NumFTriple,0) + _Wm01NumShared;")
    return text.encode()

def numeric_control(schema):
    return add_control(OLD_SOURCE(schema))

def tables_for(label):
    import UnityPy
    p=binding.native.load(ROOT/"input.json");r=binding.native.load(ROOT/"compiler-receipt.json")
    row=next(x for x in r["rows"] if x["label"]==label)
    data=(ROOT/label/"wm01-skybox").read_bytes()
    need(p["run_id"]==r["run_id"] and row["built"] is True and row["shader_errors"]==0 and binding.native.sha(data)==row["bundle_sha256"] and 0<len(data)<=16*1024**2)
    env=UnityPy.load(data);sh=[x for x in env.objects if x.type.name=="Shader"];need(len(sh)==1)
    tree=sh[0].read_typetree();sp=tree["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]
    (platform,segments),=list(binding.native.pair.prior.decoded_platforms(tree));need(platform==18)
    return black.metadata_inventory(sp,binding.native.pair.prior.records(segments))

def calibrate(tables):
    # Combined-table hypothesis: actual vertex parameter variants contain
    # all six known stage-distinct globals; fragment table is absent.
    # Otherwise retain a negative calibration, not a missing-fragment claim.
    q=dict(vertex_tables=len(tables["vertex"]),fragment_tables=len(tables["fragment"]),rows=[],combined_calibrated=False)
    mapping={}
    for side,ts in tables.items():
        for table,nested in ts:
            counts=Counter();shapes={}
            for name,(stage,typ) in CONTROL.items():
                matches=table.get(name,[])
                counts[stage+"_expected"]+=1
                if len(matches)!=1:
                    counts[stage+("_ambiguous" if matches else "_missing")]+=1;continue
                block,shape,offset=matches[0]
                counts[stage+"_unique"]+=1
                shapes[name]=tuple(shape)
            q["rows"].append(dict(table_side=side,counts=dict(counts),metadata_numeric_rows=sum(map(len,table.values())),metadata_nested_rows=nested))
            if side=="vertex" and len(shapes)==len(CONTROL):
                m={}
                for name,shape in shapes.items():
                    typ=CONTROL[name][1]
                    if typ in m:need(m[typ]==shape)
                    m[typ]=shape
                if mapping:need(mapping==m)
                mapping=m
    q["combined_calibrated"]=bool(tables["vertex"]) and not tables["fragment"] and all(x["counts"].get(k+"_unique",0)==n for x in q["rows"] for k,n in (("vertex",2),("fragment",3),("shared",1))) and len(mapping)==5
    if q["combined_calibrated"]:
        # Raw enum/array convention calibrated from actual authored controls.
        need(len(set(mapping.values()))==5)
        q["calibrated_supported_shapes"]=len(mapping)
    return q,mapping if q["combined_calibrated"] else {}

def compare(original,table,saved,mapping):
    source,nested=black.member_inventory(original);target,tn=table
    groups={}
    for n,rows in source.items():
        cls=black.classification(n,saved)
        if cls=="generated_padding":continue
        c=groups.setdefault(cls,Counter());c["source_named_rows"]+=len(rows)
        found=target.get(n,[])
        if len(rows)!=1 or len(found)>1:c["ambiguous_rows"]+=len(rows);continue
        if not found:c["absent_rows"]+=1;continue
        x=rows[0];block,shape,offset=found[0];c["unique_name_match"]+=1
        c["offset_exact"]+=offset==x["offset"];c["block_name_exact"]+=block==x["block"]
        # Mapping is limited to authored nonarray types. Matrix strides and
        # orientation are not represented by the metadata shape tuple.
        if x["array"] or x["type"] not in mapping:
            c["shape_unproved"]+=1;continue
        c["calibrated_shape_compared"]+=1
        c["calibrated_shape_exact"]+=tuple(shape)==mapping[x["type"]]
        c["calibrated_shape_mismatch"]+=tuple(shape)!=mapping[x["type"]]
    return dict(groups={k:dict(v) for k,v in groups.items()},source_nested_rows_unproved=nested,metadata_nested_rows_unproved=tn)

def verify_numeric(a,o):
    old=history();layout=binding.native.load(a.layout)
    need(layout["status"]=="OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT" and layout["all_named_image_graphs_exact"] is True and layout["varying_semantics"]["same_cross_stage_identity_map"] is True)
    p=binding.native.load(ROOT/"input.json");need(p["run_id"]==a.run_id)
    need(numeric_control(p["varying_schema"])==(ROOT/"binding_control.shader").read_bytes())
    o["phase"]="combined_authored_calibration";q,mapping=calibrate(tables_for("binding_control"));o["authored_calibration"]=q
    source=tables_for("raw_default");saved={x["name"] for x in p["colors"]+p["floats"]};need(len(saved)==26)
    refs={side:read_reflection(ROOT/"compiler-baseline"/(suf+".spv")) for side,suf in (("vertex","vert"),("fragment","frag"))}
    need({side:black.compare_metadata(refs[side],source[side],saved) for side in refs}==old["metadata_comparison"])
    o["phase"]="combined_original_comparison"
    o["combined_source_table_comparisons"]={side:[compare(ref,table,saved,mapping) for table in source["vertex"]] for side,ref in refs.items()}
    o["source_vertex_tables"]=len(source["vertex"]);o["source_fragment_tables"]=len(source["fragment"])
    o["cross_stage_combined_name_comparison_calibrated"]=q["combined_calibrated"]
    o.update(status="OBSERVED_SKYBOX_COMBINED_NUMERIC_METADATA",phase="complete",measurement_complete=True,actual_uniform_delivery_verified=False,actual_numeric_values_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify","numeric"))
    for k in ("manifest","stage-receipt","decoder","layout","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            history();original=binding.varying_binding_source;binding.varying_binding_source=numeric_control
            try:
                if a.mode=="stage":binding.stage(a,o)
                elif a.mode=="verify":binding.verify(a,o)
                else:verify_numeric(a,o)
            finally:binding.varying_binding_source=original
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=binding.prev.safe_error(e),failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_COMBINED_NUMERIC_METADATA "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_SKYBOX_BINDING_AUDIT","OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT","OBSERVED_SKYBOX_COMBINED_NUMERIC_METADATA") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_authored_source(self):
        raw=b'struct V { }; o.pos=p; + _CalCube.Sample(sampler_CalCube,uv)*0.5;'
        text=add_control(raw).decode();self.assertTrue(all(text.count(n)>=2 for n in CONTROL))
        with self.assertRaises(ValueError):add_control(raw+raw)
    def test_combined_calibration(self):
        shapes={"float":(0,1,1,False,0),"vec2":(0,1,2,False,0),"vec3":(0,1,3,False,0),"vec4":(0,1,4,False,0),"mat4":(0,4,4,True,0)}
        table={n:[("global",shapes[t],16*i)] for i,(n,(_,t)) in enumerate(CONTROL.items())}
        q,m=calibrate({"vertex":[(table,0)]*3,"fragment":[]});self.assertTrue(q["combined_calibrated"]);self.assertEqual(m,shapes)
        q,m=calibrate({"vertex":[(table,0)],"fragment":[({},0)]});self.assertFalse(q["combined_calibrated"]);self.assertEqual(m,{})
    def test_missing_name_and_shape(self):
        ref=dict(ubos=[dict(name="B",type="_1")],types={"_1":dict(members=[dict(name="color",type="vec4",offset=0),dict(name="unknown",type="float",offset=16)])})
        q=compare(ref,({"color":[("B",(0,1,4,False,0),0)]},0),{"color"},{"vec4":(0,1,4,False,0)})
        self.assertEqual(q["groups"]["saved_material"]["calibrated_shape_exact"],1);self.assertEqual(q["groups"]["unresolved_owner"]["absent_rows"],1)
if __name__=="__main__":raise SystemExit(main())

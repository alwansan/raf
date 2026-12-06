"""Actual black-sky input census; no injected values or inferred asset bindings.
Compare named numeric layouts independently of image-graph calibration.
Aggregate-only evidence: never emit source names, offsets, values or programs.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_binding_drift as binding
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.w1_recover_depth_passes import stage_variants

ROOT=binding.ROOT
need=binding.need
# Only fixed documented Unity engine symbols are classified as known engine inputs.
ENGINE=set(("unity_ObjectToWorld unity_WorldToObject unity_MatrixVP unity_MatrixV unity_MatrixInvV unity_MatrixInvP unity_MatrixInvVP glstate_matrix_projection unity_CameraProjection unity_CameraInvProjection unity_CameraWorldClipPlanes _WorldSpaceCameraPos _ProjectionParams _ScreenParams _ZBufferParams unity_OrthoParams _Time _SinTime _CosTime unity_DeltaTime _WorldSpaceLightPos0 _LightColor0 unity_AmbientSky unity_AmbientEquator unity_AmbientGround UNITY_LIGHTMODEL_AMBIENT unity_FogColor unity_FogParams unity_SHAr unity_SHAg unity_SHAb unity_SHBr unity_SHBg unity_SHBb unity_SHC unity_SpecCube0 unity_SpecCube1 unity_SpecCube0_HDR unity_SpecCube1_HDR unity_ProbesOcclusion").split())
PADDING=re.compile(r"(?:gt_(?:vs|fs)_)?(?:raft921_cb[0-9]+_(?:pad[0-9]+|Globals|type[0-9]+)|gt_[A-Za-z_]\w*_pad[0-9]+|gt_struct_pad[0-9]+)$")

def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47624025485.json").read_text());q=r["observation"]
    need(r["run_id"]==47624025485 and r["job_id"]==146001296836 and r["head_sha"]=="866cbc56e5c871cf5eed016d0f7f4e8a850bfb7f" and r["conclusion"]=="success")
    need(q["actual_guest_renderer"] is q["clear_control_exact"] is q["authored_sky_controls_exact"] is q["custom_cube_positive_control_exact"] is q["clean_exit"] is True)
    need(q["source_finite_pixels"]==1528 and q["source_both_clear_baselines_changed_pixels"]==1536 and sum(x["exact_black"] for x in q["sky_rows"]["source"])==1528)
    need(all(x==0 for x in q["probe_contrast"]["authored_b"].values()))
    return q

def classification(name,saved):
    if name in saved:return "saved_material"
    if name in ENGINE:return "known_engine_symbol"
    if PADDING.fullmatch(name):return "generated_padding"
    return "unresolved_owner"

def member_inventory(ref):
    """Top-level named, numeric reflected members; nested structs separately
    classified as unsupported rather than silently flattening an unknown layout."""
    types=ref.get("types",{});out={};nested=0
    for u in ref.get("ubos",[]):
        t=types[u["type"]];need(type(u.get("name")) is str and type(t.get("members")) is list)
        for m in t["members"]:
            n=m["name"];need(type(n) is str and type(m["offset"]) is int and m["offset"]>=0)
            if m["type"] in types:nested+=1;continue
            row=dict(block=u["name"],name=n,type=m["type"],offset=m["offset"],array=m.get("array",[]),matrix_stride=m.get("matrix_stride"),array_stride=m.get("array_stride"),row_major=m.get("row_major",False))
            out.setdefault(n,[]).append(row)
    return out,nested

def signature(row):
    return (row["type"],tuple(row["array"]),row["matrix_stride"],row["array_stride"],row["row_major"])

def compare_members(old,new,saved):
    a,an=member_inventory(old);b,bn=member_inventory(new)
    counts=Counter();groups={}
    for n,rows in a.items():
        k=classification(n,saved);g=groups.setdefault(k,Counter())
        counts["original_rows"]+=len(rows);g["original_rows"]+=len(rows)
        matches=b.get(n,[])
        if len(rows)!=1 or len(matches)>1:
            counts["ambiguous_name_rows"]+=len(rows);g["ambiguous_name_rows"]+=len(rows);continue
        if not matches:
            counts["missing_reflected_name"]+=1;g["missing_reflected_name"]+=1;continue
        counts["unique_name_matches"]+=1;g["unique_name_matches"]+=1
        x,y=rows[0],matches[0]
        for label,ok in (("numeric_shape_exact",signature(x)==signature(y)),("offset_exact",x["offset"]==y["offset"]),("block_name_exact",x["block"]==y["block"])):
            counts[label]+=ok;g[label]+=ok
    counts["actual_rows"]=sum(map(len,b.values()));counts["actual_only_name_rows"]=sum(len(v) for n,v in b.items() if n not in a)
    counts["original_nested_rows_unproved"]=an;counts["actual_nested_rows_unproved"]=bn
    return dict(counts=counts,ownership_groups=groups)

def metadata_inventory(p,entries):
    """Collect names and shapes from actual Unity common + variant metadata.
    Preserve block identity and distinguish duplicated rows. No packing
    assumptions or name-from-index guesses."""
    names=original_name_registry(p["m_NameIndices"]);result={}
    for side,field in (("vertex","progVertex"),("fragment","progFragment")):
        prog=p[field];tables=[]
        for bucket,ordinal,row in stage_variants(prog):
            common=prog["m_CommonParameters"];d={}
            ix=prog["m_ParameterBlobIndices"][bucket][ordinal]
            need(type(ix) is int and 0<=ix<len(entries))
            parse_parameter_blob(entries[ix][1],private_layout=d)
            found={}
            def add(block,n,shape,offset):
                need(type(n) is str and type(offset) is int and offset>=0)
                found.setdefault(n,[]).append((block,shape,offset))
            nested=0
            for g in d["groups"]:
                nested+=len(g["structs"])
                for m in g["members"]:
                    add(g["name"],m["name"],(m["type"],m["rows"],m["columns"],m["matrix"],m["array_size"]),m["index"])
            for cb in common["m_ConstantBuffers"]:
                block=names[cb["m_NameIndex"]];nested+=len(cb["m_StructParams"])
                for field2,mat in (("m_VectorParams",False),("m_MatrixParams",True)):
                    for m in cb[field2]:
                        add(block,names[m["m_NameIndex"]],(m["m_Type"],m["m_RowCount"] if mat else 1,4 if mat else m["m_Dim"],mat,m["m_ArraySize"]),m["m_Index"])
            tables.append((found,nested))
        result[side]=tables
    return result

def compare_metadata(ref,tables,saved):
    a,nested=member_inventory(ref);rows=[]
    for table,extra in tables:
        c=Counter();groups={}
        for n,source in a.items():
            k=classification(n,saved);g=groups.setdefault(k,Counter())
            if k=="generated_padding":continue
            c["original_named_rows"]+=len(source);g["original_named_rows"]+=len(source)
            found=table.get(n,[])
            if len(source)!=1 or len(found)>1:c["ambiguous"]+=len(source);g["ambiguous"]+=len(source);continue
            if not found:c["absent"]+=1;g["absent"]+=1;continue
            c["name_present"]+=1;g["name_present"]+=1
            block,shape,offset=found[0]
            c["block_name_exact"]+=block==source[0]["block"];c["offset_exact"]+=offset==source[0]["offset"]
            g["block_name_exact"]+=block==source[0]["block"];g["offset_exact"]+=offset==source[0]["offset"]
        c["metadata_numeric_rows"]=sum(map(len,table.values()));c["metadata_nested_rows_unproved"]=extra
        rows.append(dict(counts=c,ownership_groups=groups))
    return rows

def verify(a,o):
    import UnityPy
    history();v=json.loads(a.layout.read_text());packet=binding.native.load(ROOT/"input.json")
    need(v["all_named_image_graphs_exact"] is True and v["material"]["colors_exact"]==6 and v["material"]["floats_exact"]==20 and v["varying_semantics"]["same_cross_stage_identity_map"] is True and packet["run_id"]==a.run_id)
    saved={x["name"] for x in packet["colors"]+packet["floats"]};need(len(saved)==26)
    o["phase"]="reflection_inventory";old={};new={};result={}
    for model,side,suffix in ((0,"vertex","vert"),(4,"fragment","frag")):
        old[side]=read_reflection(ROOT/"compiler-baseline"/(suffix+".spv"))
        new[side]=read_reflection(binding.stage_binary(ROOT/"audit-raw_default",model))
        result[side]=compare_members(old[side],new[side],saved)
    o["reflection_comparison"]=result
    original_images=old["fragment"].get("separate_images",[]);need(len(original_images)==5 and len({x["name"] for x in original_images})==5)
    o["original_image_input_roles"]={k:dict(v) for k,v in image_roles(original_images,saved).items()}
    o["material_saved_texture_count"]=0
    o["phase"]="unity_numeric_metadata"
    data=(ROOT/"raw_default/wm01-skybox").read_bytes()
    r=binding.native.load(ROOT/"compiler-receipt.json");row=next(x for x in r["rows"] if x["label"]=="raw_default")
    need(binding.native.sha(data)==row["bundle_sha256"] and 0<len(data)<=16*1024**2)
    env=UnityPy.load(data);sh=[x for x in env.objects if x.type.name=="Shader"];need(len(sh)==1)
    tree=sh[0].read_typetree();p=tree["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]
    (platform,segments),=list(binding.native.pair.prior.decoded_platforms(tree));need(platform==18)
    tables=metadata_inventory(p,binding.native.pair.prior.records(segments))
    o["metadata_comparison"]={side:compare_metadata(old[side],tables[side],saved) for side in old}
    o.update(status="OBSERVED_SKYBOX_BLACK_INPUT_CONTRACT",phase="complete",measurement_complete=True,actual_runtime_input_values_verified=False,original_texture_ownership_verified=False,black_sky_root_cause_verified=False)

def image_roles(images,saved):
    groups={}
    for x in images:
        k=classification(x["name"],saved)
        typ=x["type"];need(typ in ("texture2D","texture3D","textureCube","texture2DArray","textureCubeArray","texture1D"))
        groups.setdefault(k,Counter())[typ]+=1
    return groups

def main():
    p=argparse.ArgumentParser();p.add_argument("--layout",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_BLACK_INPUTS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_numeric_comparison(self):
        def ref(rows):return dict(ubos=[dict(name="Buffer",type="_1")],types={"_1":dict(members=rows)})
        a=ref([dict(name="test_color",type="vec4",offset=0),dict(name="_Time",type="vec4",offset=16),dict(name="unresolved",type="vec2",offset=32)])
        b=ref([dict(name="test_color",type="vec4",offset=16),dict(name="_Time",type="vec4",offset=0)])
        q=compare_members(a,b,{"test_color"})
        self.assertEqual(q["counts"]["unique_name_matches"],2);self.assertEqual(q["counts"]["numeric_shape_exact"],2)
        self.assertEqual(q["counts"]["offset_exact"],0);self.assertEqual(q["ownership_groups"]["unresolved_owner"]["missing_reflected_name"],1)
        self.assertNotIn("test_color",json.dumps(q))
    def test_ownership(self):
        self.assertEqual(classification("unity_ObjectToWorld",set()),"known_engine_symbol")
        self.assertEqual(classification("unity_unknown",set()),"unresolved_owner")
        self.assertEqual(classification("raft921_cb2_pad0",set()),"generated_padding")
        self.assertEqual(image_roles([dict(name="private_tex",type="texture2D")],set()),{"unresolved_owner":{"texture2D":1}})
    def test_metadata_no_ambiguous_admission(self):
        ref=dict(ubos=[dict(name="B",type="_1")],types={"_1":dict(members=[dict(name="_Time",type="vec4",offset=0)])})
        rows=compare_metadata(ref,[({"_Time":[("B",(),0),("B",(),0)]},0)],set())
        self.assertEqual(rows[0]["counts"]["ambiguous"],1);self.assertEqual(rows[0]["counts"]["name_present"],0)
if __name__=="__main__":raise SystemExit(main())

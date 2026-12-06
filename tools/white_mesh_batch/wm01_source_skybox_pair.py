"""Recover the exact original skybox shader pair, not a substitute sky shader.

The source Material has 26 saved numeric/color rows but zero ShaderLab
properties. Check actual merged named constant-buffer bindings and body
references before deciding whether any saved rows participate. No source
programs, material names/values or private paths published.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_original_skybox_provenance as prior
from tools.white_mesh_batch import wm01_direct_multi_parameters as param
from tools.white_mesh_batch import wm01_direct_multi_pair_compose as compose
from tools.white_mesh_batch import wm01_direct_multi_pinned_varyings as pinned
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.w1_recover_graphics_programs import translate
need=prior.need
def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47612508090.json").read_text());q=r["observation"]
    need(r["run_id"]==47612508090 and r["job_id"]==145965144031 and r["head_sha"]=="6b8516d031808ffb2c8bbec517e56fc38b7b30ec" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_ORIGINAL_SKYBOX_REFLECTION_PROVENANCE" and q["source_owners_rehashed"] is True and q["legacy_and_bc6h_descriptor_contracts_exact"] is True and q["exact_cubemap_edge_role"]=="m_GeneratedSkyboxReflection" and q["custom_reflection_pointer_null"] is True)
    need(q["skybox_routes"]["exact_source_pairs"]==q["skybox_routes"]["linked_source_pairs"]==1 and q["skybox_routes"]["distinct_linked_stage_programs"]==2)
    need(q["skybox_material"]["shader_properties"]==q["skybox_material"]["saved_keyword_count"]==0)
    return q
def exact_stages(tree):
    parsed=tree["m_ParsedForm"];need(len(parsed["m_SubShaders"])==1)
    passes=parsed["m_SubShaders"][0]["m_Passes"];need(len(passes)==1 and passes[0]["m_Type"]==0)
    p=passes[0];tables=[prior.records(s) for platform,s in prior.decoded_platforms(tree) if platform==4];need(len(tables)==1)
    table=tables[0];rows=[]
    for stage,field in ((1,"progVertex"),(0,"progFragment")):
        prog=p[field];variants=prior.stage_variants(prog);need(len(variants)==1)
        bucket,ordinal,meta=variants[0];k=(bucket,prior.variant_key(meta))
        need(type(bucket) is int and 0<=bucket<len(prog["m_ParameterBlobIndices"]) and 0<=ordinal<len(prog["m_ParameterBlobIndices"][bucket]))
        idx=prog["m_ParameterBlobIndices"][bucket][ordinal];need(type(idx) is int and 0<=idx<len(table))
        raw,_=prior.linked_program(meta,table,stage);need(0<len(raw)<=1024**2)
        rows.append((k,dict(ident=(stage,hashlib.sha256(raw).hexdigest()),parameter_index=idx),raw))
    need(rows[0][0]==rows[1][0]);return p,table,rows
def without_cb(source):
    spans=[]
    for m in re.finditer(r"\bcbuffer\s+\w+\s*(?::[^{}]+)?\s*\{",source):
        at=m.end();depth=1
        while at<len(source) and depth:
            depth+=(source[at]=="{")-(source[at]=="}");at+=1
        need(depth==0);spans.append((m.start(),at))
    for a,b in reversed(spans):source=source[:a]+" "+source[b:]
    return source
def saved_profile(mat,buffers,source):
    props=mat["m_SavedProperties"];body=without_cb(source)
    members={}
    for b in buffers:
        for m in b["members"]:members.setdefault(m["name"],[]).append(m)
        for s in b["structs"]:
            for m in s["members"]:members.setdefault(m["name"],[]).append(m)
    result={}
    for k in ("m_Floats","m_Colors","m_Ints","m_TexEnvs"):
        rows=prior.propmap(props[k]);c=Counter()
        for n in rows:
            ms=members.get(n,[]);hits=len(re.findall(r"\b"+re.escape(n)+r"\b",body))
            c["saved_rows"]+=1;c["named_member_matches"]+=bool(ms);c["body_identifier_matches"]+=hits>0
            c["member_and_body_matches"]+=bool(ms) and hits>0;c["ambiguous_member_matches"]+=len(ms)>1
            if len(ms)==1:
                m=ms[0];cols=1 if k in ("m_Floats","m_Ints") else 4 if k=="m_Colors" else None
                c["single_numeric_shape_matches"]+=cols is not None and m["rows"]==1 and m["columns"]==cols and not m["matrix"] and m["array_size"]==0
        result[k]={n:c[n] for n in ("saved_rows","named_member_matches","body_identifier_matches","member_and_body_matches","ambiguous_member_matches","single_numeric_shape_matches")}
    return result
def run(a,o):
    old=history();packet={};report={}
    om,orr=prior.material,prior.route_census
    def material(mat,parsed):
        q=om(mat,parsed);need(q==old["skybox_material"]);packet["material"]=mat;return q
    def census(tree):
        q=orr(tree);need(q==old["skybox_routes"]);packet["tree"]=tree;return q
    prior.material=material;prior.route_census=census
    try:prior.run(a,report)
    finally:prior.material=om;prior.route_census=orr
    need(all(report[k]==old[k] for k in ("source_default_reflection_mode","exact_cubemap_edge_role","custom_reflection_pointer_null","same_cubemap_descriptor","owner_versions","skybox_material","skybox_routes","cube_owner_dimension_population","source_owners_rehashed")))
    o.update(historical_provenance_exact=True,source_owners_rehashed=True)
    o["phase"]="exact_skybox_stage_link";p,table,rows=exact_stages(packet["tree"]);mat=packet["material"]
    with tempfile.TemporaryDirectory(prefix="skybox-private-",dir=a.out.parent) as td:
        root=Path(td);dirs={};layouts={};tasks=[]
        o["phase"]="original_stage_translation"
        for i,(k,r,raw) in enumerate(rows):
            stage=r["ident"][0];folder=root/f"stage-{i}";folder.mkdir(mode=0o700)
            q=translate(raw,stage,folder);need(q["dxbc_sha256"]==r["ident"][1] and q["vulkan11_valid"] and q["hlsl_recovered"] and q["roundtrip_vulkan11_valid"])
            dirs[r["ident"]]=folder;idx=r["parameter_index"]
            if idx not in layouts:
                d={};z=parse_parameter_blob(table[idx][1],private_layout=d);need(z["complete_original_parameter_schema"] is True);layouts[idx]=d
            tasks.append((i,0,stage,k,r,p))
        o.update(translated_source_stages=2,unique_parameter_blobs=len(layouts),phase="original_named_stage_bindings")
        bound=root/"bound";bound.mkdir(mode=0o700)
        results=[param.stage_result(t,layouts,dirs,bound) for t in tasks]
        o["stage_census"]=param.tally(results,("parameter_decoded","resource_binding_exact","named_cb_offsets_exact","vertex_semantics_exact","accepted"))
        need(all(r["accepted"] for r in results));v,f=rows[0][1],rows[1][1];vr,fr=results
        o["phase"]="original_stage_interface";q=param.pair_result(v,f,vr,fr,dirs,bound)
        o["pair_contract"]={k:v for k,v in q.items() if type(v) in (bool,int)};need(q["accepted"] is True)
        o["phase"]="saved_material_binding_census";o["saved_material_stage_profiles"]={}
        for stage,r in zip(("vertex","fragment"),results,strict=True):
            src=(bound/f'bound-{r["number"]:04d}'/"named-constant-buffers.hlsl").read_text()
            o["saved_material_stage_profiles"][stage]=saved_profile(mat,r["source_constant_buffer_layouts"],src)
        o["phase"]="combined_offline_pair";combined=root/"combined";combined.mkdir(mode=0o700)
        q=compose.combined_pair((0,(0,v,f,vr,fr)),dirs,bound,combined,pinned_varyings=True,stage_guard_probe=True)
        o["offline_pair_census"]=compose.summarize([q])
        need(pinned.exact_interstage(q) and all(q[k] for k in ("vertex_io_locations_exact","fragment_io_locations_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact")))
    o.update(status="OBSERVED_EXACT_SOURCE_SKYBOX_OFFLINE_PAIR",phase="complete",original_shaderlab_installed=False,actual_skybox_render_verified=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,original_skybox_render_verified=False,original_generated_reflection_reproduced=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SOURCE_SKYBOX_PAIR "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_saved_profile(self):
        m={"m_SavedProperties":{"m_Floats":[("x",1.0),("y",2.0)],"m_Colors":[],"m_Ints":[],"m_TexEnvs":[]}}
        b=[dict(members=[dict(name="x",rows=1,columns=1,matrix=False,array_size=0),dict(name="y",rows=1,columns=1,matrix=False,array_size=0)],structs=[])]
        q=saved_profile(m,b,"cbuffer P : register(b0) {float x;float y;};float f(){return x;}")
        self.assertEqual(q["m_Floats"]["named_member_matches"],2);self.assertEqual(q["m_Floats"]["member_and_body_matches"],1)
        self.assertNotIn('"x"',json.dumps(q))
    def test_cb_removal(self):
        self.assertEqual(without_cb("cbuffer C {float a;};float f(){return a;}")," ;float f(){return a;}")
if __name__=="__main__":raise SystemExit(main())

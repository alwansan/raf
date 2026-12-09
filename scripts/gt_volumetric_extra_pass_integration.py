"""Build a private ordinal12 ShaderLab integration boundary, never install it.
The first twelve public vendor passes must remain byte-identical.
Compare the original resource names with the explicit derived-pass references;
membership in those references is not runtime texture binding equivalence.
"""
import argparse,contextlib,io,json,re,unittest
from pathlib import Path
from scripts.gt_volumetric_extra_pass_named_candidate import (
    join,stage_candidate,TARGET,select,need,manifest,fingerprint,safe,
    SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,decoded_platforms,records)
from scripts.gt_original_921_semantics import restore_vertex_inputs,verify_varyings
from scripts.gt_original_921_shaderlab import unity_resource_bindings,unity_varying_semantics
from scripts.w1_depth_shaderlab import render_state,stage_body,quoted,tags
from scripts.t3_particle108_source_propstate import serialize_properties
from scripts.run_original_dxbc_translation_probe import version_tokens
from scripts.restore_volumetric_shaders import sources,download,PASS12,EXPECTED
from scripts.b49_shaderlab_pass_contract import pass_coverage,mask_quoted_strings

DERIVED_TEXTURES=frozenset(("_Source","_CameraDepthTexture","_HalfResDepthBuffer","_HalfResColor"))

def replace_ordinal12(derived,replacement):
    q=pass_coverage(derived)
    need(q["subshader_pass_counts"]==[13] and q["all_subshaders_programmed"],"vendor_topology")
    need(derived.count(PASS12)==1,"derived_boundary")
    need(pass_coverage('Shader "Fixture" { SubShader {'+replacement+'} }')["subshader_programmed_pass_counts"]==[1],"replacement_scope")
    start=derived.index(PASS12);end=start+len(PASS12)
    prefix,suffix=derived[:start],derived[end:]
    candidate=prefix+replacement+suffix
    q=pass_coverage(candidate)
    need(q["subshader_pass_counts"]==[13] and q["all_subshaders_programmed"],"hybrid_topology")
    need(candidate[:start]==prefix and candidate[start+len(replacement):]==suffix,"outside_boundary")
    return candidate

def target_for_pair(v,f):
    models=[]
    for data,stage in ((v,1),(f,0)):
        versions=version_tokens(data)
        need(len(versions)==1 and versions[0]["shader_stage_code"]==stage,"model_stage")
        model=tuple(versions[0]["shader_model"])
        need(model in ((4,0),(4,1),(5,0),(5,1)),"model")
        models.append(model)
    need(models[0]==models[1],"mixed_models")
    return ".".join(map(str,models[0]))

def compare_texture_refs(original):
    need(type(original) is set and all(type(x) is str and x for x in original),"texture_names")
    return dict(original_texture_names=len(original),derived_explicit_texture_refs=len(DERIVED_TEXTURES),
        common_texture_names=len(original&DERIVED_TEXTURES),original_only_texture_names=len(original-DERIVED_TEXTURES),
        derived_only_texture_refs=len(DERIVED_TEXTURES-original))

def pass_text(state,v,f,target):
    need(target in ("4.0","4.1","5.0","5.1"),"target")
    need(all(len(s)>0 and re.search(r"\bmain\s*\(",s) for s in (v,f)),"entry")
    return "\nPass {\n"+state+"\nHLSLPROGRAM\n#pragma target "+target+"\n#pragma vertex main\n#pragma fragment main\n"+stage_body(v,f)+"ENDHLSL\n}\n"

def private_integration(tree,p,folder,derived):
    parsed=tree["m_ParsedForm"];sub=parsed["m_SubShaders"][0]
    rows=[folder/str(stage) for stage in (1,0)]
    v,f=[(d/"named.hlsl").read_text(encoding="utf-8") for d in rows]
    vd,fd=[(d/"source.dxbc").read_bytes() for d in rows]
    target=target_for_pair(vd,fd)
    q=dict(source_shader_model_join=True,original_state_serialized=False,
        original_vertex_inputs_restored=None,original_varyings_verified=None,
        unity_name_source_prepared=False,original_property_table_serialized=False,original_properties=None,
        standalone_pass_constructed=False,hybrid_replacement_constructed=False,
        outside_ordinal12_unchanged=False,hybrid_pass_count=None,status="state")
    names={i:n for n,i in p["m_NameIndices"]}
    textures={names[t["m_NameIndex"]] for t in p["progFragment"]["m_CommonParameters"]["m_TextureParams"]}
    q["texture_reference_comparison"]=compare_texture_refs(textures)
    try:
        state=render_state(p["m_State"],allow_selective_color_mask=True)
        need(len(state.splitlines())==16,"state_replay")
        q["original_state_serialized"]=True;q["status"]="vertex_semantics"
        v,n=restore_vertex_inputs(v,vd);q["original_vertex_inputs_restored"]=n
        q["original_varyings_verified"]=verify_varyings(vd,fd)
        q["status"]="unity_named_source"
        v=unity_resource_bindings(unity_varying_semantics(v),"vs")
        f=unity_resource_bindings(unity_varying_semantics(f),"fs")
        q["unity_name_source_prepared"]=True
        part=pass_text(state,v,f,target)
        q["status"]="hybrid_replacement"
        hybrid=replace_ordinal12(derived,part)
        (folder/"hybrid-private.shader").write_text(hybrid,encoding="utf-8")
        q["hybrid_replacement_constructed"]=True;q["outside_ordinal12_unchanged"]=True;q["hybrid_pass_count"]=13
        q["status"]="original_properties"
        props,counts=serialize_properties(parsed,allow_hidden_and_toggle=True,
            allow_out_of_range_defaults=True,allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
        q["original_property_table_serialized"]=True;q["original_properties"]=counts["original_authored_property_count"]
        # A one-pass diagnostic uses a distinct authored name. Its SubShader
        # LOD and tags are source-derived, but this is not a replacement for all 13 passes.
        standalone="\n".join(['Shader "Hidden/GTOrdinal12Isolated" {',props,"SubShader {",
            "LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"]),part,"}","}",""])
        cov=pass_coverage(standalone)
        need(cov["subshader_programmed_pass_counts"]==[1] and cov["all_subshaders_programmed"],"standalone")
        (folder/"standalone-private.shader").write_text(standalone,encoding="utf-8")
        q["standalone_pass_constructed"]=True;q["status"]="private_integration_constructed"
    except (ValueError,KeyError,TypeError,IndexError,OSError):pass
    return q

def observe(a):
    prior=json.loads(a.prior.read_text());layout=json.loads(a.layout.read_text());bindings=json.loads(a.bindings.read_text())
    need(prior["run"]==48287712898 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"],"prior")
    need(bindings["run"]==48285535506 and layout["run"]==48278589821,"prior_inputs")
    import UnityPy
    manifest_rows=manifest(a.zip2);pins={};matches=[];n=0
    for owner,pin in SHADER_OWNERS.items():
        f=a.source/owner;safe(f);need(manifest_rows.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(f)==pin,"source_pin")
        pins[f]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(f))
            for obj in env.file.objects.values():
                if obj.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"population")
                t=obj.read_typetree(check_read=True)
                name=t.get("m_ParsedForm",{}).get("m_Name")
                need(type(name) is str and 0<len(name)<=1024 and not any(c in name for c in "\0\r\n"),"name")
                if name==TARGET:matches.append(t)
            del env
        need(fingerprint(f)==pin,"rehash")
    need(n==ORIGINAL_SHADER_OBJECTS and len(matches)==1,"population")
    t=matches[0];p=select(t);tables=[records(s) for platform,s in decoded_platforms(t) if platform==4]
    need(len(tables)==1,"table")
    need(join(p,tables[0],layout["observed"])==bindings["observed"]["stage_rows"],"binding_replay")
    rows=[];refs=[]
    for stage in (1,0):
        row,ref=stage_candidate(p,tables[0],stage,a.private/str(stage));rows.append(row);refs.append(ref)
    need(rows==prior["observed"]["stage_rows"] and all(r["status"]=="exact_named_candidate" for r in rows),"candidate_replay")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        vendors,_=sources(json.loads(a.vendor.read_text()),download)
    need(set(vendors)=={n for n,_ in EXPECTED.values()},"vendor")
    q=private_integration(t,p,a.private,vendors[TARGET])
    need(all(fingerprint(f)==pin for f,pin in pins.items()),"rehash")
    return dict(status="OBSERVED_ORIGINAL_VOLUMETRIC_INTEGRATION_BOUNDARY",prior_candidate_replay=True,
        original_shader_objects=n,original_owners_rehashed=len(pins),original_owner_bytes=sum(p[0] for p in pins.values()),
        original_pass_ordinal=12,source_rehashed=True,vendor_blobs_verified=True,integration=q,
        unity=False,production=False,device=False,XAPK=False,original_numeric_visual_verified=False,
        runtime_parameter_semantics_verified=False,private_names_or_payload_exported=False)

class Controls(unittest.TestCase):
    def fixture(self):
        a='Pass { CGPROGRAM\n#pragma vertex main\nENDCG }\n'
        return 'Shader "Fixture" { SubShader {\n'+a*12+PASS12+'} }'
    def part(self):
        return pass_text("ZWrite Off","void main() {}","void main() {}","5.0")
    def test_replace(self):
        s=self.fixture();p=self.part();r=replace_ordinal12(s,p)
        self.assertEqual(r,s.replace(PASS12,p))
        self.assertEqual(pass_coverage(r)["subshader_pass_counts"],[13])
    def test_missing_boundary(self):
        with self.assertRaises(ValueError):replace_ordinal12(self.fixture().replace("source *= main.w;","source *= 1;"),self.part())
    def test_duplicate_boundary(self):
        with self.assertRaises(ValueError):replace_ordinal12(self.fixture()+PASS12,self.part())
    def test_multiple_replacements(self):
        with self.assertRaises(ValueError):replace_ordinal12(self.fixture(),self.part()*2)
    def test_reference_partition(self):
        q=compare_texture_refs({"_Source","_Other"})
        self.assertEqual((q["common_texture_names"],q["original_only_texture_names"],q["derived_only_texture_refs"]),(1,1,3))
    def test_reference_same_count_wrong_names(self):
        q=compare_texture_refs({"A","B","C","D"});self.assertEqual(q["common_texture_names"],0)
    def test_target(self):
        with self.assertRaises(ValueError):pass_text("ZWrite Off","void main() {}","void main() {}","3.0")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","prior","layout","bindings","vendor","private","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_VOLUMETRIC_INTEGRATION_CONTROLS_PASS="+str(r.testsRun));return
    try:
        q=observe(a)
        with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_VOLUMETRIC_INTEGRATION "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_VOLUMETRIC_INTEGRATION_INCONCLUSIVE "+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()

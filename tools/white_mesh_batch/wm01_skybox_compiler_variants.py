"""Skybox compiler-path isolation, exact source body and saved rows retained.
Only independently binary-identical (or comparison-only interface-location
remap proven) source candidates are eligible. No source replacement shaders.
"""
import argparse,contextlib,json,shutil,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_source_skybox_native_import as native
from tools.white_mesh_batch import wm01_skybox_bundle_diagnostic as diag
from tools.white_mesh_batch import wm01_direct_multi_unity_stage_guard as guard
from tools.white_mesh_batch import wm01_direct_multi_unity_semantic_default as semantic
from tools.white_mesh_batch import wm01_direct_multi_unity_fragment_coordinate as coord
from scripts.gt_original_921_shaderlab import unity_varying_semantics
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.w1_recover_graphics_programs import command
need=native.need;ROOT=native.ROOT
def history():
    diag.history();r=native.load(Path("clients/WHITE_MESH/actual-47614920190.json"));q=r["observation"]
    need(r["run_id"]==47614920190 and r["job_id"]==145972775663 and r["head_sha"]=="04ea2e7e2b6393a0ae92fb7095baa52d8c9ab4ab" and r["conclusion"]=="failure")
    need(q["control"]["completed"] is q["independent_saved_asset_exact"] is True and q["saved_asset"]["colors_exact"]==6 and q["saved_asset"]["floats_exact"]==20)
    for k in ("shader_only","shader_material"):
        v=q[k];need(v["phase"]=="compiler_check" and v["shader_errors"]==1 and v["build_log_classes"]=={"register_conflict":1} and v["compiler_error_classes"]=={"spirv":1})
def prove(text,folder,label,allow_location=False):
    q=guard.binary_identity(text,folder,label)
    if q["accepted"]:return dict(admitted=True,normalized_exact=True,comparison_only_location_remap=False)
    if not allow_location or not all(k in q for k in ("vert_normalized_binary_exact","frag_normalized_binary_exact")):return dict(admitted=False,normalized_exact=False,comparison_only_location_remap=False,proof_phase=q.get("failure_phase","normalized_binary_comparison"))
    try:
        rows=[]
        for suffix in ("vert","frag"):
            old=folder/(suffix+".spv");new=folder/(label+"-"+suffix+".spv")
            if q[suffix+"_normalized_binary_exact"]:rows.append(0);continue
            data,n=semantic.remap_locations(new.read_bytes(),read_reflection(old),read_reflection(new))
            out=folder/(label+"-"+suffix+"-compare.spv");out.write_bytes(data)
            need(command(["spirv-val","--target-env","vulkan1.1",str(out)]))
            need(semantic.normalize(old,folder/(label+"-"+suffix+"-old-normalized.spv"))==semantic.normalize(out,folder/(label+"-"+suffix+"-compare-normalized.spv")))
            rows.append(n)
        return dict(admitted=True,normalized_exact=False,comparison_only_location_remap=True,location_words_changed=rows)
    except Exception:return dict(admitted=False,normalized_exact=False,comparison_only_location_remap=False)
def safe_error(e):
    return type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","AttributeError","IndexError","OSError","FileNotFoundError","RuntimeError","UnicodeDecodeError"} else "other"
def join_sections(parts):
    # Match the original composer's exact [shared declarations, vertex, fragment]
    # contract. Do not expand the vertex string into individual characters.
    need(type(parts) in (list,tuple) and len(parts)==3 and type(parts[0]) is list
         and all(type(x) is str for x in parts[0]) and all(type(x) is str for x in parts[1:]))
    return "\n".join([*parts[0],*parts[1:]])
def variants(folder,source,o):
    o["phase"]="composer_sections"
    parts=json.loads((folder/"stage-sections.json").read_text())
    o["section_join_exact"]=source==join_sections(parts)
    need(o["section_join_exact"])
    out=[];seen=set();attempts=[];o["offline_variant_attempts"]=attempts
    def offer(label,body,compiler,allow=False):
        key=(body,compiler)
        if key in seen:
            attempts.append(dict(label=label,compiler=compiler,phase="duplicate_candidate",admitted=False));return
        seen.add(key)
        row=dict(label=label,compiler=compiler,phase="independent_proof");attempts.append(row)
        try:
            q=prove(body,folder,label,allow)
            row.update(q,phase="admitted" if q["admitted"] else "proof_rejected")
            out.append((label,body,compiler,q))
        except Exception as e:row.update(admitted=False,failure_type=safe_error(e),phase="proof_exception")
    # Raw source already has the independently admitted combined modules in
    # this same run. Repeat normalization as a diagnostic, not a prerequisite
    # that can discard all other variant measurements.
    offer("raw_dxc",source,"dxc")
    if not any(x[0]=="raw_dxc" and x[3]["admitted"] for x in out):
        o["phase"]="raw_baseline_normalization";need(False)
    guarded=None
    try:
        guarded,_=guard.guard_source(parts,False)
        offer("guard_dxc",guarded,"dxc")
    except Exception as e:attempts.append(dict(label="guard_dxc",phase="guard_construct",admitted=False,failure_type=safe_error(e)))
    try:
        vref=read_reflection(folder/"vert.spv")
        image_count=sum(len(vref.get(k,[])) for k in ("separate_images","separate_samplers","textures","images"))
        dis=folder/"vertex-opcodes.spvasm";need(command(["spirv-dis",str(folder/"vert.spv"),"-o",str(dis)]))
        import re
        op_count=len(re.findall(r"\bOp(?:Image[A-Za-z0-9]+|SampledImage)\b",dis.read_text()))
        o.update(vertex_image_resource_count=image_count,vertex_image_opcode_count=op_count)
        if image_count==op_count==0:
            g,n=guard.guard_source(parts,True);o["fragment_only_resource_declarations"]=n
            if n:offer("guard_resources_dxc",g,"dxc")
    except Exception as e:attempts.append(dict(label="guard_resources_dxc",phase="resource_guard_construct",admitted=False,failure_type=safe_error(e)))
    for name,body in (("raw_default",source),("guard_default",guarded)):
        if body is None:continue
        try:
            t=unity_varying_semantics(body);need("[[vk::location" not in t)
            offer(name,t,"default",True)
        except Exception as e:attempts.append(dict(label=name,phase="semantic_construct",admitted=False,failure_type=safe_error(e)))
    try:
        changes,c=coord.coordinate_edits(parts);o["recognized_coordinate_calls"]=len(changes)
        if changes:
            shared,v,f=parts
            for lo,hi,t in reversed(changes):f=f[:lo]+t+f[hi:]
            g,_=guard.guard_source([shared,v,f],False)
            offer("guard_coordinate_dxc",g,"dxc")
            try:
                t=unity_varying_semantics(g);offer("guard_coordinate_default",t,"default",True)
            except Exception as e:attempts.append(dict(label="guard_coordinate_default",phase="semantic_construct",admitted=False,failure_type=safe_error(e)))
    except Exception as e:attempts.append(dict(label="guard_coordinate_dxc",phase="coordinate_construct",admitted=False,failure_type=safe_error(e)))
    need(out and len(out)<=7)
    return out
def stage(a,o):
    history();o["phase"]="exact_source_pair_recovery";orig=native.pair.compose.combined_pair
    baseline=ROOT/"compiler-baseline"
    need(ROOT.is_dir() and not baseline.exists());baseline.mkdir(mode=0o700)
    def wrap(task,dirs,bound,root,**kw):
        q=orig(task,dirs,bound,root,**kw)
        if q["accepted"]:
            folder=root/"pair-0000"
            for name in ("combined.hlsl","stage-sections.json","vert.spv","frag.spv"):
                f=folder/name;need(f.is_file() and 0<f.stat().st_size<=32*1024**2);shutil.copyfile(f,baseline/name)
        return q
    native.pair.compose.combined_pair=wrap
    try:native.stage(a,o)
    finally:native.pair.compose.combined_pair=orig
    need(o["status"]=="PREPARED_SOURCE_SKYBOX_NATIVE_IMPORT" and o["offline_pair_receipt_exact"] is True)
    o.update(status="INCONCLUSIVE",phase="offline_variant_proof")
    source=(baseline/"combined.hlsl").read_text();candidates=variants(baseline,source,o)
    o["phase"]="candidate_shaderlab_serialization"
    p=native.load(ROOT/"input.json");raw=(ROOT/"candidate.shader").read_text();rows=[]
    for label,body,compiler,proof in candidates:
        row=dict(label=label,compiler=compiler,**proof)
        if proof["admitted"]:
            need(raw.count(source)==1)
            candidate=raw.replace(source,body,1).replace(native.NAME,native.NAME+"/"+label,1)
            if compiler=="default":
                need(candidate.count("#pragma use_dxc vulkan\n")==1)
                candidate=candidate.replace("#pragma use_dxc vulkan\n","",1)
            b=candidate.encode();(ROOT/(label+".shader")).write_bytes(b);row["sha256"]=native.sha(b)
        rows.append(row)
    o["offline_variants"]=[{k:v for k,v in r.items() if k!="sha256"} for r in rows]
    o["phase"]="alternative_admission";need(any(x["admitted"] and x["label"]!="raw_dxc" for x in rows))
    p["variants"]=rows;(ROOT/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    o.update(status="PREPARED_SKYBOX_COMPILER_VARIANTS",phase="complete")
def verify(a,o):
    import UnityPy
    history();s=native.load(a.stage_receipt);need(s["status"]=="PREPARED_SKYBOX_COMPILER_VARIANTS")
    p=native.load(ROOT/"input.json");r=native.load(ROOT/"compiler-receipt.json")
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==native.sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and r["private_guard"] is True)
    need((ROOT/"editor-output-private").read_text().strip()==a.run_id and (ROOT/"editor-exit-code").read_text().strip()=="0" and r["complete"] is True)
    expected=[x for x in p["variants"] if x["admitted"]];need(len(expected)==len(r["rows"]))
    o["phase"]="compiled_variants";rows=[];o["rows"]=rows
    for x,v in zip(expected,r["rows"],strict=True):
        label=x["label"];need(v["label"]==label and native.sha((ROOT/(label+".shader")).read_bytes())==x["sha256"])
        row=dict(label=label,compiler=x["compiler"],offline_normalized_exact=x["normalized_exact"],comparison_only_location_remap=x["comparison_only_location_remap"],built=v["built"],shader_errors=v["shader_errors"],phase=v["phase"]);rows.append(row)
        need(type(v["shader_errors"]) is int and 0<=v["shader_errors"]<=10000)
        cats=v.get("diagnostics") or [];need(len(cats)<=64 and set(cats)<=diag.CLASSES);row["diagnostic_classes"]={k:cats.count(k) for k in sorted(set(cats))}
        if not v["built"]:continue
        data=(ROOT/label/"wm01-skybox").read_bytes();need(0<len(data)<=16*1024**2 and native.sha(data)==v["bundle_sha256"] and v["shader_errors"]==0)
        e=UnityPy.load(data);owners=[z for z in e.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        assets=native.serialized_container(owners[0],owners[0].read_typetree(),{"wm01_skybox_shader":"Shader","wm01_skybox_material":"Material"},{})
        sh,mat=assets["wm01_skybox_shader"],assets["wm01_skybox_material"];tree=sh.read_typetree();m=mat.read_typetree()
        need(m["m_Shader"]==dict(m_FileID=0,m_PathID=sh.path_id));row["material"]=native.values(m,p)
        z=tree["m_ParsedForm"];need(z["m_Name"]==native.NAME+"/"+label and len(z["m_PropInfo"]["m_Props"])==0 and list(tree["platforms"])==[18])
        sub=z["m_SubShaders"];need(len(sub)==1 and len(sub[0]["m_Passes"])==1);sp=sub[0]["m_Passes"][0];layout=p["source_layout"]
        row["source_tags_and_lod_exact"]=sub[0]["m_Tags"]==layout["tags"] and sub[0]["m_LOD"]==layout["lod"] and sp["m_State"]["m_Tags"]==layout["state"]["m_Tags"]
        row["state_exact_excluding_compiler_id_and_pass_name"]=all(sp["m_State"].get(k)==layout["state"].get(k) for k in (set(sp["m_State"])|set(layout["state"]))-{"gpuProgramID","m_Name"})
        (platform,segs),=list(native.pair.prior.decoded_platforms(tree));need(platform==18)
        tmp=ROOT/("decode-"+label);tmp.mkdir(mode=0o700);actual=native.sample.pass_modules(sp,native.pair.prior.records(segs),a.decoder,tmp)
        c=native.sample.compare_modules(p["modules"],actual);row["modules"]=c
        row["exact_io_and_resource_types"]=c["vertex_modules"]==c["fragment_modules"]==1 and all(c[k] for k in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact","interstage_compatible"))
    o.update(status="OBSERVED_SKYBOX_COMPILER_VARIANTS",phase="complete",measurement_complete=True,built_variants=sum(x["built"] for x in rows),exact_io_resource_variants=sum(x.get("exact_io_and_resource_types",False) for x in rows),runtime_verified=False,original_skybox_render_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","out","stage-receipt","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_COMPILER_VARIANTS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_failure_receipt(self):
        r=native.load(Path("clients/WHITE_MESH/actual-47615680489.json"))
        need(r["conclusion"]=="failure" and r["head_sha"]=="0ca9bb4ee28978f732d0dff03bbcf73b37a9caf2" and r["observation"]["status"]=="INCONCLUSIVE")
        self.assertEqual(safe_error(ValueError("private")),"ValueError")
    def test_exact_composer_sections(self):
        from scripts.gt_original_921_shaderlab import combine_stages
        vertex="float4 gt_vs_main(float4 p:POSITION):SV_POSITION{return p;}"
        fragment="float4 gt_fs_main():SV_Target{return float4(1,0,0,1);}"
        shared=["float4 authored_color;"]
        parts=[shared,vertex,fragment]
        self.assertEqual(join_sections(parts),"\n".join([*shared,vertex,fragment]))
        self.assertNotEqual(join_sections(parts),"\n".join([*shared,*vertex]))
        actual=combine_stages(vertex,fragment,stage_sections=True)
        self.assertEqual(join_sections(actual),combine_stages(vertex,fragment))
        self.assertEqual(join_sections(json.loads(json.dumps(actual))),combine_stages(vertex,fragment))
        with self.assertRaises(ValueError):join_sections([shared,vertex])
    def test_previous_section_failure(self):
        for run in (47616473789,47616493546):
            r=native.load(Path(f"clients/WHITE_MESH/actual-{run}.json"))
            q=r["observation"]
            need(r["conclusion"]=="failure" and q["phase"]=="composer_sections"
                 and q["offline_pair_receipt_exact"] is True and q["section_join_exact"] is False)
    def test_guard(self):
        p=[["float4 t;"],"float4 gt_vs_main(){return t;}","float4 gt_fs_main(){return t;}"]
        s,n=guard.guard_source(p,False);self.assertEqual(n,0);self.assertIn(guard.VERTEX_GUARD,s);self.assertIn(guard.FRAGMENT_GUARD,s)
if __name__=="__main__":raise SystemExit(main())

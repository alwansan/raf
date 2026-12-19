#!/usr/bin/env python3
"""Rank1 route0 paired explicit/automatic MeshRenderer context comparison.
Only the admitted first diagnostic Pass is retained in 25 single-pass clones.
The same clones, source bindings, mesh, camera, light and Float32 target are
used for both paths. No engine values are set or inferred."""
import argparse,contextlib,json,math,re,struct
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_uniform_gpu as gpu
from scripts import b49_shaderlab_pass_contract as lab
BASE,need,mesh=gpu.BASE,gpu.need,gpu.mesh
PROOF=BASE/"p05-top-route0-uniform-gpu-actual-49425478052.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopRoute0UvContextProbe.cs")
FILES,DRAWS=77,328
ARMS=tuple(gpu.ARMS)+tuple("arm%d-%s"%(i,name) for i in range(3) for name in ("original","bypass"))
MODES=("explicit_command_buffer","automatic_mesh_renderer")

def previous():
    gpu.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49425478052 and r["head"]=="32f0680ddf5b46a6ecb5f7dc1901ad4c9acbbfaf" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["strict_observation_gate_pass"] and r["artifact_api_and_upload_log_digest_agree"],"gpu_receipt")
    need(q["valid_isolated_uniform_observation"] and q["all_uniform_slices_stable"] and q["source_controls_pass"] and q["draw_count"]==152 and len(q["rows"])==72 and len(q["stable_unsaved_slice_ordinals_across_materials"])==22,"gpu_scope")
    zero=[j for j in range(21) if any(x["field_ordinal"]==j and x["role"]=="unsaved_source_field" for x in q["rows"]) and all(x["lane_counts"]["finite_zero"]==x["width"] for x in q["rows"] if x["field_ordinal"]==j)]
    need(zero==r["unsaved_fields_all_zero_ordinals"]==[3,*range(5,21)],"zero_partition")
    return r

def pass_spans(text):
    clean=lab.remove_comments(text);masked=lab.mask_quoted_strings(text)
    kinds={m.end()-1:("shader",m.start()) for m in lab.SHADER_OPEN.finditer(clean)}
    kinds.update({m.end()-1:(m[1].lower(),m.start()) for m in lab.TAG_OPEN.finditer(masked)})
    stack=[];passes=[];subs=0;shaders=0
    for i,c in enumerate(masked):
        if c=="{":
            kind,start=kinds.get(i,("other",i));parent=stack[-1][0] if stack else None
            if kind=="shader":
                need(parent is None,"shader_nesting");shaders+=1
            elif kind=="subshader":
                need(parent=="shader","subshader_nesting");subs+=1
            elif kind=="pass":
                need(parent=="subshader","pass_nesting")
            stack.append((kind,start))
        elif c=="}":
            need(bool(stack),"unbalanced_passes");kind,start=stack.pop()
            if kind=="pass":passes.append((start,i+1))
    need(not stack and shaders==subs==1 and passes==sorted(passes),"shader_population")
    coverage=lab.pass_coverage(text)
    need(coverage["subshader_pass_counts"]==[len(passes)] and coverage["all_subshaders_programmed"],"shaderlab_coverage")
    return passes

def single_pass(raw,ordinal):
    text=raw.decode("utf-8");spans=pass_spans(text)
    need(len(spans)==3 and 0<=ordinal<25,"original_pass_population")
    a,b=spans[0];first=text[a:b]
    need(len(re.findall(r'(?i)"lightmode"\s*=\s*"forwardbase"',lab.remove_comments(first)))==1,"first_pass_tag")
    # Delete exactly the other two Pass nodes; preserve every outer state,
    # Properties declaration, and the complete selected Pass byte for byte.
    out=text
    for start,end in reversed(spans[1:]):out=out[:start]+out[end:]
    need(len(pass_spans(out))==1 and out[slice(*pass_spans(out)[0])]==first,"single_pass_identity")
    roots=list(lab.SHADER_OPEN.finditer(lab.remove_comments(out)))
    need(len(roots)==1,"shader_name")
    root=roots[0];m=re.search(r'"(?:\\.|[^"\\])*"',root.group())
    need(m is not None,"shader_name")
    left=root.start()+m.start();right=root.start()+m.end()
    label='"Hidden/GT/P05Route0Context%02d"'%ordinal
    renamed=out[:left]+label+out[right:]
    need(renamed[:left]+out[left:right]+renamed[left+len(label):]==out and renamed[slice(*pass_spans(renamed)[0])]==first,"shader_name_reverse")
    return renamed.encode("utf-8")

def stage(a):
    prior=previous()
    with patch.object(gpu,"EDITOR",EDITOR):s=gpu.stage(a)
    old=prior["source_stage"]
    need(all(s[k]==old[k] for k in ("diagnostic_shader_sha256","original_vertex_count","original_index_count","selected_route_ordinal","selected_view_ordinal","source_submeshes","source_mesh_geometry_exact","source_binding_stage_exact","exact_single_preflight_replay","material_stage")) or all(s[k]==old[k] for k in ("diagnostic_shader_sha256","original_vertex_count","original_index_count","selected_route_ordinal","selected_view_ordinal","source_submeshes","source_mesh_geometry_exact","source_binding_stage_exact","exact_single_preflight_replay")),"source_stage_replay")
    p=a.probe;rq=p/"GTMeshDrawRequest.json";raw=rq.read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_identity");q=json.loads(raw)
    files={f["path"]:f["sha256"] for f in q["files"]}
    src=[q["valuePaths"][0]]+q["uniformPaths"];need(len(src)==25 and len(set(src))==25,"source_shader_paths")
    context=[]
    for i,rel in enumerate(src):
        original=(p/rel).read_bytes();need(mesh.sha(original)==files[rel],"source_shader_drift")
        data=single_pass(original,i);name="Assets/GTContextRead%02d.shader"%i
        need(not (p/name).exists(),"context_collision")
        (p/name).write_bytes(data);q["files"].append(dict(path=name,sha256=mesh.sha(data)));context.append(name)
    q["contextPaths"]=context
    need(len(q["files"])==len({x["path"] for x in q["files"]})==FILES,"file_population")
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    s.update(status="STAGED_P05_ROUTE0_UNIFORM_CONTEXT",prior_uniform_gpu_run=49425478052,request_sha256=mesh.sha(raw),
             readback_arms=list(ARMS),draw_count_expected=DRAWS,staged_files_expected=FILES,single_pass_context_shaders=25,selected_pass_bytes_preserved=25,
             context_modes=list(MODES),same_camera_light_and_material_pair=True)
    return s

def capture_context(p,mode,prior,cfg):
    def read(bg,arm):
        data=(p/"ProbeResults"/("view-%d-bg%d-%s.rgba"%(mode,bg,arm))).read_bytes()
        need(len(data)==gpu.EXTENT,"readback_extent");return data
    clears=[read(bg,"clear") for bg in range(2)]
    distinct=all(gpu.pixel(clears[0],i)!=gpu.pixel(clears[1],i) for i in range(gpu.EXTENT//16))
    masks=[];markers=[];rows=[];values={}
    for i,item in enumerate(cfg["items"]):
        mm=[gpu.marker_mask(read(bg,"arm%d-marker"%i),clears[bg]) for bg in range(2)]
        mask=mm[0][0];masks.append(mask)
        markers.append(dict(ordinal=i,marker_pixels=len(mask),bad_marker_pixels=[mm[0][1],mm[1][1]],same_background_masks=mask==mm[1][0],marker_valid=len(mask)==181 and mask==mm[1][0] and mm[0][1]==mm[1][1]==0))
        for case in prior["observed"]["rows"][i*24:(i+1)*24]:
            j=case["slice_ordinal"];width=case["width"];arm="arm%d-uniform%02d"%(i,j)
            r,v=gpu.classify_slice(read(0,arm),read(1,arm),clears,mask,width);values[i,j]=v
            control=None
            if v is not None:
                if case["role"]=="source_texture_st_control":control=list(struct.unpack("<4i",v))==item["uvBits"]
                elif case["role"]=="saved_color_control":control=all(math.isfinite(x) for x in gpu.vec(v)) and gpu.color.color_compare(item["colorBits"],v)["matched"]
            rows.append(dict(material_ordinal=i,slice_ordinal=j,field_ordinal=case["field_ordinal"],width=width,role=case["role"],control_matches_source=control,**r))
    marker_valid=distinct and all(x["marker_valid"] for x in markers) and all(m==masks[0] for m in masks)
    stable=all(x["stable_uniform_value"] and x["authored_padding_zero"] is not False for x in rows)
    controls=[r for r in rows if r["role"]!="unsaved_source_field"];controls_pass=len(controls)==6 and all(r["control_matches_source"] is True for r in controls)
    same_unsaved=[j for j in range(24) if rows[j]["role"]=="unsaved_source_field" and values[0,j] is not None and values[0,j]==values[1,j]==values[2,j]]
    result=dict(mode=MODES[mode],distinct_backgrounds=distinct,marker_rows=markers,all_marker_masks_equal=all(m==masks[0] for m in masks),positive_marker_valid=marker_valid,
                rows=rows,all_uniform_slices_stable=stable,source_controls_pass=controls_pass,stable_unsaved_slice_ordinals_across_materials=same_unsaved,
                valid_isolated_uniform_observation=marker_valid and stable and controls_pass)
    return result,values,masks

def lane_delta(a,b,width):
    need(len(a)==len(b)==16 and width in (3,4),"delta_shape")
    av,bv=gpu.vec(a),gpu.vec(b)
    result=dict(bit_changes=0,numeric_changes=0,finite_zero_to_nonzero=0,finite_nonzero_to_zero=0,finite_to_nonfinite=0,nonfinite_to_finite=0)
    for j in range(width):
        x,y=av[j],bv[j];same=a[j*4:j*4+4]==b[j*4:j*4+4]
        result["bit_changes"]+=not same
        result["numeric_changes"]+=not same and (not math.isfinite(x) or not math.isfinite(y) or x!=y)
        if math.isfinite(x) and math.isfinite(y):
            result["finite_zero_to_nonzero"]+=x==0 and y!=0
            result["finite_nonzero_to_zero"]+=x!=0 and y==0
        else:
            result["finite_to_nonfinite"]+=math.isfinite(x) and not math.isfinite(y)
            result["nonfinite_to_finite"]+=not math.isfinite(x) and math.isfinite(y)
    return result

def color_counts(frames, clears, mask):
    counts=dict(unchanged=0,dependent=0,nonfinite=0,black=0,positive=0,negative_only=0,outside_changed=0)
    for i in range(len(frames[0])//16):
        pixels=[data[i*16:i*16+16] for data in frames]
        if all(pixels[b]==clears[b][i*16:i*16+16] for b in (0,1)):
            counts["unchanged"]+=1
            continue
        if i not in mask: counts["outside_changed"]+=1
        rgb=struct.unpack("<4f",pixels[0])[:3]
        if pixels[0]!=pixels[1]: key="dependent"
        elif not all(map(math.isfinite,rgb)): key="nonfinite"
        elif max(rgb)>0: key="positive"
        elif min(rgb)<0: key="negative_only"
        else: key="black"
        counts[key]+=1
    return counts

def color_probe(p):
    rows=[]
    for mode in range(2):
        def frames(arm):
            data=[(p/"ProbeResults"/("view-%d-bg%d-%s.rgba"%(mode,bg,arm))).read_bytes() for bg in range(2)]
            need(all(len(x)==gpu.EXTENT for x in data),"readback_extent")
            return data
        clears=frames("clear")
        for k in range(3):
            bypass=frames("arm%d-bypass"%k)
            coverage={i for i in range(gpu.EXTENT//16) if all(gpu.pixel(bypass[b],i)!=gpu.pixel(clears[b],i) for b in range(2))}
            for arm in ("original","bypass"):
                counts=color_counts(frames("arm%d-%s"%(k,arm)),clears,coverage)
                counts["close_reference_pixels"]=len(coverage)
                counts["uv_control"]=("identity","alpha252","alpha0")[k]
                rows.append(dict(context=mode,material=k,arm=arm,**counts))
    print("GRASS_UV_COLOR",json.dumps(rows))
    return rows

def verify(a):
    prior=previous();s=json.loads(a.staged.read_text());p=a.probe;raw=(p/"GTMeshDrawRequest.json").read_bytes();q=json.loads(raw)
    need(s["status"]=="STAGED_P05_ROUTE0_UNIFORM_CONTEXT" and mesh.sha(raw)==s["request_sha256"] and s["draw_count_expected"]==DRAWS and s["context_modes"]==list(MODES) and s["readback_arms"]==list(ARMS) and not s["combined_variant_used"],"stage_receipt")
    e=json.loads((p/"ProbeResults/gt-mesh-draw.json").read_text())
    need(e["requestSha256"]==s["request_sha256"] and e["unityVersion"]=="2021.3.45f2" and e["views"]==2 and e["draws"]==DRAWS and e["checkpoint"]==100 and e["currentDraw"]==DRAWS and e["textureBindings"]==3 and e["materialBindings"]==75 and e["explicitDraws"]==e["rendererDraws"]==162 and all(e[k] is True for k in (*gpu.sentinel.old.FLAGS,"bindingInputExact","bindingReadabilityExact","bindingSamplerExact","sourceColorStorageExact","uniformRoutesVerified","floatTargetExact")),"editor_receipt")
    need(len(q["files"])==len({x["path"] for x in q["files"]})==FILES and all(mesh.sha((p/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    need(q["uniformPaths"]==["Assets/GTUniformRead%02d.shader"%i for i in range(24)] and q["contextPaths"]==["Assets/GTContextRead%02d.shader"%i for i in range(25)],"context_paths")
    for i,(src,dst) in enumerate(zip([q["valuePaths"][0]]+q["uniformPaths"],q["contextPaths"],strict=True)):
        need(single_pass((p/src).read_bytes(),i)==(p/dst).read_bytes(),"single_pass_replay")
    priv=p/"GTPrivate";raw=(priv/"input.json").read_bytes();need(mesh.sha(raw)==q["bindingConfigSha"],"config_drift");cfg=json.loads(raw)
    need([x["ordinal"] for x in cfg["items"]]==list(range(3)) and all(mesh.sha((priv/("t%d.raw"%i)).read_bytes())==x["rawSha"] and (priv/("t%d.raw"%i)).stat().st_size==x["rawBytes"]==65536 for i,x in enumerate(cfg["items"])),"input_replay")
    explicit,ev,em=capture_context(p,0,prior,cfg);automatic,av,am=capture_context(p,1,prior,cfg)
    baseline_exact=all(explicit[k]==prior["observed"][k] for k in explicit if k!="mode")
    same_masks=em==am
    comparison=bool(baseline_exact and same_masks and explicit["valid_isolated_uniform_observation"] and automatic["valid_isolated_uniform_observation"])
    pairs=[]
    for row in explicit["rows"]:
        i,j,w=row["material_ordinal"],row["slice_ordinal"],row["width"]
        delta=lane_delta(ev[i,j],av[i,j],w) if comparison else None
        pairs.append(dict(material_ordinal=i,slice_ordinal=j,field_ordinal=row["field_ordinal"],width=w,role=row["role"],delta=delta))
    changed=[r["slice_ordinal"] for r in pairs if r["delta"] is not None and r["delta"]["bit_changes"] and r["role"]=="unsaved_source_field"]
    zero_to_nonzero=[r["field_ordinal"] for r in pairs if r["delta"] is not None and r["delta"]["finite_zero_to_nonzero"] and r["role"]=="unsaved_source_field"]
    return dict(color_rows=color_probe(p),status="OBSERVED_P05_ROUTE0_UNIFORM_CONTEXT",prior_uniform_gpu_run=49425478052,editor_complete=True,draw_count=DRAWS,completed_contexts=2,explicit_material_draws=162,automatic_material_draws=162,clear_draws=4,
                single_pass_context_shaders=25,selected_pass_bytes_preserved=25,all_staged_files_unchanged=True,exact_float_target=True,source_payloads_replayed=True,source_color_storage_exact=True,
                same_camera_light_and_material_pair=True,context_modes=list(MODES),contexts=[explicit,automatic],explicit_prior_aggregate_exact=baseline_exact,cross_context_marker_masks_equal=same_masks,
                paired_comparison_admitted=comparison,paired_rows=pairs,changed_unsaved_slice_ordinals=sorted(set(changed)),zero_to_nonzero_unsaved_field_ordinals=sorted(set(zero_to_nonzero)),
                actual_original_runtime_binding_verified=False,actual_black_output_cause_verified=False,original_fragment_replaced_for_diagnostic=True,authored_camera_lighting=True,
                source_identifiers_published=False,source_payloads_published=False,numeric_values_published=False,original_pixels_published=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();gpu.selftest()
    pixel=lambda r:struct.pack("<4f",r,0,0,1)
    clears=[pixel(n)*5 for n in (.1,.9)]
    frames=[pixel(0)+pixel(.5)+pixel(float("nan"))+pixel(n)+pixel(n*2) for n in (.1,.9)]
    need(color_counts(frames,clears,{0,1,2})==dict(unchanged=1,dependent=1,nonfinite=1,black=1,positive=1,negative_only=0,outside_changed=1),"colors")
    fixture='Shader "Fixture" {\nProperties { _X ("Pass", Float) = 0 }\nSubShader {\n'
    fixture+='Pass { Tags { "LightMode" = "ForwardBase" }\nHLSLPROGRAM\nfloat4 f() {return 0;}\nENDHLSL\n}\n'
    fixture+='Pass { HLSLPROGRAM\nfloat4 f() {return 1;}\nENDHLSL\n}\nPass { HLSLPROGRAM\nfloat4 f() {return 2;}\nENDHLSL\n}\n}}\n'
    s=single_pass(fixture.encode(),0).decode();need(len(pass_spans(s))==1 and "return 0;" in s and "return 1;" not in s and "return 2;" not in s,"pass_fixture")
    try:single_pass(fixture.replace('"ForwardBase"','"ForwardAdd"').encode(),0)
    except ValueError:pass
    else:raise AssertionError("wrong tag admitted")
    x=struct.pack("<4f",0,1,-0.,4);y=struct.pack("<4f",2,0,0.,4)
    need(lane_delta(x,y,4)==dict(bit_changes=3,numeric_changes=2,finite_zero_to_nonzero=1,finite_nonzero_to_zero=1,finite_to_nonfinite=0,nonfinite_to_finite=0),"delta_fixture")
    print("GT_P05_ROUTE0_UNIFORM_CONTEXT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report","candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out","marker-preflight","binding","binding-stage"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-uniform-context-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q={"stage":stage,"verify":verify}[a.mode](a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_ROUTE0_UNIFORM_CONTEXT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"gpu_receipt","gpu_scope","zero_partition","shader_nesting","subshader_nesting","pass_nesting","unbalanced_passes","shader_population","shaderlab_coverage","original_pass_population","first_pass_tag","single_pass_identity","shader_name","shader_name_reverse","source_stage_replay","request_identity","source_shader_paths","source_shader_drift","context_collision","file_population","readback_extent","delta_shape","stage_receipt","editor_receipt","file_drift","context_paths","single_pass_replay","config_drift","input_replay","paths"}
        print("GT_P05_ROUTE0_UNIFORM_CONTEXT_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

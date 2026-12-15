#!/usr/bin/env python3
"""Read individual original route0 uniform members in a private Unity mesh draw.
Diagnostic fragment replacement only. Never infer game/Android engine values.
"""
import argparse,contextlib,json,math,shutil,struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts import gt_p05_top_route0_uniform_direct_read as direct
from scripts import gt_p05_top_route0_color_binding as color
from scripts import gt_p05_top_route0_bound_survival as bound
sentinel,mesh,need,BASE=bound.sentinel,bound.mesh,bound.need,bound.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopRoute0UniformGpuProbe.cs")
PREFLIGHT=BASE/"p05-top-route0-uniform-direct-read-actual-49423415870.json"
SURVIVAL=BASE/"p05-top-route0-bound-survival-actual-49390403334.json"
ARMS=("clear",)+tuple("arm%d-%s"%(i,k) for i in range(3) for k in ("marker",*("uniform%02d"%j for j in range(24))))
DRAWS=152
FILES=52
EXTENT=192*192*16

def previous():
    direct.previous();bound.previous()
    a=json.loads(PREFLIGHT.read_text());b=json.loads(SURVIVAL.read_text());q=a["observed"];v=b["observed"]
    for r,run,head in ((a,49423415870,"5b7e1e0afdf3a0bea27752c6468668cb00b9f39c"),(b,49390403334,"19257e13e8457a1f6647a5a7d66fd7a0415e40be")):
        need(r["run"]==run and r["head"]==head and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"prior_receipt")
    need(a["single_read_preflight_pass"] and not a["combined_read_admitted"] and q["single_read_preflight_pass"] and not q["combined_original_vertex_equal"] and not q["combined_read_admitted"] and q["planned_unity_strategy"]=="single_wrapper_per_slice" and len(q["rows"])==24 and all(x["source_type"]=="float" and x["exact_single_source_member_load"] and x["original_vertex_equal"] for x in q["rows"]),"single_scope")
    need(b["strict_survival_gate_pass"] and v["valid_survival_observation"] and v["draw_count"]==32 and all(x["marker_pixels"]==181 for x in v["rows"]) and [x["survival_pixels"] for x in v["rows"]]==[0,0,0,0,181],"survival_scope")
    return a,b

def inputs(a):
    prior,_=previous();variants=[];orig=[];original=direct.wrapper
    work=a.work.with_name(a.work.name+"-uniform-preflight");project=a.work.with_name(a.work.name+"-uniform-project")
    def capture(raw,rows,combined=False):
        v=original(raw,rows,combined)
        if not combined:
            need(len(rows)==1 and rows[0]["ordinal"]==len(variants),"capture_order")
            need(not orig or orig[0]==raw,"original_drift")
            if not orig:orig.append(raw)
            variants.append(v)
        return v
    with patch.object(direct,"wrapper",side_effect=capture):
        q=direct.actual(SimpleNamespace(checkout=a.checkout,work=work,project=project,out=a.out))
    need(q==prior["observed"] and len(variants)==24 and len(orig)==1,"exact_preflight_replay")
    for p in (work,project):
        if p.exists():shutil.rmtree(p)
    s=color.stage(a);need(s["exact_source_replay"] and s["exact_color_trace_replay"] and s["saved_color_lanes"]==12,"color_stage")
    private=a.project/"GTPrivate";folder=private/"uniform-shaders";folder.mkdir()
    for i,v in enumerate(variants):(folder/("%02d.shader"%i)).write_bytes(v)
    manifest=dict(original_sha256=mesh.sha(orig[0]),variants=[mesh.sha(v) for v in variants],config_sha256=mesh.sha((private/"input.json").read_bytes()))
    raw=json.dumps(manifest,sort_keys=True,separators=(",",":")).encode();(private/"uniform-manifest.json").write_bytes(raw)
    return dict(status="STAGED_P05_ROUTE0_UNIFORM_GPU_INPUTS",exact_single_preflight_replay=True,source_binding_stage_exact=True,
                source_texture_arms=3,source_payload_bytes=196608,saved_color_lanes=12,uniform_variants=24,manifest_sha256=mesh.sha(raw),
                source_identifiers_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def stage(a):
    prior,survival=previous();src=a.binding/"GTPrivate";sr=json.loads(a.binding_stage.read_text())
    need(sr["status"]=="STAGED_P05_ROUTE0_UNIFORM_GPU_INPUTS" and sr["exact_single_preflight_replay"] and sr["source_binding_stage_exact"] and sr["uniform_variants"]==24,"inputs_receipt")
    raw=(src/"uniform-manifest.json").read_bytes();need(mesh.sha(raw)==sr["manifest_sha256"],"manifest_drift");manifest=json.loads(raw)
    cfgraw=(src/"input.json").read_bytes();cfg=json.loads(cfgraw);state=json.loads((src/"input-state.json").read_text())
    need(mesh.sha(cfgraw)==manifest["config_sha256"]==state["GTPrivate/input.json"] and cfg["runId"]==a.run_id and [i["ordinal"] for i in cfg["items"]]==list(range(3)),"config_identity")
    need(len(manifest["variants"])==len(set(manifest["variants"]))==24,"variant_population")
    with patch.object(sentinel,"EDITOR",EDITOR):s=sentinel.stage(a)
    old=survival["source_stage"]
    need(all(s[k]==old[k] for k in ("original_vertex_count","original_index_count","diagnostic_shader_sha256","selected_view_ordinal","selected_route_ordinal","source_mesh_geometry_exact","same_export_material_and_mesh_trace")),"prior_geometry_replay")
    p=a.probe;priv=p/"GTPrivate";priv.mkdir();rq=p/"GTMeshDrawRequest.json";raw=rq.read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_identity");q=json.loads(raw)
    need(mesh.sha((p/q["forcedPaths"][0]).read_bytes())==manifest["original_sha256"] and len(q["files"])==28,"original_shader_identity")
    (priv/"input.json").write_bytes(cfgraw);q["bindingConfigSha"]=mesh.sha(cfgraw)
    for i,x in enumerate(cfg["items"]):
        raw=(src/("t%d.raw"%i)).read_bytes();need(len(raw)==x["rawBytes"]==65536 and mesh.sha(raw)==x["rawSha"]==state["GTPrivate/t%d.raw"%i] and len(x["colorBits"])==4,"source_payload")
        (priv/("t%d.raw"%i)).write_bytes(raw)
    paths=[]
    for i,h in enumerate(manifest["variants"]):
        raw=(src/"uniform-shaders"/("%02d.shader"%i)).read_bytes();path="Assets/GTUniformRead%02d.shader"%i
        need(mesh.sha(raw)==h and not (p/path).exists(),"variant_drift")
        (p/path).write_bytes(raw);q["files"].append(dict(path=path,sha256=h));paths.append(path)
    q["uniformPaths"]=paths;need(len(q["files"])==len({f["path"] for f in q["files"]})==FILES,"file_population")
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    s.update(status="STAGED_P05_ROUTE0_UNIFORM_GPU",prior_uniform_preflight_run=49423415870,prior_survival_run=49390403334,
             request_sha256=mesh.sha(raw),source_binding_stage_exact=True,exact_single_preflight_replay=True,source_texture_arms=3,source_payload_bytes=196608,
             uniform_variants=24,staged_files_expected=FILES,draw_count_expected=DRAWS,background_count=2,readback_arms=list(ARMS),
             sentinel_staged_for_execution=False,sentinel_shader_staged_not_drawn=True,authored_camera_lighting=True,combined_variant_used=False)
    return s

def pixel(raw,i):return raw[16*i:16*i+16]
def vec(raw):return struct.unpack("<4f",raw)
def marker_mask(raw,clear):
    need(len(raw)==len(clear) and len(raw)%16==0,"marker_extent")
    hits=[];bad=0
    for i in range(len(raw)//16):
        p=pixel(raw,i)
        if p==pixel(clear,i):continue
        v=vec(p)
        if all(math.isfinite(x) and abs(x-y)<=0.00002 for x,y in zip(v[:3],(.125,.75,.25),strict=True)):hits.append(i)
        else:bad+=1
    return hits,bad

def classify_slice(a,b,clears,indices,width):
    need(len(a)==len(b)==len(clears[0])==len(clears[1]) and len(a)%16==0 and width in (3,4),"slice_extent")
    mask=set(indices);outside=sum((pixel(a,i)!=pixel(clears[0],i) or pixel(b,i)!=pixel(clears[1],i)) for i in range(len(a)//16) if i not in mask)
    same=sum(pixel(a,i)==pixel(b,i) for i in indices)
    distinct={pixel(a,i) for i in indices}
    stable=bool(indices and same==len(indices) and len(distinct)==1 and outside==0)
    counts=dict(finite_zero=0,finite_nonzero=0,nonfinite=0);value=None
    if stable:
        value=next(iter(distinct));v=vec(value)
        for x in v[:width]:
            k="nonfinite" if not math.isfinite(x) else "finite_zero" if x==0 else "finite_nonzero"
            counts[k]+=1
    return dict(coverage_pixels=len(indices),outside_changed_pixels=outside,background_independent_pixels=same,distinct_inside_values=len(distinct),stable_uniform_value=stable,
                lane_counts=counts,authored_padding_zero=(vec(value)[3]==0 if value is not None and width==3 else None)),value

def verify(a):
    prior,_=previous();s=json.loads(a.staged.read_text());p=a.probe;raw=(p/"GTMeshDrawRequest.json").read_bytes();q=json.loads(raw)
    need(s["status"]=="STAGED_P05_ROUTE0_UNIFORM_GPU" and mesh.sha(raw)==s["request_sha256"] and s["draw_count_expected"]==DRAWS and s["readback_arms"]==list(ARMS) and not s["combined_variant_used"],"stage_receipt")
    e=json.loads((p/"ProbeResults/gt-mesh-draw.json").read_text())
    need(e["requestSha256"]==s["request_sha256"] and e["unityVersion"]=="2021.3.45f2" and e["views"]==1 and e["draws"]==DRAWS and e["checkpoint"]==100 and e["currentDraw"]==DRAWS and e["textureBindings"]==3 and e["materialBindings"]==75 and all(e[k] is True for k in (*sentinel.old.FLAGS,"bindingInputExact","bindingReadabilityExact","bindingSamplerExact","sourceColorStorageExact","uniformRoutesVerified","floatTargetExact")),"editor_receipt")
    need(len(q["files"])==len({x["path"] for x in q["files"]})==FILES and all(mesh.sha((p/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    need(q["uniformPaths"]==["Assets/GTUniformRead%02d.shader"%i for i in range(24)] and set(q["uniformPaths"])<=set(x["path"] for x in q["files"]),"uniform_paths")
    priv=p/"GTPrivate";raw=(priv/"input.json").read_bytes();need(mesh.sha(raw)==q["bindingConfigSha"],"config_drift");cfg=json.loads(raw)
    need([x["ordinal"] for x in cfg["items"]]==list(range(3)) and all(mesh.sha((priv/("t%d.raw"%i)).read_bytes())==x["rawSha"] and (priv/("t%d.raw"%i)).stat().st_size==x["rawBytes"]==65536 for i,x in enumerate(cfg["items"])),"input_replay")
    def read(bg,arm):
        data=(p/"ProbeResults"/("view-0-bg%d-%s.rgba"%(bg,arm))).read_bytes();need(len(data)==EXTENT,"readback_extent");return data
    clears=[read(bg,"clear") for bg in range(2)]
    distinct=all(pixel(clears[0],i)!=pixel(clears[1],i) for i in range(EXTENT//16))
    masks=[];markers=[];rows=[];values={}
    for i,item in enumerate(cfg["items"]):
        mm=[marker_mask(read(bg,"arm%d-marker"%i),clears[bg]) for bg in range(2)]
        mask=mm[0][0];masks.append(mask)
        markers.append(dict(ordinal=i,marker_pixels=len(mask),bad_marker_pixels=[mm[0][1],mm[1][1]],same_background_masks=mask==mm[1][0],marker_valid=len(mask)==181 and mask==mm[1][0] and mm[0][1]==mm[1][1]==0))
        for case in prior["observed"]["rows"]:
            j=case["ordinal"];width=case["width"];arm="arm%d-uniform%02d"%(i,j)
            r,v=classify_slice(read(0,arm),read(1,arm),clears,mask,width);values[i,j]=v
            control=None
            if v is not None:
                if case["role"]=="source_texture_st_control":control=list(struct.unpack("<4i",v))==item["uvBits"]
                elif case["role"]=="saved_color_control":control=all(math.isfinite(x) for x in vec(v)) and color.color_compare(item["colorBits"],v)["matched"]
            rows.append(dict(material_ordinal=i,slice_ordinal=j,field_ordinal=case["field_ordinal"],width=width,role=case["role"],control_matches_source=control,**r))
    marker_valid=distinct and all(x["marker_valid"] for x in markers) and all(m==masks[0] for m in masks)
    stable=all(x["stable_uniform_value"] and x["authored_padding_zero"] is not False for x in rows)
    controls=[r for r in rows if r["role"]!="unsaved_source_field"];controls_pass=len(controls)==6 and all(r["control_matches_source"] is True for r in controls)
    same_unsaved=[j for j in range(24) if prior["observed"]["rows"][j]["role"]=="unsaved_source_field" and values[0,j] is not None and values[0,j]==values[1,j]==values[2,j]]
    return dict(status="OBSERVED_P05_ROUTE0_UNIFORM_GPU",prior_uniform_preflight_run=49423415870,prior_survival_run=49390403334,
                software_vulkan_editor=True,editor_complete=True,draw_count=DRAWS,completed_views=1,background_count=2,native_transient_texture_bindings=3,material_clone_bindings=75,
                all_staged_files_unchanged=True,source_payloads_replayed=True,source_color_storage_exact=True,exact_float_target=True,original_mesh_material_object_identity_verified=True,
                distinct_backgrounds=distinct,marker_rows=markers,all_marker_masks_equal=all(m==masks[0] for m in masks),positive_marker_valid=marker_valid,
                rows=rows,all_uniform_slices_stable=stable,source_controls_pass=controls_pass,stable_unsaved_slice_ordinals_across_materials=same_unsaved,
                valid_isolated_uniform_observation=marker_valid and stable and controls_pass,authored_camera_lighting=True,original_fragment_replaced_for_diagnostic=True,
                actual_original_runtime_binding_verified=False,actual_black_output_cause_verified=False,source_identifiers_published=False,source_payloads_published=False,
                numeric_values_published=False,original_pixels_published=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();direct.selftest();need(len(ARMS)==76 and DRAWS==2*len(ARMS),"population")
    a=struct.pack("<4f",.01,.02,.03,1)*4;b=struct.pack("<4f",.9,.7,.5,0)*4
    m=struct.pack("<4f",.125,.75,.25,1)
    need(marker_mask(m+a[16:],a)==([0],0),"marker_fixture")
    v=struct.pack("<4f",0,1,-2,0)
    q,x=classify_slice(v+a[16:],v+b[16:],[a,b],[0],3)
    need(q["stable_uniform_value"] and q["lane_counts"]==dict(finite_zero=1,finite_nonzero=2,nonfinite=0) and q["authored_padding_zero"] and x==v,"slice_fixture")
    q,x=classify_slice(v+a[16:],b,[a,b],[0],3);need(not q["stable_uniform_value"] and x is None,"slice_negative")
    print("GT_P05_ROUTE0_UNIFORM_GPU_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","inputs","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report","candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out","marker-preflight","binding","binding-stage"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-uniform-gpu-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q={"inputs":inputs,"stage":stage,"verify":verify}[a.mode](a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_ROUTE0_UNIFORM_GPU_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"prior_receipt","single_scope","survival_scope","capture_order","original_drift","exact_preflight_replay","color_stage","inputs_receipt","manifest_drift","config_identity","variant_population","prior_geometry_replay","request_identity","original_shader_identity","source_payload","variant_drift","file_population","marker_extent","slice_extent","stage_receipt","editor_receipt","file_drift","uniform_paths","config_drift","input_replay","readback_extent","paths"}
        print("GT_P05_ROUTE0_UNIFORM_GPU_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

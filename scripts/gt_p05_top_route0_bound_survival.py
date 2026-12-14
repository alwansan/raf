#!/usr/bin/env python3
"""Source-bound original route0 and discard-survival marker on the same mesh.
Isolated authored camera and lighting, not actual game/Android proof.
"""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_sentinel_draw as sentinel
from scripts import gt_p05_top_route0_source_binding as binding
from scripts import gt_p05_top_route0_predicate_components as predicate
mesh,need,BASE=sentinel.mesh,sentinel.need,sentinel.BASE
disc=sentinel.old.disc
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopRoute0BoundSurvivalProbe.cs")
PROOF=BASE/"p05-top-route0-predicate-components-actual-49387966121.json"
SENTINEL=BASE/"p05-top-route0-sentinel-draw-actual-49344785065.json"
ARMS=("clear",)+tuple("arm%d-%s"%(i,n) for i in range(5) for n in ("marker","survivor","original"))
DRAWS=32
FILES=28
ENTRY="gt_diag_keep_fs"
def previous():
    predicate.previous();binding.previous();sentinel.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49387966121 and r["head"]=="bf0611737fdd922bf1b74d299004fea4d0381a9c" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"] and q["sampled_value_lane_slice_complete"] and q["sampled_value_component_class"]=="a" and q["direct_condition_opcode"]=="OpINotEqual" and q["kill_branch_polarity"]=="true","predicate_receipt")
    s=json.loads(SENTINEL.read_text());v=s["observed"]["view"]
    need(s["run"]==49344785065 and s["head"]=="9e5d03ee0343b439c8a15cf4ba679db575a7dbe8" and s["conclusion"]=="success" and s["actual_observed"] and s["independent_aggregate_pass"] and s["cleanup_pass"] and s["artifact_api_and_upload_log_digest_agree"] and s["diagnostic_gate_pass"] and s["sentinel_finite_zero_class_only"] and v["positive_control_valid"] and v["sentinel_exact_marker_coverage"] and v["sentinel_classified_pixels"]==181,"sentinel_receipt")
    return s,q
def control_payload(raw,a):
    need(len(raw)==65536 and a in (0,255),"control_input")
    b=bytearray(raw)
    for i in range(0,len(b),16):b[i:i+8]=bytes([a,a,0,0,0,0,0,0])
    need(all(b[i+8:i+16]==raw[i+8:i+16] for i in range(0,len(b),16)),"control_rgb")
    return bytes(b)
def survival_shader(raw):
    text=raw.decode("utf-8");block=disc.mesh.block0(text);body=block.group()
    need(body.count("#pragma fragment gt_fs_main")==1 and ENTRY not in text and len(re.findall(r"\bdiscard\s*;",body))==1 and body.endswith("\nENDHLSL"),"survival_source")
    sig=re.findall(r"(?m)^[ \t]*gt_fs_SPIRV_Cross_Output\s+gt_fs_main\s*\(\s*gt_fs_SPIRV_Cross_Input\s+[A-Za-z_]\w*\s*\)",body)
    need(len(sig)==1,"survival_signature")
    wrapper=("float4 "+ENTRY+"(gt_fs_SPIRV_Cross_Input gt_diag_input) : SV_Target0 {\n"
             "    gt_fs_SPIRV_Cross_Output gt_diag_ignored = gt_fs_main(gt_diag_input);\n"
             "    return float4(0.125,0.75,0.25,1.0);\n}\n")
    changed=body.replace("#pragma fragment gt_fs_main","#pragma fragment "+ENTRY,1)
    changed=changed[:-len("ENDHLSL")]+wrapper+"ENDHLSL"
    need(changed.replace(wrapper,"",1).replace("#pragma fragment "+ENTRY,"#pragma fragment gt_fs_main",1)==body,"survival_reverse")
    return disc.replace_block(text,block,changed,"Hidden/GT/P05Route0SurvivalWitness")
def stage(a):
    prior,lanes=previous()
    src=a.binding/"GTPrivate";state=json.loads((src/"input-state.json").read_text())
    keys=["GTPrivate/input.json",*("GTPrivate/t%d.raw"%i for i in range(3))]
    need(all(k in state and mesh.sha((a.binding/k).read_bytes())==state[k] for k in keys),"source_binding_drift")
    cfg=json.loads((src/"input.json").read_text())
    need(cfg["runId"]==a.run_id and cfg["stName"]==cfg["textureName"]+"_ST" and [x["ordinal"] for x in cfg["items"]]==[0,1,2],"source_binding_config")
    sr=json.loads(a.binding_stage.read_text());need(sr["status"]=="STAGED_P05_ROUTE0_SOURCE_BINDING" and sr["exact_source_replay"] and sr["textures"]==sr["materials"]==3 and sr["bytes"]==196608,"source_binding_stage")
    with patch.object(sentinel,"EDITOR",EDITOR):s=sentinel.stage(a)
    old=prior["source_stage"]
    need(all(s[k]==old[k] for k in ("original_vertex_count","original_index_count","diagnostic_shader_sha256","selected_view_ordinal","selected_route_ordinal","source_mesh_geometry_exact","same_export_material_and_mesh_trace")),"prior_geometry_replay")
    p=a.probe;priv=p/"GTPrivate";priv.mkdir();rq=p/"GTMeshDrawRequest.json";raw=rq.read_bytes()
    need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    payloads=[]
    for i,x in enumerate(cfg["items"]):
        b=(src/("t%d.raw"%i)).read_bytes();need(len(b)==x["rawBytes"]==65536 and mesh.sha(b)==x["rawSha"] and x["format"]==12 and x["mips"]==1,"texture_input")
        payloads.append(b);(priv/("t%d.raw"%i)).write_bytes(b)
    for j,a8 in enumerate((0,255),3):
        b=control_payload(payloads[0],a8);need(b!=payloads[0],"control_distinct")
        cfg["items"].append(dict(cfg["items"][0],ordinal=j,rawSha=mesh.sha(b)))
        (priv/("t%d.raw"%j)).write_bytes(b)
    need(cfg["items"][3]["rawSha"]!=cfg["items"][4]["rawSha"],"control_distinct")
    c=json.dumps(cfg,sort_keys=True,separators=(",",":")).encode();(priv/"input.json").write_bytes(c)
    q["bindingConfigSha"]=mesh.sha(c)
    original=(p/q["forcedPaths"][0]).read_bytes();keep=survival_shader(original)
    # Source fragment body is exactly retained; the independent host compile
    # must retain the kill and its source alpha/scalar lane dependence.
    with tempfile.TemporaryDirectory(prefix="gt-keep-") as tmp:
        d=Path(tmp)
        vo,_=disc.compile_shader(original,d,"vert","gt_vs_main")
        vk,_=disc.compile_shader(keep,d,"vert","gt_vs_main")
        fo,_=disc.compile_shader(original,d,"frag","gt_fs_main")
        fk,dis=disc.compile_shader(keep,d,"frag",ENTRY)
        k=predicate.trace(dis,cfg["textureName"],[cfg["floatName"],cfg["stName"]])
        need(vo==vk and fo!=fk and k["sampled_value_lane_slice_complete"] and k["sampled_value_component_class"]=="a" and k["kill_branch_polarity"]==lanes["kill_branch_polarity"] and k["direct_condition"]["uniform_components"]==lanes["direct_condition"]["uniform_components"],"survival_host_guard")
    oldpath=q["valuePaths"][1];(p/oldpath).unlink();q["files"]=[f for f in q["files"] if f["path"]!=oldpath]
    path="Assets/GTRoute0Survival.shader";need(not (p/path).exists(),"survival_path")
    (p/path).write_bytes(keep);q["valuePaths"][1]=path;q["files"].append(dict(path=path,sha256=mesh.sha(keep)))
    need(len(q["files"])==len({f["path"] for f in q["files"]})==FILES,"file_population")
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    s.update(status="STAGED_P05_ROUTE0_BOUND_SURVIVAL",prior_predicate_run=49387966121,prior_binding_run=49385752761,prior_sentinel_run=49344785065,
             request_sha256=mesh.sha(raw),survival_shader_sha256=mesh.sha(keep),survival_original_vertex_equal=True,survival_host_kill_retained=True,
             survival_host_alpha_scalar_join=True,source_binding_stage_exact=True,source_texture_arms=3,alpha_only_control_arms=2,source_payload_bytes=196608,
             draw_count_expected=DRAWS,background_count=2,readback_arms=list(ARMS),staged_files_expected=FILES,
             sentinel_staged_for_execution=False,sentinel_shader_staged_not_drawn=False,authored_camera_lighting=True)
    return s
def marker_mask(data,bg):
    hit=mesh.mask(data,bg);good=[b and all(abs(data[4*i+j]-v)<=2 for j,v in enumerate((32,191,64))) for i,b in enumerate(hit)]
    return hit,good
def classify(reads):
    need(len(reads)==2 and all(set(x)==set(ARMS) for x in reads),"readback_population")
    distinct=all(max(abs(reads[0]["clear"][i+j]-reads[1]["clear"][i+j]) for j in range(3))>=32 for i in range(0,len(reads[0]["clear"]),4))
    rows=[];masks=[];survivors=[]
    for i in range(5):
        ms=[marker_mask(b["arm%d-marker"%i],b["clear"]) for b in reads]
        ss=[marker_mask(b["arm%d-survivor"%i],b["clear"]) for b in reads]
        original=[mesh.mask(b["arm%d-original"%i],b["clear"]) for b in reads]
        union=[a or b for a,b in zip(*original,strict=True)]
        mm=ms[0][1];sm=ss[0][1];masks.append(mm);survivors.append(sm)
        marker_ok=all(h==g and sum(g)==181 for h,g in ms) and ms[0][1]==ms[1][1]
        survival_ok=all(h==g for h,g in ss) and ss[0][1]==ss[1][1] and all(not a or b for a,b in zip(sm,mm,strict=True))
        indices=[j for j,h in enumerate(sm) if h]
        def pixel(b,j):return b["arm%d-original"%i][4*j:4*j+4]
        equal_rgb=sum(pixel(reads[0],j)[:3]==pixel(reads[1],j)[:3] for j in indices)
        nonzero_rgb=sum(pixel(reads[0],j)[:3]==pixel(reads[1],j)[:3] and any(pixel(reads[0],j)[:3]) for j in indices)
        rows.append(dict(ordinal=i,kind=("original_source" if i<3 else "alpha_zero_control" if i==3 else "alpha_full_control"),
                         marker_pixels=sum(mm),marker_valid=marker_ok,survival_pixels=sum(sm),survival_mask_valid=survival_ok,
                         original_rgb_union_pixels=sum(union),original_rgb_union_matches_survival=union==sm,
                         original_background_independent_rgb_survivors=equal_rgb,original_background_independent_nonzero_rgb_survivors=nonzero_rgb))
    geom=all(x==masks[0] for x in masks)
    valid=distinct and geom and all(x["marker_valid"] and x["survival_mask_valid"] for x in rows)
    return dict(backgrounds_distinct=distinct,all_marker_masks_equal=geom,valid_survival_observation=valid,rows=rows,
                alpha_only_control_survival_masks_differ=valid and survivors[3]!=survivors[4],
                source_survival_masks_differ=valid and len({tuple(x) for x in survivors[:3]})>1)
def verify(a):
    previous();s=json.loads(a.staged.read_text());p=a.probe;raw=(p/"GTMeshDrawRequest.json").read_bytes();q=json.loads(raw)
    need(s["status"]=="STAGED_P05_ROUTE0_BOUND_SURVIVAL" and mesh.sha(raw)==s["request_sha256"] and s["draw_count_expected"]==DRAWS and s["readback_arms"]==list(ARMS) and s["background_count"]==2 and s["source_binding_stage_exact"],"stage_receipt")
    e=json.loads((p/"ProbeResults/gt-mesh-draw.json").read_text())
    need(e["requestSha256"]==s["request_sha256"] and e["unityVersion"]=="2021.3.45f2" and e["views"]==1 and e["draws"]==DRAWS and e["checkpoint"]==100 and e["currentDraw"]==DRAWS and e["textureBindings"]==5 and e["materialBindings"]==15 and all(e[k] is True for k in (*sentinel.old.FLAGS,"bindingInputExact","bindingReadabilityExact","bindingSamplerExact")),"editor_receipt")
    need(len(q["files"])==len({x["path"] for x in q["files"]})==FILES and all(mesh.sha((p/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    original=(p/q["forcedPaths"][0]).read_bytes();keep=(p/q["valuePaths"][1]).read_bytes()
    need(keep==survival_shader(original) and mesh.sha(keep)==s["survival_shader_sha256"],"survival_replay")
    priv=p/"GTPrivate";config=(priv/"input.json").read_bytes();need(mesh.sha(config)==q["bindingConfigSha"],"config_drift")
    c=json.loads(config);need([x["ordinal"] for x in c["items"]]==list(range(5)),"texture_population")
    payloads=[(priv/("t%d.raw"%i)).read_bytes() for i in range(5)]
    need(all(len(b)==x["rawBytes"]==65536 and mesh.sha(b)==x["rawSha"] for b,x in zip(payloads,c["items"],strict=True)) and payloads[3]==control_payload(payloads[0],0) and payloads[4]==control_payload(payloads[0],255),"control_replay")
    for i in (3,4):need({k:v for k,v in c["items"][i].items() if k not in ("ordinal","rawSha")}=={k:v for k,v in c["items"][0].items() if k not in ("ordinal","rawSha")},"control_config")
    reads=[{k:(p/"ProbeResults"/("view-0-bg%d-%s.rgba"%(b,k))).read_bytes() for k in ARMS} for b in range(2)]
    need(all(len(x)==mesh.SIZE*mesh.SIZE*4 for b in reads for x in b.values()),"readback_extent")
    v=classify(reads)
    return dict(status="OBSERVED_P05_ROUTE0_BOUND_SURVIVAL",source_stage=s,unity_version=e["unityVersion"],software_vulkan_editor=True,
                original_mesh_material_object_identity_verified=True,editor_complete=True,draw_count=DRAWS,completed_views=1,background_count=2,
                native_transient_texture_bindings=5,material_clone_bindings=15,all_staged_files_unchanged=True,source_payloads_and_control_replay_exact=True,
                **v,authored_camera_lighting=True,original_fragment_body_with_diagnostic_wrapper=True,source_binding_override_only=True,
                source_identifiers_published=False,source_payloads_published=False,original_pixels_published=False,actual_game_visual_repair_verified=False,
                actual_runtime_native_route_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    previous();raw=bytes(range(256))*256
    need(control_payload(raw,0)!=control_payload(raw,255) and all(control_payload(raw,0)[i+8:i+16]==raw[i+8:i+16] for i in range(0,len(raw),16)),"control_fixture")
    # Two distinct backgrounds; original RGB can equal one clear without
    # becoming an inferred discard. Marker is independent of output color.
    def fixture(bg,zero=False):
        clear=bytes(bg)*(mesh.SIZE*mesh.SIZE);m=bytes((32,191,64,255))*181+clear[181*4:]
        zero_rgb=bytes((0,0,0,255))*181+clear[181*4:]
        out={"clear":clear}
        for i in range(5):
            out["arm%d-marker"%i]=m
            out["arm%d-survivor"%i]=clear if i==3 else m
            out["arm%d-original"%i]=clear if i==3 else zero_rgb
        return out
    a,b=fixture((0,0,0,255)),fixture((220,180,140,0))
    v=classify([a,b]);need(v["valid_survival_observation"] and v["alpha_only_control_survival_masks_differ"] and v["rows"][0]["original_rgb_union_matches_survival"] and v["rows"][0]["original_background_independent_nonzero_rgb_survivors"]==0,"classifier_fixture")
    b["arm0-survivor"]=b["clear"];need(not classify([a,b])["valid_survival_observation"],"classifier_negative")
    print("GT_P05_ROUTE0_BOUND_SURVIVAL_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report","candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out","marker-preflight","binding","binding-stage"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-bound-survival-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_ROUTE0_BOUND_SURVIVAL_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"predicate_receipt","sentinel_receipt","control_input","control_rgb","survival_source","survival_signature","survival_reverse","source_binding_drift","source_binding_config","source_binding_stage","prior_geometry_replay","request_sha","texture_input","control_distinct","survival_host_guard","survival_path","file_population","readback_population","stage_receipt","editor_receipt","file_drift","survival_replay","config_drift","texture_population","control_replay","control_config","readback_extent","paths"}
        print("GT_P05_ROUTE0_BOUND_SURVIVAL_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

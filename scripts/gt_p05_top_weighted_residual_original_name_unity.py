#!/usr/bin/env python3
"""Rank-one declaration-only original-name import versus admitted neutral native body.
Both arms use identical native keyword routing. No full project, player or production install.
"""
import argparse,contextlib,json,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_native_routes as native
from scripts import gt_p05_top_weighted_residual_raw_install as raw
from scripts.restore_builtin_shaders import exported_shader_identity

need=native.need
sha=native.old.sha
RAW=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-raw-install-actual-49092055701.json")
VALUES=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-material-values-actual-49094044349.json")
COUNTS=[16,5,8]
def previous():
    stage,same=raw.admission()
    r=json.loads(RAW.read_text());v=json.loads(VALUES.read_text());q=r["observed"];p=v["observed"]
    need(r["run"]==49092055701 and v["run"]==49094044349 and all(x["conclusion"]=="success" and x["independent_aggregate_pass"] and x["cleanup_pass"] for x in (r,v)),"prior_receipts")
    need(q["original_guid_preserved"] and q["declaration_only_rename"] and q["rollback_entire_asset_inventory_exact"] and q["source_scene_slots"]==10721 and q["source_all_owner_slots"]==10724 and not q["renamed_candidate_unity_compile_verified"],"raw_scope")
    need(p["selected_source_materials"]==3 and p["source_scene_slots"]==10721 and p["texture_pointer_partition"]=={"exact_external_trace_meta":6,"null_exact":3,"extra_slot":0} and all(x["missing"]==x["extra"]==x["mismatches"]==0 for x in p["saved_value_totals"].values()),"material_scope")
    return stage

def stage(a):
    prior=previous();captured=[]
    orig=native.named.extend
    def capture(tree,private,report):
        q=orig(tree,private,report)
        need(q["completed_phases"]==list(native.named.PHASES),"named_recovery")
        name=tree["m_ParsedForm"]["m_Name"]
        source=(private/"top-weighted-private.shader").read_text(encoding="utf-8")
        need(type(name) is str and name and exported_shader_identity(source)==name and name not in native.NAMES,"source_name")
        captured.append(name)
        return q
    with patch.object(native.named,"extend",side_effect=capture):st=native.stage(a)
    need(st==prior and len(captured)==1,"native_stage_replay")
    source=a.project/"Assets/GTNative1.shader";dest=a.project/"Assets/GTNative0.shader"
    neutral=source.read_bytes()
    need(sha(neutral)==prior["shader_sha256"][1],"neutral_shader_sha")
    renamed=raw.rename_only(neutral,captured[0])
    dest.write_bytes(renamed)
    need(dest.read_bytes()==renamed and source.read_bytes()==neutral and exported_shader_identity(renamed.decode("utf-8"))==captured[0],"renamed_bytes")
    return dict(status="STAGED_P05_TOP_ORIGINAL_NAME_UNITY",prior_native_run=49090239032,prior_raw_install_run=49092055701,prior_material_values_run=49094044349,exact_native_stage_replay=True,original_source_name_verified=True,declaration_only_difference=True,
        shader_sha256=[sha(renamed),sha(neutral)],request_sha256=prior["request_sha256"],expected_routes=COUNTS,source_exact_pairs=21,projected_pairs=8,source_scene_slots=10721,source_all_owner_slots=10724,
        same_export_guid_replayed_here=False,original_materials_staged=False,production=False,game=False,device=False,XAPK=False)

def verify(a):
    prior=previous();st=json.loads(a.staged.read_text())
    need(st["status"]=="STAGED_P05_TOP_ORIGINAL_NAME_UNITY" and st["exact_native_stage_replay"] and st["original_source_name_verified"] and st["declaration_only_difference"] and st["expected_routes"]==COUNTS,"stage_receipt")
    original=(a.project/"Assets/GTNative0.shader").read_bytes()
    neutral=(a.project/"Assets/GTNative1.shader").read_bytes()
    name=exported_shader_identity(original.decode("utf-8"))
    need(sha(original)==st["shader_sha256"][0] and sha(neutral)==st["shader_sha256"][1]==prior["shader_sha256"][1] and raw.rename_only(neutral,name)==original,"shader_bytes")
    request=(a.project/"GTNativeRequests.json").read_bytes()
    need(sha(request)==st["request_sha256"]==prior["request_sha256"],"request_sha")
    req=json.loads(request);u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==st["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-original-name-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            need(r["arm"]==i and r["shaderSha256"]==st["shader_sha256"][i],"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            path=a.project/("ProbeResults/Private%d/gt-native%d"%(i,i));data=path.read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            # Both arms are native keyword programs. Change only lookup identity,
            # not the route-table or module verifier.
            with patch.object(native,"NAMES",[name if i==0 else native.NAMES[1]]*2):
                rows,by,n=native.inspect_arm(data,1,req,a.decoder,Path(td))
            arms.append(dict(arm=i,compiled=True,errors=0,passes=rows,decoded_blobs=n));maps.append(by)
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    full=all(x["compiled"] and [r["paired_both"]+r["projected_both"] for r in x["passes"]]==COUNTS and all(r["extra_vs"]==r["extra_fs"]==0 and r["rows_without_execution_model"]==[0,0] for r in x["passes"]) for x in arms)
    return dict(status="OBSERVED_P05_TOP_ORIGINAL_NAME_UNITY",source_stage=st,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_full_exact=full,
        common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,
        original_name_compile_verified=bool(arms[0]["compiled"] and full),declaration_only_module_parity=bool(full and len(common)==equal==58),
        original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,postrestorer_recount_verified=False,same_export_guid_replayed_here=False,original_materials_staged=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous()
    neutral=('Shader "'+native.NAMES[1]+'" {\n// authored fixture\n}\n').encode()
    assert raw.rename_only(neutral,"Fixture/Original")==b'Shader "Fixture/Original" {\n// authored fixture\n}\n'
    for bad in (native.NAMES[1],"Fixture\nBad",'Fixture"Bad'):
        try:raw.rename_only(neutral,bad)
        except ValueError:pass
        else:raise AssertionError("invalid original name accepted")
    print("GT_P05_TOP_ORIGINAL_NAME_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-original-name-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_ORIGINAL_NAME_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipts","raw_scope","material_scope","named_recovery","source_name","native_stage_replay","neutral_shader_sha","renamed_bytes","stage_receipt","shader_bytes","request_sha","editor_receipt","shader_sha","bundle_sha","paths","shader_platform","keyword_table","pass_count","platform","pass_state","vertex_rows","row_identity","smolv","module_model","spirv_validation","spirv_strip"}
        print("GT_P05_TOP_ORIGINAL_NAME_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

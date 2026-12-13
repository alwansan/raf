#!/usr/bin/env python3
"""Rank-two original-name versus neutral declaration with identical admitted native bodies.
No full export, original material staging, player, production install or runtime claim.
"""
import argparse,contextlib,json,re,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_fixed_shadow as fixed
from scripts import gt_p05_second_weighted_residual_unity_pairs as prior
from scripts import gt_p05_second_weighted_residual_hybrid_routes as hybrid
from scripts.restore_builtin_shaders import exported_shader_identity

need=fixed.need
sha=fixed.sha
COUNTS=fixed.COUNTS
MODES=fixed.MODES
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-fixed-shadow-actual-49107976662.json")

def previous():
    fixed.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];s=q["source_stage"]
    need(r["run"]==49107976662 and r["head"]=="8e0dd7bb7a98fb46307ceb961c57d923797e2bc0" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["both_full_exact"] and q["all_four_native_passes_module_parity"] and q["common_route_stage_entries"]==q["equal_debug_stripped_module_sets"]==82 and q["different_debug_stripped_module_sets"]==0 and not q["original_runtime_keyword_mapping_verified"],"prior_scope")
    need(s["expected_routes"]==COUNTS and s["native_pass_count"]==4 and s["source_exact_pairs"]==33 and s["source_projected_pairs"]==8 and s["shadow_projection_bijective"] and s["source_bit_present_in_all_four"],"prior_stage")
    return s

def rename_only(data,old,new):
    text=data.decode("utf-8")
    need(type(new) is str and bool(new) and new!=old and re.fullmatch(r'[^"\\\x00-\x1f\x7f]+',new) is not None and exported_shader_identity(text)==old,"name_identity")
    matches=list(re.finditer(r'(?m)^Shader "'+re.escape(old)+r'" \{[ \t]*$',text))
    need(len(matches)==1,"name_header")
    m=matches[0];line=m.group();rep=line.replace('"'+old+'"','"'+new+'"',1)
    changed=text[:m.start()]+rep+text[m.end():]
    need(exported_shader_identity(changed)==new and changed[:m.start()]+line+changed[m.start()+len(rep):]==text,"name_roundtrip")
    return changed.encode("utf-8")

def stage(a):
    expected=previous();captured=[]
    original=prior.kr.shaderlab_layout
    def capture(parsed,passes,**kwargs):
        layout,details=original(parsed,passes,**kwargs)
        name=parsed["m_Name"]
        need(type(name) is str and bool(name) and name not in prior.NAMES and exported_shader_identity(layout)==name,"source_name")
        captured.append(name)
        return layout,details
    with patch.object(prior.kr,"shaderlab_layout",side_effect=capture):s=fixed.stage(a)
    need(s==expected and len(captured)==1,"fixed_replay")
    a0=a.project/"Assets/GTNative0.shader";a1=a.project/"Assets/GTNative1.shader"
    neutral=a0.read_bytes()
    need([sha(neutral),sha(a1.read_bytes())]==expected["shader_sha256"],"shader_replay")
    request=(a.project/"GTNativeRequests.json").read_bytes()
    need(sha(request)==expected["request_sha256"],"request_sha")
    req=json.loads(request);need(req["counts"]==COUNTS and req["modes"]==MODES and [len(x) for x in req["keys"]]==COUNTS,"request_scope")
    renamed=rename_only(neutral,prior.NAMES[0],captured[0])
    a1.write_bytes(neutral);a0.write_bytes(renamed)
    need(a0.read_bytes()==renamed and a1.read_bytes()==neutral,"written_bytes")
    return dict(status="STAGED_P05_SECOND_ORIGINAL_NAME",prior_fixed_shadow_run=49107976662,exact_fixed_stage_replay=True,original_source_name_verified=True,declaration_only_difference=True,expected_routes=COUNTS,source_exact_pairs=33,source_projected_pairs=8,native_pass_count=4,host_entrypoints=82,shader_sha256=[sha(renamed),sha(neutral)],request_sha256=sha(request),original_materials_staged=False,same_export_guid_replayed_here=False,production=False,game=False,device=False,XAPK=False)

def verify(a):
    expected=previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_SECOND_ORIGINAL_NAME" and s["expected_routes"]==COUNTS and s["exact_fixed_stage_replay"] and s["original_source_name_verified"] and s["declaration_only_difference"],"stage_receipt")
    paths=[a.project/("Assets/GTNative%d.shader"%i) for i in range(2)]
    original,neutral=[p.read_bytes() for p in paths]
    name=exported_shader_identity(original.decode("utf-8"))
    need(sha(neutral)==expected["shader_sha256"][0] and [sha(original),sha(neutral)]==s["shader_sha256"] and rename_only(neutral,prior.NAMES[0],name)==original,"shader_bytes")
    raw=(a.project/"GTNativeRequests.json").read_bytes()
    need(sha(raw)==s["request_sha256"]==expected["request_sha256"],"request_sha")
    req=json.loads(raw);need(req["counts"]==COUNTS and req["modes"]==MODES and [len(x) for x in req["keys"]]==COUNTS,"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==s["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-second-original-name-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            need(r["arm"]==i and r["shaderSha256"]==s["shader_sha256"][i]==sha(paths[i].read_bytes()),"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            data=(a.project/("ProbeResults/Private%d/gt-native%d"%(i,i))).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            # Both arms are native: reuse arm-zero's exact route table with only
            # the expected serialized name changed privately for bundle lookup.
            with patch.object(prior,"NAMES",[name if i==0 else prior.NAMES[0],prior.NAMES[1]]):
                rows,by=hybrid.inspect(data,0,req,a.decoder,Path(td))
            for p in rows:p["native_keyword_routing"]=True
            arms.append(dict(arm=i,compiled=True,errors=0,passes=rows));maps.append(by)
    full=all(x["compiled"] and [p["both_stages"] for p in x["passes"]]==COUNTS and all(p["extra_vs"]==p["extra_fs"]==0 and p["rows_without_execution_model"]==[0,0] for p in x["passes"]) for x in arms)
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    per=[dict(pass_ordinal=p,common=sum(k[0]==p for k in common),equal=sum(k[0]==p and maps[0][k]==maps[1][k] for k in common)) for p in range(4)]
    return dict(status="OBSERVED_P05_SECOND_ORIGINAL_NAME",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_full_exact=full,common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,per_pass_module_parity=per,original_name_compile_verified=bool(arms[0]["compiled"] and full),declaration_only_module_parity=bool(full and len(common)==equal==82),original_shadow_serialized_keyword_identity_verified=False,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,original_materials_staged=False,same_export_guid_replayed_here=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();fixed.selftest()
    old=prior.NAMES[0];fixture=('// synthetic\nShader "'+old+'" {\n// untouched\n}\n').encode()
    new=rename_only(fixture,old,"Fixture/Original")
    need(new==b'// synthetic\nShader "Fixture/Original" {\n// untouched\n}\n',"rename_control")
    for name in (old,"","bad\nname",'bad"name',"bad\\name"):
        try:rename_only(fixture,old,name)
        except ValueError:pass
        else:raise AssertionError("invalid_name_accepted")
    try:rename_only(fixture,"Fixture/Wrong","Fixture/Original")
    except ValueError:pass
    else:raise AssertionError("wrong_old_name_accepted")
    print("GT_P05_SECOND_ORIGINAL_NAME_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-second-original-name-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_ORIGINAL_NAME_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","prior_stage","name_identity","name_header","name_roundtrip","source_name","fixed_replay","shader_replay","request_sha","request_scope","written_bytes","stage_receipt","shader_bytes","editor_receipt","shader_sha","bundle_sha","paths"}
        print("GT_P05_SECOND_ORIGINAL_NAME_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

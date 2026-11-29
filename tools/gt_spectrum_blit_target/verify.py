"""Independent verifier for an authored-only Unity Vulkan target-routing witness.

Absence of writes to all three monitored targets is NOT proof of a backbuffer
write. This test is outside camera rendering; no game resource or native player
is imported or executed. Synthetic selftests cannot produce a raster receipt.
"""
import argparse
import base64
import copy
import hashlib
import json
from pathlib import Path

SIZE = 8
SENTINELS = ((12,34,56,255),(78,90,123,255),(145,167,189,255))
SIGNALS = {2:(51,102,204,255),5:(204,153,51,255)}
OVERLOADS = ("implicit","explicit_null","explicit_target")
CONTEXT = "editor_execute_method_outside_camera_render_main_camera_target_assigned"
TOLERANCE = 2

def require(ok, why):
    if not ok:
        raise ValueError(why)

def pixel_bytes(encoded):
    require(isinstance(encoded,str), "readback_not_string")
    raw=base64.b64decode(encoded,validate=True)
    require(len(raw)==SIZE*SIZE*4,"readback_size")
    return [tuple(raw[i:i+4]) for i in range(0,len(raw),4)]

def matches(pixels,color):
    return sum(all(abs(a-b)<=TOLERANCE for a,b in zip(p,color)) for p in pixels)

def verify(raw, run_id, exit_code, mode=None):
    require(exit_code==0,"editor_completion")
    require(raw["run_id"]==run_id and bool(run_id),"run_binding")
    require(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and bool(raw["renderer"]),
            "editor_backend")
    require(raw["context"]==CONTEXT and raw["authored_only"] is True and raw["linear"] is True
            and raw["completed"] is True and raw["size"]==SIZE and raw["shader_pass_count"]==7,
            "fixture_contract")
    formats=raw["target_graphics_formats"]
    require(len(formats)==3 and all(isinstance(x,str) and x for x in formats),"format_observation")
    require(mode is None or mode in OVERLOADS,"invalid_requested_mode")
    if mode is not None:
        require(raw.get("mode")==mode,"isolated_mode_binding")
    expected={(s,p,o) for s in (0,1) for p in (2,5) for o in OVERLOADS if mode is None or o==mode}
    observed={}
    count=SIZE*SIZE
    for row in raw["rows"]:
        key=(row["swap"],row["pass"],row["overload"])
        require(key in expected and key not in observed,"duplicate_or_invalid_case")
        s,p,o=key
        a,c=s,1-s
        require((row["active_object"],row["camera_object"],row["explicit_object"])==(a,c,2),
                "distinct_role_mapping")
        require(row["before_active"]==a and row["camera_target_before"]==c
                and row["camera_target_after"]==c and row["main_camera_before"] is True
                and row["main_camera_after"] is True,"camera_or_active_precondition")
        require(row["after_active"] in (-2,-1,0,1,2),"active_after_invalid")
        require(len(row["pre"])==len(row["post"])==3,"target_count")
        roles={a:"active",c:"camera",2:"explicit"}
        written=[]
        target_counts={}
        for i in range(3):
            pre=pixel_bytes(row["pre"][i])
            post=pixel_bytes(row["post"][i])
            require(matches(pre,SENTINELS[i])==count,"preclear_mismatch")
            unchanged=matches(post,SENTINELS[i])
            signal=matches(post,SIGNALS[p])
            require((unchanged,signal) in ((count,0),(0,count)),"mixed_or_unexpected_pixels")
            if signal==count:
                written.append(roles[i])
            target_counts[roles[i]]={"unchanged":unchanged,"pass_signal":signal}
        if o=="explicit_target":
            require(written==["explicit"],"explicit_positive_control")
        observed[key]={"swap":s,"pass":p,"overload":o,"written_roles":sorted(written),
                       "pixels_by_role":target_counts,
                       "active_after":roles.get(row["after_active"],
                                               "null" if row["after_active"]==-1 else "other")}
    require(set(observed)==expected,"missing_case")
    comparisons=[]
    for s in (0,1):
        for p in (2,5):
            if mode is not None:
                continue
            implicit=observed[(s,p,"implicit")]
            explicit_null=observed[(s,p,"explicit_null")]
            comparisons.append({"swap":s,"pass":p,
                "implicit_written_roles":implicit["written_roles"],
                "explicit_null_written_roles":explicit_null["written_roles"],
                "same_observed_destination":implicit["written_roles"]==explicit_null["written_roles"],
                "same_active_after":implicit["active_after"]==explicit_null["active_after"]})
    return {"status":"PASS_AUTHORED_UNITY_VULKAN_TARGET_OBSERVATION_ONLY",
            "run_id":run_id,"unity":raw["unity"],"backend":raw["backend"],"renderer":raw["renderer"],
            "context":CONTEXT,"target_graphics_formats":formats,"case_count":len(observed),
            "mode":mode or "all","explicit_positive_controls":sum(k[2]=="explicit_target" for k in observed),"target_readback_pixels":len(observed)*3*count*2,
            "comparisons":comparisons,"rows":[observed[key] for key in sorted(observed)],
            "no_monitored_write_is_not_backbuffer_proof":True,
            "original_game_runtime_verified":False,"source_allocation_format_verified":False,
            "water_rendering_verified":False,"android_device_verified":False,
            "production":False,"XAPK":False}

def encoded(color):
    return base64.b64encode(bytes(color)*(SIZE*SIZE)).decode("ascii")

def fixture():
    rows=[]
    for s in (0,1):
        for p in (2,5):
            for o in OVERLOADS:
                a,c=s,1-s
                pre=[encoded(x) for x in SENTINELS]
                post=pre[:]
                post[2 if o=="explicit_target" else c]=encoded(SIGNALS[p])
                rows.append(dict(swap=s,pass_=p,overload=o,active_object=a,camera_object=c,
                    explicit_object=2,before_active=a,after_active=c,camera_target_before=c,
                    camera_target_after=c,main_camera_before=True,main_camera_after=True,pre=pre,post=post))
                rows[-1]["pass"]=rows[-1].pop("pass_")
    return dict(run_id="authored-unit-test",unity="2021.3.45f2",backend="Vulkan",renderer="fixture",
        context=CONTEXT,authored_only=True,linear=True,completed=True,size=SIZE,shader_pass_count=7,
        target_graphics_formats=["fixture"]*3,rows=rows)

def selftest():
    raw=fixture()
    require(verify(raw,"authored-unit-test",0)["case_count"]==12,"positive_fixture")
    # Divergence is a legitimate observation, never forced to equality.
    different=copy.deepcopy(raw)
    r=different["rows"][0]
    r["post"]=r["pre"][:]
    r["post"][r["active_object"]]=encoded(SIGNALS[r["pass"]])
    require(not verify(different,"authored-unit-test",0)["comparisons"][0]["same_observed_destination"],
            "divergence_preserved")
    neither=copy.deepcopy(raw)
    neither["rows"][0]["post"]=neither["rows"][0]["pre"][:]
    require(verify(neither,"authored-unit-test",0)["comparisons"][0]["implicit_written_roles"]==[],
            "unobserved_not_backbuffer")
    bad=[]
    f=copy.deepcopy(raw); f["rows"][0]["pre"][0]=encoded(SIGNALS[2]); bad.append(f)
    f=copy.deepcopy(raw); f["rows"][2]["post"][2]=f["rows"][2]["pre"][2]; bad.append(f)
    f=copy.deepcopy(raw); f["rows"][0]["post"][0]=encoded((0,0,0,0)); bad.append(f)
    f=copy.deepcopy(raw); f["rows"][0]["post"][0]="YQ=="; bad.append(f)
    f=copy.deepcopy(raw); f["rows"].append(f["rows"][0]); bad.append(f)
    f=copy.deepcopy(raw); f["rows"][0]["main_camera_before"]=False; bad.append(f)
    f=copy.deepcopy(raw); f["run_id"]="stale"; bad.append(f)
    f=copy.deepcopy(raw); f["rows"].pop(); bad.append(f)
    for item in bad:
        try:
            verify(item,"authored-unit-test",0)
        except ValueError:
            pass
        else:
            raise ValueError("bad_fixture_accepted")
    try:
        verify(raw,"authored-unit-test",1)
    except ValueError:
        pass
    else:
        raise ValueError("failed_editor_accepted")
    print("GT_SPECTRUM_BLIT_TARGET_12_AUTHORED_VERIFIER_CONTROLS_PASS")
    for mode in OVERLOADS:
        isolated=copy.deepcopy(raw)
        isolated["mode"]=mode
        isolated["rows"]=[r for r in isolated["rows"] if r["overload"]==mode]
        result=verify(isolated,"authored-unit-test",0,mode)
        require(result["case_count"]==4 and result["mode"]==mode and not result["comparisons"],
                "isolated_full_mode")
        require(result["explicit_positive_controls"]==(4 if mode=="explicit_target" else 0),
                "positive_control_count")
        for why, bad, exit_code in (
            ("wrong_mode",{**isolated,"mode":"wrong"},0),
            ("missing_row",{**isolated,"rows":isolated["rows"][:-1]},0),
            ("editor_failed",isolated,1),
        ):
            try:
                verify(bad,"authored-unit-test",exit_code,mode)
            except ValueError:
                pass
            else:
                raise ValueError("isolated_"+why+"_accepted")
    print("GT_SPECTRUM_BLIT_TARGET_12_ISOLATION_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    p.add_argument("--raw",type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--run-id")
    p.add_argument("--exit-code",type=int)
    p.add_argument("--mode",choices=OVERLOADS)
    a=p.parse_args()
    if a.selftest:
        selftest()
        return
    require(a.raw is not None and a.out is not None and a.run_id and a.exit_code is not None,"arguments")
    require(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<=128*1024,"raw_receipt")
    payload=a.raw.read_bytes()
    result=verify(json.loads(payload),a.run_id,a.exit_code,a.mode)
    result["raw_sha256"]=hashlib.sha256(payload).hexdigest()
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("GT_SPECTRUM_BLIT_TARGET_SAFE",json.dumps(result,separators=(",",":")))

if __name__=="__main__":
    main()

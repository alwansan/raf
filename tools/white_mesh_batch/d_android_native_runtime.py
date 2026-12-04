"""Private runtime probe contract. Authored until actual Android execution.
The host generates input from authenticated same-run integrated bundle and
private native binding config; expected sample values never enter player input.
Host compares private receipt to independent source-chain oracle.
"""
from pathlib import Path
import json,re
from tools.white_mesh_batch import d_android_native_bundle as pack
from tools.white_mesh_batch import d_native_binding as binding
d=pack.d;bundle=d.bundle;need=d.need

def authored_calibration():
    """Independent deterministic BC1 linear / BC3 sRGB source-free oracle."""
    out=[]
    for label,fmt,srgb in (("authored_bc1",10,False),("authored_bc3",12,True)):
        raw,row=binding.native.base.calibration(fmt,srgb)
        row.update(label=label,raw_sha256=bundle.digest(raw),raw_hex=raw.hex())
        out.append(row)
    need(sum(len(l["points"]) for x in out for l in x["levels"])==170,"runtime_calibration_population")
    return out

def calibration_input(rows):
    return [{k:x[k] for k in ("label","raw_sha256","raw_hex","width","height","mips","format","srgb")}|{"levels":[{k:l[k] for k in ("level","width","height","points")} for l in x["levels"]]} for x in rows]

def make_input(cfg,run_id,bundle_sha):
    need(type(run_id) is str and bool(re.fullmatch(r"[0-9]+-[0-9]+",run_id)) and type(bundle_sha) is str and bool(re.fullmatch(r"[a-f0-9]{64}",bundle_sha)),"runtime_commitment")
    need(cfg["run_id"]==run_id and len(cfg["native_items"])==12 and len(cfg["materials"])==5,"runtime_input_population")
    rows=[]
    for x in cfg["native_items"]:
        need(type(x["label"]) is str and bool(x["label"]) and type(x["raw_sha256"]) is str and bool(re.fullmatch(r"[a-f0-9]{64}",x["raw_sha256"])) and type(x["srgb"]) is bool and x["format"] in (10,12),"runtime_texture_identity")
        need(all(type(x[k]) is int and x[k]>0 for k in ("width","height","mips")) and x["mips"]==len(x["levels"])<=max(x["width"],x["height"]).bit_length(),"runtime_input_population")
        sampler=x["source_sampler"]
        need(set(sampler)=={"filter_mode","aniso","mip_bias_bits","wrap_u","wrap_v","wrap_w"} and all(type(v) is int for v in sampler.values()),"runtime_texture_identity")
        levels=[]
        for i,l in enumerate(x["levels"]):
            w,h=max(1,x["width"]>>i),max(1,x["height"]>>i)
            need((l["level"],l["width"],l["height"])==(i,w,h) and 0<len(l["points"])<=64 and len(l["expected"])==4*len(l["points"]),"runtime_input_population")
            for point in l["points"]:
                need(set(point)=={"x","y"} and type(point["x"]) is int and type(point["y"]) is int and 0<=point["x"]<w and 0<=point["y"]<h,"runtime_input_population")
            need(len({(p["x"],p["y"]) for p in l["points"]})==len(l["points"]) and all(type(v) is int and 0<=v<=255 for v in l["expected"]),"runtime_input_population")
            levels.append(dict(level=i,width=w,height=h,points=[dict(x=p["x"],y=p["y"]) for p in l["points"]]))
        rows.append({k:x[k] for k in ("label","raw_sha256","width","height","mips","format","srgb","source_sampler")}|{"levels":levels})
    need(len({x["label"] for x in rows})==12 and sum(x["mips"] for x in rows)==134 and sum(len(l["points"]) for x in rows for l in x["levels"])==6524,"runtime_input_population")
    labels={x["label"] for x in rows};used=set();mats=[]
    for m in cfg["materials"]:
        names=set();slots=[]
        keywords=m["saved_keywords"]
        need(type(keywords) is list and all(type(k) is str and bool(k) for k in keywords) and keywords==sorted(set(keywords)),"runtime_material_identity")
        for s in m["slots"]:
            need(type(s["name"]) is str and bool(s["name"]) and s["name"] not in names and type(s["is_null"]) is bool and type(s["uv_bits"]) is list and len(s["uv_bits"])==4 and all(type(v) is int and -(1<<31)<=v<(1<<31) for v in s["uv_bits"]),"runtime_material_identity")
            names.add(s["name"])
            if s["is_null"]:need(s["label"]=="","runtime_material_identity")
            else:
                need(s["label"] in labels,"runtime_material_identity");used.add(s["label"])
            slots.append({k:s[k] for k in ("name","label","is_null","uv_bits")})
        mats.append(dict(saved_keywords=keywords,slots=slots))
    need(used==labels,"runtime_material_identity")
    need(sum(not s["is_null"] for m in mats for s in m["slots"])==29 and sum(s["is_null"] for m in mats for s in m["slots"])==16,"runtime_input_population")
    return dict(run_id=run_id,bundle_sha256=bundle_sha,items=rows,materials=mats,calibration=calibration_input(authored_calibration()))

def validate(cfg,run_id,bundle_sha,input_bytes,r):
    expected=bundle.packed(make_input(cfg,run_id,bundle_sha))
    need(input_bytes==expected and r["run_id"]==run_id and r["input_sha256"]==bundle.digest(expected) and r["bundle_sha256"]==bundle_sha,"runtime_commitment")
    need(r["android_player"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["linear"] is True and r["compute_supported"] is True,"runtime_environment")
    need(r.get("device_family") in {"lavapipe","swiftshader","other_or_unknown"} and r.get("bc1_supported") is True and r.get("bc3_supported") is True,"runtime_environment")
    need(r["shader_supported"] is True and r["shader_passes"]==4 and r["shader_properties"]==16,"runtime_shader")
    need(type(r["textures"]) is list and type(r["materials"]) is list and len(r["textures"])==12 and len(r["materials"])==5,"runtime_population")
    cal=authored_calibration()
    need(type(r.get("calibration")) is list and len(r["calibration"])==2,"runtime_calibration_population")
    cp=cb=0
    for item,row in zip(cal,r["calibration"],strict=True):
        need(all(row.get(k) is True for k in ("readable","device_format_supported")) and all(row.get(k)==item[k] for k in ("label","raw_sha256","width","height","mips","format","srgb")),"runtime_calibration_identity")
        p,b=binding.native.compare(item,row,False);cp+=p;cb+=b
    need(cp==170 and cb==0,"runtime_calibration_oracle")
    points=bad=0
    for item,row in zip(cfg["native_items"],r["textures"],strict=True):
        need(all(row[k] is True for k in ("readable","device_format_supported","sampler_exact")) and all(row[k]==item[k] for k in ("label","raw_sha256","width","height","mips","format","srgb")),"runtime_texture_identity")
        need(type(row["levels"]) is list and len(row["levels"])==item["mips"],"runtime_population")
        for l,observed in zip(item["levels"],row["levels"],strict=True):
            need(type(observed["samples"]) is list and len(observed["samples"])==len(l["points"])*4,"runtime_gpu_oracle")
        p,b=binding.native.compare(item,row,False);points+=p;bad+=b
    n=0
    for i,(m,row) in enumerate(zip(cfg["materials"],r["materials"],strict=True)):
        nn=sum(not s["is_null"] for s in m["slots"])
        need(row["ordinal"]==i and row["shader_identity"] is True and row["keywords_exact"] is True and row["nonnull"]==row["declared_texture_slots"]==row["runtime_pointer_uv_exact"]==nn,"runtime_material_identity")
        n+=nn
    need(points==6524 and bad==0 and n==29 and r["status"]=="OBSERVED" and r["phase"]=="complete" and not r.get("failure_category"),"runtime_gpu_oracle")
    return dict(status="OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME",native_textures=12,mips=134,gpu_points=points,gpu_mismatch_channels=bad,calibration_points=cp,calibration_mismatch_channels=cb,observed_device_family=r["device_family"],original_materials=5,runtime_texture_uv_edges=n,
                device_runtime_verified=True,original_renderer_draw_verified=False,original_game_runtime_verified=False,production=False,XAPK=False,original_payload_exported=False)

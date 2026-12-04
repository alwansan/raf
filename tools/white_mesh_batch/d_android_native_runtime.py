"""Private runtime probe contract. Authored until actual Android execution.
The host generates input from authenticated same-run integrated bundle and
private native binding config; expected sample values never enter player input.
Host compares private receipt to independent source-chain oracle.
"""
from pathlib import Path
import json,re,shutil,hashlib,argparse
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
    return dict(run_id=run_id,bundle_sha256=bundle_sha,transport_control=False,transport_bytes=0,items=rows,materials=mats,calibration=calibration_input(authored_calibration()))

def exact_runtime_input(cfg,run,sha,mesh_request=None,*,direct_request=None):
    p=make_input(cfg,run,sha)
    if mesh_request is not None:
        need(type(mesh_request) is dict and (set(mesh_request)=={"mesh_probe","mesh_bundle_sha256","mesh_ordinals"} or (set(mesh_request) in ({"mesh_probe","mesh_gpu_probe","mesh_bundle_sha256","mesh_ordinals"},{"mesh_probe","mesh_gpu_probe","mesh_raster_probe","mesh_bundle_sha256","mesh_ordinals"},{"mesh_probe","mesh_gpu_probe","mesh_raster_measurement","mesh_bundle_sha256","mesh_ordinals"}) and mesh_request["mesh_gpu_probe"] is True and all(k not in mesh_request or mesh_request[k] is True for k in ("mesh_raster_probe","mesh_raster_measurement")))) and mesh_request["mesh_probe"] is True and type(mesh_request["mesh_bundle_sha256"]) is str and bool(re.fullmatch(r"[a-f0-9]{64}",mesh_request["mesh_bundle_sha256"])) and mesh_request["mesh_bundle_sha256"]!=sha,"runtime_commitment")
        ids=mesh_request["mesh_ordinals"]
        need(type(ids) is list and len(ids)==4 and all(type(i) is int and 0<=i<5 for i in ids) and ids==sorted(set(ids)),"runtime_commitment")
        if mesh_request.get("mesh_gpu_probe"):need(ids==[0,1,2,4],"runtime_commitment")
        p.update(mesh_request)
    if direct_request is not None:
        from tools.white_mesh_batch.wm01_direct_raster import request_gate
        need(mesh_request is None,"runtime_commitment");request_gate(direct_request);p.update(direct_request)
    return bundle.packed(p)

def validate(cfg,run_id,bundle_sha,input_bytes,r,*,mesh_request=None,direct_request=None):
    expected=exact_runtime_input(cfg,run_id,bundle_sha,mesh_request,direct_request=direct_request)
    need((not r.get("mesh_receipt_json")) if mesh_request is None else (type(r.get("mesh_receipt_json")) is str and bool(r["mesh_receipt_json"])),"runtime_commitment")
    need(input_bytes==expected and r["run_id"]==run_id and r["input_sha256"]==bundle.digest(expected) and r["bundle_sha256"]==bundle_sha,"runtime_commitment")
    need(r.get("transport_control") is False and type(r.get("transport_bytes")) is int and r["transport_bytes"]==0,"runtime_guest_boundary")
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

def history():
    prior=json.loads(Path("clients/WHITE_MESH/actual-47283079532.json").read_text())
    v=prior["verify"]
    need(prior["run"]==47283079532 and prior["head"]=="9046dd6101a4e7abdfd4689eba092e5dc6a3f27b" and prior["conclusion"]=="success" and v["status"]==pack.PASS and v["material_rows_exact"]==5 and v["material_uv_slots_exact"]==45 and v["native_slots_exact"]==29 and v["null_slots_exact"]==16 and sum(r["negative_local_texture_path_ids"] for r in v["material_observations"])==14 and v["compressed_mip_levels"]==134 and v["device_runtime_verified"] is False,"runtime_pack_history")
    prior=json.loads(Path("clients/WHITE_MESH/actual-47284412986.json").read_text())
    b=prior["boot"];c=prior["comparison"]
    need(prior["run"]==47284412986 and prior["head"]=="4735c4ccad00fd862cec8557991813fd216119a5" and prior["conclusion"]=="success" and b["android_api"]==30 and b["backend"]=="Vulkan" and b["observed_device_family"]=="lavapipe" and b["bc1_supported"] is True and b["bc3_supported"] is True and b["compute_readback_exact"] is True and b["original_assets_loaded"] is False and c["passed"]==1,"runtime_boot_history")

def transport_history():
    previous=json.loads(Path("clients/WHITE_MESH/actual-47287070595.json").read_text())
    g=previous["guest"];v=previous["pack"];b=previous["build"]
    need(previous["run"]==47287070595 and previous["head"]=="457c37854777ca5f361b572036b99fd5b507c53d" and previous["conclusion"]=="failure" and v["status"]==pack.PASS and v["material_rows_exact"]==5 and v["material_uv_slots_exact"]==45 and b["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and g["observed_android_api"]==30 and g["ready_pulled"] is True and g["phase"]=="input_publish" and g["input_published"] is False,"runtime_transport_history")
    prior=json.loads(Path("clients/WHITE_MESH/actual-47292492317.json").read_text())
    o=prior["observation"];r=prior["receipt"];b=prior["build"]
    need(prior["run"]==47292492317 and prior["job"]==144903988233 and prior["head"]=="9ff1c4d6e05c564d4377ad6b64a477c642b975e1" and prior["conclusion"]=="success"
         and prior["artifact"]["id"]==15820322597 and o["status"]=="OBSERVED_AUTHORED_INTERNAL_TRANSPORT" and o["guest_api"]==30 and o["guest_abi"]=="x86_64"
         and o["actual_backend"]=="Vulkan" and o["device_family"]=="lavapipe" and o["payload_bytes"]==5500000 and o["distinct_payload_byte_values"]==256
         and all(o[k] is True for k in ("bundle_guest_bytes_exact","input_guest_bytes_exact","unity_final_hashes_exact"))
         and all(o[k] is False for k in ("original_assets_loaded","gpu_readback_verified","game_runtime","physical_phone","XAPK"))
         and r==dict(calibration_rows=0,material_rows=0,phase="complete",status="OBSERVED_TRANSPORT_ONLY",texture_rows=0)
         and b["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and b["build"]["probe_mode"]=="bundle"
         and prior["checkpoints"]==[dict(file=f,step=s,status="PASS") for f in ("bundle","input") for s in ("write","byte_compare","atomic_rename")],"runtime_transport_history")

def guest_gate(guest,build,run,*,mode="actual"):
    need(build["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and build["build"]["probe_mode"]=="bundle" and build["build"]["graphics_api"]=="Vulkan"
         and build["run_id"]==build["build"]["run_id"]==guest["run_id"]==run and build["build"]["apk_sha256"]==guest["apk_sha256"]
         and mode in {"actual","mesh"} and guest["mode"]==mode and (guest.get("mesh_guest_sha_exact") is True if mode=="mesh" else not guest.get("mesh_guest_sha_exact")) and guest["android_api"]==30 and guest["requested_gpu"]=="lavapipe"
         and guest["bundle_guest_sha_exact"] is True and guest["input_guest_sha_exact"] is True,"runtime_guest_boundary")

def pack_gate(v,run,sha):
    need(v.get("status")==pack.PASS and v.get("phase")=="complete" and v.get("run_id")==run and v.get("bundle_sha256")==sha and v.get("material_rows_exact")==5 and v.get("material_uv_slots_exact")==45 and v.get("native_slots_exact")==29 and v.get("null_slots_exact")==16 and v.get("container_exact_address_matches")==19 and v.get("compressed_mip_levels")==134 and v.get("serialized_shader_and_texture_pointers_exact") is True and v.get("material_numeric_value_equivalence_verified") is True and v.get("device_runtime_verified") is False,"runtime_pack_gate")

def sha_file(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def stage_files(a):
    history();transport_history()
    cfg=json.loads(a.config.read_text());v=json.loads(a.pack_receipt.read_text())
    need(a.bundle.is_file() and not a.bundle.is_symlink() and 0<a.bundle.stat().st_size<=512*1024**2,"runtime_pack_gate")
    sha=sha_file(a.bundle);pack_gate(v,a.run_id,sha)
    a.private.mkdir(mode=0o700)
    shutil.copyfile(a.bundle,a.private/"bundle")
    need(sha_file(a.private/"bundle")==sha,"runtime_commitment")
    data=bundle.packed(make_input(cfg,a.run_id,sha))
    need(0<len(data)<=2*1024**2,"runtime_input_population")
    (a.private/"input.json").write_bytes(data)
    return dict(status="PREPARED_WM01_D_ANDROID_NATIVE_RUNTIME",original_payload_exported=False,game_runtime=False,physical_phone=False,XAPK=False,calibration_points=170,original_points=6524,original_textures=12,original_materials=5)

def partial_observation(cfg,run,sha,input_bytes,r,*,mesh_request=None,direct_request=None):
    """Bounded observations of an authenticated receipt, not runtime admission.
    Never expose labels, values, hashes, private error messages or identifiers.
    Every count represents individually verified rows or levels only.
    """
    out=dict(receipt_commitment_exact=False,observations_are_admission=False)
    if type(r) is not dict:return out
    try:
        expected=exact_runtime_input(cfg,run,sha,mesh_request,direct_request=direct_request)
        exact=input_bytes==expected and r.get("run_id")==run and r.get("input_sha256")==bundle.digest(expected) and r.get("bundle_sha256")==sha
    except Exception:exact=False
    out["receipt_commitment_exact"]=exact
    if not exact:return out
    out["phase"]=r.get("phase") if r.get("phase") in {"start","input","environment","calibration","bundle_load","native_texture","materials","mesh_readback","direct_raster","complete"} else "unknown"
    out["failure_category"]=r.get("failure_category") if r.get("failure_category") in {"InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException","IndexOutOfRangeException"} else None
    out["observed_vulkan_environment"]=all(r.get(k) is True for k in ("android_player","linear","compute_supported")) and r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2"
    out["observed_device_family"]=r.get("device_family") if r.get("device_family") in {"lavapipe","swiftshader","other_or_unknown"} else None
    out["bc1_supported"]=r.get("bc1_supported") is True
    out["bc3_supported"]=r.get("bc3_supported") is True
    out["shader_supported_layout_exact"]=r.get("shader_supported") is True and r.get("shader_passes")==4 and r.get("shader_properties")==16
    def texture_rows(specs,rows,require_sampler):
        result=dict(rows_observed=0,identity_exact=0,levels_exact=0,points_compared=0,mismatch_channels=0,rows_complete_exact=0,invalid_levels=0,rows=[])
        if type(rows) is not list or len(rows)>len(specs):return result
        result["rows_observed"]=len(rows)
        for i,(item,row) in enumerate(zip(specs,rows)):
            q=dict(ordinal=i,identity_exact=False,levels_observed=0,levels_exact=0,points_compared=0,mismatch_channels=0,invalid_levels=0,complete_exact=False);result["rows"].append(q)
            if type(row) is not dict:continue
            flags=("readable","device_format_supported","sampler_exact") if require_sampler else ("readable","device_format_supported")
            q["identity_exact"]=all(row.get(k) is True for k in flags) and all(row.get(k)==item[k] for k in ("label","raw_sha256","width","height","mips","format","srgb"))
            if not q["identity_exact"]:continue
            result["identity_exact"]+=1
            levels=row.get("levels")
            if type(levels) is not list or len(levels)>len(item["levels"]):continue
            q["levels_observed"]=len(levels)
            for source,observed in zip(item["levels"],levels):
                try:
                    need(type(observed) is dict and all(observed.get(k)==source[k] for k in ("level","width","height")) and type(observed.get("samples")) is list and len(observed["samples"])==4*len(source["points"]),"runtime_gpu_oracle")
                    bad=sum(binding.native.base.raw_match(observed["samples"],source["expected"],item["srgb"]))
                    q["points_compared"]+=len(source["points"]);q["mismatch_channels"]+=bad
                    if bad==0:q["levels_exact"]+=1
                except Exception:q["invalid_levels"]+=1
            q["complete_exact"]=q["levels_exact"]==len(item["levels"]) and q["invalid_levels"]==q["mismatch_channels"]==0
            for k in ("levels_exact","points_compared","mismatch_channels","invalid_levels"):result[k]+=q[k]
            result["rows_complete_exact"]+=q["complete_exact"]
        return result
    out["calibration"]=texture_rows(authored_calibration(),r.get("calibration"),False)
    out["textures"]=texture_rows(cfg["native_items"],r.get("textures"),True)
    rows=r.get("materials")
    mat=dict(rows_observed=0,rows_exact=0,runtime_edges_exact=0,rows=[])
    if type(rows) is list and len(rows)<=len(cfg["materials"]):
        mat["rows_observed"]=len(rows)
        for i,(m,row) in enumerate(zip(cfg["materials"],rows)):
            nn=sum(not s["is_null"] for s in m["slots"])
            exact=type(row) is dict and row.get("ordinal")==i and row.get("shader_identity") is True and row.get("keywords_exact") is True and all(type(row.get(k)) is int and row[k]==nn for k in ("nonnull","declared_texture_slots","runtime_pointer_uv_exact"))
            mat["rows"].append(dict(ordinal=i,complete_exact=exact))
            if exact:mat["rows_exact"]+=1;mat["runtime_edges_exact"]+=nn
    out["materials"]=mat
    return out

def verify_files(a):
    history();transport_history()
    cfg=json.loads(a.config.read_text());v=json.loads(a.pack_receipt.read_text())
    sha=sha_file(a.private/"bundle");pack_gate(v,a.run_id,sha)
    need(sha_file(a.bundle)==sha,"runtime_commitment")
    guest=json.loads((a.private/"guest-safe.json").read_text())
    build=json.loads(a.build_receipt.read_text())
    guest_gate(guest,build,a.run_id)
    r=json.loads((a.private/"receipt.json").read_text())
    data=(a.private/"input.json").read_bytes()
    observed=partial_observation(cfg,a.run_id,sha,data,r)
    # Published before strict admission so an incomplete receipt cannot hide
    # verified partial GPU work or masquerade as full runtime success.
    a.partial=observed
    print("WM01_D_ANDROID_RUNTIME_PARTIAL "+json.dumps(observed,sort_keys=True))
    result=validate(cfg,a.run_id,sha,data,r)
    need(result["observed_device_family"]=="lavapipe","runtime_environment")
    return result|{"guest_api":30,"guest_abi":"x86_64","emulator":True,"physical_phone":False}

SAFE_RUNTIME={"runtime_transport_history","runtime_pack_history","runtime_boot_history","runtime_pack_gate","runtime_commitment","runtime_input_population","runtime_texture_identity","runtime_material_identity","runtime_environment","runtime_shader","runtime_population","runtime_gpu_oracle","runtime_calibration_population","runtime_calibration_identity","runtime_calibration_oracle","runtime_guest_boundary","native_D_asset_identity","native_D_readback_population"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("config","bundle","pack-receipt","private","out","build-receipt"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    try:r=(stage_files if a.mode=="stage" else verify_files)(a)
    except Exception as e:r=dict(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE_RUNTIME else "private_failure",original_game_runtime_verified=False,original_payload_exported=False,XAPK=False)
    if hasattr(a,"partial"):r["partial_observation"]=a.partial
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n")
    print("WM01_D_ANDROID_RUNTIME_"+a.mode.upper()+" "+json.dumps(r,sort_keys=True))
    return 0 if r["status"] in {"PREPARED_WM01_D_ANDROID_NATIVE_RUNTIME","OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME"} else 2
if __name__=="__main__":raise SystemExit(main())

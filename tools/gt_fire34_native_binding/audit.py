"""Join original Fire34 material saved state and BC3 mips to the recovered shader.
Isolated Unity material only; private source bytes/values/pixels never uploaded.
GPU reads are an authored ComputeShader Load witness, not original fragment draw.
"""
import argparse,json,math,shutil,struct
from hashlib import sha256
from pathlib import Path
from tools.gt_fire34_program_routes.audit import select_shader,need
from tools.gt_fire34_unity_candidate import audit as base
from tools.gt_fire34_texture_payload import audit as payload
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.gt_native_texture_route_sampler import proof as sampler_proof

STATUS="OBSERVED_FIRE34_ORIGINAL_MATERIAL_NATIVE_TEXTURE_ALPHA"
FALSE={**base.FALSE,"original_fragment_alpha_dependency_verified":False,
       "original_shader_draw_verified":False,"same_export_verified":False}
def number(x):
    need(type(x) in (float,int) and math.isfinite(x),"saved_numeric")
    return struct.unpack("<f",struct.pack("<f",x))[0]
def mapping(rows):
    need(type(rows) is list and len(rows)<=128,"saved_property_table")
    out={}
    for row in rows:
        if isinstance(row,(list,tuple)) and len(row)==2:k,v=row
        elif isinstance(row,dict) and set(row)=={"m_First","m_Second"}:k,v=row["m_First"],row["m_Second"]
        else:raise ValueError("saved_property_table")
        need(type(k) is str and bool(k) and k not in out,"saved_property_table")
        out[k]=v
    return out
def saved(mat,properties,keyword):
    p=mat["m_SavedProperties"];floats=mapping(p["m_Floats"]);colors=mapping(p["m_Colors"])
    ints=mapping(p.get("m_Ints",[]));declared={v["name"]:v["type"] for v in properties}
    need(len(declared)==3 and sum(v==4 for v in declared.values())==1,"saved_property_schema")
    need(not (set(floats)&set(colors) or set(floats)&set(ints) or set(colors)&set(ints)),"saved_property_alias")
    vals=[];selected=set()
    for name,kind in declared.items():
        if kind==4:continue
        if kind in (0,1):
            need(name not in floats and name not in ints,"saved_property_type")
            if name not in colors:continue
            value=colors[name];need(type(value) is dict and set(value)==set("rgba"),"saved_color_schema")
            v=[number(value[c]) for c in "rgba"]
        else:
            need(kind in (2,3) and name not in colors and name not in ints,"saved_property_type")
            if name not in floats:continue
            v=[number(floats[name])]
        vals.append(dict(name=name,type=kind,values=v));selected.add(name)
    if "m_ShaderKeywords" in mat:
        raw=mat["m_ShaderKeywords"];need(type(raw) is str,"saved_keyword_schema");valid=raw.split();invalid=[]
    else:
        valid=mat.get("m_ValidKeywords");invalid=mat.get("m_InvalidKeywords",[])
    need(type(valid) is list and type(invalid) is list and
         all(type(x) is str and bool(x) for x in valid+invalid) and
         len(set(valid+invalid))==len(valid+invalid),"saved_keyword_schema")
    need(keyword not in invalid,"saved_switch_invalid")
    return dict(savedProperties=vals,sourceSavedNumeric=len(vals),
                absentDeclaredNumeric=2-len(vals),
                otherSavedProperties=len((set(floats)|set(colors)|set(ints))-selected),
                savedKeywordEnabled=keyword in valid,otherSavedKeywords=len(set(valid+invalid)-{keyword}))
def sampler(tree):
    v=sampler_proof(tree).values
    bits=v[2] if v[2]<2**31 else v[2]-2**32
    return dict(filterMode=v[0],aniso=v[1],biasBits=bits,wrapU=v[3],wrapV=v[4],wrapW=v[5])
def original_alpha(raw,w,h,mips):
    rows=payload.layout(w,h,mips,12)
    need(sum(row[3] for row in rows)==len(raw),"native_extent")
    return [list(payload.decode_level(raw[o:o+n],mw,mh,12).getchannel("A").getdata())
            for mw,mh,o,n in rows]
def prepare(a,out):
    report=base.prepare(a.original,a.manifest,a.project,a.private,a.out,a.run_id,a.editor)
    packet=json.loads((a.private/"packet.json").read_text())
    out.update(phase="source_material")
    data={}
    def capture(mat,name,uv,tree,tex):
        need(name==packet["textureSlot"] and type(uv) is tuple and len(uv)==4,"source_slot_identity")
        data.update(saved(mat,packet["properties"],packet["keyword"]))
        data.update(runId=a.run_id,candidateSha=packet["sha"],textureSlot=name,uv=[number(x) for x in uv])
        need((tree.get("m_Width"),tree.get("m_Height"),tree.get("m_TextureFormat"),tree.get("m_MipCount"),
              tree.get("m_CompleteImageSize"),tree.get("m_TextureDimension"),tree.get("m_ImageCount"))==
             (32,32,12,6,1392,2,1),"native_descriptor")
        need(tree.get("m_ColorSpace") in (0,1) and tree.get("m_LightmapFormat")==0 and
             tree.get("m_MipsStripped",0) in (0,None),"native_color_usage")
        data.update(width=32,height=32,format=12,mips=6,srgb=tree["m_ColorSpace"]==1,**sampler(tree))
        rel,(kind,n,digest),off,size=payload.stream_request(tree,tex,zip2.manifest(a.manifest.parent))
        need((kind,n,size)==("split",1779131136,1392) and
             pixels.authenticated_provider_pins(a.manifest).get(rel.split("/")[-1])==(n,digest),"provider_identity")
        data["request"]=(rel,n,digest,off,size)
    select_shader(a.original,a.manifest,admit_material=capture)
    need("request" in data,"source_material")
    out.update(phase="provider",source_material_links=1,source_texture_links=1)
    rel,n,digest,off,size=data.pop("request")
    need(shutil.disk_usage(a.manifest.parent).free>=n+1024**3,"provider_disk_budget")
    payload.sparse_checkout.select_provider(a.manifest.parent,rel,"split")
    need(zip2.manifest(a.manifest.parent).get(rel)==("split",n,digest),"provider_identity")
    raw=payload.verified_split_range(a.manifest.parent/"Raft"/rel,n,digest,off,size)
    expected=original_alpha(raw,32,32,6)
    need([len(x) for x in expected]==[1024,256,64,16,4,1] and
         (expected[0].count(0),sum(0<v<255 for v in expected[0]),expected[0].count(255))==(365,542,117),
         "prior_alpha_population")
    data["rawSha"]=sha256(raw).hexdigest()
    (a.private/"native.raw").write_bytes(raw)
    (a.private/"native.json").write_text(json.dumps(data),encoding="utf-8")
    need(a.compute.is_file() and base.safe_path(a.compute) and a.compute.stat().st_size<=16384,"authored_compute")
    shutil.copyfile(a.compute,a.project/"Assets/ReadFireAlpha.compute")
    (a.project/"ProjectSettings/ProjectSettings.asset").write_text(
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: Fire34Native\n  m_ActiveColorSpace: 1\n")
    out.update(report,status="FIRE34_NATIVE_BINDING_STAGED",phase="complete",
        source_provider_sha_verified=True,source_native_bytes=1392,source_native_mips=6,
        saved_numeric_count=data["sourceSavedNumeric"],absent_declared_numeric_count=data["absentDeclaredNumeric"],
        other_saved_property_count=data["otherSavedProperties"],other_saved_keyword_count=data["otherSavedKeywords"])
def compare_alpha(raw,levels):
    expected=original_alpha(raw,32,32,6)
    need(type(levels) is list and len(levels)==len(expected),"gpu_level_population")
    counts=[];mismatch=0;max_error=0.
    for i,(r,e) in enumerate(zip(levels,expected)):
        a=r.get("alpha")
        need(r.get("level")==i and type(a) is list and len(a)==len(e),"gpu_texel_population")
        need(all(type(x) in (int,float) and math.isfinite(x) and 0<=x<=1 for x in a),"gpu_alpha_range")
        diffs=[abs(x*255-y) for x,y in zip(a,e)]
        mismatch+=sum(d>1.01 for d in diffs);max_error=max(max_error,max(diffs))
        counts.append(len(a))
    return dict(gpu_alpha_mips=len(counts),gpu_alpha_texels=sum(counts),gpu_alpha_mismatches=mismatch,
                max_alpha_error_lsb=round(max_error,6))
def verify(a,out):
    reg=base.verify(a.private,a.run_id,a.exit_code)
    out.update({k:v for k,v in reg.items() if k not in ("status","failure_reason")})
    out.update(status="INCONCLUSIVE",phase="registration",registration_pass=reg["status"]==base.STATUS)
    path=a.private/"native-result.json"
    if path.is_file() and base.safe_path(path) and path.stat().st_size<=131072:
        r=json.loads(path.read_text());phase=r.get("phase")
        if phase in ("begin","texture","sampler","material","gpu","complete"):out["native_phase"]=phase
    need(reg["status"]==base.STATUS,"registration_inconclusive")
    need(path.is_file() and base.safe_path(path) and 0<path.stat().st_size<=131072,"native_receipt_missing")
    native=json.loads((a.private/"native.json").read_text());raw=(a.private/"native.raw").read_bytes()
    packet=json.loads((a.private/"packet.json").read_text())
    need(native["runId"]==r.get("runId")==packet["runId"]==a.run_id and
         native["candidateSha"]==r.get("candidateSha")==packet["sha"] and
         native["rawSha"]==r.get("rawSha")==sha256(raw).hexdigest() and len(raw)==1392,"native_identity")
    out.update(phase="native_verify",raw_identity=True)
    required={"textureDescriptorMatched":True,"samplerMatched":True,"textureBound":True,"uvMatched":True,
              "savedKeywordMatched":True,"savedNumericMatched":native["sourceSavedNumeric"]}
    for k,v in required.items():
        observed=r.get(k)
        need(type(observed) is type(v),"native_observation_type")
        out[k]=observed
    out.update(compare_alpha(raw,r["levels"]),saved_numeric_count=native["sourceSavedNumeric"],
               absent_declared_numeric_count=native["absentDeclaredNumeric"],
               other_saved_property_count=native["otherSavedProperties"],
               other_saved_keyword_count=native["otherSavedKeywords"])
    need(r.get("phase")=="complete" and all(out[k]==v for k,v in required.items()) and
         out["gpu_alpha_mips"]==6 and out["gpu_alpha_texels"]==1365 and out["gpu_alpha_mismatches"]==0,"native_contract")
    out.update(status=STATUS,phase="complete",isolated_original_texture_binding_verified=True,
               isolated_original_saved_properties_verified=True,authored_compute_alpha_load_verified=True,
               original_material_binding_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","private","out","editor","compute"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1);a=p.parse_args()
    need(a.out is not None and base.safe_path(a.out) and not a.out.exists(),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="stage",**FALSE)
    try:
        (prepare if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        safe={"saved_numeric","saved_property_table","saved_property_schema","saved_property_alias","saved_property_type",
              "saved_color_schema","saved_keyword_schema","saved_switch_invalid","source_slot_identity","native_descriptor",
              "native_color_usage","provider_identity","source_material","provider_disk_budget","prior_alpha_population",
              "authored_compute","registration_inconclusive","native_receipt_missing","native_identity","native_observation_type",
              "gpu_level_population","gpu_texel_population","gpu_alpha_range","native_contract","native_extent"}
        out.update(status="INCONCLUSIVE",failure_reason=str(exc) if str(exc) in safe else "unclassified_"+type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("FIRE34_NATIVE_BINDING_STAGED",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())

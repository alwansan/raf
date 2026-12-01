"""Source-free reproduction of missing rank2 editor receipt.

No ZIP2 checkout, AssetRipper export, original texture/shader/Material,
or game data. The authored four-pass fixture exercises the same C# observer
and guarded Unity launch. It is not a substitute for original candidate proof.
"""
import argparse,hashlib,json,re,struct,zlib
from pathlib import Path
from tools.gt_distinct_rank_mip_import import audit as mip
from tools.gt_top_engine_mip_import import audit as base

HERE=Path(__file__).parent
ROOT=HERE.parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46548927657.json")
PROBE_HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46575365378.json")
PHASES=("entry","environment","guard","shader_import","variant_registration","material_A","native_B","material_B","rollback_A","complete")
MODES=("ForwardBase","ForwardAdd","Deferred","ShadowCaster")
COUNTS=(8,13,8,4)
FILES=("MipImportValidation.cs","Rank2MaterialAdmission.cs")
need=base.need

def history():
    h=json.loads(HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46548927657 and h["head"]=="67aabb602e14778200ffba5bc78ad70ae83bdca6" and h["conclusion"]=="failure"
         and h["seven_authored_controls_success"] is True and h["private_source_stage_success"] is True
         and r["status"]=="INCONCLUSIVE" and r["editor_guard_run_matches"] is True
         and r["editor_receipt_present"] is False and r["unity_step_exit"]==1,"historical_missing_receipt")

def compile_failure_history():
    h=json.loads(PROBE_HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46575365378 and h["head"]=="5f586da1adfdb3ebcc7ca24dc33529106ac5f0aa" and h["conclusion"]=="failure"
         and r["status"]=="OBSERVED_AUTHORED_PRE_RECEIPT_FAILURE" and r["child_exit"]==1
         and r["method_entered"] is False and r["checkpoints"]==[]
         and r["csharp_error_codes"]==["CS1061"] and r["log_categories"]==["script_compilation_failed"]
         and [(x["file"],x["line"],x["column"]) for x in r["authored_csharp_locations"]]==[("Rank2MaterialAdmission.cs",103,65),("Rank2MaterialAdmission.cs",103,144)]
         and h["source_review"]["missing_item_fields"]==["png_sha256","meta_sha256"],"historical_compile_failure")

def once(text,old,new):
    need(text.count(old)==1,"observer_instrumentation_anchor")
    return text.replace(old,new,1)

def observer_sources():
    b=mip.editor_source((ROOT/"gt_top_engine_mip_import/MipImportValidation.cs").read_text())
    b=once(b,"public static class MipImportValidation","public static partial class MipImportValidation")
    b=once(b,"public static void Run(){","public static void UnusedTextureOnlyRun(){")
    c=(ROOT/"gt_distinct_rank_material_admission/Rank2MaterialAdmission.cs").read_text()
    # CS1061 was reproduced before method entry at the two rollback accesses.
    # Add the two already staged JSON commitments to the disposable Item DTO.
    # Do not alter the shared historical base or retry the original-source workflow.
    need("i.png_sha256" in c.splitlines()[102] and "i.meta_sha256" in c.splitlines()[102],"compile_failure_source_line")
    b=once(b,"public class Item { public string label,raw_file,raw_sha256,png_file,meta_file,asset_path,guid;",
           "public class Item { public string label,raw_file,raw_sha256,png_file,meta_file,asset_path,guid,png_sha256,meta_sha256;")
    marker=""" static void RankProbeCheckpoint(string priv,string run,string phase){
   Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);
   string p=Path.Combine(priv,"checkpoint-"+phase);
   Need(!File.Exists(p)&&!File.Exists(p+".tmp"));
   File.WriteAllText(p+".tmp",run+"\\n"+phase+"\\n");
   File.Move(p+".tmp",p);
 }
"""
    c=once(c," public static void Run(){",marker+" public static void Run(){")
    c=once(c,'   try{\n     r.phase="environment";','   try{\n     RankProbeCheckpoint(priv,run,"entry");\n     r.phase="environment";')
    for p in PHASES[1:]:
        a='r.phase="'+p+'";'
        c=once(c,a,a+"RankProbeCheckpoint(priv,run,r.phase);")
    return b,c

def guid(label):
    return hashlib.sha256(("GT-authored-rank2-"+label).encode()).hexdigest()[:32]

def png(rgba,w=1024,h=1024):
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    row=b"\0"+bytes(rgba)*w
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(row*h,9))+chunk(b"IEND",b"")

def bc3(index):
    data=[]
    for level in range(11):
        w=max(1,1024>>level)
        # Entirely authored block endpoints and indices. No original pixels.
        color=(0xf800,0x07e0,0x001f)[(level+index)%3]
        block=bytes([255,0])+bytes(6)+struct.pack("<HHI",color,0,0)
        data.append(block*(((w+3)//4)**2))
    raw=b"".join(data);need(len(raw)==1398128,"authored_bc3_extent")
    return raw

def metadata(g,importer,body):
    return ("fileFormatVersion: 2\nguid: "+g+"\n"+importer+":\n"+body).encode()

def texture_meta(g,srgb):
    return metadata(g,"TextureImporter","  externalObjects: {}\n  serializedVersion: 12\n  mipmaps:\n    mipMapMode: 0\n    enableMipMap: 1\n    sRGBTexture: %d\n  isReadable: 1\n  textureType: 0\n  textureShape: 1\n  maxTextureSize: 2048\n  textureSettings:\n    serializedVersion: 2\n    filterMode: 0\n    aniso: 1\n    mipBias: 0\n    wrapU: 1\n    wrapV: 1\n    wrapW: 1\n  nPOTScale: 0\n  textureCompression: 0\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"%int(srgb))

def shader():
    properties=[f'_Tex{i} ("Authored {i}", 2D) = "white" {{}}' for i in range(4)]
    properties += [f'_Float{i} ("Authored Float {i}", Float) = 0' for i in range(12)]
    lines=['Shader "GTAuthored/RankAdmissionProbe" {','Properties {',*properties,'}','SubShader {']
    for mode in MODES:
        lines += ['Pass {','Tags {"LightMode"="'+mode+'"}','CGPROGRAM','#pragma target 3.0','#pragma vertex vert','#pragma fragment frag']
        lines += ['#pragma multi_compile __ GT_AUTH_'+str(i) for i in range(4)]
        lines += ['#include "UnityCG.cginc"','float4 vert(float4 p:POSITION):SV_POSITION {return UnityObjectToClipPos(p);}',
                  'float4 frag():SV_Target {return float4(0.2,0.4,0.6,1);}','ENDCG','}']
    lines += ['}','Fallback Off','}']
    return ("\n".join(lines)+"\n").encode()

def material(sg,texture_guids):
    header=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n"
            "  serializedVersion: 8\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_Name: GTAuthoredRankAdmission\n"
            "  m_Shader: {fileID: 4800000, guid: "+sg+", type: 3}\n  m_ValidKeywords: []\n  m_InvalidKeywords: []\n"
            "  m_LightmapFlags: 4\n  m_EnableInstancingVariants: 0\n  m_DoubleSidedGI: 0\n  m_CustomRenderQueue: -1\n"
            "  stringTagMap: {}\n  disabledShaderPasses: []\n  m_SavedProperties:\n    serializedVersion: 3\n    m_TexEnvs:\n")
    rows=[]
    for i in range(4):
        ptr=("{fileID: 2800000, guid: "+texture_guids[i]+", type: 3}") if i<3 else "{fileID: 0}"
        rows += [f"    - _Tex{i}:",f"        m_Texture: {ptr}","        m_Scale: {x: 1, y: 1}","        m_Offset: {x: 0, y: 0}"]
    return (header+"\n".join(rows)+"\n    m_Ints: []\n    m_Floats: []\n    m_Colors: []\n  m_BuildTextureStacks: []\n").encode()

def write_blob(private,label,path,g,fid,raw,meta):
    b=label+".bytes";m=label+".meta.bytes"
    (private/b).write_bytes(raw);(private/m).write_bytes(meta)
    return dict(asset_path=path,blob=b,meta_blob=m,sha256=base.digest(raw),meta_sha256=base.digest(meta),guid=g,file_id=fid)

def stage(a,out):
    history();compile_failure_history();need(not a.private.exists() and not a.project.exists(),"fresh_probe")
    a.private.mkdir(mode=0o700);ed=a.project/"Assets/Editor";ed.mkdir(parents=True)
    b,c=observer_sources()
    (ed/FILES[0]).write_text(b);(ed/FILES[1]).write_text(c)
    for rel,content in {"Packages/manifest.json":'{"dependencies":{}}\n',"ProjectSettings/ProjectVersion.txt":"m_EditorVersion: 2021.3.45f2\n","ProjectSettings/ProjectSettings.asset":"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTAuthoredRankAdmissionProbe\n  m_ActiveColorSpace: 1\n"}.items():
        p=a.project/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
    gs=[guid(str(i)) for i in range(3)];sg=guid("shader");mg=guid("material")
    cfg=dict(run_id=a.run_id,items=[],slots=[],passes=[],saved_keywords=[])
    for i,g in enumerate(gs):
        label="rank2_tex%d"%i;srgb=i!=1
        raw=bc3(i);p=png((21+30*i,35+31*i,92+15*i,255));meta=texture_meta(g,srgb)
        names=(label+".raw",label+".png.bytes",label+".meta.bytes")
        for n,d in zip(names,(raw,p,meta)):(a.private/n).write_bytes(d)
        cfg["items"].append(dict(label=label,raw_file=names[0],raw_sha256=base.digest(raw),png_file=names[1],meta_file=names[2],
             png_sha256=base.digest(p),meta_sha256=base.digest(meta),asset_path=f"Assets/GTSource/{i}/Authored.png",
             guid=g,file_id=2800000,width=1024,height=1024,mips=11,format=12,srgb=srgb,source_sampler=base.AUTHORED_SAMPLER,
             material_link_enabled=False,levels=[]))
    for i in range(4):cfg["slots"].append(dict(name="_Tex%d"%i,label=("rank2_tex%d"%i) if i<3 else "",is_null=i==3,uv_bits=[1065353216,1065353216,0,0]))
    for mode,n in zip(MODES,COUNTS):cfg["passes"].append(dict(mode=mode,variants=[dict(keywords=["GT_AUTH_"+str(j) for j in range(4) if k&(1<<j)]) for k in range(n)]))
    raw=shader()
    cfg["shader"]=write_blob(a.private,"shader","Assets/GTLink/Shader/Authored.shader",sg,4800000,raw,metadata(sg,"ShaderImporter","  externalObjects: {}\n  defaultTextures: []\n  nonModifiableTextures: []\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"))
    raw=material(sg,gs)
    cfg["material"]=write_blob(a.private,"material","Assets/GTLink/Material/Authored.mat",mg,2100000,raw,metadata(mg,"NativeFormatImporter","  externalObjects: {}\n  mainObjectFileID: 2100000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"))
    fixed=raw
    for g in gs:fixed=base.patch_texture_pointer(fixed,g,2800000)
    need(len(fixed)==len(raw) and sum(x!=y for x,y in zip(raw,fixed))==3,"authored_pointer_bytes")
    cfg["fixed_sha256"]=base.digest(fixed);(a.private/"native-material.bytes").write_bytes(fixed)
    base.dump(a.private/"binding.json",cfg);base.dump(a.private/"input.json",{"run_id":a.run_id,"authored_only":True})
    out.update(status="PREPARED_AUTHORED_ONLY",authored_textures=3,authored_materials=1,authored_shader_passes=4,original_source_acquired=False)

def log_categories(private):
    # Return only fixed enum values, compiler error IDs, and line/column of
    # the two authored observer scripts; never return a raw log line or path.
    codes=set();locations=set();flags=set()
    for name in ("editor.log","editor-stdout.log"):
        p=private/name
        if not p.is_file():continue
        with p.open(encoding="utf8",errors="replace") as f:
            for line in f:
                for c in re.findall(r"\berror\s+(CS[0-9]{4})\b",line,re.I):codes.add(c.upper())
                for name,lin,col,c in re.findall(r"(MipImportValidation\.cs|Rank2MaterialAdmission\.cs)\((\d{1,5}),(\d{1,5})\):\s*error\s+(CS\d{4})\b",line):
                    locations.add((name,int(lin),int(col),c))
                low=line.lower()
                if "scripts have compiler errors" in low or "compilation failed" in low:flags.add("script_compilation_failed")
                if "executemethod" in low and ("could not be found" in low or "not found" in low or "could not find" in low):flags.add("execute_method_missing")
                if "shader error in" in low:flags.add("shader_compilation_error")
                if "received signal" in low or "segmentation fault" in low or "native crash" in low:flags.add("native_crash_marker")
                if "failed to initialize graphics" in low or "failed to initialize vulkan" in low:flags.add("graphics_initialization_failed")
    return dict(csharp_error_codes=sorted(codes)[:32],authored_csharp_locations=[dict(file=n,line=l,column=c,code=k) for n,l,c,k in sorted(locations)[:32]],log_categories=sorted(flags))

def checkpoints(private,run):
    found=[]
    for phase in PHASES:
        p=private/("checkpoint-"+phase)
        if p.is_file():
            need(p.stat().st_size<=256 and p.read_text()==run+"\n"+phase+"\n","checkpoint_run")
            found.append(phase)
    # Fail closed on gaps except rollback after native/material failure.
    regular=tuple(p for p in found if p!="rollback_A")
    seq=tuple(p for p in PHASES if p!="rollback_A")
    need(regular==seq[:len(regular)] and ("rollback_A" not in found or "native_B" in found),"checkpoint_order")
    need("complete" not in found or "rollback_A" in found,"checkpoint_rollback")
    return found

def row_ok(row):
    return type(row) is dict and all(row.get(k) is True for k in ("material_identity","shader_identity","material_file_exact","meta_exact","keywords_exact")) and row.get("slots")==4 and row.get("saved_uv_exact")==4 and row.get("saved_pointer_exact")==4 and row.get("runtime_pointer_exact")==3

def verify(a,out):
    history();compile_failure_history();out.update(log_categories(a.private));out.update(base.private_receipt_state(a.private,a.run_id))
    exitfile=a.private/"editor-exit-code";child=None
    if exitfile.is_file():
        v=exitfile.read_text().strip()
        need(re.fullmatch(r"\d{1,3}",v) is not None and 0<=int(v)<=255,"child_exit")
        child=int(v)
    cp=checkpoints(a.private,a.run_id);out.update(child_exit=child,unity_step_exit=a.exit_code,checkpoints=cp,method_entered="entry" in cp,last_checkpoint=cp[-1] if cp else None)
    need(out["editor_guard_run_matches"],"private_guard")
    p=a.private/"receipt.json"
    if not p.is_file():
        out["status"]="OBSERVED_AUTHORED_PRE_RECEIPT_FAILURE"
        return
    r=json.loads(p.read_text());need(r.get("run_id")==a.run_id and type(r.get("phase")) is str and r["phase"] in (*PHASES,"start"),"editor_receipt")
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","FileNotFoundException","NullReferenceException","UnityException","DirectoryNotFoundException","MissingReferenceException","IndexOutOfRangeException"):
        out["editor_failure_category"]=r["failure_category"]
    out.update(editor_phase=r["phase"],shader_supported=r.get("shader_supported") is True,shader_identity=r.get("shader_identity") is True,
               shader_passes=r.get("shader_passes") if r.get("shader_passes") in range(5) else None,shader_properties=r.get("shader_properties") if r.get("shader_properties") in range(17) else None,
               shader_errors=r.get("shader_errors") if r.get("shader_errors") in range(10001) else None,
               exact_A=row_ok(r.get("a")),exact_B=row_ok(r.get("b")),exact_A_restored=row_ok(r.get("restored")),
               native_exact=r.get("native_exact") if r.get("native_exact") in range(4) else None,
               native_removed=r.get("native_removed") is True,rollback_files_exact=r.get("rollback_files_exact") is True)
    # Safe per-row counts make a later Material gate failure distinguishable.
    # Never emit names, original IDs, or raw JSON values.
    fields=("material_identity","shader_identity","material_file_exact","meta_exact","keywords_exact")
    for key in ("a","b","restored"):
        row=r.get(key)
        if type(row) is dict:
            out["authored_material_"+key]={**{k:row.get(k) is True for k in fields},
                **{k:row.get(k) if type(row.get(k)) is int and 0<=row[k]<=4 else None
                   for k in ("slots","saved_uv_exact","saved_pointer_exact","runtime_pointer_exact")}}
    # Report variant registration independently of linkage.
    vr=r.get("passes",[]);safe=[]
    for i,x in enumerate(vr[:4]):
        if x.get("mode")!=MODES[i]:break
        v={k:x.get(k) for k in ("requested","admitted","contained","rejected","duplicate")}
        if not all(type(z) is int and 0<=z<=COUNTS[i] for z in v.values()):break
        safe.append(dict(mode=MODES[i],**v))
    out["authored_variant_registration"]=safe
    if not(child==0 and a.exit_code==0 and r.get("status")=="OBSERVED" and tuple(cp)==PHASES and out["shader_supported"] and out["shader_identity"] and out["shader_passes"]==4
           and out["shader_properties"]==16 and out["shader_errors"]==0 and out["exact_A"] and out["exact_B"] and out["exact_A_restored"] and out["native_exact"]==3
           and out["native_removed"] and out["rollback_files_exact"] and r.get("changed_type_bytes")==3):
        out["status"]="OBSERVED_AUTHORED_EDITOR_FAILURE";return
    cfg=json.loads((a.private/"binding.json").read_text())
    for x in (cfg["shader"],cfg["material"]):
        q=a.project/x["asset_path"]
        need(base.digest(q.read_bytes())==x["sha256"] and base.digest(Path(str(q)+".meta").read_bytes())==x["meta_sha256"],"authored_rollback_bytes")
    for x in cfg["items"]:
        q=a.project/x["asset_path"];n=q.with_suffix(".asset")
        need(base.digest(q.read_bytes())==x["png_sha256"] and base.digest(Path(str(q)+".meta").read_bytes())==x["meta_sha256"]
             and not n.exists() and not Path(str(n)+".meta").exists(),"authored_rollback_bytes")
    out.update(status="OBSERVED_AUTHORED_OBSERVER_ABA",authored_harness_verified=True,authored_independent_rollback_exact=True)

SAFE={"historical_compile_failure","compile_failure_source_line","historical_missing_receipt","observer_instrumentation_anchor","authored_bc3_extent","fresh_probe","authored_pointer_bytes","checkpoint_run","checkpoint_order","checkpoint_rollback","child_exit","private_guard","editor_receipt","authored_rollback_bytes"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("project","private","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",authored_only=True,original_source_acquired=False,original_material_runtime_pointer_verified=False,original_shader_full_equivalence_verified=False,original_renderer_draw_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    base.dump(a.out,out);print("GT_DISTINCT_RANK_ADMISSION_PROBE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_AUTHORED_ONLY","OBSERVED_AUTHORED_OBSERVER_ABA") else 2
if __name__=="__main__":raise SystemExit(main())

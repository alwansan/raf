"""Stage all nine original arrays from the admitted FULL export, then verify saved native bytes.
Private assets never leave the runner. Only exact source-linked targets may enter Unity.
"""
import argparse,contextlib,json,math,re,shutil,unittest
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import b04_restore_original_color_settings as colors
from tools.gt_full_b46_native_arrays import persistent_format
from tools.gt_full_b46_source_correction import audit as full
from tools.gt_rank2_b46_complete_targets import audit as complete
from tools.gt_rank2_b46_array_grid import audit as grid
from tools.gt_rank2_b46_provider_export import audit as prior
from tools.gt_rank2_b46_array_editor import stage as old_stage
old=prior.old;need=old.need
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/full-b46-source-correction-actual-47319544642.json")
TOTAL=72702656;LAYERS=52;MIPS=572;N=9
LINEAR_SETTINGS=Path("tools/gt_full_b46_native_arrays/LinearProjectSettings.asset")
PERSIST_PHASES=("fresh_paths","former_guid_before_create","sampler_setters","create_asset","save_assets",
    "reserialize","native_extent","native_meta","copy_temp","delete_temp","former_guid_before_rebind",
    "install_binary_meta","import_binary","unload_reload","reload_bytes","copy_saved","complete")
pin=old_stage.pin;write=old_stage.write

def sampler(tree):
    s=tree.get("m_TextureSettings")
    need(isinstance(s,dict),"source_sampler")
    result={}
    for key,dest,limit in (("m_FilterMode","filter",2),("m_Aniso","aniso",16),("m_WrapU","wrapU",3),("m_WrapV","wrapV",3),("m_WrapW","wrapW",3)):
        v=s.get(key);need(type(v) is int and 0<=v<=limit,"source_sampler_"+dest);result[dest]=v
    bias=s.get("m_MipBias")
    need(type(bias) in (int,float) and math.isfinite(bias) and abs(bias)<=32,"source_sampler_bias")
    result["bias"]=float(bias)
    # Empty is an actual serialized value; absent/non-string is not.
    # Never replace an original name with an export filename or guessed name.
    need("m_Name" in tree,"source_name_missing")
    name=tree["m_Name"]
    need(type(name) is str,"source_name_type")
    need(len(name)<=1024 and "\x00" not in name,"source_name_extent")
    try:
        name.encode("utf-8",errors="strict")
    except UnicodeError:
        raise ValueError("source_name_encoding") from None
    result["name"]=name
    return result

def repair_scope(refs,bad):
    # Capture the actual failed pre-correction typed targets, not every valid array.
    need(len(bad)==N and set(bad)<=set(refs),"repair_scope_population")
    need(all(p[0]==18700000 and re.fullmatch(r"[0-9a-f]{32}",p[1]) and p[2] in (2,3)
             and reason=="target_type_rejected" for p,reason in bad.items()),"repair_scope_type")
    need(len({p[1] for p in bad})==N and sum(len(refs[p]) for p in bad)==28,"repair_scope_slots")
    return sorted(bad)

def capture(a,out):
    h=old.load(HISTORY)
    need(h["actual_run"]==47319544642 and h["conclusion"]=="success","prior_full_receipt")
    w,b=old.load(a.w1),old.load(a.b02)
    old.trace_indexes(w,b)
    out["phase"]="precorrection_census"
    _,refs,bad,_,counts=complete.scan(a.project)
    need(complete.summary(refs,bad,counts)==h["correction"]["before"],"repair_scope_baseline")
    targets=repair_scope(refs,bad)
    write(a.scope,(json.dumps(dict(run=a.source_run,export_instance=w["export_instance"],
        pointers=targets),separators=(",",":"))+"\n").encode())
    out.update(status="PASS_FULL_B46_REPAIR_SCOPE_CAPTURE",phase="complete",repair_targets=N,
        repair_slots=28,all_class187_targets=sum(p[0]==18700000 for p in refs),
        all_class187_slots=sum(len(v) for p,v in refs.items() if p[0]==18700000))

def selected_scope(a,w,refs):
    packet=old.load(a.scope)
    need(packet["run"]==a.source_run and packet["export_instance"]==w["export_instance"],"repair_scope_run")
    rows=packet["pointers"]
    need(type(rows) is list and len(rows)==N and all(type(p) is list and len(p)==3
        and type(p[0]) is int and type(p[1]) is str and type(p[2]) is int for p in rows),"repair_scope_shape")
    keys=[tuple(p) for p in rows]
    need(len(set(keys))==N and set(keys)<=set(refs),"repair_scope_membership")
    return repair_scope(refs,{p:"target_type_rejected" for p in keys})

def safe_reason(exc):
    # Only fixed authored reason codes are allowed in the public aggregate.
    codes={"repair_scope_population","repair_scope_type","repair_scope_slots","repair_scope_baseline",
        "repair_scope_run","repair_scope_shape","repair_scope_membership","source_join","source_target",
        "corrected_grid","source_pixels","source_sampler","source_sampler_filter","source_sampler_aniso",
        "source_sampler_wrapU","source_sampler_wrapV","source_sampler_wrapW","source_sampler_bias",
        "source_name","source_name_missing","source_name_type","source_name_extent","source_name_encoding","nine_arrays","source_population","scope_drift","full_corrected_census",
        "source_grid_geometry","source_grid_incomplete","array_payload_budget","array_inline_shape",
        "array_inline_alias","array_stream_descriptor","array_inline_extent","array_stream_extent",
        "array_provider_not_staged","array_atlas_extent","array_mip_extent","array_payload_extent",
        "original_color_space","linear_template","editor_color_space","persist_phase_counts",
        "saved_graphics_format_unknown","saved_graphics_format_mismatch","native_meta_primary_id",
        "native_meta_guid","native_meta_importer","saved_extent","saved_meta","saved_class_id","saved_geometry",
        "saved_inline_extent","saved_stream","saved_native_bytes","saved_sampler"}
    return str(exc) if type(exc) is ValueError and str(exc) in codes else "unclassified_private_failure"

def retained(a):
    state=old.load(a.handoff);need(state["run"]==a.source_run,"handoff_run")
    need(state["changed_metas"]==9 and len(state["assets"])==41158,"handoff_scope")
    need(full.inventory(a.project)==(state["assets"],state["dirs"]),"export_drift")
    need(full.source_snapshot(a,zip2.manifest(a.manifest.parent))==state["source"],"source_drift")
    guard,result=grid.guard(a.project)
    need(guard=="PASS" and result==state["result"],"strict_B46")
    return state

def admit(a,out):
    h=old.load(HISTORY);o=h["correction"]
    need(h["actual_run"]==47319544642 and h["conclusion"]=="success" and h["observed"]["retained_export_reverified"]
         and o["admitted_array_targets"]==N and o["exact_top_layers"]==LAYERS and o["mip_byte_extents"]==MIPS
         and o["authenticated_array_bytes"]==TOTAL,"prior_full_receipt")
    state=retained(a)
    w,b=old.load(a.w1),old.load(a.b02);bp,bg,mats=old.trace_indexes(w,b)
    src=old.probe.Source(a)
    meta,refs,bad,_,counts=complete.scan(a.project)
    need(not bad and complete.summary(refs,bad,counts)==o["after"],"full_corrected_census")
    out["phase"]="repair_scope_membership"
    targets=selected_scope(a,w,refs)
    out.update(all_class187_targets=sum(p[0]==18700000 for p in refs),
        all_class187_slots=sum(len(v) for p,v in refs.items() if p[0]==18700000),
        selected_repair_targets=len(targets),selected_repair_slots=sum(len(refs[p]) for p in targets),
        source_joined_targets=0,source_payload_targets=0,source_pixel_targets=0,source_sampler_targets=0,source_empty_names=0)
    candidates=[];cache={}
    for ptr in targets:
        slots=refs[ptr]
        out["phase"]="source_join"
        status,t,exact=complete.source_join(src,a.project,slots,ptr,bp,bg,mats,cache)
        need(status=="exact_source_join" and exact==len(slots) and t["class_id"]==187,"source_join")
        key=old.row_source(t)
        out["source_joined_targets"]+=1
        out["phase"]="source_target"
        path,metadata,folder=meta[ptr[1]]
        need(not folder and path.suffix.lower()==".png" and old.reg.is_texture(path,metadata,ptr[0]),"source_target")
        out["phase"]="source_payload"
        source,raw=grid.source_payload(a,src,key)
        out["source_payload_targets"]+=1
        out["phase"]="source_grid"
        atlas=grid.pixels.read_export_png(path)
        rows,cols=grid.geometry(source,atlas.size);f=grid.fields(metadata)
        need((f["flipbookRows"],f["flipbookColumns"])==(rows,cols),"corrected_grid")
        out["phase"]="source_pixels"
        comparison=grid.compare_cells(source,raw,atlas,rows,cols)
        need(comparison["top_layers_exact"]==comparison["layers"] and comparison["wrong_orientation_exact"]<comparison["layers"]
             and (comparison["layers"]==1 or comparison["reversed_layers_exact"]<comparison["layers"]),"source_pixels")
        out["source_pixel_targets"]+=1
        out["phase"]="source_sampler"
        tree=src.obj(key,"Texture2DArray").read_typetree(check_read=False)
        samp=sampler(tree)
        out["source_sampler_targets"]+=1
        out["source_empty_names"]+=int(samp["name"]=="")
        candidates.append((ptr,key,path,raw,source,rows,cols,samp,len(slots)))
    out["phase"]="source_population"
    need(len(candidates)==N and len({x[1] for x in candidates})==N and len({x[0][1] for x in candidates})==N,"nine_arrays")
    need(sum(len(x[3]) for x in candidates)==TOTAL and sum(x[4]["depth"] for x in candidates)==LAYERS
        and sum(x[4]["depth"]*x[4]["mipcount"] for x in candidates)==MIPS and sum(x[-1] for x in candidates)==28,"source_population")
    need(not a.private.exists() and not a.editor.exists(),"fresh_editor")
    a.private.mkdir();a.editor.mkdir()
    (a.editor/"Assets/Editor").mkdir(parents=True);(a.editor/"Packages").mkdir();(a.editor/"ProjectSettings").mkdir()
    shutil.copyfile(a.script,a.editor/"Assets/Editor/MipImportValidation.cs")
    # Re-authenticate the original global owner in this exact source acquisition.
    out["phase"]="source_project_color_space"
    try:
        source_color=colors.original_color_space(a.original/"Raft_Data"/"globalgamemanagers")
    except Exception:
        raise ValueError("original_color_space") from None
    need(source_color==1,"original_color_space")
    settings=LINEAR_SETTINGS.read_bytes()
    checked,seen=colors.patch_settings_bytes(settings,source_color)
    need(seen==source_color and checked==settings,"linear_template")
    write(a.editor/"ProjectSettings/ProjectSettings.asset",settings)
    out["original_project_color_space"]=source_color
    write(a.editor/"Packages/manifest.json",b'{"dependencies":{}}\n')
    write(a.editor/"ProjectSettings/ProjectVersion.txt",b'm_EditorVersion: 2021.3.45f2\n')
    cfg=dict(runId=a.run,arrays=[]);pins={}
    out["phase"]="private_admission"
    for i,(ptr,key,path,raw,source,rows,cols,samp,_) in enumerate(candidates):
        names=[f"a{i}.png",f"a{i}.png.meta",f"a{i}.bc3"]
        shutil.copyfile(path,a.private/names[0]);shutil.copyfile(path.with_name(path.name+".meta"),a.private/names[1]);write(a.private/names[2],raw)
        for name in names:pins[name]=pin(a.private/name)
        cfg["arrays"].append(dict(index=i,guid=ptr[1],fileId=ptr[0],pngSha=pins[names[0]]["sha"],metaSha=pins[names[1]]["sha"],rawSha=pins[names[2]]["sha"],
            rawBytes=len(raw),rows=rows,columns=cols,**old_stage.expected(source),**samp))
    write(a.private/"input.json",(json.dumps(cfg,separators=(",",":"))+"\n").encode())
    pins["input.json"]=pin(a.private/"input.json")
    out["source_srgb_arrays"]=sum(not row["linear"] for row in cfg["arrays"])
    out["source_unorm_arrays"]=sum(row["linear"] for row in cfg["arrays"])
    write(a.state,(json.dumps(dict(run=a.run,pins=pins,scope_pin=pin(a.scope),original_project_color_space=source_color))+"\n").encode())
    need(retained(a)==state,"handoff_drift")
    out.update(status="PASS_FULL_B46_NATIVE_ARRAY_STAGE",phase="complete",arrays=N,source_layers=LAYERS,source_mip_extents=MIPS,
        original_payload_bytes=TOTAL,strict_B46=True,full_export_unchanged=True,source_unchanged=True,exact_source_sampler_rows=N)

def saved_native(path,meta,row,raw):
    """Independent binary reader, no guessed offsets or external sidecar."""
    import UnityPy
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=128*1024**2,"saved_extent")
    data=old.reg.read(meta);g,folder=old.reg.meta_identity(data)
    need(g==row["guid"] and not folder and len(re.findall(r"(?m)^NativeFormatImporter:[ \t]*$",data))==1,"saved_meta")
    persistent_format.verify_main_id(data,row)
    obj=[o for o in UnityPy.load(str(path)).objects if o.type.name=="Texture2DArray"]
    need(len(obj)==1 and obj[0].path_id==row["fileId"],"saved_class_id")
    tree=obj[0].read_typetree(check_read=False)
    desc=grid.obs.array_source(tree)
    persistent_format.verify_format(desc,row)
    need((desc["width"],desc["height"],desc["depth"],desc["mipcount"])==(row["width"],row["height"],row["depth"],row["mips"]),"saved_geometry")
    payload=tree.get("m_ImageData",tree.get("image data"))
    need(isinstance(payload,(bytes,bytearray,list,tuple)) and len(payload)==len(raw),"saved_inline_extent")
    stream=tree.get("m_StreamData")
    need(isinstance(stream,dict) and stream.get("size")==0 and stream.get("offset")==0 and not stream.get("path"),"saved_stream")
    need(bytes(payload)==raw,"saved_native_bytes")
    want={k:row[k] for k in ("name","filter","aniso","wrapU","wrapV","wrapW","bias")}
    need(sampler(tree)==want,"saved_sampler")
    return desc["depth"]*desc["mipcount"],len(raw)

def verify(a,out):
    state=old.load(a.state);need(state["run"]==a.run,"run")
    out["phase"]="private_integrity"
    need(pin(a.scope)==state["scope_pin"],"scope_drift")
    need(all(pin(a.private/n)==p for n,p in state["pins"].items()),"input_drift")
    retained(a)
    need((a.private/"editor-output-private").read_text().strip()==a.run,"private_guard")
    need(not list((a.editor/"Assets").rglob("*.png")) and not list((a.editor/"Assets").rglob("*.asset")),"editor_cleanup")
    r=old.load(a.private/"result.json")
    need(r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"],"editor_result")
    out["phase"]="editor_color_space"
    need(state["original_project_color_space"]==r["projectColorSpace"]==r["activeColorSpace"]==1,"editor_color_space")
    out.update(project_color_space=1,active_color_space=1,original_project_color_space=1)
    need(r["privateAssetsRemoved"] and r["phase"]=="complete","editor_result")
    fields=("importAttempts","importedArrays","guidMatches","fileIdMatches","dimensionMatches","mipCountMatches","importerArrayShapeMatches","importerGridMatches",
        "nativeAttempts","nativeArrays","nativeByteExactMips","nativeByteExactBytes","savedArrays","reloadArrays","reloadGuidMatches","reloadFileIdMatches",
        "reloadSamplerMatches","reloadByteExactMips","reloadByteExactBytes","nativeFormatMatches","reloadFormatMatches","persistAttempts","checkedFormerGuidRebinds")
    need(all(type(r[k]) is int and 0<=r[k]<=(MIPS if k.endswith("Mips") else TOTAL if k.endswith("Bytes") else N) for k in fields),"result_bounds")
    need(r["importAttempts"]==r["nativeAttempts"]==N,"attempt_population")
    phases=r["persistPhaseCounts"]
    need(type(phases) is list and len(phases)==len(PERSIST_PHASES) and all(type(n) is int and 0<=n<=N for n in phases)
        and sum(phases)==r["persistAttempts"]==r["nativeArrays"],"persist_phase_counts")
    out["persist_phase_counts"]=dict(zip(PERSIST_PHASES,phases))
    cfg=old.load(a.private/"input.json")
    need(cfg["runId"]==a.run and len(cfg["arrays"])==N,"config")
    binary_count=0;binary_mips=0;binary_bytes=0;reasons={}
    out["phase"]="independent_saved_binary"
    for row in cfg["arrays"]:
        i=row["index"];path=a.private/"saved"/f"a{i}.asset";meta=path.with_name(path.name+".meta")
        if not path.is_file() or not meta.is_file():
            reasons["not_saved"]=reasons.get("not_saved",0)+1;continue
        try:
            m,n=saved_native(path,meta,row,(a.private/f"a{i}.bc3").read_bytes())
            binary_count+=1;binary_mips+=m;binary_bytes+=n
        except Exception as e:
            reason=safe_reason(e)
            reasons[reason]=reasons.get(reason,0)+1
    out.update({k:r[k] for k in fields},status="OBSERVED_FULL_B46_NATIVE_ARRAYS",phase="complete",unity=True,private_inputs_unchanged=True,
        full_export_unchanged=True,source_unchanged=True,private_assets_removed=True,independent_saved_arrays=binary_count,
        independent_saved_mip_extents=binary_mips,independent_saved_bytes=binary_bytes,independent_saved_rejections=reasons,
        independent_saved_format_matches=binary_count,independent_saved_primary_id_matches=binary_count,
        native_persistent_asset_verified=r["reloadArrays"]==r["reloadGuidMatches"]==r["reloadFileIdMatches"]==r["reloadSamplerMatches"]==r["nativeFormatMatches"]==r["reloadFormatMatches"]==binary_count==N
            and phases[-1]==N and r["reloadByteExactMips"]==binary_mips==MIPS and r["reloadByteExactBytes"]==binary_bytes==TOTAL)

class Controls(unittest.TestCase):
    def test_repair_scope_excludes_preexisting_valid_array(self):
        targets=[(18700000,format(i,"032x"),3) for i in range(1,10)]
        refs={p:[None]*(4 if i==0 else 3) for i,p in enumerate(targets)}
        refs[(18700000,"f"*32,3)]=[None]*10
        self.assertEqual(repair_scope(refs,{p:"target_type_rejected" for p in targets}),targets)
    def test_repair_scope_rejects_slot_population(self):
        targets=[(18700000,format(i,"032x"),3) for i in range(1,10)]
        refs={p:[None]*3 for p in targets}
        with self.assertRaises(ValueError):repair_scope(refs,{p:"target_type_rejected" for p in targets})
    def test_repair_scope_rejects_wrong_type(self):
        targets=[(2800000 if i==1 else 18700000,format(i,"032x"),3) for i in range(1,10)]
        refs={p:[None]*(4 if i==0 else 3) for i,p in enumerate(targets)}
        with self.assertRaises(ValueError):repair_scope(refs,{p:"target_type_rejected" for p in targets})
    def test_safe_reason(self):
        self.assertEqual(safe_reason(ValueError("source_sampler_wrapW")),"source_sampler_wrapW")
        self.assertEqual(safe_reason(ValueError("PRIVATE_IDENTIFIER")),"unclassified_private_failure")
        self.assertEqual(safe_reason(RuntimeError("source_join")),"unclassified_private_failure")
    def test_sampler(self):
        t={"m_Name":"Synthetic","m_TextureSettings":{"m_FilterMode":2,"m_Aniso":4,"m_WrapU":1,"m_WrapV":2,"m_WrapW":0,"m_MipBias":0.25}}
        self.assertEqual(sampler(t),dict(name="Synthetic",filter=2,aniso=4,wrapU=1,wrapV=2,wrapW=0,bias=0.25))
        t["m_TextureSettings"]["m_WrapU"]=4
        with self.assertRaises(ValueError):sampler(t)
    def test_empty_source_name_exact(self):
        t={"m_Name":"","m_TextureSettings":{"m_FilterMode":1,"m_Aniso":1,"m_WrapU":0,"m_WrapV":0,"m_WrapW":0,"m_MipBias":0.0}}
        self.assertEqual(sampler(t)["name"],"")
    def test_missing_and_nonstring_names_rejected(self):
        t={"m_TextureSettings":{"m_FilterMode":1,"m_Aniso":1,"m_WrapU":0,"m_WrapV":0,"m_WrapW":0,"m_MipBias":0.0}}
        with self.assertRaisesRegex(ValueError,"source_name_missing"):sampler(t)
        t["m_Name"]=None
        with self.assertRaisesRegex(ValueError,"source_name_type"):sampler(t)
    def test_invalid_names_rejected(self):
        t={"m_Name":"a\x00b","m_TextureSettings":{"m_FilterMode":1,"m_Aniso":1,"m_WrapU":0,"m_WrapV":0,"m_WrapW":0,"m_MipBias":0.0}}
        with self.assertRaisesRegex(ValueError,"source_name_extent"):sampler(t)
        t["m_Name"]="a"*1025
        with self.assertRaisesRegex(ValueError,"source_name_extent"):sampler(t)
        t["m_Name"]="\ud800"
        with self.assertRaisesRegex(ValueError,"source_name_encoding"):sampler(t)
    def test_linear_project_template(self):
        data=LINEAR_SETTINGS.read_bytes()
        checked,seen=colors.patch_settings_bytes(data,1)
        self.assertEqual(seen,1)
        self.assertEqual(checked,data)
    def test_safe_persistent_reason(self):
        self.assertEqual(safe_reason(ValueError("saved_graphics_format_mismatch")),"saved_graphics_format_mismatch")
        self.assertEqual(safe_reason(ValueError("PRIVATE_NAME")),"unclassified_private_failure")
    def test_nonfinite(self):
        t={"m_Name":"Synthetic","m_TextureSettings":{"m_FilterMode":1,"m_Aniso":1,"m_WrapU":0,"m_WrapV":0,"m_WrapW":0,"m_MipBias":float("nan")}}
        with self.assertRaises(ValueError):sampler(t)
def main():
    p=argparse.ArgumentParser();p.add_argument("phase",choices=("capture","admit","verify"))
    for n in ("original","manifest","project","w1","b02","handoff","scope","private","editor","script","state","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True);p.add_argument("--source-run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_FULL_B46_NATIVE_ARRAYS",phase="start",production=False,device=False,XAPK=False,unity=False,
        native_persistent_asset_verified=False,material_runtime_binding_verified=False,gpu_pixel_parity_verified=False,
        original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/("gt-full-b46-native-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"capture":capture,"admit":admit,"verify":verify}[a.phase](a,out)
    except Exception as e:out["rejection"]=safe_reason(e)
    write(a.out,(json.dumps(out,sort_keys=True,indent=2)+"\n").encode())
    print("GT_FULL_B46_NATIVE_ARRAYS "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"] in ("PASS_FULL_B46_REPAIR_SCOPE_CAPTURE","PASS_FULL_B46_NATIVE_ARRAY_STAGE","OBSERVED_FULL_B46_NATIVE_ARRAYS") else 2
if __name__=="__main__":raise SystemExit(main())

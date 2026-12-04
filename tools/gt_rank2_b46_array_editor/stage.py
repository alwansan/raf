"""Reproduce B46-corrected private export, admit five exact arrays for isolated Unity.
No asset or original byte publication. Source and exporter remain unchanged.
"""
import argparse,contextlib,hashlib,json,shutil,unittest
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from tools.gt_rank2_b46_complete_targets import audit as complete
from tools.gt_rank2_b46_array_grid import audit as grid
from tools.gt_rank2_b46_provider_export import audit as prior

old=prior.old;need=old.need
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-complete-targets-actual-47313381368.json")
TOTAL=41943840
def pin(path):
    size,sha=zip2.fingerprint(path)
    return dict(bytes=size,sha=sha)
def write(path,data):
    with path.open("xb") as f:f.write(data)
def expected(r):
    return dict(width=r["width"],height=r["height"],depth=r["depth"],mips=r["mipcount"],linear=r["format_enum"]==101)
def admit(a,out):
    h=old.load(HISTORY);o=h["observed"]
    need(h["actual_run"]==47313381368 and h["conclusion"]=="success" and o["full_export_b46_pass"]
         and o["admitted_array_targets"]==5 and o["admitted_array_slots"]==24 and o["exact_top_layers"]==30
         and o["mip_byte_extents"]==330 and o["source_payload_bytes"]==TOTAL,"prior_pass")
    v=old.load(a.verified)
    need(v["status"]=="OBSERVED_B46_EXACT_PROVIDER_REEXPORT" and v["all_texture2d_slots_restored"] and v["after_missing"]["missing_slots"]==0,"provider_replay")
    packet=old.load(a.packet);need(packet["run"]==a.provider_run,"provider_run")
    records=zip2.manifest(a.manifest.parent);need(prior.stage_snapshot(a.original,records)==packet["source_after"],"original_before")
    w,b=old.load(a.w1),old.load(a.b02);need(w["export_instance"]!=packet["export_instance"],"distinct_export")
    bp,bg,mats=old.trace_indexes(w,b);src=old.probe.Source(a)
    need(src.records==records,"manifest")
    out["phase"]="source_join"
    meta,refs,bad,materials,counts=complete.scan(a.project)
    need(complete.summary(refs,bad,counts)==o["before"] and grid.guard(a.project)[0]==o["before_guard"],"baseline")
    plans=[];cache={}
    for ptr in sorted(bad):
        status,t,exact=complete.source_join(src,a.project,refs[ptr],ptr,bp,bg,mats,cache)
        need(status=="exact_source_join" and exact==len(refs[ptr]) and t["class_id"]==187,"source_join")
        label,p=complete.array_plan(a,src,ptr,t,meta[ptr[1]])
        need(label=="source_grid_repair_admitted" and p is not None,"array_plan")
        source,raw=grid.source_payload(a,src,p["source_key"])
        need(len(raw)==p["payload_bytes"],"payload_extent")
        plans.append((ptr,p,source,raw))
    need(len(plans)==5 and len({x[1]["source_key"] for x in plans})==5 and sum(len(x[3]) for x in plans)==TOTAL,"source_population")
    need(sum(x[1]["layers"] for x in plans)==30 and sum(x[1]["mips"] for x in plans)==330,"layer_population")
    need(not a.private.exists() and not a.editor.exists(),"fresh_private_project")
    a.private.mkdir();a.editor.mkdir()
    (a.editor/"Assets/Editor").mkdir(parents=True);(a.editor/"Packages").mkdir();(a.editor/"ProjectSettings").mkdir()
    shutil.copyfile(a.script,a.editor/"Assets/Editor/MipImportValidation.cs")
    write(a.editor/"Packages/manifest.json",b'{"dependencies":{}}\n')
    write(a.editor/"ProjectSettings/ProjectVersion.txt",b'm_EditorVersion: 2021.3.45f2\n')
    cfg=dict(runId=a.run,arrays=[])
    pins={};applied=[]
    out["phase"]="strict_private_transaction"
    try:
        for i,(ptr,p,source,raw) in enumerate(plans):
            need(p["meta"].read_bytes()==p["original"],"meta_drift")
            grid.atomic._atomic_replace_bytes(p["meta"],p["patched"],".gt-array-editor-grid-");applied.append(p)
            need(old.reg.is_texture(p["path"],old.reg.read(p["meta"]),ptr[0]),"strict_target")
            names=[f"a{i}.png",f"a{i}.png.meta",f"a{i}.bc3"]
            shutil.copyfile(p["path"],a.private/names[0])
            write(a.private/names[1],p["patched"]);write(a.private/names[2],raw)
            need(zip2.fingerprint(a.private/names[0])==p["png_pin"],"png_copy")
            for name in names:pins[name]=pin(a.private/name)
            cfg["arrays"].append(dict(index=i,guid=ptr[1],fileId=ptr[0],pngSha=pins[names[0]]["sha"],
                metaSha=pins[names[1]]["sha"],rawSha=pins[names[2]]["sha"],rawBytes=len(raw),rows=grid.fields(p["patched"].decode("utf-8-sig").replace("\r\n","\n"))["flipbookRows"],
                columns=grid.fields(p["patched"].decode("utf-8-sig").replace("\r\n","\n"))["flipbookColumns"],**expected(source)))
        _,rr,bb,mm,cc=complete.scan(a.project)
        need(rr==refs and not bb and mm==materials and cc==counts,"corrected_graph")
        need(complete.summary(rr,bb,cc)==o["after"] and grid.guard(a.project)[0]=="PASS","unchanged_B46")
    finally:
        for p in reversed(applied):grid.atomic._atomic_replace_bytes(p["meta"],p["original"],".gt-array-editor-rollback-")
        need(all(p["meta"].read_bytes()==p["original"] and zip2.fingerprint(p["path"])==p["png_pin"] for _,p,_,_ in plans),"rollback_bytes")
        need(complete.scan(a.project)[1:]==(refs,bad,materials,counts) and grid.guard(a.project)[0]==o["before_guard"],"rollback_graph")
    need(prior.stage_snapshot(a.original,records)==packet["source_after"],"source_after")
    write(a.private/"input.json",(json.dumps(cfg,separators=(",",":"))+"\n").encode())
    pins["input.json"]=pin(a.private/"input.json")
    write(a.state,(json.dumps(dict(run=a.run,pins=pins,source_files=packet["source_after"],layers=30,mips=330))+"\n").encode())
    out.update(status="PASS_B46_ARRAY_EDITOR_STAGE",phase="complete",arrays=5,source_layers=30,source_mip_extents=330,
        original_payload_bytes=TOTAL,strict_B46_replayed=True,export_rollback=True,source_unchanged=True,source_materials_unchanged=True)
def verify(a,out):
    state=old.load(a.state);need(state["run"]==a.run,"run")
    out["phase"]="private_integrity"
    need(all(pin(a.private/n)==p for n,p in state["pins"].items()),"input_drift")
    need(prior.stage_snapshot(a.original,zip2.manifest(a.manifest.parent))==state["source_files"],"original_drift")
    need((a.private/"editor-output-private").read_text().strip()==a.run,"private_guard")
    need(not list((a.editor/"Assets").rglob("*.png")) and not list((a.editor/"Assets").rglob("*.png.meta")),"private_cleanup")
    result=old.load(a.private/"result.json")
    need(result["runId"]==a.run and result["unityVersion"]=="2021.3.45f2" and result["guardVerified"] and result["privateAssetsRemoved"],"editor_result")
    fields=("importAttempts","importedArrays","guidMatches","fileIdMatches","dimensionMatches","mipCountMatches",
        "nativeAttempts","nativeArrays","nativeByteExactMips","nativeByteExactBytes","importerArrayShapeMatches","importerGridMatches")
    need(all(type(result[k]) is int and result[k]>=0 for k in fields),"result_counts")
    need(all(result[k]<=5 for k in fields if k not in ("nativeByteExactMips","nativeByteExactBytes")),"count_bound")
    need(result["nativeByteExactMips"]<=330 and result["nativeByteExactBytes"]<=TOTAL,"byte_bound")
    need(result["importAttempts"]==5 and result["nativeAttempts"]==5 and result["phase"]=="complete","observation_incomplete")
    out.update({k:result[k] for k in fields},status="OBSERVED_B46_ARRAY_EDITOR",phase="complete",unity=True,
        guard_verified=True,private_inputs_unchanged=True,source_unchanged=True,private_assets_removed=True,
        imported_all_exact_identity_and_geometry=all(result[k]==5 for k in ("importedArrays","guidMatches","fileIdMatches","dimensionMatches","importerArrayShapeMatches","importerGridMatches")),
        native_all_source_mip_bytes_exact=result["nativeArrays"]==5 and result["nativeByteExactMips"]==330 and result["nativeByteExactBytes"]==TOTAL)
class Controls(unittest.TestCase):
    def test_source_format(self):
        r=dict(width=4,height=4,depth=2,mipcount=3,format_enum=100)
        self.assertEqual(expected(r),dict(width=4,height=4,depth=2,mips=3,linear=False))
        r["format_enum"]=101;self.assertTrue(expected(r)["linear"])
    def test_pin_and_no_overwrite(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"x";write(p,b"a")
            self.assertEqual(pin(p)["bytes"],1)
            with self.assertRaises(FileExistsError):write(p,b"b")
            self.assertEqual(p.read_bytes(),b"a")
def main():
    p=argparse.ArgumentParser();p.add_argument("phase",choices=("admit","verify"))
    for n in ("original","manifest","project","w1","b02","packet","verified","private","editor","script","state","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True);p.add_argument("--provider-run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_B46_ARRAY_EDITOR",phase="start",production=False,device=False,XAPK=False,unity=False,
        original_identifiers_exported=False,original_payload_exported=False,native_persistent_asset_verified=False,material_runtime_binding_verified=False,
        gpu_pixel_parity_verified=False)
    try:
        with (a.out.parent/("gt-b46-array-editor-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (admit if a.phase=="admit" else verify)(a,out)
    except Exception:pass
    write(a.out,(json.dumps(out,sort_keys=True,indent=2)+"\n").encode())
    print("GT_B46_ARRAY_EDITOR "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"] in ("PASS_B46_ARRAY_EDITOR_STAGE","OBSERVED_B46_ARRAY_EDITOR") else 2
if __name__=="__main__":raise SystemExit(main())

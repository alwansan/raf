"""Same-run original-derived *bounded export* normal-only native transfer.

Reuse authenticated first-cohort selection, W1/B02 and independently verified
Android ASTC bundle. Capture real Unity-saved native assets, then apply exactly
four _BumpMap pointer changes in the fresh private ExportedProject, preserve
all other files, and restore exact bytes. This is NOT full-game export closure,
original game import, a production install, or authorization to change formats.
"""
import argparse,contextlib,json,os,re,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_selective_binding as selective
from tools.white_mesh_batch import wm01_astc_normal_remaining_actual as raster
from tools.white_mesh_batch import wm01_astc_normal_bundle as astc
from tools.white_mesh_batch import wm01_first_cohort_native_normal_stage as source_stage
from tools.white_mesh_batch import wm01_native_normal_chain as native
from tools.white_mesh_batch import d_native_transfer_contract as transfer
from tools.white_mesh_batch import wm01_scene_export_join as join
from tools.white_mesh_batch import wm01_restored_shader_bounded_scope as prior
from tools.gt_top_resource_closure import probe as resources
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_rank2_b46_provenance import audit as traces
from tools.gt_shader_fanout import audit as fanout
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
import yaml

need=astc.need;sha=astc.sha;load=astc.load
ROOT=Path("wm01-astc-transfer-private")
PROJECT=ROOT/"export"/"ExportedProject"
CAPTURE=astc.ROOT/"captured"
def history():
    raster.history()
    a=load(Path("clients/WHITE_MESH/actual-47954143174.json"));q=a["observation"]
    need(a["run_id"]==47954143174 and a["job_id"]==147099652008 and a["head_sha"]=="c4902c7f69e4a5e8437ba3086609a8bbe4198b42" and a["conclusion"]=="success" and a["authored_controls"]==59)
    need([x["case_index"] for x in q]==[0,1,3] and all(x["status"]=="OBSERVED_REMAINING_ASTC4_NORMAL_BINDING_CONTRAST" and x["private_frames"]==64 and x["repeat_rollback_exact"] and x["historical_native_contrast_exact"] for x in q))
    need([sum(v["comparisons"][2]["max_rgb_error_sum"] for v in x["views"]) for x in q]==[3467,767,222])
    need(all(v["comparisons"][2]["max_rgb_error_gt32_positions"]==0 for x in q for v in x["views"]))
    return q

def identity_plan(a,source,chosen):
    need(len(chosen)==4 and not ROOT.exists())
    ROOT.mkdir(mode=0o700)
    w1=ROOT/"w1.json";b02=ROOT/"b02.json";rt=ROOT/"renderer.json"
    env=os.environ.copy();env.update(DOTNET_PROCESSOR_COUNT="2",RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE="1",RAFT_PRIVATE_EXPORT_LINEAGE=str(w1.absolute()),RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE=str(b02.absolute()),RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE=str(rt.absolute()))
    with (ROOT/"export.log").open("xb") as log:
        child=subprocess.run(["dotnet",str(a.tool),str(source.a.original),str(ROOT/"export")],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2400)
    need(child.returncode==0)
    w,b,t=(load(p) for p in (w1,b02,rt))
    traces.trace_indexes(w,b)
    inst=w["export_instance"];need(isinstance(inst,str) and re.fullmatch("[0-9a-f]{32}",inst) is not None and t["export_instance"]==inst and t["schema_version"]==1)
    mkeys={(21,*c["material"]) for c in chosen}
    targets={k for c in chosen for k in c["textures"]}
    need(len(mkeys)==4 and len(targets)==13)
    mats=join.inspect_targets(w,mkeys)
    tex=join.physical_texture_trace(w,{(28,*k) for k in targets})
    # Cross-check each B02 Texture2D lineage with the canonical W1 trace.
    tex2=selective.binding.texture_trace(w,b,targets,{})
    need(set(tex)==set(tex2) and all((p[1],p[0])==tex2[k] and p[2]=="3" for k,p in tex.items()))
    mptr={}
    for k,v in mats.items():
        need(v[0]["classification"]=="exportable_physical_candidate" and v[1] is not None)
        fid,g,kind=v[1];need(fid==2100000 and kind in ("2","3",2,3));mptr[k]=(g,fid)
    ix=resources.file_index(PROJECT,{g for g,fid in mptr.values()}|{p[1] for p in tex.values()})
    need(len(ix)==17)
    n=load(native.ROOT/"input.json");need(n["run_id"]==a.run_id)
    rows=[]
    for i,c in enumerate(chosen):
        mk=c["material"];g,fid=mptr[(21,*mk)]
        mat=source.obj(mk,"Material").read_typetree(check_read=False)
        before=normalize_texenvs(mat["m_SavedProperties"]["m_TexEnvs"])
        need(len(before)==9 and "_BumpMap" in before)
        (sf,sp),uv=before["_BumpMap"]
        k=source.resolve(mk[0],dict(m_FileID=sf,m_PathID=sp))
        need(k in c["textures"] and k is not None)
        normals=[]
        for key in c["textures"]:
            z=source.obj(key,"Texture2D").read_typetree(check_read=False)
            if (z["m_TextureFormat"],z["m_ColorSpace"],z["m_LightmapFormat"])==(12,0,3):normals.append(key)
        need(normals==[k])
        f,tg,kind=tex[(28,*k)];need(f==2800000 and kind=="3")
        matpath=ix[g][0];texturepath,meta=ix[tg];need(matpath.suffix==".mat" and texturepath.suffix.lower()==".png")
        raw=matpath.read_bytes();ef,typed=selective.material_body(raw);need(ef==fid)
        body=resources.document(matpath,fid,21);exp=yaml.load(body,Loader=fanout.UniqueLoader)["Material"]
        src=dict(tree=mat,externals=[x.path for x in source.file(mk[0]).externals],slots=before)
        ok,m=prior.material_gate(src,exp,typed,mk[0],g,tex,ix);need(ok)
        q=resources.texture_check(source,k,texturepath,meta,f,int(kind),semantic_observation=True)
        need(q["source_declared_export_semantics"]["status"]=="SOURCE_DECLARED_UNPACK_MATCH")
        item=[x for x in n["items"] if x["case_index"]==i and x["mode"]=="packed"];need(len(item)==1)
        x=item[0];need(x["sampler"]==native.base.source_sampler(source.obj(k,"Texture2D").read_typetree(check_read=False)))
        rows.append(dict(case_index=i,material_guid=g,material=matpath.relative_to(PROJECT).as_posix(),material_sha=sha(raw),texture_guid=tg,texture=texturepath.relative_to(PROJECT).as_posix(),packed_sha=x["sha256"]))
    need(len({x["material_guid"] for x in rows})==len({x["texture_guid"] for x in rows})==4)
    snap=transfer.inventory(PROJECT)
    snapshot=json.dumps([snap[0],sorted(snap[1])],sort_keys=True,separators=(",",":")).encode()
    (ROOT/"plan.json").write_text(json.dumps(dict(run_id=a.run_id,export_instance=inst,rows=rows,native_input_sha=sha((native.ROOT/"input.json").read_bytes()),inventory_sha=sha(snapshot)),sort_keys=True)+"\n")
    return dict(private_bounded_export_created=True,selected_material_identity_exact=4,selected_normal_identity_exact=4,material_saved_values_exact=4,source_export_texture_semantics_exact=4,protected_existing_asset_files=len(snap[0]),full_game_export_closed=False)

def source(a):
    history();old=native.stage_source;extra={}
    def hook(cfg,src,chosen):
        result=old(cfg,src,chosen);extra.update(identity_plan(cfg,src,chosen));return result
    native.stage_source=hook
    try:
        # Reuse original stage CLI and its private exception/rehash gate.
        import sys
        argv=sys.argv
        try:
            sys.argv=[argv[0],"--manifest",str(a.manifest),"--tool",str(a.tool),"--out",str(a.out),"--run-id",a.run_id]
            rc=source_stage.main()
        finally:sys.argv=argv
    finally:native.stage_source=old
    if rc:return rc
    q=load(a.out);need(q["source_owners_rehashed"] is q["new_sample_input_rehashed"] is True and extra["selected_normal_identity_exact"]==4)
    q.update(extra);a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("WM01_ASTC_EXPORT_SOURCE "+json.dumps(q,sort_keys=True))
    return 0

def stage_editor(a):
    s=Path("tools/white_mesh_batch/Wm01AstcNormalBundle.cs").read_text()
    def replace(old,new):
        nonlocal s
        need(s.count(old)==1);s=s.replace(old,new)
    replace("public string label;public bool persistent_exact","public string label,asset_sha256,meta_sha256;public bool persistent_exact")
    replace('r.phase="native_creation";','r.phase="native_creation";EditorSettings.serializationMode=SerializationMode.ForceText;')
    replace('r.phase="cleanup";foreach(var path in paths)', '''r.phase="capture_native";
     string cap=Path.Combine(root,"captured");Need(!Directory.Exists(cap));Directory.CreateDirectory(cap);
     foreach(var x in p.items.Where(v=>v.block==4)){
       var path=Asset(x);var row=r.items.Single(v=>v.label==x.label);
       var asset=Path.Combine(cap,x.label+".asset");File.Copy(path,asset);File.Copy(path+".meta",asset+".meta");
       row.asset_sha256=Hash(asset);row.meta_sha256=Hash(asset+".meta");Need(row.asset_sha256==Hash(path)&&row.meta_sha256==Hash(path+".meta"));
     }
     r.phase="cleanup";foreach(var path in paths)''')
    a.editor.write_text(s)

def check_native(path,x,y):
    meta=path.with_name(path.name+".meta");reg=transfer.reg
    asset=path.read_bytes();mb=meta.read_bytes()
    need(0<len(asset)<=reg.NATIVE_TEXTURE2D_LIMIT and 0<len(mb)<=reg.TEXT_LIMIT and sha(asset)==y["asset_sha256"] and sha(mb)==y["meta_sha256"])
    g,folder=reg.meta_identity(reg.read(meta));need(not folder and selective.guid(g) and reg.large_native_texture2d(path,reg.read(meta),2800000) and reg.is_texture(path,reg.read(meta),2800000))
    text=asset.decode("utf-8-sig").replace("\r\n","\n")
    def scalar(name):
        v=re.findall(r"(?m)^  "+re.escape(name)+r":[ \t]*([0-9]+)[ \t]*$",text);need(len(v)==1);return int(v[0])
    need([scalar(k) for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat","m_ColorSpace")]==[x["width"],x["height"],x["mips"],48,0])
    v=re.findall(r"(?m)^  _typelessdata:[ \t]*([0-9a-fA-F]+)[ \t]*$",text)
    need(len(v)==1 and len(v[0])==2*x["bytes"] and sha(bytes.fromhex(v[0]))==x["sha256"])
    return g,asset,mb

def target_occurrences(project,files,guids):
    # All standalone exported Material TexEnvs in the bounded project.
    # Not binary or entire game reference closure. Keep private identities.
    out=Counter();total=0
    for rel in files:
        if not rel.lower().endswith(".mat"):continue
        docs,_=transfer.reg.material_docs(transfer.reg.read(transfer.path(project,rel)))
        for di,doc in enumerate(docs):
            for si,(fid,g,typ) in enumerate(transfer.reg.texenv(doc)):
                total+=1;need(total<=250000)
                if g in guids:out[(rel,di,si,fid,g,typ)]+=1
    return out,total

def run(a,o):
    history();scope=load(a.scope);b=load(a.bundle)
    need(scope["status"]=="PREPARED_FIRST_COHORT_NATIVE_NORMAL_CHAIN" and scope["source_owners_rehashed"] is scope["new_sample_input_rehashed"] is True and scope["selected_normal_identity_exact"]==scope["selected_material_identity_exact"]==4)
    need(b["status"]=="OBSERVED_ORIGINAL_PACKED_ASTC_ANDROID_BUNDLE" and b["levels_exact"]==82 and b["historical_cpu_metrics_exact"] is True)
    plan=load(ROOT/"plan.json");n=load(native.ROOT/"input.json");p=load(astc.ROOT/"input.json");r=load(astc.ROOT/"receipt.json")
    need(plan["run_id"]==n["run_id"]==p["run_id"]==r["run_id"]==a.run_id and plan["native_input_sha"]==sha((native.ROOT/"input.json").read_bytes()) and r["input_sha256"]==sha((astc.ROOT/"input.json").read_bytes()))
    need([x["case_index"] for x in plan["rows"]]==list(range(4)))
    o["phase"]="preimage"
    snap=transfer.inventory(PROJECT);files,dirs=snap
    need(plan["inventory_sha"]==sha(json.dumps([files,sorted(dirs)],sort_keys=True,separators=(",",":")).encode()))
    idx=transfer.meta_index(PROJECT,files,dirs);occupied=set(idx)
    selected={x["material"] for x in plan["rows"]};orig={x["texture_guid"] for x in plan["rows"]};need(len(selected)==len(orig)==4)
    before_missing=transfer.census.census(PROJECT,selected)
    before_refs,slots=target_occurrences(PROJECT,files,orig)
    o.update(protected_existing_asset_files=len(files),bounded_material_slots_scanned=slots,original_normal_consumer_slots=sum(before_refs.values()),selected_missing_slots=sum(k[0] in selected for k in before_missing))
    need(not any(k[0] in selected for k in before_missing))
    need(all(sum(v for k,v in before_refs.items() if k[0]==x["material"] and k[4]==x["texture_guid"] and k[3]==2800000 and k[5]==3)==1 for x in plan["rows"]))
    o["phase"]="native_capture"
    additions={};changes={};mapping={}
    for row in plan["rows"]:
        i=row["case_index"];label=f"wm01_astc_{i}_4";x=next(x for x in p["items"] if x["label"]==label);y=next(y for y in r["items"] if y["label"]==label)
        z=next(z for z in n["items"] if z["case_index"]==i and z["mode"]=="packed");need(z["sha256"]==row["packed_sha"] and z["sampler"]==x["sampler"] and all(z[k]==x[k] for k in ("width","height","mips")))
        g,asset,mb=check_native(CAPTURE/(label+".asset"),x,y)
        need(g not in occupied and g not in mapping.values() and g not in transfer.reg.RESERVED_META_GUIDS)
        need(idx[row["material_guid"]]==(row["material"],False) and idx[row["texture_guid"]]==(row["texture"],False))
        raw=transfer.path(PROJECT,row["material"]).read_bytes();need(sha(raw)==row["material_sha"]==files[row["material"]][1])
        fixed=selective.patch_one(raw,row["texture_guid"],g,occupied)
        mapping[row["texture_guid"]]=g;changes[row["material"]]=(raw,fixed)
        rel=f"Assets/Wm01NormalAstc4_{i}.asset"
        additions[rel]=asset;additions[rel+".meta"]=mb
    need(len(mapping)==len(changes)==4 and len(additions)==8 and sum(map(len,additions.values()))<=transfer.MAX_BYTES)
    need(not ({x.casefold() for x in additions}&{x.casefold() for x in (*files,*dirs)}))
    fresh=set(mapping.values());need(not any(k[4] in fresh for k in before_missing))
    transfer.absence(PROJECT,files,fresh)
    need(transfer.inventory(PROJECT)==snap)
    o["phase"]="private_transaction";made=[];changed=[]
    try:
        for rel,data in sorted(additions.items()):
            path=transfer.path(PROJECT,rel)
            with path.open("xb") as f:made.append(path);f.write(data)
        for rel,(old,new) in changes.items():
            path=transfer.path(PROJECT,rel);need(path.read_bytes()==old)
            changed.append(rel);transfer.atomic(path,new,files[rel][2])
        installed,ids=transfer.inventory(PROJECT)
        need(ids==dirs and set(installed)==set(files)|set(additions))
        need(all(installed[k]==v for k,v in files.items() if k not in changes))
        need(all(installed[k]==(len(new),sha(new),files[k][2]) for k,(old,new) in changes.items()))
        need(all(installed[k][:2]==(len(v),sha(v)) for k,v in additions.items()))
        installed_idx=transfer.meta_index(PROJECT,installed,ids)
        for i,row in enumerate(plan["rows"]):
            g=mapping[row["texture_guid"]];rel=f"Assets/Wm01NormalAstc4_{i}.asset"
            need(installed_idx[g]==(rel,False) and transfer.reg.is_texture(PROJECT/rel,transfer.reg.read(PROJECT/(rel+".meta")),2800000))
        after,total=target_occurrences(PROJECT,installed,orig|fresh)
        want=before_refs.copy()
        for row in plan["rows"]:
            hit=[k for k in want if k[0]==row["material"] and k[4]==row["texture_guid"]];need(len(hit)==1 and want[hit[0]]==1)
            k=hit[0];del want[k];want[(*k[:4],mapping[k[4]],2)]+=1
        need(after==want and total==slots and transfer.census.census(PROJECT,selected)==before_missing)
        o.update(native_assets_added=4,material_pointer_changes=4,other_files_unchanged=True,material_consumer_multiset_exact=True,b46_missing_multiset_unchanged=True,installed_native_types_exact=4,installed_payloads_exact=4)
    finally:
        for rel in reversed(changed):transfer.atomic(transfer.path(PROJECT,rel),changes[rel][0],files[rel][2])
        for path in reversed(made):path.unlink()
        need(transfer.inventory(PROJECT)==snap and transfer.census.census(PROJECT,selected)==before_missing and target_occurrences(PROJECT,files,orig)==(before_refs,slots))
        o["exact_rollback"]=True
    o.update(status="OBSERVED_BOUNDED_ORIGINAL_NORMAL_NATIVE_TRANSFER_ABA",phase="complete")

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_editor(self):
        with tempfile.TemporaryDirectory() as d:
            a=argparse.Namespace(editor=Path(d)/"editor.cs");stage_editor(a);s=a.editor.read_text()
            self.assertIn("SerializationMode.ForceText",s);self.assertIn("row.asset_sha256=Hash(asset)",s);self.assertIn("p.items.Where(v=>v.block==4)",s)
    def test_occurrence_scope(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets").mkdir();f=p/"Assets/a.mat";f.write_bytes(selective.fixture())
            rows,total=target_occurrences(p,{"Assets/a.mat":None},{selective.G})
            self.assertEqual(total,3);self.assertEqual(sum(rows.values()),1)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("source","stage-editor","verify"))
    for k in ("manifest","tool","out","editor","scope","bundle"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="source":return source(a)
    if a.mode=="stage-editor":stage_editor(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",full_game_export_closed=False,full_game_fanout_verified=False,actual_game_import=False,game_runtime=False,production_modified=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    try:run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC_EXPORT_TRANSFER "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())

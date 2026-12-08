"""Persistent original Material PPtr import and Android bundle A/B/A.

Only the four admitted source-traced materials and their exact 13 PNG/metas,
four real Unity native ASTC assets/metas. No scene or shader modification:
the original exported engine redirect is preserved in every arm. Explicit
bundle addresses authenticate identity; not full-game dependency discovery.
"""
import argparse,json,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from tools.white_mesh_batch import wm01_astc_selective_binding as selective
from tools.gt_top_original_renderer import probe as graph
from tools.white_mesh_batch.d_android_native_bundle import numeric_values

need=tx.need;sha=tx.sha;load=tx.load
ROOT=Path("wm01-astc-material-private")
NAMES=("A","B","A_rollback")
def history():
    tx.history()
    a=load(Path("clients/WHITE_MESH/actual-47961858339.json"));q=a["observation"];s=a["source_stage"]
    need(a["run_id"]==47961858339 and a["job_id"]==147125983452 and a["head_sha"]=="7cf2e8bebdbd44d89604cb7300933fec80ffe172" and a["conclusion"]=="success" and a["authored_controls"]==34)
    need(s["selected_normal_identity_exact"]==s["selected_material_identity_exact"]==4 and s["source_owners_rehashed"] is True and a["bundle"]["levels_exact"]==82)
    need(q["status"]=="OBSERVED_BOUNDED_ORIGINAL_NORMAL_NATIVE_TRANSFER_ABA" and q["protected_existing_asset_files"]==27078 and q["bounded_material_slots_scanned"]==7454 and q["original_normal_consumer_slots"]==5 and q["selected_missing_slots"]==0 and q["material_pointer_changes"]==q["native_assets_added"]==4)
    need(all(q[k] is True for k in ("exact_rollback","other_files_unchanged","b46_missing_multiset_unchanged","material_consumer_multiset_exact")))

def stage_packet(a,o):
    history()
    proof=load(a.transfer)
    need(proof["status"]=="OBSERVED_BOUNDED_ORIGINAL_NORMAL_NATIVE_TRANSFER_ABA" and proof["exact_rollback"] is True and proof["material_pointer_changes"]==4 and proof["installed_payloads_exact"]==4)
    plan=load(tx.ROOT/"plan.json");p=load(tx.astc.ROOT/"input.json");r=load(tx.astc.ROOT/"receipt.json")
    need(plan["run_id"]==p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((tx.astc.ROOT/"input.json").read_bytes()))
    snap=tx.transfer.inventory(tx.PROJECT);files,dirs=snap
    need(plan["inventory_sha"]==sha(json.dumps([files,sorted(dirs)],sort_keys=True,separators=(",",":")).encode()))
    idx=tx.transfer.meta_index(tx.PROJECT,files,dirs);occupied=set(idx)
    need(not ROOT.exists());ROOT.mkdir(mode=0o700);payload=ROOT/"payload";payload.mkdir(mode=0o700)
    tracked={};textures={};materials=[];fresh=set()
    def add(rel,raw):
        dest=tx.transfer.path(payload,rel)
        if rel in tracked:need(dest.read_bytes()==raw and sha(raw)==tracked[rel]);return
        need(not dest.exists());dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw);tracked[rel]=sha(raw)
    def copy(rel):
        for path in (rel,rel+".meta"):
            raw=tx.transfer.path(tx.PROJECT,path).read_bytes();need(sha(raw)==files[path][1]);add(path,raw)
    for i,row in enumerate(plan["rows"]):
        need(row["case_index"]==i and idx[row["material_guid"]]==(row["material"],False))
        raw=tx.transfer.path(tx.PROJECT,row["material"]).read_bytes();fid,typed=selective.material_body(raw)
        need(fid==2100000 and sha(raw)==row["material_sha"])
        a_slots=stage.slot_packet(typed,row["material_guid"]);need(len(a_slots)==9)
        for x in a_slots:
            if not x["file_id"]:continue
            g=x["guid"];need(x["file_id"]==2800000 and g in idx and not idx[g][1])
            rel=idx[g][0];need(rel.lower().endswith(".png") and tx.transfer.reg.is_texture(tx.PROJECT/rel,tx.transfer.reg.read(tx.PROJECT/(rel+".meta")),2800000))
            copy(rel)
            if g not in textures:textures[g]=dict(path=rel,guid=g,file_id=2800000,address=f"wm01_tex_{len(textures)}")
        label=f"wm01_astc_{i}_4"
        x=next(x for x in p["items"] if x["label"]==label);y=next(y for y in r["items"] if y["label"]==label)
        g,asset,meta=tx.check_native(tx.CAPTURE/(label+".asset"),x,y)
        need(g not in occupied|fresh);fresh.add(g)
        fixed=selective.patch_one(raw,row["texture_guid"],g,occupied)
        _,changed=selective.material_body(fixed);b_slots=stage.slot_packet(changed,row["material_guid"])
        need([v for v in b_slots if v["name"]!="_BumpMap"]==[v for v in a_slots if v["name"]!="_BumpMap"])
        native_path=f"Assets/Wm01NormalAstc4_{i}.asset"
        need(native_path not in files and native_path+".meta" not in files)
        add(native_path,asset);add(native_path+".meta",meta);copy(row["material"])
        (ROOT/f"case{i}-a.mat").write_bytes(raw);(ROOT/f"case{i}-b.mat").write_bytes(fixed)
        shader=typed["m_Shader"];need(type(shader["fileID"]) is int and shader["fileID"]>0 and isinstance(shader["guid"],str))
        normal=dict(path=native_path,guid=g,file_id=2800000,address=f"wm01_astc_{i}",**{k:x[k] for k in ("width","height","mips","bytes","sha256","sampler")})
        materials.append(dict(case_index=i,path=row["material"],guid=row["material_guid"],file_id=fid,address=f"wm01_mat_{i}",a_sha256=sha(raw),b_sha256=sha(fixed),a_slots=a_slots,b_slots=b_slots,shader_guid=shader["guid"],shader_file_id=shader["fileID"],keywords=sorted(graph.keywords(typed)),normal=normal))
    need(len(textures)==13 and len(tracked)==42 and len(materials)==len(fresh)==4 and tx.transfer.inventory(tx.PROJECT)==snap)
    (ROOT/"input.json").write_text(json.dumps(dict(run_id=a.run_id,files=[dict(path=k,sha256=v) for k,v in sorted(tracked.items())],textures=list(textures.values()),materials=materials),sort_keys=True)+"\n")
    o.update(status="PREPARED_ORIGINAL_ASTC_MATERIAL_IMPORT_ABA",original_materials=4,original_textures=13,native_textures=4,private_payload_files=42,exact_transfer_replayed=True,source_export_unchanged=True)

def material_bundle(p,arm):
    import UnityPy
    name=arm["name"];need(name in NAMES)
    path=ROOT/"bundles"/name/"wm01-materials";data=path.read_bytes()
    need(0<len(data)==arm["bundle_bytes"]<=256*1024**2 and sha(data)==arm["bundle_sha256"])
    objects=list(UnityPy.load(data).objects);need(0<len(objects)<=5000)
    resolver=binary.Resolver(objects);expected={x["address"]:(x,"Material") for x in p["materials"]};expected.update({x["address"]:(x,"Texture2D") for x in p["textures"]+[m["normal"] for m in p["materials"]]})
    targets={};owners=[x for x in objects if x.type.name=="AssetBundle"];need(len(owners)==1)
    owner=owners[0]
    for entry in owner.read_typetree()["m_Container"]:
        key,val=entry if isinstance(entry,(list,tuple)) else (entry["first"],entry["second"])
        need(key in expected and key not in targets)
        targets[key]=resolver.ptr(owner,val["asset"],expected[key][1])
    need(set(targets)==set(expected) and len({binary.objkey(x) for x in targets.values()})==21)
    by_guid={x["guid"]:targets[key] for key,(x,typ) in expected.items() if typ=="Texture2D"}
    need(len(by_guid)==17)
    sig={g:binary.texture_sig(t) for g,t in by_guid.items()}
    for m in p["materials"]:
        x=m["normal"];t=by_guid[x["guid"]];tree=t.read_typetree(check_read=False)
        need(sig[x["guid"]]==(x["width"],x["height"],x["mips"],48,x["bytes"],x["sha256"]) and tree["m_ColorSpace"]==0 and tx.native.base.source_sampler(tree)==x["sampler"])
    shaders=[];slot_count=0
    for i,m in enumerate(p["materials"]):
        obj=targets[m["address"]];tree=obj.read_typetree()
        shader=resolver.ptr(obj,tree["m_Shader"],"Shader",engine=True)
        need(shader is not None)
        if isinstance(shader,tuple):need(shader[2]==m["shader_file_id"]);shaders.append(shader)
        else:
            n=binary.shader_name(shader);need(n==arm["shader_names"][i]);shaders.append(("packaged_shader",n))
        need(sorted(graph.keywords(tree))==m["keywords"])
        _,doc=selective.material_body((ROOT/f"case{i}-a.mat").read_bytes())
        need(numeric_values(tree,exported=False)==numeric_values(doc,exported=True))
        slots=binary.bundle_texenvs(tree["m_SavedProperties"]["m_TexEnvs"]);wanted={v["name"]:v for v in m["b_slots" if name=="B" else "a_slots"]}
        need(set(slots)==set(wanted))
        for k,(pp,uv) in slots.items():
            x=wanted[k];need(binary.uv_bits(uv)==binary.uv_bits(x["scale"]+x["offset"]))
            t=resolver.ptr(obj,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
            need(t is None if x["file_id"]==0 else t is not None and binary.objkey(t)==binary.objkey(by_guid[x["guid"]]))
            slot_count+=1
    need(slot_count==36)
    return sig,shaders,slot_count

def verify(a,o):
    history();s=load(a.stage);need(s["status"]=="PREPARED_ORIGINAL_ASTC_MATERIAL_IMPORT_ABA" and s["exact_transfer_replayed"] is True)
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json");o.update(editor_status=r["status"],editor_phase=r["phase"],editor_arms=len(r["arms"]),editor_failure_category=r.get("failure_category",""))
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["android_target"] is r["private_guard"] is r["rollback_bytes_exact"] is True and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text().strip())==0)
    need([x["name"] for x in r["arms"]]==list(NAMES))
    for f in p["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    for m in p["materials"]:
        for arm in ("a","b"):need(sha((ROOT/f"case{m['case_index']}-{arm}.mat").read_bytes())==m[arm+"_sha256"])
    obs=[];rows=[]
    for x in r["arms"]:
        need(all(x[k] is True for k in ("tracked_before","tracked_after","bundle_built")) and x["materials_exact"]==x["native_exact"]==x["shader_exact"]==x["keywords_exact"]==4 and x["slots_exact"]==36 and x["texture_identities_exact"]==13 and x["runtime_bump_exact"]==x["runtime_bump_exposed"] and 0<=x["runtime_bump_exact"]<=4)
        o["phase"]="binary_"+x["name"];obs.append(material_bundle(p,x))
        rows.append({k:x[k] for k in ("name","materials_exact","slots_exact","shader_exact","keywords_exact","native_exact","texture_identities_exact","runtime_bump_exact","runtime_bump_exposed")})
    need(obs[0]==obs[1]==obs[2] and len({tuple(x["shader_names"]) for x in r["arms"]})==1 and len({x["runtime_bump_exact"] for x in r["arms"]})==1)
    o.update(status="OBSERVED_ORIGINAL_ASTC_MATERIAL_IMPORT_ANDROID_BUNDLE_ABA",phase="complete",rows=rows,actual_editor_material_observations=12,actual_editor_slots_exact=108,binary_slots_exact=108,binary_native_payloads_exact=12,all_17_texture_payloads_unchanged_across_arms=True,unchanged_shader_redirect=True,rollback_bytes_exact=True,android_bundles=3)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_selective_packet(self):
        raw=selective.fixture();_,a=selective.material_body(raw);_,b=selective.material_body(selective.patch_one(raw,selective.G,selective.H,{selective.G,selective.OTHER}))
        aa=stage.slot_packet(a,"d"*32);bb=stage.slot_packet(b,"d"*32)
        self.assertEqual([x["name"] for x,y in zip(aa,bb) if x!=y],["_BumpMap"])
    def test_player_source(self):
        s=Path("tools/white_mesh_batch/Wm01AstcMaterialImport.cs").read_text()
        for token in ("AssetDatabase.ImportAsset", "BuildTarget.Android","GetRawTextureData<byte>","r.rollback_bytes_exact=Tracked","RGBA_ASTC4X4_UNorm","m_SavedProperties.m_TexEnvs"):self.assertIn(token,s)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("transfer","stage","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_full_scene_import=False,full_game_fanout_verified=False,original_shader_body_restored_here=False,production_modified=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    try:
        if a.mode=="stage":stage_packet(a,o)
        else:verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC_MATERIAL_IMPORT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())

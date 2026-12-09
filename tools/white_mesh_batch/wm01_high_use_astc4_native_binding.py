"""Two high-use ASTC4 normal candidates: native Android bundle and private
original material pointer transaction. No actual scene draw or installation.
"""
import argparse,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tools.white_mesh_batch import wm01_high_use_normal_astc_cpu as cpu
from tools.white_mesh_batch import wm01_astc_normal_bundle as native
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as prior
from tools.white_mesh_batch import wm01_astc_selective_binding as binding

mip=cpu.mip;astc=cpu.astc;need=mip.need;load=mip.load;sha=mip.sha
ROOT=native.ROOT;transfer=prior.transfer;PROJECT=mip.high.ROOT/"payload"
STATUS="OBSERVED_WM01_HIGH_USE_ASTC4_NATIVE_AND_PACKET_BINDING"

def history():
    baseline=cpu.historical()
    r=load(Path("clients/WHITE_MESH/actual-48264941851.json"));q=r["observation"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["authored_controls"],r["successful_steps"])==
         (48264941851,148167848573,"0c352b8291a116e4d4848460e03eb9ef4667903a","success",141,19))
    need(r["cleanup_success"] and q["status"]==cpu.STATUS and q["source_identity_reauthenticated"] and q["source_rehash_gate_passed"])
    need(q["historical_etc_reference"]==baseline and q["candidate_mips"]==44 and q["candidate_rgb_improvements"]==4)
    rows=[x for x in q["candidates"] if x["astc_block"]==4]
    need([(x["storage_mode"],x["encoded_bytes"],x["top"]["rgb_max_gt_32"],x["lower"]["rgb_max_gt_32"],
           x["native_packed_product_green_metrics"]["product_green_max_gt_32_over_255"]) for x in rows]==
         [("packed",1398128,118,69,2),("unpacked",1398128,10,11,16)])
    return baseline,rows,r["calibration"]

def packet(run):
    p=load(mip.high.ROOT/"input.json");s=load(mip.high.ROOT/mip.PRIVATE)
    need(p["run_id"]==run and s["binding"]==mip.identity(p) and len(s["targets"])==3)
    for v in s["targets"].values():mip.check_snapshot(v)
    normals=[(g,v) for g,v in s["targets"].items() if (v["format"],v["color_space"],v["usage"])==(12,0,3)]
    need(len(normals)==1);g,q=normals[0]
    need((q["width"],q["height"],q["mips"])==cpu.SHAPE)
    slots=[x for x in p["material"]["slots"] if x["guid"]==g and x["file_id"]]
    need(len(slots)==1 and slots[0]["name"]=="_BumpMap" and slots[0]["file_id"]==2800000)
    files,dirs=transfer.inventory(PROJECT);expected={x["path"]:x["sha256"] for x in p["files"]}
    need(set(files)==set(expected) and all(files[k][1]==v for k,v in expected.items()))
    idx=transfer.meta_index(PROJECT,files,dirs)
    m=p["material"];t=next(x for x in p["textures"] if x["guid"]==g)
    need(idx[m["guid"]]==(m["path"],False) and idx[g]==(t["path"],False) and files[m["path"]][1]==m["sha256"])
    return p,g,q,(files,dirs),idx

def stage(a,o):
    base,rows,cal=history();s=load(a.scope);c=load(a.calibration)
    need(c==cal and s["run_id"]==a.run_id and s["status"]=="PREPARED_WM01_HIGH_USE_RESTORED_SCENE"
         and s["source_rehash_gate_passed"] and s["contrast_both_export_inventories_unchanged"]
         and s["contrast_augmented_input_rehashed"] and s["high_use_source_mips_snapshot_complete"])
    need((s["contrast_selected_provider_count"],s["contrast_provider_bytes"],s["high_use_source_mips"])==(1,1779131136,33))
    p,g,q,snap,idx=packet(a.run_id)
    need(not ROOT.exists());ROOT.mkdir(mode=0o700);items=[]
    parser=astc.parse_astc
    with tempfile.TemporaryDirectory(prefix="wm01-high-use-astc4-",dir=ROOT) as d:
        for i,expected in enumerate(rows):
            blocks=[]
            def capture(raw,w,h,b):
                z=parser(raw,w,h,b);need(b==4 and len(z)==native.extent(w,h,b));blocks.append(z);return z
            with patch.object(astc,"parse_astc",capture):
                actual=cpu.candidate(q,cpu.MODES[i],4,a.exe,Path(d),base)
            need(actual==expected and len(blocks)==11)
            raw=b"".join(blocks);sizes=[len(x) for x in blocks]
            need(len(raw)==1398128 and sizes==[native.extent(max(1,1024>>j),max(1,1024>>j),4) for j in range(11)])
            label=f"wm01_astc_{i}_4";file=label+".astcbin";(ROOT/file).write_bytes(raw)
            items.append(dict(case_index=i,block=4,format=48,label=label,file=file,width=1024,height=1024,mips=11,
                              bytes=len(raw),sha256=sha(raw),level_bytes=sizes,sampler=q["sampler"]))
    need(transfer.inventory(PROJECT)==snap)
    (ROOT/"input.json").write_text(json.dumps(dict(run_id=a.run_id,items=items),sort_keys=True)+"\n")
    o.update(status="PREPARED_WM01_HIGH_USE_ASTC4_NATIVE",phase="complete",historical_cpu_metrics_exact=True,
             source_material_slot_exact=True,source_rehash_gate_passed=True,textures=2,mips=22,compressed_bytes=2796256)

def editor(a):
    prior.stage_editor(a);s=a.editor.read_text()
    for old,new in (("p.items.Length==8","p.items.Length==2"),("Distinct().Count()==8","Distinct().Count()==2"),
                    ("x.case_index<4&&(x.block==4||x.block==6)","x.case_index<2&&x.block==4")):
        need(s.count(old)==1);s=s.replace(old,new)
    a.editor.write_text(s)

def verify(a,o):
    history();st=load(a.stage);need(st["status"]=="PREPARED_WM01_HIGH_USE_ASTC4_NATIVE" and st["historical_cpu_metrics_exact"] and st["source_material_slot_exact"])
    p,g,q,snap,idx=packet(a.run_id);files,dirs=snap;m=p["material"]
    n=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    need(n["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
    need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2"
         and r["android_target"] is r["private_guard"] is r["native_assets_removed"] is r["bundle_built"] is True)
    need(int((ROOT/"editor-exit-code").read_text().strip())==0 and len(n["items"])==len(r["items"])==2)
    o["phase"]="independent_android_bundle"
    import UnityPy
    raw=(ROOT/"bundle"/"wm01-astc-controls").read_bytes()
    need(0<len(raw)==r["bundle_bytes"]<=128*1024**2 and sha(raw)==r["bundle_sha256"])
    objects=list(UnityPy.load(raw).objects);need(0<len(objects)<=64)
    tex=[x for x in objects if x.type.name=="Texture2D"];need(len(tex)==2)
    named={x.read_typetree()["m_Name"]:x for x in tex};need(set(named)=={x["label"] for x in n["items"]})
    resolver=native.native.bundles.Resolver(objects);addresses=set()
    for owner in (x for x in objects if x.type.name=="AssetBundle"):
        for entry in owner.read_typetree()["m_Container"]:
            k,v=entry if isinstance(entry,(list,tuple)) else (entry["first"],entry["second"])
            label=Path(k).stem.lower();need(label in named and label not in addresses)
            target=resolver.ptr(owner,v["asset"],"Texture2D")
            need(native.native.bundles.objkey(target)==native.native.bundles.objkey(named[label]));addresses.add(label)
    need(addresses==set(named))
    captures=[];fresh=set()
    for i,(x,y) in enumerate(zip(n["items"],r["items"],strict=True)):
        need(x["case_index"]==i and x["label"]==y["label"]==f"wm01_astc_{i}_4" and x["file"]==x["label"]+".astcbin")
        need(x["format"]==48 and x["block"]==4 and x["mips"]==11 and x["sampler"]==q["sampler"])
        need(y["persistent_exact"] is y["geometry_exact"] is y["sampler_exact"] is y["raw_exact"] is True)
        expected=(ROOT/x["file"]).read_bytes();need(len(expected)==x["bytes"]==1398128 and sha(expected)==x["sha256"])
        obj=named[x["label"]];t=obj.read_typetree(check_read=False);data=bytes(obj.read().get_image_data())
        need(tuple(t[k] for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat","m_ColorSpace"))==(1024,1024,11,48,0))
        need(native.native.base.source_sampler(t)==x["sampler"] and data==expected
             and x["level_bytes"]==[native.extent(max(1,1024>>j),max(1,1024>>j),4) for j in range(11)])
        guid,asset,meta=prior.check_native(ROOT/"captured"/(x["label"]+".asset"),x,y)
        need(guid not in idx and guid not in fresh);fresh.add(guid);captures.append((guid,asset,meta))
    o.update(android_bundle_textures=2,exact_compiled_mips=22,source_sampler_exact_textures=2,native_payloads_exact=2)
    transfer.absence(PROJECT,files,fresh);need(transfer.inventory(PROJECT)==snap)
    mat=transfer.path(PROJECT,m["path"]);before=mat.read_bytes()
    need(sha(before)==m["sha256"]==files[m["path"]][1])
    o["phase"]="private_material_binding";o["candidate_transactions_completed"]=0
    original_refs,total=prior.target_occurrences(PROJECT,files,{g})
    hits=list(original_refs);need(len(hits)==1 and original_refs[hits[0]]==1 and hits[0][0]==m["path"]
                                   and hits[0][3:]==(2800000,g,3))
    for i,(guid,asset,meta) in enumerate(captures):
        rel=f"Assets/Wm01HighUseAstc4_{i}.asset";additions={rel:asset,rel+".meta":meta}
        need(not ({k.casefold() for k in additions}&{k.casefold() for k in (*files,*dirs)}))
        new=binding.patch_one(before,g,guid,set(idx));made=[];changed=False
        try:
            for k,v in additions.items():
                path=transfer.path(PROJECT,k)
                with path.open("xb") as f:made.append(path);f.write(v)
            changed=True;transfer.atomic(mat,new,files[m["path"]][2])
            after,d=transfer.inventory(PROJECT);need(d==dirs and set(after)==set(files)|set(additions))
            need(all(after[k]==v for k,v in files.items() if k!=m["path"]))
            need(after[m["path"]]==(len(new),sha(new),files[m["path"]][2]))
            need(all(after[k][:2]==(len(v),sha(v)) for k,v in additions.items()))
            need(transfer.meta_index(PROJECT,after,d)[guid]==(rel,False))
            need(transfer.reg.is_texture(PROJECT/rel,transfer.reg.read(PROJECT/(rel+".meta")),2800000))
            refs,nslots=prior.target_occurrences(PROJECT,after,{g,guid})
            key=hits[0];need(nslots==total and dict(refs)=={(*key[:4],guid,2):1})
        finally:
            if changed:transfer.atomic(mat,before,files[m["path"]][2])
            for path in reversed(made):path.unlink()
            need(transfer.inventory(PROJECT)==snap and prior.target_occurrences(PROJECT,files,{g})==(original_refs,total))
        o["candidate_transactions_completed"]+=1
    need(o["candidate_transactions_completed"]==2)
    o.update(status=STATUS,phase="complete",protected_packet_files=len(files),packet_texenv_slots=total,
             exact_rollback=True,only_bumpmap_pointer_changed_each_arm=True,material_values_unchanged=True,
             native_assets_removed=True,full_export_fanout_verified=False,original_scene_drawn=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","editor","verify"))
    for k in ("scope","calibration","exe","stage","editor","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="editor":editor(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,
           production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False,
           gpu_sampler_verified=False,production_format_admitted=False)
    try:
        if a.mode=="stage":stage(a,o)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_HIGH_USE_ASTC4_NATIVE_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]!="INCONCLUSIVE" else 2

class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(len(history()[1]),2)
    def test_editor_scope(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"editor.cs";editor(argparse.Namespace(editor=p));s=p.read_text()
            self.assertIn("p.items.Length==2",s);self.assertIn("Distinct().Count()==2",s)
            self.assertIn("x.case_index<2&&x.block==4",s);self.assertIn("row.asset_sha256=Hash(asset)",s)

if __name__=="__main__":raise SystemExit(main())

"""Install a source-bound diagnostic candidate in a disposable full export.

Requires the actual successful full_project_join private plan and a recovered
candidate from the same authenticated source shader. No original bytes leave
the runner. Never touches an original source checkout or a production project.
The original shared material and all other renderer slots stay intact.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import unittest

from clients.IN_GAME_PROOF import candidate_isolation as iso
from clients.IN_GAME_PROOF import full_scene_reader as scene_reader

def need(ok,code):
    if not ok:raise ValueError(code)

def sha(raw):return hashlib.sha256(raw).hexdigest()
def pinned_path(root,rel,ext):
    need(type(rel) is str and rel.startswith("Assets/") and "\\" not in rel,"asset_relative_path")
    p=root/rel
    need(p.suffix==ext and p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)) and
         p.resolve().is_relative_to(root.resolve()),"asset_path")
    return p
def read_bounded(p,n):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=n,"private_file_bound")
    return p.read_bytes()
def ptr(v):
    need(type(v) is list and len(v)==3 and type(v[0]) is int and
         type(v[1]) is str and str(v[2]) in ("0","2","3"),"pointer_schema")
    p=(v[0],v[1],int(v[2]));iso.pointer(*p);return p

def atomic(p,raw):
    fd,name=tempfile.mkstemp(prefix=".raft-proof-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(raw)
        os.chmod(name,0o600)
        os.replace(name,p)
    finally:
        if os.path.exists(name):os.unlink(name)

def file_sha(p):
    with scene_reader.open_scene(p) as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def prepare_scene_patch(scene,text,target,original,clone_guid):
    need(target in text.rows and text.rows[target][:2]==[23,False],"target_document_not_unique_exact")
    _,_,start,end=text.rows[target]
    body=text.raw_slice(slice(start,end))
    prefix=f"%YAML 1.1\n--- !u!23 &{target}\n".encode()
    patched=iso.patch_renderer_slot(prefix+body,target,original,clone_guid)[len(prefix):]
    source_hash=hashlib.sha256();output_hash=hashlib.sha256()
    fd,name=tempfile.mkstemp(prefix=".raft-proof-scene-",dir=scene.parent)
    staged=Path(name)
    try:
        with os.fdopen(fd,"wb") as out,scene_reader.open_scene(scene) as inp:
            need(scene_reader.pin(os.fstat(inp.fileno()))==text.pin,"full_scene_changed")
            def emit(b):
                out.write(b);output_hash.update(b)
            def copy(n):
                while n:
                    b=inp.read(min(n,1024**2));need(bool(b),"full_scene_changed")
                    source_hash.update(b);emit(b);n-=len(b)
            copy(start)
            old=inp.read(end-start);need(old==body,"full_scene_changed")
            source_hash.update(old);emit(patched)
            copy(text.size-end)
            need(not inp.read(1) and scene_reader.pin(os.fstat(inp.fileno()))==text.pin and
                 source_hash.hexdigest()==text.sha256,"full_scene_changed")
            out.flush();os.fsync(out.fileno())
        digest=output_hash.hexdigest()
        need(file_sha(staged)==digest,"install_readback_mismatch")
        return staged,digest
    except Exception:
        staged.unlink(missing_ok=True);raise

def namespace(root,guids,relative):
    need(root.is_dir() and not root.is_symlink(),"project_assets_root")
    found=0
    count=0
    for parent,dirs,files in os.walk(root,followlinks=False):
        count+=len(dirs)+len(files)
        need(count<=2_000_000,"asset_namespace_budget")
        d=Path(parent)
        need(all(not (d/n).is_symlink() for n in dirs+files),"linked_asset")
        for n in files:
            p=d/n
            if p.suffix.casefold()!=".meta":continue
            need(p.suffix==".meta" and p.stat().st_size<=4*1024**2,"meta_bound")
            g=re.findall(rb"(?m)^guid:[ \t]*([a-fA-F0-9]{32})[ \t]*(?=\r?$)",p.read_bytes())
            need(len(g)==1,"meta_guid_shape")
            found+=1
            need(g[0].decode().lower() not in guids,"candidate_guid_collision")
        need(not any((d/n).relative_to(root.parent).as_posix().casefold() in relative for n in dirs+files),"candidate_path_collision")
    return found

def shader_meta(g):
    return ("fileFormatVersion: 2\nguid: "+g+"\nShaderImporter:\n  externalObjects: {}\n  defaultTextures: []\n  nonModifiableTextures: []\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()
def folder_meta(g):
    return ("fileFormatVersion: 2\nguid: "+g+"\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()

def validated_payload(plan,packet,raw,run):
    need(plan.get("status")=="OBSERVED_CASE0_FULL_PROJECT_JOIN" and plan.get("run_id")==run and
         plan.get("source_target_identity_exact") is True and plan.get("full_export_renderer_graph_exact") is True and
         plan.get("material_numeric_keyword_slots_exact") is True and
         plan.get("enabled_original_scenes")==40 and plan.get("vertices")==12,"full_join_required")
    need(packet.get("run_id")==run and packet.get("source_rehash_gate_passed") is True and packet.get("source_shader_sha")==plan["source_shader_sha"] and
         packet.get("name")=="Hidden/WM01/FifthFullDiagnostic" and sha(raw)==packet.get("sha256"),"candidate_source_binding")
    lanes=packet.get("lanes")
    need(type(lanes) is list and len(lanes)==7 and
         [len(x["variants"]) for x in lanes]==[96,156,32,96,48,120,16] and
         [sum(v.get("diagnostic_addition") is True for v in x["variants"]) for x in lanes]==[16,0,0,16,8,0,0],"candidate_variant_domain")
    need(raw.startswith(b'Shader "Hidden/WM01/FifthFullDiagnostic" {'),"candidate_shader_header")

def run(a,o):
    root=a.project.absolute();temp=Path(os.environ["RUNNER_TEMP"]).resolve()
    need(root.resolve().is_relative_to(temp) and root.name=="ExportedProject" and
         not any(p.is_symlink() for p in (root,*root.parents)),"not_private_full_export")
    need(all(p.resolve().is_relative_to(temp) and not p.is_symlink() for p in (a.join,a.packet,a.shader,a.out,a.installed_plan)),"private_runner_only")
    plan=json.loads(read_bounded(a.join,65536));packet=json.loads(read_bounded(a.packet,8*1024**2));shader=read_bounded(a.shader,128*1024**2)
    validated_payload(plan,packet,shader,a.run_id)
    o["phase"]="pinned_scene_material"
    scene=pinned_path(root,plan["scene_path"],".unity");mat=pinned_path(root,plan["material_path"],".mat")
    scene_text=scene_reader.SceneText(scene);mat_raw=read_bounded(mat,4*1024**2)
    need(scene_text.sha256==plan["scene_sha"] and sha(mat_raw)==plan["material_sha"],"full_export_preimage_drift")
    target=plan["renderer_id"];original=ptr(plan["material_pointer"]);old_shader=ptr(plan["shader_pointer"])
    context,renderer_ids=scene_reader.context_manifest(scene_text)
    depth=plan.get("target_hierarchy_depth")
    need(all(plan.get(k)==v for k,v in context.items()) and target in renderer_ids and
         type(depth) is int and 1<=depth<=1024,"full_scene_context_census")
    context["target_hierarchy_depth"]=depth
    gs,gm=iso.new_guids(sha(mat_raw),sha(shader),scene_text.sha256,target,[])
    gd=sha(("raft-independent-proof-folder:"+gs).encode())[:32]
    gr=sha(("raft-independent-proof-resources:"+gs).encode())[:32]
    guids={gs,gm,gd,gr}
    need(len(guids)==4,"guid_collision")
    rel="Assets/RaftIndependentProof"
    folder=root/rel;resources=folder/"Resources"
    shader_path=folder/"Recovered.shader";clone_path=resources/"RaftProofTarget.mat"
    new={folder.with_suffix(".meta"):folder_meta(gd),resources.with_suffix(".meta"):folder_meta(gr),
         shader_path:shader,shader_path.with_suffix(".shader.meta"):shader_meta(gs),
         clone_path:iso.clone_material(mat_raw,original[0],old_shader,gs),
         clone_path.with_suffix(".mat.meta"):iso.clone_meta(gm)}
    o["phase"]="namespace"
    occupied=namespace(root/"Assets",guids,{rel.casefold(),(rel+".meta").casefold()})
    need(not folder.exists() and not any(p.exists() for p in new) and not a.installed_plan.exists(),"candidate_preexists")
    o["phase"]="apply_private_isolated_candidate"
    created=[];staged=None;backup=None
    modified=False
    try:
        staged,patched_sha=prepare_scene_patch(scene,scene_text,target,original,gm)
        folder.mkdir(mode=0o700);resources.mkdir(mode=0o700)
        for p,raw in new.items():
            with p.open("xb") as f:
                created.append(p);f.write(raw)
            p.chmod(0o600)
        need(scene_reader.pin(scene.stat())==scene_text.pin,"full_scene_changed")
        fd,name=tempfile.mkstemp(prefix=".raft-proof-original-",dir=scene.parent);os.close(fd)
        backup=Path(name);backup.unlink();os.link(scene,backup,follow_symlinks=False)
        os.replace(staged,scene);modified=True
        need(sha(mat.read_bytes())==plan["material_sha"] and file_sha(scene)==patched_sha and
             all(p.read_bytes()==raw for p,raw in new.items()),"install_readback_mismatch")
        # Kept only in the same private runner for Editor/runtime admission.
        private=dict(run_id=a.run_id,scene_path=plan["scene_path"],scene_build_index=plan["scene_build_index"],
                     renderer_id=target,game_object_id=plan["game_object_id"],mesh_guid=plan["mesh_guid"],
                     mesh_id=plan["mesh_id"],source_material_path=plan["material_path"],
                     shader_path=shader_path.relative_to(root).as_posix(),candidate_shader_sha=sha(shader),
                     clone_path=clone_path.relative_to(root).as_posix(),clone_sha=sha(new[clone_path]),
                     clone_guid=gm,scene_sha=patched_sha,vertices=12,
                     candidate_name=packet["name"],scene_renderer_ids=renderer_ids,**context)
        with a.installed_plan.open("x",encoding="utf8") as f:json.dump(private,f,sort_keys=True)
        a.installed_plan.chmod(0o600)
    except Exception:
        if modified:os.replace(backup,scene)
        for p in reversed(created):p.unlink(missing_ok=True)
        if resources.is_dir():resources.rmdir()
        if folder.is_dir():folder.rmdir()
        a.installed_plan.unlink(missing_ok=True)
        raise
    finally:
        if staged is not None:staged.unlink(missing_ok=True)
        if backup is not None:backup.unlink(missing_ok=True)
    o.update(status="INSTALLED_PRIVATE_CASE0_CANDIDATE",phase="complete",source_material_unchanged=True,
             exactly_one_renderer_slot_changed=True,original_scene_other_bytes_unchanged=True,
             candidate_keys=564,original_scene_count=40,namespace_meta_count=occupied,
             full_scene_explicit_renderer_count=len(renderer_ids),full_scene_census_exact=True,
             shader_imported=False,player_built=False,game_runtime=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","join","packet","shader","installed-plan","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="admission",run_id=a.run_id,production_modified=False,original_payload_exported=False,APK=False,XAPK=False)
    try:run(a,o)
    except Exception as e:
        allowed={"asset_relative_path","asset_path","private_file_bound","pointer_schema","project_assets_root","asset_namespace_budget","linked_asset","meta_bound","meta_guid_shape","candidate_guid_collision","candidate_path_collision","full_join_required","candidate_source_binding","candidate_variant_domain","candidate_shader_header","not_private_full_export","private_runner_only","full_export_preimage_drift","guid_collision","candidate_preexists","install_readback_mismatch","wrong_preimage","target_document_not_unique_exact","material_array_not_unique","single_slot_not_observed","multi_slot_renderer_rejected","full_scene_changed","full_scene_file_bound","full_scene_body_bound","full_scene_duplicate_anchor","full_scene_context","full_scene_context_census"}
        o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in allowed else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("IN_GAME_CANDIDATE_INSTALL "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="INSTALLED_PRIVATE_CASE0_CANDIDATE" else 2

class Controls(unittest.TestCase):
    def fixture(self):
        raw=b'Shader "Hidden/WM01/FifthFullDiagnostic" {\n}'
        plan=dict(status="OBSERVED_CASE0_FULL_PROJECT_JOIN",run_id="1-1",source_target_identity_exact=True,
                  full_export_renderer_graph_exact=True,material_numeric_keyword_slots_exact=True,
                  enabled_original_scenes=40,vertices=12,source_shader_sha="a"*64)
        packet=dict(run_id="1-1",source_rehash_gate_passed=True,source_shader_sha="a"*64,name="Hidden/WM01/FifthFullDiagnostic",sha256=sha(raw),
                    lanes=[dict(variants=[dict(diagnostic_addition=j<a) for j in range(n)])
                           for n,a in zip([96,156,32,96,48,120,16],[16,0,0,16,8,0,0])])
        return plan,packet,raw
    def test_candidate_bound(self):
        p,q,raw=self.fixture();validated_payload(p,q,raw,"1-1")
    def test_wrong_source(self):
        p,q,raw=self.fixture();q["source_shader_sha"]="b"*64
        with self.assertRaisesRegex(ValueError,"candidate_source_binding"):validated_payload(p,q,raw,"1-1")
    def test_source_only_not_admitted(self):
        p,q,raw=self.fixture();p["status"]="INCONCLUSIVE"
        with self.assertRaisesRegex(ValueError,"full_join_required"):validated_payload(p,q,raw,"1-1")
    def test_variant_loss(self):
        p,q,raw=self.fixture();q["lanes"][0]["variants"].pop()
        with self.assertRaisesRegex(ValueError,"candidate_variant_domain"):validated_payload(p,q,raw,"1-1")
    def test_namespace_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"Assets";root.mkdir()
            (root/"a.meta").write_text("guid: "+"a"*32+"\n")
            self.assertEqual(namespace(root,{"b"*32},{"Assets/proof".casefold()}),1)
            with self.assertRaisesRegex(ValueError,"candidate_guid_collision"):namespace(root,{"a"*32},set())
            (root/"Proof").mkdir()
            with self.assertRaisesRegex(ValueError,"candidate_path_collision"):namespace(root,{"b"*32},{"assets/proof"})
    def test_pointer(self):
        self.assertEqual(ptr([48,"0000000000000000f000000000000000","0"]),(48,"0000000000000000f000000000000000",0))
    def test_install_private_transaction(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        p,q,shader=self.fixture()
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{"RUNNER_TEMP":td}):
            d=Path(td);root=d/"ExportedProject";assets=root/"Assets";assets.mkdir(parents=True)
            sh=(48,"0000000000000000f000000000000000",0);mt=(2100000,"b"*32,2)
            original=b"%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_Shader: "+iso.pointer(*sh)+b"\n  m_SavedProperties: {}\n"
            scene=b"%YAML 1.1\n"+b"".join(("--- !u!23 &%d\nMeshRenderer:\n  m_Materials:\n  - " % i).encode()+iso.pointer(*mt)+b"\n  m_Enabled: 1\n" for i in (101,102))
            scene+=b"".join(("--- !u!1 &%d\nGameObject: {}\n"%i).encode() for i in range(201,221))
            scene+=b"--- !u!114 &300\nMonoBehaviour: {}\n"
            (assets/"original.mat").write_bytes(original);(assets/"scene.unity").write_bytes(scene)
            context,ids=scene_reader.context_manifest(scene_reader.SceneText(assets/"scene.unity"))
            p.update(context,target_hierarchy_depth=1)
            p.update(scene_path="Assets/scene.unity",scene_build_index=11,scene_sha=sha(scene),renderer_id=101,game_object_id=103,mesh_guid="e"*32,mesh_id=4300000,material_path="Assets/original.mat",material_sha=sha(original),material_pointer=list(mt),shader_pointer=list(sh))
            a=SimpleNamespace(project=root,join=d/"join.json",packet=d/"packet.json",shader=d/"candidate.shader",out=d/"safe.json",installed_plan=d/"installed.json",run_id="1-1")
            a.packet.write_text(json.dumps(q));a.shader.write_bytes(shader)
            a.join.write_text(json.dumps(dict(p,scene_explicit_renderer_count=1)))
            with self.assertRaisesRegex(ValueError,"full_scene_context_census"):run(a,{})
            self.assertFalse((assets/"RaftIndependentProof").exists())
            a.join.write_text(json.dumps(p))
            o={};run(a,o)
            self.assertEqual(o["status"],"INSTALLED_PRIVATE_CASE0_CANDIDATE")
            self.assertEqual((assets/"original.mat").read_bytes(),original)
            k=json.loads(a.installed_plan.read_text());self.assertEqual(k["scene_build_index"],11)
            self.assertEqual(k["scene_renderer_ids"],ids)
            self.assertEqual(k["scene_renderer_anchor_sha"],context["scene_renderer_anchor_sha"])
            self.assertEqual((assets/"scene.unity").read_bytes(),iso.patch_renderer_slot(scene,101,mt,k["clone_guid"]))
            self.assertTrue((root/k["clone_path"]).is_file())

if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]],verbosity=2)
    else:raise SystemExit(main())

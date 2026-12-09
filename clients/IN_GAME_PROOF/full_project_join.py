"""Same-run case0 rejoin into the complete 134-input game export.

Private locator is recovered with the proven bounded selection, never guessed
from scene name, vertex count or level number. This is a build admission
checkpoint, not an in-game visual proof. No writes to original game assets.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

def need(ok,code="private_evidence_inconsistent"):
    if not ok:raise ValueError(code)

def canonical(v):
    if isinstance(v,bytes):return {"bytes":v.hex()}
    if isinstance(v,(list,tuple)):return [canonical(x) for x in v]
    if isinstance(v,dict):
        need(all(isinstance(k,str) for k in v))
        return {k:canonical(x) for k,x in v.items()}
    return v

def geometry_digest(v):
    return sha256(json.dumps(canonical(v),sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def build_membership(raw,target,*,with_index=False):
    import yaml
    # Preserve the exact exported path; never infer a build index from levelN.
    markers=list(re.finditer(r"(?m)^--- !u!1045 &-?[0-9]+[ \t]*$",raw))
    need(len(markers)==1 and len(re.findall(r"(?m)^---[^\n]*$",raw))==1,"build_settings_document")
    q=yaml.safe_load(raw[markers[0].end():])
    need(type(q) is dict and set(q)=={"EditorBuildSettings"},"build_settings_shape")
    rows=q["EditorBuildSettings"]["m_Scenes"]
    need(type(rows) is list and len(rows)<=4096,"build_settings_rows")
    paths=[]
    for row in rows:
        need(type(row) is dict and row["enabled"] in (0,1) and type(row["path"]) is str,"build_settings_row")
        if row["enabled"]:paths.append(row["path"])
    need(len(paths)==len(set(x.casefold() for x in paths)),"duplicate_build_scene")
    need(len(paths)==40 and paths.count(target)==1,"target_not_unique_enabled_original_scene")
    return (len(paths),paths.index(target)) if with_index else len(paths)

def input_file(p,limit):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,"input_path_or_bound")
    return p

def run(a,o):
    import UnityPy,yaml
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts import gt_verify_original_mesh_export as geo
    from tools.white_mesh_batch import wm01_preserved_consumer_scene_scope as scope
    tx=scope.tx
    plan=json.loads(input_file(a.locator,65536).read_text())
    need(plan["schema"]==1 and plan["run_id"]==a.run_id and plan["source_owner_objects"]==253566 and plan["vertices"]==12 and plan["local_vector_count"]==24,"private_locator_history")
    owner=plan["owner"]
    def key(k):
        need(type(k) is list and len(k)==2 and type(k[0]) is str and Path(k[0]).name==k[0] and type(k[1]) is int and k[1]!=0,"source_key")
        return tuple(k)
    need(type(owner) is str and re.fullmatch(r"level[0-9]+",owner) is not None,"source_scene_owner")
    mk,mat,sh=(key(plan[k]) for k in ("mesh","material","shader"))
    restore=json.loads(input_file(a.restore,4*1024**2).read_text())
    need(restore["original_resources_verified"]==134 and restore["original_bytes_materialized_or_reused"]==7532909297 and restore["git_lfs_used"] is False and restore["original_payload_sha256_and_size_verified"] is True,"full_input_authentication")
    o["phase"]="same_source_identity"
    files={}
    def file(n):
        need(type(n) is str and Path(n).name==n and n not in (".",".."),"unsafe_owner")
        if n not in files:files[n]=UnityPy.load(str(input_file(a.source/n,1024**3))).file
        return files[n]
    def obj(k,typ):
        q=file(k[0]).objects[k[1]];need(q.type.name==typ,"source_object_type");return q
    def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
    need(len(file(owner).objects)==plan["source_owner_objects"],"source_scene_owner_count")
    rm=obj((owner,plan["renderer"]),"MeshRenderer").read_typetree(check_read=False)
    mf=obj((owner,plan["mesh_filter"]),"MeshFilter").read_typetree(check_read=False)
    go=(owner,plan["game_object"])
    need(resolve(owner,rm["m_GameObject"])==resolve(owner,mf["m_GameObject"])==go and
         resolve(owner,mf["m_Mesh"])==mk and [resolve(owner,p) for p in rm["m_Materials"]]==[mat],"source_renderer_binding")
    mt=obj(mat,"Material");st=obj(sh,"Shader")
    need(sha256(mt.get_raw_data()).hexdigest()==plan["material_sha"] and sha256(st.get_raw_data()).hexdigest()==plan["shader_sha"],"source_payload_identity")
    source_mat=mt.read_typetree(check_read=False)
    need(resolve(mat[0],source_mat["m_Shader"])==sh,"source_shader_binding")
    slots=normalize_texenvs(source_mat["m_SavedProperties"]["m_TexEnvs"])
    textures={resolve(mat[0],dict(m_FileID=f,m_PathID=p)) for (f,p),uv in slots.values() if p}
    need(len(slots)==9 and len(textures)==4 and None not in textures,"source_texture_identity")
    for k in textures:obj(k,"Texture2D")
    o.update(source_target_identity_exact=True,source_material_shader_raw_exact=True)
    o["phase"]="read_complete_export_traces"
    w=tx.load(a.w1);b=tx.load(a.b02);t=tx.load(a.renderer)
    from clients.IN_GAME_PROOF import selected_trace as narrow
    rk=(23,owner,plan["renderer"]);fk=(33,owner,plan["mesh_filter"]);gk=(43,*mk)
    o["phase"]="global_trace_observation"
    try:
        tx.traces.trace_indexes(w,b)
        o["global_trace_census_pass"]=True
    except (ValueError,KeyError,TypeError) as e:
        o.update(global_trace_census_pass=False,global_trace_failure_type=type(e).__name__)
        allowed={"trace_population","trace_row_shape","trace_source_shape","trace_pointer_shape","b02_exportable_28_drift","Malformed private source/export trace","Different exporter instances cannot be compared","Missing native Material21 same-instance lineage","W1 trace contains unexpected asset classes","Texture trace lacks real Texture2D28 lineage"}
        o["global_trace_failure_code"]=str(e) if str(e) in allowed else "unclassified"
    o["phase"]="selected_same_instance_trace"
    wr,br,tr,summary=narrow.join(w,b,t,{rk,fk,gk},{(21,*mat),(48,*sh)},{(28,*k) for k in textures})
    o.update(summary)
    o["phase"]="selected_renderer_trace"
    rt,stats=tx.prior.trace_targets(dict(t,objects=list(tr.values())),{rk,fk,gk})
    need(set(rt)=={rk,fk,gk},"unique_export_renderer_filter_mesh")
    rr,ff,mm=(rt[k] for k in (rk,fk,gk))
    need(rr[0]==ff[0],"renderer_filter_scene")
    o["phase"]="selected_material_shader_trace"
    selected_w=dict(w,objects=list(wr.values()))
    mats=tx.join.inspect_targets(selected_w,{(21,*mat),(48,*sh)})
    mp=mats[(21,*mat)][1];sp=mats[(48,*sh)][1]
    need(mats[(21,*mat)][0]["classification"]=="exportable_physical_candidate" and mp is not None and mp[0]==2100000,"material_export")
    need(sp is not None and mats[(48,*sh)][0]["classification"] in ("exportable_physical_candidate","engine_redirect"),"shader_export")
    o["phase"]="selected_texture_trace"
    tex=tx.join.physical_texture_trace(selected_w,{(28,*k) for k in textures})
    need(set(tex)=={(28,*k) for k in textures},"full_export_textures")
    o["phase"]="target_physical_file_index"
    ix=tx.resources.file_index(a.project,{rr[0],mm[0],mp[1]}|{v[1] for v in tex.values()})
    need({rr[0],mm[0],mp[1]}|{v[1] for v in tex.values()}<=set(ix),"physical_export_targets")
    path=ix[rr[0]][0]
    need(path.suffix==".unity" and path.resolve().is_relative_to(a.project.resolve()),"not_original_scene_file")
    o["phase"]="full_scene_document_read"
    from clients.IN_GAME_PROOF import full_scene_reader as full_reader
    o["full_scene_file_bytes"]=path.stat().st_size
    d=full_reader.read_docs(path,scope.hier.SceneDocs)
    o["full_scene_index_documents"]=len(d.rows)
    o["phase"]="target_renderer_document_edges"
    er=scope.scene.scene_edge_doc(d,rr[1],23);ef=scope.scene.scene_edge_doc(d,ff[1],33)
    ego=scope.graph.actual_key(er["m_GameObject"],rr[0])
    need(ego[0]==rr[0] and ego==scope.graph.actual_key(ef["m_GameObject"],ff[0]) and scope.graph.actual_key(ef["m_Mesh"],ff[0])==mm,"exported_scene_renderer_graph")
    need(len(er["m_Materials"])==1 and tx.join.compare_pointer(er["m_Materials"][0],rr[0],mp)=="exact_physical_reference","exported_target_material_slot")
    o["phase"]="target_ancestry"
    h=d.ancestry(ego[1],rr[1],ff[1])
    need(len(h["chain"])*3==plan["local_vector_count"] and all(x[0] for x in h["chain"]),"target_hierarchy_active")
    o["phase"]="target_geometry"
    need(geometry_digest(geo.export_geometry(ix[mm[0]][0],mm[1]))==plan["geometry_digest"],"full_export_geometry_mismatch")
    o.update(full_export_renderer_graph_exact=True,full_export_geometry_exact=True)
    o["phase"]="material_and_scene_build_membership"
    mpath=ix[mp[1]][0];raw=mpath.read_bytes()
    fid,typed=tx.selective.material_body(raw)
    need(fid==mp[0] and mpath.suffix==".mat","material_document")
    doc=yaml.load(tx.resources.document(mpath,fid,21),Loader=tx.fanout.UniqueLoader)["Material"]
    want_shader="exact_engine_reference" if mats[(48,*sh)][0]["classification"]=="engine_redirect" else "exact_physical_reference"
    need(tx.join.compare_pointer(doc["m_Shader"],mp[1],sp)==want_shader,"material_export_shader_pointer")
    src=dict(tree=source_mat,externals=[x.path for x in file(mat[0]).externals],slots=slots)
    good,metrics=tx.prior.material_gate(src,doc,typed,mat[0],mp[1],tex,ix)
    need(good,"full_export_material_values_or_textures")
    o["phase"]="original_build_scene_membership"
    rel=path.relative_to(a.project).as_posix()
    enabled,scene_index=build_membership(input_file(a.project/"ProjectSettings/EditorBuildSettings.asset",4*1024**2).read_text(encoding="utf-8-sig"),rel,with_index=True)
    c=Counter(r[0] for r in d.rows.values())
    context,explicit_ids=full_reader.context_manifest(d.text)
    need(rr[1] in explicit_ids,"full_scene_context")
    context["target_hierarchy_depth"]=len(h["chain"])
    if a.private_joined_plan is not None:
        import os
        target=a.private_joined_plan.absolute();temp=Path(os.environ["RUNNER_TEMP"]).resolve()
        need(target.parent.resolve().is_relative_to(temp) and not target.exists() and not target.is_symlink(),"unsafe_joined_plan")
        private=dict(status="OBSERVED_CASE0_FULL_PROJECT_JOIN",run_id=a.run_id,source_target_identity_exact=True,full_export_renderer_graph_exact=True,
            material_numeric_keyword_slots_exact=True,enabled_original_scenes=enabled,vertices=12,source_shader_sha=plan["shader_sha"],
            scene_path=rel,scene_build_index=scene_index,scene_sha=d.text.sha256,renderer_id=rr[1],game_object_id=ego[1],
            mesh_guid=mm[0],mesh_id=mm[1],material_path=mpath.relative_to(a.project).as_posix(),material_sha=sha256(raw).hexdigest(),
            material_pointer=list(mp),shader_pointer=list(sp),**context)
        with target.open("x",encoding="utf8") as f:json.dump(private,f,sort_keys=True)
        target.chmod(0o600)
    o.update(status="OBSERVED_CASE0_FULL_PROJECT_JOIN",phase="complete",
             original_inputs_verified=134,export_instance_exact=True,enabled_original_scenes=enabled,
             target_in_enabled_build_scenes=True,full_scene_documents=len(d.rows),
             full_scene_renderers=c[23],full_scene_cameras=c[20],full_scene_lights=c[108],
             full_scene_script_headers=c[114],full_scene_explicit_renderer_count=context["scene_explicit_renderer_count"],source_shader_export_class=mats[(48,*sh)][0]["classification"],
             material_numeric_keyword_slots_exact=True,texture_edges_exact=9,
             actual_scene_loaded=False,game_runtime=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("locator","restore","source","project","w1","b02","renderer","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);p.add_argument("--private-joined-plan",type=Path);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="input",run_id=a.run_id,APK=False,XAPK=False,production_modified=False,original_payload_exported=False,game_runtime=False)
    try:run(a,o)
    except Exception as e:
        # Static authored reason strings only. Never expose exception details,
        # private source identity, paths, or original bytes.
        allowed={"trace_header","mixed_export_instances","empty_requested_keys","requested_trace_missing_or_ambiguous","target_trace_row_shape","target_trace_nonexportable","selected_w1_b02_mismatch","target_renderer_not_physical","target_renderer_alias","target_texture_alias","trace_pointer_shape","trace_source_shape","unique_export_renderer_filter_mesh","renderer_filter_scene","material_export","shader_export","full_export_textures","physical_export_targets","not_original_scene_file","exported_scene_renderer_graph","exported_target_material_slot","target_hierarchy_active","full_export_geometry_mismatch","material_document","material_export_shader_pointer","full_export_material_values_or_textures","build_settings_document","build_settings_shape","build_settings_rows","build_settings_row","duplicate_build_scene","target_not_unique_enabled_original_scene","full_scene_context","unsafe_or_excessive_export","invalid_or_duplicate_export_meta","input_path_or_bound","private_locator_history","source_scene_owner","source_renderer_binding","source_payload_identity","source_shader_binding","source_texture_identity","full_input_authentication"}
        allowed.update({"full_scene_path","full_scene_file_bound","full_scene_line_bound","full_scene_yaml_preamble","full_scene_header_shape","full_scene_anchor_shape","full_scene_duplicate_anchor","full_scene_document_budget","full_scene_changed","full_scene_no_documents","full_scene_body_bound","scene_hierarchy_contract","unsafe_joined_plan"})
        o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in allowed else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("IN_GAME_FULL_PROJECT_JOIN "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_geometry_canonical(self):
        self.assertEqual(geometry_digest({"a":(b"x",1)}),geometry_digest({"a":[b"x",1]}))
        self.assertNotEqual(geometry_digest({"a":(b"x",1)}),geometry_digest({"a":(b"y",1)}))
    def table(self,paths):
        return "%YAML 1.1\n--- !u!1045 &1\nEditorBuildSettings:\n  m_Scenes:\n"+"".join("  - enabled: 1\n    path: "+v+"\n" for v in paths)
    def test_enabled_membership(self):
        paths=["Assets/Test"+str(i)+".unity" for i in range(40)]
        self.assertEqual(build_membership(self.table(paths),paths[29]),40)
        self.assertEqual(build_membership(self.table(paths),paths[29],with_index=True),(40,29))
        with self.assertRaisesRegex(ValueError,"target_not_unique"):build_membership(self.table(paths),"Assets/Other.unity")
    def test_reject_duplicate(self):
        paths=["Assets/Test"+str(i)+".unity" for i in range(40)]
        paths[-1]=paths[0].lower()
        with self.assertRaisesRegex(ValueError,"duplicate_build_scene"):build_membership(self.table(paths),paths[0])

if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]],verbosity=2)
    else:raise SystemExit(main())

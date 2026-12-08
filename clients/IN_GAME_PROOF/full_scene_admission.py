"""Observe a full original export scene context for the already-proven WM case0.

Reuses the authenticated bounded same-export acquisition and identity checks.
No reduced-scene build, no Unity runtime, no material/scene edits or asset upload.
The original scene and identities remain private. Header counts do NOT prove
full dependency closure or runtime scene admission.
"""
import argparse
import json
import re
import unittest
from collections import Counter
from pathlib import Path

def need(ok, code="inconsistent_private_evidence"):
    if not ok:
        raise ValueError(code)

def full_context(rows, renderer, mesh_filter, game_object, reduced_count, source_count, is_level):
    """Rows are exact headers from the pinned full exported Unity scene."""
    need(type(source_count) is int and source_count > 0)
    need(type(reduced_count) is int and 0 < reduced_count < len(rows), "not_full_export_scene")
    for ident, cls in ((renderer,23),(mesh_filter,33),(game_object,1)):
        need(ident in rows and rows[ident][0] == cls and rows[ident][1] is False,
             "target_header_not_exact")
    need(len({renderer,mesh_filter,game_object}) == 3)
    c=Counter(r[0] for r in rows.values())
    return dict(full_export_document_count=len(rows),source_owner_object_count=source_count,
                reduced_document_count=reduced_count,source_owner_level_name_shape=is_level,
                export_mesh_renderer_headers=c[23],export_mesh_filter_headers=c[33],
                export_game_object_headers=c[1],export_camera_headers=c[20],
                export_light_headers=c[108],export_render_settings_headers=c[104],
                export_mono_behaviour_headers=c[114],
                exact_full_export_target_headers=3,
                full_export_has_other_renderers=c[23]>1,
                full_export_has_gameplay_headers=c[114]>0)

class Controls(unittest.TestCase):
    def fixture(self):
        return {1:[23,False],2:[33,False],3:[1,False],4:[20,False],
                5:[108,False],6:[104,False],7:[114,False],8:[23,False]}
    def test_full_header_counts(self):
        r=full_context(self.fixture(),1,2,3,3,10,True)
        self.assertEqual(r["export_camera_headers"],1)
        self.assertEqual(r["export_mesh_renderer_headers"],2)
        self.assertTrue(r["full_export_has_other_renderers"])
    def test_reduced_rejected(self):
        with self.assertRaisesRegex(ValueError,"not_full_export_scene"):
            full_context(self.fixture(),1,2,3,8,10,True)
    def test_wrong_class_rejected(self):
        with self.assertRaisesRegex(ValueError,"target_header_not_exact"):
            full_context(self.fixture(),2,1,3,3,10,True)
    def test_stripped_rejected(self):
        r=self.fixture();r[1][1]=True
        with self.assertRaisesRegex(ValueError,"target_header_not_exact"):
            full_context(r,1,2,3,3,10,True)
    def test_missing_camera_not_promoted(self):
        r=self.fixture();del r[4]
        self.assertEqual(full_context(r,1,2,3,3,10,True)["export_camera_headers"],0)

def run(a,out):
    from types import SimpleNamespace
    from tools.white_mesh_batch import wm01_preserved_consumer_scene_scope as scope
    from tools.white_mesh_batch import wm01_preserved_consumer_scene_import as baseline
    from tools.white_mesh_batch import wm01_preserved_consumer_hierarchy_gap as gap
    tx=scope.tx
    baseline.history()
    p=tx.load(Path("clients/WHITE_MESH/actual-48088059007.json"))
    need(p["run_id"]==48088059007 and p["head_sha"]=="6cf66af277c71b6f3c42e5dc730de67790f73514" and
         p["observation"]["case_index"]==0 and p["observation"]["game_runtime"] is False and
         p["observation"]["full_observed_program_aba_verified"] is True)
    old=tx.identity_plan
    rows=[]
    private_headers={}
    locator={}
    active_source=None
    candidate_observation={}
    full=None
    need(not a.capture_candidate_materials or a.private_plan is not None,"private_locator_required")
    if a.private_candidate_dir is not None:
        import os
        from tools.white_mesh_batch import wm01_preserved_consumer_full_unity as full
        candidate_dir=a.private_candidate_dir.absolute();temp=Path(os.environ["RUNNER_TEMP"]).resolve()
        need(a.private_plan is not None and candidate_dir.parent.resolve().is_relative_to(temp) and not candidate_dir.exists() and not candidate_dir.is_symlink(),"unsafe_candidate_destination")
        full.history()
    def hierarchy(G,go,d,export_go,owner,guid,t,orig,h,c):
        k=(guid,export_go)
        need(k not in private_headers)
        private_headers[k]=(d,len(G.table),bool(re.fullmatch(r"level[0-9]+",Path(owner).name,re.I)),G,go,owner)
    def packet(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr,key,project):
        need(len(rows)<3 and baseline.zero_only(gap.classify(orig,h,c)))
        need(all(q.get(k) is True for k in ("source_graph_exact","source_renderer_enabled",
             "export_renderer_enabled","single_material_slot","ordered_material_edges_exact",
             "mesh_geometry_exact","reduced_scene_closed","export_renderer_filter_mesh_edges_exact")))
        need(len(matptr)==1 and key in matptr and q["mesh_geometry_fields"]==q["mesh_geometry_matched"]==10)
        d,count,is_level,G,source_go,owner=private_headers[(ego[0],ego[1])]
        path=ix[rr[0]][0]
        need(path.suffix==".unity" and path.resolve().is_relative_to(project.resolve()))
        reader,_=tx.join.safe_scene_reader(path)
        # Independently parse the exact full scene again; never write it out.
        fresh=scope.hier.SceneDocs(reader(path,tx.join.LIMIT))
        need(fresh.rows==d.rows and fresh.text==d.text,"full_scene_recheck")
        ctx=full_context(fresh.rows,rr[1],ff[1],ego[1],q["reduced_document_count"],count,is_level)
        ctx.update(case_index=len(rows),source_mesh_vertices=q["source_vertices"],
                   local_vector_count=c["local_trs_vectors_expected"],
                   signed_zero_only_vectors=c["local_trs_vectors_expected"]-c["local_trs_vectors_exact"],
                   same_export_target_material_exact=True,source_mesh_geometry_fields_exact=10,
                   full_scene_rechecked=True,full_scene_modified=False)
        if len(rows)==0 and a.private_plan is not None:
            from hashlib import sha256
            from scripts import gt_verify_original_mesh_export as geo
            from clients.IN_GAME_PROOF.full_project_join import geometry_digest
            ids=G.ids(source_go)
            renderers=[i for i in ids if scope.kind(G.table[i])==("MeshRenderer",23)]
            filters=[i for i in ids if scope.kind(G.table[i])==("MeshFilter",33)]
            need(len(renderers)==len(filters)==1,"ambiguous_source_target")
            src=active_source;need(src is not None)
            mesh=src.resolve(owner,G.body(filters[0])["m_Mesh"])
            m=src.obj(key,"Material");shader=src.resolve(key[0],m.read_typetree(check_read=False)["m_Shader"])
            need(mesh is not None and shader is not None)
            sh=src.obj(shader,"Shader")
            locator.update(schema=1,run_id=a.run_id,owner=owner,renderer=renderers[0],mesh_filter=filters[0],game_object=source_go,
                 mesh=list(mesh),material=list(key),shader=list(shader),material_sha=sha256(m.get_raw_data()).hexdigest(),
                 shader_sha=sha256(sh.get_raw_data()).hexdigest(),geometry_digest=geometry_digest(geo.export_geometry(ix[mm[0]][0],mm[1])),
                 source_owner_objects=count,local_vector_count=c["local_trs_vectors_expected"],vertices=q["source_vertices"])
        rows.append(ctx)
    def hook(cfg,src,chosen):
        nonlocal active_source
        active_source=src
        base=old(cfg,src,chosen)
        out["phase"]="full_export_target_context"
        if a.capture_candidate_materials:
            from hashlib import sha256
            captured=[];old_material=scope.bridge.source_material
            def observe_material(source,mk,tk,typed,tp):
                shader,keywords,uv=old_material(source,mk,tk,typed,tp)
                need(tuple(sorted(scope.bridge.graph.keywords(typed)))==keywords,"candidate_material_keyword_drift")
                captured.append(dict(key=list(mk),shader=list(shader),keywords=list(keywords),sha256=sha256(source.obj(mk,"Material").get_raw_data()).hexdigest()))
                return shader,keywords,uv
            try:
                scope.bridge.source_material=observe_material
                res=scope.observe(src,chosen,hierarchy_hook=hierarchy,packet_hook=packet)
            finally:scope.bridge.source_material=old_material
            need(len(captured)==5 and len({tuple(x["key"]) for x in captured})==5 and captured[4]["key"]==locator["material"] and all(x["shader"]==locator["shader"] for x in captured),"candidate_material_identity")
            locator["candidate_materials"]=captured
        else:res=scope.observe(src,chosen,hierarchy_hook=hierarchy,packet_hook=packet)
        need(res["inventory_unchanged"] and res["mesh_geometry_exact"]==3 and res["ordered_material_graphs_exact"]==3)
        need(res["fifth_material"]["material_saved_values_and_texture_edges_exact"] and res["fifth_material"]["texture_top_exact"]==4)
        need(len(rows)==3 and sorted(x["source_mesh_vertices"] for x in rows)==[12,160,280])
        need([x["local_vector_count"] for x in rows]==[24,24,21] and
             [x["signed_zero_only_vectors"] for x in rows]==[3,3,5],"historical_order_signature")
        if full is not None:
            # Reuse the same authenticated bounded export. Do not re-fetch
            # source or replay reduced-scene builds/raster evidence.
            from hashlib import sha256
            old_measure=full.routes.route_measure;old_p=full.P
            def measure(source,material_rows,**kwargs):
                need(len(material_rows)==5 and all(list(z[1])==locator["shader"] for z in material_rows) and list(material_rows[4][0])==locator["material"],"candidate_source_identity")
                key=tuple(locator["shader"])
                need(sha256(source.obj(key,"Shader").get_raw_data()).hexdigest()==locator["shader_sha"],"candidate_source_sha")
                need("program_hook" not in kwargs,"unexpected_candidate_hook")
                def capture(*args):full.prepare(*args,candidate_observation)
                return old_measure(source,material_rows,program_hook=capture,**kwargs)
            out["phase"]="same_export_candidate_recovery"
            try:
                full.P=candidate_dir;full.routes.route_measure=measure
                q=full.gap.observe(src,chosen)
                need(q["renderer"]["matching_mesh_renderer_export_exact"]==3 and q["inventory_unchanged"] and candidate_observation.get("full_candidate_keys")==564,"candidate_recovery_gate")
            finally:full.P=old_p;full.routes.route_measure=old_measure
        return base
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and len(rows)==3)
    finally:
        tx.identity_plan=old
    if a.private_plan is not None:
        import os
        root=Path(os.environ["RUNNER_TEMP"]).resolve();dst=a.private_plan.absolute()
        need(dst.parent.resolve().is_relative_to(root) and not dst.exists() and not dst.is_symlink() and locator.get("vertices")==rows[0]["source_mesh_vertices"],"unsafe_private_locator")
        with dst.open("x",encoding="utf8") as f:json.dump(locator,f,sort_keys=True)
        dst.chmod(0o600)
    if full is not None:
        from hashlib import sha256
        packet=candidate_dir/"input.json";payload=json.loads(packet.read_text());shader=(candidate_dir/"candidate.shader").read_bytes()
        need(payload["name"]=="Hidden/WM01/FifthFullDiagnostic" and sha256(shader).hexdigest()==payload["sha256"] and candidate_observation.get("full_candidate_keys")==564,"candidate_recovery_integrity")
        payload.update(run_id=a.run_id,source_shader_sha=locator["shader_sha"],source_rehash_gate_passed=True)
        packet.write_text(json.dumps(payload,sort_keys=True)+"\n");packet.chmod(0o600)
        out.update(candidate_source_identity_exact=True,private_candidate_keys=564,private_candidate_recovered=True,candidate_android_compiled=False)
    out.update(status="OBSERVED_FULL_EXPORT_CASE0_CONTEXT_ONLY",phase="complete",
               source_rehash_gate_passed=True,matched_context_rows=3,
               historical_order_signature_replayed=True,case0=rows[0],
               actual_full_scene_loaded=False,full_scene_dependency_closure_verified=False,
               full_scene_runtime_admitted=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True)
    p.add_argument("--private-plan",type=Path);p.add_argument("--private-candidate-dir",type=Path);p.add_argument("--capture-candidate-materials",action="store_true");a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,
             production_modified=False,original_payload_exported=False,APK=False,XAPK=False)
    try:run(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("IN_GAME_FULL_SCENE_CONTEXT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2

if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]],verbosity=2)
    else:raise SystemExit(main())

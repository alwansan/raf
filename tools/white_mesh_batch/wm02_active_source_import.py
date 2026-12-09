"""WM02 source-bound active scene subset, then guarded actual Unity Android import.
One representative with exact source/export geometry, active ancestry and top
texture semantics. Original asset bytes and identifiers remain runner-private.
No shader replacement, player, original engine route, pixels or game proof.
"""
import argparse,gc,json,math,shutil,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm02_augmented_candidate_resource_geometry as joint
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_scene_export_hierarchy as hier
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from scripts import gt_verify_original_mesh_export as geo
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS

geom=joint.geom;base=joint.base;need=joint.need;load=joint.load;sha=stage.sha
PRIVATE=Path("wm02-unity-private");PROJECT=Path("wm02-unity-project")
STAGED="PREPARED_WM02_ACTIVE_SOURCE_SCENE_PACKET"
OBSERVED="OBSERVED_WM02_ACTIVE_SOURCE_SCENE_UNITY_IMPORT"
MAX_YAML=512*1024**2;MAX_PIXELS=32*1024**2;MAX_FILES=256*1024**2

def history():
    joint.history()
    p=load(Path("clients/WHITE_MESH/actual-48315222274.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48315222274,148342698757,"e95d638fdff417fa1df5d94c5e853e0f6d7d2bc7","success",16,11))
    need(p["cleanup_success"] and q["status"]==joint.STATUS and q["source_rehash_gate_passed"] and q["wm02_same_export_candidate_resource_geometry_exact"] and q["wm02_full_texture_closure_verified"])
    need(q["wm02_both_export_inventories_unchanged"] and q["wm02_same_export_candidate_texture_count"]==21 and q["wm02_same_export_joint_distinct_pairs"]==14)
    need(joint.strict_candidate_gate(q["wm02_augmented_candidate_geometry_gate"]))
    a=q["wm02_candidate_source_activity"]
    need(tuple(a[k] for k in ("active","inactive","unproved","active_distinct_pairs","active_distinct_materials","active_distinct_meshes"))==(56,124,0,12,7,12))
    return q

def signed_zero_history():
    from tools.white_mesh_batch import wm02_active_hierarchy_drift_census as census
    census.history()
    p=load(Path("clients/WHITE_MESH/actual-48320861446.json"));q=p["observation"];h=q["wm02_active_hierarchy_drift_census"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48320861446,148362672706,"1eb21458cf9cc08912a7af31cc509db18b17cab5","success",16,9))
    need(p["cleanup_success"] and q["status"]==census.STATUS and q["source_rehash_gate_passed"] and q["wm02_active_hierarchy_drift_measurement_complete"])
    need(q["wm02_additional_texture_providers_acquired"]==0 and h["results"]=={"signed_zero_only_exact_matrices":56} and h["reduction_results"]=={"closed":56})
    need((h["eligible_reduced_renderers"],h["eligible_reduced_pairs"],h["eligible_reduced_materials"],h["eligible_reduced_meshes"])==(56,12,7,12))
    need(h["matrix_results"]["all_local_numeric_exact"]==h["matrix_results"]["world_numeric_exact"]==56)
    need(h["local_vector_classes"]=={"position":{"bit_exact":555,"signed_zero_only":9},"rotation":{"bit_exact":383,"signed_zero_only":181},"scale":{"bit_exact":564}})
    need(not h["nonzero_difference_admitted"] and not h["actual_unity_import"])
    return h

def active_source_chains(source,ready):
    result={};groups=defaultdict(list);count=Counter()
    for rk in ready:groups[rk[1]].append(rk)
    for owner,keys in sorted(groups.items()):
        f=source.file(owner);g=base.Graph(list(f.objects.values()))
        for rk in sorted(keys):
            try:
                r=g.body(rk[2]);go=base.local(r["m_GameObject"],g.table,{("GameObject",1)})
                fid=ready[rk][1][2];need(base.flag(r["m_Enabled"])[0] is True and rk[2] in g.ids(go) and fid in g.ids(go))
                need(base.local(g.body(fid)["m_GameObject"],g.table,{("GameObject",1)})==go)
                chain=g.chain(g.transform_for(go),go);need(bool(chain) and all(a is not None for a,_,_ in chain))
                if not all(a for a,_,_ in chain):count["inactive"]+=1;continue
                count["active"]+=1
                try:
                    layer=g.body(go)["m_Layer"];need(type(layer) is int and 0<=layer<=31)
                    c=[hier.local_trs(d) for _,_,d in chain]
                    hier.draw.world([(True,"",v) for v in c])
                    result[rk]=dict(layer=layer,chain=c)
                except Exception:count["active_trs_unproved"]+=1
            except Exception:count["unproved"]+=1
        source.cache.pop(owner,None);del f,g;gc.collect()
    return result,count

def export_ancestry(project,t,ready,exact,chains):
    from tools.white_mesh_batch import wm02_active_hierarchy_drift_census as census
    keys=set(chains)|{ready[k][1] for k in chains}|{(43,*ready[k][0]) for k in chains}
    traced=geom.unique_traces(t,keys);need(set(traced)==keys)
    ix=tx.resources.file_index(project,{v[0] for v in traced.values()})
    groups=defaultdict(list)
    for rk in chains:groups[traced[rk][0]].append(rk)
    counts=Counter();vectors=defaultdict(Counter);matrices=Counter();selected={};total=0
    for owner,ks in sorted(groups.items()):
        try:
            path=ix[owner][0];need(path.suffix.lower() in (".unity",".prefab",".asset"))
            raw=geom.bounded_read(path,MAX_YAML-total);total+=len(raw);d=hier.SceneDocs(raw)
        except Exception:counts["scene_unproved"]+=len(ks);continue
        for rk in sorted(ks):
            try:
                rr=traced[rk];ff=traced[ready[rk][1]];mm=traced[(43,*ready[rk][0])]
                need(rr[0]==ff[0]==owner)
                cls,strip,lo,hi=d.rows[rr[1]];need(cls==23 and not strip and hi-lo<=4*1024**2)
                r=strict_mapping(d.text[lo:hi]);need(set(r)=={"MeshRenderer"})
                go=hier.local_id(r["MeshRenderer"]["m_GameObject"])
                ancestry=d.ancestry(go,rr[1],ff[1]);label,q=census.classify(chains[rk],ancestry)
                if q is not None:
                    for field,classes in q["vector_classes"].items():vectors[field].update(classes)
                    matrices["all_local_numeric_exact"]+=all(x["local_matrix_max_absolute_error"]==0 for x in q["levels"])
                    world=q["world_matrix"]
                    matrices["world_numeric_exact"]+=world is not None and world["exact_components"]==16 and world["max_absolute_error"]==0
                if label not in ("bit_exact","signed_zero_only_exact_matrices"):
                    counts[label]+=1;continue
                # Reduction is an additional gate, not assumed from hierarchy.
                try:
                    subset,observed,external,cut=stage.reduce_scene(raw,go,rr[1],ff[1],expected_depth=len(chains[rk]["chain"]),documents=d)
                    need(observed==ancestry and census.external_exact(external,exact[ready[rk][2]],mm))
                    need(cut["scene_documents"]==2*len(chains[rk]["chain"])+2 and cut["renderer_filter_yaml_exact"])
                except Exception:counts["reduction_unproved"]+=1;continue
                selected[rk]=(rr,ff,mm,go,subset,external,cut);counts[label]+=1
            except Exception:counts["hierarchy_unproved"]+=1
        del raw,d;gc.collect()
    need(sum(counts.values())==len(chains) and total<=MAX_YAML)
    return selected,counts,ix,total,{k:dict(v) for k,v in sorted(vectors.items())},dict(matrices)

def rank_materials(selected,ready,refs,weights,source):
    groups=defaultdict(list)
    for rk in selected:groups[ready[rk][2]].append(rk)
    ranked=[];over=0
    for mat,keys in groups.items():
        try:
            n=0
            for k in refs[mat]:
                tr=source.obj(k,"Texture2D").read_typetree(check_read=False)
                w,h=tr["m_Width"],tr["m_Height"];need(type(w) is int and type(h) is int and w>0 and h>0)
                n+=w*h
            if not 0<n<=MAX_PIXELS:over+=1;continue
            ranked.append((mat,sorted(keys),n))
        except Exception:over+=1
    return sorted(ranked,key=lambda x:(-len(x[1]),-weights[x[0]],x[2],x[0])),over

def seal_packet(source,new_source,project,w,t,ready,exact,refs,weights,o,run,*,cohort_hook=None):
    previous=history();prior_hierarchy=signed_zero_history()
    need(o["wm02_same_export_candidate_resource_geometry_exact"] and o["wm02_candidate_source_activity"]==previous["wm02_candidate_source_activity"])
    o["phase"]="wm02_active_source_and_export_transform_join"
    chains,c=active_source_chains(source,ready)
    need((c["active"],c["inactive"],c["unproved"])==(56,124,0) and len(chains)+c["active_trs_unproved"]==56)
    selected,counts,ix,used,vectors,matrices=export_ancestry(project,t,ready,exact,chains)
    o["wm02_active_ancestry_census"]=dict(source_active=56,source_trs_unproved=c["active_trs_unproved"],results=dict(counts),yaml_bytes_read=used,
        exact_reduced_pairs=len({(ready[k][0],ready[k][2]) for k in selected}),local_vector_classes=vectors,
        matrix_results=matrices,independent_ancestor_source_id_trace=False,nonzero_difference_admitted=False)
    need(dict(counts)==prior_hierarchy["results"] and len(selected)==56 and vectors==prior_hierarchy["local_vector_classes"])
    need(matrices=={"all_local_numeric_exact":56,"world_numeric_exact":56})
    need(o["wm02_active_ancestry_census"]["exact_reduced_pairs"]==12)
    o["wm02_same_export_signed_zero_hierarchy_exact_matrices"]=True
    ranked,over=rank_materials(selected,ready,refs,weights,new_source)
    o["phase"]="wm02_active_candidate_top_texture_semantics"
    tested={};pixel_counts=Counter();budget=0;chosen=None
    texture_keys=set().union(*(refs[m] for m,_,_ in ranked)) if ranked else set()
    all_trace=tx.join.physical_texture_trace(w,{(28,*k) for k in texture_keys})
    # Same-run parent has already proved the exact W1/B02 join for every texture.
    texture_ix=tx.resources.file_index(project,{v[1] for v in all_trace.values()})
    for mat,ks,n in ranked:
        # Worst-case accounting even for reused textures; never exceed budget.
        if budget+n>MAX_PIXELS:continue
        budget+=n
        for k in sorted(refs[mat]):
            if k in tested:continue
            label="UNPROVEN"
            try:
                fid,g,kind=all_trace[(28,*k)]
                need(fid==2800000 and str(kind)=="3")
                path,meta=texture_ix[g];need(path.suffix.lower()==".png")
                q=tx.resources.texture_check(new_source,k,path,meta,fid,int(kind),semantic_observation=True)
                label=q["source_declared_export_semantics"]["status"]
                if label not in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH"):label="UNPROVEN_OR_MISMATCH"
            except Exception:pass
            tested[k]=label;pixel_counts[label]+=1
        if all(tested[k] in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") for k in refs[mat]):
            chosen=(mat,ks[0]);break
    o["wm02_active_pixel_selection"]=dict(material_candidates=len(ranked),material_budget_or_schema_rejected=over,
         top_coordinate_budget_charged=budget,textures_measured=len(tested),results=dict(pixel_counts),selected=chosen is not None)
    need(chosen is not None)
    seal_selected(source,project,w,exact,refs,chains,selected,ix,all_trace,texture_ix,chosen,o,run,private=PRIVATE,editor_project=PROJECT)
    if cohort_hook is not None:
        cohort_hook(source,new_source,project,w,t,ready,exact,refs,weights,o,run,chains,selected,ix,ranked,all_trace,texture_ix,tested,chosen)

def seal_selected(source,project,w,exact,refs,chains,selected,ix,all_trace,texture_ix,chosen,o,run,*,private,editor_project):
    """Seal one already authenticated active renderer; caller owns admission and pixel budget."""
    mat,rk=chosen;need(rk in selected and rk in chains and mat in exact and mat in refs)
    rr,ff,mm,go,subset,external,cut=selected[rk]
    fid,g,kind=exact[mat];need(fid==2100000 and str(kind) in ("2","3"))
    sk=source.resolve(mat[0],source.obj(mat,"Material").read_typetree(check_read=False)["m_Shader"])
    info,sp,_=tx.join.inspect_targets(w,{(48,*sk)})[(48,*sk)]
    need(info["classification"]=="exportable_physical_candidate" and sp[0]==4800000 and str(sp[2])=="3")
    mat_ix=tx.resources.file_index(project,{g,sp[1]})
    matpath=mat_ix[g][0];shaderpath=mat_ix[sp[1]][0]
    need(matpath.suffix.lower()==".mat" and shaderpath.suffix.lower()==".shader")
    need("//DummyShaderTextExporter" in shaderpath.read_text(encoding="utf-8-sig"))
    body=tx.candidate.typed_material(tx.resources.document(matpath,fid,21));slots=stage.slot_packet(body,g)
    orig=source.obj(mat,"Material").read_typetree(check_read=False)
    expected_slots=stage.normalize_texenvs(orig["m_SavedProperties"]["m_TexEnvs"])
    need(0<len(slots)<=80 and {s["name"] for s in slots}==set(expected_slots) and len({s["name"] for s in slots})==len(slots))
    ptr=body["m_Shader"];need((ptr["fileID"],ptr["guid"],str(ptr["type"]))==(sp[0],sp[1],str(sp[2])))
    tex_ptrs={all_trace[(28,*k)][:2] for k in refs[mat]}
    need({(s["file_id"],s["guid"]) for s in slots if s["file_id"]}==tex_ptrs)
    need({x[:2] for x in external}=={(g,fid),mm} and all(x[2] in (2,3) for x in external))
    o["phase"]="wm02_seal_private_source_scene_packet"
    need(not private.exists() and not editor_project.exists())
    private.mkdir(mode=0o700);payload=private/"payload";payload.mkdir(mode=0o700);files={}
    material=stage.copy_asset(project,payload,matpath,g,files)
    shader=stage.copy_asset(project,payload,shaderpath,sp[1],files)
    mesh=stage.copy_asset(project,payload,ix[mm[0]][0],mm[0],files)
    for k in sorted(refs[mat]):
        tf,tg,tt=all_trace[(28,*k)]
        stage.copy_asset(project,payload,texture_ix[tg][0],tg,files)
    scene="Assets/Wm02ActiveSourceSubset.unity";sg=sha(("wm02-active-scene:"+run+":"+rr[0]+":"+str(rr[1])).encode())[:32]
    need(sg not in RESERVED_META_GUIDS and not tx.resources.file_index(project,{sg}) and not (project/scene).exists())
    for rel,data in ((scene,subset),(scene+".meta",("fileFormatVersion: 2\nguid: "+sg+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())):
        p=payload/rel;need(not p.exists());p.write_bytes(data);files[rel]=sha(data)
    geometry=geo.export_geometry(payload/mesh,mm[1]);need(len(geometry["submesh_ranges"])==1)
    chain=chains[rk]["chain"];world=hier.draw.world([(True,"",v) for v in chain])
    need(all(math.isfinite(x) for x in world))
    packet=dict(schema=1,run_id=run,scene=scene,scene_guid=sg,layer=chains[rk]["layer"],depth=len(chain),
         retained_documents=cut["scene_documents"],world=world,material=material,material_guid=g,material_id=fid,
         shader=shader,shader_guid=sp[1],shader_id=sp[0],mesh=mesh,mesh_guid=mm[0],mesh_id=mm[1],
         vertex_count=geometry["vertex_count"],index_count=geometry["submesh_ranges"][0][1],slots=slots,
         files=[dict(path=k,sha256=v) for k,v in sorted(files.items())])
    need(sum((payload/f["path"]).stat().st_size for f in packet["files"])<=MAX_FILES)
    (private/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    editor=editor_project/"Assets/Editor";editor.mkdir(parents=True)
    shutil.copyfile(Path(__file__).with_name("Wm02ActiveSourceImport.cs"),editor/"Wm02ActiveSourceImport.cs")
    (editor_project/"Packages").mkdir();(editor_project/"Packages/manifest.json").write_text('{"dependencies":{"com.unity.modules.assetbundle":"1.0.0"}}\n')
    (editor_project/"ProjectSettings").mkdir();(editor_project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    o.update(wm02_active_scene_packet_staged=True,wm02_active_packet_files=len(files),wm02_active_packet_texture_count=len(refs[mat]),
             wm02_active_packet_depth=len(chain),wm02_active_packet_retained_documents=cut["scene_documents"],
             wm02_active_packet_input_sha256=sha((private/"input.json").read_bytes()),wm02_active_packet_original_shader_dummy=True,
             wm02_active_packet_original_full_scene=False,wm02_active_packet_candidate_shader_installed=False)

def verify(args):
    q=load(args.stage);history();signed_zero_history()
    need(q["wm02_same_export_signed_zero_hierarchy_exact_matrices"])
    need(q["status"]==STAGED and q["source_rehash_gate_passed"] and q["wm02_active_scene_packet_staged"])
    need((PRIVATE/"editor-output-private").read_text().strip()==args.run_id and (PRIVATE/"editor-exit-code").read_text().strip()=="0")
    p=load(PRIVATE/"input.json");r=load(PRIVATE/"build.json")
    need(p["run_id"]==r["run_id"]==args.run_id and r["unity_version"]=="2021.3.45f2")
    need(q["wm02_active_packet_input_sha256"]==r["input_sha256"]==sha((PRIVATE/"input.json").read_bytes()))
    need(all(sha((PRIVATE/"payload"/f["path"]).read_bytes())==f["sha256"] for f in p["files"]))
    need(r["editor_entered"] and r["vulkan_only"] and r["payload_files_exact"]==len(p["files"]))
    # An observed importer discrepancy is valid evidence, not successful admission.
    if r["built"]:
        need(r["phase"]=="complete" and (PRIVATE/"bundle"/"wm02-active").is_file())
        need(sha((PRIVATE/"bundle"/"wm02-active").read_bytes())==r["bundle_sha256"])
    fields=("scene_opened","renderer_filter_exact","mesh_identity_exact","material_identity_exact","shader_identity_exact",
            "geometry_counts_exact","hierarchy_depth_layer_exact","world_within_tolerance","saved_slots_exact",
            "saved_slot_count","saved_slot_matches","shader_pass_count","shader_supported","shader_errors","built","phase","failure_category")
    result={k:r.get(k) for k in fields}
    admitted=all(result[k] is True for k in ("scene_opened","renderer_filter_exact","mesh_identity_exact","material_identity_exact",
        "shader_identity_exact","geometry_counts_exact","hierarchy_depth_layer_exact","world_within_tolerance","saved_slots_exact","built"))
    need(not admitted or r["shader_errors"]==0)
    return dict(status=OBSERVED,run_id=args.run_id,wm02_active_unity_import=result,
         wm02_active_baseline_bundle_admitted=admitted,wm02_actual_android_guest_draw_verified=False,game_runtime=False,
         physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    def test_history(self):history();signed_zero_history()
    def test_variable_depth_reducer(self):
        a,raw=hier.Controls().fixture();subset,obs,external,cut=stage.reduce_scene(raw,1,3,4,expected_depth=2)
        self.assertEqual(cut["scene_documents"],6);self.assertEqual(len(obs["chain"]),2);self.assertFalse(external)
        with self.assertRaises(ValueError):stage.reduce_scene(raw,1,3,4)
    def test_nonexact_world_rejected(self):
        s,raw=hier.Controls().fixture();d=hier.SceneDocs(raw)
        self.assertTrue(hier.compare(s,d.ancestry(1,3,4))["exported_world_transform_verified"])
        s["chain"][0]["m_LocalPosition"]["x"]+=1
        self.assertFalse(hier.compare(s,d.ancestry(1,3,4))["exported_world_transform_verified"])

if __name__=="__main__":
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="verify":
        p=argparse.ArgumentParser();p.add_argument("mode");p.add_argument("--stage",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
        try:r=verify(a)
        except Exception as e:r=dict(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure",run_id=a.run_id)
        a.out.write_text(json.dumps(r,sort_keys=True)+"\n");print("WM02_ACTIVE_SOURCE_IMPORT_VERIFY "+json.dumps(r,sort_keys=True));raise SystemExit(0 if r["status"]==OBSERVED else 2)
    history();signed_zero_history()
    run=sys.argv[sys.argv.index("--run-id")+1]
    raise SystemExit(joint.resources.main(integrated_hook=lambda *xs:joint.observe(*xs,packet_hook=lambda *ys:seal_packet(*ys,run)),status=STAGED,marker="WM02_ACTIVE_SOURCE_IMPORT_STAGE"))

"""One new high-use restored source material: exact private packet and Vulkan A/B/A.
Use only the provider(s) required by historically admitted sample1, not a
repeat of all four materials. Preserve exact source graph and shader identity.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_high_use_restored_scene_readiness as high
from tools.white_mesh_batch import wm01_two_material_breadth as breadth
from tools.white_mesh_batch import wm01_new_material_shader_raster as raster
from scripts import gt_verify_original_mesh_export as geo
single=high.single;tx=high.tx;audit=high.audit;pre=high.pre;need=high.need;load=high.load
ready=high.ready;scope=ready.scope;aba=breadth.aba;full=breadth.full;baseline=breadth.baseline;sha=breadth.sha
ROOT=breadth.ROOT/"sample1"
SAMPLE=1
STATUS="OBSERVED_WM01_HIGH_USE_RESTORED_ANDROID_RASTER"

def history():
    high.history();breadth.history()
    p=load(Path("clients/WHITE_MESH/actual-48202610021.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48202610021,147958480963,"406cef93fc0bc79ba9280a4f650e4bea872cc888","success",81,16))
    need(q["status"]==high.STATUS and q["source_rehash_gate_passed"] and q["contrast_both_export_inventories_unchanged"])
    need((q["contrast_material_physical_closure"],q["contrast_pixel_exact_materials"],q["contrast_pixel_newly_restored_targets"],q["high_use_sample1_source_slots"],q["high_use_sample1_ready_candidates"],q["high_use_packet_ready_candidates"])==(4,4,14,5695,3,5))
    need(q["high_use_scene_packet_materialized"] is q["high_use_scene_runtime_verified"] is q["game_runtime"] is False)

def choose(choices,first,first_rows,first_targets,refs,slots,states,physical,records):
    need(len(choices)==4 and sum(slots[k] for _,k in choices)==12263)
    g,mk=choices[SAMPLE];need(g==0 and slots[mk]==5695)
    groups,_,_,_=high.combined.choose(first,first_rows,first_targets,refs,slots,states,physical,records)
    batches,targets=high.provider_subset({mk},refs,states,physical,groups,records)
    return batches,{mk},targets

def packet(cfg,source,project,w,key,mk,material,expected_keywords,selected,*,sample_index=1):
    q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr=selected
    need(type(sample_index) is int and sample_index in (1,4))
    i=sample_index;root=breadth.ROOT/f"sample{i}";snap=tx.transfer.inventory(project);idx=tx.transfer.meta_index(project,*snap);occupied=set(idx);fresh=set()
    need(not root.exists() and not aba.ROOT.exists() and not aba.P.exists())
    need(len(matptr)==1 and mk in matptr and baseline.zero_only(ready.hierarchy.classify(orig,h,c)) and ready.packet_ready(q,"signed_zero_only"))
    root.parent.mkdir(mode=0o700)
    fid,g,k=matptr[mk];need(fid==2100000 and g in ix)
    root.mkdir(mode=0o700);payload=root/"payload";payload.mkdir(mode=0o700)
    files={};textures={}
    path=ix[g][0];rel=scope.scene.stage.copy_asset(project,payload,path,g,files)
    raw_mat=path.read_bytes();n,typed=tx.selective.material_body(raw_mat);need(n==fid)
    slots=scope.scene.stage.slot_packet(typed,g);need(len(slots)==9)
    nonnull=[x for x in slots if x["file_id"]]
    need(1<=len(nonnull)<=8 and len({x["guid"] for x in nonnull})==len(nonnull)==material["distinct_nonnull_textures"])
    shader=typed["m_Shader"];sp=(shader["fileID"],shader["guid"],str(shader["type"]))
    src=source.resolve(mk[0],source.obj(mk,"Material").read_typetree(check_read=False)["m_Shader"]);need(src==key)
    tr=tx.join.inspect_targets(w,{(48,*src)})[(48,*src)]
    need(tr[0]["classification"]=="engine_redirect" and tuple(tr[1])==sp)
    for x in nonnull:
        tg=x["guid"];need(x["file_id"]==2800000 and tg in idx and not idx[tg][1] and tg not in textures)
        pp=tx.transfer.path(project,idx[tg][0]);need(pp.suffix.lower()==".png")
        tp=scope.scene.stage.copy_asset(project,payload,pp,tg,files)
        textures[tg]=dict(path=tp,guid=tg,file_id=2800000,address=f"wm01_fifth_tex_{len(textures)}")
    kw=sorted(scope.graph.keywords(typed));need(tuple(kw)==expected_keywords)
    m=dict(path=rel,guid=g,file_id=fid,address="wm01_fifth_material",sha256=sha(raw_mat),shader_file_id=sp[0],shader_guid=sp[1],shader_type=sp[2],source_shader=list(src),source_shader_sha256=sha(source.obj(src,"Shader").get_raw_data()),keywords=kw,slots=slots)
    mesh=scope.scene.stage.copy_asset(project,payload,ix[mm[0]][0],mm[0],files)
    geometry=geo.export_geometry(payload/mesh,mm[1]);need(len(geometry)==10 and geometry["vertex_count"]==q["source_vertices"] and len(geometry["submesh_ranges"])==1)
    sg=sha(("wm01-breadth-scene:"+cfg.run_id+":"+str(i)+":"+rr[0]+":"+str(rr[1])).encode())[:32]
    need(sg not in occupied|fresh|set(baseline.RESERVED_META_GUIDS));fresh.add(sg)
    scene=f"Assets/Wm01BreadthSample{i}.unity";need(scene not in snap[0] and scene+".meta" not in snap[0])
    for name,data in ((scene,raw),(scene+".meta",("fileFormatVersion: 2\nguid: "+sg+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())):
        dst=payload/name;need(not dst.exists() and name not in files);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data);files[name]=sha(data)
    world=scope.hier.draw.world([(True,"",v) for v in orig["chain"]])
    row=dict(case_index=0,scene=scene,scene_guid=sg,renderer_id=rr[1],filter_id=ff[1],go_id=ego[1],layer=orig["layer"],chain=baseline.prior.chain_spec([(True,v) for v in orig["chain"]]),world=world,mesh=dict(path=mesh,guid=mm[0],file_id=mm[1]),vertex_count=geometry["vertex_count"],index_count=geometry["submesh_ranges"][0][1],retained_documents=q["reduced_document_count"])
    data=dict(run_id=cfg.run_id,export_instance=w["export_instance"],breadth_sample_index=i,high_use_restored_scene=True,high_use_source_slots=5695 if i==1 else 5994,high_use_history_run=48202610021 if i==1 else 48216467913,files=[dict(path=k,sha256=v) for k,v in sorted(files.items())],material=m,textures=list(textures.values()),scenes=[row])
    if i==4:data["high_use_mesh_resource_restored"]=True
    breadth.packet_shape(data,i);need(sum((payload/f["path"]).stat().st_size for f in data["files"])<=512*1024**2)
    (root/"input.json").write_text(json.dumps(data,sort_keys=True)+"\n")
    need(tx.transfer.inventory(project)==snap)
    return data,occupied|fresh,snap

def capture(cfg,original,known,choice,hits,source,project,w,b,t,key,matptr,complete,refs,slots,tested,o,full_stage):
    g,mk=choice;need(g==0 and complete=={mk} and slots[mk]==5695)
    need(all(tested.get(k) in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") for k in refs[mk]))
    rows=[]
    for rk,(cls,indices) in sorted(hits.items()):
        if cls=="MeshRenderer":
            ii=[i for i,k in indices if k==mk]
            if ii:rows.append(((23,*rk),ii))
    rt,_=tx.prior.trace_targets(t,{rk for rk,_ in rows});rev=defaultdict(set)
    for r in t["objects"]:
        try:
            sk=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            ptr=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[ptr].add(sk)
        except Exception:continue
    rt={k:v for k,v in rt.items() if rev[v]=={k}}
    ix=tx.resources.file_index(project,{v[0] for v in rt.values()})
    candidates=pre.prior.select_renderers(rows,rt,ix,source);need(len(candidates)==3)
    selected=[];old_stream=source.stream;source.stream=lambda n:scope.staged_stream(source,n)
    def hook(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptrs,k,project):
        state=ready.hierarchy_state(ready.hierarchy.classify(orig,h,c))
        good=ready.packet_ready(q,state) and all(len(rev[p])==1 and next(iter(rev[p]))[0]==cls for p,cls in ((rr,23),(ff,33),(mm,43))) and len(matptrs)==1 and matptrs.get(k)==matptr[mk] and k==mk
        if good:selected.append((q,orig,h,c,raw,ego,rr,ff,mm,ix,matptrs))
    try:
        result=scope.renderer_scope(source,t,mk,project,candidates,{rk:rt[rk] for rk,_ in candidates},matptr[mk],w,b,packet_hook=hook,expected_count=3)
    finally:source.stream=old_stream
    m=result["fifth_material"]
    need(len(selected)==3 and result["mesh_geometry_exact"]==result["ordered_material_graphs_exact"]==result["reduced_scene_closure_exact"]==3)
    need(m["material_saved_values_and_texture_edges_exact"] and m["texture_top_exact"]==m["distinct_nonnull_textures"])
    data,occupied,snap=packet(cfg,source,project,w,key,mk,m,known[0][2],selected[0])
    o["phase"]="high_use_shared_source_shader_reconstruction"
    need(len(known)==5 and all(r[1]==key for r in known))
    digest=sha(original.obj(key,"Shader").get_raw_data())
    need(data["material"]["source_shader"]==list(key) and data["material"]["source_shader_sha256"]==digest)
    full.routes.route_measure(original,[(k,s,kw,True) for k,s,kw in known],program_hook=lambda *args:full.prepare(*args,full_stage))
    need(full_stage.get("full_candidate_keys")==564 and tx.transfer.inventory(project)==snap)
    raw=(aba.P/"candidate.shader").read_bytes();candidate=load(aba.P/"input.json");need(sha(raw)==candidate["sha256"]);aba.route.route_specs(candidate)
    guid=sha(("wm01-high-use-restored-aba:"+digest+":"+sha(raw)).encode())[:32];rel="Assets/Wm01NewMaterialRecovered.shader"
    paths={k.casefold() for k in (*snap[0],*snap[1])}
    need(guid not in occupied|set(baseline.RESERVED_META_GUIDS) and rel.casefold() not in paths and (rel+".meta").casefold() not in paths)
    need(guid.encode() not in (ROOT/"payload"/data["material"]["path"]).read_bytes().lower())
    binding=dict(run_id=cfg.run_id,source=dict(owner=key[0],path_id=key[1],raw_sha256=digest),candidate_sha256=sha(raw),scene_input_sha256=sha((ROOT/"input.json").read_bytes()),guid=guid,path=rel,namespace_screened=True)
    (ROOT/"candidate-binding-private.json").write_text(json.dumps(binding,sort_keys=True)+"\n")
    o.update(high_use_materials_considered=1,high_use_source_slots=5695,high_use_history_run=48202610021,high_use_ready_candidates=3,high_use_scene_packet_materialized=True,high_use_textures=len(data["textures"]),high_use_private_files=len(data["files"]),high_use_shared_shader_candidate_keys=564)

def stage(a,o):
    history();old=tx.identity_plan;captured={};extra={};full_stage={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def inspect(project,w,t,key,matches,hits,stats,details,progress):
            known=details["known_ordered"];exact=details["exact"]
            slots=Counter(k for _,row in hits.values() for _,k in row)
            choices=pre.prior.choose(matches,exact,known,slots);need(len(choices)==4 and choices[SAMPLE][0]==0 and slots[choices[SAMPLE][1]]==5695)
            def run_contrast(*args):
                single.contrast(a,*args[:-1],extra,focus_plan=lambda *p:choose(choices,*p),admission_hook=lambda *p:capture(cfg,src,known,choices[SAMPLE],hits,*p,full_stage))
            return audit.inspect(project,w,t,key,matches,hits,stats,details,progress,contrast_hook=run_contrast)
        captured.update(pre.census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["contrast_both_export_inventories_unchanged"] and extra["contrast_augmented_input_rehashed"] and extra["high_use_scene_packet_materialized"])
        p=load(aba.P/"input.json");p["run_id"]=a.run_id;(aba.P/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
        full_stage.update(status="PREPARED_FIFTH_FULL_UNITY_IMPORT",phase="complete",source_rehash_gate_passed=True,run_id=a.run_id)
        a.out.with_name("full-stage.json").write_text(json.dumps(full_stage,sort_keys=True)+"\n")
        receipt=dict(status="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_SOURCE",phase="complete",run_id=a.run_id,source_rehash_gate_passed=True,same_instance_source_shader_bound=True,candidate_keys=564,namespace_screened=True,sample_index=1,scenes=1,textures=extra["high_use_textures"],private_files=extra["high_use_private_files"],high_use_restored_scene=True,high_use_source_slots=5695,high_use_history_run=48202610021)
        a.out.with_name("sample1-source.json").write_text(json.dumps(receipt,sort_keys=True)+"\n")
        need(not set(extra)&set(captured)-{"phase"})
        o.update(captured);o.update(extra);o.update(status="PREPARED_WM01_HIGH_USE_RESTORED_SCENE",phase="complete",source_rehash_gate_passed=True)
    except Exception:
        o.update(extra);raise
    finally:tx.identity_plan=old

def aggregate(a,o):
    history();s=load(a.safe/"breadth-source.json");f=load(a.safe/"full-verify.json");b=load(a.safe/"sample1-verify.json");q=load(a.safe/"sample1-raster.json")
    validate_receipts(s,f,b,q,a.run_id,o)

def validate_receipts(s,f,b,q,run_id,o):
    # Future receipts must carry the independently checked run identity.
    need(all(x.get("run_id")==run_id for x in (s,f,b,q)))
    need(s["status"]=="PREPARED_WM01_HIGH_USE_RESTORED_SCENE" and s["source_rehash_gate_passed"] and s["high_use_source_slots"]==5695 and s["high_use_ready_candidates"]==3 and s["high_use_scene_packet_materialized"])
    need(f["status"]=="OBSERVED_FIFTH_FULL_UNITY_IMPORT" and f["candidate_bundle_verified"] and f["decoded_pairs"]==f["source_compatible_pairs"]==f["source_named_graph_exact_pairs"]==564)
    need(b["sample_index"]==q["sample_index"]==1 and b["status"]==breadth.STATUS and b["phase"]=="complete" and b["all_editor_meshdata_exact"] and b["private_payload_unchanged"])
    need(q["status"]=="OBSERVED_NEW_MATERIAL_SHADER_ANDROID_RASTER_ABA" and q["phase"]=="complete" and q["strict_original_geometry_admitted"] is b["strict_original_geometry_admitted"])
    need(q["backend"]=="Vulkan" and q["guest_api"]==30 and q["device_family"]=="lavapipe" and q["actual_scene_loads"]==3 and q["actual_exposed_slots_exact"]==27 and q["private_frames"]==48 and q["android_layout_observations"]==6 and q["android_mesh_api_layout_exact"])
    need(all(q[k] is True for k in ("exact_repeat_rollback","all_bindings_stable","transport_clean_exit","transport_four_input_byte_comparisons","transport_raster_pulled")))
    need(all(q[k] is False for k in ("actual_engine_selected_module_pairs_verified","game_runtime","physical_phone","production_modified","original_payload_exported","white_mesh_repair_verified","XAPK")))
    views=q["views"];need(len(views)==2)
    good=[v for v in views if v["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION"]
    o.update(status=STATUS,phase="complete",high_use_source_slots=5695,sample_index=1,strict_original_geometry_admitted=b["strict_original_geometry_admitted"],actual_scene_loads=3,private_frames=48,android_layout_observations=6,stable_contribution_mask_views=sum(v["coverage"]["dual_background_union_mask_equal"] for v in views),conservative_white_to_chromatic_positions=sum(v["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"] for v in good),conservative_color_evidence_views=len(good),white_to_black_positions=sum(v["coverage"]["baseline_white_to_candidate_black_same_pixel"] for v in views),candidate_magenta_like_positions=sum(v["candidate"]["magenta_like"] for v in views),views=views,actual_engine_selected_module_pairs_verified=False,white_mesh_repair_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","aggregate"))
    for k in ("manifest","tool","out","safe"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,o)
        else:aggregate(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_HIGH_USE_RESTORED_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_receipt_missing_run_identity_rejected(self):
        with self.assertRaises(ValueError):validate_receipts({"run_id":"r"},{},{"run_id":"r"},{"run_id":"r"},"r",{})
        with self.assertRaises(ValueError):validate_receipts({"run_id":"r"},{"run_id":"r"},{"run_id":"r"},{"run_id":"other"},"r",{})
    def test_explicit_scope_marker(self):
        p=breadth.Controls().fixture(1)
        with self.assertRaises(ValueError):breadth.packet_shape(p,1)
        p.update(high_use_restored_scene=True,high_use_source_slots=5695,high_use_history_run=48202610021)
        self.assertEqual(breadth.packet_shape(p,1),1)
        p["high_use_source_slots"]=5694
        with self.assertRaises(ValueError):breadth.packet_shape(p,1)

if __name__=="__main__":raise SystemExit(main())

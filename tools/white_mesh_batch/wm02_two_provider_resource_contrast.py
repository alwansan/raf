"""WM02: restore only the two source-proven missing stream providers.
A/B export contrast, exact same-source Shader48 and 16 material joins.
No shader rewrite, Unity build, game proof or original payload publication.
"""
import argparse,json,os,shutil,subprocess,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from scripts.gt_zip2_payloads import fingerprint
from tools.white_mesh_batch import wm02_highest_reach_source_shader_preflight as prior
from tools.white_mesh_batch import wm01_single_provider_export_contrast as single

tx=prior.tx;need=prior.need;load=prior.load;storage=prior.storage;pre=prior.pre
ROOT=tx.ROOT/"wm02-two-provider-contrast"
TOTAL=2324867472
STATUS="OBSERVED_WM02_TWO_PROVIDER_RESOURCE_CONTRAST"

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-48285371288.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48285371288,148238485147,"8014d9d529a8bd7d3442a27da9bbd356b217f8a5","success",4,16))
    need(p["cleanup_success"] and q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["wm02_inventory_exact"])
    need(q["shader_name_exact"] and q["exported_dummy_marker"] and not q["shader_topology_counts_equal"] and not q["wm02_gt_exact_identity_crosscheck_complete"])
    need(tuple(q[k] for k in ("wm02_selected_materials","wm02_source_mesh_renderer_slots","wm02_material_saved_values_edges_exact","wm02_material_physical_closed",
                              "wm02_distinct_texture2d_identities","wm02_texture_physical_no_registered_guid","wm02_texture_descriptor_stream_not_in_export_input",
                              "wm02_provider_absent","wm02_provider_pinned_bytes_absent","wm02_texenv_slots","wm02_texenv_uv_exact","wm02_texenv_nonnull_pointer_uv_target_missing",
                              "wm02_texenv_null_exact","original_pass_count","exported_pass_count"))==(16,16718,16,0,41,41,41,2,TOTAL,80,80,51,29,4,1))
    return q

def provider_plan(records,states,physical,before,cap):
    need(set(states)==set(physical) and len(states)==41 and all(v=="no_registered_guid" for v in physical.values()))
    need(all(v[0]=="stream_not_in_export_input" and v[1] is not None and type(v[2]) is int and v[2]>0 for v in states.values()))
    names={v[1] for v in states.values()}
    need(len(names)==2 and not names&set(before) and all(storage.stream_name(n)==n for n in names))
    pins={n:records["Raft_Data/"+n] for n in names}
    need(all(0<p[1]<=storage.MAX_PROVIDER for p in pins.values()) and sum(p[1] for p in pins.values())==TOTAL<=cap)
    return pins,[{n} for n in sorted(names)]

def verify_material_population(rows,weights,refs):
    need(len(rows)==16 and set(rows)==set(refs) and all(m in weights or not refs[m] for m in rows))
    need(sum(weights.get(m,0) for m in rows)==16718 and len(set().union(*refs.values()))==41)

def contrast(a,o,source,project,w,b,t,key,rows,refs,weights,physical,states,old_trace,baseline,*,integrated_hook=None):
    h=history();verify_material_population(rows,weights,refs)
    for f in ("wm02_selected_materials","wm02_source_mesh_renderer_slots","wm02_material_saved_values_edges_exact","wm02_material_physical_closed",
              "wm02_distinct_texture2d_identities","wm02_texture_physical_no_registered_guid","wm02_texture_descriptor_stream_not_in_export_input","wm02_provider_absent",
              "wm02_provider_pinned_bytes_absent","wm02_texenv_slots","wm02_texenv_uv_exact","wm02_texenv_nonnull_pointer_uv_target_missing","wm02_texenv_null_exact",
              "original_pass_count","exported_pass_count","exported_dummy_marker"):
        need(baseline[f]==h[f])
    original=source.a.original;folder=original/"Raft_Data";before=single.folder_inventory(folder,source.records)
    need(set(p.name for p in original.iterdir())=={"Raft_Data"})
    old_export=tx.transfer.inventory(project)
    cost=sum(v[0] for v in before.values())+sum(v[0] for v in old_export[0].values())
    free=shutil.disk_usage(project).free;cap=min(3928964048,(free-cost-4*1024**3-1)//3,(free-3*1024**3)//2)
    pins,batches=provider_plan(source.records,states,physical,before,cap)
    keys=set(physical);staged={n for n in before if not n.endswith((".resS",".resource"))}
    trace0,rejected0=single.trace_map(w,b,keys,staged);need(not rejected0 and trace0==old_trace)
    need(not ROOT.exists())
    o.update(phase="wm02_acquire_two_exact_providers",wm02_acquisition_batches=2,wm02_exact_provider_scope_bytes=TOTAL,wm02_target_source_texture_count=41)
    ROOT.mkdir(mode=0o700);(ROOT/"acquire").mkdir(mode=0o700)
    new_input=ROOT/"input";shutil.copytree(original,new_input);new_folder=new_input/"Raft_Data"
    need(single.folder_inventory(new_folder,source.records)==before)
    for i,batch in enumerate(batches):
        work=ROOT/"acquire"/str(i);work.mkdir(mode=0o700);progress={}
        provider=storage.direct.acquire_streams(a,work,source.records,batch,progress)
        need(progress["stream_provider_bytes_authenticated"]==sum(pins[n][1] for n in batch) and progress["stream_providers_authenticated"]==1)
        for n in batch:
            need(fingerprint(provider/n)==tuple(pins[n][1:]) and not (new_folder/n).exists())
            shutil.move(str(provider/n),str(new_folder/n))
        shutil.rmtree(work);o["wm02_acquisition_batches_authenticated"]=i+1
    after=single.folder_inventory(new_folder,source.records);need(single.verify_additions(before,after,pins))
    o.update(wm02_exact_input_additions=True,phase="wm02_distinct_augmented_export")
    w2=ROOT/"w1.json";b2=ROOT/"b02.json";t2=ROOT/"renderer.json";export=ROOT/"export"
    env=os.environ.copy();env.update(DOTNET_PROCESSOR_COUNT="2",RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE="1",RAFT_PRIVATE_EXPORT_LINEAGE=str(w2.absolute()),RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE=str(b2.absolute()),RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE=str(t2.absolute()))
    with (ROOT/"export.log").open("xb") as log:
        rc=subprocess.run(["dotnet",str(a.tool),str(new_input),str(export)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2400).returncode
    need(rc==0)
    ww,bb,tt=(load(p) for p in (w2,b2,t2))
    need(ww["export_instance"]==bb["export_instance"]==tt["export_instance"] and ww["export_instance"]!=w["export_instance"])
    new_project=export/"ExportedProject";snap=tx.transfer.inventory(new_project);idx=tx.transfer.meta_index(new_project,*snap)
    trace,rejected=single.trace_map(ww,bb,keys,staged)
    o.update(phase="wm02_rejoin_all_textures",wm02_augmented_trace_exact=len(trace),wm02_augmented_trace_rejected=len(rejected))
    need(not rejected and set(trace)=={(28,*k) for k in keys})
    mt=tx.join.inspect_targets(ww,{(48,*key)}|{(21,*m) for m in rows})
    info,sp,_=mt[(48,*key)];need(info["classification"]=="exportable_physical_candidate" and sp is not None and sp[0]==4800000 and sp[2]=="3")
    rev=defaultdict(set)
    for row in ww["objects"]:
        if row["class_id"] in (21,48) and row["exportable"]:
            p=tx.traces.row_pointer(row);rev[(row["class_id"],*p[:2])].add(tx.traces.row_source(row))
    need(rev[(48,*sp[:2])]=={key})
    mp={}
    for m in rows:
        info,p,_=mt[(21,*m)]
        need(info["classification"]=="exportable_physical_candidate" and p is not None and p[0]==2100000 and p[2] in ("2","3") and rev[(21,*p[:2])]=={m})
        mp[m]=p
    ix=tx.resources.file_index(new_project,{sp[1]}|{p[1] for p in mp.values()}|{p[1] for p in trace.values()})
    physical2={k:storage.physical_state(p[1],p,idx,ix,tx.transfer.reg) for k in keys for p in [trace[(28,*k)]]}
    o.update(wm02_augmented_texture_physical_counts=dict(Counter(physical2.values())),wm02_restored_png_textures=sum(v=="png_importer" for v in physical2.values()))
    new_source=tx.candidate.Frozen(SimpleNamespace(original=new_input,manifest=a.manifest,out=a.out))
    need(new_source.obj(key,"Shader").get_raw_data()==source.obj(key,"Shader").get_raw_data())
    name=new_source.obj(key,"Shader").read_typetree(check_read=False)["m_ParsedForm"]["m_Name"]
    path,meta=ix[sp[1]];need(path.suffix==".shader" and "ShaderImporter:" in meta and 0<path.stat().st_size<=8*1024**2)
    profile=prior.shader_profile(path.read_text(encoding="utf-8-sig"),name)
    need(all(profile[f]==baseline[f] for f in profile))
    o["wm02_dummy_shader_profile_unchanged"]=True
    typed_ix={p[1]:ix[p[1]] for k in keys if physical2[k] in ("png_importer","other_typed_storage") for p in [trace[(28,*k)]]}
    complete=set();counts=Counter();o["phase"]="wm02_exact_augmented_material_values_and_edges"
    for m in sorted(rows):
        fid,g,_=mp[m];tree=new_source.obj(m,"Material").read_typetree(check_read=False)
        need(new_source.resolve(m[0],tree["m_Shader"])==key)
        env=pre.scope.normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
        need({new_source.resolve(m[0],dict(m_FileID=f,m_PathID=p)) for (f,p),_ in env.values() if p}==refs[m])
        body=tx.resources.document(ix[g][0],fid,21);exp=pre.scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
        need(tx.join.compare_pointer(exp["m_Shader"],g,sp)=="exact_physical_reference")
        q=tx.join.material_measure(tree,exp,typed,m[0],g,new_source.resolve,trace,typed_ix)
        good,closed=prior.dep.material_gate(q,env)
        counts["wm02_augmented_material_edges_exact"]+=good
        counts["wm02_augmented_material_uv_exact"]+=q["slot_counts"].get("uv_exact",0)
        counts["wm02_augmented_material_nonnull_exact"]+=q["slot_counts"].get("nonnull_pointer_uv_physical_exact",0)
        counts["wm02_augmented_material_null_exact"]+=q["slot_counts"].get("null_exact",0)
        if good and closed and all(physical2[k]=="png_importer" for k in refs[m]):complete.add(m)
    o.update(counts,wm02_augmented_material_closed=len(complete),wm02_augmented_closed_source_slots=sum(weights.get(m,0) for m in complete))
    o["phase"]="wm02_bounded_top_pixel_semantics"
    chosen,budget,n=single.select_pixel_materials(complete,refs,new_source,physical2,weights,keys)
    tested={};passed=0;pix=Counter()
    for _,row in chosen:
        m=row["key"]
        for k in sorted(refs[m]):
            if k in tested:continue
            fid,g,kind=trace[(28,*k)]
            try:
                path,meta=ix[g];q=tx.resources.texture_check(new_source,k,path,meta,fid,int(kind),semantic_observation=True)
                status=q["source_declared_export_semantics"]["status"]
                label=status if status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH","UNPROVEN") else "other"
            except Exception:label="UNPROVEN"
            tested[k]=label;pix[label]+=1
        if all(tested[k] in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") for k in refs[m]):passed+=1
    need(len(tested)==n and sum(pix.values())==n)
    o.update(wm02_pixel_sample_materials=len(chosen),wm02_pixel_sample_textures=n,wm02_pixel_sample_coordinates=budget,wm02_pixel_exact_materials=passed,wm02_pixel_result_counts=dict(pix))
    if integrated_hook is not None:
        integrated_hook(source,new_source,new_project,ww,tt,rows,refs,weights,complete,physical2,o)
    o["phase"]="wm02_final_source_and_export_rehash"
    need(single.folder_inventory(folder,source.records)==before and single.folder_inventory(new_folder,source.records)==after)
    need(tx.transfer.inventory(project)==old_export and tx.transfer.inventory(new_project)==snap)
    o.update(wm02_original_input_unchanged=True,wm02_augmented_input_rehashed=True,wm02_both_export_inventories_unchanged=True,wm02_distinct_export_instances=True,
             wm02_full_texture_closure_verified=complete==set(rows) and o["wm02_restored_png_textures"]==41,
             wm02_original_shader_restored=False,wm02_gt_exact_identity_crosscheck_complete=False,wm02_full_mip_sampler_verified=False)

def main(*,integrated_hook=None,baseline_hook=None,status=STATUS,marker="WM02_TWO_PROVIDER_RESOURCE_CONTRAST"):
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};extra={};base_extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def combined(*xs):
            if baseline_hook is not None:baseline_hook(a,extra,*xs)
            contrast(a,extra,*xs,integrated_hook=integrated_hook)
        def audit(*args):return prior.inspect(*args,extra=base_extra,contrast_hook=combined)
        captured.update(prior.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["wm02_both_export_inventories_unchanged"] and extra["wm02_augmented_input_rehashed"])
        o.update(captured);o.update(extra);o.update(status=status,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print(marker+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==status else 2

class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(history()["wm02_distinct_texture2d_identities"],41)
    def test_exact_provider_plan(self):
        a,b="a.resS","b.resS";sizes=(1200000000,TOTAL-1200000000)
        records={"Raft_Data/"+a:("x",sizes[0],"a"*64),"Raft_Data/"+b:("x",sizes[1],"b"*64)}
        st={i:("stream_not_in_export_input",a if i<20 else b,1) for i in range(41)}
        physical={i:"no_registered_guid" for i in st}
        pins,batches=provider_plan(records,st,physical,{},TOTAL)
        self.assertEqual((set(pins),batches),({a,b},[{a},{b}]))
        with self.assertRaises(ValueError):provider_plan(records,st,physical,{a:None},TOTAL)
        with self.assertRaises(ValueError):provider_plan(records,st,physical,{},TOTAL-1)
    def test_reject_unproved_source(self):
        st={i:("stream_not_in_export_input","a.resS",1) for i in range(41)}
        physical={i:"no_registered_guid" for i in st};st[0]=("source_object_unproved",None,0)
        with self.assertRaises(ValueError):provider_plan({},st,physical,{},TOTAL)

if __name__=="__main__":raise SystemExit(main())

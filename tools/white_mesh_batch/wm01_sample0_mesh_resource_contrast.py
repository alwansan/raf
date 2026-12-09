"""Authenticate and re-export sample0 with its exact texture and mesh resources.

New work: restore the single previously absent mesh provider and recheck the
same three highest-use original renderers in one fresh export. Only the
sample0 texture providers needed to close those graphs are reacquired.
Neither runtime nor installation is inferred from this test.
"""
import argparse,json,os,shutil,subprocess,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_high_use_mesh_blockers as blockers
from scripts.gt_zip2_payloads import fingerprint

high=blockers.high;single=high.single;tx=high.tx;audit=high.audit;pre=high.pre;ready=high.ready;scope=ready.scope;need=high.need;load=high.load
ROOT=tx.ROOT/"sample0-mesh-contrast"
STATUS="OBSERVED_WM01_SAMPLE0_MESH_RESOURCE_CONTRAST"
MESH_BYTES=218100736
TOTAL_CAP=3928964048

def history():
    blockers.history()
    p=load(Path("clients/WHITE_MESH/actual-48212339263.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48212339263,147991445985,"0781d11f1256b1742defa56cc6faae4b5f0949ee","success",84,16))
    need(q["status"]==blockers.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["blocker_sample0_source_slots"],q["blocker_sample0_original_geometry_blocked_provider"],q["blocker_sample0_alternate_geometry_blocked_provider"],q["blocker_sample0_original_missing_provider_pinned_bytes"],q["blocker_missing_mesh_providers_outside_prior_augmented"],q["blocker_sample2_alternate_geometry_only_ready"])==(5994,3,3,MESH_BYTES,1,2))
    need(q["blocker_new_providers_acquired"] is q["blocker_full_material_scene_admitted"] is q["game_runtime"] is False)

def provider_plan(records,mesh,texture,prior,cap):
    need(len(mesh)==1 and 1<=len(texture)<=4 and texture<=prior and len(prior)==4 and not mesh&prior)
    names=mesh|texture
    need(all(audit.stream_name(n)==n for n in names))
    pins={n:records["Raft_Data/"+n] for n in names}
    need(sum(pins[n][1] for n in mesh)==MESH_BYTES)
    need(all(0<p[1]<=audit.MAX_PROVIDER for p in pins.values()))
    need(0<sum(p[1] for p in pins.values())<=min(cap,TOTAL_CAP))
    return pins,[{n} for n in sorted(texture)]+[set(mesh)]

def reverse_trace(t):
    rev=defaultdict(set)
    for r in t["objects"]:
        try:
            sk=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            ptr=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[ptr].add(sk)
        except Exception:continue
    return rev

def observe(a,o,source,project,w,b,t,key,mk,tex,selected,mesh,texture,prior,*,ready_packet_hook=None):
    need(len(selected)==3 and len({rk for rk,_ in selected})==3 and 0<len(tex)<=24)
    original=source.a.original;folder=original/"Raft_Data"
    before=single.folder_inventory(folder,source.records)
    need(set(p.name for p in original.iterdir())=={"Raft_Data"})
    old_export=tx.transfer.inventory(project)
    cost=sum(v[0] for v in before.values())+sum(v[0] for v in old_export[0].values())
    free=shutil.disk_usage(project).free
    cap=min(TOTAL_CAP,(free-cost-4*1024**3-1)//3,(free-3*1024**3)//2)
    pins,batches=provider_plan(source.records,mesh,texture,prior,cap)
    need(not set(pins)&set(before) and not ROOT.exists())
    budget=0
    for k in tex:
        z=source.obj(k,"Texture2D").read_typetree(check_read=False);x,y=z["m_Width"],z["m_Height"]
        need(type(x) is type(y) is int and 0<x*y<=audit.MAX_PIXELS and x>0 and y>0);budget+=x*y
    need(budget<=pre.MAX_PIXELS)
    o.update(phase="sample0_acquire_exact_resources",sample0_source_slots=5994,sample0_prior_candidates=3,sample0_texture_count=len(tex),sample0_pixel_budget=budget,sample0_texture_provider_count=len(texture),sample0_mesh_provider_count=1,sample0_mesh_provider_bytes=MESH_BYTES,sample0_acquisition_batches=len(batches),sample0_total_provider_bytes=sum(p[1] for p in pins.values()))
    ROOT.mkdir(mode=0o700);(ROOT/"acquire").mkdir(mode=0o700)
    new_input=ROOT/"input";shutil.copytree(original,new_input);new_folder=new_input/"Raft_Data"
    need(single.folder_inventory(new_folder,source.records)==before)
    for i,batch in enumerate(batches):
        work=ROOT/"acquire"/str(i);work.mkdir(mode=0o700);progress={}
        provider=audit.direct.acquire_streams(a,work,source.records,batch,progress)
        need(progress["stream_provider_bytes_authenticated"]==sum(pins[n][1] for n in batch) and progress["stream_providers_authenticated"]==len(batch))
        for n in batch:
            need(fingerprint(provider/n)==tuple(pins[n][1:]) and not (new_folder/n).exists())
            shutil.move(str(provider/n),str(new_folder/n))
        shutil.rmtree(work)
        o["sample0_acquisition_batches_authenticated"]=i+1
    after=single.folder_inventory(new_folder,source.records);need(single.verify_additions(before,after,pins))
    o.update(sample0_exact_input_additions=True,phase="sample0_fresh_export")
    w2=ROOT/"w1.json";b2=ROOT/"b02.json";t2=ROOT/"renderer.json";export=ROOT/"export"
    env=os.environ.copy();env.update(DOTNET_PROCESSOR_COUNT="2",RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE="1",RAFT_PRIVATE_EXPORT_LINEAGE=str(w2.absolute()),RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE=str(b2.absolute()),RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE=str(t2.absolute()))
    with (ROOT/"export.log").open("xb") as log:
        rc=subprocess.run(["dotnet",str(a.tool),str(new_input),str(export)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2400).returncode
    need(rc==0)
    ww,bb,tt=(load(p) for p in (w2,b2,t2))
    need(ww["export_instance"]==bb["export_instance"]==tt["export_instance"] and ww["export_instance"]!=w["export_instance"])
    tx.traces.trace_indexes(ww,bb)
    new_project=export/"ExportedProject";snap=tx.transfer.inventory(new_project);idx=tx.transfer.meta_index(new_project,*snap)
    o["phase"]="sample0_exact_material_and_texture_join"
    staged={k for k in before if not k.endswith((".resS",".resource"))}
    trace,rejected=single.trace_map(ww,bb,tex,staged)
    need(not rejected and set(trace)=={(28,*k) for k in tex})
    mt=tx.join.inspect_targets(ww,{(48,*key),(21,*mk)})
    st=mt[(48,*key)];info,mp,_=mt[(21,*mk)]
    need(st[0]["classification"] in ("engine_redirect","exportable_physical_candidate") and st[1] is not None)
    need(info["classification"]=="exportable_physical_candidate" and mp is not None and mp[0]==2100000 and mp[2] in ("2","3"))
    mat_alias={tx.traces.row_source(r) for r in ww["objects"] if r["class_id"]==21 and r["exportable"] and tx.traces.row_pointer(r)[:2]==mp[:2]}
    need(mat_alias=={mk})
    ix=tx.resources.file_index(new_project,{mp[1]}|{p[1] for p in trace.values()})
    need(mp[1] in ix and all(audit.physical_state(p[1],p,idx,ix,tx.transfer.reg)=="png_importer" for p in trace.values()))
    new_source=tx.candidate.Frozen(SimpleNamespace(original=new_input,manifest=a.manifest,out=a.out))
    tree=new_source.obj(mk,"Material").read_typetree(check_read=False)
    need(new_source.resolve(mk[0],tree["m_Shader"])==key)
    body=tx.resources.document(ix[mp[1]][0],mp[0],21);exp=pre.scope.scene.raw_document(body,"Material")
    need(tx.join.compare_pointer(exp["m_Shader"],mp[1],st[1]) in ("exact_engine_reference","exact_physical_reference"))
    rev=reverse_trace(tt)
    rt,_=tx.prior.trace_targets(tt,{rk for rk,_ in selected})
    need(set(rt)=={rk for rk,_ in selected} and all(rev[p]=={k} for k,p in rt.items()))
    seen={};compared=set();matched=set();ready_rows=set();states=Counter();mismatch=Counter();ready_packets=[]
    def mesh_hook(q,k,n,size,m):
        ident=id(q)
        if m is None:
            need(ident not in seen and n in mesh and size>0)
            need(blockers.stream_class(new_source,n,size,prior)=="baseline_authenticated")
            seen[ident]=k;return
        need(seen.get(ident)==k and m["geometry_fields"]==10 and set(m["different_geometry_fields"])<=blockers.FIELDS)
        need(m["matched_geometry_fields"]+len(m["different_geometry_fields"])==10)
        need(ident not in compared);compared.add(ident)
        if m["status"]=="MATCH" and m["matched_geometry_fields"]==10:matched.add(ident)
        for f in m["different_geometry_fields"]:mismatch[f]+=1
    def packet(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptrs,k,project):
        state=ready.hierarchy_state(ready.hierarchy.classify(orig,h,c));states[state]+=1
        alias=all(len(rev[p])==1 and next(iter(rev[p]))[0]==cls for p,cls in ((rr,23),(ff,33),(mm,43)))
        if ready.packet_ready(q,state) and alias and len(matptrs)==1 and matptrs.get(k)==mp and k==mk:
            ready_rows.add(id(q))
            if ready_packet_hook is not None:ready_packets.append((q,orig,h,c,raw,ego,rr,ff,mm,ix,matptrs))
    o["phase"]="sample0_exact_original_mesh_and_scene"
    old_stream=new_source.stream;new_source.stream=lambda n:scope.staged_stream(new_source,n)
    try:
        q=scope.renderer_scope(new_source,tt,mk,new_project,selected,rt,mp,ww,bb,mesh_hook=mesh_hook,packet_hook=packet,expected_count=3)
    finally:new_source.stream=old_stream
    m=q["fifth_material"];rows=q["renderer_rows"]
    need(len(rows)==3 and len(ready_rows)<=len(matched)<=len(compared)<=len(seen)<=3 and len(set(seen.values()))==len(seen))
    need(q["mesh_geometry_exact"]==len(matched) and ready_rows<=matched)
    material_ok=m["material_saved_values_and_texture_edges_exact"] and m["texture_top_exact"]==m["distinct_nonnull_textures"]==m["same_instance_texture_traces"]==len(tex)
    o.update(sample0_original_provider_descriptors_authenticated=len(seen),sample0_original_geometry_compared=len(compared),sample0_geometry_exact=len(matched),sample0_geometry_mismatch_fields=dict(mismatch),sample0_original_graphs_exact=q["original_renderer_filter_mesh_graphs_exact"],sample0_ordered_material_edges_exact=q["ordered_material_graphs_exact"],sample0_reduced_scene_closure_exact=q["reduced_scene_closure_exact"],sample0_hierarchy_states=dict(states),sample0_texture_top_status=m["texture_top_status"],sample0_texture_top_exact=m["texture_top_exact"],sample0_material_closure_exact=material_ok,sample0_geometry_only_ready=len(ready_rows),sample0_full_source_scene_ready=len(ready_rows) if material_ok else 0,sample0_missing_mesh_providers=q["mesh_missing_provider_count"])
    if ready_packet_hook is not None:
        need(material_ok and len(ready_packets)==len(ready_rows)==len(matched)==len(compared)==3 and o["sample0_total_provider_bytes"]==519844496 and o["sample0_texture_count"]==3 and o["sample0_pixel_budget"]==786432)
        o["phase"]="sample0_materialize_exact_private_packet"
        ready_packet_hook(new_source,new_project,ww,key,mk,m,ready_packets[0])
    o["phase"]="sample0_final_rehash"
    need(single.folder_inventory(folder,source.records)==before and single.folder_inventory(new_folder,source.records)==after)
    need(tx.transfer.inventory(project)==old_export and tx.transfer.inventory(new_project)==snap)
    o.update(sample0_original_input_unchanged=True,sample0_augmented_input_rehashed=True,sample0_both_export_inventories_unchanged=True,sample0_distinct_export_instances=True,sample0_private_packet_materialized=ready_packet_hook is not None,sample0_runtime_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def inspect(*args):
            return blockers.inspect(*args,sample0_hook=lambda *p:observe(a,extra,*p))
        captured.update(pre.census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["sample0_augmented_input_rehashed"] and extra["sample0_both_export_inventories_unchanged"])
        need(not set(extra)&set(captured)-{"phase"})
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAMPLE0_MESH_RESOURCE_CONTRAST "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_provider_scope_and_budget(self):
        names=["m.resS","a.resS","b.resS","c.resS","d.resS"]
        records={"Raft_Data/"+n:("single",MESH_BYTES if n==names[0] else 100,"a"*64) for n in names}
        mesh={names[0]};prior=set(names[1:]);tex=set(names[1:3])
        pins,batches=provider_plan(records,mesh,tex,prior,MESH_BYTES+200)
        self.assertEqual(set(pins),mesh|tex);self.assertEqual(batches[-1],mesh)
        with self.assertRaises(ValueError):provider_plan(records,mesh,tex,prior,MESH_BYTES+199)
        with self.assertRaises(ValueError):provider_plan(records,mesh,tex|mesh,prior,TOTAL_CAP)
        with self.assertRaises(ValueError):provider_plan(records,{names[3]},tex,prior,TOTAL_CAP)
    def test_alias_requires_source_identity(self):
        self.assertFalse(ready.packet_ready({"mesh_geometry_exact":True},"signed_zero_only"))

if __name__=="__main__":raise SystemExit(main())

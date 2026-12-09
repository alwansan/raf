"""Bounded geometry-only investigation of the two blocked high-use materials.

Reauthenticate the historical sample0/sample2 selection and their three
initial renderer candidates. Inspect up to three distinct alternatives per
material in the same baseline export. Never re-acquire the successful texture
providers; classify missing mesh streams against the proven augmented scope.
No private identities, bytes, coordinates or provider names leave memory.
Geometry-only readiness is not full material/scene admission.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_high_use_restored_scene_readiness as high

single=high.single;tx=high.tx;audit=high.audit;pre=high.pre;ready=high.ready;scope=ready.scope;need=high.need;load=high.load
STATUS="OBSERVED_WM01_HIGH_USE_MESH_BLOCKERS"
SAMPLES=(0,2)
FIELDS={"vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges","compressed_attributes","bind_pose_matrices","bone_name_hashes","variable_bone_weights"}

def history():
    high.history()
    p=load(Path("clients/WHITE_MESH/actual-48202610021.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48202610021,147958480963,"406cef93fc0bc79ba9280a4f650e4bea872cc888","success",81,16))
    need(q["status"]==high.STATUS and q["source_rehash_gate_passed"] and q["high_use_packet_ready_candidates"]==5)
    need([q[f"high_use_sample{i}_ready_candidates"] for i in range(4)]==[0,3,0,2])
    p=load(Path("clients/WHITE_MESH/actual-48209705866.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48209705866,147982484444,"77f80ea94ae5a1d6a05cb565e88a4d0dbc1642c0","success",15,7))
    need(q["status"]=="OBSERVED_WM01_HIGH_USE_HISTORICAL_RASTER_RECONCILIATION" and q["historical_raster_step_success"] and q["conservative_white_to_chromatic_positions"]==38 and q["new_android_run"] is False)

def alternatives(rows,original,rt,ix,source):
    blocked={rk for rk,_ in original}
    need(len(blocked)==len(original)==3)
    result=pre.prior.select_renderers([r for r in rows if r[0] not in blocked],rt,ix,source)
    need(len(result)<=3 and not blocked&{rk for rk,_ in result})
    return result

def stream_class(source,name,size,augmented):
    need(type(size) is int and size>=0)
    if not size:
        need(name in (None,""));return "inline"
    need(audit.stream_name(name)==name)
    rec=source.records.get("Raft_Data/"+name)
    need(rec is not None and type(rec[1]) is int and 0<size<=rec[1])
    try:scope.staged_stream(source,name);return "baseline_authenticated"
    except ValueError: return "absent_in_baseline_but_prior_augmented" if name in augmented else "absent_even_in_prior_augmented"

def inspect_group(source,project,w,b,t,mk,matptr,selected,rt,rev,augmented):
    need(1<=len(selected)<=3)
    observed={};classified={};geometries=set();missing=set();o=Counter()
    def mesh(q,key,name,size,m):
        k=id(q);geometries.add(key)
        if m is None:
            need(k not in observed)
            state=stream_class(source,name,size,augmented)
            observed[k]=state
            if state.startswith("absent"):
                missing.add(name)
            return
        need(k in observed and m["geometry_fields"]==10 and set(m["different_geometry_fields"])<=FIELDS)
        need(m["matched_geometry_fields"]+len(m["different_geometry_fields"])==10)
        o["geometry_compared"]+=1
        for f in m["different_geometry_fields"]:o["mismatch_"+f]+=1
    def packet(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptrs,k,project):
        state=ready.hierarchy_state(ready.hierarchy.classify(orig,h,c))
        alias=all(len(rev[p])==1 and next(iter(rev[p]))[0]==cls for p,cls in ((rr,23),(ff,33),(mm,43)))
        identity=len(matptrs)==1 and matptrs.get(k)==matptr and k==mk
        classified[id(q)]=(state,alias,identity)
    result=scope.renderer_scope(source,t,mk,project,selected,{rk:rt[rk] for rk,_ in selected},matptr,w,b,mesh_hook=mesh,packet_hook=packet,expected_count=len(selected))
    rows=result["renderer_rows"];need(len(rows)==len(selected))
    for q in rows:
        state=observed.get(id(q),"unproved")
        o["storage_"+state]+=1
        state,alias,identity=classified.get(id(q),("unclassified",False,False))
        o["hierarchy_"+state]+=1
        o["alias_and_material_identity_exact"]+=alias and identity
        o["mesh_geometry_exact"]+=q["mesh_geometry_exact"]
        o["ordered_material_edges_exact"]+=q["ordered_material_edges_exact"]
        o["reduced_scene_closed"]+=q["reduced_scene_closed"]
        o["geometry_only_ready"]+=ready.packet_ready(q,state) and alias and identity
        if q["mesh_geometry_exact"]:continue
        if q.get("mesh_geometry_issue")=="provider_not_already_staged":
            o["geometry_blocked_provider"]+=1
        elif q.get("mesh_geometry_fields")==10:o["geometry_mismatch"]+=1
        else:o["geometry_unproved"]+=1
    need(sum(o["storage_"+s] for s in ("inline","baseline_authenticated","absent_in_baseline_but_prior_augmented","absent_even_in_prior_augmented","unproved"))==len(rows))
    need(o["mesh_geometry_exact"]+o["geometry_blocked_provider"]+o["geometry_mismatch"]+o["geometry_unproved"]==len(rows))
    need(o["geometry_only_ready"]<=o["mesh_geometry_exact"]<=len(rows))
    o.update(candidates=len(rows),distinct_source_meshes=len(geometries),missing_provider_count=len(missing),missing_provider_pinned_bytes=sum(source.records["Raft_Data/"+n][1] for n in missing))
    return dict(o),missing

def inspect(project,w,t,key,matches,hits,stats,details,progress,*,sample0_hook=None):
    source=details["source"];known=details["known_ordered"];exact=details["exact"]
    slots=Counter(k for _,row in hits.values() for _,k in row)
    choices=pre.prior.choose(matches,exact,known,slots)
    need(len(choices)==4 and [slots[k] for _,k in choices]==[5994,5695,355,219])
    # Only the four exact historical materials' 14 texture identities are
    # needed to identify the earlier augmented provider set. Do not repeat
    # the full 1027-target descriptor census or acquire those providers.
    progress["phase"]="blocker_reidentify_four_material_texture_edges"
    folder=source.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    b=load(tx.ROOT/"b02.json");need(w["export_instance"]==b["export_instance"]==t["export_instance"])
    by_ptr,by_guid,_=tx.traces.trace_indexes(w,b)
    refs={}
    for _,mk in choices:
        tree=source.obj(mk,"Material").read_typetree(check_read=False)
        need(source.resolve(mk[0],tree["m_Shader"])==key)
        env=pre.scope.normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
        refs[mk]={source.resolve(mk[0],dict(m_FileID=f,m_PathID=p)) for (f,p),_ in env.values() if p}
        need(None not in refs[mk] and 0<len(refs[mk])<=24)
    keys=set().union(*refs.values())
    need(len(keys)==sum(map(len,refs.values()))==14)
    targets=pre.inspect_texture_targets(w,keys);tex_rev=defaultdict(set)
    for row in w["objects"]:
        if row["class_id"]==28 and row["exportable"]:
            p=tx.traces.row_pointer(row);tex_rev[(p[1],p[0])].add(tx.traces.row_source(row))
    trace={}
    for k in keys:
        state,p=pre.texture_trace_state(k,targets,tex_rev,by_ptr,staged)
        need(state=="trace_exact" and p is not None and p[0]==2800000 and p[2]=="3")
        need(all(r["class_id"]==28 and tx.traces.row_source(r)==k for r in by_guid[p[1]]))
        trace[(28,*k)]=p
    snap=tx.transfer.inventory(project);idx=tx.transfer.meta_index(project,*snap)
    tex_ix=tx.resources.file_index(project,{p[1] for p in trace.values()}|{exact[k][1] for k in refs})
    progress["phase"]="blocker_reidentify_four_material_missing_physical_targets"
    for k,p in trace.items():
        need(audit.physical_state(p[1],p,idx,tex_ix,tx.transfer.reg)=="no_registered_guid")
    for mk in refs:
        fid,g,_=exact[mk];need(g in tex_ix)
        tree=source.obj(mk,"Material").read_typetree(check_read=False)
        body=tx.resources.document(tex_ix[g][0],fid,21)
        exp=pre.scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
        measure=tx.join.material_measure(tree,exp,typed,mk[0],g,source.resolve,trace,tex_ix);cc=measure["slot_counts"]
        env=pre.scope.normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
        need(measure["saved_keywords_exact"] and all(v=="MATCH" for v in measure["numeric_container_status"].values()))
        need(cc.get("missing_slots",0)==cc.get("extra_slots",0)==0 and cc.get("uv_exact",0)==len(env) and cc.get("null_exact",0)+cc.get("nonnull_pointer_uv_target_missing",0)==len(env))
    progress["phase"]="blocker_reidentify_four_material_provider_descriptors"
    providers=set();descriptor_bytes=0
    for k in sorted(keys):
        state,name,size=audit.payload_state(source.obj(k,"Texture2D").read(),source.records,lambda n,pin:audit.provider_state(folder,n,pin))
        need(state=="stream_not_in_export_input" and name is not None and size>0)
        providers.add(name);descriptor_bytes+=size
    augmented=providers
    progress.update(phase="blocker_verify_previous_provider_counts",blocker_prior_provider_count=len(augmented),blocker_prior_texture_identities=len(keys),blocker_prior_provider_bytes=sum(source.records["Raft_Data/"+n][1] for n in augmented))
    need(len(augmented)==4 and sum(source.records["Raft_Data/"+n][1] for n in augmented)==3014665520)
    need(all(audit.provider_state(folder,n,source.records["Raft_Data/"+n])=="absent" for n in augmented))
    need(tx.transfer.inventory(project)==snap)
    progress["phase"]="blocker_join_baseline_scene_lineage"
    rev=defaultdict(set)
    for r in t["objects"]:
        try:
            sk=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            ptr=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[ptr].add(sk)
        except Exception:continue
    rt={k:v for k,v in details["mesh_traces"].items() if rev[v]=={k}}
    rows=defaultdict(list);wanted={choices[i][1] for i in SAMPLES}
    for rk,(cls,indices) in sorted(hits.items()):
        if cls!="MeshRenderer":continue
        sk=(23,*rk)
        if sk not in rt:continue
        groups=defaultdict(list)
        for i,mk in indices:
            if mk in wanted:groups[mk].append(i)
        for mk,ii in groups.items():rows[mk].append((sk,ii))
    ix=tx.resources.file_index(project,{rt[rk][0] for v in rows.values() for rk,_ in v})
    missing=set();out=Counter();sample0=None;old_stream=source.stream;source.stream=lambda n:scope.staged_stream(source,n)
    try:
        for i in SAMPLES:
            progress.update(phase="blocker_select_original_candidates",blocker_sample_index=i)
            mk=choices[i][1];original=pre.prior.select_renderers(rows[mk],rt,ix,source);need(len(original)==3)
            alternate=alternatives(rows[mk],original,rt,ix,source)
            out[f"blocker_sample{i}_source_slots"]=slots[mk]
            for label,group in (("original",original),("alternate",alternate)):
                progress["phase"]="bounded_high_use_geometry_blocker_"+label
                prefix=f"blocker_sample{i}_{label}_"
                if not group:out[prefix+"candidates"]=0;continue
                counts,providers=inspect_group(source,project,w,b,t,mk,exact[mk],group,rt,rev,augmented)
                missing|=providers
                if i==0 and label=="original" and sample0_hook is not None:
                    sample0=(mk,set(refs[mk]),tuple(group),set(providers),dict(counts))
                for k,v in counts.items():out[prefix+k]=v
                out["blocker_"+label+"_candidates"]+=counts["candidates"]
                out["blocker_"+label+"_geometry_only_ready"]+=counts.get("geometry_only_ready",0)
            source.cache.clear()
    finally:source.stream=old_stream
    need(out["blocker_original_candidates"]==6 and out["blocker_alternate_candidates"]<=6)
    out.update(blocker_distinct_missing_mesh_providers=len(missing),blocker_missing_mesh_provider_pinned_bytes=sum(source.records["Raft_Data/"+n][1] for n in missing),blocker_missing_mesh_providers_outside_prior_augmented=len(missing-augmented),blocker_missing_mesh_provider_bytes_outside_prior_augmented=sum(source.records["Raft_Data/"+n][1] for n in missing-augmented))
    if sample0_hook is not None:
        need(sample0 is not None)
        mk,tex,selected,mesh_providers,counts=sample0
        need(counts["geometry_blocked_provider"]==3 and counts["geometry_only_ready"]==0 and len(mesh_providers)==1 and not mesh_providers&augmented)
        need(sum(source.records["Raft_Data/"+n][1] for n in mesh_providers)==218100736)
        texture_providers=set()
        for k in tex:
            state,name,size=audit.payload_state(source.obj(k,"Texture2D").read(),source.records,lambda n,pin:audit.provider_state(folder,n,pin))
            need(state=="stream_not_in_export_input" and name in augmented and size>0)
            texture_providers.add(name)
        sample0_hook(source,project,w,b,t,key,mk,tex,selected,mesh_providers,texture_providers,augmented)
    return dict(out,blocker_prior_augmented_scope_reidentified=True,blocker_prior_texture_identities_reidentified=14,blocker_prior_provider_count_reidentified=4,blocker_prior_provider_bytes_reidentified=3014665520,blocker_prior_texture_descriptor_bytes=descriptor_bytes,blocker_geometry_only=True,blocker_new_providers_acquired=False,blocker_full_material_scene_admitted=False,blocker_prior_successful_samples_excluded=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(pre.census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["blocker_prior_augmented_scope_reidentified"])
        o.update(captured,status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_HIGH_USE_MESH_BLOCKERS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_alternatives_exclude_original(self):
        from unittest.mock import patch
        rows=[(i,[0]) for i in range(7)]
        with patch.object(pre.prior,"select_renderers",side_effect=lambda r,*args:r[:3]):
            self.assertEqual(alternatives(rows,rows[:3],{},None,None),rows[3:6])
    def test_mesh_provider_partition(self):
        from unittest.mock import patch
        src=SimpleNamespace(records={"Raft_Data/p.resS":("single",8,"a"*64)})
        self.assertEqual(stream_class(src,"",0,set()),"inline")
        with patch.object(scope,"staged_stream",side_effect=ValueError("provider_not_already_staged")):
            self.assertEqual(stream_class(src,"p.resS",4,{"p.resS"}),"absent_in_baseline_but_prior_augmented")
            self.assertEqual(stream_class(src,"p.resS",4,set()),"absent_even_in_prior_augmented")
            with self.assertRaises(ValueError):stream_class(src,"p.resS",9,set())

if __name__=="__main__":raise SystemExit(main())

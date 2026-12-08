"""Find independently admissible material targets before further scene work.

The previous high-use four were not ready. Preflight all new materials in
the two historically observed saved sets using one W1/B02 index, then
measure top pixel semantics only for a bounded novel trace-complete sample.
No new providers, shader installation, renderer edit, or game claim.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_new_cohort_scene_readiness as prior

tx=prior.tx;census=prior.census;scope=prior.scope;need=tx.need;load=tx.load
MAX_PIXELS=32*1024*1024
MAX_TEST_TEXTURES=24
MAX_MATERIALS=4
MATERIAL_LIMIT=512
TEXTURE_LIMIT=8192
KINDS={"absent","ambiguous","invalid_exportable_flag","invalid_trace_pointer","engine_redirect","exportable_engine_pointer","nonexportable_nonengine","exportable_physical_candidate","unsupported_export_pointer"}

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-48133119108.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48133119108,147714320076,"36af920632874310baea0deae7d152bba17c14f1","success",52))
    need(q["status"]=="OBSERVED_BOUNDED_NEW_COHORT_SCENE_READINESS" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["sample_materials"],q["sample_source_slots"],q["sample_materials_saved_values_and_texture_edges_exact"],q["sample_texture_targets"],q["sample_texture_top_exact"],q["sample_materials_scene_ready"])==(4,12263,0,14,0,0))
    need(q["material_installation_admitted"] is q["additional_stream_providers_acquired"] is False)

def inspect_texture_targets(w,keys):
    # join.inspect_targets is deliberately limited to Material21/Shader48.
    # Reuse its discriminator, not its class filter, for Texture2D28.
    wanted={(28,*k) for k in keys}
    rows=defaultdict(list)
    for r in w["objects"]:
        if r.get("class_id")!=28:continue
        k=(28,*tx.prior.graph.identity(r["source"]))
        if k in wanted:rows[k].append(r)
    result={k:tx.join.classify_target(rows[k]) for k in wanted}
    # Independently compare the physical subset with the existing texture-
    # specific trace helper; never infer absence from the Material/Shader scan.
    physical=tx.join.physical_texture_trace(w,wanted)
    for k,(info,p,r) in result.items():
        if info["classification"]=="exportable_physical_candidate":
            need(k in physical and physical[k]==p)
        elif k in physical:
            # A physical-only scan may have discarded nonexportable duplicate
            # rows; the all-row discriminator must keep those ambiguous.
            need(info["classification"]=="ambiguous")
    return result

def texture_trace_state(k,targets,reverse,by_ptr,staged):
    info,p,row=targets[(28,*k)];c=info["classification"];need(c in KINDS)
    if c!="exportable_physical_candidate":return ("outside_staged_"+c if k[0] not in staged else c),None
    need(p is not None and row is not None)
    physical=(p[1],p[0])
    if reverse[physical]!={k}:return "physical_texture_alias",None
    rows=by_ptr.get((p[0],p[1],int(p[2])),[])
    if sum(r["class_id"]==28 and r["exportable"] and tx.traces.row_source(r)==k for r in rows)!=1:
        return "same_export_trace_unproved",None
    if k[0] not in staged:return "texture_owner_outside_staged",None
    return "trace_exact",p

def select(groups,slots,prior_four,limit=MAX_MATERIALS):
    need(1<=limit<=MAX_MATERIALS)
    result=[];textures=set();pixels=0
    # Prefer diversity of the two already observed keyword sets; stable order.
    ordered={g:sorted(rows,key=lambda r:(-slots[r["key"]],r["key"])) for g,rows in groups.items()}
    for rank in range(limit):
        for g in sorted(ordered):
            if len(result)>=limit:break
            for row in ordered[g]:
                k=row["key"]
                if k in prior_four or any(x[1]["key"]==k for x in result):continue
                new=set(row["texture_pixels"])-textures
                size=sum(row["texture_pixels"][t] for t in new)
                if len(textures|new)>MAX_TEST_TEXTURES or pixels+size>MAX_PIXELS:continue
                result.append((g,row));textures.update(new);pixels+=size;break
    return result,pixels,len(textures)

def inspect(project,w,t,key,matches,hits,stats,details,progress,*,pixel_ready_hook=None):
    history()
    source=details["source"];known=details["known_ordered"];exact=details["exact"]
    sets=list(dict.fromkeys(tuple(r[2]) for r in known));need(len(sets)==2)
    known_keys={r[0] for r in known}
    slots=Counter(k for _,row in hits.values() for _,k in row)
    same={k for k in exact if matches[k] in sets}
    need(len(same)==361 and sum(slots[k] for k in same)==32338)
    before={k for _,k in prior.choose(matches,exact,known,slots)}
    need(len(before)==4 and sum(slots[k] for k in before)==12263)
    new=same-known_keys;need(len(new)==356 and len(new)<=MATERIAL_LIMIT)
    staged={p.name for p in (source.a.original/"Raft_Data").iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    b=load(tx.ROOT/"b02.json");need(w["export_instance"]==b["export_instance"]==t["export_instance"])
    by_ptr,_,_=tx.traces.trace_indexes(w,b)
    out=Counter();materials={};texture_keys=set()
    progress["phase"]="screen_source_material_texture_edges"
    for mk in sorted(new):
        try:
            tree=source.obj(mk,"Material").read_typetree(check_read=False)
            env=scope.normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
            refs={source.resolve(mk[0],dict(m_FileID=f,m_PathID=p)) for (f,p),_ in env.values() if p}
            need(None not in refs and len(refs)<=24)
            materials[mk]=(tree,env,refs);texture_keys.update(refs)
            out["screen_material_source_readable"]+=1
        except Exception:
            out["screen_material_source_unproved"]+=1
    need(len(texture_keys)<=TEXTURE_LIMIT)
    progress.update(phase="screen_texture_trace",screen_distinct_texture_targets=len(texture_keys),screen_material_source_readable=out["screen_material_source_readable"])
    targets=inspect_texture_targets(w,texture_keys)
    progress.update(screen_texture_trace_rows_present=sum(info["row_count"]>0 for info,p,r in targets.values()),screen_texture_trace_rows_absent=sum(info["row_count"]==0 for info,p,r in targets.values()))
    rev=defaultdict(set)
    for r in w["objects"]:
        if r["class_id"]==28 and r["exportable"]:
            p=tx.traces.row_pointer(r);rev[(p[1],p[0])].add(tx.traces.row_source(r))
    trace={};states={}
    for k in sorted(texture_keys):
        state,p=texture_trace_state(k,targets,rev,by_ptr,staged)
        states[k]=state
        if p is not None:trace[(28,*k)]=p
    ix=tx.resources.file_index(project,{exact[k][1] for k in materials}|{p[1] for p in trace.values()})
    progress["phase"]="screen_authenticated_texture_storage"
    provider_cache={};pixel_counts={}
    for k in sorted(texture_keys):
        if states[k]!="trace_exact":continue
        p=trace[(28,*k)]
        if p[1] not in ix:states[k]="physical_texture_meta_missing";continue
        path,meta=ix[p[1]]
        if not (p[2]=="3" and p[0]==2800000 and path.suffix.lower()==".png"):
            states[k]="non_png_texture_storage_unproved";continue
        try:
            z=source.obj(k,"Texture2D").read_typetree(check_read=False)
            width,height=z["m_Width"],z["m_Height"]
            need(type(width) is type(height) is int and 0<width*height<=MAX_PIXELS)
            st=z.get("m_StreamData") or {}
            if st.get("size",0):
                name=Path(st["path"].replace(chr(92),"/")).name
                if name not in provider_cache:
                    try:scope.staged_stream(source,name);provider_cache[name]=True
                    except Exception:provider_cache[name]=False
                if not provider_cache[name]:states[k]="stream_provider_not_staged";continue
            pixel_counts[k]=width*height
            states[k]="staged_png_trace_and_source_ready"
        except Exception:states[k]="source_texture_metadata_unproved"
    for state in states.values():out["screen_unique_texture_"+state]+=1
    need(sum(out["screen_unique_texture_"+x] for x in set(states.values()))==len(texture_keys))
    progress["phase"]="screen_material_saved_values_and_texture_pointers"
    ready=defaultdict(list)
    for mk,(tree,env,refs) in materials.items():
        group=sets.index(matches[mk]);prefix="screen_previous_four_" if mk in before else "screen_other_new_"
        reasons=Counter(states[k] for k in refs)
        for reason,n in reasons.items():
            out["screen_material_texture_memberships_"+reason]+=n
            out[prefix+"texture_memberships_"+reason]+=n
        all_ready=bool(refs) and refs<=set(pixel_counts)
        if all_ready:out["screen_materials_all_texture_inputs_ready"]+=1
        try:
            fid,g,_=exact[mk];body=tx.resources.document(ix[g][0],fid,21)
            exp=scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
            m=tx.join.material_measure(tree,exp,typed,mk[0],g,source.resolve,trace,ix)
            cc=m["slot_counts"]
            numeric=all(v=="MATCH" for v in m["numeric_container_status"].values())
            edges=cc.get("missing_slots",0)==cc.get("extra_slots",0)==0 and cc.get("uv_exact",0)==len(env) and cc.get("null_exact",0)+cc.get("nonnull_pointer_uv_physical_exact",0)==len(env)
            good=numeric and edges and m["saved_keywords_exact"]
            out["screen_materials_numeric_values_exact"]+=numeric
            out["screen_materials_texture_edges_uv_exact"]+=edges
            out["screen_materials_saved_values_and_edges_exact"]+=good
            for c in ("missing_slots","extra_slots","uv_exact","null_exact","nonnull_pointer_uv_physical_exact","nonnull_pointer_uv_target_missing","texture_UV_transform_drift","null_texture_pointer_drift","texture_source_trace_unavailable","local_texture_pointer_drift","texture_pointer_drift","slot_unproved"):
                out["screen_material_slot_"+c]+=cc.get(c,0)
            out[prefix+"materials_saved_values_and_edges_exact"]+=good
            if good and all_ready:
                out["screen_materials_preflight_ready"]+=1;out["screen_preflight_ready_source_slots"]+=slots[mk]
                ready[group].append(dict(key=mk,texture_pixels={k:pixel_counts[k] for k in refs}))
        except Exception:
            out["screen_material_measurement_unproved"]+=1
    need(out["screen_material_source_readable"]+out["screen_material_source_unproved"]==len(new))
    chosen,pixels,ntex=select(ready,slots,before)
    out.update(screen_novel_pixel_test_materials=len(chosen),screen_novel_pixel_test_distinct_textures=ntex,screen_novel_pixel_budget=pixels)
    admitted=[]
    old_stream=source.stream;source.stream=lambda name:scope.staged_stream(source,name)
    try:
        for i,(group,row) in enumerate(chosen):
            progress.update(phase="screen_bounded_novel_pixel_semantics",screen_pixel_materials_completed=i)
            mk=row["key"]
            try:
                m=scope.material_scope(source,mk,exact[mk],w,b,project)
                out["screen_pixel_materials_inspected"]+=1
                out["screen_pixel_texture_memberships"]+=m["distinct_nonnull_textures"]
                out["screen_pixel_texture_memberships_exact"]+=m["texture_top_exact"]
                for c,n in m["texture_top_status"].items():out["screen_pixel_result_"+c]+=n
                if m["material_saved_values_and_texture_edges_exact"] and m["texture_top_exact"]==m["distinct_nonnull_textures"]:
                    out["screen_pixel_materials_all_exact"]+=1;out["screen_pixel_exact_source_slots"]+=slots[mk]
                    out[f"screen_group{group}_pixel_materials_all_exact"]+=1
                    admitted.append((group,mk,m))
            except Exception:out["screen_pixel_materials_unproved"]+=1
    finally:source.stream=old_stream
    need(out["screen_pixel_materials_inspected"]+out["screen_pixel_materials_unproved"]==len(chosen))
    need(out["screen_pixel_materials_all_exact"]<=out["screen_pixel_materials_inspected"]<=out["screen_materials_preflight_ready"])
    if pixel_ready_hook is not None:pixel_ready_hook(tuple(admitted))
    for c in ("screen_materials_preflight_ready","screen_preflight_ready_source_slots","screen_pixel_materials_all_exact","screen_pixel_exact_source_slots","screen_previous_four_materials_saved_values_and_edges_exact","screen_materials_all_texture_inputs_ready","screen_materials_saved_values_and_edges_exact"):out[c]+=0
    return dict(out,screen_new_materials=len(new),screen_distinct_texture_targets=len(texture_keys),screen_excluded_historical_materials=len(known_keys),screen_previous_failed_samples_excluded_from_pixel_retest=True,screen_new_providers_acquired=False,screen_material_readiness_only=True,screen_game_installation_admitted=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,full_game_fanout_verified=False,production_admitted=False,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);captured.update(census.observe(src,chosen,result,inspect));result["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True and captured["screen_material_readiness_only"])
        result.update(captured,status="OBSERVED_BOUNDED_COHORT_MATERIAL_TEXTURE_PREFLIGHT",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_COHORT_MATERIAL_TEXTURE_PREFLIGHT "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_budget_and_exclusion(self):
        a,b,c=[("m",i) for i in range(3)];x,y=("t",1),("t",2)
        groups={0:[dict(key=a,texture_pixels={x:20}),dict(key=b,texture_pixels={x:20})],1:[dict(key=c,texture_pixels={y:MAX_PIXELS})]}
        r,p,n=select(groups,Counter({a:9,b:8,c:10}),{a})
        self.assertEqual([(g,q["key"]) for g,q in r],[(0,b)])
        self.assertEqual((p,n),(20,1))
    def test_class28_trace_regression(self):
        a,b,c,d,e=[("fixture",i) for i in range(5)]
        g="1"*32;h="2"*32
        def row(k,guid,exportable=True,cls=28):
            return dict(class_id=cls,source=dict(owner=k[0],path_id=k[1]),export=dict(file_id=2800000,guid=guid,type=3),exportable=exportable,collection_type="AssetExportCollection")
        w=dict(objects=[row(a,g),row(b,h,False),row(c,g),row(c,h,False),row(d,g,cls=21)])
        keys={a,b,c,d,e}
        # Reproduce false absence under the previous class21/48-only join.
        old=tx.join.inspect_targets(w,{(28,*k) for k in keys})
        self.assertTrue(all(v[0]["classification"]=="absent" for v in old.values()))
        q=inspect_texture_targets(w,keys)
        self.assertEqual([q[(28,*k)][0]["classification"] for k in (a,b,c,d,e)],["exportable_physical_candidate","nonexportable_nonengine","ambiguous","absent","absent"])
        self.assertEqual(q[(28,*a)][1],(2800000,g,"3"))
    def test_trace_gap_not_proof(self):
        k=("a",1);targets={(28,*k):({"classification":"absent"},None,None)}
        self.assertEqual(texture_trace_state(k,targets,{}, {},set()),("outside_staged_absent",None))
        g="1"*32;targets[(28,*k)]=({"classification":"exportable_physical_candidate"},(2800000,g,"3"),{})
        self.assertEqual(texture_trace_state(k,targets,{(g,2800000):{k,("b",2)}},{},{"a"}),("physical_texture_alias",None))

if __name__=="__main__":raise SystemExit(main())

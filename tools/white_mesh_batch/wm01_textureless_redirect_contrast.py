"""Same-input A/B exporter contrast for exactly one textureless source Material.

The optional exporter bypass is activated only in B, after authenticating A's
historical redirect. All identities, selectors, logs and assets stay private.
Verify physical material closure, all 450 source consumer traces and the 13
exact external renderer pointers. Do not claim engine runtime or global export
byte parity; the exporter may assign fresh physical GUIDs.
"""
import argparse,json,os,shutil,subprocess,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_textureless_redirect_audit as audit
from tools.white_mesh_batch import wm01_redirect_exporter_patch as patch
from tools.white_mesh_batch import wm01_single_provider_export_contrast as single

dep=audit.dep;domain=audit.domain;census=audit.census;tx=audit.tx;need=audit.need;load=audit.load
STATUS="OBSERVED_WM01_TEXTURELESS_REDIRECT_CONTRAST"

def history():
    audit.history()
    p=load(Path("clients/WHITE_MESH/actual-48241802630.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48241802630,148090407739,"f3e8d4ae460a0e51e57200d572a0ba98967cc921","success",77,16))
    need(q["status"]==audit.STATUS and q["source_rehash_gate_passed"] and q["textureless_inventory_unchanged"])
    need((q["textureless_physical_closure_exact"],q["textureless_source_slots_exact"],q["textureless_unproved_materials"],q["textureless_unproved_source_slots"],q["redirect_distinct_source_material_aliases"],q["redirect_source_texture_slots"])==(15,40,1,13,2,9))
    need(q["redirect_classification"]=="engine_redirect" and q["redirect_renderer"]["exact_engine_reference_slots"]==13 and q["redirect_original_material_body_verified"] is q["game_runtime"] is False)

def trace_rows(w):
    groups=defaultdict(list)
    for r in w["objects"]:
        if r.get("class_id") not in (21,48):continue
        k=(r["class_id"],*tx.prior.graph.identity(r["source"]))
        info,ptr,_=tx.join.classify_target([r])
        # Physical GUID allocation may differ between independently produced
        # exports. Built-in pointers, collection type, anchor and kind may not.
        signature=(info["classification"],str(r.get("collection_type","")),r["exportable"],None if ptr is None else (ptr[0],ptr[1] if str(ptr[2])=="0" else None,str(ptr[2])))
        groups[k].append(signature)
    return {k:tuple(sorted(v,key=repr)) for k,v in groups.items()}

def verify_trace_delta(a,b,target):
    need(set(a)==set(b) and target in a and len(a[target])==len(b[target])==1)
    changed={k for k in a if a[k]!=b[k]}
    need(changed=={target})
    need(a[target][0][0]=="engine_redirect" and b[target][0][0]=="exportable_physical_candidate")
    return len(a)-1

def scalar_gate(source,export):
    fields=("m_Name","m_LightmapFlags","m_EnableInstancingVariants","m_DoubleSidedGI","m_CustomRenderQueue")
    need("m_Name" in source and all(k in export and source[k]==export[k] for k in fields if k in source))
    return sum(k in source for k in fields)

def inspect(a,o,source,project,w,t,key,matches,hits,details,names,flags,passes,projection,progress,*,recovered_hook=None):
    base=audit.inspect(source,project,w,t,key,matches,hits,details,names,flags,passes,projection,progress)
    need(base["textureless_physical_closure_exact"]==15 and base["redirect_distinct_source_material_aliases"]==2 and base["redirect_renderer"]["exact_engine_reference_slots"]==13)
    o.update(redirect_contrast_baseline_authenticated=True,redirect_contrast_baseline_exact_slots=13)
    missing_set=set(matches)-set(details["exact"]);need(len(missing_set)==1)
    missing=next(iter(missing_set));target=(21,*missing)
    info,ptr,_=details["targets"][target];need(info["classification"]=="engine_redirect" and ptr is not None)
    aliases=set()
    for r in w["objects"]:
        if r.get("class_id")!=21:continue
        try:
            if tx.prior.graph.pointer(r["export"])==ptr:aliases.add(tx.prior.graph.identity(r["source"]))
        except Exception:continue
    need(len(aliases)==2 and missing in aliases)
    other=next(iter(aliases-{missing}))
    tree,env,ts=dep.source_refs(source,missing);need(not ts and len(env)==9 and source.resolve(missing[0],tree["m_Shader"])==key)
    need(type(missing[0]) is str and bool(missing[0]) and "\0" not in missing[0] and type(missing[1]) is int and missing[1]!=0)
    snap=tx.transfer.inventory(project)
    before=single.folder_inventory(source.a.original/"Raft_Data",source.records)
    need(shutil.disk_usage(project).free>2*sum(v[0] for v in snap[0].values())+3*1024**3)
    root=tx.ROOT/"redirect-contrast";need(not root.exists());root.mkdir(mode=0o700)
    w2=root/"w1.json";b2=root/"b02.json";t2=root/"renderer.json";export=root/"export"
    e=os.environ.copy();need(patch.OWNER_ENV not in e and patch.PATH_ENV not in e)
    e.update({patch.OWNER_ENV:missing[0],patch.PATH_ENV:str(missing[1]),"DOTNET_PROCESSOR_COUNT":"2","RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE":"1","RAFT_PRIVATE_EXPORT_LINEAGE":str(w2.absolute()),"RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE":str(b2.absolute()),"RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE":str(t2.absolute())})
    progress["phase"]="exact_single_material_redirect_bypass_export"
    with (root/"export.log").open("xb") as log:
        rc=subprocess.run(["dotnet",str(a.tool),str(source.a.original),str(export)],env=e,stdout=log,stderr=subprocess.STDOUT,timeout=2400).returncode
    need(rc==0)
    ww,bb,tt=(load(p) for p in (w2,b2,t2));need(ww["export_instance"]==bb["export_instance"]==tt["export_instance"] and ww["export_instance"]!=w["export_instance"])
    tx.traces.trace_indexes(ww,bb)
    new_project=export/"ExportedProject";new_snap=tx.transfer.inventory(new_project)
    progress["phase"]="compare_material_shader_trace_population"
    n=verify_trace_delta(trace_rows(w),trace_rows(ww),target)
    new_targets=tx.join.inspect_targets(ww,{target,(21,*other),(48,*key)})
    other_info,other_ptr,_=new_targets[(21,*other)]
    need(other_info["classification"]=="engine_redirect" and other_ptr==ptr)
    info2,mp,_=new_targets[target]
    need(info2["classification"]=="exportable_physical_candidate" and mp is not None and mp[0]==2100000 and str(mp[2])=="2")
    o.update(redirect_contrast_only_target_trace_changed=True,redirect_contrast_other_material_shader_traces_unchanged=n,redirect_contrast_other_alias_unchanged=True)
    progress["phase"]="verify_exact_recovered_material_body"
    stats=Counter(matching_renderer_slots=34585);new_details={}
    census.export_audit(new_project,ww,tt,key,matches,hits,stats,progress,new_details)
    need(stats["material_export_body_exact"]==450 and stats["material_unique_export_trace"]==450 and stats["material_export_trace_unproved"]==0 and stats["renderer_slots_without_exact_material_export"]==0)
    need(new_details["exact"][missing]==mp and set(new_details["exact"])==set(matches))
    ix=tx.resources.file_index(new_project,{mp[1]});need(mp[1] in ix and ix[mp[1]][0].suffix.lower()==".mat")
    body=tx.resources.document(ix[mp[1]][0],mp[0],21)
    exp=dep.pre.scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
    m=tx.join.material_measure(tree,exp,typed,missing[0],mp[1],source.resolve,{},ix)
    edge,closed=dep.material_gate(m,env);need(edge and closed and m["slot_counts"].get("null_exact",0)==9)
    scalar=scalar_gate(tree,typed)
    o.update(redirect_contrast_exact_material_bodies=450,redirect_contrast_restored_material_body=True,redirect_contrast_exact_null_texture_slots=9,redirect_contrast_scalar_fields_exact=scalar,redirect_contrast_saved_values_keywords_uv_exact=True)
    progress["phase"]="verify_thirteen_exact_new_external_renderer_pointers"
    rr=audit.renderer_audit(new_project,tt,hits,missing,mp,strict_physical_kind=True)
    need(rr.get("exact_physical_reference_slots",0)==13 and rr.get("renderer_documents_read",0)==13)
    if recovered_hook is not None:
        extra=recovered_hook(new_project,ww,tt,matches,hits,new_details,progress)
        need(type(extra) is dict and not set(extra)&set(o));o.update(extra)
    need(tx.transfer.inventory(project)==snap and tx.transfer.inventory(new_project)==new_snap and single.folder_inventory(source.a.original/"Raft_Data",source.records)==before)
    o.update(redirect_contrast_renderer=rr,redirect_contrast_distinct_export_instances=True,redirect_contrast_both_exports_unchanged=True,redirect_contrast_same_input_rehashed=True,redirect_contrast_additional_providers_acquired=False,redirect_contrast_actual_game_verified=False,redirect_contrast_production_admitted=False)

def main(*,extra_history=None,recovered_hook=None,status=STATUS,marker="WM01_TEXTURELESS_REDIRECT_CONTRAST"):
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(census.observe(src,chosen,o,lambda *args:domain.inspect(*args,projection_hook=lambda *q:inspect(a,extra,*q,recovered_hook=recovered_hook))))
        o["phase"]="inherited_source_rehash";return base
    try:
        history()
        if extra_history is not None:extra_history()
        need(patch.OWNER_ENV not in os.environ and patch.PATH_ENV not in os.environ);tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["redirect_contrast_same_input_rehashed"])
        need(not set(extra)&set(captured))
        o.update(captured);o.update(extra);o.update(status=status,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print(marker+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==status else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_only_target_trace_delta(self):
        key=(21,"a",1);other=(21,"a",2)
        a={key:(("engine_redirect","redirect",False,(1,"x","0")),),other:(("engine_redirect","redirect",False,(1,"x","0")),)}
        b=dict(a);b[key]=(("exportable_physical_candidate","asset",True,(2100000,None,"2")),)
        self.assertEqual(verify_trace_delta(a,b,key),1)
        b[other]=b[key]
        with self.assertRaises(ValueError):verify_trace_delta(a,b,key)
    def test_scalar_mismatch(self):
        a={"m_Name":"fixture","m_CustomRenderQueue":-1}
        self.assertEqual(scalar_gate(a,dict(a)),2)
        with self.assertRaises(ValueError):scalar_gate(a,dict(a,m_CustomRenderQueue=2000))

if __name__=="__main__":raise SystemExit(main())

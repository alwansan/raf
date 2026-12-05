"""Aggregate-only expanded payload and unresolved trace diagnostics."""
import argparse,contextlib,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_missing_scene_resource_expansion as exp
from tools.gt_full_b46_native_arrays import flagged_scene_admission_boundary as boundary
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native

def need(ok,code):gate.need(ok,code)

def trace_rejection(v):
    # Fixed schema categories; never publish the actual invalid identifier.
    if type(v) is not dict:return "target_absent_or_not_mapping"
    if set(v)!={"file_id","guid","type"}:return "target_schema_drift"
    f,g,t=v["file_id"],v["guid"],v["type"]
    if type(f) is not int or not -(1<<63)<=f<(1<<63):return "target_fileid_invalid"
    if f==0:return "target_fileid_zero"
    if type(g) is not str or not gate.GUID.fullmatch(g.lower()):return "target_guid_invalid"
    if g.lower()==gate.ZERO:return "target_guid_zero"
    if type(t) is not int or t not in (2,3):return "target_type_not_asset"
    return "valid_target"

def rejection_rows(traces,bad):
    result={}
    for trace in traces:
        for row in trace["objects"]:
            cls=row.get("class_id")
            if cls not in {k[0] for k in bad}:continue
            try:key=(cls,*gate.trace_source(row.get("source")))
            except (TypeError,ValueError,KeyError):continue
            if key not in bad:continue
            need(key not in result,"payload_duplicate_bad_trace")
            result[key]=trace_rejection(row.get("export"))
    need(set(result)==bad,"payload_bad_trace_population")
    return result

def observed_pointer(row,maps,docs):
    origin=tuple(row["origin"])
    if origin not in maps or maps[origin] not in docs:return "origin_unproved",None
    g,fid=maps[origin];cls,body=docs[(g,fid)]
    if cls!=origin[0]:return "origin_class_drift",None
    try:
        field=exp.FIELDS[cls][1];rows=body[field] if cls==23 else [body[field]]
        if type(rows) is not list or len(rows)!=row["cardinality"]:return "slot_cardinality_drift",None
        p=rows[row["ordinal"]]
        if type(p) is dict and p.get("fileID")=="0" and set(p)=={"fileID"}:return "actual_null",None
        if type(p) is dict and p.get("guid","").lower() in boundary.BUILTINS:return "actual_builtin_pointer",None
        return "actual_nonnull_pointer",gate.doc_pointer(p,g)
    except (TypeError,ValueError,KeyError,IndexError,AttributeError):return "actual_pointer_unproved",None

def unresolved(plan,project,rt,mt,tt):
    edges=plan["origin_edges"];targets={tuple(k) for k in plan["targets"]}
    deps={tuple(k[1:]) for k in plan["direct_dependencies"]}
    requested=targets|deps|{tuple(row["origin"]) for row in edges}
    maps,bad,aliases=link.target_maps(((rt,{23,33,43}),(mt,{21,48}),(tt,{28,84,89,117,187})),requested)
    reasons=rejection_rows((rt,mt,tt),bad)
    byclass=defaultdict(Counter)
    for k,reason in reasons.items():byclass[str(k[0])][reason]+=1
    impacted=[r for r in edges if tuple(r["target"]) in bad or tuple(r["origin"]) in bad]
    from tools.gt_top_original_renderer.probe import actual_docs
    wanted=defaultdict(set)
    for row in impacted:
        key=tuple(row["origin"])
        if key in maps and key not in aliases:wanted[maps[key][0]].add(maps[key][1])
    docs=actual_docs(project,wanted)
    states=Counter();bytarget=defaultdict(set);ptrs=defaultdict(list)
    for row in impacted:
        state,ptr=observed_pointer(row,maps,docs)
        if ptr is None:states[state]+=1;continue
        ptrs[ptr].append(tuple(row["target"]));bytarget[tuple(row["target"])].add(ptr)
    registry=probe.file_index(project,{g for g,fid in ptrs})
    known_mapped=set(maps.values())
    for (g,fid),rows in ptrs.items():
        if g not in registry:state="actual_guid_not_exported"
        elif (g,fid) in known_mapped:state="actual_pointer_to_other_traced_object_unproved"
        else:
            try:
                raw=native.snapshot(registry[g][0],native.MAX_FILE)
                headers,_=boundary.split_documents(raw)
                state="actual_native_anchor_untraced" if fid in headers and not headers[fid][1] else "actual_native_anchor_absent_or_stripped"
            except (OSError,TypeError,ValueError,UnicodeError):state="actual_non_native_or_unproved_target"
        states[state]+=len(rows)
    need(sum(states.values())==len(impacted),"payload_bad_edge_partition")
    return dict(unproved_trace_counts_by_class={k:dict(v) for k,v in byclass.items()},unproved_trace_count=len(bad),impacted_renderer_links=len(impacted),actual_pointer_states=dict(states),distinct_actual_nonnull_targets=len(ptrs),original_targets_with_multiple_observed_actual_targets=sum(len(x)>1 for x in bytarget.values()),observed_actual_targets_shared_by_distinct_original_targets=sum(len(set(x))>1 for x in ptrs.values()),unproved_original_source_identity_repaired=False)

def run(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["source_targets"]==839 and prior["prior_selected_630_graph_exact"] is True,"payload_prior")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text())
    mt=json.loads((p/"expanded-w1-private.json").read_text())
    tt=json.loads((p/"expanded-texture-private.json").read_text())
    out["phase"]="trace_diagnostics"
    out["unresolved"]=unresolved(plan,project,rt,mt,tt)
    out["phase"]="payload_audit"
    out["payload"]=payload.audit(root,known,plan,project,rt,mt,tt)
    out.update(status="OBSERVED_EXPANDED_NATIVE_PAYLOAD_AUDIT",phase="complete",source_unchanged=True,original_full_scene_dependency_closure_verified=False,original_scene_import_verified=False)

class Controls(unittest.TestCase):
    def test_reason_categories(self):
        good=dict(file_id=21,guid="a"*32,type=2)
        self.assertEqual(trace_rejection(good),"valid_target")
        self.assertEqual(trace_rejection(dict(good,guid="0"*32)),"target_guid_zero")
        self.assertEqual(trace_rejection(dict(good,file_id=0)),"target_fileid_zero")
        self.assertEqual(trace_rejection(dict(good,type=0)),"target_type_not_asset")
        self.assertEqual(trace_rejection(None),"target_absent_or_not_mapping")
    def test_observed_not_identity(self):
        k=(23,"a",1);g="a"*32;h="b"*32
        r=dict(origin=list(k),ordinal=0,cardinality=1,target=[21,"b",2])
        docs={(g,1):(23,{"m_Materials":[{"fileID":"2","guid":h,"type":"2"}]})}
        self.assertEqual(observed_pointer(r,{k:(g,1)},docs),("actual_nonnull_pointer",(h,2)))
        docs[(g,1)][1]["m_Materials"]=[{"fileID":"0"}]
        self.assertEqual(observed_pointer(r,{k:(g,1)},docs),("actual_null",None))

def main():
    ap=argparse.ArgumentParser()
    for k in ("private","zip2","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_EXPANDED_NATIVE_PAYLOAD_AUDIT",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/"expanded-payload-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("payload_prior","payload_duplicate_bad_trace","payload_bad_trace_population","payload_bad_edge_partition","expanded_payload_instance","expanded_payload_source_hash","expanded_mesh_scope","expanded_mesh_partition","expanded_mesh_range_budget","expanded_mesh_provider_sha","expanded_material_scope","expanded_texture_scope","expanded_material_partition"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_EXPANDED_PAYLOAD "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

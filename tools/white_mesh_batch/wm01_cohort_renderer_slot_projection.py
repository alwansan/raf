"""Read-only exact-source cohort slot projection in current exported YAML.
No mutation, new providers, full renderer order or engine runtime claim.
Only bounded aggregate counts leave the runner.
"""
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_exact_source_shader_consumers as census

tx=census.tx;need=tx.need;load=tx.load;fanout=tx.fanout
CLASSES={v:int(k) for k,v in fanout.RENDERERS.items()}
MAX_TOTAL=2*1024**3
MAX_TARGET_FILES=4096
SAFE_CLASSES={"absent","ambiguous","invalid_exportable_flag","invalid_trace_pointer","engine_redirect","exportable_engine_pointer","nonexportable_nonengine","exportable_physical_candidate","unsupported_export_pointer"}

def history():
    census.history()
    p=load(Path("clients/WHITE_MESH/actual-48122897053.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48122897053,147678021186,"61b1db1e165c079978ae53267db10fc3d0a6a3ed","success",45))
    need(q["status"]=="OBSERVED_BOUNDED_EXACT_SOURCE_SHADER_CONSUMER_CENSUS" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["matching_source_materials"],q["material_export_body_exact"],q["matching_renderers"],q["matching_renderer_slots"],q["renderer_slots_without_exact_material_export"])==(450,449,31837,34585,13))
    need(not q["ordered_renderer_export_slots_verified"] and not q["full_game_fanout_verified"])

def project_slots(actual,expected,exact,owner):
    # Only cohort membership/position, not the ordering of noncohort materials.
    need(type(actual) is list and len(actual)<=fanout.MAX_SLOTS)
    reverse={(p[1],p[0]):k for k,p in exact.items()}
    need(len(reverse)==len(exact) and len({i for i,_ in expected})==len(expected))
    seen={};wrong_type=0;invalid=0
    for i,p in enumerate(actual):
        try:kind,key=fanout.pointer(p,owner)
        except Exception:invalid+=1;continue
        if kind in ("local","native","importer") and key in reverse:
            k=reverse[key];expected_type=exact[k][2]
            # A matching GUID/anchor with the wrong pointer kind is not exact.
            if (kind=="native" and expected_type=="2") or (kind=="importer" and expected_type=="3") or (kind=="local" and expected_type=="2" and key[0]==owner):seen[i]=k
            else:wrong_type+=1
        elif kind=="unsupported":invalid+=1
    expected_known={i:k for i,k in expected if k in exact}
    unknown={i:k for i,k in expected if k not in exact}
    matched=sum(seen.get(i)==k for i,k in expected_known.items())
    extras=sum(i not in expected_known or expected_known[i]!=k for i,k in seen.items())
    return dict(exact_slots=matched,mismatched_slots=len(expected_known)-matched,unproved_material_slots=len(unknown),unexpected_known_cohort_slots=extras,invalid_actual_slots=invalid,wrong_cohort_pointer_type_slots=wrong_type,projection_exact=matched==len(expected) and not extras and not invalid and not wrong_type)

def read_projection(raw,owner,requested,exact):
    need(raw.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"))
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text))
    need(0<len(heads)<=fanout.MAX_DOCS)
    seen=set();result={}
    for i,h in enumerate(heads):
        m=fanout.HEAD.fullmatch(h.group());need(m is not None)
        cls,fid=int(m[1]),fanout.integer(m[2]);need(fid!=0 and fid not in seen);seen.add(fid)
        if fid not in requested:continue
        want,slots=requested[fid]
        if cls!=want or m[3]:continue
        end=heads[i+1].start() if i+1<len(heads) else len(text)
        try:
            d=fanout.document(text[h.end():end],cls)
            result[fid]=project_slots(d["m_Materials"],slots,exact,owner)
        except Exception:continue
    return result

def prioritized_groups(groups,limit=MAX_TARGET_FILES):
    # Highest source slot coverage first, deterministic tie break, no identities published.
    need(0<limit<=MAX_TARGET_FILES)
    ordered=sorted(groups,key=lambda g:(-sum(len(v[1]) for v in groups[g].values()),g))
    return ordered[:limit],ordered[limit:]

def count_gap(out,reason,rows):
    out[reason+"_objects"]+=len(rows);out[reason+"_slots"]+=sum(len(v[1]) for v in rows.values())

def inspect(project,w,t,source_shader,matches,hits,stats,details,progress):
    history()
    need((len(matches),len(hits),stats["matching_renderer_slots"],len(details["exact"]))==(450,31837,34585,449))
    need(stats["renderer_slots_without_exact_material_export"]==13)
    exact=details["exact"];unproved=set(matches)-set(exact);need(len(unproved)==1)
    missing_key=next(iter(unproved));info,ptr,_=details["targets"][(21,*missing_key)]
    reason=info["classification"];need(reason in SAFE_CLASSES)
    if missing_key in details["physical"] and missing_key not in details["unique"]:reason="physical_material_alias"
    elif missing_key in details["unique"]:reason="material_body_unproved"
    elif reason=="exportable_physical_candidate":reason="unsupported_material_physical_pointer"
    progress.update(phase="cohort_renderer_trace_join",unproved_material_classification=reason)
    out=Counter();groups=defaultdict(dict)
    known={(CLASSES[cls],*k):slots for k,(cls,slots) in hits.items() if cls in CLASSES}
    out["unsupported_renderer_class_objects"]=len(hits)-len(known)
    out["unsupported_renderer_class_slots"]=sum(len(slots) for cls,slots in hits.values() if cls not in CLASSES)
    progress.update(phase="cohort_renderer_trace_lookup",supported_renderer_objects=len(known),unsupported_renderer_objects=len(hits)-len(known))
    rt,_=tx.prior.trace_targets(t,set(known))
    progress.update(phase="cohort_renderer_reverse_alias_index",candidate_renderer_trace_count=len(rt))
    # Also reject aliasing to *noncohort* source objects in renderer lineage.
    rev=defaultdict(set)
    for r in t["objects"]:
        try:
            key=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            p=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[p].add(key)
        except Exception:continue
    progress.update(phase="cohort_renderer_group_index")
    for k,slots in known.items():
        target=rt.get(k)
        if target is None or rev[target]!={k}:
            out["renderer_trace_unproved_objects"]+=1;out["renderer_trace_unproved_slots"]+=len(slots);continue
        owner,fid=target;need(fid not in groups[owner]);groups[owner][fid]=(k[0],slots)
    progress.update(phase="cohort_renderer_budget_plan",renderer_target_files=len(groups),renderer_trace_unproved_objects=out["renderer_trace_unproved_objects"])
    need(len(groups)<=len(known))
    selected,deferred=prioritized_groups(groups)
    for g in deferred:count_gap(out,"renderer_budget_deferred",groups[g])
    progress.update(phase="cohort_export_file_index",renderer_selected_files=len(selected),renderer_deferred_file_count=len(deferred))
    ix=tx.resources.file_index(project,set(selected));total=0
    progress.update(phase="cohort_export_yaml_projection")
    for g in selected:
        rows=groups[g]
        try:
            p=ix[g][0];need(p.suffix.lower() in (".unity",".prefab",".asset"))
            size=p.stat().st_size
            limit=tx.join.LIMIT if p.suffix.lower()==".unity" else fanout.MAX_FILE
            need(0<size<=limit)
            if size>MAX_TOTAL-total:
                count_gap(out,"renderer_budget_deferred",rows);continue
            # Limit the actual read to remaining budget even if the file grows.
            if size>fanout.MAX_FILE:
                reader,pinned_size=tx.join.safe_scene_reader(p);need(pinned_size==size and pinned_size<=MAX_TOTAL-total)
                raw=reader(p,min(fanout.MAX_FILE,MAX_TOTAL-total))
            else:raw=fanout.snapshot(p,min(fanout.MAX_FILE,MAX_TOTAL-total))
            need(len(raw)==size and len(raw)<=MAX_TOTAL-total)
            total+=len(raw)
        except Exception:
            count_gap(out,"renderer_file_unproved",rows);continue
        try:
            observed=read_projection(raw,g,rows,exact)
        except Exception:
            count_gap(out,"renderer_file_unproved",rows);continue
        out["renderer_files_read"]+=1
        for fid,(cls,slots) in rows.items():
            if fid not in observed:
                out["renderer_document_unproved_objects"]+=1;out["renderer_document_unproved_slots"]+=len(slots);continue
            q=observed[fid];out["renderer_documents_read"]+=1
            out["renderer_projection_exact_objects"]+=q["projection_exact"]
            for k in ("exact_slots","mismatched_slots","unproved_material_slots","unexpected_known_cohort_slots","invalid_actual_slots","wrong_cohort_pointer_type_slots"):out[k]+=q[k]
    need(total<=MAX_TOTAL)
    fields=("unsupported_renderer_class","renderer_trace_unproved","renderer_file_unproved","renderer_document_unproved","renderer_budget_deferred")
    progress.update(phase="cohort_projection_accounting",renderer_documents_read=out["renderer_documents_read"],exact_slots=out["exact_slots"],mismatched_slots=out["mismatched_slots"],renderer_budget_deferred_objects=out["renderer_budget_deferred_objects"])
    need(sum(out[k+"_objects"] for k in fields)+out["renderer_documents_read"]==len(hits))
    need(sum(out[k+"_slots"] for k in fields)+out["exact_slots"]+out["mismatched_slots"]+out["unproved_material_slots"]==stats["matching_renderer_slots"])
    need(out["renderer_projection_exact_objects"]<=out["renderer_documents_read"])
    keys=("renderer_files_read","renderer_documents_read","renderer_projection_exact_objects","exact_slots","mismatched_slots","unproved_material_slots","unexpected_known_cohort_slots","invalid_actual_slots","wrong_cohort_pointer_type_slots")
    return dict({k:out[k] for k in keys},**{k+"_"+v:out[k+"_"+v] for k in fields for v in ("objects","slots")},renderer_target_files=len(groups),renderer_selected_files=len(selected),renderer_deferred_file_count=len(deferred),renderer_yaml_bytes_read=total,unproved_material_classification=reason,unproved_material_source_slot_count=13,cohort_projection_only=True,all_renderer_order_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,full_game_fanout_verified=False,ordered_renderer_export_slots_verified=False,production_admitted=False,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(census.observe(src,chosen,result,inspect));result["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True and captured["cohort_projection_only"])
        result.update(captured,status="OBSERVED_BOUNDED_COHORT_RENDERER_SLOT_PROJECTION",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_COHORT_SLOT_PROJECTION "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_projection_order_and_unproved(self):
        a,b,c=("a",1),("b",2),("c",3);g="1"*32;h="2"*32;exact={a:(2100000,g,"2"),b:(2100000,h,"2")}
        p=lambda guid:dict(fileID="2100000",guid=guid,type="2")
        n=dict(fileID="0")
        q=project_slots([p(g),n,p(h)],[(0,a),(2,b)],exact,"owner")
        self.assertTrue(q["projection_exact"]);self.assertEqual(q["exact_slots"],2)
        q=project_slots([p(h),p(g),n],[(0,a),(2,b)],exact,"owner")
        self.assertEqual((q["exact_slots"],q["mismatched_slots"],q["unexpected_known_cohort_slots"]),(0,2,2))
        q=project_slots([p(g),n,p(h)],[(0,a),(2,c)],exact,"owner")
        self.assertFalse(q["projection_exact"]);self.assertEqual((q["exact_slots"],q["unproved_material_slots"],q["unexpected_known_cohort_slots"]),(1,1,1))
    def test_wrong_pointer_kind(self):
        k=("a",1);g="1"*32;exact={k:(2100000,g,"2")}
        q=project_slots([dict(fileID="2100000",guid=g,type="3")],[(0,k)],exact,"owner")
        self.assertEqual((q["exact_slots"],q["mismatched_slots"],q["wrong_cohort_pointer_type_slots"]),(0,1,1));self.assertFalse(q["projection_exact"])
        q=project_slots([dict(fileID="2100000")],[(0,k)],exact,g)
        self.assertTrue(q["projection_exact"])
    def test_deterministic_budget_and_deferred_accounting(self):
        groups={"b":{1:(23,[(0,("a",1))])},"c":{2:(23,[(0,("a",1)),(1,("b",2))])},"a":{3:(23,[(0,("b",2))])}}
        selected,deferred=prioritized_groups(groups,2);self.assertEqual((selected,deferred),(["c","a"],["b"]))
        out=Counter();count_gap(out,"renderer_budget_deferred",groups["b"]);self.assertEqual((out["renderer_budget_deferred_objects"],out["renderer_budget_deferred_slots"]),(1,1))
    def test_strict_documents(self):
        g="1"*32;k=("a",1);exact={k:(2100000,g,"2")};rows={7:(23,[(0,k)])}
        raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!23 &7\nMeshRenderer:\n  m_Materials:\n  - {fileID: 2100000, guid: "+g+", type: 2}\n").encode()
        self.assertTrue(read_projection(raw,"owner",rows,exact)[7]["projection_exact"])
        self.assertEqual(read_projection(raw.replace(b"&7",b"&8"),"owner",rows,exact),{})
        with self.assertRaises(ValueError):read_projection(raw+raw[raw.index(b"---"):],"owner",rows,exact)

if __name__=="__main__":raise SystemExit(main())

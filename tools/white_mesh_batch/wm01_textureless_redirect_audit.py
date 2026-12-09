"""Read-only audit of all sixteen textureless materials in the new saved sets.

Rejoin the one nonexportable engine redirect and its original renderer slots.
Never equate a built-in material pointer with the original saved material body.
No additional providers, reconstructed materials, Unity, or game execution.
"""
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_untested_saved_set_dependencies as dep

domain=dep.domain;census=dep.census;tx=dep.tx;need=dep.need;load=dep.load
fanout=tx.fanout
STATUS="OBSERVED_WM01_TEXTURELESS_REDIRECT_AUDIT"
CLASSES={v:int(k) for k,v in fanout.RENDERERS.items()}
MAX_TOTAL=256*1024**2
LABELS={"exact_engine_reference","engine_reference_mismatch","nonphysical_trace_reference","unproved_reference","invalid_actual_reference","exact_physical_reference","physical_reference_mismatch"}

def history():
    dep.history()
    p=load(Path("clients/WHITE_MESH/actual-48240324992.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48240324992,148085520986,"da21d62f49fbb6a60d5037debf56a57c08fa670d","success",74,16))
    need(q["status"]=="OBSERVED_WM01_RESIDUAL_THREE_MATERIAL_CLOSURE" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need(q["residual_three_material_closures_verified"] and q["residual_all_pixels_verified"])
    need((q["residual_textured_materials"],q["residual_textured_source_slots"],q["residual_baseline_textureless_physical_closure_count"],q["residual_baseline_textureless_source_slots"])==(3,18,2,12))
    a="new_"+dep.CATS[0]
    need((q[a+"_no_nonnull_texture_materials"],q[a+"_no_nonnull_texture_slots"],q[a+"_material_export_unproved"])==(14,41,1))
    need(q["game_runtime"] is q["residual_production_admitted"] is False)

def select(refs,cats,slots,exact):
    need(set(refs)<=set(cats))
    empty={k for k,v in refs.items() if not v}
    need((len(refs),sum(slots[k] for k in refs),len(empty),sum(slots[k] for k in empty))==(89,2247,16,53))
    groups=[{k for k in empty if cats[k]==c} for c in dep.CATS]
    need([len(s) for s in groups]==[14,0,2] and [sum(slots[k] for k in s) for s in groups]==[41,0,12])
    missing=set(refs)-set(exact)
    need(len(missing)==1 and missing<=groups[0] and sum(slots[k] for k in missing)==13)
    return empty,next(iter(missing))

def read_redirects(raw,owner,requested,ptr,*,strict_physical_kind=False):
    need(raw.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"))
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text));need(0<len(heads)<=fanout.MAX_DOCS)
    seen=set();out={}
    for i,h in enumerate(heads):
        m=fanout.HEAD.fullmatch(h.group());need(m is not None)
        cls,fid=int(m[1]),fanout.integer(m[2]);need(fid!=0 and fid not in seen);seen.add(fid)
        if fid not in requested:continue
        want,positions=requested[fid]
        if cls!=want or m[3]:continue
        end=heads[i+1].start() if i+1<len(heads) else len(text)
        try:
            d=fanout.document(text[h.end():end],cls)
            a=d["m_Materials"];need(type(a) is list and len(a)<=fanout.MAX_SLOTS)
            labels=[]
            for j in positions:
                label=tx.join.compare_pointer(a[j],owner,ptr) if j<len(a) else "missing_position"
                if strict_physical_kind and label=="exact_physical_reference":
                    kind,_=fanout.pointer(a[j],owner)
                    wanted={"2":"native","3":"importer"}.get(str(ptr[2]))
                    if kind!=wanted:label="physical_reference_mismatch"
                labels.append(label)
            need(set(labels)<=LABELS|{"missing_position"})
            out[fid]=Counter(labels)
        except Exception:continue
    return out

def renderer_audit(project,t,hits,missing,ptr,*,strict_physical_kind=False):
    targets={};out=Counter();total=0
    for k,(cls,row) in hits.items():
        positions=[j for j,mk in row if mk==missing]
        if not positions:continue
        need(len(set(positions))==len(positions) and all(type(j) is int and j>=0 for j in positions))
        out["source_renderer_objects"]+=1;out["source_slots"]+=len(positions)
        if cls not in CLASSES:out["unsupported_renderer_slots"]+=len(positions);continue
        targets[(CLASSES[cls],*k)]=positions
    need(out["source_slots"]==13)
    rt,_=tx.prior.trace_targets(t,set(targets))
    rev=defaultdict(set)
    for r in t["objects"]:
        try:
            key=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            p=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[p].add(key)
        except Exception:continue
    groups=defaultdict(dict)
    for k,positions in targets.items():
        target=rt.get(k)
        if target is None or rev[target]!={k}:out["trace_unproved_slots"]+=len(positions);continue
        owner,fid=target;need(fid not in groups[owner]);groups[owner][fid]=(k[0],positions)
    ix=tx.resources.file_index(project,set(groups))
    for owner,rows in sorted(groups.items()):
        count=sum(len(v[1]) for v in rows.values())
        try:
            p=ix[owner][0];need(p.suffix.lower() in (".unity",".prefab",".asset"))
            size=p.stat().st_size
            limit=tx.join.LIMIT if p.suffix.lower()==".unity" else fanout.MAX_FILE
            need(0<size<=limit)
            if size>MAX_TOTAL-total:out["budget_deferred_slots"]+=count;continue
            if size>fanout.MAX_FILE:
                reader,pinned=tx.join.safe_scene_reader(p);need(pinned==size and pinned<=MAX_TOTAL-total)
                raw=reader(p,min(fanout.MAX_FILE,MAX_TOTAL-total))
            else:raw=fanout.snapshot(p,min(fanout.MAX_FILE,MAX_TOTAL-total))
            need(len(raw)==size);total+=size
            observed=read_redirects(raw,owner,rows,ptr,strict_physical_kind=strict_physical_kind)
        except Exception:out["file_unproved_slots"]+=count;continue
        out["renderer_files_read"]+=1
        for fid,(_,positions) in rows.items():
            if fid not in observed:out["document_unproved_slots"]+=len(positions);continue
            need(sum(observed[fid].values())==len(positions));out["renderer_documents_read"]+=1
            for label,n in observed[fid].items():out[label+"_slots"]+=n
    need(total<=MAX_TOTAL)
    fields=[x+"_slots" for x in LABELS|{"missing_position"}]+["unsupported_renderer_slots","trace_unproved_slots","budget_deferred_slots","file_unproved_slots","document_unproved_slots"]
    need(sum(out[k] for k in fields)==13)
    return dict(out,renderer_yaml_bytes_read=total)

def inspect(source,project,w,t,key,matches,hits,details,names,flags,passes,projection,progress):
    known={tuple(r[2]) for r in details["known_ordered"]}
    new={k for k,s in matches.items() if s not in known}
    need(len(new)==89 and len(details["exact"])==449)
    slots=Counter(k for _,row in hits.values() for _,k in row)
    cats=dep.categories(matches,names,passes)
    refs={};trees={}
    progress["phase"]="textureless_exact_source_rejoin"
    for mk in sorted(new):
        tree,env,ts=dep.source_refs(source,mk);refs[mk]=ts
        if not ts:
            need(source.resolve(mk[0],tree["m_Shader"])==key)
            trees[mk]=(tree,env)
    exact=details["exact"];empty,missing=select(refs,cats,slots,exact)
    need(set(trees)==empty and set(matches)-set(exact)=={missing})
    info,ptr,row=details["targets"][(21,*missing)]
    need(info["classification"]=="engine_redirect" and info["row_count"]==1 and info["exportable_rows"]==0 and info["pointer_kind"]==0 and ptr is not None and row is not None)
    snap=tx.transfer.inventory(project)
    other=empty-{missing};ix=tx.resources.file_index(project,{exact[k][1] for k in other})
    counts=Counter()
    progress["phase"]="textureless_exact_saved_material_bodies"
    for mk in sorted(other):
        fid,g,_=exact[mk];tree,env=trees[mk]
        body=tx.resources.document(ix[g][0],fid,21)
        exp=dep.pre.scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
        m=tx.join.material_measure(tree,exp,typed,mk[0],g,source.resolve,{},ix)
        edge,closed=dep.material_gate(m,env)
        need(edge and closed and m["slot_counts"].get("null_exact",0)==len(env))
        counts["textureless_physical_closure_exact"]+=1;counts["textureless_source_slots_exact"]+=slots[mk]
    need((counts["textureless_physical_closure_exact"],counts["textureless_source_slots_exact"])==(15,40))
    # Count the source identities sharing the exact redirect, not merely its GUID.
    aliases=set()
    for r in w["objects"]:
        if r.get("class_id")!=21:continue
        try:
            if tx.prior.graph.pointer(r["export"])==ptr:aliases.add(tx.prior.graph.identity(r["source"]))
        except Exception:continue
    need(missing in aliases)
    progress["phase"]="textureless_redirect_renderer_slot_observation"
    r=renderer_audit(project,t,hits,missing,ptr)
    need(tx.transfer.inventory(project)==snap)
    return dict(counts,textureless_materials=16,textureless_source_slots=53,textureless_unproved_materials=1,textureless_unproved_source_slots=13,redirect_classification=info["classification"],redirect_collection_class=info["collection_class"],redirect_material_source_identity_exact=True,redirect_source_texture_slots=len(trees[missing][1]),redirect_distinct_source_material_aliases=len(aliases),redirect_original_material_body_verified=False,redirect_renderer={**r},textureless_inventory_unchanged=True,additional_providers_acquired=False,material_installation_admitted=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(census.observe(src,chosen,o,lambda *args:domain.inspect(*args,projection_hook=lambda *q:extra.update(inspect(*q)))))
        o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["textureless_inventory_unchanged"])
        # Some inherited fields deliberately have the same false flags.
        need(all(extra[k]==captured[k] for k in set(extra)&set(captured)))
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_TEXTURELESS_REDIRECT_AUDIT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_textureless_partition(self):
        refs={i:({1} if i>=16 else set()) for i in range(89)}
        cats={i:dep.CATS[0] if i<14 or i>=16 else dep.CATS[2] for i in refs}
        slots=Counter({0:13,1:28,14:12,16:2194})
        self.assertEqual(select(refs,cats,slots,set(refs)-{0}),(set(range(16)),0))
        with self.assertRaises(ValueError):select(refs,cats,slots,set(refs)-{16})
    def test_redirect_exact_and_wrong_and_missing_position(self):
        from scripts.verify_exported_material_texture_links import BUILTIN
        guid=sorted(BUILTIN)[0];ptr=(10303,guid,"0")
        raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!23 &7\nMeshRenderer:\n  m_Materials:\n  - {fileID: 10303, guid: "+guid+", type: 0}\n  - {fileID: 0}\n").encode()
        got=read_redirects(raw,"1"*32,{7:(23,[0,1,2])},ptr)[7]
        self.assertEqual(got["exact_engine_reference"],1)
        self.assertEqual(got["missing_position"],1)
        self.assertEqual(sum(got.values()),3)
        self.assertNotEqual(got.get("unproved_reference",0)+got.get("invalid_actual_reference",0),0)

if __name__=="__main__":raise SystemExit(main())

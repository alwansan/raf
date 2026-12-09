"""Same-export integration gate: one recovered Material plus expanded native
renderer lineage, all 34585 cohort positions and 450 exact material bodies.

Previous independent receipts are prerequisites, not proof of the unified
export. No texture provider expansion or shader/Unity/runtime admission.
"""
import json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_other_renderer_slot_closure as other
from tools.white_mesh_batch import wm01_textureless_redirect_contrast as redirect

prior=other.prior;tx=other.tx;need=other.need;load=other.load;fanout=other.fanout
STATUS="OBSERVED_WM01_UNIFIED_RENDERER_SLOT_CLOSURE"
CLASSES=other.CLASSES
MAX_TOTAL=512*1024**2
FIELDS=("exact_slots","mismatched_slots","unproved_material_slots","unexpected_known_cohort_slots","invalid_actual_slots","wrong_cohort_pointer_type_slots")
EXPECTED={23:(31719,34453),96:(3,3),137:(90,96),199:(25,33)}

def history():
    other.history()
    p=load(Path("clients/WHITE_MESH/actual-48245703214.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48245703214,148103518237,"5a2bcc89e7bf0a76a1fee4c60a44eafea9cde15e","success",87,16))
    need(q["status"]==other.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"] and q["other_renderer_inventory_unchanged"] and q["other_renderer_all_slots_closed"])
    need((q["other_renderer_exact_objects"],q["other_renderer_exact_slots"],q["other_renderer_mesh_unique_traces_preserved"])==(118,132,31719))
    rows=q["other_renderer_summary"]["classes"]
    need({CLASSES[x["renderer"]]:(x["exact_projection_objects"],x["exact_slots"]) for x in rows}=={k:v for k,v in EXPECTED.items() if k!=23})
    need(q["game_runtime"] is q["physical_phone"] is q["XAPK"] is False)

def complete(counts,expected=EXPECTED):
    need(set(counts)==set(expected))
    for k,(objects,slots) in expected.items():
        q=counts[k]
        need(q["source_objects"]==objects and q["source_slots"]==slots)
        need(q["documents_read"]<=objects and q["exact_projection_objects"]<=q["documents_read"])
        need(q["source_slots"]==sum(q[r+"_slots"] for r in other.REASONS)+q["exact_slots"]+q["mismatched_slots"]+q["unproved_material_slots"])
    return all(q["exact_projection_objects"]==expected[k][0] and q["exact_slots"]==expected[k][1] and not any(q[f] for f in FIELDS[1:]) and not any(q[r+"_slots"] for r in other.REASONS) for k,q in counts.items())

def inspect(project,w,t,matches,hits,details,progress):
    exact=details["exact"];need(w["export_instance"]==t["export_instance"] and len(matches)==len(exact)==450 and set(matches)==set(exact))
    need(len(hits)==31837 and sum(len(row) for _,row in hits.values())==34585)
    wanted={(CLASSES[cls],*k):row for k,(cls,row) in hits.items()}
    need(all(mk in exact for row in wanted.values() for _,mk in row))
    counts=defaultdict(Counter);groups=defaultdict(dict);total=0
    def add(k,label,n):counts[k[0]][label]+=n
    progress["phase"]="unified_same_export_renderer_trace_join"
    good,bad=other.trace_index(t,set(wanted))
    for k,row in wanted.items():
        add(k,"source_objects",1);add(k,"source_slots",len(row))
        if k in bad:add(k,bad[k]+"_slots",len(row));continue
        owner,fid=good[k];need(fid not in groups[owner]);groups[owner][fid]=(k,row)
        add(k,"unique_trace_objects",1);add(k,"unique_trace_slots",len(row))
    need({k:(q["source_objects"],q["source_slots"]) for k,q in counts.items()}==EXPECTED)
    snap=tx.transfer.inventory(project);ix=tx.resources.file_index(project,set(groups))
    selected,deferred=prior.prioritized_groups({g:{fid:(k[0],row) for fid,(k,row) in rows.items()} for g,rows in groups.items()})
    for owner in deferred:
        for k,row in groups[owner].values():add(k,"budget_deferred_slots",len(row))
    files=0
    progress["phase"]="unified_same_export_exact_material_positions"
    for owner in selected:
        rows=groups[owner]
        def gap(label):
            for k,row in rows.values():add(k,label+"_slots",len(row))
        try:
            p=ix[owner][0];need(p.suffix.lower() in (".unity",".prefab",".asset"))
            size=p.stat().st_size;limit=tx.join.LIMIT if p.suffix.lower()==".unity" else fanout.MAX_FILE
            need(0<size<=limit)
            if size>MAX_TOTAL-total:gap("budget_deferred");continue
            if size>fanout.MAX_FILE:
                read,n=tx.join.safe_scene_reader(p);need(n==size and n<=MAX_TOTAL-total)
                raw=read(p,min(fanout.MAX_FILE,MAX_TOTAL-total))
            else:raw=fanout.snapshot(p,min(fanout.MAX_FILE,MAX_TOTAL-total))
            need(len(raw)==size);total+=size
            observed=prior.read_projection(raw,owner,{fid:(k[0],row) for fid,(k,row) in rows.items()},exact)
        except Exception:gap("file_unproved");continue
        files+=1
        for fid,(k,row) in rows.items():
            if fid not in observed:add(k,"document_unproved_slots",len(row));continue
            q=observed[fid];add(k,"documents_read",1);add(k,"exact_projection_objects",int(q["projection_exact"]))
            for f in FIELDS:add(k,f,q[f])
    sums=Counter()
    for q in counts.values():sums.update(q)
    closed=complete(counts)
    need(total<=MAX_TOTAL and tx.transfer.inventory(project)==snap)
    classes={v:k for k,v in CLASSES.items()}
    return dict(unified_same_export_material_bodies=450,unified_source_renderers=31837,unified_source_slots=34585,unified_exact_renderers=sums["exact_projection_objects"],unified_exact_slots=sums["exact_slots"],unified_all_cohort_slots_closed=closed,unified_same_export=True,unified_inventory_unchanged=True,unified_yaml_files_read=files,unified_yaml_bytes_read=total,unified_classes=[dict(renderer=classes[c],**q) for c,q in sorted(counts.items())],unified_counts=dict(sums),unified_noncohort_order_verified=False,unified_full_game_fanout_verified=False,unified_full_texture_closure_verified=False,unified_game_runtime_verified=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_complete_and_missing(self):
        exp={23:(1,2)}
        q={23:Counter(source_objects=1,source_slots=2,documents_read=1,exact_projection_objects=1,exact_slots=2)}
        self.assertTrue(complete(q,exp))
        q[23].update(exact_slots=-1,mismatched_slots=1,exact_projection_objects=-1)
        self.assertFalse(complete(q,exp))
    def test_extra_wrong_pointer_not_closed(self):
        exp={23:(1,1)}
        q={23:Counter(source_objects=1,source_slots=1,documents_read=1,exact_projection_objects=0,exact_slots=1,unexpected_known_cohort_slots=1)}
        self.assertFalse(complete(q,exp))
    def test_unaccounted_slots_fail(self):
        with self.assertRaises(ValueError):complete({23:Counter(source_objects=1,source_slots=2,documents_read=1,exact_projection_objects=0,exact_slots=1)},{23:(1,2)})

if __name__=="__main__":raise SystemExit(redirect.main(extra_history=history,recovered_hook=inspect,status=STATUS,marker="WM01_UNIFIED_RENDERER_SLOT_CLOSURE"))

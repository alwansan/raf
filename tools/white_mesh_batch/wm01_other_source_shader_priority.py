"""Distinct source shader cohorts outside the completed WM01 450-material lane.
Rank only authenticated original class48 identities by observed source slot
reach, not shader name, export redirect, or assumed white defect. Read-only.
"""
import argparse,gc,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
import yaml
from tools.white_mesh_batch import wm01_exact_source_shader_consumers as census
from tools.white_mesh_batch import wm01_cohort_renderer_slot_projection as projection
from tools.white_mesh_batch import wm01_high_use_astc4_export_transfer as transfer
tx=census.tx;need=census.need;load=census.load
STATUS="OBSERVED_WM01_OTHER_SOURCE_SHADER_COHORT_PRIORITY"
TRACE_CLASSES=projection.SAFE_CLASSES
MAT_STATES=("exact","trace_unproved","body_unproved")
RENDERER_CLASSES=("MeshRenderer","SkinnedMeshRenderer","ParticleSystemRenderer","TrailRenderer","LineRenderer","SpriteRenderer")

def history():
    transfer.history()
    r=load(Path("clients/WHITE_MESH/actual-48278714564.json"));q=r["observation"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["authored_controls"],r["successful_steps"])==
         (48278714564,148215237139,"9a56dc78703a220c5efb52a7b3b3807cfb675465","success",155,26))
    need(r["cleanup_success"] and q["status"]==transfer.STATUS and q["exact_rollback"] and q["other_assets_unchanged"] and q["standalone_consumer_multiset_exact"])
    need((q["protected_export_assets"],q["bounded_standalone_texenv_slots"],q["original_normal_consumer_slots"])==(29308,7454,1))
    p=load(Path("clients/WHITE_MESH/actual-48128770565.json"));a=p["observation"]
    need(p["conclusion"]=="success" and a["status"]=="OBSERVED_BOUNDED_COHORT_RENDERER_SLOT_PROJECTION" and a["source_rehash_gate_passed"])
    need((a["materials_scanned"],a["matching_source_materials"],a["different_source_shader_materials"],a["material_shader_outside_staged"],a["matching_renderer_slots"],a["other_renderer_slots"])==(1173,450,707,16,34585,20931))
    return a

def partition(materials,weights):
    # material values are (source status, exact source shader key, keywords).
    need(set(weights)<=set(materials) and all(type(v) is int and v>=0 for v in weights.values()))
    groups=defaultdict(list);totals=Counter()
    for k,(status,key,kw) in materials.items():
        need(status in ("resolved","outside_staged","unresolved","null","schema_unresolved"))
        totals[status+"_materials"]+=1;totals[status+"_slots"]+=weights.get(k,0)
        if status=="resolved":
            need(key is not None);groups[key].append(k)
    need(sum(totals[s+"_materials"] for s in ("resolved","outside_staged","unresolved","null","schema_unresolved"))==len(materials))
    return groups,totals

def rank(groups,weights,mesh,states,shader_states):
    need(set(groups)==set(shader_states) and set(states)==set(k for rows in groups.values() for k in rows))
    need(all(s in MAT_STATES for s in states.values()))
    rows=[]
    # Rank independent source groups even if their engine export pointers alias.
    for key,keys in groups.items():
        need(keys and len(set(keys))==len(keys))
        status,alias=shader_states[key];need(status in TRACE_CLASSES and type(alias) is int and alias>=0)
        row=dict(materials=len(keys),source_slots=sum(weights.get(k,0) for k in keys),
                 mesh_renderer_slots=sum(mesh.get(k,0) for k in keys),shader_export_class=status,
                 shader_export_pointer_source_group_count=alias,
                 exact_material_bodies=sum(states[k]=="exact" for k in keys),
                 exact_material_source_slots=sum(weights.get(k,0) for k in keys if states[k]=="exact"),
                 exact_material_mesh_slots=sum(mesh.get(k,0) for k in keys if states[k]=="exact"),
                 unproved_trace_materials=sum(states[k]=="trace_unproved" for k in keys),
                 unproved_body_materials=sum(states[k]=="body_unproved" for k in keys))
        need(row["mesh_renderer_slots"]<=row["source_slots"] and row["exact_material_mesh_slots"]<=row["exact_material_source_slots"]<=row["source_slots"])
        need(row["exact_material_bodies"]+row["unproved_trace_materials"]+row["unproved_body_materials"]==len(keys))
        rows.append((key,row))
    rows.sort(key=lambda x:(-x[1]["source_slots"],-x[1]["mesh_renderer_slots"],-x[1]["materials"],x[0]))
    return [dict(rank=i+1,**row) for i,(_,row) in enumerate(rows)]

def scan(src,staged,target,matches,hits,stats,progress):
    materials={};weights=Counter();mesh=Counter();counts=Counter();classes=Counter()
    progress["phase"]="other_shader_material_scan"
    for owner in sorted(staged):
        f=src.file(owner)
        for pid,obj in f.objects.items():
            if obj.type.name!="Material":continue
            k=(owner,pid);need(k not in materials and len(materials)<50000)
            try:
                tree=obj.read_typetree(check_read=False)
                status,key=census.classify_pointer(src,owner,tree["m_Shader"],staged)
            except Exception:status,key="schema_unresolved",None
            kw=None
            if status=="resolved":
                try:kw=tuple(sorted(census.bridge.graph.keywords(tree)))
                except Exception:pass
            materials[k]=(status,key,kw)
        src.cache.pop(owner,None);del f;gc.collect()
    groups,_=partition(materials,weights)
    need(len(materials)==1173 and set(groups[target])==set(matches)
         and all(materials[k][2]==v for k,v in matches.items()))
    need(sum(len(v) for k,v in groups.items() if k!=target)==707 and sum(v[0]=="outside_staged" for v in materials.values())==16)
    progress["phase"]="other_shader_ordered_source_renderer_scan"
    target_seen=set()
    for owner in sorted(staged):
        f=src.file(owner)
        for pid,obj in f.objects.items():
            cls=obj.type.name
            if not cls.endswith("Renderer"):continue
            counts["renderers"]+=1;need(counts["renderers"]<=250000)
            try:
                m=obj.read_typetree(check_read=False)["m_Materials"];need(type(m) is list and len(m)<=4096)
            except Exception:counts["schema_unresolved"]+=1;continue
            row=[]
            for i,p in enumerate(m):
                counts["slots"]+=1;need(counts["slots"]<=1000000)
                try:status,k=census.classify_pointer(src,owner,p,staged)
                except Exception:status,k="unresolved",None
                if status=="resolved" and k not in materials:status="unresolved"
                if status!="resolved":counts[status]+=1;continue
                weights[k]+=1
                if cls=="MeshRenderer":mesh[k]+=1
                if k in matches:row.append((i,k));counts["target"]+=1
                else:
                    counts["other"]+=1
                    classes[cls if cls in RENDERER_CLASSES else "other"]+=1
            if row:
                identity=(owner,pid);need(identity not in target_seen and hits[identity]==(cls,row));target_seen.add(identity)
        src.cache.pop(owner,None);del f;gc.collect()
    need(target_seen==set(hits))
    need((counts["renderers"],counts["slots"],counts["schema_unresolved"],counts["target"],counts["other"])==
         (stats["renderers_scanned"],stats["renderer_slots_scanned"],stats["renderer_schema_unresolved"],34585,20931))
    need(all(counts[k]==stats.get("renderer_slot_"+k,0) for k in ("null","unresolved","outside_staged")))
    need(sum(weights.values())==counts["target"]+counts["other"] and sum(classes.values())==counts["other"])
    return materials,weights,mesh,classes

def inspect(project,w,t,target,matches,hits,stats,details,progress,*,rows_out):
    historical=history();src=details["source"];folder=src.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in src.records and not p.name.endswith((".resS",".resource"))}
    need(len(staged)==16 and len(matches)==450 and len(hits)==31837)
    snap=tx.transfer.inventory(project)
    materials,weights,mesh,classes=scan(src,staged,target,matches,hits,stats,progress)
    groups,totals=partition(materials,weights);other={k:v for k,v in groups.items() if k!=target}
    need(0<len(other)<=707 and totals["resolved_materials"]==1157)
    # Never equate a shared exported engine pointer to an original shader.
    # Require each resolved source shader actually be a readable class48.
    progress["phase"]="other_shader_original_class48_identity"
    raw=Counter()
    for k in groups:
        obj=src.obj(k,"Shader");data=obj.get_raw_data();need(0<len(data)<=128*1024**2);raw[transfer.sha(data)]+=1
    progress["phase"]="other_shader_same_export_trace"
    other_keys={k for v in other.values() for k in v}
    targets=tx.join.inspect_targets(w,{(48,*k) for k in groups}|{(21,*k) for k in other_keys})
    ptrs={k:targets[(48,*k)][1] for k in groups}
    aliases=Counter(tuple(p) for p in ptrs.values() if p is not None)
    shaders={k:(targets[(48,*k)][0]["classification"],aliases[tuple(ptrs[k])] if ptrs[k] is not None else 0) for k in other}
    need(all(s in TRACE_CLASSES for s,_ in shaders.values()))
    reverse=defaultdict(set)
    for row in w["objects"]:
        if row["class_id"]==21 and row["exportable"]:
            p=tx.traces.row_pointer(row);reverse[p[:2]].add(tx.traces.row_source(row))
    physical={}
    for k in other_keys:
        info,p,_=targets[(21,*k)]
        if info["classification"]=="exportable_physical_candidate" and p is not None and p[0]==2100000 and str(p[2]) in ("2","3") and reverse[p[:2]]=={k}:physical[k]=p
    ix=tx.resources.file_index(project,{p[1] for p in physical.values()})
    states={k:"trace_unproved" for k in other_keys}
    progress["phase"]="other_shader_exact_material_body_and_pointer"
    for k,p in physical.items():
        states[k]="body_unproved"
        try:
            status,sk,kw=materials[k];need(status=="resolved" and sk in other and kw is not None and ptrs[sk] is not None and p[1] in ix)
            asset=ix[p[1]][0];need(asset.is_file() and not asset.is_symlink() and 0<asset.stat().st_size<=8*1024*1024)
            data=asset.read_bytes();fid,typed=tx.selective.material_body(data)
            need(fid==p[0] and tuple(sorted(census.bridge.graph.keywords(typed)))==kw)
            body=yaml.load(tx.resources.document(asset,fid,21),Loader=tx.fanout.UniqueLoader)
            need(set(body)=={"Material"} and tx.join.compare_pointer(body["Material"]["m_Shader"],p[1],ptrs[sk]) in ("exact_engine_reference","exact_physical_reference"))
            need(asset.read_bytes()==data);states[k]="exact"
        except Exception:continue
    rows=rank(other,weights,mesh,states,shaders)
    need(sum(x["materials"] for x in rows)==707 and sum(x["source_slots"] for x in rows)==totals["resolved_slots"]-34585)
    outside=totals["outside_staged_slots"];unresolved=sum(totals[s+"_slots"] for s in ("null","unresolved","schema_unresolved"))
    need(sum(x["source_slots"] for x in rows)+outside+unresolved==20931)
    need(tx.transfer.inventory(project)==snap)
    rows_out.extend(rows)
    return dict(other_shader_distinct_source_identities=len(other),other_shader_exact_class48_count=len(other),
                other_shader_distinct_source_payload_hashes=len(raw),other_shader_hash_population_includes_wm01=True,
                other_shader_ranked_materials=707,other_shader_ranked_slots=sum(x["source_slots"] for x in rows),
                other_shader_outside_staged_materials=16,other_shader_outside_staged_slots=outside,
                other_shader_unresolved_material_slots=unresolved,other_shader_other_slots_reconciled=20931,
                other_shader_exact_material_bodies=sum(x["exact_material_bodies"] for x in rows),
                other_shader_exact_material_source_slots=sum(x["exact_material_source_slots"] for x in rows),
                other_shader_engine_redirect_groups=sum(x["shader_export_class"]=="engine_redirect" for x in rows),
                other_shader_engine_redirect_slots=sum(x["source_slots"] for x in rows if x["shader_export_class"]=="engine_redirect"),
                other_shader_read_only_inventory_exact=True,other_shader_additional_provider_acquired=False,
                other_shader_actual_white_defect_count_verified=False,other_shader_production_admitted=False,
                other_shader_ordered_export_renderer_slots_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,
             production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};rows=[]
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return inspect(*args,rows_out=rows)
        captured.update(census.observe(src,chosen,out,audit));out["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["other_shader_read_only_inventory_exact"]
             and len(rows)==captured["other_shader_distinct_source_identities"])
        out.update(captured,status=STATUS,phase="complete",source_rehash_gate_passed=True,ranked_source_shader_groups=rows)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n");print("WM01_OTHER_SOURCE_SHADER_PRIORITY "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_partition(self):
        m={1:("resolved",("a",1),()),2:("resolved",("b",2),()),3:("outside_staged",("c",3),None),4:("unresolved",None,None)}
        g,t=partition(m,{1:8,2:2,3:5,4:1})
        self.assertEqual(g,{("a",1):[1],("b",2):[2]})
        self.assertEqual((t["resolved_slots"],t["outside_staged_slots"],t["unresolved_slots"]),(10,5,1))
        with self.assertRaises(ValueError):partition(m,{5:1})
    def test_same_redirect_not_same_source(self):
        a,b=("a",1),("b",2)
        rows=rank({a:[1,2],b:[3]},{1:5,2:0,3:7},{1:5,3:6},{1:"exact",2:"body_unproved",3:"trace_unproved"},{a:("engine_redirect",2),b:("engine_redirect",2)})
        self.assertEqual([(x["rank"],x["source_slots"],x["exact_material_bodies"]) for x in rows],[(1,7,0),(2,5,1)])
        self.assertEqual(sum(x["materials"] for x in rows),3)
        self.assertTrue(all(x["shader_export_pointer_source_group_count"]==2 for x in rows))
    def test_no_silent_material_loss(self):
        a=("a",1)
        with self.assertRaises(ValueError):rank({a:[1,2]},{1:3},{1:3},{1:"exact"},{a:("engine_redirect",1)})
        with self.assertRaises(ValueError):rank({a:[1]},{1:1},{1:2},{1:"exact"},{a:("engine_redirect",1)})

if __name__=="__main__":raise SystemExit(main())

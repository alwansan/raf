#!/usr/bin/env python3
"""Rank historical post23 residual name groups by authenticated source weights.

This is a CANDIDATE queue, not current postrestorer state or GUID identity.
Historical name digests aggregate 37 GUIDs into 35 groups. Never collapse a
duplicate source name into a chosen object or promote an anonymous topology
match into an export identity. No original identifiers or payloads leave CI.
"""
import argparse,contextlib,gc,hashlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_p05_original_renderer_shader_fanout as fan
from scripts import gt_p05_full_original_shader_program_census as census
from scripts import gt_p03_shader_dependency_graph as dep
from scripts.gt_p05_original_renderer_shader_fanout import SCENES,SIX_SCENES,RENDERER_CLASSES

FAN=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-all-original-renderer-shader-fanout-actual-49074567054.json")
RAW=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-weighted-same-export-shader-priority-actual-49075483588.json")
HIST=Path("clients/GT/sessions/20261126-complete-handoff/evidence/actions/43929698985/14264742322/")
QUALITY="gt-twentythree-shader-postrestore-quality.json"
SUMMARY="gt-twentythree-shader-postrestore-summary-safe.json"
def need(ok,code):
    if not ok:raise ValueError(code)
def admission():
    prior=fan.admitted(FAN,49074567054)
    raw=fan.admitted(RAW,49075483588)
    need(raw["actual_raw_yaml_shader_states"]=={"custom_dummy":786,"engine_pointer_unverified":750} and len(raw["anonymous_raw_dummy_shader_priority"])==64 and raw["exact_source_trace_yaml_documents"]==1536,"raw_scope")
    prov=json.loads((HIST/"artifact-provenance.json").read_text())
    need(prov["run"]==43929698985 and prov["artifact"]==14264742322,"historical_provenance")
    docs={}
    for name,expected in ((QUALITY,"af9e31c8248251652595fa47b887fa8bce7dd9a9940eefb254d8c21b88ed910d"),(SUMMARY,"f19fc3c1ae587c0474b21fe9348f3d4690f60e0df547296383a0cfdc0e8195d4")):
        p=HIST/name;data=p.read_bytes()
        matches=[x for x in prov["members"] if x["path"]==p.as_posix()]
        need(len(matches)==1 and matches[0]["bytes"]==len(data) and matches[0]["sha256"]==expected==hashlib.sha256(data).hexdigest(),"historical_member_digest")
        docs[name]=json.loads(data)
    q=docs[QUALITY];t=docs[SUMMARY];c=q["counts"];d=q["dummy_shader_material_counts_by_name_digest"]
    need(q["status"]=="NATIVE_MATERIAL_SHADER_PROGRAM_AUDIT_ONLY" and c["material_documents"]==1536 and c["material_docs_using_dummy_Shader"]==98 and c["distinct_dummy_Shader_targets_referenced"]==37 and c["material_docs_using_non_dummy_Shader"]==688,"historical_scope")
    need(t["post23_dummy_custom_material_documents"]==98 and t["post23_original_dummy_Shader_GUID_targets_remaining"]==37 and t["source_authentic_original_Shader48_same_export_GUID_verified"] and t["all_original_Material_meta_and_YAML_sha256_unchanged"],"historical_summary")
    need(len(d)==35 and sum(d.values())==98 and all(re.fullmatch("[0-9a-f]{64}",k) and type(v) is int and v>0 for k,v in d.items()),"historical_name_groups")
    return prior,raw,d
FIELDS=("source_material_documents","scene_slots","all_owner_slots","scene_renderers","all_owner_renderers","used_source_material_documents","source_passes","source_stage_slots","source_program_state")
def shape(q):return tuple(q[k] for k in FIELDS)
def source_weights(renderers,tables,materials,extra,shader_of,rows):
    mat=Counter(sh for sh in shader_of.values() if sh is not None)
    scene=Counter();total=Counter();sr=defaultdict(set);ar=defaultdict(set);used=defaultdict(set)
    for key,(_,slots,_) in renderers.items():
        if slots is None:continue
        for raw in slots:
            mk,code=fan.material_target(key[0],raw,tables,materials,extra)
            if code!="original_material" or shader_of[mk] is None:continue
            sh=shader_of[mk];total[sh]+=1;ar[sh].add(key);used[sh].add(mk)
            if key[0] in SCENES:scene[sh]+=1;sr[sh].add(key)
    need(sum(scene.values())==191116 and sum(total.values())==194292 and sum(mat.values())==1542,"source_weight_replay")
    result={}
    for sh,r in rows.items():
        o=r.get("observation",{})
        result[sh]=dict(source_material_documents=mat[sh],scene_slots=scene[sh],all_owner_slots=total[sh],scene_renderers=len(sr[sh]),all_owner_renderers=len(ar[sh]),used_source_material_documents=len(used[sh]),source_passes=o.get("passes",0),source_stage_slots=sum(o.get("stage_counts",{}).values()),source_program_state=r["status"])
    return result
def classify(groups,names,source,raw):
    byname=defaultdict(list)
    for k,n in names.items():
        byname[hashlib.sha256(n.encode("utf-8")).hexdigest()].append(k)
    shapes=Counter(shape(x) for x in raw)
    rows=[];c=Counter();m=Counter()
    for dig,n in groups.items():
        keys=byname[dig]
        if len(keys)!=1:
            state="no_original_name_match" if not keys else "ambiguous_original_name_group"
            row=dict(historical_material_documents=n,original_name_candidates=len(keys),state=state)
        else:
            k=keys[0];x=source[k];matches=shapes[shape(x)]
            state=("unique_name_weight_and_raw_shape_candidate" if n==x["source_material_documents"] and matches==1 else "unique_name_other_weight_or_shape")
            row=dict(historical_material_documents=n,original_name_candidates=1,state=state,anonymous_raw_shape_matches=matches,**x)
        rows.append(row);c[state]+=1;m[state]+=n
    rows.sort(key=lambda r:(-r.get("scene_slots",-1),-r.get("all_owner_slots",-1),-r["historical_material_documents"],r["state"],r["original_name_candidates"],r.get("source_stage_slots",0)))
    need(sum(c.values())==len(groups) and sum(m.values())==sum(groups.values()),"group_partition")
    return dict(name_group_states=dict(c),historical_material_weights_by_state=dict(m),anonymous_priority=rows)
def selftest():
    admission()
    def d(n):return hashlib.sha256(n.encode()).hexdigest()
    x=dict(zip(FIELDS,(2,7,8,3,4,2,1,3,"all_serialized_slots_linked")))
    names={1:"A",2:"B",3:"B",4:"D"}
    q=classify({d("A"):2,d("B"):3,d("C"):1,d("D"):5},names,{k:x for k in names},[x])
    assert q["name_group_states"]=={"unique_name_weight_and_raw_shape_candidate":1,"ambiguous_original_name_group":1,"no_original_name_match":1,"unique_name_other_weight_or_shape":1}
    assert q["historical_material_weights_by_state"]=={"unique_name_weight_and_raw_shape_candidate":2,"ambiguous_original_name_group":3,"no_original_name_match":1,"unique_name_other_weight_or_shape":5}
    assert classify({d("A"):2},{1:"A"},{1:x},[x,x])["name_group_states"]=={"unique_name_other_weight_or_shape":1}
    print("GT_P05_POST23_RESIDUAL_CONTROLS_PASS")
def actual(a):
    import UnityPy
    prior,raw,groups=admission()
    replay={"status":"INCONCLUSIVE","phase":"admission"};dep.actual(a,replay)
    need(replay==census.admission(),"source_graph_replay")
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    rows={};metas={};tables={};types={};materials={};arrays=set();renderers={};extra_materials=set();other_renderer_headers=Counter()
    owners=sorted(set(dep.OWNERS)|set(dep.SUPPLEMENTAL))
    need(len(owners)==85 and SCENES<=set(dep.OWNERS) and set(SIX_SCENES)<=SCENES,"scene_scope")
    for o in owners:
        path=root/o;need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:],"owner_pin")
        env=UnityPy.load(str(path));tables[o]=[r.path for r in env.file.externals]
        if o in dep.SUPPLEMENTAL:types[o]={pid:obj.type.name for pid,obj in env.file.objects.items()}
        for pid,obj in env.file.objects.items():
            k=(o,pid);kind=obj.type.name
            if kind=="Shader":
                t=obj.read_typetree();metas[k]=dep.shader_meta(t);rows[k],_=census.inventory_shader(t)
            elif kind=="Material":
                if o in dep.OWNERS:
                    t=obj.read_typetree(check_read=False);materials[k]=(dep.typed_pointer(t["m_Shader"]),dep.normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
                else:extra_materials.add(k)
            elif kind=="Texture2DArray" and o in dep.OWNERS:arrays.add(k)
            elif o in dep.OWNERS and kind in RENDERER_CLASSES:
                try:t=obj.read_typetree(check_read=False)
                except Exception:renderers[k]=(kind,None,"typetree_unreadable");continue
                v=t.get("m_Materials") if type(t) is dict else None
                if type(v) is not list:renderers[k]=(kind,None,"material_array_schema_unknown");continue
                need(len(v)<=4096,"renderer_slot_budget")
                renderers[k]=(kind,v,"decoded_nonempty" if v else "decoded_empty")
            elif o in dep.OWNERS and kind.endswith("Renderer"):
                # Outside the established six-class witness; no scope promotion.
                other_renderer_headers["scene" if o in SCENES else "non_scene"]+=1
        del env;gc.collect()
    known=set(rows);need((len(known),len(materials),len(arrays))==(225,1556,9),"source_population")
    edges={k:{v for p in metas[k]["ptrs"] if (v:=census.source_target(k[0],p,tables,types,known)) is not None} for k in known}
    need(sum(map(len,edges.values()))==116,"graph_scope")
    shader_of={};weights=Counter();aw=Counter()
    for k,(ptr,texenv) in materials.items():
        sh=census.source_target(k[0],ptr,tables,types,known);shader_of[k]=sh
        if sh is not None:weights[sh]+=1
        n=sum(dep.resolve(k[0],p,tables)[0] in arrays for p,_ in texenv.values())
        if n:need(sh is not None,"array_root_missing");aw[sh]+=n
    need(sum(weights.values())==1542 and len(shader_of)==1556 and sum(aw.values())==28,"material_population")
    need(fan.join(renderers,tables,materials,extra_materials,shader_of,rows,edges)==prior["scopes"],"source_fanout_replay")
    result=classify(groups,{k:v["name"] for k,v in metas.items()},source_weights(renderers,tables,materials,extra_materials,shader_of,rows),raw["anonymous_raw_dummy_shader_priority"])
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P05_HISTORICAL_POST23_WEIGHTED_RESIDUAL_CANDIDATES",historical_run=43929698985,historical_artifact=14264742322,
        historical_dummy_materials=98,historical_dummy_guids=37,historical_name_digest_groups=35,historical_member_sha_verified=True,source_graph_replay_exact=True,source_fanout_replay_exact=True,
        original_source_unchanged=True,original_shader_objects=225,source_only=True,**result,current_postrestorer_recount_verified=False,
        same_export_residual_guid_identity_verified=False,name_digest_or_anonymous_shape_promoted=False,shader_program_android_equivalence_verified=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-post23-weighted-residual-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_POST23_RESIDUAL_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"raw_scope","historical_provenance","historical_member_digest","historical_scope","historical_summary","historical_name_groups","source_weight_replay","group_partition","source_graph_replay","source_fanout_replay","source_mutation","paths"}
        print("GT_P05_POST23_RESIDUAL_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

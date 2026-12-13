#!/usr/bin/env python3
"""Exact source Renderer weights joined to actual raw export shader targets.

Raw export is not the post-restorer project. Never infer original engine
equivalence, runtime draw visibility, or recovery from marker absence.
"""
import argparse,contextlib,gc,json
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_p05_original_renderer_shader_fanout as fan
from scripts import gt_p05_full_original_shader_program_census as census
from scripts import gt_p03_shader_dependency_graph as dep
from scripts import gt_p03_supplemental_material_export_join as sj
from scripts import gt_p03_full_native_export_audit as full
from scripts import t3_audit_exported_material_programs as quality
from scripts import verify_export_lineage as lineage
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.w1_audit_export_material_shaders import ENGINE
from scripts.gt_p05_original_renderer_shader_fanout import SCENES,SIX_SCENES,RENDERER_CLASSES
FAN=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-all-original-renderer-shader-fanout-actual-49074567054.json")
SUP=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-supplemental-material-same-export-join-actual-49068686716.json")
DUMMY="exact_custom_dummy"
def need(ok,code):
    if not ok:raise ValueError(code)
def admission():
    prior=fan.admitted(FAN,49074567054)
    p=json.loads(SUP.read_text())
    need(p["run"]==49068686716 and p["conclusion"]=="success" and p["artifact_digest_locally_verified"] and p["artifact_crc_verified"],"supp_receipt")
    for k,d in p["canonical_digests"].items():need(census.canonical(p[k])==d,"supp_digest")
    return prior,p
def short(k):return Path(k[0]).name,k[1]
def profile_state(p,profiles):
    f,g,t=p
    if f>0 and g in ENGINE and t=="0":return "engine_pointer_unverified"
    if f!=4800000 or t!="3" or g not in profiles:return "other_target_unverified"
    x=profiles[g]
    if x["dummy"]:return "custom_dummy"
    if not x["identity"] or x["unbalanced"] or x["unknown_exporter"] or x["no_subprograms"] or x["programmed"]==0 or x["partial_subshader_coverage"]:return "custom_non_dummy_incomplete"
    return "custom_non_dummy_programmed_unverified"
def counts(mats,shaders,actual):
    mc=Counter()
    for r in mats.values():
        p=lineage.pointer(r["export"])
        if p[2] in ("2","3") and p[:2] in actual:mc[p[:2]]+=1
    sc=Counter(p for p in shaders.values() if p[0]==4800000 and p[2]=="3" and p[1] not in ENGINE)
    return mc,sc
def classify(k,sh,mats,shaders,actual,profiles,names,mc,sc):
    r=mats.get(short(k))
    if r is None:return "material_trace_missing",None
    if r.get("shader_source") is None:return "shader_source_null",None
    if lineage.identity(r["shader_source"])!=short(sh):return "different_traced_source",None
    p=lineage.pointer(r["shader_export"])
    if shaders.get(short(sh))!=p:return "shader_trace_pointer_missing_or_mismatch",None
    m=lineage.pointer(r["export"])
    if m[1] in ENGINE and m[2]=="0" and r.get("exportable") is False:return "engine_material_redirect_no_yaml",None
    if r.get("collection_type")=="AssetRipper.Export.UnityProjects.Miscellaneous.FontAssetExportCollection":return "font_importer_not_yaml",None
    if m[2] not in ("2","3"):return "unsupported_material_pointer",None
    if m[:2] not in actual:return "actual_material_document_missing",None
    if actual[m[:2]]!=p:return "actual_material_shader_pointer_mismatch",None
    if mc[m[:2]]!=1:return "ambiguous_actual_material_trace",None
    v=profile_state(p,profiles)
    if v.startswith("custom_"):
        if sc[p]!=1:return "ambiguous_custom_shader_trace",m[:2]
        if profiles[p[1]]["identity"]!=names[sh]:return "custom_shader_source_name_mismatch",m[:2]
    return "exact_"+v,m[:2]
def weighted(renderers,tables,materials,extra,shader_of,states,rows):
    d=Counter(shader_of[k] for k,v in states.items() if v==DUMMY)
    weights=defaultdict(Counter);scene=Counter();total=Counter();rs=defaultdict(set);ars=defaultdict(set);used=defaultdict(set)
    for key,(_,raws,_) in renderers.items():
        if raws is None:continue
        label="all_40_scenes" if key[0] in SCENES else "non_scene_owners"
        for raw in raws:
            k,code=fan.material_target(key[0],raw,tables,materials,extra)
            if code=="original_material":code=states[k]
            weights[label][code]+=1;weights["all_original_owners"][code]+=1
            if code==DUMMY:
                sh=shader_of[k];total[sh]+=1;ars[sh].add(key);used[sh].add(k)
                if label=="all_40_scenes":scene[sh]+=1;rs[sh].add(key)
    rank=[]
    for sh,n in d.items():
        obs=rows[sh].get("observation",{})
        rank.append(dict(source_material_documents=n,scene_slots=scene[sh],all_owner_slots=total[sh],scene_renderers=len(rs[sh]),all_owner_renderers=len(ars[sh]),
            used_source_material_documents=len(used[sh]),source_passes=obs.get("passes",0),source_stage_slots=sum(obs.get("stage_counts",{}).values()),source_program_state=rows[sh]["status"]))
    rank.sort(key=lambda r:(-r["scene_slots"],-r["all_owner_slots"],-r["source_material_documents"],-r["all_owner_renderers"],-r["source_stage_slots"],r["source_passes"],r["source_program_state"]))
    need(sum(x["source_material_documents"] for x in rank)==sum(d.values()) and sum(x["scene_slots"] for x in rank)==weights["all_40_scenes"][DUMMY] and sum(x["all_owner_slots"] for x in rank)==weights["all_original_owners"][DUMMY],"weighted_partition")
    return {k:dict(weights[k]) for k in ("all_original_owners","all_40_scenes","non_scene_owners")},rank
def selftest():
    admission();sj.selftest()
    k=("level0",1);sh=("resources.assets",2);m=(2100000,"a"*32,"2");p=(4800000,"b"*32,"3")
    def ident(v):return dict(owner=v[0],path_id=v[1])
    def ptr(v):return dict(file_id=v[0],guid=v[1],type=int(v[2]))
    mats={k:dict(source=ident(k),export=ptr(m),shader_source=ident(sh),shader_export=ptr(p),class_id=21,exportable=True)}
    shaders={sh:p};actual={m[:2]:p};profiles={p[1]:dict(identity="Authored",dummy=True)}
    mc,sc=counts(mats,shaders,actual)
    def test(names={sh:"Authored"},mcount=mc,scount=sc,act=actual):
        return classify(k,sh,mats,shaders,act,profiles,names,mcount,scount)[0]
    assert test()==DUMMY
    assert test(names={sh:"Other"})=="custom_shader_source_name_mismatch"
    assert test(mcount=Counter({m[:2]:2}))=="ambiguous_actual_material_trace"
    assert test(scount=Counter({p:2}))=="ambiguous_custom_shader_trace"
    assert test(act={})=="actual_material_document_missing"
    assert test(act={m[:2]:(4800000,"c"*32,"3")})=="actual_material_shader_pointer_mismatch"
    renders={("level0",11):("MeshRenderer",[dict(m_FileID=0,m_PathID=1)]*2,"decoded_nonempty")}
    u,r=weighted(renders,{"level0":[]},{k},set(),{k:sh},{k:DUMMY},{sh:dict(status="all_serialized_slots_linked")})
    assert u["all_40_scenes"]=={DUMMY:2} and r[0]["scene_slots"]==2 and r[0]["scene_renderers"]==1 and r[0]["source_material_documents"]==1
    print("GT_P05_WEIGHTED_SAME_EXPORT_CONTROLS_PASS")
def actual(a):
    import UnityPy
    prior,supp=admission()
    need(json.loads(a.source_report.read_text())==supp["source"] and json.loads(a.shape_report.read_text())==supp["shape"],"exact_input_shape")
    pins=dep.zip2.manifest(a.checkout)
    paths={o:a.source/o for o in dep.OWNERS};paths.update({o:a.supplemental/o for o in dep.SUPPLEMENTAL})
    need(len(paths)==85 and len({Path(o).name for o in paths})==85,"owner_scope")
    rows={};metas={};tables={};types={};materials={};arrays=set();renderers={};extra_materials=set();other_renderer_headers=Counter()
    owners=sorted(set(dep.OWNERS)|set(dep.SUPPLEMENTAL))
    need(len(owners)==85 and SCENES<=set(dep.OWNERS) and set(SIX_SCENES)<=SCENES,"scene_scope")
    for o in owners:
        path=paths[o];need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:],"owner_pin")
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
    source=fan.join(renderers,tables,materials,extra_materials,shader_of,rows,edges)
    need(source==prior["scopes"],"source_fanout_replay")
    before=full.inventory(a.project)
    mats,shaders=sj.traces(json.loads(pixels.bounded_snapshot(a.trace,64*1024**2)))
    actual={}
    for k,v in lineage.actual_graph(a.project).items():
        need(k[:2] not in actual,"actual_material_duplicate");actual[k[:2]]=v
    need(len(actual)==1536,"actual_material_population")
    profiles=quality._shader_profiles(sorted((a.project/"Assets").rglob("*")))
    mc,sc=counts(mats,shaders,actual)
    states={};joined=set();names={k:v["name"] for k,v in metas.items()}
    for k,sh in shader_of.items():
        if sh is None:states[k]="source_alias_unresolved";continue
        state,p=classify(k,sh,mats,shaders,actual,profiles,names,mc,sc);states[k]=state
        if p is not None:
            need(p not in joined,"actual_material_duplicate");joined.add(p)
    c=Counter(states.values());need(sum(c.values())==1556 and c["source_alias_unresolved"]==14,"source_partition")
    raw=Counter(profile_state(v,profiles) for v in actual.values())
    remaining=Counter(profile_state(actual[k],profiles) for k in actual.keys()-joined)
    scopes,rank=weighted(renderers,tables,materials,extra_materials,shader_of,states,rows)
    need(all(sum(scopes[k].values())==source[k]["material_slots"] for k in scopes),"renderer_partition")
    qc=quality.audit(a.project)["counts"]
    need(qc["material_documents"]==1536 and qc["material_docs_using_dummy_Shader"]==raw["custom_dummy"],"raw_export_quality")
    need(full.inventory(a.project)==before and all(dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:] for o,path in paths.items()),"source_or_project_mutation")
    return dict(status="OBSERVED_P05_WEIGHTED_SAME_EXPORT_SHADER_PRIORITY",exact_prior_input_shape=True,exact_source_fanout_replay=True,
        source_owner_files=85,source_materials=1556,source_exact_materials=1542,actual_yaml_materials=1536,source_shader_objects=225,
        all_source_material_states=dict(c),actual_raw_yaml_shader_states=dict(raw),exact_source_trace_yaml_documents=len(joined),
        unjoined_actual_yaml_shader_states=dict(remaining),source_renderer_slots_by_actual_raw_export_state=scopes,anonymous_raw_dummy_shader_priority=rank,
        original_source_and_export_unchanged=True,raw_export_only=True,postrestorer_dummy_status_verified=False,
        source_alias_promoted=False,shader_program_android_equivalence_verified=False,runtime_draw_visibility_verified=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.project),"paths")
        for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out):dep.zip2.safe(x)
        with (a.out.parent/"gt-p05-weighted-export-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_WEIGHTED_SAME_EXPORT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"supp_receipt","supp_digest","weighted_partition","exact_input_shape","owner_scope","owner_pin","renderer_slot_budget","source_population","graph_scope","array_root_missing","material_population","source_fanout_replay","actual_material_duplicate","actual_material_population","source_partition","renderer_partition","raw_export_quality","source_or_project_mutation","paths"}
        print("GT_P05_WEIGHTED_SAME_EXPORT_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

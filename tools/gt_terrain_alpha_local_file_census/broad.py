"""Broader authenticated terrain export: detail provider rejoin and unknown-shape census.

Retains the exact narrow result; does not reinterpret or relax rejected pointers.
Only fixed enums/counts leave the disposable runner. No editor or patch.
"""
import argparse,contextlib,json,os,re
from collections import Counter
from pathlib import Path
from tools.gt_terrain_alpha_local_file_census import audit as c
from tools.gt_terrain_alpha_export import audit as alpha_binding
from tools.gt_terrain_alpha_native_import import audit as native

ROOT=native.ROOT
PRIOR="terrain-alpha-local-file-census-actual-47028349830.json"
PRIOR_SHA="c6ef5789f4b341d1f0c1bc6384caae14f27b79c7"
DETAIL_PRIOR="terrain-detail-preload-order-actual-47002579292.json"
DETAIL_SHA="b3ff445adad3587f60961ad97e93bd603ec1c620"
need=c.need
def retained():
    c.retained(native)
    r=native.s.c.pinned_json(ROOT/PRIOR,PRIOR_SHA);q=r["observed"]
    need(r["run"]==47028349830 and r["job"]==143986764905 and r["conclusion"]=="success"
         and r["new_controls_passed"]==12 and q["terrain_files"]==33
         and q["document_counts"]=={"selected_terrain":33,"selected_alpha":66}
         and q["ordered_alpha_local_links"]==66 and q["terrain_main_id_states"]=={"terrain_main_id":33}
         and q["pointer_counts_by_family"]["other"]=={"null":330,"unproven":363}
         and q["direct_external_outcomes_by_family"]["detail_prototype"]==
             q["direct_external_outcomes_by_family"]["preload"]==
             {"external3_file_meta_present_id_unproven":181,"external_provider_missing":15}
         and q["direct_external_outcomes_by_family"]["terrain_layers"]=={"external2_anchor_terrain_layer":206}
         and q["source_unchanged"] is q["protected_export_rehash"] is True
         and q["full_dependency_closure_proven"] is q["original_terrain_links_loaded"] is False)
    r=native.s.c.pinned_json(ROOT/DETAIL_PRIOR,DETAIL_SHA);q=r["observed"]
    need(r["run"]==47002579292 and r["conclusion"]=="success"
         and q["verified_serialized_owners"]==33 and q["verified_additional_chunks"]==3
         and q["verified_serialized_bytes"]==344782252 and q["source_unchanged"] is True
         and q["preload"]["ordered_preload_rows"]==196 and q["preload"]["source_export_order_equal"] is True
         and q["preload"]["exact_type_tokens"]==290 and q["patch_applied_to_disk"] is False
         and q["full_dependency_closure_proven"] is False)
def unknown_reason(d):
    # Called only on an exact rejection of the unchanged narrow classifier.
    need(c.ptr(d)[0]=="unproven")
    if "fileID" not in d:
        if set(d)=={"guid"}:
            try:
                g=c.scalar(d["guid"])
                if re.fullmatch(r"[0-9a-fA-F]{32}",g):
                    return "guid_only_zero" if g=="0"*32 else "guid_only_hex"
            except Exception:pass
            return "guid_only_other_value"
        return "guid_without_fileid_other_keys"
    try:f=c.int64(c.scalar(d["fileID"]))
    except Exception:return "fileid_scalar_unproven"
    if f==0:return "zero_fileid_extra_keys"
    if set(d)!={"fileID","guid","type"}:return "nonnull_fileid_keyset"
    try:g=c.scalar(d["guid"])
    except Exception:return "guid_scalar_unproven"
    if not c.GUID.fullmatch(g) or g=="0"*32:return "guid_value_unproven"
    try:t=c.scalar(d["type"])
    except Exception:return "type_scalar_unproven"
    return {"0":"external_type0_unadmitted","1":"external_type1_unadmitted"}.get(t,"external_type_other_unadmitted")
def path_group(path):
    if path and path[0] in ("m_SplatDatabase","m_DetailDatabase","m_Heightmap","m_TreeDatabase"):
        return {"m_SplatDatabase":"splat_database","m_DetailDatabase":"detail_database",
                "m_Heightmap":"heightmap","m_TreeDatabase":"tree_database"}[path[0]]
    return "other_field"
def unknowns(raw,tid):
    import yaml
    counts=Counter();locations=Counter();families=Counter()
    def walk(node,path,doc,depth):
        need(depth<=128)
        if isinstance(node,yaml.MappingNode):
            d=c.mapping(node)
            if "fileID" in d or "guid" in d:
                if c.ptr(d)[0]=="unproven":
                    f=c.family(path) if doc==tid else "other"
                    counts[unknown_reason(d)]+=1;families[f]+=1
                    locations[path_group(path) if doc==tid else "nonterrain_document"]+=1
                return
            for k,v in d.items():walk(v,path+(k,),doc,depth+1)
        elif isinstance(node,yaml.SequenceNode):
            for v in node.value:walk(v,path,doc,depth+1)
        else:need(isinstance(node,yaml.ScalarNode))
    for fid,(cid,body) in c.docs(raw).items():
        root=c.mapping(c.tree(body));need(len(root)==1)
        walk(next(iter(root.values())),(),fid,0)
    need(sum(counts.values())==sum(locations.values())==sum(families.values()))
    return counts,locations,families
def ordered_detail(body,expected,preload,terrain_ptr,tex):
    from tools.gt_ambient_level38_same_export import audit as helper
    def exact(raw,target):
        want=tex[target];got=helper.export_pointer(raw)
        if want[0]==terrain_ptr[0]:
            need(got==("local",want[1],0));return "same_file_local"
        need(got==want);return "external_type"+str(want[2])
    db=body.get("m_DetailDatabase")
    need(type(db) is dict)
    p,l=db.get("m_DetailPrototypes"),db.get("m_PreloadTextureAtlasData")
    need(type(p) is list and type(l) is list and len(p)==len(expected) and len(l)==len(preload))
    out=Counter();pr=Counter()
    for row,k in zip(p,expected,strict=True):
        need(type(row) is dict and "prototypeTexture" in row)
        out[exact(row["prototypeTexture"],k)]+=1
    for row,k in zip(l,preload,strict=True):pr[exact(row,k)]+=1
    return out,pr
def detail_providers(project,tex,protected,meta_index,strict_meta):
    from detail_export_identity import output_kind
    from tools.gt_ambient_level38_same_export import audit as helper
    out={}
    for key,p in tex.items():
        g,fid,typ=p;state=output_kind(project,p,helper,strict_meta)
        # No invented importer-generated subasset proof.
        if state=="png_texture_importer":
            need((fid,typ)==(2800000,3))
            hits=meta_index.get(g,[]);need(len(hits)==1)
            path=Path(str(hits[0])[:-5]);need(path.suffix==".png")
            need(c.protected_read(project,path,protected).startswith(b"\x89PNG\r\n\x1a\n"))
            c.protected_read(project,hits[0],protected,c.MAX_META)
        out[key]=state
    return out
def run(args,q):
    import detail_actual_adapter as detail
    from detail_preload_order_actual import read_original_preload
    from detail_ordered_comparator import documents
    from detail_export_identity import join
    from detail_yaml_adapter import helper,strict_meta
    retained();p=detail.plan();detail.verify_original(args.source,p[5]);detail.verify_staged(args.destination,p[5])
    protected={}
    try:
        q["phase"]="source_and_trace_join"
        ap=alpha_binding.plan()
        need(ap[0]==p[0] and set(ap[1])==set(p[1]) and
             all((ap[1][k]["bytes"],ap[1][k]["sha256"])==(p[1][k]["bytes"],p[1][k]["sha256"]) for k in ap[1]))
        model=alpha_binding.source_model(args.destination,*ap)
        # Reuse the authenticated detail member admission, not the old pixel or
        # type-token experiment. New measurement is the whole-file provider join.
        rows,targets,_,_=detail.rehydrate(args.destination,args.source,p)
        original,n=documents(rows);need(set(original)==set(model) and n==196 and len(targets)==13)
        tr,w1,b02=[helper.read_trace(x) for x in (args.trace,args.w1,args.b02)]
        terrain,alpha=alpha_binding.mappings(model,tr,w1,b02)
        dt,tex=join(tr,w1,b02,set(original),set(targets),helper)
        need(terrain==dt and len({v[0] for v in terrain.values()})==33)
        preload=read_original_preload(args.destination,p,original,tex)
        need(sum(map(len,preload.values()))==196)
        q["phase"]="whole_file_and_ordered_detail"
        metas=c.index_meta(args.project,{v[0] for v in terrain.values()},protected)
        docs=Counter();mains=Counter();shapes=Counter();families={f:Counter() for f in c.FAMILIES}
        reasons=Counter();locations=Counter();unknown_families=Counter();externals=[]
        prototype_order=Counter();preload_order=Counter()
        for key,targets2 in sorted(model.items()):
            g,tid,typ=terrain[key];need(typ==2 and len(metas[g])==1)
            m=metas[g][0];path=Path(str(m)[:-5]);need(path.suffix==".asset")
            got,mid=c.meta_fields(c.protected_read(args.project,m,protected,c.MAX_META));need(got==g)
            ordered=[]
            for t in targets2:
                ag,fid,at=alpha[t];need(ag==g and at==2);ordered.append(fid)
            raw=c.protected_read(args.project,path,protected)
            d,counts,ext=c.file_census(raw,tid,ordered);docs.update(d);externals.extend(ext)
            need(len(externals)<=c.MAX_PTR)
            mains["terrain_main_id" if mid==tid else "other_or_unproven"]+=1
            shapes["terrain_and_two_alpha_only" if sum(d.values())==3 else "additional_documents_present"]+=1
            for f in c.FAMILIES:families[f].update(counts[f])
            u,v,w=unknowns(raw,tid);reasons.update(u);locations.update(v);unknown_families.update(w)
            need(all(w[f]==counts[f].get("unproven",0) for f in c.FAMILIES))
            body=helper.doc_body(path,156,tid,"TerrainData")
            a,b=ordered_detail(body,[r[2] for r in original[key]],preload[key],terrain[key],tex)
            prototype_order.update(a);preload_order.update(b)
        need(docs["selected_terrain"]==33 and docs["selected_alpha"]==66 and families["alpha"]=={"local_selected_alpha":66})
        need(sum(prototype_order.values())==sum(preload_order.values())==196)
        need(sum(reasons.values())==sum(x["unproven"] for x in families.values()))
        q["phase"]="direct_provider_census"
        gids={v[3] for v in externals};need(len(gids)<=4096)
        idx=c.index_meta(args.project,gids|{v[0] for v in tex.values()},protected)
        cache={};outcomes={f:Counter() for f in c.FAMILIES}
        for e in externals:outcomes[e[0]][c.external_status(args.project,e,idx.get(e[3],[]),protected,cache)]+=1
        need(sum(sum(v.values()) for v in outcomes.values())==len(externals))
        states=detail_providers(args.project,tex,protected,idx,strict_meta)
        weighted=Counter();distinct=Counter(states.values())
        for key,z in targets.items():weighted[states[key]]+=z[0]
        need(sum(distinct.values())==13 and sum(weighted.values())==196)
        q.update(terrain_files=33,ordered_alpha_local_links=66,document_counts=dict(docs),
                 whole_file_shape_counts=dict(shapes),terrain_main_id_states=dict(mains),
                 pointer_counts_by_family={f:dict(v) for f,v in families.items()},
                 unproven_pointer_reason_counts=dict(reasons),unproven_pointer_location_counts=dict(locations),
                 unproven_pointer_family_counts=dict(unknown_families),unproven_rows=sum(reasons.values()),
                 direct_external_outcomes_by_family={f:dict(v) for f,v in outcomes.items()},
                 direct_external_pointer_rows=len(externals),distinct_direct_external_guids=len(gids),
                 ordered_detail_prototype_pointer_states=dict(prototype_order),ordered_preload_pointer_states=dict(preload_order),
                 detail_distinct_provider_states=dict(distinct),detail_weighted_provider_states=dict(weighted),
                 detail_source_target_trace_order_rejoined=True,external3_imported_subasset_identity_proven=False,
                 narrow_scope_missing_detail_preload_rows=30,narrow_scope_unproven_rows=363,
                 cross_instance_individual_guid_equivalence_proven=False)
        q["phase"]="export_rehash"
        for rel,(h,n) in protected.items():
            raw=c.bounded(args.project,args.project/rel);need(len(raw)==n and c.sha(raw)==h)
        q.update(protected_export_files=len(protected),protected_export_rehash=True)
    finally:
        detail.verify_staged(args.destination,p[5]);detail.verify_original(args.source,p[5])
        q.update(source_unchanged=True,serialized_export_inputs_verified_unchanged=33,verified_serialized_bytes=344782252,verified_additional_chunks=3)
    q.update(status="OBSERVED_BROAD_TERRAIN_PROVIDER_AND_UNKNOWN_CENSUS",phase="complete",diagnostic_complete=True)
def main():
    z=argparse.ArgumentParser()
    for k in ("source","destination","project","trace","w1","b02","report"):
        z.add_argument("--"+k,type=Path,required=True)
    args=z.parse_args()
    q=dict(status="INCONCLUSIVE_BROAD_TERRAIN_PROVIDER_CENSUS",phase="retained",diagnostic_complete=False,
           editor_started=False,original_assets_staged_for_editor=False,original_terrain_links_loaded=False,
           full_dependency_closure_proven=False,production_integration=False,device=False,XAPK=False)
    try:run(args,q)
    except Exception:q["failure_category"]="broad_file_or_provider_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_ALPHA_BROAD_FILE_CENSUS "+json.dumps(q,sort_keys=True));return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())

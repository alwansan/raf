"""Investigate the 363 strictly rejected Internal (type 0) terrain pointers.

Do not admit Internal references to the existing type2/type3 comparator.
The compiled public exporter supplies GUID constants, not game identities.
Exact path/array ordinal joins to original serialized fields are observations,
not a claim of provider availability, engine identity or Unity rendering.
"""
import argparse,contextlib,json,os,re
from collections import Counter
from pathlib import Path
from tools.gt_terrain_alpha_local_file_census import audit as c
from tools.gt_terrain_alpha_native_import import audit as a

PRIOR="terrain-alpha-broad-provider-census-actual-47029661088.json"
PRIOR_SHA="5ad4b529c40a66cc4327e0cd8d2c50b1b5ae36e7"
NARROW="terrain-alpha-local-file-census-actual-47028349830.json"
NARROW_SHA="c6ef5789f4b341d1f0c1bc6384caae14f27b79c7"
NEEDED=363
need=c.need
def retained():
    c.retained(a)
    r=a.s.c.pinned_json(a.ROOT/PRIOR,PRIOR_SHA);q=r["observed"]
    need(r["run"]==47029661088 and r["job"]==143991092306 and r["conclusion"]=="success"
         and r["code_and_receipt_pins_verified"]==176 and r["new_controls_passed"]==9
         and q["terrain_files"]==33 and q["ordered_alpha_local_links"]==66
         and q["unproven_rows"]==NEEDED and q["unproven_pointer_reason_counts"]=={"external_type0_unadmitted":NEEDED}
         and q["unproven_pointer_location_counts"]=={"other_field":NEEDED}
         and q["unproven_pointer_family_counts"]=={"other":NEEDED}
         and q["detail_distinct_provider_states"]=={"png_texture_importer":13}
         and q["direct_external_outcomes_by_family"]["detail_prototype"]==
             q["direct_external_outcomes_by_family"]["preload"]=={"external3_file_meta_present_id_unproven":196}
         and q["source_unchanged"] is q["protected_export_rehash"] is True
         and q["full_dependency_closure_proven"] is q["original_terrain_links_loaded"] is False)
    r=a.s.c.pinned_json(a.ROOT/NARROW,NARROW_SHA);q=r["observed"]
    need(r["run"]==47028349830 and r["conclusion"]=="success" and r["new_controls_passed"]==12
         and q["terrain_files"]==33 and q["pointer_counts_by_family"]["other"]=={"null":330,"unproven":NEEDED}
         and q["document_counts"]=={"selected_terrain":33,"selected_alpha":66}
         and q["source_unchanged"] is q["protected_export_rehash"] is True)
def constants(q):
    keys={"status","public_only","internal","serialized","meta","default_guid","builtin_guid","missing_guid"}
    need(type(q) is dict and set(q)==keys and q["status"]=="OBSERVED_PUBLIC_INTERNAL_POINTER_CONSTANTS"
         and q["public_only"] is True and all(type(q[k]) is int for k in ("internal","serialized","meta"))
         and (q["internal"],q["serialized"],q["meta"])==(0,2,3))
    guids=[q[k] for k in ("default_guid","builtin_guid","missing_guid")]
    need(all(type(g) is str and c.GUID.fullmatch(g) and g!="0"*32 for g in guids) and len(set(guids))==3)
    return dict(zip(guids,("engine_default","engine_builtin_extra","missing_reference"),strict=True))
def internal(d):
    # First retain the strict comparator's original rejected state.
    if c.ptr(d)[0]!="unproven" or set(d)!={"fileID","guid","type"}:return None
    try:
        fid=c.int64(c.scalar(d["fileID"]));g=c.scalar(d["guid"]);t=c.scalar(d["type"])
        if fid!=0 and c.GUID.fullmatch(g) and g!="0"*32 and t=="0":return (fid,g)
    except Exception:pass
    return None
def paths(raw,tid):
    import yaml
    hits=[];other_rejected=0
    def walk(node,path,fid,depth):
        nonlocal other_rejected
        need(depth<=128)
        if isinstance(node,yaml.MappingNode):
            d=c.mapping(node)
            if "fileID" in d or "guid" in d:
                if c.ptr(d)[0]=="unproven":
                    x=internal(d)
                    if x is None:other_rejected+=1
                    else:hits.append((fid,path,*x))
                return
            for k,v in d.items():walk(v,path+(k,),fid,depth+1)
        elif isinstance(node,yaml.SequenceNode):
            for i,v in enumerate(node.value):walk(v,path+(i,),fid,depth+1)
        else:need(isinstance(node,yaml.ScalarNode))
    for fid,(cid,body) in c.docs(raw).items():
        root=c.mapping(c.tree(body));need(len(root)==1)
        walk(next(iter(root.values())),(),fid,0)
    need(other_rejected==0 and len(hits)<=c.MAX_PTR
         and all(fid==tid and path and type(path[0]) is str for fid,path,_,_ in hits)
         and len({p for _,p,_,_ in hits})==len(hits))
    return [(p,f,g) for _,p,f,g in hits]
def source_at(tree,path):
    for x in path:
        if type(x) is str:
            if type(tree) is not dict:return "ancestor_shape_unproven",None
            if x not in tree:return "field_absent",None
            tree=tree[x]
        elif type(x) is int:
            if type(tree) not in (list,tuple):return "ancestor_shape_unproven",None
            if not 0<=x<len(tree):return "ordinal_absent",None
            tree=tree[x]
        else:return "ancestor_shape_unproven",None
    if type(tree) is not dict or set(tree)!={"m_FileID","m_PathID"}:return "source_not_exact_pointer",None
    f,p=tree["m_FileID"],tree["m_PathID"]
    if type(f) is not int or not 0<=f<2**31 or type(p) is not int or not -(2**63)<=p<2**63:
        return "source_pointer_shape_unproven",None
    if p==0:return ("source_null" if f==0 else "source_pointer_shape_unproven"),None
    return "source_nonnull",(f,p)
def provider(path):
    if type(path) is not str or not 0<len(path)<=4096 or any(ord(x)<32 or ord(x)==127 for x in path):
        return "external_path_unproven"
    # Match only the pinned public normalization, no arbitrary basename fallback.
    n=path.lower()
    if n.startswith("library/"):n=n[len("library/"):]
    elif n.startswith("resources/"):n=n[len("resources/"):]
    if n.startswith("archive:/"):n=n.rsplit("/",1)[-1]
    if n in ("unity default resources","unity_default_resources"):return "engine_default"
    if n in ("unity builtin extra","unity_builtin_extra"):return "engine_builtin_extra"
    if n=="unity editor resources":return "engine_editor_resource"
    if n=="0000000000000000f000000000000000":return "engine_generated_f_name"
    return "other_external"
def class_kind(obj):
    if obj is None:return "local_header_missing"
    t=getattr(obj,"type",None);k=getattr(t,"value",None);n=getattr(t,"name",None)
    for cid,name,label in ((48,"Shader","local_shader_header"),(21,"Material","local_material_header"),(28,"Texture2D","local_texture_header")):
        if k==cid or n==name:return label if k==cid and n==name else "local_header_unproven"
    return "local_other_header" if type(k) is int and type(n) is str else "local_header_unproven"
def relation(tree,path,fid,g,env,guids):
    exp=guids.get(g,"other_internal_guid")
    st,raw=source_at(tree,path)
    if raw is None:return exp,st,"not_comparable"
    f,p=raw
    if f==0:
        state=class_kind(env.file.objects.get(p))
        return exp,state,"path_id_equal_only" if p==fid else "path_id_different"
    refs=getattr(env.file,"externals",None)
    if type(refs) not in (list,tuple) or f>len(refs):return exp,"external_slot_unproven","not_comparable"
    state=provider(getattr(refs[f-1],"path",None))
    if state in ("engine_default","engine_builtin_extra") and state==exp:
        return exp,state,"engine_name_and_path_id_equal_candidate" if p==fid else "engine_name_equal_path_id_different"
    if state in ("engine_default","engine_builtin_extra"):return exp,state,"engine_name_guid_different"
    return exp,state,"path_id_equal_only" if p==fid else "path_id_different"
def shape(path):
    return tuple(x if type(x) is str else None for x in path)
def run(args,q):
    import UnityPy
    retained()
    guids=constants(json.loads(c.bounded(args.public_contract.parent,args.public_contract,65536)))
    plan=a.history();counts,rows,catalog,prior=plan
    a.ex.verify_original(args.source,rows);a.ex.verify_staged(args.destination,rows)
    protected={}
    try:
        q["phase"]="same_instance"
        model=a.binding.source_model(args.destination,counts,rows,catalog,prior)
        tr,w1,b02=[a.ex.yaml_audit.read_trace(x) for x in (args.trace,args.w1,args.b02)]
        t,alpha=a.binding.mappings(model,tr,w1,b02);need(len({x[0] for x in t.values()})==33)
        metas=c.index_meta(args.project,{v[0] for v in t.values()},protected)
        pending={};field_shapes={};all_shapes=set();root_fields=set();row_counts=Counter();export_states=Counter()
        q["phase"]="internal_export_rows"
        for key,targets in sorted(model.items()):
            g,tid,typ=t[key];need(typ==2 and len(metas[g])==1)
            m=metas[g][0];p=Path(str(m)[:-5]);need(p.suffix==".asset")
            got,mid=c.meta_fields(c.protected_read(args.project,m,protected,c.MAX_META));need(got==g and mid==tid)
            order=[]
            for target in targets:
                ag,fid,at=alpha[target];need(ag==g and at==2);order.append(fid)
            raw=c.protected_read(args.project,p,protected)
            docs,counts2,_=c.file_census(raw,tid,order)
            need(docs=={"selected_terrain":1,"selected_alpha":2})
            hits=paths(raw,tid);need(len(hits)==sum(x.get("unproven",0) for x in counts2.values()))
            pending[key]=hits;row_counts[len(hits)]+=1
            sf={shape(path) for path,_,_ in hits};field_shapes[key]=sf;all_shapes.update(sf)
            root_fields.update(path[0] for path,_,_ in hits)
            for _,_,guid in hits:export_states[guids.get(guid,"other_internal_guid")]+=1
        need(len(pending)==33 and sum(map(len,pending.values()))==NEEDED)
        q["phase"]="original_exact_path_join"
        source_states=Counter();join_states=Counter();joint=Counter();seen=set();per_doc=Counter()
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            for owner in sorted(rows):
                env=UnityPy.load(str(args.destination/"Raft_Data"/owner))
                need(env.file.unity_version==a.s.dep.shapes.EXPECTED_VERSION and type(env.file.objects) is dict)
                for key in sorted(k for k in pending if k[0]==owner):
                    obj=env.file.objects.get(key[1])
                    need(obj is not None and a.s.prior.native_id(obj,key[1],a.s.dep.TARGET) and key not in seen)
                    tree=obj.read_typetree(check_read=True);need(type(tree) is dict)
                    seen.add(key);n=0
                    for path,fid,guid in pending[key]:
                        x,y,z=relation(tree,path,fid,guid,env,guids)
                        source_states[y]+=1;join_states[z]+=1;joint[(x,y,z)]+=1;n+=1
                    per_doc[n]+=1
                del env
        need(seen==set(pending) and row_counts==per_doc
             and sum(export_states.values())==sum(source_states.values())==sum(join_states.values())==sum(joint.values())==NEEDED)
        q.update(terrain_files=33,ordered_alpha_local_links=66,strict_unproven_rows=NEEDED,
                 export_internal_guid_states=dict(export_states),original_same_path_states=dict(source_states),
                 original_export_relation_states=dict(join_states),
                 joint_states=[dict(export=x,source=y,relation=z,rows=n) for (x,y,z),n in sorted(joint.items())],
                 per_document_internal_row_counts={str(k):v for k,v in sorted(row_counts.items())},
                 distinct_root_field_count=len(root_fields),distinct_structural_path_count=len(all_shapes),
                 same_structural_path_set_all_documents=all(v==all_shapes for v in field_shapes.values()),
                 public_internal_constants_observed=True,source_provider_identity_proven=False,
                 same_individual_broad_export_guids_proven=False)
        q["phase"]="export_rehash"
        for rel,(h,n) in protected.items():
            raw=c.bounded(args.project,args.project/rel);need(len(raw)==n and c.sha(raw)==h)
        q.update(protected_export_files=len(protected),protected_export_rehash=True)
    finally:
        a.ex.verify_staged(args.destination,rows);a.ex.verify_original(args.source,rows)
        q.update(source_unchanged=True,serialized_export_inputs_verified_unchanged=32)
    q.update(status="OBSERVED_TERRAIN_INTERNAL_POINTER_SOURCE_JOIN",phase="complete",diagnostic_complete=True)
def main():
    z=argparse.ArgumentParser()
    for k in ("source","destination","project","trace","w1","b02","public-contract","report"):
        z.add_argument("--"+k,type=Path,required=True)
    args=z.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_INTERNAL_POINTER_SOURCE_JOIN",phase="retained",diagnostic_complete=False,
           strict_acceptance_changed=False,original_terrain_links_loaded=False,full_dependency_closure_proven=False,
           editor_started=False,production_integration=False,device=False,XAPK=False)
    try:run(args,q)
    except Exception:q["failure_category"]="internal_pointer_source_join_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_INTERNAL_POINTER_JOIN "+json.dumps(q,sort_keys=True));return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())

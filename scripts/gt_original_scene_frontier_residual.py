"""Exact structural residual admission, with no changes to the historical classifier.

Only inspect the already-discovered source pointer and a narrowly selected
component endpoint. A public UnityPy schema must explicitly identify its
class as a Component. Do not load scenes, infer callbacks or disclose IDs.
"""
from collections import Counter
import yaml
from scripts.gt_original_scene_dependency_frontier import route,kind,COMPONENTS,LABELS
from scripts.gt_original_scene_consumer_admission import mapping,parse_document,need
from scripts.gt_original_scene_hierarchy_reciprocity import local_pointer

FAMILIES=("component_owner","gameobject_component","transform_parent","transform_child")
SHAPES=("path_mismatch","target_class_unadmitted","both")
SCHEMA=("not_applicable","unknown_class","not_component","component_schema")
OUTCOMES=("not_admitted","missing_header","stripped_header","invalid_document",
          "owner_mismatch","component_missing","component_duplicate","reciprocal")
MAX_RESIDUAL=8

def exact_path_shape(src,path):
    if src in COMPONENTS and path and path[0]=="m_GameObject":
        return 0,path==("m_GameObject",)
    if src==1 and path and path[0]=="m_Component":
        return 1,(len(path)==3 and type(path[1]) is int and path[1]>=0 and path[2]=="component")
    if src in (4,224) and path and path[0]=="m_Father":
        return 2,path==("m_Father",)
    if src in (4,224) and path and path[0]=="m_Children":
        return 3,(len(path)==2 and type(path[1]) is int and path[1]>=0)
    raise ValueError("residual_family")

def shape_reason(src,path,dst):
    need(route(src,path,dst)==4,"residual_route")
    family,exact=exact_path_shape(src,path)
    target=(dst==1 if family==0 else dst in COMPONENTS if family==1 else dst in (4,224))
    need(not (exact and target),"residual_partition")
    return family,0 if not exact and target else 1 if exact and not target else 2

def public_component_schema(cls):
    """Use pinned library types, not guessed labels or names from original files."""
    from UnityPy.enums import ClassIDType
    from UnityPy import classes
    try:label=ClassIDType(cls).name
    except (ValueError,TypeError):return 1,None
    ty=getattr(classes,label,None)
    base=getattr(classes,"Component",None)
    if not isinstance(ty,type) or not isinstance(base,type):return 1,None
    if not issubclass(ty,base):return 2,None
    # Require a concrete class and exact enum label, not a generic fallback.
    if ty is base or ty.__name__!=label:return 1,None
    return 3,label

def reciprocal_new_component(component,owner,headers,docs,label):
    if component not in headers or owner not in headers:return 1
    if headers[component][1] or headers[owner][1]:return 2
    if headers[owner][0]!=1 or headers[component][0] in COMPONENTS or not label:return 0
    try:
        need(component!=owner and component!=0 and owner!=0,"residual_identity")
        a=parse_document(docs[component],label)
        b=parse_document(docs[owner],LABELS[1])
        back=local_pointer(a["m_GameObject"])
        need(back!=0,"null_owner")
        seq=b["m_Component"]
        need(isinstance(seq,yaml.nodes.SequenceNode) and len(seq.value)<=4096,"components")
        ids=[]
        for item in seq.value:
            entry=mapping(item)
            need(set(entry)=={"component"},"component_entry")
            ids.append(local_pointer(entry["component"]))
        need(all(i!=0 for i in ids),"null_component")
    except (KeyError,ValueError,UnicodeError,yaml.YAMLError,RecursionError):return 3
    if back!=owner:return 4
    n=ids.count(component)
    if n==0:return 5
    if n!=1:return 6
    if len(ids)!=len(set(ids)):return 3
    return 7

def audit_residual(rows,headers,source_refs,load,schema=public_component_schema):
    """Rows are the exact first-discovery (route, source, target) tuples.

    Recover the first matching pointer in the captured historical source.
    Admit only an exact GameObject.m_Component[index].component path whose
    previously unsupported destination has a public concrete Component schema.
    No speculative admission of nested or wrong-family pointers.
    """
    need(len(rows)<=MAX_RESIDUAL and len(rows)==len(set(rows)) and
         len({d for _,_,d in rows})==len(rows),"residual_bound")
    families=[0]*4;reasons=[0]*3;target_kinds=[0]*7;schemas=[0]*4;out=[0]*8
    admitted=[];wanted=set()
    for k,s,d in rows:
        need(k==4 and s in headers and d in headers and s in source_refs and s!=d,"residual_identity")
        refs=source_refs[s]
        need(refs is not None,"residual_source")
        first=next((p for p,(target,g,t) in refs if target==d and g is None),None)
        need(first is not None and route(headers[s][0],first,headers[d][0])==4,"residual_first_pointer")
        family,reason=shape_reason(headers[s][0],first,headers[d][0])
        families[family]+=1;reasons[reason]+=1;target_kinds[kind(headers[d])]+=1
        if family!=1 or reason!=1 or headers[d][0] in COMPONENTS or headers[d][1] or headers[s][1]:
            schemas[0]+=1;out[0]+=1;continue
        status,label=schema(headers[d][0])
        need(type(status) is int and status in (1,2,3) and
             ((status==3 and type(label) is str and bool(label)) or (status!=3 and label is None)),"residual_schema")
        schemas[status]+=1
        if status!=3:out[0]+=1;continue
        admitted.append((d,s,label));wanted.update((s,d))
    docs=load(wanted) if wanted else {}
    need(set(docs)==wanted,"residual_load_partition")
    for component,owner,label in admitted:
        out[reciprocal_new_component(component,owner,headers,docs,label)]+=1
    n=len(rows)
    need(sum(families)==sum(reasons)==sum(target_kinds)==sum(schemas)==sum(out)==n and
         schemas[3]==len(admitted)==sum(out[1:]),"residual_outcome_partition")
    return dict(residual_pairs=n,path_families=families,reason_partition=reasons,
                target_kind_partition=target_kinds,public_schema_partition=schemas,
                outcome_columns=list(OUTCOMES),outcomes=out,
                selected_endpoint_documents=len(wanted),
                unavailable_endpoint_documents=sum(v is None for v in docs.values()),
                new_component_schema_admitted=len(admitted),
                projection_authorized=False,original_scene_loaded=False,
                callback_safety_verified=False,external_resolution_verified=False,
                production=False,device=False,XAPK=False)

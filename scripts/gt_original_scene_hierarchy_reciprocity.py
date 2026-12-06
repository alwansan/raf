"""Read-only exact Transform parent/child reciprocity for explicitly selected pairs.

Source-free fixtures exercise this classifier before any original audit.
An accepted pair proves only its serialized reciprocal relation.
"""
from collections import Counter
import yaml
from scripts.gt_original_scene_consumer_admission import (
    parse_document, mapping, pointer, need,
)
from scripts.gt_original_scene_dependency_closure import LABELS

OUTCOMES=("missing_header","stripped_header","wrong_class","invalid_document",
          "parent_child_missing","parent_child_duplicate","child_father_mismatch",
          "reciprocal")
TRANSFORM_CLASSES=frozenset((4,224))
MAX_PAIRS=24

def local_pointer(node):
    ref=pointer(mapping(node))
    need(ref[1:]==(None,None),"local_pointer_required")
    return ref[0]

def fields_for(local,headers,docs):
    cls,stripped=headers[local]
    need(cls in TRANSFORM_CLASSES and not stripped,"transform_identity")
    return parse_document(docs[local],LABELS[cls])

def classify(parent,child,headers,docs):
    if parent not in headers or child not in headers:return 0
    if headers[parent][1] or headers[child][1]:return 1
    if headers[parent][0] not in TRANSFORM_CLASSES or headers[child][0] not in TRANSFORM_CLASSES:return 2
    try:
        need(parent!=child and parent!=0 and child!=0,"pair_identity")
        p=fields_for(parent,headers,docs)
        c=fields_for(child,headers,docs)
        children=p.get("m_Children")
        need(isinstance(children,yaml.nodes.SequenceNode) and len(children.value)<=4096,"children")
        ids=[local_pointer(n) for n in children.value]
        need(all(i!=0 for i in ids),"null_child")
        father=local_pointer(c["m_Father"])
    except (KeyError,ValueError,UnicodeError,yaml.YAMLError,RecursionError):
        return 3
    count=ids.count(child)
    if not count:return 4
    if count!=1:return 5
    if len(set(ids))!=len(ids):return 3
    if father!=parent:return 6
    return 7

def audit(pairs,headers,load):
    """Load only explicitly selected supported, unstripped endpoint documents."""
    need(0<len(pairs)<=MAX_PAIRS and len(pairs)==len(set(pairs)),"pair_bound")
    need(all(type(p) is tuple and len(p)==2 and all(type(i) is int and i!=0 for i in p)
             for p in pairs),"pair_shape")
    wanted={i for p in pairs for i in p if i in headers and not headers[i][1]
            and headers[i][0] in TRANSFORM_CLASSES}
    docs=load(wanted) if wanted else {}
    need(set(docs)==wanted,"load_partition")
    c=Counter(classify(p,q,headers,docs) for p,q in pairs)
    return dict(pairs=len(pairs),distinct_documents_loaded=len(wanted),
                outcome_columns=list(OUTCOMES),outcomes=[c[i] for i in range(len(OUTCOMES))],
                projection_authorized=False,original_scene_loaded=False,
                callback_safety_verified=False,external_resolution_verified=False,
                production=False,device=False,XAPK=False)

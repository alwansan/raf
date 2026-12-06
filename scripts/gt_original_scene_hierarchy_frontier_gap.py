"""Bounded coverage gap and non-child reciprocal structural controls.

Never infer runtime ownership, callback safety, or dependency dispensability.
All identifiers stay private; callers may publish aggregate counts only.
"""
import yaml
from scripts.gt_original_scene_dependency_frontier import COMPONENTS, LABELS
from scripts.gt_original_scene_consumer_admission import mapping, parse_document, need
from scripts.gt_original_scene_hierarchy_reciprocity import local_pointer, classify, MAX_PAIRS
from scripts.gt_original_scene_hierarchy_original_audit import select_pairs

MAX_GAP_PARENTS = 24
OUTCOMES = ("missing_header", "stripped_header", "wrong_class",
            "invalid_document", "owner_mismatch", "component_missing",
            "component_duplicate", "reciprocal")
TRANSFORMS = frozenset((4, 224))

def uncovered_parent_pairs(candidates, selected):
    """One deterministic *new* pair per previously unrepresented parent."""
    need(all(type(p) is tuple and len(p)==2 and
             all(type(i) is int and i!=0 for i in p) for p in candidates),
         "candidate_shape")
    need(list(selected)==select_pairs(candidates), "prior_selection_replay")
    represented = {p for p, _ in selected}
    missing = {}
    for p,c in sorted(candidates):
        if p not in represented:
            missing.setdefault(p,c)
    need(len(missing)<=MAX_GAP_PARENTS, "gap_bound")
    out=sorted(missing.items())
    need(not set(out)&set(selected), "gap_overlap")
    return out

def owner_outcome(component, owner, headers, docs):
    """Exact component.m_GameObject and unique GameObject.m_Component entry."""
    if component not in headers or owner not in headers:return 0
    if headers[component][1] or headers[owner][1]:return 1
    if headers[component][0] not in COMPONENTS or headers[owner][0]!=1:return 2
    try:
        need(component!=owner and component!=0 and owner!=0,"identity")
        a=parse_document(docs[component],LABELS[headers[component][0]])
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
    except (KeyError,ValueError,UnicodeError,yaml.YAMLError,RecursionError):
        return 3
    if back!=owner:return 4
    n=ids.count(component)
    if n==0:return 5
    if n!=1:return 6
    if len(ids)!=len(set(ids)):return 3
    return 7

def classify_nonchild(route, source, target, headers, docs):
    """Preserve unadmitted/other routes rather than loading or guessing them."""
    need(type(route) is int and route in (0,1,2,4,5),"nonchild_route")
    if route==0:return ("ownership",owner_outcome(source,target,headers,docs))
    if route==1:return ("ownership",owner_outcome(target,source,headers,docs))
    if route==2:return ("hierarchy",classify(target,source,headers,docs))
    return ("unresolved",None)

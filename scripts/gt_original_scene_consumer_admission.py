"""Read-only admission audit for exact original scene consumer documents.

A structural candidate is NOT an admitted scene, script execution proof, or
runtime binding. Unknown dependencies are retained in aggregate partitions;
no projection or original scene import is performed by this module.
"""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
import yaml
from scripts.gt_full_nonfft_scene_documents import (
    HEADER,LIMIT,HARD_DOCUMENT_LIMIT,bounded_line,document_rows,
)
from scripts.gt_full_nonfft_scene_script_lineage import exact_pointer
from scripts.gt_original_script_compute_import_join import capture_pins, prior, script_receipt
from scripts.gt_original_script_scene_destination_join import pairs, relative
from scripts.gt_full_nonfft_consumer_census import fingerprint, safe
from scripts.gt_original_script_base_forward import read_json, need

GUID=re.compile(r"[0-9a-f]{32}\Z")
DECIMAL=re.compile(r"-?(?:0|[1-9][0-9]*)\Z")
KEY=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,255}\Z")
STR="tag:yaml.org,2002:str"
INT="tag:yaml.org,2002:int"
PARTS=("null","owner_gameobject","other_local","script","target_compute","other_external")

def mapping(node):
    need(isinstance(node,yaml.nodes.MappingNode),"mapping")
    out={}
    for k,v in node.value:
        need(isinstance(k,yaml.nodes.ScalarNode) and k.tag==STR and k.value not in out,"mapping_key")
        out[k.value]=v
    return out

def parse_document(body,label):
    need(type(body) is bytes and 0<len(body)<=LIMIT,"document_bound")
    s=body.decode("utf-8")
    for tok in yaml.scan(s,Loader=yaml.SafeLoader):
        need(not isinstance(tok,(yaml.tokens.AnchorToken,yaml.tokens.AliasToken,
            yaml.tokens.TagToken,yaml.tokens.DirectiveToken)),"yaml_token")
    root=mapping(yaml.compose(s,Loader=yaml.SafeLoader))
    need(set(root)=={label},"document_root")
    return mapping(root[label])

def integer(node):
    need(isinstance(node,yaml.nodes.ScalarNode) and node.tag==INT and DECIMAL.fullmatch(node.value),"integer")
    n=int(node.value);need(-2**63<=n<2**63,"integer_bound")
    return n

def pointer(vals):
    """Admit only exact Unity local/external PPtr grammar; reject mixed shapes."""
    need(set(vals) in ({"fileID"},{"fileID","guid","type"}),"pointer_keys")
    local=integer(vals["fileID"])
    if len(vals)==1:return (local,None,None)
    g=vals["guid"];t=integer(vals["type"])
    need(isinstance(g,yaml.nodes.ScalarNode) and GUID.fullmatch(g.value) and
         int(g.value,16)>0 and local!=0 and t in (2,3),"external_pointer")
    return (local,g.value,t)

def pointers(fields):
    out=[];nodes=0
    def visit(node,path,depth):
        nonlocal nodes
        nodes+=1;need(nodes<=200000 and depth<=48,"node_bound")
        if isinstance(node,yaml.nodes.MappingNode):
            vals=mapping(node)
            if "fileID" in vals:
                out.append((path,pointer(vals)))
                need(len(out)<=4096,"pointer_bound")
                return
            for k,v in vals.items():visit(v,path+(k,),depth+1)
        elif isinstance(node,yaml.nodes.SequenceNode):
            for i,v in enumerate(node.value):visit(v,path+(i,),depth+1)
        else:need(isinstance(node,yaml.nodes.ScalarNode),"node_kind")
    for k,v in fields.items():visit(v,(k,),0)
    return out

def scan(path,selected,guids):
    """Keep only selected private documents; index scene-local headers, bounded."""
    safe(path)
    need(path.is_file() and 0<len(selected)<=128 and guids and all(GUID.fullmatch(g) for g in guids),"scan_args")
    probe=re.compile(rb"|".join(g.encode() for g in sorted(guids)),re.I)
    headers={};docs={};active=None;body=bytearray()
    def finish():
        if active is not None:
            need(active not in docs and body,"selected_document")
            docs[active]=bytes(body)
    with path.open("rb") as f:
        while True:
            line,long=bounded_line(f,probe,LIMIT)
            if long:
                need(active is None,"selected_document_bound");continue
            if not line:break
            m=HEADER.fullmatch(line)
            if m:
                finish();body.clear()
                cls,local=int(m[1]),int(m[2])
                need(local!=0 and -2**63<=local<2**63 and local not in headers and len(headers)<HARD_DOCUMENT_LIMIT,"header_identity")
                stripped=line.rstrip(b"\r\n").endswith(b" stripped")
                headers[local]=(cls,stripped)
                active=local if local in selected else None
                continue
            need(not line.startswith(b"---"),"header")
            if active is not None:
                need(len(body)+len(line)<=LIMIT,"selected_document_bound");body.extend(line)
        finish()
    need(set(docs)==selected,"selected_document_missing")
    return headers,docs

def inspect(body,local,rows,guids,script_guid):
    need(rows and all(r["scene_local_id"]==local and r["field_shape"]=="direct" and
         tuple(r["field_path"])==("MonoBehaviour",r["field"]) and KEY.fullmatch(r["field"]) for r in rows),"rows")
    wanted={(r["field"],r["target_guid"]) for r in rows}
    need(len(wanted)==len(rows),"duplicate_row")
    # Replay the already accepted structural parser; compare every known target row.
    structural=document_rows(body,guids,2,114,local)
    need({(r[2][1],r[3]) for r in structural if len(r[2])==2 and r[2][0]=="MonoBehaviour"}==wanted
         and len(structural)==len(rows) and all(r[4] for r in structural),"compute_replay")
    need(exact_pointer(body)==(script_guid,11500000,3),"script_replay")
    fields=parse_document(body,"MonoBehaviour")
    seen=set();counts=Counter();locals_=[];owner=None
    for path,(file,g,t) in pointers(fields):
        if path==("m_Script",):
            need((file,g,t)==(11500000,script_guid,3),"script")
            cat="script"
        elif len(path)==1 and (path[0],g) in wanted:
            need((file,t)==(7200000,2),"compute")
            seen.add((path[0],g));cat="target_compute"
        elif path==("m_GameObject",):
            need(g is None and file!=0,"owner")
            owner=file;cat="owner_gameobject";locals_.append((file,cat))
        elif g is None and file==0:cat="null"
        elif g is None:
            cat="other_local";locals_.append((file,cat))
        else:cat="other_external"
        counts[cat]+=1
    need(seen==wanted and counts["script"]==1 and counts["owner_gameobject"]==1 and owner is not None,"consumer_partition")
    return counts,locals_,owner

def owner_backlink(body,local):
    fields=parse_document(body,"GameObject")
    arr=fields.get("m_Component")
    need(isinstance(arr,yaml.nodes.SequenceNode) and 0<len(arr.value)<=4096,"owner_components")
    ids=[]
    for node in arr.value:
        d=mapping(node);need(set(d)=={"component"},"owner_component")
        ref=pointer(mapping(d["component"]));need(ref[0]!=0 and ref[1:]==(None,None),"owner_component")
        ids.append(ref[0])
    need(len(ids)==len(set(ids)),"duplicate_owner_component")
    return local in ids

def census_scene(path,rows,targets,script_guid):
    by=defaultdict(list)
    for r in rows:by[r["scene_local_id"]].append(r)
    guids=set(targets)
    headers,docs=scan(path,set(by),guids)
    result=Counter();partition=Counter()
    owners={};minimal=set()
    for local,body in docs.items():
        cls,stripped=headers[local];need(cls==114,"consumer_class")
        counts,links,owner=inspect(body,local,by[local],guids,script_guid)
        partition.update(counts);result["documents"]+=1
        result["stripped_consumers"]+=int(stripped)
        result["documents_with_other_external"]+=int(counts["other_external"]>0)
        result["documents_with_other_local"]+=int(counts["other_local"]>0)
        for target,cat in links:
            hit=headers.get(target)
            result["resolved_local_links"]+=int(hit is not None)
            result["missing_local_links"]+=int(hit is None)
            if cat=="owner_gameobject":
                result["owner_missing"]+=int(hit is None)
                result["owner_wrong_class"]+=int(hit is not None and hit[0]!=1)
                result["owner_stripped"]+=int(hit is not None and hit[0]==1 and hit[1])
                if hit==(1,False):owners[local]=owner
        # This counts necessary prerequisites, never authorizes actual import.
        if not stripped and not counts["other_local"] and not counts["other_external"] and local in owners:
            minimal.add(local)
    if owners:
        owner_headers,owner_docs=scan(path,set(owners.values()),guids)
        need(owner_headers==headers,"header_replay")
        for local,owner in owners.items():
            linked=owner_backlink(owner_docs[owner],local)
            result["owner_backlink_exact"]+=int(linked)
            result["owner_backlink_missing"]+=int(not linked)
            result["minimal_direct_dependency_candidates"]+=int(linked and local in minimal)
    need(partition["target_compute"]==len(rows) and partition["script"]==result["documents"] and
         partition["owner_gameobject"]==result["documents"],"partition")
    need(result["resolved_local_links"]+result["missing_local_links"]==partition["owner_gameobject"]+partition["other_local"],"local_partition")
    need(sum(result[k] for k in ("owner_missing","owner_wrong_class","owner_stripped","owner_backlink_exact","owner_backlink_missing"))==result["documents"],"owner_partition")
    return dict(reference_rows=len(rows),documents=result["documents"],pointer_partition=[partition[k] for k in PARTS],
        stripped_consumers=result["stripped_consumers"],documents_with_other_external=result["documents_with_other_external"],
        documents_with_other_local=result["documents_with_other_local"],local_link_partition=[result["resolved_local_links"],result["missing_local_links"]],
        owner_partition=[result[k] for k in ("owner_missing","owner_wrong_class","owner_stripped","owner_backlink_missing","owner_backlink_exact")],
        minimal_direct_dependency_candidates=result["minimal_direct_dependency_candidates"])

def observe(a):
    stage="prior"
    try:
        old=prior()
        # Reuse exact authenticated script proof and source/trace pin admission.
        stage="capture"
        p=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        wanted=capture_pins(a,p)
        stage="script_receipt"
        q=read_json(a.script_result,65536);script_receipt(q);need(q==old,"script_replay")
        stage="documents"
        results=[]
        for rel in sorted({r["scene_rel"] for r in p["rows"]}):
            selected=[r for r in p["rows"] if r["scene_rel"]==rel]
            src=a.project/relative(rel);need(fingerprint(src)==tuple(p["files"][rel]),"scene_pin")
            results.append(census_scene(src,selected,p["targets"],p["query"]["guid"]))
            need(fingerprint(src)==tuple(p["files"][rel]),"scene_rehash")
        stage="final_pins"
        need(capture_pins(a,p)==wanted and pairs(p["rows"],p["query"],p["targets"])==wanted,"capture_replay")
        need(len(results)==3 and all(r["reference_rows"]==3 for r in results),"scene_population")
        # Sorted counts only; no original paths, IDs, field names, or bytes.
        return dict(status="OBSERVED_ORIGINAL_SCENE_CONSUMER_DEPENDENCY_ADMISSION_CENSUS",scene_count=3,reference_rows=9,
            pointer_columns=list(PARTS),scene_aggregates=sorted(results,key=lambda r:json.dumps(r,sort_keys=True)),
            original_export_unchanged=True,projection_authorized=False,script_callback_safety_verified=False,
            original_scene_loaded=False,semantic_binding_verified=False,dispatch_executed=False,production=False,device=False,XAPK=False)
    except Exception:
        return dict(status="INCONCLUSIVE_ORIGINAL_SCENE_CONSUMER_DEPENDENCY_ADMISSION_CENSUS",failure_stage=stage,
            projection_authorized=False,original_scene_loaded=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","trace","script-result","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    r=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(r,f,sort_keys=True)
    print("GT_ORIGINAL_SCENE_CONSUMER_ADMISSION "+json.dumps(r,sort_keys=True))
    return 0 if r["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())

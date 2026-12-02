"""G6 level6 seven Lights: authenticated source to actual same-export YAML, CPU only."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path

from tools.gt_light_same_export import audit as same
from tools.gt_original_light_hierarchy.audit import Graph,kind,local,ref,qnorm
from tools.gt_remaining_scene_lighting.audit import hash_file

SCENE = "level6"
PINS = {k:v for k,v in same.PINS.items()
        if k in ("globalgamemanagers","globalgamemanagers.assets","sharedassets6.assets")}
PINS.update({
    "level6":(2470032,"fcafc8d31a023b539076bd64c08089a4d1b4d475fdf46b7aa20c76141c7b76c9","2077e6084a784606a36630694b25191571443d6c"),
    "sharedassets7.assets":(203045,"6a8e2f2dfe9eee79db739af8c57c5f571c3b9f4e221a6c498b3cc9129137a59f","f85248202af89e7f5d81d46693a8ccf3d163ab7d")})
LIGHTS=7
MAX_SELECTED=10000
EXPECTED={"enabled_active_hierarchy":5,"enabled_inactive_self":2}
require=same.require
HISTORY=Path("clients/GT/sessions/20261202-final-light-hierarchy/actual-46819000207.json")

def history():
    raw=HISTORY.read_bytes()
    require(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()=="94ce95dfbae8951d128ca3cd6d93db15b854a3e6","history_pin")
    h=json.loads(raw)
    require(h["run"]==46819000207 and h["job"]==143247711470,"history_run")
    l=h["official_aggregate"]["levels"]["6"]; c=l["counts"]
    require(l["source_verified"] is True and l["status"]=="PASS_COMPLETE_SOURCE_HIERARCHY" and
            l["sha256"]==PINS[SCENE][1] and l["bytes"]==PINS[SCENE][0] and
            c["light_headers"]==7 and c["light_enabled_yes"]==7 and
            c["serialized_light_and_hierarchy_active"]==5 and c["serialized_light_and_hierarchy_inactive"]==2 and
            c["owner_self_active_no"]==2 and c["hierarchy_node_active_schema_bool"]==47 and
            c["nonuniform_scale_on_chain"]==1 and l["root_depth_histogram"]=={"4":1,"6":6},
            "history_population")

def category(enabled,self_active,hierarchy_active):
    require(all(type(x) is bool for x in (enabled,self_active,hierarchy_active))
            and (self_active or not hierarchy_active),"activation_schema")
    if enabled and hierarchy_active:return "enabled_active_hierarchy"
    if not enabled and hierarchy_active:return "disabled_active_hierarchy"
    if not enabled:return "disabled_inactive_hierarchy"
    if not self_active:return "enabled_inactive_self"
    return "enabled_inactive_ancestor"

def source_model(objects):
    g=Graph(objects)
    ids=sorted(i for i,o in g.table.items() if kind(o)==("Light",108))
    require(len(ids)==LIGHTS,"source_light_population")
    out={};chains=set();owned=defaultdict(list);depths=Counter();classes=Counter();visits=0;nonuniform=0
    for lid in ids:
        d=g.body(lid);owner=local(d["m_GameObject"],g.table,{("GameObject",1)})
        require(lid in g.ids(owner),"source_light_reciprocity")
        t=g.transform_for(owner);chain=g.chain(t,owner)
        require(all(type(x[0]) is bool for x in chain),"source_active_unknown")
        visits+=len(chain);depths[str(len(chain)-1)]+=1
        fields=same.light(d)
        scales=[same.vector(x[2]["m_LocalScale"],same.XYZ) for x in chain]
        nonuniform+=any(max(v)-min(v)>1e-6 for v in scales)
        classes[category(fields["m_Enabled"],chain[0][0],all(x[0] for x in chain))]+=1
        out[lid]={"class":108,"owner":owner,"fields":fields};owned[owner].append(lid)
        i=t
        while i is not None:
            chains.add(i);i=g.node(i)[3]
    require(visits==47 and depths=={"4":1,"6":6} and classes==EXPECTED
            and nonuniform==1 and 1<=len(owned)<=LIGHTS,"source_activation_population")
    # Union the exact chains first; shared ancestors are never duplicated or
    # overwritten by a weaker adjacent-child record.
    for i in sorted(chains):
        go,active,schema,parent,kids,d=g.node(i)
        require(type(active) is bool and schema=="bool","source_active_unknown")
        ordered=[ref(x) for x in d["m_Children"]]
        require(len(ordered)==len(kids) and set(ordered)==kids,"source_children_schema")
        trs={k:same.vector(d[k],keys) for k,keys in same.FIELDS.items()}
        qnorm(trs["m_LocalRotation"])
        require(go not in out and i not in out,"source_identity_alias")
        out[go]={"class":1,"active":active,"components":[i]+sorted(owned[go])}
        out[i]={"class":kind(g.table[i])[1],"owner":go,"parent":parent,"children":ordered,"trs":trs}
    for i in sorted(chains):
        for child in out[i]["children"]:
            require(g.node(child)[3]==i,"source_child_parent_not_reciprocal")
            if child not in out:out[child]={"class":kind(g.table[child])[1],"parent":i}
    require(LIGHTS+2*len(chains)<=len(out)<=MAX_SELECTED,"selected_object_budget")
    return out


@contextmanager
def scope():
    saved=(same.SCENE,same.PINS,same.source_model)
    same.SCENE,same.PINS,same.source_model=SCENE,PINS,source_model
    try:
        yield
    finally:
        same.SCENE,same.PINS,same.source_model=saved

def authenticate(source,destination):
    history()
    with scope():
        return same.authenticate(source,destination)

def same_export(a):
    history()
    for name,(size,digest,blob) in PINS.items():
        require(hash_file(a.source/"Raft_Data"/name,size,blob)==digest,"staged_provider_pin")
    with scope():
        return same.run(a)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","project","trace","w1","b02","output"):
        p.add_argument("--"+k,type=Path,required=True)
    raise SystemExit(same_export(p.parse_args()))

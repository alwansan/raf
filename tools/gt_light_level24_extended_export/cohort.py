"""Source-only level24 cohort, exact prior source reader and pins; no Editor code."""
from collections import Counter,defaultdict
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
from tools.gt_light_same_export import audit as same
from tools.gt_original_light_hierarchy.audit import Graph,kind,local,ref,qnorm
from tools.gt_remaining_scene_lighting.audit import hash_file

SCENE="level24"
MANIFEST="4201fda426d80caba36c275ceaddb440b05c5b4e"
PINS={
    "level24":(2803016,"6a06f3e95da765e89ded81c13837cd3de5844969c131ea02e59c38dbda22fc5d","a23575b75541b4045860e2e7d172fa6d836a2d7c"),
    "globalgamemanagers":(1914356,"6d1288cd08b91d8c321ed2526503404b64b978819985b9b7fa5a9a146c29a8f5","ca92aec8af79dc1d315e5df4ccaafa4f6fe0898f"),
    "globalgamemanagers.assets":(758412,"b549af329d48244d80f28cb3cce6cd0b17769176081c249dc4646e1d62c58e28","4eabb7cb093ead2f2b0c8f3451dd953a9f5ff0c9"),
    "sharedassets6.assets":(6607272,"0476792cfeffac19d16e920011ed8d2fb2da62973c2f09a8689bc59e1ac4b632","abfd708f9bb5f5b7287ce4e1df524f816ed5d456"),
    "sharedassets24.assets":(7987136,"a28921562b0d64a0c5aeddfabd7a50c2695d9e9422725c19df9c786f8fdd6bdc","73c5f924b78cc0567eb8b8a707839930dc723841"),
    "sharedassets25.assets":(17611892,"b29ec028607fe74f9b0ac6fe55d0e565e26b29ac520bd80732c5a3bc851f7f67","20b830a4e809d94b53e2620f1de77b8d42731fa3"),
}

require=same.require
SOURCE_SHA=PINS[SCENE][1]
EXPECTED={"disabled_active_hierarchy":6,"enabled_inactive_self":3}
HIST=Path("clients/GT/sessions/20261128-original-light-hierarchy/evidence.json")
TOGGLE=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46398031855.json")
READER=Path("tools/gt_light_inactive_editor/audit.py")
PINS_ORIGIN=Path("tools/gt_ambient_same_export/audit.py")

def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def validate_origin():
    for path,digest in ((HIST,"7da181590265b2fef0401c41f45cb75ef61deeb1"),(TOGGLE,"afcf2faefa3434697195c6fe5997fb51fe2d8c91"),(READER,"c8b4923f6f85cf31e56ef3d5d46c87072c089330"),(PINS_ORIGIN,"1485a9ad7bd60d2d8d8fcb21e75ff64f2ca23737")):
        require(git_blob(path.read_bytes())==digest,"historical_pin")
    original=READER.read_text()
    local=Path(__file__).read_text()
    start=original.index("def category(")
    end=original.index("\ndef world_rows(",start)
    require(original[start:end] in local,"cohort_reader_exact_copy")
    origin=PINS_ORIGIN.read_text()
    require(origin[origin.index('SCENE="level24"'):origin.index("COLORS=")] in local,"source_pins_exact_copy")

def history():
    validate_origin()
    h=json.loads(HIST.read_text());q=json.loads(TOGGLE.read_text())
    level=h["actual_report"]["levels"]["24"];c=level["counts"]
    require(h["run"]==46091060299 and h["execution_head"]=="308492e0b5fc28b5696ce672d80cfe58ab258269"
        and level["sha256"]==SOURCE_SHA and level["source_verified"] is True and c["light_headers"]==9
        and c["light_enabled_no"]==6 and c["light_enabled_yes"]==3
        and c["hierarchy_active_no"]==3 and c["hierarchy_active_yes"]==6
        and c["owner_self_active_no"]==3 and c["serialized_light_and_hierarchy_inactive"]==9
        and c["hierarchy_node_active_schema_bool"]==43,"previous_source_census")
    require(q["run"]==46398031855 and q["head"]=="955d2ca6b36322004bfb43d316aba761f817f42a"
        and q["status"]=="OBSERVED_REVERSIBLE_TOGGLE_DRAWER_COUNTERFACTUAL"
        and q["exact_counterfactual_pixel_cases"]==q["exact_restored_pixel_cases"]==4
        and q["editor_rollback_exact"] is True and q["strict_original_batch_accepted"] is False,
        "previous_toggle_actual")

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
    require(len(ids)==9,"source_light_population")
    out={};chains=set();owned=defaultdict(list);depths=Counter();classes=Counter();visits=0
    for lid in ids:
        d=g.body(lid);owner=local(d["m_GameObject"],g.table,{("GameObject",1)})
        require(lid in g.ids(owner),"source_light_reciprocity")
        t=g.transform_for(owner);chain=g.chain(t,owner)
        require(all(type(x[0]) is bool for x in chain),"source_active_unknown")
        visits+=len(chain);depths[str(len(chain)-1)]+=1
        fields=same.light(d)
        classes[category(fields["m_Enabled"],chain[0][0],all(x[0] for x in chain))]+=1
        out[lid]={"class":108,"owner":owner,"fields":fields};owned[owner].append(lid)
        i=t
        while i is not None:
            chains.add(i);i=g.node(i)[3]
    require(visits==43 and depths=={"3":6,"5":2,"6":1} and classes==EXPECTED
            and len(owned)==9,"source_activation_population")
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
    require(9+2*len(chains)<=len(out)<=10000,"selected_object_budget")
    return out

@contextmanager
def scope():
    # This standalone diagnostic reuses pinned, reviewed comparison/staging
    # functions without altering the original level38 scripts or their proofs.
    original=(same.SCENE,same.PINS,same.source_model)
    same.SCENE,same.PINS,same.source_model=SCENE,PINS,source_model
    try:yield
    finally:same.SCENE,same.PINS,same.source_model=original

def authenticate(source,destination):
    history()
    with scope():return same.authenticate(source,destination)

def same_export(x):
    history()
    with scope():return same.run(x)


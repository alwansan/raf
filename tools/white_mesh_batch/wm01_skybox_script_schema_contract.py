"""Locate the first exact serialization discrepancy and test version-matched
native engine subtree candidates. No scanning for plausible raw values, no
guessing offsets, no source identities or bytes published. A matched built-in
type name does not alone prove managed script serialization equivalence.
"""
import argparse,contextlib,json,struct,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_script_pointer_prefix as prefix
from tools.white_mesh_batch import wm01_skybox_script_binary_walk as walk
from tools.white_mesh_batch import wm01_skybox_script_typetree as prior

need=prior.need
# Only engine types with well-defined class-database layouts. No arbitrary
# custom type or fuzzy matching across different type names.
NATIVE={"Gradient","GradientNEW","AnimationCurve","AnimationCurveTpl","AnimationCurveTpl<float>","Keyframe","KeyframeTpl<float>"}
# Fixed built-in public Unity class IDs, not source object IDs.
CLASS_IDS=(20,21,23,48,74,96,108,111,120,137,198,199,205,212,213,222,223,224,225,226,227,228,229,230,231,232,233,238,240,258,320)

def history():
    prefix.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47637966916.json").read_text());q=r["observation"]
    need(r["run_id"]==47637966916 and r["conclusion"]=="success" and q["distinct_direct_field_candidates"]==18 and q["distinct_fields_with_both_prefix_values"]==0)
    r=json.loads(Path("clients/WHITE_MESH/actual-47640520477.json").read_text());q=r["observation"]
    need(r["run_id"]==47640520477 and r["conclusion"]=="success" and q["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_CALL_PATHS")
    return q

def descendants(root):
    stack=[root];count=0
    while stack:
        n=stack.pop();count+=1;need(count<=250000)
        yield n;stack.extend(reversed(n.m_Children))

def shape(n,root=True,depth=0):
    need(depth<=40)
    # No root field name or root contextual padding in a native type match.
    return (n.m_Type,"" if root else n.m_Name,False if root else walk.aligned(n),tuple(shape(c,False,depth+1) for c in n.m_Children))

def type_label(n):
    if n.m_Type in NATIVE:return n.m_Type
    return walk.category(n)

def templates(version):
    from UnityPy.helpers.Tpk import get_typetree_node
    index=defaultdict(dict);ok=0;unavailable=0
    for cid in CLASS_IDS:
        try:root=get_typetree_node(cid,version)
        except (KeyError,ValueError,AssertionError):unavailable+=1;continue
        ok+=1
        for n in descendants(root):
            if n.m_Type in NATIVE and n.m_Children:
                index[n.m_Type].setdefault(shape(n),n)
    return index,dict(builtin_classes_read=ok,builtin_classes_unavailable=unavailable,template_shapes={k:len(v) for k,v in sorted(index.items())})

def clone(n,level,children=None,name=None,flag=None):
    from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
    return N(level,n.m_Type,n.m_Name if name is None else name,n.m_ByteSize,n.m_Version,
        list(n.m_Children) if children is None else children,m_MetaFlag=(n.m_MetaFlag or 0) if flag is None else flag)

def relevel(n,level):
    return clone(n,level,[relevel(c,level+1) for c in n.m_Children])

def normalized(root,index):
    stats=Counter()
    def visit(n):
        if n.m_Type in NATIVE:
            stats["native_occurrences"]+=1
            candidates=index.get(n.m_Type,{})
            key=shape(n)
            if key in candidates:stats["exact_shape_occurrences"]+=1
            elif len(candidates)==1:
                stats["different_unique_template_occurrences"]+=1
                sample=next(iter(candidates.values()))
                # Preserve original outer name, type and contextual alignment.
                # Only replace child layout with the unique exact-version
                # class-database subtree of the same engine type.
                return clone(n,n.m_Level,[relevel(c,n.m_Level+1) for c in sample.m_Children])
            elif not candidates:stats["template_unavailable_occurrences"]+=1
            else:stats["ambiguous_template_occurrences"]+=1
        return clone(n,n.m_Level,[visit(c) for c in n.m_Children])
    return visit(root),dict(stats)

def inspect_prefix(raw,endian,node,head,fields,assetsfile=None):
    """Stop at first failed canonical prefix. Never use later guessed offsets.
    Compare independent bounded read and native strict read and both writes.
    """
    from UnityPy.helpers import TypeTreeHelper as T
    from UnityPy.streams import EndianBinaryReader,EndianBinaryWriter
    children=list(node.m_Children);need(len(children)<=128)
    names=[c.m_Name for c in children];need(len(names)==len(set(names)) and set(fields)<=set(names))
    w=walk.Walker(raw,endian);d={}
    q=dict(children=len(children),body_bytes=len(raw),verified_children=0,verified_prefix_bytes=0,verified_texture_fields=0,state="prefix_unproved")
    for i,c in enumerate(children):
        start=w.pos
        try:d[c.m_Name]=w.read(c,1)
        except walk.Stop as e:
            q.update(state="bounded_reader_stopped",failure_category=e.kind,failure_reason=e.reason,failed_child_ordinal=i+1,failed_child_type=type_label(c))
            break
        if i==len(children)-1 and walk.aligned(node):w.align("root")
        # Re-read the exact cumulative span, with an artificial root that
        # cannot introduce an extra alignment at partial boundaries.
        p=clone(node,node.m_Level,children[:i+1],flag=(node.m_MetaFlag or 0) if i==len(children)-1 else 0)
        span=raw[:w.pos]
        try:
            other=T.read_typetree(p,EndianBinaryReader(span,endian=endian),as_dict=True,byte_size=len(span),check_read=True,assetsfile=assetsfile)
            a=EndianBinaryWriter(endian=endian);T.write_typetree(d,p,a,assetsfile)
            b=EndianBinaryWriter(endian=endian);T.write_typetree(other,p,b,assetsfile)
        except Exception as e:
            q.update(state="native_read_write_failed",failure_error=prior.safe_error(e),failed_child_ordinal=i+1,failed_child_type=type_label(c))
            break
        if a.bytes!=span or b.bytes!=span:
            q.update(state="prefix_roundtrip_mismatch",failed_child_ordinal=i+1,failed_child_type=type_label(c),
                independent_writer_exact=a.bytes==span,native_writer_exact=b.bytes==span,
                independent_writer_extent=len(a.bytes),native_writer_extent=len(b.bytes))
            break
        # Header and texture identities must agree as soon as reached.
        if any(k in d and (d[k]!=head[k] or other.get(k)!=head[k]) for k in head):
            q.update(state="header_mismatch",failed_child_ordinal=i+1,failed_child_type=type_label(c));break
        if any(k in d and (not prefix.operand.ownership.ptr(d[k]) or d[k]!=other.get(k)) for k in fields):
            q.update(state="texture_pointer_disagreement",failed_child_ordinal=i+1,failed_child_type=type_label(c));break
        q.update(verified_children=i+1,verified_prefix_bytes=w.pos,verified_texture_fields=sum(k in d for k in fields))
    else:
        q["state"]="full_body_two_reader_roundtrip_exact" if w.pos==len(raw) else "trailing_bytes"
    q["bytes_consumed"]=w.pos;q["remaining_bytes"]=len(raw)-w.pos;q["nonzero_alignment_bytes"]=w.nonzero_padding
    if "failed_child_ordinal" in q:
        c=children[q["failed_child_ordinal"]-1]
        q["failed_child_subtree_nodes"]=sum(1 for _ in descendants(c))
        q["failed_child_native_types"]=dict(Counter(n.m_Type for n in descendants(c) if n.m_Type in NATIVE))
        q["failed_child_node_categories"]=dict(Counter(walk.category(n) for n in descendants(c)))
    return q

def run(a,o):
    history();old=prefix.decode;catalogs={};observations=[]
    def decode(obj,head,identity,fields,paths,generators):
        partial,q=old(obj,head,identity,fields,paths,generators)
        need(partial is not None and q["prefix"]["admission"]=="metadata_prefix_two_readers_roundtrip_exact")
        a,n,c=identity;v=obj.assets_file.unity_version;need(v=="2021.3.45f2")
        gen,_=generators[(v,a)];node=prior.graft(obj._get_typetree_node(),gen.get_nodes_up(a,n+"."+c if n else c),fields)
        if v not in catalogs:catalogs[v]=templates(obj.assets_file.version)
        index,cat=catalogs[v];raw=obj.get_raw_data()
        base=inspect_prefix(raw,obj.reader.endian,node,head,fields,obj.assets_file)
        need(base["verified_children"]>=13 and base["verified_prefix_bytes"]>=140 and base["verified_texture_fields"]==5)
        replacement,stats=normalized(node,index)
        need([x.m_Name for x in replacement.m_Children]==[x.m_Name for x in node.m_Children])
        changed=stats.get("different_unique_template_occurrences",0)
        trial=inspect_prefix(raw,obj.reader.endian,replacement,head,fields,obj.assets_file) if changed else base.copy()
        observations.append(dict(body_bytes=len(raw),baseline=base,version_matched_native_candidate=trial,substitution_counts=stats,
            candidate_prefix_improved=trial["verified_children"]>base["verified_children"],candidate_full_body_exact=trial["state"]=="full_body_two_reader_roundtrip_exact"))
        return partial,q
    prefix.decode=decode
    try:prefix.run(a,o)
    finally:prefix.decode=old
    need(o["status"]=="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX" and len(observations)==2 and len(catalogs)==1)
    old_receipt=json.loads(Path("clients/WHITE_MESH/actual-47634315545.json").read_text())["observation"]
    need(o["prefix_candidate_groups"]==old_receipt["prefix_candidate_groups"] and o["script_layout"]==old_receipt["script_layout"])
    observations.sort(key=lambda x:x["body_bytes"])
    o["native_schema_catalog"]=next(iter(catalogs.values()))[1];o["schema_comparison"]=observations
    o["both_candidate_bodies_exact"]=all(x["candidate_full_body_exact"] for x in observations)
    o.update(status="OBSERVED_SKYBOX_SCRIPT_SCHEMA_CONTRACT",phase="complete",full_script_layout_verified=False,original_native_type_equivalence_verified=False,actual_numeric_values_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=prior.safe_error(e),failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_SCRIPT_SCHEMA_CONTRACT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_SCRIPT_SCHEMA_CONTRACT" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_native_candidate_and_exact_roundtrip(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def f(l,t,n,ch=None,flag=0):return N(l,t,n,-1,1,ch or [],m_MetaFlag=flag)
        ptr=f(1,"PPtr<Texture2D>","tex",[f(2,"int","m_FileID"),f(2,"SInt64","m_PathID")])
        wrong=f(1,"Gradient","g",[f(2,"int","a")])
        correct=f(1,"Gradient","native",[f(2,"int","a"),f(2,"int","b")])
        node=f(0,"MonoBehaviour","Base",[ptr,wrong,f(1,"float","last")])
        raw=struct.pack("<iqiif",2,42,5,6,1.25)
        q=inspect_prefix(raw,"<",node,{},{"tex"})
        self.assertEqual(q["state"],"trailing_bytes")
        repaired,s=normalized(node,{"Gradient":{shape(correct):correct}})
        self.assertEqual(s["different_unique_template_occurrences"],1)
        self.assertEqual(repaired.m_Children[1].m_Name,"g")
        self.assertEqual(inspect_prefix(raw,"<",repaired,{},{"tex"})["state"],"full_body_two_reader_roundtrip_exact")
        other=f(1,"Gradient","another",[f(2,"int","a"),f(2,"float","b")])
        amb,st=normalized(node,{"Gradient":{shape(correct):correct,shape(other):other}})
        self.assertEqual(st["ambiguous_template_occurrences"],1);self.assertEqual(shape(amb),shape(node))
    def test_first_noncanonical_prefix(self):
        node=walk.Controls().fixture()
        raw=struct.pack("<B3si4siqiff",1,b"abc",4,b"Test",2,42,2,1.5,2.5)
        q=inspect_prefix(raw,"<",node,{"enabled":True},{"tex"})
        self.assertEqual(q["state"],"prefix_roundtrip_mismatch");self.assertEqual(q["verified_children"],0)
    def test_public_version_catalog(self):
        # UnityPy 1.23.0 uses a four-integer SerializedFile.version tuple,
        # not the later UnityVersion helper. Match the actual reader API.
        from types import SimpleNamespace
        from UnityPy.files.SerializedFile import SerializedFile
        from importlib.metadata import version
        self.assertEqual(version("UnityPy"),"1.23.0")
        asset=SimpleNamespace()
        SerializedFile.set_version(asset,"2021.3.45f2")
        self.assertEqual(asset.version,(2021,3,45,2))
        _,q=templates(asset.version)
        self.assertGreater(q["builtin_classes_read"],0)
        self.assertEqual(q["builtin_classes_read"]+q["builtin_classes_unavailable"],len(CLASS_IDS))

if __name__=="__main__":raise SystemExit(main())

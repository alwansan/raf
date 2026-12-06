"""Cross-instance bounded AnimationCurve schema candidates and alignment audit.

Only three exact-version public class-database curve templates, at the same
metadata-defined field in both source instances. Never guess byte offsets,
scan for values, disclose private field names, or promote a padding-equivalent
prefix to a byte-exact source layout.
"""
import argparse,contextlib,json,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_script_schema_contract as schema
from tools.white_mesh_batch import wm01_skybox_script_pointer_prefix as prefix
from tools.white_mesh_batch import wm01_skybox_script_binary_walk as walk
from tools.white_mesh_batch import wm01_skybox_script_typetree as prior
need=schema.need
FIELD_ORDINAL=36

def history():
    schema.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47643180759.json").read_text());q=r["observation"]
    need(r["run_id"]==47643180759 and r["job_id"]==146062006291 and r["head_sha"]=="22fda836b661c8807d1715f1a4ee337bfae9b06a" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_SKYBOX_SCRIPT_SCHEMA_CONTRACT" and q["native_schema_catalog"]["template_shapes"]=={"AnimationCurve":3,"Gradient":1,"Keyframe":3})
    need(q["both_candidate_bodies_exact"] is False)
    rows=q["schema_comparison"];need(len(rows)==2)
    need([(x["body_bytes"],x["baseline"]["verified_children"],x["baseline"]["failed_child_ordinal"]) for x in rows]==[(6552,35,36),(6604,36,37)])
    need(all(not x["candidate_prefix_improved"] for x in rows))
    return q

class AlignedWalker(walk.Walker):
    def __init__(self,data,endian):
        super().__init__(data,endian);self.padding_indices=set()
    def align(self,kind):
        start=self.pos
        super().align(kind)
        self.padding_indices.update(range(start,self.pos))

def compare_bytes(raw,a,b,padding):
    q=dict(independent_writer_extent=len(a),native_writer_extent=len(b),writers_agree=a==b,extent_exact=len(raw)==len(a)==len(b))
    if not q["extent_exact"] or not q["writers_agree"]:
        return "writer_disagreement",q
    differing={i for i,(x,y) in enumerate(zip(raw,a,strict=True)) if x!=y}
    q.update(different_bytes=len(differing),different_padding_bytes=len(differing&padding),different_nonpadding_bytes=len(differing-padding))
    if not differing:return "raw_exact",q
    if differing<=padding and all(a[i]==0 for i in differing):
        return "padding_only",q
    return "nonpadding_mismatch",q

def inspect(raw,endian,node,head,fields,assetsfile=None):
    from UnityPy.helpers import TypeTreeHelper as T
    from UnityPy.streams import EndianBinaryReader,EndianBinaryWriter
    children=list(node.m_Children);need(len(children)<=128)
    names=[c.m_Name for c in children];need(len(names)==len(set(names)) and set(fields)<=set(names))
    w=AlignedWalker(raw,endian);d={}
    q=dict(body_bytes=len(raw),schema_children=len(children),raw_exact_prefix_children=0,padding_equivalent_prefix_children=0,
        raw_exact_prefix_bytes=0,padding_equivalent_prefix_bytes=0,padding_only_prefixes=0,texture_fields_verified=0,state="unproved")
    for i,c in enumerate(children):
        try:
            d[c.m_Name]=w.read(c,1)
            if i==len(children)-1 and walk.aligned(node):w.align("root")
        except walk.Stop as e:
            q.update(state="bounded_reader_stopped",failure_reason=e.reason,failure_category=e.kind,failed_child_ordinal=i+1);break
        p=schema.clone(node,node.m_Level,children[:i+1],flag=(node.m_MetaFlag or 0) if i==len(children)-1 else 0)
        span=raw[:w.pos]
        try:
            other=T.read_typetree(p,EndianBinaryReader(span,endian=endian),as_dict=True,byte_size=len(span),check_read=True,assetsfile=assetsfile)
            a=EndianBinaryWriter(endian=endian);T.write_typetree(d,p,a,assetsfile)
            b=EndianBinaryWriter(endian=endian);T.write_typetree(other,p,b,assetsfile)
        except Exception as e:
            q.update(state="native_read_write_failed",failure_error=prior.safe_error(e),failed_child_ordinal=i+1);break
        state,census=compare_bytes(span,a.bytes,b.bytes,w.padding_indices)
        if state not in ("raw_exact","padding_only"):
            q.update(state=state,failed_child_ordinal=i+1,first_rejected_roundtrip=census);break
        if any(k in d and (d[k]!=head[k] or other.get(k)!=head[k]) for k in head):
            q.update(state="header_mismatch",failed_child_ordinal=i+1);break
        if any(k in d and (not prefix.operand.ownership.ptr(d[k]) or d[k]!=other.get(k)) for k in fields):
            q.update(state="texture_pointer_disagreement",failed_child_ordinal=i+1);break
        if state=="raw_exact":
            need(q["padding_only_prefixes"]==0)
            q.update(raw_exact_prefix_children=i+1,raw_exact_prefix_bytes=w.pos)
        else:
            q["padding_only_prefixes"]+=1
            if "first_padding_only_roundtrip" not in q:
                q["first_padding_only_roundtrip"]=dict(child_ordinal=i+1,**census)
        q.update(padding_equivalent_prefix_children=i+1,padding_equivalent_prefix_bytes=w.pos,texture_fields_verified=sum(k in d for k in fields))
    else:
        q["state"]=("full_body_raw_exact" if q["padding_only_prefixes"]==0 else "full_body_padding_equivalent_only") if w.pos==len(raw) else "trailing_bytes"
    q.update(bytes_consumed=w.pos,remaining_bytes=len(raw)-w.pos,alignment_bytes=w.padding,nonzero_alignment_bytes=w.nonzero_padding)
    if "failed_child_ordinal" in q:q["failed_child_type"]=schema.type_label(children[q["failed_child_ordinal"]-1])
    return q

def replace_curve(root,ordinal,sample):
    children=list(root.m_Children);need(1<=ordinal<=len(children) and sample.m_Type=="AnimationCurve")
    count=0
    def visit(n):
        nonlocal count
        if n.m_Type=="AnimationCurve":
            count+=1
            return schema.clone(n,n.m_Level,[schema.relevel(c,n.m_Level+1) for c in sample.m_Children])
        return schema.clone(n,n.m_Level,[visit(c) for c in n.m_Children])
    children[ordinal-1]=visit(children[ordinal-1])
    need(count==1)
    return schema.clone(root,root.m_Level,children)

def variant_set(node,index,ordinal):
    curves=index.get("AnimationCurve",{})
    need(1<=len(curves)<=4)
    # Fixed ordering by structural shape, not by a source-data score.
    return [("generated",node)]+[("public_curve_"+str(i),replace_curve(node,ordinal,curves[k])) for i,k in enumerate(sorted(curves))]

def summary(rows):
    need(len(rows)==2)
    rows=sorted(rows,key=lambda x:x["body_bytes"])
    keys=[x["variant"] for x in rows[0]["variants"]]
    need(keys==[x["variant"] for x in rows[1]["variants"]] and keys[0]=="generated" and len(keys)==4)
    result=[]
    for x,y in zip(rows[0]["variants"],rows[1]["variants"],strict=True):
        a,b=x["observation"],y["observation"]
        result.append(dict(variant=x["variant"],
            both_raw_exact_full=a["state"]==b["state"]=="full_body_raw_exact",
            both_padding_equivalent_full=all(z["state"] in ("full_body_raw_exact","full_body_padding_equivalent_only") for z in (a,b)),
            both_cross_original_failure=all(z["padding_equivalent_prefix_children"]>=37 for z in (a,b)),
            both_raw_exact_through_37=all(z["raw_exact_prefix_children"]>=37 for z in (a,b)),
            raw_exact_prefix_children=[a["raw_exact_prefix_children"],b["raw_exact_prefix_children"]],
            padding_equivalent_prefix_children=[a["padding_equivalent_prefix_children"],b["padding_equivalent_prefix_children"]]))
    return result

def run(a,o):
    old=history();original=prefix.decode;catalogs={};observations=[]
    def decode(obj,head,identity,fields,paths,generators):
        partial,q=original(obj,head,identity,fields,paths,generators)
        need(partial is not None and q["prefix"]["admission"]=="metadata_prefix_two_readers_roundtrip_exact")
        asm,ns,cls=identity;v=obj.assets_file.unity_version;need(v=="2021.3.45f2")
        gen,_=generators[(v,asm)]
        node=prior.graft(obj._get_typetree_node(),gen.get_nodes_up(asm,ns+"."+cls if ns else cls),fields)
        need(len(node.m_Children)==105)
        raw=obj.get_raw_data();baseline=next(x["baseline"] for x in old["schema_comparison"] if x["body_bytes"]==len(raw))
        need(schema.inspect_prefix(raw,obj.reader.endian,node,head,fields,obj.assets_file)==baseline)
        if v not in catalogs:catalogs[v]=schema.templates(obj.assets_file.version)
        index,cat=catalogs[v];need(cat==old["native_schema_catalog"])
        variants=[]
        for label,candidate in variant_set(node,index,FIELD_ORDINAL):
            r=inspect(raw,obj.reader.endian,candidate,head,fields,obj.assets_file)
            need(r["raw_exact_prefix_children"]>=13 and r["raw_exact_prefix_bytes"]>=140 and r["texture_fields_verified"]==5)
            if label=="generated":
                need(r["raw_exact_prefix_children"]==baseline["verified_children"] and r["raw_exact_prefix_bytes"]==baseline["verified_prefix_bytes"])
            variants.append(dict(variant=label,observation=r))
        observations.append(dict(body_bytes=len(raw),variants=variants))
        return partial,q
    prefix.decode=decode
    try:prefix.run(a,o)
    finally:prefix.decode=original
    need(o["status"]=="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX" and len(observations)==2 and len(catalogs)==1)
    need(o["prefix_candidate_groups"]==old["prefix_candidate_groups"] and o["script_layout"]==old["script_layout"])
    observations.sort(key=lambda x:x["body_bytes"])
    o["curve_alignment_instances"]=observations;o["cross_instance_variants"]=summary(observations)
    o.update(status="OBSERVED_SKYBOX_SCRIPT_CURVE_ALIGNMENT",phase="complete",full_script_layout_verified=False,
        original_native_type_equivalence_verified=False,actual_numeric_values_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=prior.safe_error(e),failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_SCRIPT_CURVE_ALIGNMENT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_SCRIPT_CURVE_ALIGNMENT" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_padding_discrimination(self):
        self.assertEqual(compare_bytes(b"aXc",b"a\0c",b"a\0c",{1})[0],"padding_only")
        self.assertEqual(compare_bytes(b"aXc",b"a\0c",b"a\0c",set())[0],"nonpadding_mismatch")
        self.assertEqual(compare_bytes(b"aXc",b"a\0c",b"aYc",{1})[0],"writer_disagreement")
    def test_padding_does_not_promote_raw_layout(self):
        node=walk.Controls().fixture()
        raw=struct.pack("<B3si4siqiff",1,b"abc",4,b"Test",2,42,2,1.5,2.5)
        q=inspect(raw,"<",node,{"enabled":True},{"tex"})
        self.assertEqual(q["state"],"full_body_padding_equivalent_only")
        self.assertEqual(q["raw_exact_prefix_children"],0)
        self.assertEqual(q["padding_equivalent_prefix_children"],len(node.m_Children))
        self.assertEqual(q["first_padding_only_roundtrip"]["different_padding_bytes"],3)
    def test_exact_template_scope(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def n(l,t,k,ch=None):return N(l,t,k,-1,1,ch or [],m_MetaFlag=0)
        old=n(1,"AnimationCurve","field",[n(2,"int","one")]);new=n(1,"AnimationCurve","native",[n(2,"int","one"),n(2,"int","two")])
        root=n(0,"MonoBehaviour","Base",[old,n(1,"float","suffix")])
        out=replace_curve(root,1,new)
        self.assertEqual(out.m_Children[0].m_Name,"field");self.assertEqual(len(out.m_Children[0].m_Children),2)
        self.assertEqual(schema.shape(root.m_Children[1]),schema.shape(out.m_Children[1]))
        self.assertEqual(len(root.m_Children[0].m_Children),1)
        with self.assertRaises(ValueError):replace_curve(root,2,new)
if __name__=="__main__":raise SystemExit(main())

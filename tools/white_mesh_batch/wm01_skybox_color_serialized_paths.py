"""Join admitted original IL color dependencies to authenticated script prefixes.

Exact owner and field identities remain private. Follow inline fields and list
elements only; never guess offsets, dereference unidentified objects, or admit
values beyond the canonical two-reader/two-writer prefix. No game execution.
"""
import argparse,contextlib,json,math,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_skybox_color_indexed_returns as indexed
from tools.white_mesh_batch import wm01_skybox_script_schema_contract as schema
from tools.white_mesh_batch import wm01_skybox_script_pointer_prefix as prefix
from tools.white_mesh_batch import wm01_skybox_script_typetree as typetree
from tools.white_mesh_batch import wm01_skybox_script_binary_walk as walk
need=indexed.need

# These ordinals are from the immutable primary writer receipt, not the
# separately numbered upstream/indexed return frontiers.
PATHS=(("C_gradient_array",(5,4,3),False,"UnityEngine.Gradient[]"),
       ("B_curve_array",(5,12,11),False,"UnityEngine.AnimationCurve[]"),
       ("A_list_curve",(8,7),True,"UnityEngine.AnimationCurve"))

def history():
    indexed.history();schema.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47678499135.json").read_text());q=r["observation"]
    need(r["run_id"]==47678499135 and r["job_id"]==146173776280
        and r["head_sha"]=="b9633d386283b61a4508d0db6dbddcc2050ce751" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_INDEXED_RETURNS" and q["original_runtime_numeric_value_verified"] is False)
    s=q["indexed_return_provenance"]
    need(s["total_return_sites"]==s["exact_return_expressions"]==8 and s["newly_recovered_returns"]==6
        and s["distinct_new_fields"]==6 and s["prior_exact_returns_preserved"])
    return s

def field_identity(key,typ):
    # Cecil key is exact assembly full identity + FieldReference.FullName.
    # Reject malformed or ambiguous field names rather than normalizing them.
    asm,body=key.split("|",1);decl,name=body.rsplit("::",1)
    need(decl.startswith(typ+" ") and asm and name and len(name)<=256)
    owner=decl[len(typ)+1:];need(owner and " " not in owner and "." not in name and "/" not in name)
    return dict(assembly=asm.split(",",1)[0],owner=owner,name=name,typ=typ)

def make_paths(ids,types):
    need(len(ids)==14)
    keys={i:k for k,i in ids.items()}
    out=[]
    for label,ordinals,list_path,expected in PATHS:
        f=[field_identity(keys[i],types[keys[i]]) for i in ordinals]
        need(f[-1]["typ"]==expected)
        if list_path:need(f[0]["typ"].startswith("System.Collections.Generic.List`1<"))
        out.append((label,f,list_path))
    return out

def native_name(node):
    t=node.m_Type
    if t in ("Gradient","GradientNEW"):return "gradient"
    if t in ("AnimationCurve","AnimationCurveTpl","AnimationCurveTpl<float>"):return "animation_curve"
    return walk.category(node)

def child(node,name):
    matches=[n for n in node.m_Children if n.m_Name==name]
    need(len(matches)<=1)
    return matches[0] if matches else None

def array_element(node):
    if walk.category(node)!="array":return None
    children=list(node.m_Children)
    need(len(children)==1 and children[0].m_Type=="Array")
    ar=list(children[0].m_Children)
    need(len(ar)==2 and ar[0].m_Name=="size" and ar[1].m_Name=="data")
    return ar[1]

def exact_prefix(raw,endian,node,head,texture_fields,assetsfile=None):
    from UnityPy.helpers import TypeTreeHelper as T
    from UnityPy.streams import EndianBinaryReader,EndianBinaryWriter
    q=schema.inspect_prefix(raw,endian,node,head,texture_fields,assetsfile)
    n=q["verified_children"];need(n>=13 and q["verified_texture_fields"]==5)
    p=schema.clone(node,node.m_Level,list(node.m_Children)[:n],flag=0)
    w=walk.Walker(raw,endian);a={c.m_Name:w.read(c,1) for c in p.m_Children}
    need(w.pos==q["verified_prefix_bytes"] and w.pos<len(raw))
    span=raw[:w.pos]
    b=T.read_typetree(p,EndianBinaryReader(span,endian=endian),as_dict=True,byte_size=len(span),check_read=True,assetsfile=assetsfile)
    for values in (a,b):
        writer=EndianBinaryWriter(endian=endian);T.write_typetree(values,p,writer,assetsfile)
        need(writer.bytes==span)
    need(all(a[k]==head[k]==b[k] for k in head))
    return a,b,q

def finite_census(v):
    count=Counter()
    def visit(x,depth):
        need(depth<=40)
        if type(x) is float:count["float_values"]+=1;count["finite_float_values"]+=math.isfinite(x)
        elif type(x) in (int,bool):count["integer_or_bool_values"]+=1
        elif isinstance(x,dict):
            for z in x.values():visit(z,depth+1)
        elif isinstance(x,(tuple,list)):
            for z in x:visit(z,depth+1)
        elif x is None or isinstance(x,(str,bytes)):count["other_values"]+=1
        else:raise ValueError("unsupported_native_value")
        need(sum(count.values())<=200000)
    visit(v,0)
    return dict(count)

def terminal(node,values,list_path):
    if list_path:
        want="animation_curve";elems=values;leaf=node
    else:
        want=None;leaf=array_element(node)
        if leaf is None:return dict(state="terminal_array_schema_unproved")
        elems=[]
        for v in values:
            if not isinstance(v,list):return dict(state="terminal_array_value_unproved")
            elems.extend(v)
    kind=native_name(leaf)
    if (want and kind!=want) or (not want and kind not in ("gradient","animation_curve")):
        return dict(state="terminal_native_type_unproved",terminal_category=kind)
    if not all(isinstance(v,dict) for v in elems):return dict(state="terminal_value_shape_unproved",terminal_category=kind)
    # This is a value census only. Do not label guessed native member names
    # as semantic keys or publish contents.
    return dict(state="exact_prefix_native_value_candidate",terminal_category=kind,
                container_count=len(values),native_elements=len(elems),numeric_census=finite_census(elems))

def inspect_path(root,a,b,identity,fields,list_path):
    asm,ns,cls=identity;owner=(ns+"." if ns else "")+cls
    if fields[0]["assembly"]!=asm or fields[0]["owner"]!=owner:
        return dict(state="root_owner_not_exact_script")
    # Verify exact declaring type chain from IL; nested value class names
    # are not inferred from serialized node labels.
    if list_path:
        want="System.Collections.Generic.List`1<"+fields[1]["owner"]+">"
        if fields[0]["typ"]!=want or fields[0]["assembly"]!=fields[1]["assembly"]:
            return dict(state="list_element_owner_unproved")
    else:
        for x,y in zip(fields,fields[1:]):
            if x["typ"]!=y["owner"] or x["assembly"]!=y["assembly"]:
                return dict(state="inline_declaring_type_chain_unproved")
    nodes=root;values=[a];other=[b]
    for i,f in enumerate(fields):
        n=child(nodes,f["name"])
        if n is None:return dict(state="field_absent_from_generated_schema",path_depth=i)
        if not all(isinstance(x,dict) and f["name"] in x for x in values+other):
            return dict(state="outside_exact_prefix_or_unavailable",path_depth=i)
        values=[x[f["name"]] for x in values];other=[x[f["name"]] for x in other]
        if values!=other:return dict(state="independent_value_disagreement",path_depth=i+1)
        if i+1==len(fields):
            out=terminal(n,values,list_path)
            expect="gradient" if fields[-1]["typ"]=="UnityEngine.Gradient[]" else "animation_curve"
            if out.get("terminal_category")==expect or out["state"]!="exact_prefix_native_value_candidate":return out
            return dict(state="exact_native_type_mismatch")
        if list_path and i==0:
            el=array_element(n)
            if el is None or not all(isinstance(x,list) for x in values+other):
                return dict(state="list_schema_unproved",path_depth=i+1)
            values=[v for x in values for v in x];other=[v for x in other for v in x];nodes=el
            if not values:return dict(state="empty_exact_list",path_depth=i+1)
        elif walk.category(n)=="pointer":
            return dict(state="exact_prefix_pointer_boundary",path_depth=i+1,non_null_pointers=sum(isinstance(x,dict) and x.get("m_PathID",0)!=0 for x in values))
        elif walk.category(n)=="struct":nodes=n
        else:return dict(state="noninline_intermediate_schema",path_depth=i+1)
    raise ValueError("empty_path")

def verify(a,o):
    expected=history();box={};old=indexed.summarize
    def hook(chosen,ids,types,calls,old_returns,new_returns,field_map,expected_old):
        box["paths"]=make_paths(ids,types)
        q=old(chosen,ids,types,calls,old_returns,new_returns,field_map,expected_old);need(q==expected)
        return q
    indexed.summarize=hook
    try:q={};indexed.verify(a,q)
    finally:indexed.summarize=old
    need(q["status"]=="OBSERVED_COLOR_INDEXED_RETURNS" and q["indexed_return_provenance"]==expected and "paths" in box)
    o["phase"]="authenticated_serialized_prefix_join"
    old_decode=prefix.decode;observations=[]
    schema_receipt=json.loads(Path("clients/WHITE_MESH/actual-47643180759.json").read_text())["observation"]
    def decode(obj,head,identity,texture_fields,paths,generators):
        partial,receipt=old_decode(obj,head,identity,texture_fields,paths,generators)
        need(partial is not None and receipt["prefix"]["admission"]=="metadata_prefix_two_readers_roundtrip_exact")
        asm,ns,cls=identity;v=obj.assets_file.unity_version;need(v=="2021.3.45f2")
        gen,_=generators[(v,asm)]
        node=typetree.graft(obj._get_typetree_node(),gen.get_nodes_up(asm,ns+"."+cls if ns else cls),texture_fields)
        raw=obj.get_raw_data();x,y,s=exact_prefix(raw,obj.reader.endian,node,head,texture_fields,obj.assets_file)
        base=next(t["baseline"] for t in schema_receipt["schema_comparison"] if t["body_bytes"]==len(raw))
        need(s==base)
        rows=[dict(path=label,**inspect_path(node,x,y,identity,f,islist)) for label,f,islist in box["paths"]]
        observations.append(dict(body_bytes=len(raw),verified_prefix_children=s["verified_children"],
                                 verified_prefix_bytes=s["verified_prefix_bytes"],rows=rows))
        return partial,receipt
    prefix.decode=decode
    try:
        p={};prefix.run(SimpleNamespace(manifest=a.manifest,exe=a.texture_exe,out=a.out,run_id=a.run_id),p)
    finally:prefix.decode=old_decode;box.clear()
    need(p["status"]=="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX" and len(observations)==2 and p["source_owners_rehashed"] and p["managed_files_rehashed"])
    observations.sort(key=lambda x:x["body_bytes"])
    need([x["body_bytes"] for x in observations]==[6552,6604])
    o.update(status="OBSERVED_COLOR_SERIALIZED_PATHS",phase="complete",measurement_complete=True,
        original_il_returns_reproduced=8,original_source_owners_rehashed=True,
        original_managed_files_rehashed=True,instances=observations,
        path_state_counts=dict(Counter(r["state"] for x in observations for r in x["rows"])),
        full_script_layout_verified=False,original_scene_selected=False,
        original_curve_keys_semantically_verified=False,original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_SERIALIZED_PATHS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_SERIALIZED_PATHS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def n(l,t,k,ch=()):return N(l,t,k,-1,1,list(ch),m_MetaFlag=0)
        curve=n(3,"AnimationCurve","data",[n(4,"float","value")])
        arr=n(1,"vector","curves",[n(2,"Array","Array",[n(3,"int","size"),curve])])
        root=n(0,"MonoBehaviour","Base",[arr])
        f=[field_identity("Assembly, Version=0.0.0.0|UnityEngine.AnimationCurve[] Private.Root::curves","UnityEngine.AnimationCurve[]")]
        return root,{"curves":[{"value":.5}]},f
    def test_exact_inline_array(self):
        root,d,f=self.fixture();q=inspect_path(root,d,d,("Assembly","Private","Root"),f,False)
        self.assertEqual(q["state"],"exact_prefix_native_value_candidate")
        self.assertEqual(q["numeric_census"],{"float_values":1,"finite_float_values":1})
        self.assertNotIn("Private",json.dumps(q))
    def test_wrong_owner_and_prefix(self):
        root,d,f=self.fixture()
        self.assertEqual(inspect_path(root,d,d,("Other","Private","Root"),f,False)["state"],"root_owner_not_exact_script")
        self.assertEqual(inspect_path(root,{}, {},("Assembly","Private","Root"),f,False)["state"],"outside_exact_prefix_or_unavailable")
    def test_reader_disagreement(self):
        root,d,f=self.fixture()
        self.assertEqual(inspect_path(root,d,{"curves":[{"value":.6}]},("Assembly","Private","Root"),f,False)["state"],"independent_value_disagreement")
    def test_identity_exact(self):
        with self.assertRaises(Exception):field_identity("A|System.Single X::field","System.Int32")
        self.assertEqual(field_identity("A, Version=0.0.0.0|System.Single X::field","System.Single")["owner"],"X")

if __name__=="__main__":raise SystemExit(main())

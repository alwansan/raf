"""Follow exact admitted color dependency pointers inside authenticated owners.

No original identity, key values, offsets of individual fields or payload
leaves private staging. Only exact MonoScript type and two-reader/two-writer
canonical prefix values qualify. No source execution or asset modification.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_serialized_paths as source

need=source.need
schema=source.schema
walk=source.walk
typetree=source.typetree
operand=typetree.operand

def history():
    source.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47679506168.json").read_text());q=r["observation"]
    need(r["run_id"]==47679506168 and r["job_id"]==146177019180 and r["head_sha"]=="73f0a9aca5b45be178eb9827c836fe757dfa3667"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_COLOR_SERIALIZED_PATHS"
        and q["original_runtime_numeric_value_verified"] is False)
    need(q["path_state_counts"]=={"empty_exact_list":2,"exact_prefix_pointer_boundary":4})
    need([x["verified_prefix_children"] for x in q["instances"]]==[35,36])
    return q

def report_seed():
    return dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)

def compare_replay(q,expected):
    # Never weaken the complete prior receipt gate: seed the inner report
    # with the same safety metadata that the previous CLI main supplied.
    need(q==expected)

def owner_identity(identity,f):
    asm,ns,cls=identity
    return asm==f["assembly"] and ((ns+"." if ns else "")+cls)==f["owner"]

def header_graft(base,generated):
    b=list(base.m_Children);g=list(generated.m_Children)
    bn=[x.m_Name for x in b];gn=[x.m_Name for x in g]
    need(tuple(bn)==typetree.BASE and gn[:len(bn)]==bn and len(gn)==len(set(gn))
        and len(b)<len(g)<=128)
    return schema.clone(base,base.m_Level,b+g[len(b):])

def read_prefix(raw,endian,node,head,assetsfile=None):
    # Stop at the first discrepancy, not the longest plausible interpretation.
    from UnityPy.helpers import TypeTreeHelper as T
    from UnityPy.streams import EndianBinaryReader,EndianBinaryWriter
    q=schema.inspect_prefix(raw,endian,node,head,{},assetsfile)
    n=q["verified_children"];need(n>=len(typetree.BASE))
    children=list(node.m_Children)
    flag=(node.m_MetaFlag or 0) if n==len(children) else 0
    p=schema.clone(node,node.m_Level,children[:n],flag=flag)
    w=walk.Walker(raw,endian);a={c.m_Name:w.read(c,1) for c in p.m_Children}
    if n==len(children) and walk.aligned(p):w.align("root")
    need(w.pos==q["verified_prefix_bytes"] and 0<w.pos<=len(raw))
    span=raw[:w.pos]
    b=T.read_typetree(p,EndianBinaryReader(span,endian=endian),as_dict=True,byte_size=len(span),check_read=True,assetsfile=assetsfile)
    for v in (a,b):
        writer=EndianBinaryWriter(endian=endian);T.write_typetree(v,p,writer,assetsfile);need(writer.bytes==span)
    need(all(a[k]==head[k]==b[k] for k in head))
    return a,b,dict(verified_children=n,generated_children=len(children),full_body_exact=q["state"]=="full_body_two_reader_roundtrip_exact",
                    prefix_canonical=True,body_bytes=len(raw))

class Resolver:
    def __init__(self,ctx,paths):
        _,_,_,_,owners,self.file=ctx
        need(len(owners)==82)
        self.owners=set(owners);self.paths=paths
        self.externals={n:[x.path for x in self.file(n).externals] for n in sorted(owners)}
        self.generators={};self.cache={};self.target_ids={};self.root_ids={}
    def owner(self,obj):
        # Use authenticated owner membership, not basename guesses or path IDs
        # alone. The source scanner yields objects from this exact file map.
        matches=[n for n in self.owners if self.file(n).objects.get(obj.path_id) is obj]
        need(len(matches)==1 and self.file(matches[0]) is obj.assets_file)
        return matches[0]
    def resolve(self,n,p):
        if not operand.ownership.ptr(p):return None,None,"invalid_pointer"
        try:k=operand.resolve_pointer(n,self.externals[n],p)
        except Exception:return None,None,"invalid_pointer"
        if k is None:return None,None,"null_pointer"
        if k[0] not in self.owners:return k,None,"owner_unavailable"
        obj=self.file(k[0]).objects.get(k[1])
        return (k,obj,"resolved") if obj is not None else (k,None,"object_unavailable")
    def identity(self,n,head):
        k,obj,status=self.resolve(n,head.get("m_Script"))
        if status!="resolved" or obj.type.name!="MonoScript":return None
        d,_=operand.ownership.closure.safe_read(obj)
        return operand.exact_script_identity(d)
    def decode(self,k,obj,identity,head):
        if k in self.cache:return self.cache[k]
        from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
        a,n,c=identity;v=obj.assets_file.unity_version
        need(v=="2021.3.45f2")
        if (v,a) not in self.generators:self.generators[(v,a)]=typetree.load_generator(TypeTreeGenerator,v,self.paths,a)
        gen,load=self.generators[(v,a)]
        if gen is None:return None
        # Embedded node is preferred only when its exact header is present;
        # otherwise use the version-pinned, authenticated metadata generator.
        embedded=obj.serialized_type.node if obj.serialized_type else None
        if embedded is not None and len(embedded.m_Children)>len(typetree.BASE):
            node=embedded
            need(tuple(x.m_Name for x in node.m_Children[:4])==typetree.BASE)
        else:
            node=header_graft(obj._get_typetree_node(),gen.get_nodes_up(a,n+"."+c if n else c))
        raw=obj.get_raw_data();need(len(raw)==obj.byte_size and 0<len(raw)<=1024**2)
        x,y,proof=read_prefix(raw,obj.reader.endian,node,head,obj.assets_file)
        proof["embedded_tree"]=embedded is not None and node is embedded
        result=(node,x,y,proof);self.cache[k]=result
        return result
    def follow(self,root_obj,root,a,b,identity,fields):
        n=self.owner(root_obj);need(owner_identity(identity,fields[0]))
        rootkey=(n,root_obj.path_id)
        if rootkey not in self.root_ids:self.root_ids[rootkey]=len(self.root_ids)
        p=a[fields[0]["name"]];need(p==b[fields[0]["name"]])
        k,obj,status=self.resolve(n,p)
        q=dict(root_instance=self.root_ids[rootkey],state=status)
        if status!="resolved":return q
        if k not in self.target_ids:self.target_ids[k]=len(self.target_ids)
        q.update(target_ordinal=self.target_ids[k],same_serialized_owner=k[0]==n)
        if obj.type.name!="MonoBehaviour":q["state"]="target_not_mono_behaviour";return q
        d,_=operand.ownership.closure.safe_read(obj)
        if d is None:q["state"]="target_header_unreadable";return q
        ident=self.identity(k[0],d)
        if ident is None or not owner_identity(ident,fields[1]):
            q["state"]="target_script_identity_unproved";return q
        q["exact_target_script_identity"]=True
        try:decoded=self.decode(k,obj,ident,d)
        except Exception as e:q.update(state="target_prefix_unproved",error=typetree.safe_error(e));return q
        if decoded is None:q["state"]="target_schema_unavailable";return q
        node,x,y,proof=decoded;q["target_prefix"]=proof
        # Reuse the same exact declaring-type traversal. Do not assume the
        # referenced object contains inline fields merely because type matches.
        q.update(source.inspect_path(node,x,y,ident,fields[1:],False))
        return q

def verify(a,o):
    expected=history();box={};observations=[];follow_errors=Counter()
    old_scan=typetree.scan;old_decode=source.prefix.decode;old_inspect=source.inspect_path
    def scan(ctx,plan,paths,report):
        need("resolver" not in box);box["resolver"]=Resolver(ctx,paths)
        return old_scan(ctx,plan,paths,report)
    def decode(obj,head,identity,texture_fields,paths,generators):
        box["root"]=obj
        return old_decode(obj,head,identity,texture_fields,paths,generators)
    def inspect(root,x,y,identity,fields,list_path):
        q=old_inspect(root,x,y,identity,fields,list_path)
        # The helper is called on the original paths; Resolver.follow may
        # call it again for the target. Use old_inspect directly there.
        if q["state"]=="exact_prefix_pointer_boundary" and len(fields)==3:
            o["phase"]="verify_exact_referenced_color_asset_prefix"
            resolver=box["resolver"];root_obj=box["root"]
            label="C_gradient_array" if fields[-1]["typ"]=="UnityEngine.Gradient[]" else "B_curve_array"
            source.inspect_path=old_inspect
            try:r=resolver.follow(root_obj,root,x,y,identity,fields)
            except Exception as e:
                # The inherited scanner catches decoder exceptions. Keep a
                # redacted stage count instead of silently losing a row.
                follow_errors[typetree.safe_error(e)]+=1
                r=dict(state="unexpected_follow_failure")
            finally:source.inspect_path=inspect
            observations.append(dict(body_bytes=root_obj.byte_size,path=label,**r))
            o["pointer_rows_attempted"]=len(observations)
            o["unexpected_follow_error_counts"]=dict(follow_errors)
        return q
    typetree.scan=scan;source.prefix.decode=decode;source.inspect_path=inspect
    try:
        q=report_seed()
        source.verify(a,q)
    finally:typetree.scan=old_scan;source.prefix.decode=old_decode;source.inspect_path=old_inspect;box.clear()
    o["phase"]="compare_complete_prior_serialized_path_receipt"
    compare_replay(q,expected)
    o["phase"]="validate_four_pointer_observations"
    need(len(observations)==4 and not follow_errors)
    observations.sort(key=lambda x:(x["body_bytes"],x["path"]))
    need([(x["body_bytes"],x["path"]) for x in observations]==[(n,p) for n in (6552,6604) for p in ("B_curve_array","C_gradient_array")])
    admitted=[x for x in observations if x["state"]=="exact_prefix_native_value_candidate"]
    o.update(status="OBSERVED_COLOR_POINTER_TARGETS",phase="complete",measurement_complete=True,
        original_source_owners_rehashed=True,original_managed_files_rehashed=True,
        pointer_rows=observations,distinct_resolved_targets=len({x["target_ordinal"] for x in observations if "target_ordinal" in x}),
        exact_target_script_matches=sum(x.get("exact_target_script_identity",False) for x in observations),
        exact_native_array_candidates=len(admitted),
        path_state_counts=dict(Counter(x["state"] for x in observations)),
        original_curve_keys_semantically_verified=False,original_scene_selected=False,
        original_runtime_numeric_value_verified=False,original_managed_execution_verified=False,
        original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_POINTER_TARGETS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_POINTER_TARGETS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_complete_prior_receipt_seed_regression(self):
        expected=history();seed=report_seed()
        # Simulate the inner verify output, which overwrites status/phase
        # but does not initialize the CLI-only safety metadata.
        inner={k:v for k,v in expected.items() if k not in seed or k in ("status","phase")}
        with self.assertRaises(Exception):compare_replay(inner,expected)
        seed.update(inner);compare_replay(seed,expected)
        seed["original_payload_exported"]=True
        with self.assertRaises(Exception):compare_replay(seed,expected)
    def test_exact_owner_membership(self):
        from types import SimpleNamespace
        a=SimpleNamespace(objects={});b=SimpleNamespace(objects={})
        x=SimpleNamespace(path_id=17,assets_file=a);y=SimpleNamespace(path_id=17,assets_file=b)
        a.objects[17]=x;b.objects[17]=y
        r=Resolver.__new__(Resolver);r.owners={"a","b"};r.file=lambda n:{"a":a,"b":b}[n]
        self.assertEqual(r.owner(x),"a");self.assertEqual(r.owner(y),"b")
        with self.assertRaises(Exception):r.owner(SimpleNamespace(path_id=17,assets_file=a))
        b.objects[17]=x
        with self.assertRaises(Exception):r.owner(x)
    def test_exact_target_identity(self):
        f=dict(assembly="A",owner="N.C")
        self.assertTrue(owner_identity(("A","N","C"),f))
        self.assertFalse(owner_identity(("B","N","C"),f))
        self.assertFalse(owner_identity(("A","N","Derived"),f))
    def test_pointer_owner_boundary(self):
        r=Resolver.__new__(Resolver);r.owners={"a","b"};r.externals={"a":["/external/b","/external/c"]}
        from types import SimpleNamespace
        obj=object();r.file=lambda n:SimpleNamespace(objects={17:obj})
        self.assertEqual(r.resolve("a",{"m_FileID":1,"m_PathID":17}),(("b",17),obj,"resolved"))
        self.assertEqual(r.resolve("a",{"m_FileID":2,"m_PathID":17})[2],"owner_unavailable")
        self.assertEqual(r.resolve("a",{"m_FileID":3,"m_PathID":17})[2],"invalid_pointer")
        self.assertEqual(r.resolve("a",{"m_FileID":0,"m_PathID":0})[2],"null_pointer")
    def test_exact_target_prefix(self):
        import struct
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def n(l,t,k,ch=()):return N(l,t,k,-1,1,list(ch),m_MetaFlag=0)
        ptr=lambda k:n(1,"PPtr<Object>",k,[n(2,"int","m_FileID"),n(2,"SInt64","m_PathID")])
        root=n(0,"MonoBehaviour","Base",[ptr("m_GameObject"),n(1,"int","m_Enabled"),ptr("m_Script"),n(1,"string","m_Name"),n(1,"float","value")])
        head=dict(m_GameObject={"m_FileID":0,"m_PathID":0},m_Enabled=1,m_Script={"m_FileID":1,"m_PathID":42},m_Name="Test")
        raw=struct.pack("<iqiiqi4sf",0,0,1,1,42,4,b"Test",.5)
        a,b,q=read_prefix(raw,"<",root,head)
        self.assertEqual(a,b);self.assertTrue(q["full_body_exact"]);self.assertEqual(a["value"],.5)
    def test_header_type_mismatch(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def n(l,t,k,ch=()):return N(l,t,k,-1,1,list(ch),m_MetaFlag=0)
        base=n(0,"MonoBehaviour","Base",[n(1,"int","bad")])
        with self.assertRaises(Exception):header_graft(base,base)

if __name__=="__main__":raise SystemExit(main())

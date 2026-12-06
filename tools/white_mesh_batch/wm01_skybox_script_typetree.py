"""Recover stripped script field layouts from manifest-authenticated DLL metadata.
The earlier permissive read is not proof of field absence. Target only two
exact script instances, keep the original Unity header, require strict body
consumption, exact header identity and full byte round-trip before admitting
typed field candidates. No original managed execution or asset modification.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_texture_operands as operand
from tools.white_mesh_batch import wm01_skybox_texture_writers as writers
from tools.white_mesh_batch import wm01_skybox_managed_setters as managed
from scripts.w1_probe_original_shader_links import resolve_pointer

need=operand.need
BASE=("m_GameObject","m_Enabled","m_Script","m_Name")
def history():
    writers.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47629933947.json").read_text());q=r["observation"];c=q["writer_census"]
    need(r["run_id"]==47629933947 and r["job_id"]==146019898791 and r["head_sha"]=="458c996fc9cb9a30e9e33c753512b41b7d365341" and r["conclusion"]=="success")
    need(c["writer_chain_depth_1"]==c["writer_leaf_definitions_found"]==c["writer_leaf_serialization_public_or_serialize_attribute"]==5 and c["writer_leaf_fields_with_store"]==0 and c["writer_distinct_prefix_fields"]==0)
    return q

def graft(base,generated,fields):
    """Keep exact original class-database header nodes, rather than trusting
    the generator's alignment of m_Enabled/m_Script. Only append its custom
    children; never rewrite an object or change the underlying original node.
    """
    from UnityPy.helpers.TypeTreeNode import TypeTreeNode
    b=list(base.m_Children);g=list(generated.m_Children)
    bn=[x.m_Name for x in b];gn=[x.m_Name for x in g]
    need(tuple(bn)==BASE and gn[:len(bn)]==bn)
    need(len(g)>len(b) and len(gn)==len(set(gn)) and set(fields)<=set(gn[len(b):]))
    # Verify PPtr child schemas as well as field names.
    by={x.m_Name:x for x in g[len(b):]}
    need(all(by[k].m_Type.startswith("PPtr<") and [n.m_Name for n in by[k].m_Children]==["m_FileID","m_PathID"] for k in fields))
    return TypeTreeNode(base.m_Level,base.m_Type,base.m_Name,base.m_ByteSize,base.m_Version,b+g[len(b):],m_MetaFlag=base.m_MetaFlag if base.m_MetaFlag is not None else 0)

def decode(obj,head,identity,fields,paths,generators):
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers import TypeTreeHelper
    from UnityPy.streams import EndianBinaryWriter
    raw=obj.get_raw_data();need(0<len(raw)==obj.byte_size<=1024**2)
    result=dict(bytes=len(raw),embedded_node_present=bool(obj.serialized_type and obj.serialized_type.node),base_fields=len(head),missing_target_fields=sum(k not in head for k in fields))
    try:
        strict=obj.read_typetree(check_read=True)
        result["prior_strict_read"]="complete"
        if set(fields)<=set(strict):result["source"]="embedded_or_default";full=strict;node=obj._get_typetree_node()
        else:full=None
    except Exception:result["prior_strict_read"]="failed";full=None
    if full is None:
        result["source"]="generated_custom_fields"
        base=obj._get_typetree_node()
        # Version is taken from exact authenticated serialized file.
        version=obj.assets_file.unity_version
        need(type(version) is str and 0<len(version)<=64)
        if version not in generators:
            need(len(generators)<4)
            gen=TypeTreeGenerator(version)
            for p in paths:gen.load_dll(p.read_bytes())
            generators[version]=gen
        gen=generators[version]
        a,n,c=identity;fullname=n+"."+c if n else c
        try:
            generated=gen.get_nodes_up(a,fullname)
            node=graft(base,generated,fields)
        except Exception:
            result["admission"]="generated_schema_unproved";return None,result
        result["generated_target_fields"]=sum(k in {x.m_Name for x in node.m_Children} for k in fields)
        try:full=obj.read_typetree(nodes=node,check_read=True)
        except Exception:
            result["admission"]="strict_generated_read_failed";return None,result
    result["header_exact"]=all(k in full and k in head and full[k]==head[k] for k in BASE)
    if not result["header_exact"] or not all(k in full for k in fields):
        result["admission"]="header_or_fields_unproved";return None,result
    # Independently serialize in memory; do not call save_typetree/set_raw_data.
    try:
        w=EndianBinaryWriter(endian=obj.reader.endian)
        TypeTreeHelper.write_typetree(full,node,w,obj.assets_file)
        result["exact_raw_roundtrip"]=w.bytes==raw
    except Exception:result["exact_raw_roundtrip"]=False
    if not result["exact_raw_roundtrip"]:
        result["admission"]="raw_roundtrip_unproved";return None,result
    result["admission"]="strict_full_body_header_roundtrip_exact"
    return full,result

def scan(ctx,plan,paths,o):
    old_candidates,old_scan=ORIGINAL_SCAN(ctx,plan)
    need(old_scan["caller_type_instances"]==2 and old_scan["distinct_setter_caller_types"]==1 and all(len(x)==2 and all(s=="field_absent" for s,_,_ in x) for x in old_candidates.values()))
    g,chosen,chains,owner,owners,file=ctx
    keys={(x["assembly"],x["namespace"],x["cls"]) for x in plan};need(len(keys)==1)
    identity=next(iter(keys));fields={x["fields"][0][0]:x["fields"][0][1] for x in plan};need(len(fields)==5 and all(len(x["fields"])==1 for x in plan))
    externals={n:[x.path for x in file(n).externals] for n in sorted(owners)}
    def resolve(n,p):return resolve_pointer(n,externals[n],p)
    def lookup(k):
        if k[0] not in owners:return None,"owner_unavailable"
        obj=file(k[0]).objects.get(k[1])
        return (obj,"typed") if obj is not None else (None,"object_unavailable")
    cache={}
    def script_identity(n,d):
        try:
            p=d.get("m_Script")
            if not operand.ownership.ptr(p):return None
            k=resolve(n,p)
            if k is None:return None
            if k in cache:return cache[k]
            obj,s=lookup(k)
            if obj is None or obj.type.name!="MonoScript":cache[k]=None;return None
            body,s=operand.ownership.closure.safe_read(obj)
            cache[k]=operand.exact_script_identity(body)
            return cache[k]
        except Exception:return None
    candidates={x["prop"]:[] for x in plan};diagnostics=[];generators={};matches=0;headers=0
    scene_ids=set(g.table)
    for n in sorted(owners):
        for obj in file(n).objects.values():
            if obj.type.name!="MonoBehaviour":continue
            headers+=1
            d,state=operand.ownership.closure.safe_read(obj)
            if d is None or script_identity(n,d)!=identity:continue
            matches+=1;need(matches<=2)
            scene=n==owner and obj.path_id in scene_ids
            full,diag=decode(obj,d,identity,fields,paths,generators)
            diagnostics.append(diag)
            for row in plan:
                if full is None:s,k="full_script_layout_unproved",None
                else:s,k=operand.field_candidate(full,row["fields"],resolve,lookup,n,script_identity)
                candidates[row["prop"]].append((s,k,scene))
    need(headers==76161 and matches==2)
    o["script_layout"]={"instances":diagnostics,"both_strict_full_body_roundtrip_exact":all(x["admission"]=="strict_full_body_header_roundtrip_exact" for x in diagnostics),
        "generated_schema_versions":len(generators),"original_asset_modified":False}
    return candidates,old_scan

ORIGINAL_SCAN=operand.scan
def run(a,o):
    history();orig_acquire=managed.acquire;old_scan=operand.scan;private={}
    def acquire(manifest,root):
        paths,q=orig_acquire(manifest,root);private["paths"]=paths;return paths,q
    def scan_hook(ctx,plan):return scan(ctx,plan,private["paths"],o)
    managed.acquire=acquire;operand.scan=scan_hook
    try:operand.run(a,o)
    finally:managed.acquire=orig_acquire;operand.scan=old_scan;private.clear()
    need(o["status"]=="OBSERVED_SKYBOX_TEXTURE_OPERANDS" and len(o["script_layout"]["instances"])==2)
    o.update(status="OBSERVED_SKYBOX_SCRIPT_LAYOUT",actual_texture_contents_verified=False,actual_setter_execution_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_SCRIPT_LAYOUT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_SCRIPT_LAYOUT" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_graft_preserves_header_and_rejects_wrong_schema(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def leaf(k,t="int",flag=0):return N(1,t,k,0,0,m_MetaFlag=flag)
        def root(children):return N(0,"MonoBehaviour","Base",0,0,children,m_MetaFlag=0)
        base=root([leaf(k,flag=1 if k=="m_Enabled" else 0) for k in BASE])
        generated=root([leaf(k,flag=2) for k in BASE]+[N(1,"PPtr<Texture2D>","tex",0,0,[N(2,"int","m_FileID",4,0),N(2,"SInt64","m_PathID",8,0)])])
        q=graft(base,generated,{"tex":"UnityEngine.Texture2D"})
        self.assertEqual(len(base.m_Children),4);self.assertEqual(q.m_Children[1].m_MetaFlag,1)
        self.assertEqual(q.m_Children[4].m_Name,"tex")
        with self.assertRaises(ValueError):graft(base,generated,{"unknown":"UnityEngine.Texture2D"})
    def test_grafted_binary_roundtrip(self):
        import struct
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        from UnityPy.helpers import TypeTreeHelper as T
        from UnityPy.streams import EndianBinaryWriter,EndianBinaryReader
        def leaf(level,typ,name,size,flag=0):return N(level,typ,name,size,1,m_MetaFlag=flag)
        def ptr(name,typ):return N(1,"PPtr<"+typ+">",name,12,1,[leaf(2,"int","m_FileID",4),leaf(2,"SInt64","m_PathID",8)],m_MetaFlag=0)
        def root(ch):return N(0,"MonoBehaviour","Base",-1,1,ch,m_MetaFlag=0)
        b=[ptr("m_GameObject","GameObject"),leaf(1,"UInt8","m_Enabled",1,0x4000),ptr("m_Script","MonoScript"),leaf(1,"string","m_Name",-1)]
        base=root(b);generated=root(b+[ptr("tex","Texture2D")]);node=graft(base,generated,{"tex":"UnityEngine.Texture2D"})
        raw=struct.pack("<iqB3xiqi4siq",0,17,1,2,43,4,b"Test",3,73)
        decoded=T.read_typetree(node,EndianBinaryReader(raw,endian="<"),as_dict=True,byte_size=len(raw),check_read=True)
        self.assertEqual(decoded["m_Script"],{"m_FileID":2,"m_PathID":43});self.assertEqual(decoded["tex"],{"m_FileID":3,"m_PathID":73});self.assertEqual(decoded["m_Name"],"Test")
        w=EndianBinaryWriter(endian="<");T.write_typetree(decoded,node,w);self.assertEqual(w.bytes,raw)
if __name__=="__main__":raise SystemExit(main())

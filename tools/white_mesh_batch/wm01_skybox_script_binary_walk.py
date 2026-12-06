"""Bounded independent binary walk for exact generated script layout.

Use only the admitted source metadata tree, never search for plausible raw
PPtrs or guess offsets. Compare complete strict raw reserialization before
admitting any texture pointer. Partial prefix observations are diagnostics.
"""
import argparse,contextlib,json,struct,tempfile,unittest,re
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_script_typetree as prior
from tools.white_mesh_batch import wm01_skybox_texture_operands as operand

need=prior.need
FORMATS={"SInt8":"b","UInt8":"B","char":"B","short":"h","SInt16":"h","unsigned short":"H","UInt16":"H","int":"i","SInt32":"i","unsigned int":"I","UInt32":"I","Type*":"I","long long":"q","SInt64":"q","unsigned long long":"Q","UInt64":"Q","FileSize":"Q","float":"f","double":"d","bool":"B"}
MAX_NODES=100000
MAX_ARRAY=8192
MAX_DEPTH=40

def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47632459372.json").read_text());q=r["observation"]
    need(r["run_id"]==47632459372 and r["job_id"]==146027904984 and r["head_sha"]=="72ef4ec9ddb84ad82c5d5d0e11cebbb44f791a0b" and r["conclusion"]=="success")
    s=q["script_layout"];need(s["both_strict_full_body_roundtrip_exact"] is False and len(s["instances"])==2)
    need(sorted(x["bytes"] for x in s["instances"])==[6552,6604])
    for x in s["instances"]:
        need(x["generated_children"]==105 and x["generated_exact_target_count"]==x["generated_target_fields"]==5 and x["embedded_node_present"] is False and x["admission"]=="strict_generated_read_failed")
        need(x["generator_load"]["loaded"]==151 and x["generator_load"]["attempted"]==152)
    return q

class Stop(ValueError):
    def __init__(self,reason,kind):super().__init__(reason);self.reason=reason;self.kind=kind

def category(node):
    t=node.m_Type
    if t in FORMATS:return "scalar"
    if t=="string":return "string"
    if t=="TypelessData":return "byte_array"
    if t in ("ManagedReferencesRegistry","ReferencedObject","ReferencedObjectData"):return "managed_reference"
    if t.startswith("PPtr<"):return "pointer"
    if t=="pair":return "pair"
    if node.m_Children and node.m_Children[0].m_Type=="Array":return "array"
    return "struct" if node.m_Children else "unknown_leaf"

def aligned(node):return bool((node.m_MetaFlag or 0)&0x4000)

class Walker:
    def __init__(self,data,endian):
        need(type(data) is bytes and len(data)<=1024**2 and endian in ("<",">"))
        self.data=data;self.endian=endian;self.pos=0;self.nodes=0
        self.categories=Counter();self.arrays=0;self.max_array=0;self.padding=0;self.nonzero_padding=0
    def take(self,n,kind):
        if type(n) is not int or n<0:raise Stop("negative_extent",kind)
        if self.pos+n>len(self.data):raise Stop("end_of_body",kind)
        a=self.data[self.pos:self.pos+n];self.pos+=n;return a
    def scalar(self,fmt,kind):
        return struct.unpack(self.endian+fmt,self.take(struct.calcsize(fmt),kind))[0]
    def align(self,kind):
        n=(-self.pos)%4;b=self.take(n,kind);self.padding+=n;self.nonzero_padding+=sum(x!=0 for x in b)
    def count(self,kind):
        n=self.scalar("i",kind)
        if n<0:raise Stop("negative_count",kind)
        if n>MAX_ARRAY:raise Stop("count_budget",kind)
        self.arrays+=1;self.max_array=max(self.max_array,n);return n
    def read(self,node,depth=0):
        k=category(node);self.categories[k]+=1;self.nodes+=1
        if self.nodes>MAX_NODES or depth>MAX_DEPTH:raise Stop("node_budget",k)
        t=node.m_Type;children=list(node.m_Children);a=aligned(node)
        if k=="scalar":
            v=self.scalar(FORMATS[t],k)
            if t=="bool":
                if v not in (0,1):raise Stop("noncanonical_boolean",k)
                v=bool(v)
        elif k=="string":
            n=self.count(k)
            try:v=self.take(n,k).decode("utf-8",errors="strict")
            except UnicodeDecodeError:raise Stop("invalid_utf8",k)
            self.align(k)
        elif k=="byte_array":v=self.take(self.count(k),k)
        elif k=="managed_reference":raise Stop("unsupported_managed_reference",k)
        elif k=="array":
            ar=children[0];ac=list(ar.m_Children)
            if len(ac)!=2 or ac[0].m_Name!="size":raise Stop("unsupported_array_schema",k)
            count=self.count(k);sub=ac[1]
            if sub.m_Type in ("UInt8","char") and not aligned(sub):
                v=list(self.take(count,k))
            else:v=[self.read(sub,depth+1) for _ in range(count)]
            a=a or aligned(ar)
        elif k=="pair":
            if len(children)!=2:raise Stop("unsupported_pair_schema",k)
            v=tuple(self.read(c,depth+1) for c in children)
        elif k in ("pointer","struct"):
            if len({c.m_Name for c in children})!=len(children):raise Stop("duplicate_child_name",k)
            if k=="pointer" and [c.m_Name for c in children]!=["m_FileID","m_PathID"]:raise Stop("unsupported_pointer_schema",k)
            v={c.m_Name:self.read(c,depth+1) for c in children}
        else:raise Stop("unsupported_leaf",k)
        if a:self.align(k)
        return v
    def observe(self,node,fields):
        result={};completed=0;target_count=0
        q=dict(schema_children=len(node.m_Children),body_bytes=len(self.data))
        for child in node.m_Children:
            start=self.pos
            try:v=self.read(child,1)
            except Stop as e:
                q.update(state="bounded_walk_stopped",failure_category=e.kind,failure_reason=e.reason,completed_children=completed,completed_target_fields=target_count,failed_child_category=category(child),completed_prefix_bytes=start)
                break
            result[child.m_Name]=v;completed+=1;target_count+=child.m_Name in fields
        else:
            try:
                if aligned(node):self.align("root")
                q.update(state="exact_body_consumed" if self.pos==len(self.data) else "trailing_bytes",completed_children=completed,completed_target_fields=target_count,completed_prefix_bytes=self.pos)
            except Stop as e:q.update(state="bounded_walk_stopped",failure_category=e.kind,failure_reason=e.reason,completed_children=completed,completed_target_fields=target_count,completed_prefix_bytes=self.pos)
        q.update(bytes_consumed=self.pos,remaining_bytes=len(self.data)-self.pos,nodes_visited=self.nodes,node_categories=dict(self.categories),array_and_string_counts=self.arrays,max_count_observed=self.max_array,alignment_bytes=self.padding,nonzero_alignment_bytes=self.nonzero_padding)
        return (result if q["state"]=="exact_body_consumed" else None),q

def strict_failure(e):
    # Only parse fixed library messages, never emit source-bearing exception text.
    s=str(e)
    m=re.fullmatch(r"Expected to read (\d+) bytes, but only read (\d+) bytes",s)
    if m:return dict(category="extent_mismatch",expected_bytes=int(m[1]),consumed_bytes=int(m[2]))
    if "Negative length read from TypeTree"==s:return dict(category="negative_length")
    return dict(category="other",error=prior.safe_error(e))

def decode(obj,head,identity,fields,paths,generators):
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers import TypeTreeHelper as T
    from UnityPy.streams import EndianBinaryWriter
    raw=obj.get_raw_data();need(0<len(raw)==obj.byte_size<=1024**2)
    q=dict(bytes=len(raw),embedded_node_present=bool(obj.serialized_type and obj.serialized_type.node),base_fields=len(head),missing_target_fields=sum(k not in head for k in fields),admission="layout_unproved")
    try:obj.read_typetree(check_read=True);q["prior_strict"]="complete"
    except Exception as e:q["prior_strict"]=strict_failure(e)
    base=obj._get_typetree_node();a,n,c=identity;version=obj.assets_file.unity_version;key=(version,a)
    if key not in generators:generators[key]=prior.load_generator(TypeTreeGenerator,version,paths,a)
    gen,load=generators[key];q["generator_load"]=load
    if gen is None:q["admission"]="required_assembly_unproved";return None,q
    try:generated=gen.get_nodes_up(a,n+"."+c if n else c);node=prior.graft(base,generated,fields)
    except Exception as e:q.update(admission="generated_schema_unproved",error=prior.safe_error(e));return None,q
    q["generated_children"]=len(generated.m_Children);need(q["generated_children"]==105)
    try:obj.read_typetree(nodes=node,check_read=True);q["native_graft_read"]="complete"
    except Exception as e:q["native_graft_read"]=strict_failure(e)
    full,walk=Walker(raw,obj.reader.endian).observe(node,fields);q["independent_walk"]=walk
    if full is None:return None,q
    q["header_exact"]=all(k in full and k in head and full[k]==head[k] for k in prior.BASE)
    q["target_fields_exact"]=set(fields)<=set(full)
    try:
        w=EndianBinaryWriter(endian=obj.reader.endian);T.write_typetree(full,node,w,obj.assets_file)
        q["exact_raw_roundtrip"]=w.bytes==raw
    except Exception as e:q.update(exact_raw_roundtrip=False,write_error=prior.safe_error(e))
    if q["header_exact"] and q["target_fields_exact"] and q["exact_raw_roundtrip"]:
        q["admission"]="strict_full_body_header_roundtrip_exact";return full,q
    q["admission"]="header_or_roundtrip_unproved";return None,q

def run(a,o):
    history();old=prior.decode;prior.decode=decode
    try:prior.run(a,o)
    finally:prior.decode=old
    need(o["status"]=="OBSERVED_SKYBOX_SCRIPT_LAYOUT")
    o["status"]="OBSERVED_SKYBOX_SCRIPT_BINARY_WALK"
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_SCRIPT_BINARY_WALK "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_SCRIPT_BINARY_WALK" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def f(l,t,n,ch=None,flag=0):return N(l,t,n,-1,1,ch or [],m_MetaFlag=flag)
        tex=f(1,"PPtr<Texture2D>","tex",[f(2,"int","m_FileID"),f(2,"SInt64","m_PathID")])
        arr=f(1,"vector","values",[f(2,"Array","Array",[f(3,"int","size"),f(3,"float","data")])])
        return f(0,"MonoBehaviour","Base",[f(1,"bool","enabled",flag=0x4000),f(1,"string","name"),tex,arr])
    def test_exact_and_trailing(self):
        node=self.fixture();raw=struct.pack("<B3xi4siqiff",1,4,b"Test",2,42,2,1.5,2.5)
        d,q=Walker(raw,"<").observe(node,{"tex"})
        self.assertEqual(q["state"],"exact_body_consumed");self.assertEqual(d["tex"],{"m_FileID":2,"m_PathID":42})
        self.assertEqual(d["values"],[1.5,2.5])
        from UnityPy.helpers import TypeTreeHelper as T
        from UnityPy.streams import EndianBinaryWriter
        w=EndianBinaryWriter(endian="<");T.write_typetree(d,node,w);self.assertEqual(w.bytes,raw)
        d,q=Walker(raw+b"\0","<").observe(node,{"tex"});self.assertIsNone(d);self.assertEqual(q["state"],"trailing_bytes")
    def test_budget_and_no_partial_admission(self):
        raw=struct.pack("<B3xi",1,MAX_ARRAY+1)
        d,q=Walker(raw,"<").observe(self.fixture(),{"tex"})
        self.assertIsNone(d);self.assertEqual(q["failure_reason"],"count_budget");self.assertEqual(q["completed_children"],1)
    def test_error_redaction(self):
        self.assertEqual(strict_failure(ValueError("Expected to read 100 bytes, but only read 80 bytes")),{"category":"extent_mismatch","expected_bytes":100,"consumed_bytes":80})
        self.assertNotIn("private",json.dumps(strict_failure(ValueError("private data"))))
if __name__=="__main__":raise SystemExit(main())

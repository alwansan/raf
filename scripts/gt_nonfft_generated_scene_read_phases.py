"""Bounded, read-only diagnostic of generated original MonoBehaviour layouts.
No guessed offsets, alternate type admission, file writes or private names.
"""
import re,struct
from collections import Counter,defaultdict
from scripts.gt_nonfft_generated_scene_typetree import corrected_node,field_node,load_providers
from scripts.gt_nonfft_original_scene_consumer import join,owner,resolve,field_kind,FIELD
from scripts.gt_zip2_payloads import fingerprint
from scripts.gt_nonfft_original_script_declared_fields import provider_name

PHASES=("layout_unavailable","field_shape","raw_shape","read_exception","consumption","tree_shape","header","write_exception","byte_mismatch","target","exact")
ERRORS=("unsupported","bounds","limit","schema","decode","other")
NATIVE_ERRORS=("consumption","value","type","index","struct","runtime","other")
FORMATS={"SInt8":"b","UInt8":"B","char":"B","short":"h","SInt16":"h",
 "unsigned short":"H","UInt16":"H","int":"i","SInt32":"i","unsigned int":"I",
 "UInt32":"I","Type*":"I","long long":"q","SInt64":"q","unsigned long long":"Q",
 "UInt64":"Q","FileSize":"Q","float":"f","double":"d","bool":"B"}

class ReadError(ValueError):pass
def require(ok,code):
    if not ok:raise ReadError(code)

def exact_pointer_shape(root,name):
    if not field_node(root,name):return False
    n=next(x for x in root.m_Children if x.m_Name==name)
    a,b=n.m_Children
    return (n.m_Level==1 and a.m_Level==b.m_Level==2 and
            a.m_Type in ("int","SInt32") and b.m_Type in ("long long","SInt64") and
            all((x.m_MetaFlag or 0)&0x4000==0 for x in (n,a,b)))

class Cursor:
    def __init__(self,raw,endian):
        require(type(raw) is bytes and 0<len(raw)<=8*1024*1024 and endian in ("<",">"),"bounds")
        self.raw=raw;self.endian=endian;self.pos=0;self.visits=0
    def take(self,n):
        require(type(n) is int and 0<=n<=len(self.raw)-self.pos,"bounds")
        p=self.pos;self.pos+=n;return self.raw[p:self.pos]
    def scalar(self,fmt):
        s=struct.Struct(self.endian+fmt);return s.unpack(self.take(s.size))[0]
    def align(self):
        self.take((-self.pos)%4)
    def count(self):
        n=self.scalar("i");require(0<=n<=65536,"limit");return n
    def value(self,node,depth=0):
        self.visits+=1;require(depth<=64 and self.visits<=200000,"limit")
        k=node.m_Type;cs=list(node.m_Children);align=bool((node.m_MetaFlag or 0)&0x4000)
        require(len(cs)<=10000 and all(c.m_Level==node.m_Level+1 for c in cs),"schema")
        if k in FORMATS:
            require(not cs,"schema");v=self.scalar(FORMATS[k])
            if k=="bool":require(v in (0,1),"decode");v=bool(v)
        elif k=="string":
            n=self.scalar("i");require(0<=n<=1048576,"limit")
            v=self.take(n).decode("utf-8","surrogateescape");self.align()
        elif k=="TypelessData":
            n=self.scalar("i");require(0<=n<=1048576,"limit");v=self.take(n)
        elif k=="pair":
            require(len(cs)==2,"schema")
            v=tuple(self.value(c,depth+1) for c in cs)
        elif k in ("ReferencedObject","ReferencedObjectData","ManagedReferencesRegistry","managedReference"):
            raise ReadError("unsupported")
        elif cs and cs[0].m_Type=="Array":
            a=cs[0];ac=list(a.m_Children)
            require(len(cs)==1 and len(ac)==2 and ac[0].m_Name=="size" and ac[0].m_Type in ("int","SInt32") and not ac[0].m_Children and ac[1].m_Name=="data" and all(x.m_Level==a.m_Level+1 for x in ac),"schema")
            n=self.count();v=[self.value(ac[1],depth+2) for _ in range(n)]
            align=align or bool((a.m_MetaFlag or 0)&0x4000)
        elif not cs:
            raise ReadError("unsupported")
        else:
            names=[c.m_Name for c in cs];require(len(names)==len(set(names)),"schema")
            v={c.m_Name:self.value(c,depth+1) for c in cs}
        if align:self.align()
        return v

def bounded_read(raw,node,endian):
    c=Cursor(raw,endian);tree=c.value(node)
    return tree,c.pos==len(raw)

def native_error(e):
    if type(e) is ValueError and re.fullmatch(r"Expected to read \d+ bytes, but only read \d+ bytes",str(e)):return "consumption"
    if isinstance(e,struct.error):return "struct"
    if isinstance(e,ValueError):return "value"
    if isinstance(e,TypeError):return "type"
    if isinstance(e,IndexError):return "index"
    if isinstance(e,RuntimeError):return "runtime"
    return "other"

def bounded_error(e):
    return e.args[0] if type(e) is ReadError and len(e.args)==1 and e.args[0] in ERRORS else "other"

def phase(obj,node,raw,field,local,externals,known,script,target,mode):
    from UnityPy.helpers import TypeTreeHelper
    from UnityPy.streams import EndianBinaryWriter
    try:
        if mode=="native":
            tree=obj.read_typetree(nodes=node,check_read=True);full=True
        else:
            tree,full=bounded_read(raw,node,obj.reader.endian)
    except Exception as e:
        kind=native_error(e) if mode=="native" else bounded_error(e)
        return ("consumption" if kind=="consumption" else "read_exception"),kind
    if not full:return "consumption",None
    if type(tree) is not dict:return "tree_shape",None
    if resolve(tree.get("m_Script"),local,externals,known)!=script:return "header",None
    try:
        writer=EndianBinaryWriter(endian=obj.reader.endian)
        TypeTreeHelper.write_typetree(tree,node,writer,obj.assets_file)
        encoded=writer.bytes
    except Exception:
        return "write_exception",None
    if encoded!=raw or obj.get_raw_data()!=raw:return "byte_mismatch",None
    if field_kind(tree,field,local,externals,known,script,target)!=FIELD[4]:return "target",None
    return "exact",None

def report(rows,trace,project,before,source,records,known,gids,metadata):
    import UnityPy
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    require(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    rr,j=join(rows,trace,project,before,known);require(j==[0,0,0,0,9],"prior_consumer_join")
    reverse={v:("Raft_Data/"+k[0],k[1]) for k,v in gids.items()}
    require(len(reverse)==9,"compute_target_identity")
    by_owner=defaultdict(list)
    for r in rr:by_owner[r["consumer_owner"]].append(r)
    asm,ns,cls=metadata;fullname=ns+"."+cls if ns else cls
    require(provider_name(asm) is not None,"managed_manifest")
    generators={};pins={};native=Counter();bounded=Counter();ne=Counter();be=Counter();both=0;providers=0
    try:
        for rel,rs in by_owner.items():
            p=source/rel[len("Raft_Data/"):];_,size,sha=records[rel]
            require(fingerprint(p)==(size,sha),"scene_digest")
            env=UnityPy.load(str(p));f=env.file;ver=f.unity_version;providers+=1
            require(type(ver) is str and 0<len(ver)<=32,"unity_version")
            if ver not in generators:
                gen=TypeTreeGenerator(ver,generator="AssetStudio")
                pp=load_providers(gen,source/"Managed",records)
                if pins:require(pp==pins,"managed_digest")
                pins=pp;generators[ver]=gen
            gen=generators[ver];ext=[getattr(x,"path",None) for x in f.externals]
            for r in rs:
                obj=f.objects.get(r["consumer_id"])
                require(obj is not None and obj.type.name=="MonoBehaviour" and 0<obj.byte_size<=8*1024*1024,"prior_consumer")
                script=(owner(r["source_owner"],known),r["source_path_id"]);target=reverse[r["target_guid"]]
                h=obj.parse_monobehaviour_head();v=h.m_Script
                require(resolve({"m_FileID":v.m_FileID,"m_PathID":v.m_PathID},rel,ext,known)==script,"prior_script_header")
                try:node=corrected_node(get_typetree_node(ClassIDType.MonoBehaviour,obj.version),gen.get_nodes_up(asm,fullname))
                except Exception:
                    native["layout_unavailable"]+=1;bounded["layout_unavailable"]+=1;continue
                if not exact_pointer_shape(node,r["field"]):
                    native["field_shape"]+=1;bounded["field_shape"]+=1;continue
                try:raw=obj.get_raw_data()
                except Exception:raw=None
                if type(raw) is not bytes or len(raw)!=obj.byte_size:
                    native["raw_shape"]+=1;bounded["raw_shape"]+=1;continue
                args=(obj,node,raw,r["field"],rel,ext,known,script,target)
                n,e=phase(*args,"native");native[n]+=1
                if e is not None:ne[e]+=1
                b,e=phase(*args,"bounded");bounded[b]+=1
                if e is not None:be[e]+=1
                both+=int(n==b=="exact")
                require(obj.get_raw_data()==raw,"raw_drift")
            del env
            require(fingerprint(p)==(size,sha),"scene_digest")
    finally:
        require(all(fingerprint(p)==pin for p,pin in pins.items()),"managed_digest")
    require(sum(native.values())==sum(bounded.values())==9,"phase_partition")
    require(sum(ne.values())<=native["read_exception"]+native["consumption"] and sum(be.values())==bounded["read_exception"],"error_partition")
    return dict(assetstudio_native_phase_counts=[native[k] for k in PHASES],
        assetstudio_bounded_phase_counts=[bounded[k] for k in PHASES],
        assetstudio_native_error_counts=[ne[k] for k in NATIVE_ERRORS],
        assetstudio_bounded_error_counts=[be[k] for k in ERRORS],
        assetstudio_both_exact_rows=both,assetstudio_phase_managed_providers_rehashed=len(pins),
        assetstudio_phase_scene_providers_rehashed=providers,assetstudio_phase_version_groups=len(generators),
        assetstudio_phase_source_only=True,original_runtime_binding_verified=False)

"""Exact AssetsTools layout test, scoped to independently resolved direct ComputeShader declarations.
The literal dollar prefix is a backend convention, not general alias acceptance.
No data modification, guessed offsets, or admission based on zero tail/prefix.
"""
from collections import Counter,defaultdict
from scripts.gt_nonfft_generated_scene_consumption_gap import private_keys,bounded_consumed,prefix_bytes,node_signature
from scripts.gt_nonfft_generated_scene_read_phases import require
from scripts.gt_nonfft_generated_scene_typetree import corrected_node,load_providers,HEADER
from scripts.gt_nonfft_original_scene_consumer import join,owner,resolve,field_kind,FIELD
from scripts.gt_nonfft_original_script_declared_fields import provider_name
from scripts.gt_zip2_payloads import fingerprint

PHASES=("layout_unavailable","field_order_mismatch","pointer_shape","raw_shape","native_read","bounded_read","bounded_consumption","tree_shape","header_mismatch","byte_mismatch","target_mismatch","exact")
EXTRA=("missing_or_ambiguous","int32","uint32","bool_or_byte","float32","other")
def scoped_pointer(root,name,declared):
    # Caller has replayed direct original TypeRef->engine TypeDef resolution for every row.
    if declared is not True:return False
    matches=[n for n in root.m_Children if n.m_Name==name]
    if len(matches)!=1:return False
    n=matches[0]
    if n.m_Type!="PPtr<$ComputeShader>" or n.m_Level!=1 or len(n.m_Children)!=2:return False
    a,b=n.m_Children
    return (a.m_Name=="m_FileID" and b.m_Name=="m_PathID" and
            a.m_Level==b.m_Level==2 and not a.m_Children and not b.m_Children and
            a.m_Type in ("int","SInt32") and b.m_Type in ("long long","SInt64") and
            all(((x.m_MetaFlag or 0)&0x4000)==0 for x in (n,a,b)))

def custom_keys(root):
    return tuple(n.m_Name for n in root.m_Children[len(HEADER):])

def extra_field(studio,tools):
    a=custom_keys(studio);b=custom_keys(tools)
    extra=set(b)-set(a)
    if len(extra)!=1 or not set(a)<set(b) or len(a)!=len(set(a)) or len(b)!=len(set(b)):return EXTRA[0],False,False
    name=next(iter(extra));n=next(x for x in tools.m_Children if x.m_Name==name)
    k=n.m_Type
    if n.m_Children:kind=EXTRA[5]
    elif k in ("int","SInt32"):kind=EXTRA[1]
    elif k in ("unsigned int","UInt32"):kind=EXTRA[2]
    elif k in ("bool","UInt8","SInt8","char"):kind=EXTRA[3]
    elif k=="float":kind=EXTRA[4]
    else:kind=EXTRA[5]
    same=tuple(node_signature(x,True) for x in studio.m_Children)==tuple(node_signature(x,True) for x in tools.m_Children if x.m_Name!=name)
    return kind,b[-1]==name,same

def check(obj,node,raw,field,local,ext,known,script,target):
    try:native=obj.read_typetree(nodes=node,check_read=True)
    except Exception:return "native_read"
    try:bounded,end=bounded_consumed(raw,node,obj.reader.endian)
    except Exception:return "bounded_read"
    if end!=len(raw):return "bounded_consumption"
    if type(native) is not dict or type(bounded) is not dict:return "tree_shape"
    if any(resolve(t.get("m_Script"),local,ext,known)!=script for t in (native,bounded)):return "header_mismatch"
    if not all(prefix_bytes(t,node,raw,len(raw),obj.reader.endian,obj.assets_file) for t in (native,bounded)):return "byte_mismatch"
    if obj.get_raw_data()!=raw:return "byte_mismatch"
    if any(field_kind(t,field,local,ext,known,script,target)!=FIELD[4] for t in (native,bounded)):return "target_mismatch"
    return "exact"

def report(rows,trace,project,before,source,records,known,gids,metadata,engine_receipt):
    import UnityPy
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    require(engine_receipt["engine_type_resolution_categories"]==[9,0,0,0,0,0,0,0] and
        engine_receipt["public_instance_serializable_shape_rows"]==9 and
        engine_receipt["exact_source_declared_compute_type_rows"]==9,"engine_replay")
    require(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    rr,j=join(rows,trace,project,before,known);require(j==[0,0,0,0,9],"prior_consumer_join")
    require(len(rr)==9 and sorted((r["scene_rel"],r["scene_local_id"],r["field"]) for r in rr)==sorted((r["scene_rel"],r["scene_local_id"],r["field"]) for r in rows),"row_replay")
    exports=private_keys(project,before,rr)
    reverse={v:("Raft_Data/"+k[0],k[1]) for k,v in gids.items()}
    require(len(reverse)==9,"compute_target_identity")
    by_owner=defaultdict(list)
    for r in rr:by_owner[r["consumer_owner"]].append(r)
    asm,ns,cls=metadata;fullname=ns+"."+cls if ns else cls
    require(provider_name(asm) is not None,"managed_manifest")
    gens={};pins={};counts=Counter();extra=Counter();last=same=0;providers=0;headers=0
    try:
        for rel,rs in by_owner.items():
            p=source/rel[len("Raft_Data/"):];_,size,sha=records[rel]
            require(fingerprint(p)==(size,sha),"scene_digest")
            env=UnityPy.load(str(p));f=env.file;ver=f.unity_version;providers+=1
            require(type(ver) is str and 0<len(ver)<=32,"unity_version")
            if ver not in gens:
                gens[ver]={}
                for backend in ("AssetStudio","AssetsTools"):
                    gen=TypeTreeGenerator(ver,generator=backend);pp=load_providers(gen,source/"Managed",records)
                    if pins:require(pp==pins,"managed_digest")
                    pins=pp;gens[ver][backend]=gen
            ext=[getattr(x,"path",None) for x in f.externals]
            for r in rs:
                obj=f.objects.get(r["consumer_id"])
                require(obj is not None and obj.type.name=="MonoBehaviour" and 0<obj.byte_size<=8*1024*1024,"prior_consumer")
                script=(owner(r["source_owner"],known),r["source_path_id"]);target=reverse[r["target_guid"]]
                h=obj.parse_monobehaviour_head();v=h.m_Script
                require(resolve({"m_FileID":v.m_FileID,"m_PathID":v.m_PathID},rel,ext,known)==script,"prior_script_header")
                headers+=1
                try:
                    builtin=get_typetree_node(ClassIDType.MonoBehaviour,obj.version)
                    studio=corrected_node(builtin,gens[ver]["AssetStudio"].get_nodes_up(asm,fullname))
                    node=corrected_node(builtin,gens[ver]["AssetsTools"].get_nodes_up(asm,fullname))
                except Exception:
                    counts[PHASES[0]]+=1;continue
                k,l,s=extra_field(studio,node);extra[k]+=1;last+=int(l);same+=int(s)
                if custom_keys(node)!=exports[(r["scene_rel"],r["scene_local_id"])]:
                    counts[PHASES[1]]+=1;continue
                if not scoped_pointer(node,r["field"],True):
                    counts[PHASES[2]]+=1;continue
                try:raw=obj.get_raw_data()
                except Exception:raw=None
                if type(raw) is not bytes or len(raw)!=obj.byte_size:
                    counts[PHASES[3]]+=1;continue
                counts[check(obj,node,raw,r["field"],rel,ext,known,script,target)]+=1
                require(obj.get_raw_data()==raw,"raw_drift")
            del env
            require(fingerprint(p)==(size,sha),"scene_digest")
    finally:
        require(all(fingerprint(p)==pin for p,pin in pins.items()),"managed_digest")
    require(sum(counts.values())==9 and sum(extra.values())==9-counts[PHASES[0]],"full_partition")
    return dict(tools_full_phase_counts=[counts[k] for k in PHASES],
        tools_extra_field_categories=[extra[k] for k in EXTRA],
        tools_extra_field_is_last_rows=last,tools_other_schema_equal_rows=same,
        tools_source_header_exact_rows=headers,tools_full_exact_named_pointer_rows=counts["exact"],
        tools_managed_providers_rehashed=len(pins),tools_scene_providers_rehashed=providers,
        tools_version_groups=len(gens),tools_scope_original_source_only=True,
        original_runtime_binding_verified=False)

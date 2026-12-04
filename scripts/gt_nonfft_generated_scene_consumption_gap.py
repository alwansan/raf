"""Private schema-derived consumption gap census; prefix observations are never admission."""
import re
from collections import Counter,defaultdict
import yaml
from scripts.gt_nonfft_generated_scene_read_phases import Cursor,exact_pointer_shape,require
from scripts.gt_nonfft_generated_scene_typetree import corrected_node,load_providers,HEADER
from scripts.gt_nonfft_original_scene_consumer import join,owner,resolve,field_kind,FIELD
from scripts.gt_nonfft_original_script_declared_fields import provider_name
from scripts.gt_full_nonfft_scene_documents import HEADER as DOC_HEADER,STR,LIMIT,bounded_line
from scripts.gt_zip2_payloads import fingerprint,safe

# Explicit exported Unity base fields, not an inferred slice or fuzzy match.
BASE=frozenset(("m_ObjectHideFlags","m_CorrespondingSourceObject","m_PrefabInstance","m_PrefabAsset",
 "m_PrefabInternal","m_PrefabParentObject","m_GameObject","m_Enabled","m_EditorHideFlags",
 "m_Script","m_Name","m_EditorClassIdentifier"))
ORDER=("exact","same_set_different_order","export_extra","generated_extra","both_extra")
def mapping(n):
    require(isinstance(n,yaml.nodes.MappingNode),"yaml_mapping")
    d={}
    for k,v in n.value:
        require(isinstance(k,yaml.nodes.ScalarNode) and k.tag==STR and k.value not in d,"yaml_mapping")
        d[k.value]=v
    return d

def exported_keys(body):
    s=body.decode("utf-8")
    for tok in yaml.scan(s,Loader=yaml.SafeLoader):
        require(not isinstance(tok,(yaml.tokens.AnchorToken,yaml.tokens.AliasToken,yaml.tokens.TagToken,yaml.tokens.DirectiveToken)),"yaml_token")
    d=mapping(yaml.compose(s,Loader=yaml.SafeLoader))
    require(set(d)=={"MonoBehaviour"},"yaml_root")
    fields=mapping(d["MonoBehaviour"])
    require(all(x in fields for x in HEADER) and 0<len(fields)<=10000,"yaml_fields")
    return tuple(k for k in fields if k not in BASE)

def private_keys(project,before,rows):
    groups=defaultdict(set)
    for r in rows:groups[r["scene_rel"]].add(r["scene_local_id"])
    result={}
    for rel,ids in groups.items():
        p=project/rel;safe(p);require(fingerprint(p)==before[0][rel],"scene_digest")
        seen=set();active=None;body=bytearray()
        # Non-target oversized lines are skipped; any oversized active doc is rejected.
        probe=re.compile(rb"\b(?:" + b"|".join(r["target_guid"].encode() for r in rows) + rb")\b",re.I)
        def finish():
            if active is not None:
                result[(rel,active)]=exported_keys(bytes(body))
        with p.open("rb") as f:
            while True:
                line,long=bounded_line(f,probe,LIMIT)
                if long:
                    require(active is None,"yaml_bound");continue
                if not line:break
                m=DOC_HEADER.fullmatch(line)
                if m:
                    finish();body.clear();active=None
                    local=int(m[2])
                    if local in ids:
                        require(int(m[1])==114 and local not in seen,"yaml_identity")
                        seen.add(local);active=local
                    continue
                require(not line.startswith(b"---"),"yaml_header")
                if active is not None:
                    require(len(body)+len(line)<=LIMIT,"yaml_bound");body.extend(line)
            finish()
        require(seen==ids and fingerprint(p)==before[0][rel],"scene_digest")
    return result

def compare_keys(generated,exported):
    require(len(generated)==len(set(generated)) and len(exported)==len(set(exported)),"duplicate_key")
    g,e=set(generated),set(exported)
    if generated==exported:return ORDER[0]
    if g==e:return ORDER[1]
    if g<e:return ORDER[2]
    if e<g:return ORDER[3]
    return ORDER[4]

def native_consumed(error,size):
    if type(error) is not ValueError:return None
    m=re.fullmatch(r"Expected to read (\d+) bytes, but only read (\d+) bytes",str(error))
    if m is None:return None
    a,b=map(int,m.groups())
    return b if a==size and 0<=b<=2*8*1024*1024 and b!=size else None

def bounded_consumed(raw,node,endian):
    c=Cursor(raw,endian);tree=c.value(node)
    return tree,c.pos

def prefix_bytes(tree,node,raw,consumed,endian,assetfile):
    from UnityPy.helpers import TypeTreeHelper
    from UnityPy.streams import EndianBinaryWriter
    try:
        w=EndianBinaryWriter(endian=endian);TypeTreeHelper.write_typetree(tree,node,w,assetfile)
        return w.bytes==raw[:consumed] and len(w.bytes)==consumed
    except Exception:return False

def node_signature(n,normalize=False):
    # In memory only: names/types are never serialized to output.
    t=n.m_Type
    if normalize and t.startswith("PPtr<$"):t="PPtr<"+t[len("PPtr<$"):]
    if normalize:t={"int":"SInt32","long long":"SInt64","unsigned int":"UInt32","short":"SInt16","unsigned short":"UInt16"}.get(t,t)
    return (n.m_Name,t,n.m_Level,bool((n.m_MetaFlag or 0)&0x4000),tuple(node_signature(c,normalize) for c in n.m_Children))

def report(rows,trace,project,before,source,records,known,gids,metadata):
    import UnityPy
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    require(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    rr,j=join(rows,trace,project,before,known);require(j==[0,0,0,0,9],"prior_consumer_join")
    exports=private_keys(project,before,rr)
    reverse={v:("Raft_Data/"+k[0],k[1]) for k,v in gids.items()}
    require(len(reverse)==9,"compute_target_identity")
    by_owner=defaultdict(list)
    for r in rr:by_owner[r["consumer_owner"]].append(r)
    asm,ns,cls=metadata;fullname=ns+"."+cls if ns else cls
    require(provider_name(asm) is not None,"managed_manifest")
    gens={};pins={};sizes=[];ends=[];gaps=[];headers=[];keys=Counter();otherkeys=Counter()
    exact_header=prefix_match=prefix_target=prefix_header=both_counts=zero_tail=equal_schema=equal_order=embedded=0
    studio_extra=[];export_extra=[];providers=0
    try:
        for rel,rs in by_owner.items():
            p=source/rel[len("Raft_Data/"):];_,size,sha=records[rel]
            require(fingerprint(p)==(size,sha),"scene_digest")
            env=UnityPy.load(str(p));f=env.file;ver=f.unity_version;providers+=1
            require(type(ver) is str and 0<len(ver)<=32,"unity_version")
            if ver not in gens:
                for backend in ("AssetStudio","AssetsTools"):
                    gen=TypeTreeGenerator(ver,generator=backend);pp=load_providers(gen,source/"Managed",records)
                    if pins:require(pp==pins,"managed_digest")
                    pins=pp;gens[(ver,backend)]=gen
                gens[ver]=True
            studio=gens[(ver,"AssetStudio")];tools=gens[(ver,"AssetsTools")]
            ext=[getattr(x,"path",None) for x in f.externals]
            for r in rs:
                obj=f.objects.get(r["consumer_id"])
                require(obj is not None and obj.type.name=="MonoBehaviour" and 0<obj.byte_size<=8*1024*1024,"prior_consumer")
                script=(owner(r["source_owner"],known),r["source_path_id"]);target=reverse[r["target_guid"]]
                h=obj.parse_monobehaviour_head();v=h.m_Script
                require(resolve({"m_FileID":v.m_FileID,"m_PathID":v.m_PathID},rel,ext,known)==script,"prior_script_header")
                builtin=get_typetree_node(ClassIDType.MonoBehaviour,obj.version)
                node=corrected_node(builtin,studio.get_nodes_up(asm,fullname))
                alt=corrected_node(builtin,tools.get_nodes_up(asm,fullname))
                require(exact_pointer_shape(node,r["field"]),"prior_canonical_shape")
                g=tuple(x.m_Name for x in node.m_Children[len(HEADER):])
                a=tuple(x.m_Name for x in alt.m_Children[len(HEADER):])
                e=exports[(r["scene_rel"],r["scene_local_id"])]
                require(r["field"] in g and r["field"] in e,"target_field")
                keys[compare_keys(g,e)]+=1;otherkeys[compare_keys(a,e)]+=1
                equal_order+=int(g==a);equal_schema+=int(node_signature(node,True)==node_signature(alt,True))
                studio_extra.append(len(set(g)-set(e)));export_extra.append(len(set(e)-set(g)))
                raw=obj.get_raw_data();require(type(raw) is bytes and len(raw)==obj.byte_size,"raw_shape")
                embedded+=int(getattr(getattr(obj,"serialized_type",None),"node",None) is not None)
                # Header and generated body are separately observed from byte zero.
                ht,he=bounded_consumed(raw,builtin,obj.reader.endian)
                require(0<he<=len(raw),"header_bound");headers.append(he)
                exact_header+=int(resolve(ht.get("m_Script"),rel,ext,known)==script and prefix_bytes(ht,builtin,raw,he,obj.reader.endian,obj.assets_file))
                try:
                    obj.read_typetree(nodes=node,check_read=True);n=len(raw)
                except Exception as exc:n=native_consumed(exc,len(raw))
                tree,b=bounded_consumed(raw,node,obj.reader.endian)
                require(n is not None and 0<he<=b<len(raw),"prior_consumption_drift")
                sizes.append(len(raw));ends.append(b);gaps.append(len(raw)-b)
                both_counts+=int(n==b);zero_tail+=int(not any(raw[b:]))
                prefix_header+=int(resolve(tree.get("m_Script"),rel,ext,known)==script)
                prefix_match+=int(prefix_bytes(tree,node,raw,b,obj.reader.endian,obj.assets_file))
                prefix_target+=int(field_kind(tree,r["field"],rel,ext,known,script,target)==FIELD[4])
                require(obj.get_raw_data()==raw,"raw_drift")
            del env
            require(fingerprint(p)==(size,sha),"scene_digest")
    finally:
        require(all(fingerprint(p)==pin for p,pin in pins.items()),"managed_digest")
    require(len(sizes)==len(ends)==len(gaps)==len(headers)==sum(keys.values())==sum(otherkeys.values())==9,"gap_partition")
    return dict(gap_raw_size_histogram=sorted(Counter(sizes).items()),
        gap_consumed_size_histogram=sorted(Counter(ends).items()),
        gap_remaining_size_histogram=sorted(Counter(gaps).items()),
        gap_header_size_histogram=sorted(Counter(headers).items()),
        gap_native_bounded_same_count_rows=both_counts,gap_builtin_header_exact_prefix_rows=exact_header,
        gap_generated_header_match_rows=prefix_header,gap_generated_prefix_byte_equal_rows=prefix_match,
        gap_prefix_named_target_observed_rows=prefix_target,gap_zero_tail_rows=zero_tail,
        gap_studio_export_key_categories=[keys[k] for k in ORDER],
        gap_tools_export_key_categories=[otherkeys[k] for k in ORDER],
        gap_generated_backend_key_order_equal_rows=equal_order,gap_generated_backend_normalized_layout_equal_rows=equal_schema,
        gap_generated_only_key_count_histogram=sorted(Counter(studio_extra).items()),
        gap_export_only_key_count_histogram=sorted(Counter(export_extra).items()),
        gap_embedded_typetree_present_rows=embedded,gap_managed_providers_rehashed=len(pins),
        gap_scene_providers_rehashed=providers,gap_version_groups=sum(type(k) is str for k in gens),
        gap_full_roundtrip_admitted_rows=0,gap_diagnostic_only=True,original_runtime_binding_verified=False)

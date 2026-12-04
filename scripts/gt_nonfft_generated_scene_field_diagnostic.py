"""Private generated MonoBehaviour layout with versioned builtin header.

UnityPy issue #388: the generated MonoBehaviour root can misalign m_Script.
Do not patch source bytes, guess offsets, mutate cached nodes or save objects.
Use authentic managed providers, require exact full consumption, header
identity, direct typed field shape and in-memory whole-object byte roundtrip.
"""
from collections import Counter,defaultdict
from scripts.gt_nonfft_generated_scene_typetree import field_node as strict_field_node
from scripts.gt_nonfft_original_scene_consumer import join,owner,resolve,field_kind,FIELD
from scripts.gt_zip2_payloads import fingerprint,safe
from scripts.gt_nonfft_original_script_declared_fields import provider_name

HEADER=("m_GameObject","m_Enabled","m_Script","m_Name")
CATS=("layout_unavailable","field_layout_mismatch","read_failed","script_mismatch","roundtrip_failed","field_target_mismatch","exact_roundtrip_named_pointer")

def need(ok,code):
    if not ok:raise ValueError(code)

def header_suffix(builtin,generated):
    # Only the published player header shape is supported. A changed or
    # repeated prefix must not silently drop or re-order custom fields.
    b=list(builtin.m_Children);g=list(generated.m_Children)
    need(tuple(x.m_Name for x in b)==HEADER and len(g)>len(b),"header_layout")
    need(tuple(x.m_Name for x in g[:len(b)])==HEADER,"header_layout")
    names=[x.m_Name for x in g]
    need(len(names)==len(set(names)) and len(names)<=10000,"field_layout")
    need(all(x.m_Level==1 for x in b+g),"header_layout")
    return b,g[len(b):]

def corrected_node(builtin,generated):
    from UnityPy.helpers.TypeTreeNode import TypeTreeNode
    b,g=header_suffix(builtin,generated)
    # Fresh root only. Reuse read-only children without modifying their flags.
    return TypeTreeNode(builtin.m_Level,builtin.m_Type,builtin.m_Name,
                        builtin.m_ByteSize,builtin.m_Version,b+g,
                        m_MetaFlag=builtin.m_MetaFlag)

def field_node(node,name):
    candidates=[n for n in node.m_Children if n.m_Name==name]
    if len(candidates)!=1:return False
    n=candidates[0]
    return (n.m_Type=="PPtr<ComputeShader>" and
            tuple(x.m_Name for x in n.m_Children)==("m_FileID","m_PathID") and
            all(not x.m_Children for x in n.m_Children))

# Fixed buckets, not names or arbitrary type strings. Keep the original
# exact field gate: aliases and generic pointers remain diagnostic only.
SHAPES=("absent","ambiguous","generic_pointer","qualified_compute_pointer","other_pointer","nonpointer","child_names","nonleaf","exact")

def field_shape(node,name):
    matches=[n for n in node.m_Children if n.m_Name==name]
    if not matches:return SHAPES[0]
    if len(matches)!=1:return SHAPES[1]
    n=matches[0];kind=n.m_Type
    if kind!="PPtr<ComputeShader>":
        if kind in ("PPtr<Object>","PPtr<UnityEngine.Object>","PPtr<$Object>"):return SHAPES[2]
        if kind in ("PPtr<$ComputeShader>","PPtr<UnityEngine.ComputeShader>","PPtr<$UnityEngine.ComputeShader>"):return SHAPES[3]
        return SHAPES[4] if isinstance(kind,str) and kind.startswith("PPtr<") and kind.endswith(">") else SHAPES[5]
    if tuple(c.m_Name for c in n.m_Children)!=("m_FileID","m_PathID"):return SHAPES[6]
    if any(c.m_Children for c in n.m_Children):return SHAPES[7]
    return SHAPES[8]

def read_roundtrip(obj,node):
    from UnityPy.helpers import TypeTreeHelper
    from UnityPy.streams import EndianBinaryWriter
    raw=obj.get_raw_data()
    need(type(raw) is bytes and len(raw)==obj.byte_size,"raw_shape")
    tree=obj.read_typetree(nodes=node,check_read=True)
    if not isinstance(tree,dict):raise ValueError("tree_shape")
    writer=EndianBinaryWriter(endian=obj.reader.endian)
    # Never invoke ObjectReader.save_typetree/set_raw_data.
    TypeTreeHelper.write_typetree(tree,node,writer,obj.assets_file)
    return tree,writer.bytes==raw and obj.get_raw_data()==raw

def load_providers(generator,managed,records):
    safe(managed)
    paths=sorted(managed.glob("*.dll"))
    need(0<len(paths)<=200,"managed_population")
    pins={};total=0
    for p in paths:
        safe(p);key="Raft_Data/Managed/"+p.name
        need(key in records and p.is_file(),"managed_manifest")
        _,size,sha=records[key];total+=size
        need(0<size<=128*1024*1024 and total<=512*1024*1024 and fingerprint(p)==(size,sha),"managed_digest")
        data=p.read_bytes()
        import hashlib
        need(len(data)==size and hashlib.sha256(data).hexdigest()==sha,"managed_digest")
        generator.load_dll(data);pins[p]=(size,sha)
    return pins

def report(rows,trace,project,before,source,records,known,gids,metadata,backend):
    need(backend in ("AssetsTools","AssetStudio"),"backend")
    import UnityPy
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    need(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    rr,j=join(rows,trace,project,before,known)
    need(j==[0,0,0,0,9],"prior_consumer_join")
    reverse={v:("Raft_Data/"+k[0],k[1]) for k,v in gids.items()}
    by_owner=defaultdict(list)
    for r in rr:by_owner[r["consumer_owner"]].append(r)
    asm,ns,cls=metadata;fullname=ns+"."+cls if ns else cls
    need(provider_name(asm) is not None,"managed_manifest")
    generators={};pins={};counts=Counter();shapes=Counter();raw_header=0;corrected=0
    try:
        for rel,rs in by_owner.items():
            p=source/rel[len("Raft_Data/"):]
            _,size,sha=records[rel];need(fingerprint(p)==(size,sha),"scene_digest")
            env=UnityPy.load(str(p));f=env.file
            ver=f.unity_version
            need(type(ver) is str and 0<len(ver)<=32,"unity_version")
            if ver not in generators:
                # Do not rely on automatic UnityPy generation/dereference.
                # Use the already-authenticated exact script metadata.
                gen=TypeTreeGenerator(ver,generator=backend)
                pp=load_providers(gen,source/"Managed",records)
                if pins:need(pp==pins,"managed_digest")
                pins=pp;generators[ver]=gen
            gen=generators[ver]
            ext=[getattr(x,"path",None) for x in f.externals]
            for r in rs:
                obj=f.objects.get(r["consumer_id"])
                need(obj is not None and obj.type.name=="MonoBehaviour" and 0<obj.byte_size<=8*1024*1024,"prior_consumer")
                script=(owner(r["source_owner"],known),r["source_path_id"]);target=reverse[r["target_guid"]]
                h=obj.parse_monobehaviour_head();v=h.m_Script
                need(resolve({"m_FileID":v.m_FileID,"m_PathID":v.m_PathID},rel,ext,known)==script,"prior_script_header")
                try:
                    builtin=get_typetree_node(ClassIDType.MonoBehaviour,obj.version)
                    generated=gen.get_nodes_up(asm,fullname)
                    node=corrected_node(builtin,generated)
                except Exception:
                    counts[CATS[0]]+=1;continue
                corrected+=1
                shape=field_shape(node,r["field"]);shapes[shape]+=1
                need((shape==SHAPES[8])==strict_field_node(node,r["field"]),"field_gate_drift")
                if not strict_field_node(node,r["field"]):
                    counts[CATS[1]]+=1;continue
                # A is diagnostic only; it never provides admission.
                try:
                    original=obj.read_typetree(nodes=generated,check_read=True)
                    raw_header+=int(resolve(original.get("m_Script"),rel,ext,known)==script)
                except Exception:pass
                try:tree,roundtrip=read_roundtrip(obj,node)
                except Exception:
                    counts[CATS[2]]+=1;continue
                if resolve(tree.get("m_Script"),rel,ext,known)!=script:
                    counts[CATS[3]]+=1;continue
                if not roundtrip:
                    counts[CATS[4]]+=1;continue
                if field_kind(tree,r["field"],rel,ext,known,script,target)!=FIELD[4]:
                    counts[CATS[5]]+=1;continue
                counts[CATS[6]]+=1
            del env
            need(fingerprint(p)==(size,sha),"scene_digest")
    finally:
        need(all(fingerprint(p)==pin for p,pin in pins.items()),"managed_digest")
    need(sum(counts.values())==9,"generated_partition")
    need(sum(shapes.values())==corrected and shapes[SHAPES[8]]==corrected-counts[CATS[1]],"shape_partition")
    return dict(generated_field_shape_categories=[shapes[k] for k in SHAPES],
                generated_layout_categories=[counts[k] for k in CATS],
                generated_corrected_header_rows=corrected,generated_uncorrected_header_exact_rows=raw_header,
                generated_exact_roundtrip_named_pointer_rows=counts[CATS[6]],
                generated_managed_providers_rehashed=len(pins),generated_version_groups=len(generators),
                generated_source_only=True,original_runtime_binding_verified=False)

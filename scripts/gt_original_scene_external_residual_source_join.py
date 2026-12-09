"""Source-only joins for the two previously observed residual external tuples.
No source identifiers, raw bytes, names, paths, or GUIDs leave the private job.
Physical header equality is not resource identity. No compiled or runtime proof.
"""
import json,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from scripts.gt_original_scene_external_pointer_boundary import need,header_match,meta_match,nonexportable_row
from scripts.gt_original_scene_consumer_admission import scan,parse_document,pointers,HEADER,LIMIT
from scripts.gt_nonfft_original_scene_consumer import join,owner,resolve
from scripts.gt_full_nonfft_original_scene_consumer_audit import authenticate_sources
from scripts.gt_nonfft_script_engine_type_resolution import exact_path
from scripts.gt_nonfft_generated_scene_typetree import corrected_node,load_providers,HEADER as BUILTIN
from scripts.gt_nonfft_generated_scene_consumption_gap import BASE,private_keys,bounded_consumed,prefix_bytes
from scripts.gt_nonfft_generated_scene_assets_tools_full import scoped_pointer,custom_keys
from scripts.gt_zip2_payloads import fingerprint,safe
from scripts.gt_nonfft_original_script_declared_fields import provider_name

FIELDS=("export_base_field","nested_or_multiple","generated_layout_unavailable","field_schema_unmatched",
        "whole_object_roundtrip_failed","known_compute_or_script_mismatch","source_pointer_unresolved","exact_source_pointer")
TARGETS=("owner_missing_or_digest","source_object_absent","source_class_mismatch","source_class_matches_physical")
def exact_header_class(path,local):
    need(header_match(path,local,None)==5,"physical_header")
    with path.open("rb") as f:
        for line in iter(lambda:f.readline(LIMIT+1),b""):
            need(len(line)<=LIMIT,"physical_header")
            if not line.startswith(b"---"):continue
            m=HEADER.fullmatch(line);need(m is not None,"physical_header")
            if int(m[2])==local:
                c=int(m[1]);need(0<c<=2**31-1,"physical_class")
                return c
    raise ValueError("physical_header")

def select_field(fields,key):
    # Exact occurrence, not a match by field name or leaf value alone.
    hits=[p for p,(f,g,t) in pointers(fields) if (g,f,t)==key]
    if len(hits)!=1 or len(hits[0])!=1:return 1,None
    name=hits[0][0]
    if name in BASE:return 0,None
    return None,name

def pointer_shape(node,name):
    n=[x for x in node.m_Children if x.m_Name==name]
    if len(n)!=1:return False
    n=n[0]
    if n.m_Level!=1 or not re.fullmatch(r"PPtr<\$?[A-Za-z_][A-Za-z0-9_.+]*>",n.m_Type) or len(n.m_Children)!=2:return False
    a,b=n.m_Children
    return (a.m_Name=="m_FileID" and b.m_Name=="m_PathID" and a.m_Level==b.m_Level==2
            and not a.m_Children and not b.m_Children and a.m_Type in ("int","SInt32")
            and b.m_Type in ("long long","SInt64") and all(((x.m_MetaFlag or 0)&0x4000)==0 for x in (n,a,b)))

def prior(path):
    r=json.loads(path.read_text(encoding="utf-8"));q=r["observed"]
    need(r["run"]==48212456343 and r["conclusion"]=="success" and r["independent_aggregate_pass"] is True
         and r["private_cleanup_pass"] is True and q["original_export_unchanged"] is True,"prior")
    need(q["residual_occurrences"]==[9,4] and q["residual_distinct"]==[1,1] and q["direct_consumer_occurrences"]==[9,0]
         and q["alternate_occurrences"]==[9,0,0,0,0] and q["nonexportable_shape_occurrences"]==[0,0,4,0]
         and q["physical_class_occurrences"]==[0,0,0,0,9],"prior_partition")
    return q

def direct_names(project,before,rows,guids,key):
    by=defaultdict(list);out={}
    for r in rows:by[r["scene_rel"]].append(r)
    for rel,rs in by.items():
        p=project/rel;need(fingerprint(p)==before[0][rel],"scene_pin")
        ids={r["scene_local_id"] for r in rs};need(len(ids)==len(rs),"direct_population")
        headers,docs=scan(p,ids,guids);need(set(docs)==ids,"direct_docs")
        for local,body in docs.items():
            need(headers[local]==(114,False),"direct_class")
            out[(rel,local)]=select_field(parse_document(body,"MonoBehaviour"),key)
        need(fingerprint(p)==before[0][rel],"scene_rehash")
    need(len(out)==9,"direct_population")
    return out

def target_class_counts(refs,source,records,physical):
    import UnityPy
    by=defaultdict(list);counts=Counter();providers=0
    for key,count in refs.items():by[key[0]].append((key[1],count))
    for rel,rows in by.items():
        p=source/rel[len("Raft_Data/"):]
        if rel not in records or not p.is_file():
            counts[0]+=sum(n for _,n in rows);continue
        _,size,sha=records[rel];safe(p)
        if fingerprint(p)!=(size,sha):
            counts[0]+=sum(n for _,n in rows);continue
        providers+=1;env=UnityPy.load(str(p));objects=env.file.objects
        for local,n in rows:
            obj=objects.get(local)
            if obj is None:counts[1]+=n
            else:counts[3 if int(obj.type)==physical else 2]+=n
        del env
        need(fingerprint(p)==(size,sha),"target_rehash")
    need(sum(counts.values())==sum(refs.values()),"target_partition")
    return [counts[k] for k in range(4)],providers

def observe(a,before,rows,resolved,trace,ix,metadata,gids,targets,records,known,md,all_refs,cls,mark):
    import UnityPy
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    need(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","backend_version")
    residual=[k for k,v in cls.items() if v[3]==0]
    native=[k for k in residual if k[2]==2];scripts=[k for k in residual if k[2]==3]
    need(len(native)==len(scripts)==1,"residual_population");key=native[0];sk=scripts[0]
    need(all_refs[key]==9 and all_refs[sk]==4 and cls[key]==(0,3,5,0) and cls[sk]==(2,3,1,0),"residual_partition")
    mark("residual_direct_names")
    m,asset=meta_match(metadata[key[0]]);need(m==3 and asset is not None,"physical_meta")
    physical=exact_header_class(asset,key[1]);need(physical not in (72,114,115),"physical_class")
    names=direct_names(a.project,before,rows,set(targets),key)
    rr,j=join(resolved,trace,a.project,before,known);need(j==[0,0,0,0,9],"consumer_join")
    exports=private_keys(a.project,before,rr)
    reverse={v:("Raft_Data/"+k[0],k[1]) for k,v in gids.items()}
    asm,ns,cl=md;fullname=ns+"."+cl if ns else cl
    need(provider_name(asm) is not None,"managed_manifest")
    by=defaultdict(list);pins={};gens={};counts=Counter();refs=Counter();providers=0
    for r in rr:by[r["consumer_owner"]].append(r)
    mark("residual_original_fields")
    try:
        for rel,rs in by.items():
            p=a.source/rel[len("Raft_Data/"):];_,size,sha=records[rel]
            need(fingerprint(p)==(size,sha),"consumer_pin")
            env=UnityPy.load(str(p));f=env.file;ver=f.unity_version;providers+=1
            need(type(ver) is str and 0<len(ver)<=32,"version")
            if ver not in gens:
                gen=TypeTreeGenerator(ver,generator="AssetsTools")
                pp=load_providers(gen,a.source/"Managed",records)
                if pins:need(pp==pins,"managed_pin")
                pins=pp;gens[ver]=gen
            ext=[getattr(x,"path",None) for x in f.externals]
            for r in rs:
                seed=(r["scene_rel"],r["scene_local_id"]);kind,name=names[seed]
                if kind is not None:counts[kind]+=1;continue
                obj=f.objects.get(r["consumer_id"]);need(obj is not None and obj.type.name=="MonoBehaviour" and 0<obj.byte_size<=8*1024*1024,"consumer_object")
                script=(owner(r["source_owner"],known),r["source_path_id"]);target=reverse[r["target_guid"]]
                try:
                    node=corrected_node(get_typetree_node(ClassIDType.MonoBehaviour,obj.version),gens[ver].get_nodes_up(asm,fullname))
                except Exception:counts[2]+=1;continue
                if custom_keys(node)!=exports[seed] or not scoped_pointer(node,r["field"],True) or not pointer_shape(node,name):
                    counts[3]+=1;continue
                try:
                    raw=obj.get_raw_data();need(type(raw) is bytes and len(raw)==obj.byte_size,"raw")
                    native_tree=obj.read_typetree(nodes=node,check_read=True)
                    bounded,end=bounded_consumed(raw,node,obj.reader.endian)
                    good=(end==len(raw) and type(native_tree) is dict and type(bounded) is dict
                          and all(prefix_bytes(t,node,raw,end,obj.reader.endian,obj.assets_file) for t in (native_tree,bounded))
                          and obj.get_raw_data()==raw)
                except Exception:good=False
                if not good:counts[4]+=1;continue
                if not all(resolve(t.get("m_Script"),rel,ext,known)==script and resolve(t.get(r["field"]),rel,ext,known)==target for t in (native_tree,bounded)):
                    counts[5]+=1;continue
                a1=resolve(native_tree.get(name),rel,ext,known);a2=resolve(bounded.get(name),rel,ext,known)
                if a1 is None or a1!=a2:counts[6]+=1;continue
                refs[a1]+=1;counts[7]+=1
            del env
            need(fingerprint(p)==(size,sha),"consumer_rehash")
    finally:
        need(all(fingerprint(p)==pin for p,pin in pins.items()),"managed_rehash")
    need(sum(counts.values())==9 and sum(refs.values())==counts[7],"field_partition")
    mark("residual_original_target")
    source_counts,target_providers=target_class_counts(refs,a.source,records,physical)
    # Separate additional nonexportable script source authentication. Four
    # references share a single exact tuple; authenticate the one object.
    mark("residual_additional_script")
    hits=ix.get(sk,());need(nonexportable_row(hits),"additional_script_shape")
    s=hits[0]["source"]
    auth,sm=authenticate_sources([dict(source_owner=s["owner"],source_path_id=s["path_id"])],a.source,records,known)
    need(sum(auth["source_auth_categories"])==1,"additional_script_partition")
    path_exact=False
    if auth["source_auth_categories"]==[0,0,0,0,0,1] and len(sm)==1:
        path_exact=exact_path(a.project,before,next(iter(sm)),sk)
    return dict(field_columns=list(FIELDS),field_counts=[counts[k] for k in range(len(FIELDS))],
        distinct_original_target_pointers=len(refs),target_class_columns=list(TARGETS),target_class_counts=source_counts,
        physical_unity_class_id=physical,consumer_providers_rehashed=providers,managed_providers_rehashed=len(pins),
        target_providers_rehashed=target_providers,additional_script_source_auth_categories=auth["source_auth_categories"],
        additional_script_source_providers_rehashed=auth["source_providers_rehashed"],
        additional_script_exact_metadata_count=len(sm),additional_script_exact_export_path=path_exact,
        additional_script_references=4,additional_script_distinct_tuples=1,
        source_export_resource_identity_verified=False,additional_script_compiled_identity_verified=False,
        original_runtime_binding_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_physical_class(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"a.asset";p.write_bytes(b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!49 &4900000\nTextAsset:\n")
            self.assertEqual(exact_header_class(p,4900000),49)
    def test_physical_wrong_id(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"a.asset";p.write_bytes(b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!49 &4900000\nTextAsset:\n")
            with self.assertRaisesRegex(ValueError,"physical_header"):exact_header_class(p,1)
    def field(self,text):
        return parse_document(("MonoBehaviour:\n"+text).encode(),"MonoBehaviour")
    def test_direct_custom(self):
        self.assertEqual(select_field(self.field("  field: {fileID: 49, guid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa, type: 2}\n"),("a"*32,49,2)),(None,"field"))
    def test_direct_base(self):
        self.assertEqual(select_field(self.field("  m_CorrespondingSourceObject: {fileID: 49, guid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa, type: 2}\n"),("a"*32,49,2)),(0,None))
    def test_nested(self):
        self.assertEqual(select_field(self.field("  nested:\n    field: {fileID: 49, guid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa, type: 2}\n"),("a"*32,49,2)),(1,None))
    def test_duplicate(self):
        self.assertEqual(select_field(self.field("  first: {fileID: 49, guid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa, type: 2}\n  second: {fileID: 49, guid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa, type: 2}\n"),("a"*32,49,2)),(1,None))
    def test_wrong_tuple(self):
        self.assertEqual(select_field(self.field("  field: {fileID: 50, guid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa, type: 2}\n"),("a"*32,49,2)),(1,None))
    def shape(self,t="PPtr<$TextAsset>",child="SInt64",flags=0):
        def n(name,typ,level,children=(),flag=0):
            return SimpleNamespace(m_Name=name,m_Type=typ,m_Level=level,m_Children=children,m_MetaFlag=flag)
        return n("root","MonoBehaviour",0,[n("field",t,1,[n("m_FileID","SInt32",2),n("m_PathID",child,2)],flags)])
    def test_pointer_shape(self):self.assertTrue(pointer_shape(self.shape(),"field"))
    def test_pointer_ordinary_shape(self):self.assertTrue(pointer_shape(self.shape("PPtr<TextAsset>"),"field"))
    def test_pointer_wrong_type(self):self.assertFalse(pointer_shape(self.shape("TextAsset"),"field"))
    def test_pointer_wrong_child(self):self.assertFalse(pointer_shape(self.shape(child="SInt32"),"field"))
    def test_pointer_aligned_rejected(self):self.assertFalse(pointer_shape(self.shape(flags=0x4000),"field"))

if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_G4_RESIDUAL_SOURCE_JOIN_CONTROLS_PASS="+str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)

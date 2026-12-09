"""Prove the residual class1 native tuple using the same export instance."""
import json,re,unittest
from collections import Counter,defaultdict
from scripts.gt_original_scene_external_residual_source_join import (
    need,meta_match,exact_header_class,direct_names,join,private_keys,provider_name,
    load_providers,corrected_node,custom_keys,scoped_pointer,pointer_shape,bounded_consumed,
    prefix_bytes,owner,resolve,target_class_counts,authenticate_sources,nonexportable_row,
    exact_path,fingerprint,FIELDS,TARGETS,
)
from scripts.gt_original_scene_external_pointer_boundary import trace_match
from scripts.gt_full_nonfft_scene_script_lineage import lineage_index
CATEGORIES=("tuple_absent","tuple_ambiguous","trace_shape_unadmitted","source_identity_mismatch","exact_source_export_identity")
def result(go,trace,key,refs,known):
    need(type(go) is dict and set(go)=={"schema_version","export_instance","gameobjects"}
         and go["schema_version"]==1 and go["export_instance"]==trace["export_instance"]
         and re.fullmatch("[0-9a-f]{32}",go["export_instance"]) is not None,"gameobject_instance")
    rows=go["gameobjects"];need(type(rows) is list and 0<len(rows)<=500000,"gameobject_population")
    need(len(refs)==1 and sum(refs.values())==9 and key[2]==2,"original_pointer_population")
    need(all(type(r) is dict and r.get("class_id")==1 and r.get("exportable") is True for r in rows),"gameobject_scope")
    ix=lineage_index(dict(schema_version=1,export_instance=go["export_instance"],objects=rows))
    hits=ix.get(key,[])
    source=next(iter(refs));kind=0
    if len(hits)>1:kind=1
    elif len(hits)==1:
        r=hits[0]
        if trace_match(hits)!=(4,1):kind=2
        else:
            s=r["source"];identity=(owner(s["owner"],known),s["path_id"])
            kind=4 if identity==source else 3
    c=[0]*5;c[kind]=9
    same_source_keys=0
    for k,rs in ix.items():
        if any(trace_match([r])==(4,1) and (owner(r["source"]["owner"],known),r["source"]["path_id"])==source for r in rs):same_source_keys+=1
    need(kind!=4 or same_source_keys>=1,"source_conservation")
    return dict(category_columns=list(CATEGORIES),occurrence_counts=c,source_occurrences=9,
        distinct_target_tuples=1,trace_gameobject_rows=len(rows),same_instance_verified=True,
        same_source_distinct_export_keys=same_source_keys,exact_identity_occurrences=c[4],
        original_source_export_gameobject_identity_verified=kind==4,
        additional_script_compiled_identity_verified=False,original_runtime_binding_verified=False,
        production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def setUp(self):
        self.key=("a"*32,12,2);self.known=["Raft_Data/level0"];self.refs={("Raft_Data/level0",7):9}
        self.trace={"export_instance":"b"*32}
        self.row=dict(class_id=1,exportable=True,source={"owner":"level0","path_id":7},
                      collection_type="fixture",export={"guid":self.key[0],"file_id":12,"type":2})
    def call(self,rows,instance=None):
        return result(dict(schema_version=1,export_instance=instance or self.trace["export_instance"],gameobjects=rows),self.trace,self.key,self.refs,self.known)
    def test_exact(self):self.assertEqual(self.call([self.row])["occurrence_counts"],[0,0,0,0,9])
    def test_other_local(self):
        self.assertEqual(self.call([dict(self.row,export=dict(self.row["export"],file_id=13))])["occurrence_counts"],[9,0,0,0,0])
    def test_other_type(self):
        self.assertEqual(self.call([dict(self.row,export=dict(self.row["export"],type=3))])["occurrence_counts"],[9,0,0,0,0])
    def test_wrong_source(self):
        self.assertEqual(self.call([dict(self.row,source={"owner":"level0","path_id":8})])["occurrence_counts"],[0,0,0,9,0])
    def test_ambiguous(self):self.assertEqual(self.call([self.row,self.row])["occurrence_counts"],[0,9,0,0,0])
    def test_wrong_instance(self):
        with self.assertRaisesRegex(ValueError,"gameobject_instance"):self.call([self.row],"c"*32)
    def test_invalid_class(self):
        with self.assertRaisesRegex(ValueError,"gameobject_scope"):self.call([dict(self.row,class_id=114)])
    def test_nonexportable(self):
        with self.assertRaisesRegex(ValueError,"gameobject_scope"):self.call([dict(self.row,exportable=False)])
    def test_invalid_source(self):
        self.assertEqual(self.call([dict(self.row,source={"owner":"level0","path_id":True})])["occurrence_counts"],[0,0,9,0,0])
    def test_same_source_alternates_not_substitution(self):
        q=self.call([self.row,dict(self.row,export=dict(self.row["export"],file_id=13))])
        self.assertEqual(q["same_source_distinct_export_keys"],2);self.assertEqual(q["exact_identity_occurrences"],9)

def observe(a,before,rows,resolved,trace,ix,metadata,gids,targets,records,known,md,all_refs,cls,mark,go):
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
    prior_result=dict(field_columns=list(FIELDS),field_counts=[counts[k] for k in range(len(FIELDS))],
        distinct_original_target_pointers=len(refs),target_class_columns=list(TARGETS),target_class_counts=source_counts,
        physical_unity_class_id=physical,consumer_providers_rehashed=providers,managed_providers_rehashed=len(pins),
        target_providers_rehashed=target_providers,additional_script_source_auth_categories=auth["source_auth_categories"],
        additional_script_source_providers_rehashed=auth["source_providers_rehashed"],
        additional_script_exact_metadata_count=len(sm),additional_script_exact_export_path=path_exact,
        additional_script_references=4,additional_script_distinct_tuples=1,
        source_export_resource_identity_verified=False,additional_script_compiled_identity_verified=False,
        original_runtime_binding_verified=False,production=False,device=False,XAPK=False)
    need(physical==1 and source_counts==[0,0,0,9],"gameobject_source_class")
    mark("gameobject_identity")
    return prior_result,result(go,trace,key,refs,known)

"""Bounded original MonoBehaviour PPtr census for 17 authenticated scalar Gradient assets.
Raw matches are candidates only. Full generated tree and exact byte roundtrip
are mandatory. No prefix admission, scene execution, runtime or complete coverage.
"""
import argparse,collections,gc,json
from pathlib import Path
from scripts.gt_zip2_payloads import safe,manifest,fingerprint
from scripts.gt_stage_serialized_owners import OWNERS
from scripts.gt_gradient_residual_export_join import validate as capture_validate
from scripts.gt_gradient_residual_serialized_join import match_header
from scripts.gt_gradient_original_asset_consumer_capture import route,ids_for,signatures,typed_node_matches,direct_declarations
from scripts.gt_gradient_residual_export_join import source_tuple,object_route,script_category
from scripts.gt_gradient_export_join import lookup,meta_guid
from scripts.gt_gradient_consumer_export_join import read_doc,classify as export_field
from scripts.gt_gradient_original_script_join_export_capture import identity,script_tuple,corrected_node,read_roundtrip,load_providers
CATS=("no_exact_owner_route","self_excluded","size_excluded","raw_unreadable","raw_no_candidate","script_unresolved","provider_unresolved","generated_layout_unavailable","read_failed","script_header_mismatch","roundtrip_failed","typed_node_unresolved","exact_no_typed_target","exact_typed_target")
FLAGS=("complete_reference_coverage","scene_association_verified","runtime_reachability_verified","unity_import_verified","production","device","XAPK")
def need(ok,code):
    if not ok:raise ValueError(code)
def source_key(x):return (x["owner"],x["path_id"])
def target_rows(c):
    capture_validate(c)
    return [(source_key(r["source"]),source_key(r["script"])) for r in c]
def route_targets(local,ext,targets):
    return [(i,ids_for(local,ext,k[0]),k[1]) for i,(k,_) in enumerate(targets)]
def choose(raw,sigs):
    need(type(raw) is bytes,"raw_bytes")
    return [i for i,ss in sigs if any(s in raw for s in ss)]
def row():
    return {"components":0,"pair_counts":[0]*len(CATS),"typed_references":0,"direct_fields":0,"unique_candidate_components":0,"unique_admitted_components":0}
def record(r,i):
    need(type(i) is int and 0<=i<len(CATS),"category")
    r["pair_counts"][i]+=1
def validate_row(r,n):
    need(set(r)==set(row()) and all(type(v) is int and 0<=v<=100000000 for k,v in r.items() if k!="pair_counts"),"row_schema")
    q=r["pair_counts"]
    need(len(q)==len(CATS) and all(type(v) is int and 0<=v<=100000000 for v in q) and sum(q)==r["components"]*n,"pair_partition")
    need(q[-1]<=r["typed_references"] and r["direct_fields"]<=r["typed_references"] and r["unique_admitted_components"]<=q[-1] and r["unique_admitted_components"]<=r["unique_candidate_components"]<=r["components"] and r["unique_candidate_components"]<=sum(q[5:]),"reference_partition")
    return r
def decode(ob,local,ext,script_index,providers,generators,pins,managed,records):
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    try:base=script_tuple(ob.parse_monobehaviour_head())
    except Exception:return 5,None,None
    owner=route(local,ext,base[0]);rec=script_index.get((owner,base[1]))
    if rec is None:return 5,None,None
    asm,ns,cls=rec
    if asm not in providers:return 6,None,None
    ver=ob.assets_file.unity_version
    need(type(ver) is str and 0<len(ver)<=32,"unity_version")
    if ver not in generators:
        need(len(generators)<8,"generator_bound")
        g=TypeTreeGenerator(ver,generator="AssetsTools");pp=load_providers(g,managed,records)
        need(len(pp)==151 and (not pins or pp==pins),"provider_pins");pins.update(pp);generators[ver]=g
    try:node=corrected_node(get_typetree_node(ClassIDType.MonoBehaviour,ob.version),generators[ver].get_nodes_up(asm,ns+"."+cls if ns else cls))
    except Exception:return 7,None,None
    try:tree,rt=read_roundtrip(ob,node)
    except Exception:return 8,None,None
    if not match_header(tree,base):return 9,None,None
    if not rt:return 10,None,None
    return None,node,tree
def classify(node,tree,ids,pid):
    try:p=typed_node_matches(node,tree,ids,pid)
    except Exception:return 11,0,0
    return (13,len(p),sum(len(x)==1 for x in p)) if p else (12,0,0)
def run(a):
    import UnityPy
    from importlib.metadata import version
    need(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    for p in (a.capture,a.zip2,a.scratch,a.managed,a.report,a.private_refs):safe(p)
    need(not a.private_refs.exists(),"private_capture_exists")
    need(0<a.capture.stat().st_size<=2097152,"capture_bound")
    targets=target_rows(json.loads(a.capture.read_text()));n=len(targets);records=manifest(a.zip2)
    owner_paths={x:a.scratch/"Raft"/"Raft_Data"/x for x in OWNERS}
    providers={p.name for p in a.managed.glob("*.dll")};need(len(providers)==151,"provider_population")
    def checked(x):
        p=owner_paths[x];safe(p);need(fingerprint(p)==records["Raft_Data/"+x][1:],"owner_hash");return p
    scripts={};script_total=script_unreadable=0;verified=set()
    for owner in OWNERS:
        p=checked(owner);env=UnityPy.load(str(p));o=env.file
        need(len(o.objects)<=500000 and len(o.externals)<=1024,"owner_bound")
        for ob in o.objects.values():
            if ob.type.name!="MonoScript":continue
            script_total+=1;rec=None
            if 0<ob.byte_size<=1048576:
                try:rec=identity(ob.read_typetree(check_read=True))
                except Exception:pass
            if rec is None:script_unreadable+=1
            else:
                k=(owner,ob.path_id);need(k not in scripts and len(scripts)<100000,"script_bound");scripts[k]=rec
        ext=[getattr(x,"path",None) for x in o.externals]
        for i,(k,s) in enumerate(targets):
            if k[0]!=owner:continue
            ob=o.objects.get(k[1]);need(ob is not None and ob.type.name=="MonoBehaviour","target_object")
            b=script_tuple(ob.parse_monobehaviour_head())
            need((route(owner,ext,b[0]),b[1])==s,"target_script")
            verified.add(i)
        del o,env;gc.collect();checked(owner)
    need(len(verified)==n==17 and all(s in scripts for _,s in targets) and len({scripts[s] for _,s in targets})==1,"target_identity")
    groups=[row(),row()];generators={};pins={};referenced=set();scene_referenced=set();direct_referenced=set()
    private=[];declarations={};target_identity=scripts[targets[0][1]]
    for owner in OWNERS:
        p=checked(owner);env=UnityPy.load(str(p));o=env.file
        need(len(o.objects)<=500000 and len(o.externals)<=1024,"owner_bound")
        ext=[getattr(x,"path",None) for x in o.externals];routes=route_targets(owner,ext,targets)
        scene=owner.startswith("level");r=groups[int(scene)]
        for ob in o.objects.values():
            if ob.type.name!="MonoBehaviour":continue
            r["components"]+=1;available=[]
            for i,ids,pid in routes:
                if not ids:record(r,0)
                elif (owner,ob.path_id)==targets[i][0]:record(r,1)
                elif not 0<ob.byte_size<=8*1024*1024:record(r,2)
                else:available.append((i,ids,pid))
            if not available:continue
            try:
                raw=ob.get_raw_data();need(type(raw) is bytes and len(raw)==ob.byte_size,"raw_shape")
                ss=[(i,signatures(ids,pid,ob.reader.endian,o.header.version)) for i,ids,pid in available]
                hits=set(choose(raw,ss))
            except Exception:
                for _ in available:record(r,3)
                continue
            for i,_,_ in available:
                if i not in hits:record(r,4)
            if not hits:continue
            r["unique_candidate_components"]+=1
            need(sum(g["unique_candidate_components"] for g in groups)<=4096,"candidate_bound")
            category,node,tree=decode(ob,owner,ext,scripts,providers,generators,pins,a.managed,records)
            admitted=False
            for i,ids,pid in available:
                if i not in hits:continue
                k,refs,direct=(category,0,0) if category is not None else classify(node,tree,ids,pid)
                record(r,k);r["typed_references"]+=refs;r["direct_fields"]+=direct
                if k==13:
                    admitted=True;referenced.add(i)
                    if scene:scene_referenced.add(i)
                    if direct:direct_referenced.add(i)
                    # Only the full-roundtrip admitted, direct typed field is captured.
                    field_paths=typed_node_matches(node,tree,ids,pid)
                    need(scene and len(field_paths)==refs==direct==1 and len(field_paths[0])==1,"historical_direct_population")
                    b=script_tuple(ob.parse_monobehaviour_head());sk=(route(owner,ext,b[0]),b[1]);rec=scripts.get(sk)
                    need(rec is not None,"consumer_script")
                    counts=direct_declarations(rec,field_paths,target_identity,a.managed,records,declarations)
                    need(len(counts)==4 and sum(counts)==1,"declaration_partition")
                    private.append({"source":{"owner":owner,"path_id":ob.path_id},"script":{"owner":sk[0],"path_id":sk[1]},"target":i,"field":field_paths[0][0],"declaration":counts.index(1)})
                    need(len(private)<=57,"reference_bound")
            r["unique_admitted_components"]+=int(admitted)
            del raw,node,tree
        del o,env;gc.collect();checked(owner)
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"provider_rehash")
    for r in groups:validate_row(r,n)
    need(sum(r["components"] for r in groups)==76161 and script_total==3828 and sum(r["pair_counts"][1] for r in groups)==17,"historical_population")
    out={"scope":"bounded_17_original_scalar_gradient_asset_inbound_monobehaviour_pptr","target_assets":17,"owners_examined":82,"scene_owners_examined":sum(x.startswith("level") for x in OWNERS),"original_bytes_verified":sum(records["Raft_Data/"+x][1] for x in OWNERS),"script_total":script_total,"script_unreadable":script_unreadable,"provider_rehash_count":len(pins),"pair_categories":list(CATS),"group_categories":["non_scene_owner","scene_owner"],"groups":groups,"targets_with_exact_typed_reference":len(referenced),"targets_with_scene_owner_reference":len(scene_referenced),"targets_with_direct_field_reference":len(direct_referenced),"source_unchanged":True,"raw_candidates_are_not_proof":True,**{k:False for k in FLAGS}}
    with a.report.open("x",encoding="utf8") as f:json.dump(out,f,sort_keys=True)
    validate_refs(private)
    with a.private_refs.open("x",encoding="utf8") as f:json.dump(private,f,sort_keys=True)
    print("GT_GRADIENT_SCALAR_REFERENCE_CENSUS "+json.dumps(out,sort_keys=True))
def selftest():
    import struct
    from types import SimpleNamespace as N
    a,b=OWNERS[:2]
    need(ids_for(a,[b],a)==[0],"fixture")
    need(ids_for(a,[b,"archive:/"+b+"/"+b],b)==[1,2],"fixture")
    need(ids_for(a,["wrong/"+b],b)==[],"fixture")
    s=signatures([1],42,"<",14)
    need(choose(b"pad"+struct.pack("<iq",1,42),[(0,s),(1,signatures([1],43,"<",14))])==[0],"fixture")
    need(choose(struct.pack("<iq",2,42),[(0,s)])==[],"fixture")
    need(choose(struct.pack(">iq",1,42),[(0,s)])==[],"fixture")
    p=N(m_Name="F",m_Type="PPtr<Example>",m_Children=[N(m_Name="m_FileID",m_Children=[]),N(m_Name="m_PathID",m_Children=[])])
    node=N(m_Children=[p]);tree={"F":{"m_FileID":1,"m_PathID":42}}
    need(classify(node,tree,[1],42)==(13,1,1),"fixture")
    need(classify(node,tree,[2],42)==(12,0,0),"fixture")
    p.m_Type="Other";need(classify(node,tree,[1],42)==(11,0,0),"fixture");p.m_Type="PPtr<Example>"
    p.m_Name="m_Script";need(classify(node,{"m_Script":tree["F"]},[1],42)==(11,0,0),"fixture")
    r=row();r["components"]=1;record(r,0);record(r,4);validate_row(r,2)
    try:validate_row(r,3)
    except ValueError:pass
    else:raise ValueError("fixture")
    print("GT_GRADIENT_SCALAR_REFERENCE_SELFTEST_PASS=12")
DECL=("absent_or_nonunique_direct_declaration","unsupported_signature","exact_declared_target_type","other_declared_type")
OBJECT=("trace_absent","trace_ambiguous","trace_not_exportable","tuple_invalid","meta_absent_or_ambiguous","document_unreadable","script_trace_unresolved","script_tuple_mismatch","exact_document_and_script")
FIELD=("not_compared_object_unadmitted","path_absent","pointer_shape","different_target","exact_target")
DEST=("unresolved","asset","prefab","scene")

def validate_refs(rows):
    need(type(rows) is list and len(rows)==57,"reference_population")
    sources=set();targets=set()
    for r in rows:
        need(type(r) is dict and set(r)=={"source","script","target","field","declaration"} and source_tuple(r["source"]) and source_tuple(r["script"]),"reference_schema")
        need(r["source"]["owner"].startswith("level") and type(r["target"]) is int and 0<=r["target"]<17,"reference_scene_target")
        need(type(r["field"]) is str and 0<len(r["field"])<=512 and not any(ord(c)<32 for c in r["field"]),"reference_field")
        need(type(r["declaration"]) is int and 0<=r["declaration"]<4,"reference_declaration")
        k=source_key(r["source"]);need(k not in sources,"duplicate_consumer");sources.add(k);targets.add(r["target"])
    need(len(targets)==17,"target_population")
    return rows

def field_category(doc,r,target):
    return 0 if doc is None else 1+export_field(doc,[r["field"]],target)

def export_join(a):
    for p in (a.capture,a.private_refs,a.trace,a.project,a.zip2,a.report):safe(p)
    for p,limit in ((a.capture,2097152),(a.private_refs,1048576),(a.trace,256*1024*1024)):
        need(0<p.stat().st_size<=limit,"private_bound")
    pins={p:fingerprint(p) for p in (a.capture,a.private_refs,a.trace)}
    cap=json.loads(a.capture.read_text());capture_validate(cap)
    refs=validate_refs(json.loads(a.private_refs.read_text()))
    t=json.loads(a.trace.read_text())
    need(t.get("schema_version")==1 and type(t.get("export_instance")) is str and len(t["export_instance"])==32 and all(c in "0123456789abcdef" for c in t["export_instance"]),"trace_schema")
    rows=t["objects"];need(type(rows) is list and 0<len(rows)<=500000,"trace_bound")
    known=manifest(a.zip2)
    target_tuples=[]
    for r in cap:
        n,p,e=lookup(rows,r["source"],114,known)
        need(n==1 and p is not None and e,"target_route")
        target_tuples.append(p)
    need(len(set(target_tuples))==17,"target_alias")
    by_guid={};count=0
    for m in (a.project/"Assets").rglob("*.meta"):
        if not m.name.endswith((".asset.meta",".prefab.meta",".unity.meta")):continue
        count+=1;need(count<=500000,"meta_bound")
        g=meta_guid(m)
        if g:by_guid.setdefault(g,[]).append(m)
    need(all(len(by_guid.get(p[0],[]))==1 for p in target_tuples),"target_meta")
    object_counts=[0]*len(OBJECT);dest_counts=[0]*len(DEST);decl_counts=[0]*len(DECL);matrix=[[0]*len(FIELD) for _ in DECL]
    seen=set();exact_scene_targets=set();exact_scene_fields=0;exact_declared_scene_fields=0;scene_sources=set()
    for r in refs:
        cat,p=object_route(rows,r,known);doc=None;dest=0
        if cat==4:
            ms=by_guid.get(p[0],[])
            if len(ms)==1:
                m=ms[0];path=m.with_suffix("");safe(path)
                dest={".asset":1,".prefab":2,".unity":3}[path.suffix]
                for q in (m,path):
                    if q not in pins:pins[q]=fingerprint(q)
                cat=5
                try:doc=read_doc(path,p[1])
                except Exception:doc=None
                if doc is not None:
                    cat=script_category(rows,r,doc,known)
                    if cat==8:
                        need(p not in seen,"consumer_destination_alias");seen.add(p)
        f=field_category(doc if cat==8 else None,r,target_tuples[r["target"]])
        k=r["declaration"];object_counts[cat]+=1;dest_counts[dest]+=1;decl_counts[k]+=1;matrix[k][f]+=1
        if dest==3 and cat==8 and f==4:
            exact_scene_targets.add(r["target"]);scene_sources.add(r["source"]["owner"]);exact_scene_fields+=1
            exact_declared_scene_fields+=int(k==2)
    need(all(fingerprint(p)==v for p,v in pins.items()),"private_changed")
    need(sum(object_counts)==sum(dest_counts)==sum(decl_counts)==57 and [sum(x) for x in matrix]==decl_counts,"join_partition")
    out={"scope":"57_full_roundtrip_original_scalar_gradient_direct_field_export_join","source_references":57,"target_assets":17,"object_categories":list(OBJECT),"object_counts":object_counts,"destination_categories":list(DEST),"destination_counts":dest_counts,"declaration_categories":list(DECL),"declaration_counts":decl_counts,"field_categories":list(FIELD),"declared_by_export_counts":matrix,"exact_scene_fields":exact_scene_fields,"exact_declared_scene_fields":exact_declared_scene_fields,"target_assets_with_exact_scene_fields":len(exact_scene_targets),"source_scene_owners_with_exact_fields":len(scene_sources),"source_and_export_unchanged":True,"complete_reference_coverage":False,"runtime_reachability_verified":False,"unity_import_verified":False,"production":False,"device":False,"XAPK":False}
    with a.report.open("x",encoding="utf8") as f:json.dump(out,f,sort_keys=True)
    print("GT_GRADIENT_SCALAR_SCENE_EXPORT_CENSUS "+json.dumps(out,sort_keys=True))

FAILURE_CODES=frozenset(["owner_hash","historical_direct_population","consumer_script","declaration_partition","reference_bound","reference_population","target_population","duplicate_consumer","reference_schema","reference_scene_target","reference_field","reference_declaration","private_capture_exists","provider_rehash","target_identity","historical_population","target_route","target_alias","target_meta","consumer_destination_alias","private_changed","join_partition","private_bound","trace_schema","trace_bound","meta_bound","generator_version","capture_bound","owner_bound","provider_pins","script_bound","target_object","target_script","generator_bound","unity_version","provider_population","pair_partition","reference_partition","raw_shape","candidate_bound"])
def failure_category(e):
    if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in FAILURE_CODES:return e.args[0]
    if type(e) in (TypeError,KeyError,IndexError,AttributeError,FileNotFoundError,PermissionError,RuntimeError,ValueError):return type(e).__name__
    return "other"
def join_selftest():
    owner=next(x for x in OWNERS if x.startswith("level"));script={"owner":OWNERS[0],"path_id":101}
    rows=[{"source":{"owner":owner,"path_id":i+1},"script":script,"target":i%17,"field":"F","declaration":2} for i in range(57)]
    need(validate_refs(rows)==rows,"fixture")
    def rejected(r):
        try:validate_refs(r)
        except ValueError:return True
        return False
    need(rejected(rows[:-1]),"fixture")
    need(rejected([rows[0],rows[0],*rows[2:]]),"fixture")
    need(rejected([dict(rows[0],target=True),*rows[1:]]),"fixture")
    need(rejected([dict(rows[0],declaration=4),*rows[1:]]),"fixture")
    need(rejected([dict(rows[0],field=""),*rows[1:]]),"fixture")
    p=("a"*32,11400000,2);v={"guid":p[0],"fileID":p[1],"type":p[2]}
    need(field_category(None,rows[0],p)==0,"fixture")
    need(field_category({},rows[0],p)==1,"fixture")
    need(field_category({"F":{"fileID":7}},rows[0],p)==2,"fixture")
    need(field_category({"F":dict(v,fileID=7)},rows[0],p)==3,"fixture")
    need(field_category({"F":v},rows[0],p)==4,"fixture")
    import ast
    fun=next(n for n in ast.parse(Path(__file__).read_text()).body if isinstance(n,ast.FunctionDef) and n.name=="run")
    need(sum(isinstance(n,ast.Name) and n.id=="owner_paths" and isinstance(n.ctx,ast.Store) for n in ast.walk(fun))==1,"fixture")
    need(not any(isinstance(n,ast.Name) and n.id=="paths" and isinstance(n.ctx,ast.Store) for n in ast.walk(fun)),"fixture")
    need(failure_category(ValueError("owner_hash"))=="owner_hash" and failure_category(ValueError("private path or identifier"))=="ValueError","fixture")
    need(failure_category(KeyError("private"))=="KeyError","fixture")
    print("GT_GRADIENT_SCALAR_SCENE_EXPORT_SELFTEST_PASS=15")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--export-join",action="store_true")
    for k in ("capture","zip2","scratch","managed","report","private-refs","trace","project"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();join_selftest()
    else:
        try:
            if a.export_join:export_join(a)
            else:run(a)
        except Exception as e:
            print("GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE="+failure_category(e),flush=True)
            raise SystemExit(2) from None
if __name__=="__main__":main()

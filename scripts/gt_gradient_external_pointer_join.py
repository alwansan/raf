"""Private exact original/export external PPtr coordinate and reciprocal trace census.

No Unity import, guessed alias, pointer rewrite, callback execution, or original
names/IDs/values in the aggregate. An absent trace row is not a missing asset.
"""
import argparse
import hashlib
import json
import re
import unittest
from pathlib import Path
from scripts import gt_gradient_original_import_boundary as boundary
from scripts import gt_gradient_export_join as export
from scripts import gt_gradient_original_script_join_export_capture as original
from scripts.gt_zip2_payloads import safe, fingerprint, manifest

need=boundary.need
read=boundary.read
def jread(p,limit):
    safe(p);return json.loads(read(p,limit))

def exported_pointer(doc):
    found=[]
    def visit(x,path):
        if type(x) is dict:
            if "fileID" in x:
                if path!=("m_Script",) and x.get("fileID")!=0:
                    t=export.tuple_of({"guid":x.get("guid"),"file_id":x.get("fileID"),"type":x.get("type")})
                    need(t is not None and set(x)=={"fileID","guid","type"},"external_shape")
                    found.append((path,t))
                return
            for k,v in x.items():visit(v,path+(k,))
        elif type(x) is list:
            for i,v in enumerate(x):visit(v,path+(i,))
    visit(doc,())
    need(len(found)==1,"one_external")
    return found[0]

def at_path(tree,path):
    need(0<len(path)<=32,"coordinate")
    x=tree
    for k in path:
        if type(k) is str:
            need(type(x) is dict and k in x,"coordinate")
        else:
            need(type(k) is int and type(x) is list and 0<=k<len(x),"coordinate")
        x=x[k]
    need(type(x) is dict and set(x)=={"m_FileID","m_PathID"},"original_pointer_shape")
    f,p=x["m_FileID"],x["m_PathID"]
    need(type(f) is int and 0<=f<2**31 and type(p) is int and -2**63<=p<2**63 and p!=0,"original_pointer_identity")
    return f,p

def owner_ref(owner,f,externals,known):
    need(owner in known and owner.startswith("Raft_Data/"),"source_owner")
    if f==0:return owner
    if type(f) is not int or not 1<=f<=len(externals):return None
    raw=externals[f-1]
    if type(raw) is not str or len(raw)>1024:return None
    # Only explicit full relative paths and the canonical archive form for
    # top-level serialized owners. No basename fallback from a foreign path.
    hits=[]
    for rel in known:
        if not rel.startswith("Raft_Data/"):continue
        name=rel[len("Raft_Data/"):]
        if raw in (rel,name) or ("/" not in name and raw=="archive:/"+name+"/"+name):
            hits.append(rel)
    return hits[0] if len(hits)==1 else None

def trace_owner(raw,known):
    if type(raw) is not str or len(raw)>1024:return None
    # Match only the exact source owner form already used by exporter joins.
    if raw.startswith("Raft_Data/"):return raw if raw in known else None
    rel="Raft_Data/"+raw
    return rel if rel in known else None

def trace_join(rows,target,exported,known):
    need(type(rows) is list and 0<len(rows)<=500000,"trace_population")
    forward=[];reverse=[]
    for i,r in enumerate(rows):
        if type(r) is not dict:continue
        src=r.get("source")
        if type(src) is dict and set(src)=={"owner","path_id"} and type(src["path_id"]) is int and type(r.get("class_id")) is int:
            if (trace_owner(src["owner"],known),src["path_id"],r["class_id"])==target:forward.append(i)
        if export.tuple_of(r.get("export"))==exported:reverse.append(i)
    same=len(forward)==len(reverse)==1 and forward[0]==reverse[0]
    return dict(source_trace_rows=len(forward),destination_trace_rows=len(reverse),
                reciprocal_trace_exact=same,reciprocal_trace_exportable=same and rows[forward[0]].get("exportable") is True)

def source_path(root,rel,known):
    need(rel in known and rel.startswith("Raft_Data/"),"owner_manifest")
    path=root/rel[len("Raft_Data/"):]
    safe(path);need(path.is_file() and fingerprint(path)==known[rel][1:],"owner_digest")
    return path

def load_owner(path):
    import UnityPy
    env=UnityPy.load(str(path));f=env.file
    need(hasattr(f,"objects") and hasattr(f,"externals") and 0<len(f.objects)<=300000,"owner_population")
    return env,f

def target_source(args,c,known):
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    need(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    a=c["asset"];h=c["identity"];rel="Raft_Data/"+a["owner"];p=source_path(args.input_root,rel,known)
    env,f=load_owner(p);ob=f.objects.get(a["path_id"])
    need(ob is not None and ob.type==ClassIDType.MonoBehaviour and 0<ob.byte_size<=boundary.LIMIT,"asset_identity")
    gen=TypeTreeGenerator(f.unity_version,generator="AssetsTools")
    pins=original.load_providers(gen,args.managed,known);need(len(pins)==151,"provider_population")
    name=(h["namespace"]+"." if h["namespace"] else "")+h["root_class"]
    node=original.corrected_node(get_typetree_node(ClassIDType.MonoBehaviour,ob.version),gen.get_nodes_up(h["assembly"],name))
    need(original.gradient_layout(node,h["root_field"],h["gradient_fields"]),"gradient_layout")
    tree,exact=original.read_roundtrip(ob,node);need(exact,"original_roundtrip")
    ext=[getattr(x,"path",None) for x in f.externals]
    sf,sp=at_path(tree,("m_Script",))
    need(owner_ref(rel,sf,ext,known)=="Raft_Data/"+c["script"]["owner"] and sp==c["script"]["path_id"],"source_script_identity")
    need(all(export.equal(x,y) for a0,b0 in zip(c["keys"],[tree[h["root_field"]][n] for n in h["gradient_fields"]],strict=True) for x,y in zip(a0,b0,strict=True)),"original_key_replay")
    need(all(fingerprint(k)==v for k,v in pins.items()),"provider_drift")
    need(fingerprint(p)==known[rel][1:],"source_drift")
    return tree,rel,ext

def audit(args):
    known=manifest(args.zip2)
    c=jread(args.capture,1048576);t=jread(args.trace,256*1024*1024);q=jread(args.query,65536)
    need(t.get("schema_version")==1 and type(t.get("export_instance")) is str and re.fullmatch(r"[0-9a-f]{32}",t["export_instance"]),"trace_schema")
    asset=read(args.asset,boundary.LIMIT);meta=read(args.meta,1048576)
    b=boundary.audit(asset,meta,q)
    prior=jread(args.prior,65536)
    need(prior["run"]==48023767817 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and prior["cleanup_pass"] and b==prior["observed"]["serialized"],"prior_boundary_replay")
    hit,ap,ae=export.lookup(t["objects"],c["asset"],114,known)
    need(hit==1 and ae and ap[:2]==(q["assetGuid"],q["assetId"]),"same_export_asset")
    path,ep=exported_pointer(boundary.decode_asset(asset,q["assetId"]))
    tree,rel,ext=target_source(args,c,known);f,p=at_path(tree,path);owner=owner_ref(rel,f,ext,known)
    result=dict(scope="exact_same_export_gradient_external_pointer_coordinate",
        exact_prior_serialized_boundary_replay=True,source_roundtrip_exact=True,source_coordinate_exact=True,
        original_pointer_owner_resolved=owner is not None,original_destination_exists=False,
        original_destination_class_id=None,source_trace_rows=0,destination_trace_rows=0,
        reciprocal_trace_exact=False,reciprocal_trace_exportable=False,
        destination_payload_equivalence_verified=False,field_type_compatibility_verified=False,
        original_serialized_asset_import_verified=False,callback_safety_verified=False,
        runtime_reachability_verified=False,production=False,device=False,XAPK=False)
    if owner is not None:
        op=source_path(args.input_root,owner,known);env,file=load_owner(op);obj=file.objects.get(p)
        if obj is not None:
            cls=int(obj.type);need(0<=cls<2**31,"destination_class")
            result.update(original_destination_exists=True,original_destination_class_id=cls)
            result.update(trace_join(t["objects"],(owner,p,cls),ep,known))
        need(fingerprint(op)==known[owner][1:],"target_drift")
    need(read(args.asset,boundary.LIMIT)==asset and read(args.meta,1048576)==meta,"asset_drift")
    return result

class Controls(unittest.TestCase):
    def setUp(self):
        self.known={"Raft_Data/a.assets":None,"Raft_Data/b.assets":None}
        self.ep=("a"*32,2800000,3)
        self.target=("Raft_Data/b.assets",9,28)
        self.row=dict(source=dict(owner="b.assets",path_id=9),class_id=28,export=dict(guid=self.ep[0],file_id=self.ep[1],type=3),exportable=True)
    def test_nested_coordinate(self):
        path,t=exported_pointer({"m_Script":{"fileID":11500000},"x":[{"ref":{"fileID":self.ep[1],"guid":self.ep[0],"type":3}}]})
        self.assertEqual(t,self.ep);self.assertEqual(at_path({"x":[{"ref":{"m_FileID":1,"m_PathID":9}}]},path),(1,9))
    def test_source_wrong_coordinate(self):
        with self.assertRaisesRegex(ValueError,"coordinate"):at_path({"x":[]},("x",0))
    def test_bool(self):
        with self.assertRaisesRegex(ValueError,"original_pointer_identity"):at_path({"x":{"m_FileID":False,"m_PathID":9}},("x",))
    def test_source_null(self):
        with self.assertRaisesRegex(ValueError,"original_pointer_identity"):at_path({"x":{"m_FileID":0,"m_PathID":0}},("x",))
    def test_local_owner(self):self.assertEqual(owner_ref("Raft_Data/a.assets",0,[],self.known),"Raft_Data/a.assets")
    def test_external_archive(self):self.assertEqual(owner_ref("Raft_Data/a.assets",1,["archive:/b.assets/b.assets"],self.known),"Raft_Data/b.assets")
    def test_foreign_path(self):self.assertIsNone(owner_ref("Raft_Data/a.assets",1,["foreign/b.assets"],self.known))
    def test_invalid_index(self):self.assertIsNone(owner_ref("Raft_Data/a.assets",2,["b.assets"],self.known))
    def test_reciprocal(self):self.assertTrue(trace_join([self.row],self.target,self.ep,self.known)["reciprocal_trace_exportable"])
    def test_duplicate(self):self.assertFalse(trace_join([self.row,self.row],self.target,self.ep,self.known)["reciprocal_trace_exact"])
    def test_different_class(self):self.assertFalse(trace_join([dict(self.row,class_id=21)],self.target,self.ep,self.known)["reciprocal_trace_exact"])
    def test_nonexportable(self):
        r=trace_join([dict(self.row,exportable=False)],self.target,self.ep,self.known);self.assertTrue(r["reciprocal_trace_exact"]);self.assertFalse(r["reciprocal_trace_exportable"])
    def test_different_destination(self):
        r=trace_join([dict(self.row,export=dict(guid="b"*32,file_id=2800000,type=3))],self.target,self.ep,self.known);self.assertEqual(r["destination_trace_rows"],0);self.assertFalse(r["reciprocal_trace_exact"])
    def test_multiple_external(self):
        p=dict(fileID=self.ep[1],guid=self.ep[0],type=3)
        with self.assertRaisesRegex(ValueError,"one_external"):exported_pointer({"a":p,"b":p})

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("zip2","input-root","managed","capture","trace","query","asset","meta","prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_EXTERNAL_POINTER_JOIN_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_GRADIENT_EXTERNAL_POINTER_JOIN_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e);print("GT_GRADIENT_EXTERNAL_POINTER_JOIN_INCONCLUSIVE="+(s if re.fullmatch(r"[a-z0-9_]{1,80}",s) else "other"));raise SystemExit(2) from None

if __name__=="__main__":main()

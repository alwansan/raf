"""Strict, byte-local, source-free PPtr type transition planner.

No file writes, original assets or callbacks. Accept only an independently
pinned document identity, path and tuple. Change one ASCII digit and prove
the reverse transition restores all bytes.
"""
import copy
import hashlib
import json
import re
import unittest
import yaml

LIMIT=8*1024*1024
HEADER=re.compile(rb"(?m)^--- !u!114 &(-?[0-9]{1,20})\r?$")
GUID=re.compile(r"[0-9a-f]{32}")

def need(ok,code):
    if not ok:raise ValueError(code)

def sha(raw):return hashlib.sha256(raw).hexdigest()

class Unique(yaml.SafeLoader):pass
def mapping(loader,node,deep=False):
    out={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=deep)
        need(type(key) is str and key not in out,"duplicate_or_nonstring_key")
        out[key]=loader.construct_object(v,deep=deep)
    return out
Unique.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)

def decode(raw,fid):
    need(type(raw) is bytes and 0<len(raw)<=LIMIT and type(fid) is int and fid!=0,"document_bound")
    heads=list(HEADER.finditer(raw))
    need(len(heads)==1 and int(heads[0][1])==fid and len(re.findall(rb"(?m)^---(?:[ \t]|\r?$)",raw))==1,"document_identity")
    h=heads[0]
    need(raw[:h.start()].replace(b"\r\n",b"\n") in (b"",b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"),"document_prefix")
    body=raw[h.end():].decode("utf8")
    depth=events=0
    for e in yaml.parse(body,Loader=yaml.SafeLoader):
        events+=1
        need(events<=50000 and not getattr(e,"anchor",None) and not getattr(e,"tag",None) and not isinstance(e,yaml.AliasEvent),"yaml_indirection")
        if isinstance(e,(yaml.MappingStartEvent,yaml.SequenceStartEvent)):
            depth+=1;need(depth<=32,"depth")
        elif isinstance(e,(yaml.MappingEndEvent,yaml.SequenceEndEvent)):depth-=1
    need(depth==0,"depth")
    doc=yaml.load(body,Loader=Unique)
    need(type(doc) is dict and set(doc)=={"MonoBehaviour"} and type(doc["MonoBehaviour"]) is dict,"root_document")
    node=yaml.compose(body,Loader=yaml.SafeLoader)
    return doc["MonoBehaviour"],node,h.end(),body

def tuple_exact(d):
    need(type(d) is dict and set(d)=={"fileID","guid","type"},"tuple_shape")
    g,f,t=d["guid"],d["fileID"],d["type"]
    need(type(g) is str and GUID.fullmatch(g) and int(g,16)!=0 and type(f) is int and f!=0 and -(2**63)<=f<2**63 and type(t) is int and t in (2,3),"tuple_identity")
    return g,f,t

def unique_pointer(doc):
    found=[]
    def visit(v,path):
        if type(v) is dict:
            if "fileID" in v:
                need(type(v["fileID"]) is int,"fileid_type")
                if path!=("m_Script",) and v["fileID"]!=0:
                    found.append((path,tuple_exact(v)))
                return
            for k,x in v.items():visit(x,path+(k,))
        elif type(v) is list:
            for i,x in enumerate(v):visit(x,path+(i,))
    visit(doc,())
    need(len(found)==1,"external_population")
    return found[0]

def descend(node,path):
    for k in path:
        if type(k) is str:
            need(isinstance(node,yaml.MappingNode),"mapping_coordinate")
            hits=[v for x,v in node.value if isinstance(x,yaml.ScalarNode) and x.tag=="tag:yaml.org,2002:str" and x.value==k]
            need(len(hits)==1,"mapping_coordinate")
            node=hits[0]
        else:
            need(type(k) is int and isinstance(node,yaml.SequenceNode) and 0<=k<len(node.value),"sequence_coordinate")
            node=node.value[k]
    return node

def change(raw,*,document_sha,fid,path,expected,target):
    need(type(document_sha) is str and document_sha==sha(raw),"source_pin")
    need(type(path) is tuple and 0<len(path)<=32 and path!=("m_Script",),"coordinate")
    need(type(expected) is tuple and len(expected)==3 and expected[1]==2800000 and expected[2] in (2,3) and target in (2,3) and target!=expected[2],"transition")
    doc,node,offset,body=decode(raw,fid)
    need(unique_pointer(doc)==(path,expected),"coordinate_tuple")
    n=descend(node,("MonoBehaviour",)+path+("type",))
    need(isinstance(n,yaml.ScalarNode) and n.tag=="tag:yaml.org,2002:int" and n.style is None and n.value==str(expected[2]),"canonical_type_scalar")
    start=offset+len(body[:n.start_mark.index].encode("utf8"))
    end=offset+len(body[:n.end_mark.index].encode("utf8"))
    need(end==start+1 and raw[start:end]==str(expected[2]).encode(),"byte_span")
    patched=raw[:start]+str(target).encode()+raw[end:]
    need(len(patched)==len(raw) and raw[:start]==patched[:start] and raw[end:]==patched[end:],"byte_delta")
    after,*_=decode(patched,fid)
    expected_after=(expected[0],expected[1],target)
    need(unique_pointer(after)==(path,expected_after),"after_tuple")
    comparison=copy.deepcopy(doc);d=comparison
    for k in path:d=d[k]
    d["type"]=target
    need(comparison==after,"semantic_delta")
    return patched

def roundtrip(raw,*,document_sha,fid,path,expected):
    need(expected[2]==3,"source_type")
    a=change(raw,document_sha=document_sha,fid=fid,path=path,expected=expected,target=2)
    b=change(a,document_sha=sha(a),fid=fid,path=path,expected=(expected[0],expected[1],2),target=3)
    need(b==raw and sum(x!=y for x,y in zip(raw,a))==1,"reverse_exact")
    return a

class Controls(unittest.TestCase):
    gid="a"*32
    sg="b"*32
    path=("gradientData","items",0,"textureReference")
    expected=(gid,2800000,3)
    def fixture(self):
        return ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\nMonoBehaviour:\n"
                "  m_Script: {fileID: 11500000, guid: "+self.sg+", type: 3}\n"
                "  m_Name: Caf\u00e9\n  otherType: 3\n  gradientData:\n    items:\n"
                "    - textureReference: {fileID: 2800000, guid: "+self.gid+", type: 3}\n"
                "      value: 0.25\n  nullReference: {fileID: 0}\n").encode()
    def run_delta(self,raw,**kw):
        args=dict(document_sha=sha(raw),fid=11400000,path=self.path,expected=self.expected);args.update(kw)
        return roundtrip(raw,**args)
    def test_exact(self):
        raw=self.fixture();out=self.run_delta(raw)
        self.assertEqual(out,raw.replace(("guid: "+self.gid+", type: 3").encode(),("guid: "+self.gid+", type: 2").encode()))
    def test_crlf(self):self.assertEqual(len(self.run_delta(self.fixture().replace(b"\n",b"\r\n"))),len(self.fixture().replace(b"\n",b"\r\n")))
    def test_block_tuple(self):
        raw=self.fixture().replace(("textureReference: {fileID: 2800000, guid: "+self.gid+", type: 3}").encode(),("textureReference:\n        fileID: 2800000\n        guid: "+self.gid+"\n        type: 3").encode())
        self.assertIn(b"        type: 2",self.run_delta(raw))
    def test_reordered(self):
        raw=self.fixture().replace(("fileID: 2800000, guid: "+self.gid+", type: 3").encode(),("type: 3, guid: "+self.gid+", fileID: 2800000").encode())
        self.assertIn(b"type: 2, guid:",self.run_delta(raw))
    def test_wrong_pin(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture(),document_sha="0"*64)
    def test_wrong_path(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture(),path=("otherType",))
    def test_wrong_id(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture(),fid=11400001)
    def test_wrong_guid(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture(),expected=("c"*32,2800000,3))
    def test_duplicate_pointer(self):
        raw=self.fixture()+("  extra: {fileID: 2800000, guid: "+self.gid+", type: 3}\n").encode()
        with self.assertRaises(ValueError):self.run_delta(raw)
    def test_duplicate_key(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture().replace(b"type: 3}\n      value",b"type: 3, type: 3}\n      value"))
    def test_alias(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture().replace(b"gradientData:",b"gradientData: &x")+b"  extra: *x\n")
    def test_noncanonical(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture().replace(("guid: "+self.gid+", type: 3").encode(),("guid: "+self.gid+", type: 03").encode()))
    def test_script_path(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture(),path=("m_Script",))
    def test_multi_document(self):
        with self.assertRaises(ValueError):self.run_delta(self.fixture()+b"--- !u!114 &11400001\nMonoBehaviour: {}\n")

if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():
        print("GT_POINTER_TYPE_DELTA_CONTROLS_PASS="+str(r.testsRun))
        print("GT_POINTER_TYPE_DELTA_CENSUS "+json.dumps(dict(scope="authored_source_free_byte_local_pointer_type_transition",controls=r.testsRun,one_byte_change=True,reverse_exact=True,original_inputs_acquired=False,original_pointer_remapped=False,unity_executed=False,production=False,device=False,XAPK=False),sort_keys=True))
    raise SystemExit(0 if r.wasSuccessful() else 2)

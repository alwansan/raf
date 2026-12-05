"""Fail-closed reference census for actual native scene/prefab documents.

No original asset content, GUID or fileID is published. This static classifier
does not prove Unity import, script availability or renderer identity.
"""
import re,unittest
from collections import Counter
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate

HEADER=re.compile(r"--- !u!([0-9]+) &(-?(?:0|[1-9][0-9]{0,18}))(?: (stripped))?\Z")
BUILTINS=frozenset(("0000000000000000e000000000000000","0000000000000000f000000000000000"))
MAX_DOCUMENTS=1000000
MAX_TREE_NODES=2000000

def need(ok,code):gate.need(ok,code)
def integer(v):return type(v) is int and -(1<<63)<=v<(1<<63)

def split_documents(raw):
    need(type(raw) is bytes and 0<len(raw)<=256*1024*1024,"scene_boundary_size")
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    need(text.startswith("%YAML"),"scene_boundary_yaml")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text))
    need(0<len(heads)<=MAX_DOCUMENTS,"scene_boundary_count")
    headers={};bodies={}
    for i,h in enumerate(heads):
        m=HEADER.fullmatch(h.group())
        need(m is not None,"scene_boundary_header")
        cls,fid=int(m[1]),int(m[2])
        need(integer(fid) and fid and fid not in headers,"scene_boundary_header")
        headers[fid]=(cls,bool(m[3]))
        bodies[fid]=text[h.end():heads[i+1].start() if i+1<len(heads) else len(text)]
    return headers,bodies

def classify(ptr,local,admitted,containers,known_guids):
    # A present GUID alone never proves a matching typed target.
    keys=set(ptr)
    if keys not in ({"fileID"},{"fileID","guid","type"}) or not integer(ptr.get("fileID")):
        return "malformed_pointer"
    fid=ptr["fileID"]
    if keys=={"fileID"}:
        if not fid:return "null"
        if fid not in local:return "missing_local_anchor"
        return "local_stripped_anchor" if local[fid][1] else "local_anchor"
    g,t=ptr["guid"],ptr["type"]
    if type(g) is not str or not gate.GUID.fullmatch(g.lower()) or type(t) is not int:return "malformed_pointer"
    g=g.lower()
    if g==gate.ZERO:
        return classify({"fileID":fid},local,admitted,containers,known_guids) if t==0 else "malformed_pointer"
    if not fid:return "malformed_pointer"
    if g in BUILTINS:return "builtin_unverified" if t in (0,2,3) else "malformed_pointer"
    if t not in (2,3):return "malformed_pointer"
    if (g,fid) in admitted:return "admitted_identity_type2" if t==2 else "admitted_identity_type3_unverified"
    if g in containers:
        if fid not in containers[g]:return "missing_container_anchor"
        return "external_container_stripped_anchor" if containers[g][fid][1] else "external_container_anchor"
    if g in known_guids:return "other_export_guid_unadmitted"
    return "missing_export_guid"

def pointers(tree):
    # Walk each occurrence; cap expansion and reject recursive aliases rather
    # than silently deduplicating repeated actual references.
    stack=[(tree,False)];active=set();seen=0
    while stack:
        node,leave=stack.pop()
        if leave:active.remove(id(node));continue
        seen+=1;need(seen<=MAX_TREE_NODES,"scene_boundary_tree_budget")
        if isinstance(node,(dict,list)):
            need(id(node) not in active,"scene_boundary_recursive_alias")
            active.add(id(node));stack.append((node,True))
            if isinstance(node,dict) and "fileID" in node:
                yield node
                continue
            values=node.values() if isinstance(node,dict) else node
            stack.extend((x,False) for x in values)

def census(documents,admitted,known_guids,parse):
    """documents maps actual container GUID -> bytes, all private.
    admitted holds exact planned (guid,fileID) pairs, not proof of import.
    Every parsed document counts independently, including stripped objects.
    """
    need(bool(documents) and len(documents)<=20000,"scene_boundary_container_scope")
    need(all(type(g) is str and gate.GUID.fullmatch(g) and g!=gate.ZERO for g in documents),"scene_boundary_guid")
    need(all(type(g) is str and gate.GUID.fullmatch(g) and g!=gate.ZERO and integer(fid) and fid for g,fid in admitted),"scene_boundary_identity")
    need(not set(documents)&{g for g,_ in admitted},"scene_boundary_alias")
    containers={};bodies={}
    for g,raw in documents.items():containers[g],bodies[g]=split_documents(raw)
    result=Counter();by_class=Counter();unresolved_docs=0
    for g,rows in bodies.items():
        local=containers[g]
        for fid,body in rows.items():
            result["documents"]+=1
            cls,stripped=local[fid]
            result["stripped_documents"]+=int(stripped)
            try:
                tree=parse(body)
                need(type(tree) is dict and len(tree)==1 and type(next(iter(tree.values()))) is dict,"scene_boundary_root")
                refs=Counter(classify(p,local,admitted,containers,known_guids) for p in pointers(tree))
            except (KeyError,TypeError,ValueError,OverflowError):
                result["unparsed_documents"]+=1;continue
            result["parsed_documents"]+=1;result.update(refs)
            if any(refs[x] for x in ("malformed_pointer","missing_local_anchor","missing_container_anchor","other_export_guid_unadmitted","missing_export_guid","builtin_unverified","admitted_identity_type3_unverified","local_stripped_anchor","external_container_stripped_anchor")):
                unresolved_docs+=1;by_class[str(cls)]+=1
    result["documents_with_unverified_edges"]=unresolved_docs
    return {"counts":dict(result),"unverified_document_class_counts":dict(by_class),"containers":len(containers),"static_reference_census_only":True,"actual_unity_import_verified":False,"production":False,"device":False,"XAPK":False}

class Controls(unittest.TestCase):
    def setUp(self):
        self.g="1"*32;self.h="2"*32;self.a="3"*32;self.other="4"*32
        self.local={1:(1,False),2:(4,True)}
        self.containers={self.h:{8:(1,False),9:(4,True)}}
        self.admitted={(self.a,4300000)}
    def cls(self,p):
        return classify(p,self.local,self.admitted,self.containers,{self.other})
    def p(self,g,f=4300000,t=2):return dict(fileID=f,guid=g,type=t)
    def test_local_and_null(self):
        self.assertEqual([self.cls({"fileID":v}) for v in (0,1,2,3)],["null","local_anchor","local_stripped_anchor","missing_local_anchor"])
    def test_exact_not_guid_only(self):
        self.assertEqual(self.cls(self.p(self.a)),"admitted_identity_type2")
        self.assertEqual(self.cls(self.p(self.a,t=3)),"admitted_identity_type3_unverified")
        self.assertEqual(self.cls(self.p(self.a,1)),"missing_export_guid")
        self.assertEqual(self.cls(self.p(self.other)),"other_export_guid_unadmitted")
    def test_containers(self):
        self.assertEqual([self.cls(self.p(self.h,i)) for i in (8,9,10)],["external_container_anchor","external_container_stripped_anchor","missing_container_anchor"])
    def test_builtin_and_malformed(self):
        self.assertEqual(self.cls(self.p(next(iter(BUILTINS)),1,0)),"builtin_unverified")
        for p in ({"fileID":True},{"fileID":1,"guid":self.a},{"fileID":1,"guid":self.a,"type":0},self.p(self.a,0),self.p(self.a,t=4)):
            self.assertEqual(self.cls(p),"malformed_pointer")
    def test_header_identity(self):
        raw=b"%YAML 1.1\n--- !u!1 &1\nGameObject: {}\n--- !u!4 &2 stripped\nTransform: {}\n"
        h,b=split_documents(raw)
        self.assertEqual(h,self.local);self.assertEqual(set(b),{1,2})
        with self.assertRaises(ValueError):split_documents(raw.replace(b"&2 stripped",b"&1"))
    def test_occurrences_and_cycles(self):
        p={"fileID":1};self.assertEqual(list(pointers([p,p])),[p,p])
        cyc=[];cyc.append(cyc)
        with self.assertRaises(ValueError):list(pointers(cyc))
    def test_census(self):
        from scripts.gt_particle108_local_texture_document import strict_mapping
        raw=("%YAML 1.1\n--- !u!1 &1\nGameObject:\n  x: {fileID: 1}\n  y: {fileID: 3}\n  z: {fileID: 4300000, guid: "+self.a+", type: 2}\n--- !u!4 &2 stripped\nTransform: {}\n").encode()
        # GUIDs composed only of decimal digits must remain strings in YAML.
        raw=raw.replace(self.a.encode(),('"'+self.a+'"').encode())
        r=census({self.g:raw},self.admitted,{self.other},strict_mapping)
        self.assertEqual(r["counts"]["parsed_documents"],2)
        self.assertEqual(r["counts"]["missing_local_anchor"],1)
        self.assertEqual(r["counts"]["admitted_identity_type2"],1)
        self.assertEqual(r["counts"]["documents_with_unverified_edges"],1)
        self.assertFalse(r["actual_unity_import_verified"])
    def test_alias_rejected(self):
        with self.assertRaises(ValueError):census({self.a:b"x"},self.admitted,set(),None)

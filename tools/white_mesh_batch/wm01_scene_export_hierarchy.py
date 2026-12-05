"""Bounded actual exported scene ancestry and source local/world TRS comparison.

The renderer/filter are joined by the parent same-instance export trace.
GameObject and Transform identities below are actual document edges, not a
separate source path-ID trace. No source coordinates or identifiers emitted.
"""
import math,re,struct,unittest
from tools.gt_shader_fanout import audit as fanout
from scripts.gt_particle108_local_texture_document import strict_mapping
from tools.gt_distinct_rank_scene_draw import audit as draw
from tools.gt_original_light_hierarchy.audit import local,flag

ROOTS={1:"GameObject",4:"Transform",224:"RectTransform"}
FIELDS=(("m_LocalPosition",("x","y","z")),("m_LocalRotation",("x","y","z","w")),("m_LocalScale",("x","y","z")))
def need(ok):
    if not ok:raise ValueError("scene_hierarchy_contract")
def local_id(p,nullable=False):
    need(type(p) is dict and set(p) in ({"fileID"},{"fileID","guid","type"}))
    i=p["fileID"];need(type(i) is int and -(1<<63)<=i<(1<<63))
    if "guid" in p:need(p["guid"]=="0"*32 and type(p["type"]) is int and p["type"]==0)
    need(nullable or i!=0);return i
def f32(x):
    need(type(x) in (float,int) and math.isfinite(x))
    v=struct.unpack("<f",struct.pack("<f",x))[0]
    need(math.isfinite(v));return v
def local_trs(d):
    result={}
    for field,keys in FIELDS:
        v=d[field];need(type(v) is dict and all(k in v for k in keys))
        result[field]={k:f32(v[k]) for k in keys}
    return result
def source_chain(g,rid,fid):
    go=local(g.body(rid)["m_GameObject"],g.table,{("GameObject",1)})
    need(local(g.body(fid)["m_GameObject"],g.table,{("GameObject",1)})==go and rid in g.ids(go) and fid in g.ids(go))
    need(flag(g.body(rid).get("m_Enabled"))[0] is True)
    chain=g.chain(g.transform_for(go),go)
    need(len(chain)==5 and all(a is True for a,_,_ in chain))
    layer=g.body(go)["m_Layer"];need(type(layer) is int and 0<=layer<=31)
    return dict(layer=layer,chain=[local_trs(d) for _,_,d in chain])
class SceneDocs:
    def __init__(self,raw):
        need(isinstance(raw,bytes) and 0<len(raw)<=160*1024**2 and raw.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"))
        self.text=raw.decode("utf-8-sig").replace("\r\n","\n")
        self.rows={}
        prev=None
        for h in re.finditer(r"(?m)^---[^\n]*$",self.text):
            m=fanout.HEAD.fullmatch(h.group());need(m is not None)
            cls,fid=int(m[1]),fanout.integer(m[2]);need(fid!=0 and fid not in self.rows)
            if prev is not None:self.rows[prev][3]=h.start()
            self.rows[fid]=[cls,bool(m[3]),h.end(),len(self.text)]
            need(len(self.rows)<=fanout.MAX_DOCS);prev=fid
        need(bool(self.rows));self.cache={}
    def body(self,i,classes):
        need(i in self.rows);c,stripped,a,b=self.rows[i]
        need(c in classes and not stripped and c in ROOTS and b-a<=4*1024**2)
        if i not in self.cache:
            d=strict_mapping(self.text[a:b]);root=ROOTS[c]
            need(set(d)=={root} and type(d[root]) is dict);self.cache[i]=d[root]
        return self.cache[i]
    def components(self,i):
        go=self.body(i,{1});p=go["m_Component"]
        need(type(p) is list and 0<len(p)<=4096)
        ids=[local_id(x["component"]) for x in p]
        need(len(ids)==len(set(ids)) and all(i in self.rows for i in ids))
        return go,ids
    def transform(self,go):
        _,ids=self.components(go);t=[i for i in ids if self.rows[i][0] in (4,224)]
        need(len(t)==1);return t[0]
    def ancestry(self,go,rid,fid):
        target,ids=self.components(go)
        need(rid in ids and fid in ids and self.rows[rid][0]==23 and self.rows[fid][0]==33)
        layer=target["m_Layer"];need(type(layer) is int and 0<=layer<=31)
        t=self.transform(go);seen=set();chain=[];child=None
        while t:
            need(t not in seen and len(chain)<256);seen.add(t)
            d=self.body(t,{4,224});owner=local_id(d["m_GameObject"])
            body,ids=self.components(owner);need(self.transform(owner)==t)
            if not chain:need(owner==go)
            active=body["m_IsActive"];need(type(active) in (int,bool) and active in (0,1))
            kids=d["m_Children"];need(type(kids) is list and len(kids)<=250000)
            kids=[local_id(k) for k in kids]
            need(len(kids)==len(set(kids)) and all(k in self.rows and self.rows[k][0] in (4,224) for k in kids))
            if child is not None:need(child in kids)
            chain.append((bool(active),local_trs(d)))
            child=t;t=local_id(d["m_Father"],True)
        return dict(layer=layer,chain=chain)
def compare(source,exported):
    sc,ec=source["chain"],exported["chain"]
    depth_exact=len(sc)==len(ec)
    active=all(a for a,_ in ec)
    rows=[];count=0
    if depth_exact:
        for a,(_,b) in zip(sc,ec,strict=True):
            same=[all(struct.pack("<f",a[f][k])==struct.pack("<f",b[f][k]) for k in keys) for f,keys in FIELDS]
            rows.append(all(same));count+=sum(same)
    world=False;world_measured=False
    if active and ec:
        x=draw.world([(True,"",d) for d in sc]);y=draw.world([(True,"",d) for _,d in ec])
        world_measured=True;world=all(math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-5) for a,b in zip(x,y,strict=True))
    layer_exact=source["layer"]==exported["layer"]
    return dict(status="MEASURED",source_chain_depth=len(sc),export_chain_depth=len(ec),depth_exact=depth_exact,
                active_hierarchy_exact=active,layer_exact=layer_exact,local_trs_rows_exact=sum(rows),
                local_trs_vectors_exact=count,local_trs_vectors_expected=3*len(sc),
                world_matrix_measured=world_measured,world_matrix_within_tolerance=world,
                exported_world_transform_verified=depth_exact and active and layer_exact and count==3*len(sc) and world,
                independent_ancestor_source_id_trace=False,unity_runtime_world_verified=False)
def observe(source,raw,go,rid,fid):
    return compare(source,SceneDocs(raw).ancestry(go,rid,fid))

class Controls(unittest.TestCase):
    def fixture(self):
        def go(i,cs):
            return f"--- !u!1 &{i}\nGameObject:\n  m_Component:\n"+"".join("  - component: {fileID: "+str(c)+"}\n" for c in cs)+"  m_IsActive: 1\n  m_Layer: 2\n"
        def tr(i,owner,parent,kids,x):
            return f"--- !u!4 &{i}\nTransform:\n  m_GameObject: {{fileID: {owner}}}\n  m_Father: {{fileID: {parent}}}\n  m_Children: {kids}\n  m_LocalPosition: {{x: {x}, y: 0, z: 0}}\n  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}\n  m_LocalScale: {{x: 1, y: 1, z: 1}}\n"
        s="%YAML 1.1\n"+go(1,[2,3,4])+tr(2,1,6,"[]",2)+"--- !u!23 &3\nMeshRenderer: {}\n--- !u!33 &4\nMeshFilter: {}\n"+go(5,[6])+tr(6,5,0,"[{fileID: 2}]",3)
        def vals(x):return {"m_LocalPosition":{"x":x,"y":0.,"z":0.},"m_LocalRotation":{"x":0.,"y":0.,"z":0.,"w":1.},"m_LocalScale":{"x":1.,"y":1.,"z":1.}}
        return dict(layer=2,chain=[vals(2.),vals(3.)]),s.encode()
    def test_exact(self):
        s,b=self.fixture();q=observe(s,b,1,3,4);self.assertTrue(q["exported_world_transform_verified"]);self.assertEqual(q["local_trs_vectors_exact"],6)
    def test_changed(self):
        s,b=self.fixture();q=observe(s,b.replace(b"x: 2,",b"x: 4,",1),1,3,4);self.assertFalse(q["exported_world_transform_verified"])
    def test_broken_parent(self):
        s,b=self.fixture()
        with self.assertRaises(ValueError):observe(s,b.replace(b"[{fileID: 2}]",b"[]"),1,3,4)
    def test_inactive(self):
        s,b=self.fixture();q=observe(s,b.replace(b"m_IsActive: 1",b"m_IsActive: 0",1),1,3,4);self.assertFalse(q["exported_world_transform_verified"])
    def test_wrong_owner(self):
        s,b=self.fixture()
        with self.assertRaises(ValueError):observe(s,b,5,3,4)

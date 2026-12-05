"""Source-relative actual export scene hierarchy fidelity.
Anchor only on independently traced Renderer/Filter. Ancestor correspondence
is inferred by reciprocal topology, never by a claimed direct ancestor trace.
Private native IDs and source data are never emitted.
"""
import math,struct,unittest
from collections import Counter,defaultdict
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate

def need(ok,code):gate.need(ok,code)

ROOTS={1:"GameObject",4:"Transform",224:"RectTransform",23:"MeshRenderer",33:"MeshFilter"}
TRANSFORMS={4,224}

def local(p,nullable=False):
    need(type(p) is dict and set(p)=={"fileID"} and type(p["fileID"]) is int and -(1<<63)<=p["fileID"]<(1<<63),"scene_local_pointer")
    fid=p["fileID"]
    need(fid!=0 or nullable,"scene_local_pointer")
    return fid or None

def flag(v):
    need(type(v) in (int,bool) and v in (0,1),"scene_flag")
    return bool(v)

def vec(t,k,keys):
    value=t[k]
    need(type(value) is dict and set(value)==set(keys),"scene_vector")
    q=tuple(value[x] for x in keys)
    need(all(type(x) in (int,float) and math.isfinite(x) for x in q),"scene_vector")
    return tuple(struct.pack("<f",x) for x in q)

def node_fields(go,tr):
    layer=go["m_Layer"]
    need(type(layer) is int and 0<=layer<=31,"scene_layer")
    return dict(active=flag(go["m_IsActive"]),layer=layer,
        position=vec(tr,"m_LocalPosition","xyz"),rotation=vec(tr,"m_LocalRotation","xyzw"),scale=vec(tr,"m_LocalScale","xyz"))

class NativeScene:
    def __init__(self,headers,body):
        self.headers=headers;self.body=body;self.cache={}
    def components(self,go):
        need(self.headers.get(go)==1,"scene_gameobject_class")
        t=self.body(go);rows=t["m_Component"]
        need(type(rows) is list and len(rows)<=4096,"scene_components")
        ids=[]
        for row in rows:
            need(type(row) is dict and set(row)=={"component"},"scene_components")
            ids.append(local(row["component"]))
        need(len(ids)==len(set(ids)),"scene_components")
        return ids
    def transform(self,go):
        matches=[i for i in self.components(go) if self.headers.get(i) in TRANSFORMS]
        need(len(matches)==1,"scene_transform_membership")
        return matches[0]
    def node(self,i):
        if i not in self.cache:
            need(self.headers.get(i) in TRANSFORMS,"scene_transform_class")
            t=self.body(i);go=local(t["m_GameObject"])
            need(self.transform(go)==i,"scene_transform_membership")
            parent=local(t["m_Father"],True)
            kids=t["m_Children"]
            need(type(kids) is list and len(kids)<=20000,"scene_children")
            ids=[local(x) for x in kids]
            need(len(ids)==len(set(ids)),"scene_children")
            self.cache[i]=(go,parent,set(ids),node_fields(self.body(go),t))
        return self.cache[i]
    def chain(self,r,f):
        need(self.headers.get(r)==23 and self.headers.get(f)==33,"scene_renderer_class")
        go=local(self.body(r)["m_GameObject"])
        need(local(self.body(f)["m_GameObject"])==go and {r,f}<=set(self.components(go)),"scene_renderer_membership")
        i=self.transform(go);seen=set();result=[];child=None
        while i is not None:
            need(i not in seen and len(seen)<128,"scene_parent_cycle_or_depth")
            seen.add(i);_,parent,kids,fields=self.node(i)
            need(child is None or child in kids,"scene_parent_reciprocity")
            result.append((i,fields));child=i;i=parent
        return result

def compare_chains(before,after,forward,reverse):
    if len(before)!=len(after):return "depth_drift",Counter()
    # No tentative alias map is committed on a structurally conflicting chain.
    f={};r={};c=Counter()
    for (s,x),(t,y) in zip(before,after):
        if forward.get(s,t)!=t or reverse.get(t,s)!=s or f.get(s,t)!=t or r.get(t,s)!=s:return "hierarchy_alias",Counter()
        f[s]=t;r[t]=s
        need(set(x)==set(y)=={"active","layer","position","rotation","scale"},"scene_field_scope")
        if s not in forward:
            for k in x:
                c[k+"_exact" if x[k]==y[k] else k+"_drift"]+=1
    forward.update(f);reverse.update(r)
    return ("exact_relative_chain" if all(x==y for (_,x),(_,y) in zip(before,after)) else "node_field_drift"),c

def read_scene(path):
    import re,yaml
    from tools.gt_shader_fanout import audit as native
    from scripts.gt_particle108_local_texture_document import strict_mapping
    raw=native.snapshot(path,native.MAX_FILE).decode("utf-8-sig").replace("\r\n","\n")
    need(raw.startswith("%YAML"),"scene_native_yaml")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",raw))
    need(0<len(heads)<=1000000,"scene_header_budget")
    headers={};spans={}
    for i,h in enumerate(heads):
        m=native.HEAD.fullmatch(h.group())
        need(m is not None,"scene_native_yaml_header")
        cls,fid=int(m[1]),native.integer(m[2])
        need(fid and fid not in headers,"scene_native_yaml_header")
        headers[fid]=None if m[3] else cls
        if cls in ROOTS and not m[3]:spans[fid]=(h.end(),heads[i+1].start() if i+1<len(heads) else len(raw))
    def body(fid):
        need(fid in spans,"scene_document_missing")
        start,end=spans[fid];q=strict_mapping(raw[start:end]);name=ROOTS[headers[fid]]
        need(set(q)=={name} and type(q[name]) is dict,"scene_document_root")
        return q[name]
    return NativeScene(headers,body)

def source_chain(graph,owner,r,f,h):
    rt=graph.body(r);ft=graph.body(f)
    go=h.local(rt["m_GameObject"],graph.table,{("GameObject",1)})
    need(h.local(ft["m_GameObject"],graph.table,{("GameObject",1)})==go and {r,f}<=set(graph.ids(go)),"scene_source_membership")
    i=graph.transform_for(go)
    graph.chain(i,go);result=[]
    while i is not None:
        og,_,_,parent,_,td=graph.node(i)
        result.append(((owner,i),node_fields(graph.body(og),td)));i=parent
    return result

def audit(root,plan,rt,project):
    import UnityPy
    from tools.gt_original_light_hierarchy import audit as h
    from tools.gt_top_resource_closure import probe
    rows=plan["rows"];requested={(cls,*row[k]) for row in rows for cls,k in ((23,"renderer"),(33,"filter"))}
    need(len(rows)==630 and len(requested)==1260,"scene_trace_scope")
    traced,bad,_=gate.trace_index(rt,{23,33},requested)
    need(not bad and set(traced)==requested and len(set(traced.values()))==1260,"scene_trace_scope")
    paths=probe.file_index(project,{v[0] for v in traced.values()})
    sources=defaultdict(list)
    for row in rows:sources[row["renderer"][0]].append(row)
    need(len(sources)==4,"scene_source_scope")
    source_nodes=set();forward={};reverse={};c=Counter();fields=Counter();scenes={}
    for owner,group in sorted(sources.items()):
        env=UnityPy.load(str(root/"Raft_Data"/owner));graph=h.Graph(env.file.objects.values())
        for row in group:
            rk=tuple(row["renderer"]);fk=tuple(row["filter"])
            before=source_chain(graph,owner,rk[1],fk[1],h)
            source_nodes.update(k for k,_ in before)
            c["source_serialized_active_renderers"]+=int(all(v["active"] for _,v in before))
            rg,rf=traced[(23,*rk)];fg,ff=traced[(33,*fk)]
            try:
                need(rg==fg and rg in paths,"scene_renderer_file")
                if rg not in scenes:scenes[rg]=read_scene(paths[rg][0])
                after=[((rg,k),v) for k,v in scenes[rg].chain(rf,ff)]
                state,counts=compare_chains(before,after,forward,reverse)
                c[state]+=1;fields.update(counts)
                c["export_serialized_active_renderers"]+=int(all(v["active"] for _,v in after))
            except (ValueError,KeyError,TypeError,OverflowError,OSError,AttributeError):
                c["native_hierarchy_unproved"]+=1
        del graph,env
    need(len(source_nodes)==1280 and c["source_serialized_active_renderers"]==138,"scene_source_scope")
    need(sum(c[k] for k in ("exact_relative_chain","node_field_drift","depth_drift","hierarchy_alias","native_hierarchy_unproved"))==630,"scene_result_partition")
    exact=c["exact_relative_chain"]==630 and len(forward)==len(reverse)==1280 and c["export_serialized_active_renderers"]==138
    return dict(actual_export_scene_context_observed=True,scene_context_counts=dict(c),scene_node_field_counts=dict(fields),source_unique_hierarchy_nodes=len(source_nodes),mapped_relative_hierarchy_nodes=len(forward),actual_scene_files=len(scenes),all_selected_relative_scene_chains_exact=exact,direct_ancestor_trace_verified=False,original_scene_hierarchy_verified=False)

class Controls(unittest.TestCase):
    def test_relative_topology_and_alias(self):
        v=dict(active=True,layer=0,position=(0,),rotation=(0,),scale=(1,))
        a=[(1,v),(2,v)];b=[(11,v),(12,v)];f={};r={}
        status,c=compare_chains(a,b,f,r)
        self.assertEqual(status,"exact_relative_chain");self.assertEqual(c["active_exact"],2)
        self.assertEqual(compare_chains(a,[(11,v),(13,v)],f,r)[0],"hierarchy_alias")
        self.assertEqual(compare_chains([(3,v)],[(11,v)],f,r)[0],"hierarchy_alias")
    def test_field_and_depth_drift(self):
        v=dict(active=True,layer=0,position=(0,),rotation=(0,),scale=(1,));x=dict(v,active=False)
        self.assertEqual(compare_chains([(1,v)],[(2,x)],{},{}),("node_field_drift",Counter(active_drift=1,layer_exact=1,position_exact=1,rotation_exact=1,scale_exact=1)))
        self.assertEqual(compare_chains([(1,v)],[],{}, {})[0],"depth_drift")
    def test_local_pointer(self):
        self.assertEqual(local({"fileID":0},True),None)
        for p in ({"fileID":True},{"fileID":"1"},{"fileID":1,"guid":"1"*32},{"fileID":0}):
            with self.assertRaises(ValueError):local(p)

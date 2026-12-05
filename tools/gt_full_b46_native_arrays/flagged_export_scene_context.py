"""Source-relative actual export scene hierarchy fidelity.
Anchor only on independently traced Renderer/Filter. Ancestor correspondence
is inferred by reciprocal topology, never by a claimed direct ancestor trace.
Private native IDs and source data are never emitted.
"""
import math,re,struct,unittest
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

TRS={"position":("m_LocalPosition","xyz"),"rotation":("m_LocalRotation","xyzw")}

def ordered_word(raw):
    i=struct.unpack("<I",raw)[0]
    return 0x80000000-(i&0x7fffffff) if i&0x80000000 else 0x80000000+i

def classify_trs(before,after):
    counts=Counter()
    for field in TRS:
        x,y=before[field],after[field]
        if x==y:continue
        a=tuple(struct.unpack("<f",v)[0] for v in x)
        b=tuple(struct.unpack("<f",v)[0] for v in y)
        delta=max(abs(i-j) for i,j in zip(a,b))
        ulp=max(abs(ordered_word(i)-ordered_word(j)) for i,j in zip(x,y))
        if not delta:label="signed_zero_only"
        elif field=="rotation" and all(i==-j for i,j in zip(a,b)):label="exact_quaternion_sign_only"
        elif ulp<=1:label="within_one_ulp"
        elif ulp<=4:label="within_four_ulp"
        elif delta<=1e-6:label="absolute_at_most_1e6"
        elif delta<=1e-4:label="absolute_at_most_1e4"
        else:label="absolute_over_1e4"
        counts[field+"_"+label]+=1
    return counts

def float_literal(raw):
    x=struct.unpack("<f",raw)[0]
    need(math.isfinite(x),"scene_repair_nonfinite")
    v=repr(x)
    # PyYAML requires a decimal point for scientific notation.
    if "e" in v and "." not in v.split("e")[0]:v=v.replace("e",".0e")
    return v

def patch_body(body,cls,expected,observed,parse):
    name=ROOTS[cls];d=parse(body)
    need(set(d)=={name} and type(d[name]) is dict,"scene_repair_root")
    t=d[name];changed=body;keys=set()
    for label,(field,axes) in TRS.items():
        need(vec(t,field,axes)==observed[label],"scene_repair_precondition")
        if expected[label]==observed[label]:continue
        pattern=r"(?m)^  "+field+r":[^\r\n]*(?:\r?\n|$)(?: {4,}[^\r\n]*(?:\r?\n|$))*"
        hits=list(re.finditer(pattern,changed))
        need(len(hits)==1,"scene_repair_lexical_scope")
        hit=hits[0];old=hit.group()
        ending="\r\n" if old.endswith("\r\n") else "\n" if old.endswith("\n") else ""
        value="{"+", ".join(a+": "+float_literal(v) for a,v in zip(axes,expected[label]))+"}"
        changed=changed[:hit.start()]+"  "+field+": "+value+ending+changed[hit.end():];keys.add(field)
    q=parse(changed)
    need(set(q)=={name} and type(q[name]) is dict,"scene_repair_root")
    after=q[name]
    need({k:v for k,v in t.items() if k not in keys}=={k:v for k,v in after.items() if k not in keys},"scene_repair_unrelated_drift")
    need(all(vec(after,field,axes)==expected[label] for label,(field,axes) in TRS.items()),"scene_repair_readback")
    return changed

def patch_file(raw,edits,parse,header):
    text=raw.decode("utf-8")
    need(text.lstrip("\ufeff").startswith("%YAML"),"scene_repair_yaml")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text));seen=set();result=[];cursor=0;done=set()
    for i,h in enumerate(heads):
        m=header.fullmatch(h.group().rstrip("\r"))
        need(m is not None,"scene_repair_yaml")
        cls,fid=int(m[1]),int(m[2])
        need(fid and fid not in seen,"scene_repair_yaml");seen.add(fid)
        if fid not in edits:continue
        expected_cls,before,after=edits[fid]
        need(cls==expected_cls and cls in TRANSFORMS and not m[3],"scene_repair_class")
        start,end=h.end(),heads[i+1].start() if i+1<len(heads) else len(text)
        result.append(text[cursor:start]);result.append(patch_body(text[start:end],cls,before,after,parse))
        cursor=end;done.add(fid)
    need(done==set(edits),"scene_repair_document_scope")
    result.append(text[cursor:])
    return "".join(result).encode("utf-8")

def apply_repairs(paths,edits):
    from tools.gt_shader_fanout import audit as native
    from scripts.gt_particle108_local_texture_document import strict_mapping
    grouped=defaultdict(dict)
    for (guid,fid),values in edits.items():grouped[guid][fid]=values
    planned={};budget=0
    for guid,rows in grouped.items():
        path=paths[guid][0]
        need(path.suffix.lower() in (".unity",".prefab",".asset") and not path.is_symlink(),"scene_repair_file")
        raw=native.snapshot(path,native.MAX_FILE);budget+=len(raw)
        need(budget<=256*1024*1024,"scene_repair_budget")
        after=patch_file(raw,rows,strict_mapping,native.HEAD)
        need(after!=raw,"scene_repair_no_change")
        planned[path]=(raw,after)
    for path,(raw,after) in planned.items():need(native.snapshot(path,native.MAX_FILE)==raw,"scene_repair_prewrite_drift")
    changed=[]
    try:
        for path,(raw,after) in planned.items():
            changed.append(path);path.write_bytes(after)
            need(native.snapshot(path,native.MAX_FILE)==after,"scene_repair_readback")
    except Exception:
        for path in changed:path.write_bytes(planned[path][0])
        raise
    return dict(private_transform_documents_repaired=len(edits),private_scene_files_repaired=len(changed))

def audit(root,plan,rt,project,*,repair=False):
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
    source_nodes=set();forward={};reverse={};c=Counter();fields=Counter();scenes={};observations={};drift=Counter();edits={};file_kinds=Counter()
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
                if rg not in scenes:
                    scenes[rg]=read_scene(paths[rg][0])
                    ext=paths[rg][0].suffix.lower()
                    file_kinds[ext if ext in (".unity",".prefab",".asset") else "other"]+=1
                after=[((rg,k),v) for k,v in scenes[rg].chain(rf,ff)]
                state,counts=compare_chains(before,after,forward,reverse)
                c[state]+=1;fields.update(counts)
                if state in ("exact_relative_chain","node_field_drift"):
                    for (sk,x),(tk,y) in zip(before,after):
                        cls=h.kind(graph.table[sk[1]])[1]
                        actual_cls=scenes[rg].headers[tk[1]]
                        packet=(tk,x,y,cls,actual_cls)
                        if sk in observations:need(observations[sk]==packet,"scene_repair_mapping_drift")
                        else:
                            observations[sk]=packet
                            drift.update(classify_trs(x,y))
                            if x["position"]!=y["position"] or x["rotation"]!=y["rotation"]:
                                drift["root_trs_drift" if sk==before[-1][0] else "nonroot_trs_drift"]+=1
                                if cls==actual_cls and all(x[k]==y[k] for k in ("active","layer","scale")):
                                    edits[tk]=(cls,x,y)
                                else:drift["unadmitted_trs_edits"]+=1
                c["export_serialized_active_renderers"]+=int(all(v["active"] for _,v in after))
            except (ValueError,KeyError,TypeError,OverflowError,OSError,AttributeError):
                c["native_hierarchy_unproved"]+=1
        del graph,env
    need(len(source_nodes)==1280 and c["source_serialized_active_renderers"]==138,"scene_source_scope")
    need(sum(c[k] for k in ("exact_relative_chain","node_field_drift","depth_drift","hierarchy_alias","native_hierarchy_unproved"))==630,"scene_result_partition")
    exact=c["exact_relative_chain"]==630 and len(forward)==len(reverse)==1280 and c["export_serialized_active_renderers"]==138
    result=dict(actual_export_scene_context_observed=True,scene_context_counts=dict(c),scene_node_field_counts=dict(fields),scene_trs_drift_classification=dict(drift),actual_export_file_kinds=dict(file_kinds),source_unique_hierarchy_nodes=len(source_nodes),mapped_relative_hierarchy_nodes=len(forward),actual_scene_files=len(scenes),all_selected_relative_scene_chains_exact=exact,direct_ancestor_trace_verified=False,original_scene_hierarchy_verified=False)
    if repair:
        need(c["exact_relative_chain"]+c["node_field_drift"]==630 and len(forward)==len(reverse)==len(observations)==1280 and fields["active_exact"]==fields["layer_exact"]==fields["scale_exact"]==1280 and c["export_serialized_active_renderers"]==138 and not drift["unadmitted_trs_edits"],"scene_repair_mapping_precondition")
        need(len(edits)==drift["root_trs_drift"]+drift["nonroot_trs_drift"],"scene_repair_document_scope")
        result["private_scene_repair_counts"]=apply_repairs(paths,edits)
    return result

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
    def test_drift_bins(self):
        f=lambda x:struct.pack("<f",x)
        a={"position":(f(0),f(1),f(0)),"rotation":(f(0),f(0),f(0),f(1))}
        b={"position":(f(-0.),f(1),f(0)),"rotation":(f(0),f(0),f(0),f(-1))}
        self.assertEqual(classify_trs(a,b),Counter(position_signed_zero_only=1,rotation_exact_quaternion_sign_only=1))
    def test_patch_exact_and_other_document(self):
        from tools.gt_shader_fanout import audit as native
        from scripts.gt_particle108_local_texture_document import strict_mapping
        raw=b"%YAML 1.1\n--- !u!4 &1\nTransform:\n  m_LocalPosition: {x: 1.0, y: 0.0, z: 0.0}\n  m_LocalRotation: {x: 0.0, y: 0.0, z: 0.0, w: 1.0}\n  m_Other: 7\n--- !u!4 &2\nTransform:\n  m_Other: 9\n"
        f=lambda x:struct.pack("<f",x)
        b={"position":(f(1),f(0),f(0)),"rotation":(f(0),f(0),f(0),f(1))}
        a=dict(b,position=(f(1.25),f(-0.),f(1e-8)))
        out=patch_file(raw,{1:(4,a,b)},strict_mapping,native.HEAD)
        self.assertTrue(out.endswith(b"--- !u!4 &2\nTransform:\n  m_Other: 9\n"))
        self.assertIn(b"  m_Other: 7\n",out)
        self.assertIn(b"y: -0.0",out)
        with self.assertRaises(ValueError):patch_file(raw,{3:(4,a,b)},strict_mapping,native.HEAD)
        with self.assertRaises(ValueError):patch_file(raw,{1:(224,a,b)},strict_mapping,native.HEAD)
    def test_local_pointer(self):
        self.assertEqual(local({"fileID":0},True),None)
        for p in ({"fileID":True},{"fileID":"1"},{"fileID":1,"guid":"1"*32},{"fileID":0}):
            with self.assertRaises(ValueError):local(p)

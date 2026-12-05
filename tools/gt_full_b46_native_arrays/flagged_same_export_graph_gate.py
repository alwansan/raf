"""Same-export identity gate for the original flagged renderer cohort.

The source rows MUST be independently rejoined from the authenticated original
owner graph. A private fixture/diagnostic asset GUID cannot substitute for an
actual exporter trace. This gate does not recover payloads or infer aliases.
Only aggregate outcomes leave the private caller.
"""
import re
import unittest
from collections import Counter,defaultdict
from pathlib import PurePosixPath

GUID=re.compile(r"[0-9a-f]{32}\Z")
ZERO="0"*32
CLASSES=(23,33,43,21,48)
FIELDS=("renderer","filter","mesh","material","shader")

def need(ok,code):
    if not ok:raise ValueError(code)

def source_identity(v):
    need(isinstance(v,(tuple,list)) and len(v)==2,"source_key")
    owner,pid=v
    need(type(owner) is str and re.fullmatch(r"[A-Za-z0-9_.-]+",owner) is not None and owner not in (".","..") and type(pid) is int and -(1<<63)<=pid<(1<<63) and pid!=0,"source_identity")
    return owner,pid

def trace_source(v):
    need(type(v) is dict and set(v)=={"owner","path_id"} and type(v["owner"]) is str,"trace_source_schema")
    owner=PurePosixPath(v["owner"].replace("\\","/")).name
    return source_identity((owner,v["path_id"]))

def trace_target(v):
    need(type(v) is dict and set(v)=={"file_id","guid","type"},"trace_target_schema")
    f,g,t=v["file_id"],v["guid"],v["type"]
    need(type(f) is int and -(1<<63)<=f<(1<<63) and f!=0 and type(g) is str and GUID.fullmatch(g.lower()) is not None and g.lower()!=ZERO and type(t) is int and t in (2,3),"trace_target_identity")
    return g.lower(),f

def trace_index(trace,classes,requested):
    need(type(trace) is dict and trace.get("schema_version")==1 and type(trace.get("objects")) is list and len(trace["objects"])<=2000000,"trace_schema")
    targets={};seen=set();bad=set();scope_counts=Counter()
    selected_owners={(cls,owner) for cls,owner,pid in requested if cls in classes}
    for row in trace["objects"]:
        need(type(row) is dict,"trace_row_schema")
        cls=row.get("class_id")
        if cls not in classes:continue
        # A bounded export can contain generated/unrelated collections. First
        # compare the exact class and normalized owner to the independently
        # authenticated cohort. Never canonicalize a selected owner by guessing.
        v=row.get("source")
        need(type(v) is dict and set(v)=={"owner","path_id"} and type(v["owner"]) is str,"trace_source_schema")
        owner=PurePosixPath(v["owner"].replace("\\","/")).name
        if (cls,owner) not in selected_owners:
            try:trace_source(v)
            except ValueError:scope_counts["out_of_scope_noncanonical_identity"]+=1
            else:scope_counts["out_of_scope_valid_identity"]+=1
            continue
        key=(cls,*trace_source(v))
        if key not in requested:
            scope_counts["selected_owner_unrequested_path_id"]+=1;continue
        scope_counts["selected_source_identity"]+=1
        need(key not in seen,"duplicate_selected_trace_source")
        seen.add(key)
        try:targets[key]=trace_target(row.get("export"))
        except ValueError:bad.add(key)
    return targets,bad,scope_counts

def source_scope(rows,expected=(630,130,16,1)):
    need(type(rows) is list and len(rows)==expected[0] and 0<len(rows)<=20000,"source_slot_population")
    normalized=[];renderers=set();filters=set();meshes=set();materials=set();shaders=set();pairs=set();mat_shader={}
    for row in rows:
        need(type(row) is dict and set(row)==set(FIELDS),"source_row_schema")
        r,f,x,m,s=(source_identity(row[k]) for k in FIELDS)
        need(r not in renderers and f not in filters and r[0]==f[0],"source_renderer_filter_identity")
        need(mat_shader.setdefault(m,s)==s,"source_material_shader_identity")
        renderers.add(r);filters.add(f);meshes.add(x);materials.add(m);shaders.add(s);pairs.add((x,m))
        normalized.append(tuple((cls,*k) for cls,k in zip(CLASSES,(r,f,x,m,s))))
    need((len(rows),len(meshes),len(materials),len(shaders))==expected and len(pairs)==len(meshes),"source_scope_population")
    return normalized

def yaml_integer(raw):
    # actual_docs uses UniqueLoader(yaml.BaseLoader): every scalar is a string.
    # Match its canonical signed decimal grammar, not an arbitrary coercion.
    need(type(raw) is str and re.fullmatch(r"-?(0|[1-9][0-9]{0,18})",raw) is not None,"actual_pointer_integer")
    v=int(raw)
    need(-(1<<63)<=v<(1<<63) and str(v)==raw,"actual_pointer_integer")
    return v

def doc_pointer(p,owner):
    # Match actual native YAML PPtr schema. Never repair a null/malformed link.
    need(type(p) is dict and set(p) in ({"fileID"},{"fileID","guid","type"}),"actual_pointer_schema")
    fid=yaml_integer(p["fileID"]);g=p.get("guid",ZERO);t=yaml_integer(p.get("type","0"))
    need(fid!=0 and type(g) is str and GUID.fullmatch(g.lower()) is not None,"actual_pointer_identity")
    if g.lower()==ZERO:
        need(t==0,"actual_local_pointer_type");return owner,fid
    need(t in (2,3),"actual_external_pointer_type")
    return g.lower(),fid

def edge_state(keys,docs):
    rk,fk,xk,mk,sk=keys
    for key,cls in zip((rk,fk,xk,mk),(23,33,43,21)):
        if key not in docs:return "missing_native_document"
        if docs[key][0]!=cls:return "native_document_class_drift"
    try:
        r,f,m=docs[rk][1],docs[fk][1],docs[mk][1]
        slots=r["m_Materials"]
        if type(slots) is not list or len(slots)!=1:return "renderer_slot_population_drift"
        if doc_pointer(slots[0],rk[0])!=mk:return "renderer_material_pointer_drift"
        if doc_pointer(r["m_GameObject"],rk[0])!=doc_pointer(f["m_GameObject"],fk[0]):return "renderer_filter_owner_drift"
        if doc_pointer(f["m_Mesh"],fk[0])!=xk:return "filter_mesh_pointer_drift"
        if doc_pointer(m["m_Shader"],mk[0])!=sk:return "material_shader_pointer_drift"
    except (KeyError,TypeError,ValueError,IndexError):return "native_pointer_unproved"
    return "exact_native_graph"

def audit(rows,material_trace,renderer_trace,load_docs,*,expected=(630,130,16,1)):
    normalized=source_scope(rows,expected);requested=set(k for row in normalized for k in row)
    instance=material_trace.get("export_instance")
    need(type(instance) is str and GUID.fullmatch(instance) is not None and instance!=ZERO and renderer_trace.get("export_instance")==instance,"same_export_instance")
    m,mb,mc=trace_index(material_trace,{21,48},requested);r,rb,rc=trace_index(renderer_trace,{23,33,43},requested)
    targets={**m,**r};bad=mb|rb;by_target=defaultdict(set)
    for key,target in targets.items():by_target[target].add(key)
    aliases={key for keys in by_target.values() if len(keys)>1 for key in keys}
    wanted=defaultdict(set)
    for key,target in targets.items():
        if key[0]!=48 and key not in aliases:wanted[target[0]].add(target[1])
    docs=load_docs(wanted)
    need(type(docs) is dict,"actual_document_population")
    counts=Counter();exact_pairs=set();exact_meshes=set();exact_materials=set()
    for row in normalized:
        if any(k in aliases for k in row):state="source_trace_target_alias"
        elif any(k in bad for k in row):state="unproved_trace_pointer"
        elif any(k not in targets for k in row):state="missing_selected_trace"
        else:state=edge_state(tuple(targets[k] for k in row),docs)
        counts[state]+=1
        if state=="exact_native_graph":
            exact_pairs.add((row[2],row[3]));exact_meshes.add(row[2]);exact_materials.add(row[3])
    need(sum(counts.values())==expected[0],"slot_partition")
    return dict(status="OBSERVED_FLAGGED_SAME_EXPORT_GRAPH_GATE",source_renderer_slots=expected[0],source_meshes=expected[1],source_materials=expected[2],source_shaders=expected[3],same_export_instance_verified=True,trace_source_keys=len(requested),trace_source_keys_mapped=len(targets),trace_source_keys_aliased=len(aliases),trace_scope_counts=dict(mc+rc),slot_states=dict(counts),exact_mesh_material_pairs=len(exact_pairs),exact_meshes=len(exact_meshes),exact_materials=len(exact_materials),all_native_graphs_exact=counts["exact_native_graph"]==expected[0],actual_shader_asset_payload_verified=False,original_mesh_bytes_verified=False,original_texture_material_values_verified=False,original_scene_hierarchy_verified=False,actual_engine_route_verified=False,original_identifiers_exported=False,production=False,device=False,XAPK=False)

def audit_project(rows,material_trace,renderer_trace,project):
    """Use the existing typed native YAML reader; inputs remain private."""
    from tools.gt_top_original_renderer.probe import actual_docs
    return audit(rows,material_trace,renderer_trace,lambda wanted:actual_docs(project,wanted))

class Controls(unittest.TestCase):
    def fixture(self):
        rows=[dict(renderer=("a",1),filter=("a",2),mesh=("b",3),material=("b",4),shader=("b",5)),dict(renderer=("a",6),filter=("a",7),mesh=("b",8),material=("b",4),shader=("b",5))]
        g="1"*32;other="2"*32;inst="3"*32
        def trace(cls,key,doc):
            return dict(class_id=cls,source=dict(owner=key[0],path_id=key[1]),export=dict(file_id=doc[1],guid=doc[0],type=2))
        rt=dict(schema_version=1,export_instance=inst,objects=[trace(23,("a",1),(g,11)),trace(33,("a",2),(g,12)),trace(43,("b",3),(other,13)),trace(23,("a",6),(g,16)),trace(33,("a",7),(g,17)),trace(43,("b",8),(other,18))])
        mt=dict(schema_version=1,export_instance=inst,objects=[trace(21,("b",4),(other,14)),trace(48,("b",5),(other,15))])
        def ptr(x):return dict(fileID=str(x),guid=other,type="2")
        docs={(g,11):(23,dict(m_Materials=[ptr(14)],m_GameObject=dict(fileID="101"))),(g,12):(33,dict(m_GameObject=dict(fileID="101"),m_Mesh=ptr(13))),(other,13):(43,None),(other,14):(21,dict(m_Shader=ptr(15))),(g,16):(23,dict(m_Materials=[ptr(14)],m_GameObject=dict(fileID="102"))),(g,17):(33,dict(m_GameObject=dict(fileID="102"),m_Mesh=ptr(18))),(other,18):(43,None)}
        return rows,mt,rt,docs
    def result(self,rows,mt,rt,docs):return audit(rows,mt,rt,lambda w:docs,expected=(2,2,1,1))
    def test_yaml_scalar_contract(self):
        self.assertEqual(doc_pointer({"fileID":"-9223372036854775808"},"1"*32),("1"*32,-(1<<63)))
        self.assertEqual(doc_pointer({"fileID":"42","guid":"2"*32,"type":"3"},"1"*32),("2"*32,42))
        for value in (42,True,"+42","042","-0"," 42","42.0","9223372036854775808","0"):
            with self.subTest(value=value),self.assertRaises(ValueError):doc_pointer({"fileID":value},"1"*32)
        for value in (2,"02","1","0"):
            with self.subTest(value=value),self.assertRaises(ValueError):doc_pointer({"fileID":"42","guid":"2"*32,"type":value},"1"*32)
    def test_exact(self):
        q=self.result(*self.fixture());self.assertTrue(q["all_native_graphs_exact"]);self.assertEqual(q["exact_mesh_material_pairs"],2)
    def test_out_of_scope_noncanonical_owner(self):
        rows,mt,rt,docs=self.fixture();rt["objects"].append(dict(class_id=43,source=dict(owner="Generated Collection!",path_id=1),export=dict(file_id=99,guid="9"*32,type=2)))
        q=self.result(rows,mt,rt,docs);self.assertTrue(q["all_native_graphs_exact"]);self.assertEqual(q["trace_scope_counts"]["out_of_scope_noncanonical_identity"],1)
    def test_selected_owner_invalid_path_id_rejected(self):
        rows,mt,rt,docs=self.fixture();rt["objects"].append(dict(class_id=43,source=dict(owner="b",path_id=0),export=dict(file_id=99,guid="9"*32,type=2)))
        with self.assertRaisesRegex(ValueError,"source_identity"):self.result(rows,mt,rt,docs)
    def test_wrong_owner_cannot_replace_selected(self):
        rows,mt,rt,docs=self.fixture();rt["objects"][-1]["source"]["owner"]="Generated Collection!"
        q=self.result(rows,mt,rt,docs);self.assertFalse(q["all_native_graphs_exact"]);self.assertEqual(q["slot_states"]["missing_selected_trace"],1)
    def test_cross_instance(self):
        rows,mt,rt,docs=self.fixture();rt["export_instance"]="4"*32
        with self.assertRaises(ValueError):self.result(rows,mt,rt,docs)
    def test_mesh_drift(self):
        rows,mt,rt,docs=self.fixture();docs[("1"*32,12)][1]["m_Mesh"]["fileID"]="18"
        self.assertEqual(self.result(rows,mt,rt,docs)["slot_states"],{"filter_mesh_pointer_drift":1,"exact_native_graph":1})
    def test_alias(self):
        rows,mt,rt,docs=self.fixture();rt["objects"][-1]["export"]["file_id"]=13
        q=self.result(rows,mt,rt,docs);self.assertEqual(q["slot_states"],{"source_trace_target_alias":2});self.assertFalse(q["all_native_graphs_exact"])
    def test_missing_trace(self):
        rows,mt,rt,docs=self.fixture();rt["objects"].pop()
        self.assertEqual(self.result(rows,mt,rt,docs)["slot_states"],{"exact_native_graph":1,"missing_selected_trace":1})
    def test_wrong_class(self):
        rows,mt,rt,docs=self.fixture();docs[("2"*32,13)]=(21,None)
        self.assertEqual(self.result(rows,mt,rt,docs)["slot_states"],{"native_document_class_drift":1,"exact_native_graph":1})
    def test_shared_material_wrong_shader(self):
        rows,mt,rt,docs=self.fixture();docs[("2"*32,14)][1]["m_Shader"]["fileID"]="99"
        self.assertEqual(self.result(rows,mt,rt,docs)["slot_states"],{"material_shader_pointer_drift":2})
    def test_duplicate_selected_trace(self):
        rows,mt,rt,docs=self.fixture();rt["objects"].append(rt["objects"][0])
        with self.assertRaises(ValueError):self.result(rows,mt,rt,docs)
    def test_null_and_reciprocity(self):
        rows,mt,rt,docs=self.fixture();docs[("1"*32,12)][1]["m_GameObject"]["fileID"]="999";docs[("1"*32,17)][1]["m_Mesh"]={"fileID":"0"}
        self.assertEqual(self.result(rows,mt,rt,docs)["slot_states"],{"renderer_filter_owner_drift":1,"native_pointer_unproved":1})
if __name__=="__main__":unittest.main()

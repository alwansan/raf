"""Exact numeric setter operands and two-reader serialized field candidates.

A bounded stack proof identifies only direct this-rooted fields and literal
arguments. Recover each metadata-defined prefix independently; no guessed
field offsets or original code execution. Fields and numeric values remain
private. A field with direct writes is a serialized candidate, not a runtime
value. Method results and nontrivial expression operands stay unresolved.
"""
import argparse,base64,contextlib,json,math,re,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_skybox_numeric_setters as numeric
from tools.white_mesh_batch import wm01_skybox_script_pointer_prefix as prefix
from tools.white_mesh_batch import wm01_skybox_script_binary_walk as walk
from tools.white_mesh_batch import wm01_skybox_global_texture_runtime as runtime
need=numeric.need
DETAILS={"direct_this_field","other_field_receiver","literal_f32","literal_i32","method_result","other","unresolved"}
SCALARS={"System.Single":{"float"},"System.Int32":{"int","SInt32"}}
VECTORS={"UnityEngine.Color":("r","g","b","a"),"UnityEngine.Vector4":("x","y","z","w")}
SUPPORTED=set(SCALARS)|set(VECTORS)

def history():
    runtime.history();numeric.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47637100461.json").read_text());q=r["observation"]
    need(r["run_id"]==47637100461 and r["job_id"]==146042708518 and r["head_sha"]=="ecc8f962a55e6e1ad7a86b7b7ee753045d4937fc" and r["conclusion"]=="success")
    need(q["managed_files_rehashed"] is q["source_owners_rehashed"] is True and q["managed_files_authenticated"]==152 and q["managed_methods_scanned"]==185632 and q["unique_target_names"]==49)
    for name,count in (("fragment_saved_material",2),("fragment_unresolved_owner",28),("vertex_unresolved_owner",11)):
        c=q["numeric_groups"][name];need(c["unique_numeric_inputs"]==c["inputs_with_exact_setter"]==c["inputs_with_global_numeric_setter"]==c["inputs_with_same_texture_caller_type_setter"]==count)
    r2=json.loads(Path("clients/WHITE_MESH/actual-47636027166.json").read_text());v=r2["observation"]
    need(r2["run_id"]==47636027166 and r2["job_id"]==146039317162 and r2["head_sha"]=="b27d1ccf160940b120fb38f54c94179032e98509" and r2["conclusion"]=="success")
    need(v["candidate_native_uploads_exact"]==5 and v["candidate_native_slices_exact"]==24 and v["source_on_finite_nonblack_pixels"]==0 and v["source_on_dual_clear_finite_pixels"]==1536)
    need(v["source_off_rollback_exact"] is v["source_on_repeat_exact"] is v["global_restore_exact"] is True and v["source_binding_nonblack_causal_contrast_verified"] is False)
    return q

def optional_b64(s):
    return numeric.b64(s) if s else ""
def parse_details(raw,targets):
    core=[];details=[]
    for line in raw.splitlines():
        p=line.split("\t")
        if len(p)==2:core.append(line);continue
        need(len(p)==13 and p[1]=="setter")
        core.append("\t".join(p[:7]))
        kind=p[7];need(kind in DETAILS)
        vt,n,t=(optional_b64(x) for x in p[8:11])
        literal,writes=p[11:13]
        if kind=="direct_this_field":
            need(n and t and re.fullmatch("[0-9]{1,9}",writes) and not literal)
        elif kind in ("literal_f32","literal_i32"):
            need(not n and not t and not writes and re.fullmatch("[0-9a-f]{8}",literal))
        elif kind=="method_result":
            need(n and t and not literal and not writes)
        else:need(not n and not t and not literal and not writes)
        details.append(dict(prop=numeric.b64(p[0]),setter_kind=p[2],producer=p[4],caller=numeric.b64(p[5]),method=numeric.b64(p[6]),kind=kind,value_type=vt,operand_name=n,operand_type=t,literal=literal,writes=int(writes) if writes else None))
    events=numeric.parse("\n".join(core),targets)
    need(len(details)==sum(x[1]=="setter" for x in events))
    return events,details

def key_for_type(identity):
    a,n,c=identity
    return a,((n+".") if n else "")+c
def caller_key(caller):
    a,sep,c=caller.partition("|");need(sep and a and c);return a.split(",",1)[0],c
def value_signature(v,typ):
    if typ=="System.Single":
        if type(v) not in (float,int) or not math.isfinite(v):return None
        return struct.pack("<f",v)
    if typ=="System.Int32":
        if type(v) is not int or not -(2**31)<=v<2**31:return None
        return struct.pack("<i",v)
    if typ in VECTORS:
        names=VECTORS[typ]
        if not isinstance(v,dict) or set(v)!=set(names):return None
        vals=[v[k] for k in names]
        if not all(type(x) in (float,int) and math.isfinite(x) for x in vals):return None
        return struct.pack("<4f",*vals)
    return None

def schema_exact(node,typ):
    if typ in SCALARS:return node.m_Type in SCALARS[typ] and not node.m_Children
    if typ in VECTORS:
        expected_type={"UnityEngine.Color":{"ColorRGBA","Color"},"UnityEngine.Vector4":{"Vector4f","Vector4"}}[typ]
        return node.m_Type in expected_type and tuple(c.m_Name for c in node.m_Children)==VECTORS[typ] and all(c.m_Type=="float" and not c.m_Children for c in node.m_Children)
    return False

def compare_field(raw,endian,node,texture_fields,head,name,typ,assetsfile=None):
    from UnityPy.helpers import TypeTreeHelper as T
    from UnityPy.streams import EndianBinaryReader,EndianBinaryWriter
    by={x.m_Name:x for x in node.m_Children}
    if name not in by:return "field_not_in_generated_schema",None
    if not schema_exact(by[name],typ):return "field_schema_type_unproved",None
    try:p=prefix.prefix_node(node,set(texture_fields)|{name})
    except Exception:return "prefix_extent_unproved",None
    reader=walk.Walker(raw,endian)
    try:d={x.m_Name:reader.read(x,1) for x in p.m_Children}
    except walk.Stop:return "bounded_prefix_stopped",None
    if not 0<reader.pos<len(raw):return "prefix_extent_unproved",None
    extent=raw[:reader.pos]
    try:
        other=T.read_typetree(p,EndianBinaryReader(extent,endian=endian),as_dict=True,byte_size=len(extent),check_read=True,assetsfile=assetsfile)
        a=EndianBinaryWriter(endian=endian);T.write_typetree(d,p,a,assetsfile)
        b=EndianBinaryWriter(endian=endian);T.write_typetree(other,p,b,assetsfile)
    except Exception:return "strict_prefix_read_write_failed",None
    if a.bytes!=extent or b.bytes!=extent:return "prefix_roundtrip_unproved",None
    if not all(k in d and d[k]==head[k]==other.get(k) for k in head):return "header_unproved",None
    if not all(prefix.operand.ownership.ptr(d.get(k)) and d[k]==other.get(k) for k in texture_fields):return "texture_pointer_prefix_unproved",None
    x,y=value_signature(d.get(name),typ),value_signature(other.get(name),typ)
    if x is None or x!=y:return "numeric_value_unproved",None
    return "two_reader_prefix_exact",x

def field_key(d):return (d["operand_name"],d["operand_type"])
def details_summary(groups,details,instances):
    out={}
    for key,names in sorted(groups.items()):
        c=Counter();c["unique_inputs"]=len(names)
        for n in names:
            ds=[d for d in details if d["prop"]==n]
            c["inputs_with_setters"]+=bool(ds)
            c["inputs_with_direct_this_field"]+=any(d["kind"]=="direct_this_field" for d in ds)
            c["inputs_with_literal"]+=any(d["kind"] in ("literal_f32","literal_i32") for d in ds)
            c["inputs_with_method_result"]+=any(d["kind"]=="method_result" for d in ds)
            c["inputs_with_multiple_setter_sites"]+=len(ds)>1
            admitted=[]
            for d in ds:
                k=d["kind"];c["setter_sites_"+k]+=1
                if k=="direct_this_field":
                    c["direct_field_sites_with_observed_stores"]+=d["writes"]>0
                    c["direct_field_sites_without_observed_stores"]+=d["writes"]==0
                    if d["value_type"]!=d["operand_type"] or d["value_type"] not in SUPPORTED:
                        c["direct_field_unsupported_setter_type"]+=1;continue
                    rows=instances.get(field_key(d),[]);need(len(rows)==2)
                    for s,_ in rows:c["field_instance_"+s]+=1
                    if all(s=="two_reader_prefix_exact" for s,_ in rows):
                        c["field_sites_both_instances_exact"]+=1
                        c["field_sites_equal_values"]+=rows[0][1]==rows[1][1]
                        c["field_sites_different_values"]+=rows[0][1]!=rows[1][1]
                        admitted.append((d,rows[0][1],rows[1][1]))
                elif k in ("literal_f32","literal_i32"):
                    want="System.Single" if k=="literal_f32" else "System.Int32"
                    c["literal_sites_exact_setter_type"]+=d["value_type"]==want
            c["inputs_with_two_reader_field_values"]+=bool(admitted)
            c["inputs_with_equal_two_reader_field_values"]+=any(x==y for _,x,y in admitted)
            c["inputs_with_only_one_exact_direct_setter_candidate"]+=len(ds)==1 and len(admitted)==1
        out[key]=dict(c)
    return out

def run(a,o):
    hist=history();details=[];groupbox={};old_parse=numeric.parse;old_summarize=numeric.summarize
    def parse_hook(raw,targets):
        numeric.parse=old_parse
        try:events,ds=parse_details(raw,targets)
        finally:numeric.parse=parse_hook
        details.extend(ds);return events
    def summary_hook(groups,events,images):
        groupbox.update(groups=groups,images=set(images));return old_summarize(groups,events,images)
    numeric.parse=parse_hook;numeric.summarize=summary_hook
    try:numeric.run(a,o)
    finally:numeric.parse=old_parse;numeric.summarize=old_summarize
    need(o["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_SETTERS" and o["numeric_groups"]==hist["numeric_groups"])
    images=groupbox["images"];tex=[d for d in details if d["prop"] in images and d["setter_kind"]=="global_texture"]
    need(len(tex)==5 and len({d["caller"] for d in tex})==1)
    target=caller_key(tex[0]["caller"])
    ds=[d for d in details if d["prop"] not in images]
    need(all(d["setter_kind"]=="global_numeric_or_other" and caller_key(d["caller"])==target for d in ds))
    fields={field_key(d) for d in ds if d["kind"]=="direct_this_field" and d["value_type"]==d["operand_type"] and d["value_type"] in SUPPORTED}
    need(len(fields)<=32)
    instances={k:[] for k in fields};old_decode=prefix.decode
    def decode(obj,head,identity,tex_fields,paths,generators):
        partial,q=old_decode(obj,head,identity,tex_fields,paths,generators)
        need(partial is not None and q["prefix"]["admission"]=="metadata_prefix_two_readers_roundtrip_exact" and key_for_type(identity)==target)
        a,n,c=identity;gen,_=generators[(obj.assets_file.unity_version,a)]
        node=prefix.prior.graft(obj._get_typetree_node(),gen.get_nodes_up(a,n+"."+c if n else c),tex_fields)
        for name,typ in sorted(fields):
            instances[(name,typ)].append(compare_field(obj.get_raw_data(),obj.reader.endian,node,tex_fields,head,name,typ,obj.assets_file))
        return partial,q
    p=SimpleNamespace(manifest=a.manifest,out=a.out,exe=a.texture_exe,run_id=a.run_id)
    prefix.decode=decode
    try:
        proof={};prefix.run(p,proof)
    finally:prefix.decode=old_decode
    need(proof["status"]=="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX" and all(len(x)==2 for x in instances.values()))
    previous=json.loads(Path("clients/WHITE_MESH/actual-47634315545.json").read_text())["observation"]
    need(proof["prefix_candidate_groups"]==previous["prefix_candidate_groups"] and proof["script_layout"]==previous["script_layout"])
    o["numeric_operand_groups"]=details_summary(groupbox["groups"],ds,instances)
    o["distinct_direct_field_candidates"]=len(fields)
    o["distinct_fields_with_both_prefix_values"]=sum(all(s=="two_reader_prefix_exact" for s,_ in rows) for rows in instances.values())
    o["distinct_fields_with_equal_prefix_values"]=sum(all(s=="two_reader_prefix_exact" for s,_ in rows) and rows[0][1]==rows[1][1] for rows in instances.values())
    o.update(status="OBSERVED_SKYBOX_NUMERIC_FIELD_CANDIDATES",phase="complete",actual_numeric_values_verified=False,original_managed_execution_verified=False,full_script_layout_verified=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe","texture-exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_NUMERIC_OPERANDS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_NUMERIC_FIELD_CANDIDATES" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_value_signatures(self):
        self.assertEqual(value_signature(1.25,"System.Single"),struct.pack("<f",1.25))
        self.assertIsNone(value_signature(float("nan"),"System.Single"))
        self.assertIsNone(value_signature({"x":0},"UnityEngine.Vector4"))
    def test_exact_prefix_field(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def f(l,t,n,ch=None,flag=0):return N(l,t,n,-1,1,ch or [],m_MetaFlag=flag)
        ptr=f(1,"PPtr<Texture2D>","tex",[f(2,"int","m_FileID"),f(2,"SInt64","m_PathID")])
        node=f(0,"MonoBehaviour","Base",[f(1,"bool","enabled",flag=0x4000),ptr,f(1,"float","number"),f(1,"int","suffix")])
        raw=struct.pack("<B3xiqfi",1,2,42,1.25,99)
        self.assertEqual(compare_field(raw,"<",node,{"tex"},{"enabled":True},"number","System.Single"),("two_reader_prefix_exact",struct.pack("<f",1.25)))
        self.assertEqual(compare_field(raw,"<",node,{"tex"},{"enabled":False},"number","System.Single")[0],"header_unproved")
        self.assertEqual(compare_field(raw,"<",node,{"tex"},{"enabled":True},"number","System.Int32")[0],"field_schema_type_unproved")
if __name__=="__main__":raise SystemExit(main())

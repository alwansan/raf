"""Original source Shader48 property contract for the exact 28 array consumers.
Read-only same-export diagnostic; no shader rewrite, fake shader or Unity claim.
"""
import argparse,contextlib,json,re,unittest,yaml
from collections import Counter,defaultdict
from pathlib import Path
from scripts.b45_blur_properties import TEXTURE_DIMENSIONS
from scripts.restore_builtin_shaders import exported_shader_identity
from tools.gt_full_b46_native_arrays import stage,consumers,path_consumers,transfer_plan as plan
old=stage.old
reg=old.reg
need=plan.need
full=stage.full

def property_kind(parsed,name):
    props=parsed.get("m_PropInfo",{}).get("m_Props")
    need(type(props) is list and len(props)<=4096,"shader_property_table")
    names={}
    for p in props:
        need(type(p) is dict and type(p.get("m_Name")) is str and p["m_Name"] not in names,"shader_property_identity")
        names[p["m_Name"]]=p
    if name not in names:return "absent_property"
    p=names[name];typ=p.get("m_Type")
    need(type(typ) is int,"shader_property_type")
    if typ!=4:return "nontexture_property"
    t=p.get("m_DefTexture")
    need(type(t) is dict and type(t.get("m_TexDim")) is int,"shader_texture_dimension")
    dim=t["m_TexDim"]
    if dim==5:
        need(TEXTURE_DIMENSIONS.get(dim)=="2DArray","shader_dimension_mapping")
        return "exact_2darray_property"
    if dim in TEXTURE_DIMENSIONS:return "other_texture_dimension"
    return "unknown_texture_dimension"

def shader_trace(w):
    result=defaultdict(list)
    for r in w["objects"]:
        if r["class_id"]==48 and r["exportable"]:
            result[old.row_source(r)].append(old.row_pointer(r))
    return result

def actual(a,out):
    h=old.load(Path("clients/GT/sessions/20261129-top-material-engine-context/full-array-private-transfer-actual-47343291126.json"))
    need(h["actual_run"]==47343291126 and h["conclusion"]=="success" and h["transfer"]["original_export_rollback_exact"] is True
         and h["transfer"]["exact_native_material_slots"]==28,"prior_transfer")
    state=stage.retained(a)
    w,b=old.load(a.w1),old.load(a.b02)
    bp,bg,mats=old.trace_indexes(w,b)
    meta,refs,bad,_,_=stage.complete.scan(a.project)
    need(not bad,"strict_census")
    targets=stage.selected_scope(a,w,refs);guids=[p[1] for p in targets]
    owners,slots=consumers.expected_consumers(a.project,guids)
    rows,_=plan.selected_slots(refs,guids)
    need(len(rows)==28,"slot_population")
    out["phase"]="literal_path_census"
    out["path_census"]=path_consumers.scan(a.project,(state["assets"],state["dirs"]),owners)
    out["phase"]="source_shader_contract"
    src=old.probe.Source(a);shaders=shader_trace(w);cache={};shader_cache={};source_keys=set()
    results=Counter();exported=Counter();trace_exact=0;source_slot_exact=0
    for rel,di,si,fid,g,kind in rows:
        ptr=(fid,g,kind)
        if rel not in cache:
            path=a.project/rel
            text=reg.read(path);docs,_=reg.material_docs(text)
            cache[rel]=(old.material_slots(a.project,rel),docs)
        matdocs,docs=cache[rel];doc=matdocs[di];name=doc[2][si][0]
        label,tex=old.category(ptr,bp,bg)
        need(tex is not None and tex["class_id"]==187 and old.prove_slot(src,mats,doc,si,tex,ptr),"source_array_slot")
        source_slot_exact+=1
        candidates=mats.get(doc[:2],[])
        need(len(candidates)==1,"source_material")
        mo,mid=old.row_source(candidates[0])
        mat=src.obj((mo,mid),"Material").read_typetree()
        key=src.resolve(mo,mat["m_Shader"])
        if key is None:
            results["unresolved_original_shader"]+=1;exported["unresolved_original_shader"]+=1;continue
        key=tuple(key)
        try:
            if key not in shader_cache:shader_cache[key]=src.obj(key,"Shader").read_typetree()["m_ParsedForm"]
            parsed=shader_cache[key];source_keys.add(key)
            result=property_kind(parsed,name)
        except Exception:
            results["source_shader_schema_unverified"]+=1;exported["source_shader_schema_unverified"]+=1;continue
        results[result]+=1
        try:
            material=yaml.load(docs[di],Loader=old.UniqueLoader)["Material"]
            ep=old.b05._export_pointer(material["m_Shader"])
            if shaders.get(key)!=[ep]:
                exported["source_export_shader_trace_mismatch"]+=1;continue
            trace_exact+=1
            entry=meta.get(ep[1])
            if entry is None or entry[2] or entry[0].suffix.lower()!=".shader":
                exported["exported_shader_target_unavailable"]+=1;continue
            text=reg.read(entry[0])
            if exported_shader_identity(text)!=parsed.get("m_Name"):
                exported["exported_shader_name_mismatch"]+=1;continue
            exported["dummy_shader" if "//DummyShaderTextExporter" in text else "non_dummy_shader_text"]+=1
        except Exception:exported["exported_shader_unverified"]+=1
    need(sum(results.values())==sum(exported.values())==source_slot_exact==28,"shader_slot_partition")
    need(stage.retained(a)==state,"source_export_drift")
    out.update(status="OBSERVED_ORIGINAL_ARRAY_SHADER_CONSUMERS",phase="complete",source_array_slots_exact=source_slot_exact,
        distinct_original_shader_objects_read=len(source_keys),source_property_categories=dict(results),
        exported_shader_categories=dict(exported),exact_source_export_shader_pointer_slots=trace_exact,
        original_source_unchanged=True,full_export_unchanged=True)

class Controls(unittest.TestCase):
    def parsed(self,typ=4,dim=5,name="_Array"):
        return {"m_PropInfo":{"m_Props":[{"m_Name":name,"m_Type":typ,"m_DefTexture":{"m_TexDim":dim}}]}}
    def test_array(self):self.assertEqual(property_kind(self.parsed(),"_Array"),"exact_2darray_property")
    def test_absent(self):self.assertEqual(property_kind(self.parsed(),"_Other"),"absent_property")
    def test_scalar(self):self.assertEqual(property_kind(self.parsed(2),"_Array"),"nontexture_property")
    def test_2d_not_array(self):self.assertEqual(property_kind(self.parsed(dim=2),"_Array"),"other_texture_dimension")
    def test_unknown(self):self.assertEqual(property_kind(self.parsed(dim=99),"_Array"),"unknown_texture_dimension")
    def test_duplicate(self):
        p=self.parsed();p["m_PropInfo"]["m_Props"]*=2
        with self.assertRaisesRegex(ValueError,"shader_property_identity"):property_kind(p,"_Array")
    def test_bool_enum_rejected(self):
        with self.assertRaisesRegex(ValueError,"shader_texture_dimension"):property_kind(self.parsed(dim=True),"_Array")
    def test_malformed_schema(self):
        with self.assertRaisesRegex(ValueError,"shader_property_table"):property_kind({},"_Array")

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","project","w1","b02","handoff","scope","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_SHADER_CONSUMERS",phase="start",production=False,device=False,XAPK=False,
        material_runtime_binding_verified=False,gpu_pixel_parity_verified=False,original_identifiers_exported=False,
        original_payload_exported=False)
    try:
        with (a.out.parent/"gt-array-shader-consumers-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            actual(a,out)
    except Exception:out["rejection"]="private_failure"
    stage.write(a.out,(json.dumps(out,sort_keys=True,indent=2)+"\n").encode())
    print("GT_ARRAY_SOURCE_SHADER_CONSUMERS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="OBSERVED_ORIGINAL_ARRAY_SHADER_CONSUMERS" else 2

if __name__=="__main__":raise SystemExit(main())

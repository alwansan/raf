"""Private selected ordinal12 reflection comparison, not runtime binding proof."""
import argparse,contextlib,io,json,re,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records,route_indices
from tools.gt_volumetric_unity.hybrid_preupgraded_bundle import observe as observe_hybrid
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_verify_921_shader_bundle import spirv_execution_models

FAMILIES=("separate_images","separate_samplers","textures","images","ssbos")
LAYOUT=("type","offset","array","array_stride","matrix_stride","row_major")
GENERATED=re.compile(r"(?:gt_(?:vs|fs)_)?raft921_cb[0-9]+_pad[0-9]+")
def reflect(path,model):
    data=read(path,16*1024**2)
    need(spirv_execution_models(data)=={model},"execution_model")
    p=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(path)],capture_output=True,timeout=30)
    need(p.returncode==0,"validation")
    q=subprocess.run(["spirv-cross",str(path),"--reflect"],capture_output=True,timeout=30)
    need(q.returncode==0 and 0<len(q.stdout)<=1024*1024,"reflection")
    return json.loads(q.stdout)

def members(q,reference=False):
    types=q.get("types",{});out={};generated=0
    for b in q.get("ubos",[]):
        need(type(b.get("name")) is str,"block_name")
        rows=types[b["type"]]["members"]
        need(len(rows)<=4096,"members_bound")
        for m in rows:
            name=m["name"]
            need(type(name) is str and 0<len(name)<=1024 and type(m.get("offset")) is int,"member")
            if reference and (GENERATED.fullmatch(name) or b["name"]=="SPIRV_Cross_VertexInfo"):
                generated+=1;continue
            layout={k:m.get(k,False if k=="row_major" else None) for k in LAYOUT}
            layout["block"]=b["name"];layout["descriptor"]=[b.get("set"),b.get("binding")]
            out.setdefault(name,[]).append(layout)
    return out,generated

def member_join(ref,actual):
    a,generated=members(ref,True);b,_=members(actual)
    need(all(len(v)==1 for v in a.values()),"ambiguous_reference_member")
    q=dict(expected=len(a),exact_name=0,missing=0,ambiguous=0,offset_equal=0,type_equal=0,
           stride_and_shape_equal=0,block_name_equal=0,descriptor_equal=0,all_fields_equal=0,
           actual_unmatched_names=len(set(b)-set(a)),reference_generated_members_excluded=generated)
    for n,(x,) in a.items():
        values=b.get(n,[])
        if not values:q["missing"]+=1;continue
        if len(values)!=1:q["ambiguous"]+=1;continue
        y=values[0];q["exact_name"]+=1
        q["offset_equal"]+=int(x["offset"]==y["offset"])
        q["type_equal"]+=int(x["type"]==y["type"])
        q["stride_and_shape_equal"]+=int(all(x[k]==y[k] for k in LAYOUT[2:]))
        q["block_name_equal"]+=int(x["block"]==y["block"])
        q["descriptor_equal"]+=int(x["descriptor"]==y["descriptor"])
        q["all_fields_equal"]+=int(all(x[k]==y[k] for k in LAYOUT))
    return q

def resources(q,family):
    out={}
    for r in q.get(family,[]):
        n=r.get("name");need(type(n) is str and 0<len(n)<=1024,"resource_name")
        out.setdefault(n,[]).append((r.get("set"),r.get("binding"),r.get("type"),r.get("array")))
    return out

def resource_join(ref,actual):
    rows=[]
    for f in FAMILIES:
        a,b=resources(ref,f),resources(actual,f)
        need(all(len(v)==1 for v in a.values()),"ambiguous_reference_resource")
        common=set(a)&set(b);single={n for n in common if len(b[n])==1}
        rows.append(dict(family=f,expected=len(a),actual=sum(map(len,b.values())),exact_name=len(single),
                         missing=len(set(a)-set(b)),ambiguous=len(common-single),actual_unmatched_names=len(set(b)-set(a)),
                         descriptor_equal=sum(a[n][0][:2]==b[n][0][:2] for n in single),
                         type_and_array_equal=sum(a[n][0][2:]==b[n][0][2:] for n in single)))
    return rows

def interface(q,key):
    out={}
    for r in q.get(key,[]):
        if "location" not in r:continue
        n=r["location"];need(type(n) is int and n not in out and type(r.get("type")) is str,"interface")
        out[n]=r["type"]
    return out

def interface_join(a,b,key):
    x,y=interface(a,key),interface(b,key)
    return dict(expected=len(x),actual=len(y),location_type_equal=sum(y.get(k)==v for k,v in x.items()),exact=x==y)

def paired(v,f):
    a,b=interface(v,"outputs"),interface(f,"inputs")
    return dict(fragment_inputs=len(b),matching_vertex_outputs=sum(a.get(k)==t for k,t in b.items()),matched=all(a.get(k)==t for k,t in b.items()))

def selected(bundle,decoder):
    import UnityPy
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
        matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
        need(len(matches)==1 and list(matches[0]["platforms"])==[18],"shader")
        t=matches[0];subs=t["m_ParsedForm"]["m_SubShaders"]
        need(len(subs)==1 and len(subs[0]["m_Passes"])==13,"passes")
        tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform")
        entries=records(tables[0][1]);p=subs[0]["m_Passes"][12]
        v=route_indices(p["progVertex"],entries);f=route_indices(p["progFragment"],entries) or v
        result=[];cache={}
        for model,rows in ((0,v),(4,f)):
            need(len(rows)==3 and all(empty for _,empty in rows),"route_scope")
            unique={}
            for index,_ in rows:
                if index not in cache:cache[index]=module_records(entries[index][1],decoder)
                matches=[m for models,m in cache[index] if model in models]
                need(len(matches)==1,"stage_module")
                unique[matches[0]]=None
            need(len(unique)==1,"unique_stage")
            result.append(next(iter(unique)))
    return result

def observe(a):
    q=observe_hybrid(a)
    need(q["candidate_accepted"] and q["stable_all_stages"] and q["selected_original_derived_bytes_unchanged"],"hybrid")
    rec=json.loads(read(a.private/"reference-digests-private.json",4096))
    need(set(rec)=={"run","digests"} and rec["run"]==a.run and set(rec["digests"])=={"1","0"},"reference_manifest")
    bundle=a.private/"bundle/gtprobe";raw=selected(bundle,a.decoder)
    rows=[];references=[];actuals=[]
    with tempfile.TemporaryDirectory(prefix="selected-reflection-",dir=a.private) as d:
        for stage,model,data,expected_members,expected_resources in zip((1,0),(0,4),raw,(2,1),(0,4),strict=True):
            p=a.private/("reference-"+str(stage)+".spv")
            need(sha(p,16*1024**2)==rec["digests"][str(stage)],"reference_digest")
            target=Path(d)/(str(stage)+".spv");target.write_bytes(data)
            ref,actual=reflect(p,model),reflect(target,model)
            m=member_join(ref,actual);r=resource_join(ref,actual)
            need(m["expected"]==expected_members and sum(x["expected"] for x in r)==expected_resources,"reference_population")
            rows.append(dict(stage=stage,source_named_members=m,resources=r,inputs=interface_join(ref,actual,"inputs"),
                             outputs=interface_join(ref,actual,"outputs"),selected_routes=3))
            references.append(ref);actuals.append(actual)
    return dict(status="OBSERVED_COMPILED_REFLECTION_JOIN",run=a.run,hybrid_candidate_accepted=True,
                reference_digests_preserved=True,selected_ordinal=12,selected_modules_validated=2,
                stage_rows=rows,reference_pair=paired(*references),actual_pair=paired(*actuals),
                runtime_parameter_semantics_verified=False,original_numeric_visual_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self):
        return dict(types={"_1":{"members":[dict(name="Original",type="mat4",offset=0,matrix_stride=16),
                    dict(name="raft921_cb0_pad16",type="float",offset=64)]}},
                    ubos=[dict(name="Block",type="_1",set=0,binding=2)],
                    separate_images=[dict(name="Image",type="texture2D",set=0,binding=3)],
                    separate_samplers=[dict(name="samplerImage",type="sampler",set=0,binding=4)],
                    inputs=[dict(location=0,type="vec2")],outputs=[dict(location=0,type="vec2")])
    def test_member(self):
        q=member_join(self.fixture(),self.fixture())
        self.assertEqual((q["expected"],q["all_fields_equal"],q["reference_generated_members_excluded"]),(1,1,1))
    def test_offset(self):
        a=self.fixture();a["types"]["_1"]["members"][0]["offset"]=4
        self.assertEqual(member_join(self.fixture(),a)["offset_equal"],0)
    def test_matrix_stride(self):
        a=self.fixture();a["types"]["_1"]["members"][0]["matrix_stride"]=32
        self.assertEqual(member_join(self.fixture(),a)["stride_and_shape_equal"],0)
    def test_missing(self):
        a=self.fixture();a["ubos"]=[]
        self.assertEqual(member_join(self.fixture(),a)["missing"],1)
    def test_ambiguous(self):
        a=self.fixture();a["ubos"]*=2
        self.assertEqual(member_join(self.fixture(),a)["ambiguous"],1)
    def test_remap(self):
        a=self.fixture();a["ubos"][0]["binding"]=6
        q=member_join(self.fixture(),a)
        self.assertEqual((q["descriptor_equal"],q["all_fields_equal"]),(0,1))
    def test_resource(self):
        a=self.fixture();a["separate_images"][0]["name"]="Other"
        self.assertEqual(resource_join(self.fixture(),a)[0]["missing"],1)
    def test_resource_ambiguous(self):
        a=self.fixture();a["separate_samplers"]*=2
        self.assertEqual(resource_join(self.fixture(),a)[1]["ambiguous"],1)
    def test_interface(self):
        a=self.fixture();a["inputs"][0]["type"]="vec3"
        self.assertFalse(interface_join(self.fixture(),a,"inputs")["exact"])
        self.assertFalse(paired(self.fixture(),a)["matched"])
    def test_pair(self):self.assertTrue(paired(self.fixture(),self.fixture())["matched"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","project","decoder","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("hybrid",));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_COMPILED_REFLECTION_CONTROLS_PASS="+str(r.testsRun));return
    try:q=observe(a)
    except Exception as e:
        q=dict(status="INCONCLUSIVE_COMPILED_REFLECTION_JOIN",error_category=type(e).__name__,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_COMPILED_REFLECTION "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

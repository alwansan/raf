"""Original ordinal12 parameter layout and compiled CB declaration join.
No source identifiers, binding values, bytes or recovered ShaderLab emitted.
A diagnostic partition is not GPU/runtime equivalence or a native install.
"""
import argparse,contextlib,io,json,struct,unittest
from pathlib import Path
from scripts.gt_original_volumetric_extra_pass import (
    TARGET,select,routes,need,manifest,fingerprint,safe,SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,
    decoded_platforms,records,linked_program,stage_variants)
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.a12r_dx11_cb_declarations import declarations
from scripts.a12r_190657_blur_cb_reflection import crosscheck_unity_cb,compare_compiled_cb_spans,public_common_counts
from scripts.w1_depth_shaderlab import render_state

def inspect(p,entries,link=linked_program,decl=declarations):
    _,_,_,route=routes(p,entries,link)
    need(route["exact_paired_routes"]==1 and route["vertex_routes"]==route["fragment_routes"]==1
         and route["parameter_index_admitted"]==[1,1] and route["keyword_route_counts"]==[0,0],"route")
    rows=[]
    for field,stage in (("progVertex",1),("progFragment",0)):
        prog=p[field];bucket,i,meta=stage_variants(prog)[0]
        raw=entries[prog["m_ParameterBlobIndices"][bucket][i]][1]
        code,_=link(meta,entries,stage)
        layout={};q=parse_parameter_blob(raw,private_layout=layout)
        common=public_common_counts(prog)
        common_raw=prog.get("m_CommonParameters")
        required_arrays_present=(type(common_raw) is dict and all(type(common_raw.get(k)) is list for k in ("m_ConstantBuffers","m_ConstantBufferBindings")))
        row=dict(stage=stage,parameter_blob_fully_consumed=q["bytes_consumed"]==len(raw),
            parameter_groups=q["group_count"],parameter_cb_groups=q["constant_buffer_count"],
            parameter_numeric_members=q["numeric_parameter_count"],parameter_structs=q["struct_count"],
            parameter_resources=q["resource_parameter_count"],parameter_cb_used_bytes=q["constant_buffer_used_bytes"],
            common_array_counts=common,common_name_count=len(p.get("m_NameIndices",[])),
            common_required_arrays_present=required_arrays_present,
            compiled_declarations_admitted=False,compiled_cb_count=None,common_identity_admitted=False,
            compiled_slot_set_exact=None,compiled_spans_within=None,compiled_spans_exact=None,
            classification="overrides_require_mapping")
        compiled=None
        try:
            compiled=decl(code)
        except ValueError as e:
            if e.args==("dxbc_dcl_no_constant_buffers",):
                compiled={}
        if compiled is not None:
            row.update(compiled_declarations_admitted=True,compiled_cb_count=len(compiled))
        if not (q["numeric_parameter_count"] or q["struct_count"] or q["resource_parameter_count"]):
            row["classification"]="memberless_common_unresolved"
            groups={}
            for g in layout["groups"][1:]:
                need(g["name"] not in groups,"duplicate_parameter_group")
                groups[g["name"]]=g["used_size"]
            try:
                need(required_arrays_present,"missing_common_cb_arrays")
                crosscheck_unity_cb(p["m_NameIndices"],common_raw,groups)
            except (ValueError,KeyError,TypeError):
                pass
            else:
                row["common_identity_admitted"]=True
                row["classification"]="memberless_common_identity"
                if compiled is not None:
                    c=compare_compiled_cb_spans(p["m_NameIndices"],common_raw,groups,compiled)
                    row.update(compiled_slot_set_exact=c["compiled_slot_set_exact"],
                        compiled_spans_within=c["compiled_spans_within_unity_allocations"],
                        compiled_spans_exact=c["compiled_spans_exactly_equal_unity_allocations"])
        rows.append(row)
    try:
        state=render_state(p["m_State"],allow_selective_color_mask=True)
    except (ValueError,KeyError,TypeError,IndexError):
        state=None
    return dict(stage_rows=rows,original_state_serialization_admitted=state is not None,
        recovered_state_line_count=len(state.splitlines()) if state is not None else None,
        runtime_parameter_semantics_verified=False,original_candidate_equivalence_verified=False,
        original_numeric_visual_verified=False,private_names_or_payload_exported=False,
        production=False,device=False,XAPK=False,unity=False)

def observe(a):
    prior=json.loads(a.prior.read_text());o=prior["observed"]
    need(prior["run"]==48261992137 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] is True and prior["private_cleanup_pass"] is True,"prior")
    need(o["exact_paired_routes"]==1 and o["parameter_index_admitted"]==[1,1] and o["translation_counts"]==[[1]*5,[1]*5],"prior_route")
    import UnityPy
    manifest_rows=manifest(a.zip2);pins={};matches=[];n=0
    for owner,pin in SHADER_OWNERS.items():
        f=a.source/owner;safe(f);need(manifest_rows.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(f)==pin,"source_pin")
        pins[f]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(f))
            for obj in env.file.objects.values():
                if obj.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"population")
                t=obj.read_typetree(check_read=True)
                name=t.get("m_ParsedForm",{}).get("m_Name")
                need(type(name) is str and 0<len(name)<=1024 and not any(c in name for c in "\0\r\n"),"name")
                if name==TARGET:matches.append(t)
            del env
        need(fingerprint(f)==pin,"rehash")
    need(n==ORIGINAL_SHADER_OBJECTS and len(matches)==1,"population")
    t=matches[0];p=select(t)
    tables=[records(s) for platform,s in decoded_platforms(t) if platform==4]
    need(len(tables)==1,"table")
    result=inspect(p,tables[0])
    need(all(fingerprint(f)==pin for f,pin in pins.items()),"rehash")
    return dict(status="OBSERVED_ORIGINAL_VOLUMETRIC_EXTRA_PASS_PARAMETER_LAYOUT",
        prior_stage_route_admitted=True,original_shader_objects=n,original_owners_rehashed=len(pins),
        original_owner_bytes=sum(p[0] for p in pins.values()),source_rehashed=True,original_pass_ordinal=12,**result)

class Controls(unittest.TestCase):
    def fixture(self):
        raw=struct.pack("<iii",202012090,0,0)
        m={"m_BlobIndex":0}
        prog={"m_PlayerSubPrograms":[[m]],"m_ParameterBlobIndices":[[1]],"m_CommonParameters":{"m_ConstantBuffers":[],"m_ConstantBufferBindings":[]}}
        return {"m_Type":0,"m_NameIndices":[],"progVertex":prog,"progFragment":json.loads(json.dumps(prog))},[(0,b"code"),(0,raw)]
    def link(self,m,t,s):return bytes([s]),{}
    def test_empty(self):
        p,e=self.fixture();q=inspect(p,e,self.link,lambda _: {})
        self.assertEqual(len(q["stage_rows"]),2)
        self.assertTrue(all(x["parameter_blob_fully_consumed"] and x["common_identity_admitted"] and x["compiled_spans_exact"] for x in q["stage_rows"]))
    def test_bad_parameter_blob(self):
        p,e=self.fixture();e[1]=(0,e[1][1]+b"bad")
        with self.assertRaises(ValueError):inspect(p,e,self.link)
    def test_decl_failure(self):
        p,e=self.fixture()
        def fail(_):raise ValueError("invalid")
        q=inspect(p,e,self.link,fail)
        self.assertTrue(all(not x["compiled_declarations_admitted"] and x["compiled_spans_exact"] is None for x in q["stage_rows"]))
    def test_decl_empty(self):
        p,e=self.fixture()
        def fail(_):raise ValueError("dxbc_dcl_no_constant_buffers")
        q=inspect(p,e,self.link,fail)
        self.assertTrue(all(x["compiled_declarations_admitted"] and x["compiled_cb_count"]==0 for x in q["stage_rows"]))
    def test_slot_mismatch(self):
        p,e=self.fixture();q=inspect(p,e,self.link,lambda _:{0:16})
        self.assertTrue(all(x["common_identity_admitted"] and not x["compiled_slot_set_exact"] for x in q["stage_rows"]))
    def test_unmatched_common(self):
        p,e=self.fixture();p["progVertex"]["m_CommonParameters"]["m_ConstantBuffers"]=[{}]
        q=inspect(p,e,self.link,lambda _: {})
        self.assertFalse(q["stage_rows"][0]["common_identity_admitted"])
    def test_missing_common_array(self):
        p,e=self.fixture();del p["progVertex"]["m_CommonParameters"]["m_ConstantBufferBindings"]
        q=inspect(p,e,self.link,lambda _: {})
        self.assertFalse(q["stage_rows"][0]["common_required_arrays_present"])
        self.assertFalse(q["stage_rows"][0]["common_identity_admitted"])
        self.assertIsNone(q["stage_rows"][0]["compiled_spans_exact"])
        self.assertTrue(q["stage_rows"][1]["common_identity_admitted"])
    @staticmethod
    def text(name):
        b=name.encode("ascii")
        return struct.pack("<i",len(b))+b+b"\0"*((-len(b))%4)
    def named_fixture(self):
        p,e=self.fixture()
        group=lambda n,size:self.text(n)+struct.pack("<iii",size,0,0)
        raw=struct.pack("<ii",202012090,2)+group("",0)+group("AuthoredCB",64)+struct.pack("<i",0)
        e[1]=(0,raw);p["m_NameIndices"]=[["AuthoredCB",0]]
        for k in ("progVertex","progFragment"):
            p[k]["m_CommonParameters"]={"m_ConstantBuffers":[{"m_NameIndex":0,"m_Size":64}],
                "m_ConstantBufferBindings":[{"m_NameIndex":0,"m_Index":0}]}
        return p,e
    def test_named_exact_span(self):
        p,e=self.named_fixture();q=inspect(p,e,self.link,lambda _:{0:64})
        self.assertTrue(all(x["common_identity_admitted"] and x["compiled_spans_exact"] and x["parameter_cb_groups"]==1 for x in q["stage_rows"]))
    def test_named_contained_span(self):
        p,e=self.named_fixture();q=inspect(p,e,self.link,lambda _:{0:32})
        self.assertTrue(all(x["compiled_slot_set_exact"] and x["compiled_spans_within"] and not x["compiled_spans_exact"] for x in q["stage_rows"]))
    def test_named_outside_span(self):
        p,e=self.named_fixture();q=inspect(p,e,self.link,lambda _:{0:80})
        self.assertTrue(all(x["compiled_slot_set_exact"] and not x["compiled_spans_within"] and not x["compiled_spans_exact"] for x in q["stage_rows"]))
    def test_resource_override(self):
        p,e=self.fixture();e[1]=(0,struct.pack("<iii",202012090,0,1)+self.text("AuthoredCB")+struct.pack("<iii",1,0,0))
        q=inspect(p,e,self.link,lambda _:{})
        self.assertTrue(all(x["classification"]=="overrides_require_mapping" and x["parameter_resources"]==1 and not x["common_identity_admitted"] for x in q["stage_rows"]))
    def test_state_line_count(self):
        from unittest.mock import patch
        p,e=self.fixture();p["m_State"]={}
        with patch(__name__+".render_state",return_value="ZWrite Off\nCull Off") as render:
            q=inspect(p,e,self.link,lambda _:{})
            render.assert_called_once_with({},allow_selective_color_mask=True)
        self.assertTrue(q["original_state_serialization_admitted"])
        self.assertEqual(q["recovered_state_line_count"],2)
    def test_no_state_inference(self):
        p,e=self.fixture();q=inspect(p,e,self.link,lambda _: {})
        self.assertFalse(q["original_state_serialization_admitted"])
        self.assertIsNone(q["recovered_state_line_count"])
    def test_no_runtime_claim(self):
        p,e=self.fixture();q=inspect(p,e,self.link,lambda _: {})
        self.assertTrue(all(q[k] is False for k in ("runtime_parameter_semantics_verified","original_candidate_equivalence_verified","original_numeric_visual_verified","private_names_or_payload_exported","production","device","XAPK","unity")))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","prior","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_VOLUMETRIC_PARAMETER_LAYOUT_CONTROLS_PASS="+str(r.testsRun));return
    try:
        q=observe(a)
        with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_VOLUMETRIC_PARAMETER_LAYOUT "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_VOLUMETRIC_PARAMETER_LAYOUT_INCONCLUSIVE "+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()

"""Add bounded failure-reason telemetry to the pinned Android observer.

Do not broaden capture eligibility or infer an old shader identity. Preserve
the exact lifecycle-fixed implementation, native forwarding, and schema-1
strict complete gate. Only counts/booleans from incomplete pipeline records
may leave the private runner through the aggregate parser.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_android_layer_adapter as adapter

MAX_STAGES=32
FIELDS=("stage_count","stage_list_present","vertex_input_present","vertex_input_admitted",
        "module_lookup_misses","entry_rejected","specialization_rejected","vertex_code_present",
        "fragment_code_present","pipeline_complete","vertex_write_ok","fragment_write_ok")
BOOL_FIELDS=set(FIELDS)-{"stage_count","module_lookup_misses","entry_rejected","specialization_rejected"}
def need(ok):
    if not ok:raise ValueError("observer_reason_contract")
def replace(s,a,b):
    need(s.count(a)==1);return s.replace(a,b,1)

def enhance(raw):
    # adapter itself requires exact lifecycle-fixed Git blob.
    s=adapter.adapt(raw).decode()
    s=replace(s,"    bool complete=false,dynamic=false;",
        """    bool complete=false,dynamic=false;
    uint32_t stage_count=0,module_lookup_misses=0,entry_rejected=0,specialization_rejected=0;
    bool stage_list_present=false,vertex_input_present=false,vertex_input_admitted=false;""")
    s=replace(s,"            const auto& g=ci[k];Pipeline p;",
        """            const auto& g=ci[k];Pipeline p;
            p.stage_count=g.stageCount;
            p.stage_list_present=g.pStages!=nullptr;
            p.vertex_input_present=g.pVertexInputState!=nullptr;""")
    # Preserve the old skip predicate and order; report independent counts.
    s=replace(s,"                    if(m==d->shaders.end()||!s.pName||std::strlen(s.pName)>128||(s.pSpecializationInfo&&(s.pSpecializationInfo->mapEntryCount||s.pSpecializationInfo->dataSize)))continue;",
        """                    bool missing=m==d->shaders.end();
                    bool entry_bad=!s.pName||std::strlen(s.pName)>128;
                    bool special=s.pSpecializationInfo&&(s.pSpecializationInfo->mapEntryCount||s.pSpecializationInfo->dataSize);
                    p.module_lookup_misses+=missing;p.entry_rejected+=entry_bad;p.specialization_rejected+=special;
                    if(missing||entry_bad||special)continue;""")
    s=replace(s,"                    p.complete=bool(p.vertex.code)&&bool(p.fragment.code);",
        "                    p.vertex_input_admitted=true;\n                    p.complete=bool(p.vertex.code)&&bool(p.fragment.code);")
    # Same short-circuit order and no additional module writes. Capture actual
    # write outcomes only when the original complete gate allowed a write.
    s=replace(s,'        bool complete=pipe.complete&&!pipe.dynamic&&write_module(path+".vert.spv",pipe.vertex)&&write_module(path+".frag.spv",pipe.fragment);',
        '''        bool vw=false,fw=false;
        bool complete=pipe.complete&&!pipe.dynamic&&(vw=write_module(path+".vert.spv",pipe.vertex))&&(fw=write_module(path+".frag.spv",pipe.fragment));''')
    s=replace(s,'         <<",\\"dynamic_vertex\\":"<<(pipe.dynamic?"true":"false")<<",\\"vertex_entry\\":"<<quote(pipe.vertex.entry)',
        '''         <<",\\"observer_reason_schema\\":1,\\"observer_reason\\":{\\"stage_count\\":"<<pipe.stage_count
         <<",\\"stage_list_present\\":"<<(pipe.stage_list_present?"true":"false")
         <<",\\"vertex_input_present\\":"<<(pipe.vertex_input_present?"true":"false")
         <<",\\"vertex_input_admitted\\":"<<(pipe.vertex_input_admitted?"true":"false")
         <<",\\"module_lookup_misses\\":"<<pipe.module_lookup_misses
         <<",\\"entry_rejected\\":"<<pipe.entry_rejected
         <<",\\"specialization_rejected\\":"<<pipe.specialization_rejected
         <<",\\"vertex_code_present\\":"<<(pipe.vertex.code?"true":"false")
         <<",\\"fragment_code_present\\":"<<(pipe.fragment.code?"true":"false")
         <<",\\"pipeline_complete\\":"<<(pipe.complete?"true":"false")
         <<",\\"vertex_write_ok\\":"<<(vw?"true":"false")
         <<",\\"fragment_write_ok\\":"<<(fw?"true":"false")<<"}"
         <<",\\"dynamic_vertex\\":"<<(pipe.dynamic?"true":"false")<<",\\"vertex_entry\\":"<<quote(pipe.vertex.entry)''')
    return s.encode()

def reason(r):
    need(r["schema"]==1 and r["observer_reason_schema"]==1 and type(r["complete"]) is type(r["dynamic_vertex"]) is bool)
    q=r["observer_reason"];need(type(q) is dict and set(q)==set(FIELDS))
    need(all(type(q[k]) is bool for k in BOOL_FIELDS))
    n=q["stage_count"];need(type(n) is int and 0<=n<=MAX_STAGES)
    for k in ("module_lookup_misses","entry_rejected","specialization_rejected"):
        need(type(q[k]) is int and 0<=q[k]<=n)
    inspected=n==2 and q["stage_list_present"] and q["vertex_input_present"]
    if not inspected:
        need(not any(q[k] for k in ("module_lookup_misses","entry_rejected","specialization_rejected","vertex_input_admitted","vertex_code_present","fragment_code_present","pipeline_complete")))
    need(not q["vertex_input_admitted"] or inspected)
    need(q["pipeline_complete"] is (q["vertex_input_admitted"] and q["vertex_code_present"] and q["fragment_code_present"]))
    gate=q["pipeline_complete"] and not r["dynamic_vertex"]
    need(not q["vertex_write_ok"] or gate)
    need(not q["fragment_write_ok"] or q["vertex_write_ok"])
    need(r["complete"] is (gate and q["vertex_write_ok"] and q["fragment_write_ok"]))
    if r["complete"]:return ["complete"]
    out=[]
    if n!=2:out.append("stage_count_not_two")
    if not q["stage_list_present"]:out.append("stage_list_missing")
    if not q["vertex_input_present"]:out.append("vertex_input_missing")
    if inspected:
        if not q["vertex_input_admitted"]:out.append("vertex_input_description_unadmitted")
        for k in ("module_lookup_misses","entry_rejected","specialization_rejected"):
            if q[k]:out.append(k)
        for k in ("vertex_code_present","fragment_code_present"):
            if not q[k]:out.append(k.replace("_present","_missing"))
    if r["dynamic_vertex"]:out.append("dynamic_vertex")
    if gate and not q["vertex_write_ok"]:out.append("vertex_write_failed")
    if gate and q["vertex_write_ok"] and not q["fragment_write_ok"]:out.append("fragment_write_failed")
    need(bool(out));return out

def aggregate(files,markers):
    # Caller must first admit exact transport, tar, expected markers and
    # complete records with the existing strict trace parser. No repair claim.
    from collections import Counter
    from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
    contract.checked_marker_set(markers)
    need("capture-error" not in files and len(files)<=768)
    counts={m:Counter() for m in markers};rows={m:0 for m in markers};serials=set()
    for name,b in files.items():
        if not name.endswith(".json"):continue
        m=contract.FILE.fullmatch(name);need(m is not None and m[1] in counts)
        serial=int(m[2]);need(0<=serial<256 and serial not in serials);serials.add(serial)
        r=json.loads(b);need(r["marker"]==m[1]);rows[m[1]]+=1;counts[m[1]].update(reason(r))
    need(serials==set(range(len(serials))))
    return dict(total_records=len(serials),windows=[dict(marker=m,records=rows[m],reason_counts=dict(counts[m])) for m in markers],
                original_shader_identity_verified=False,raw_modules_exported=False)

class Controls(unittest.TestCase):
    def fixture(self,**kw):
        q=dict(stage_count=2,stage_list_present=True,vertex_input_present=True,vertex_input_admitted=True,module_lookup_misses=0,entry_rejected=0,specialization_rejected=0,vertex_code_present=True,fragment_code_present=True,pipeline_complete=True,vertex_write_ok=True,fragment_write_ok=True)
        q.update(kw)
        return dict(schema=1,observer_reason_schema=1,complete=q["pipeline_complete"] and q["vertex_write_ok"] and q["fragment_write_ok"],dynamic_vertex=False,observer_reason=q)
    def test_complete(self):self.assertEqual(reason(self.fixture()),["complete"])
    def test_specialization_and_missing_module(self):
        q=self.fixture(module_lookup_misses=1,specialization_rejected=1,vertex_code_present=False,fragment_code_present=False,pipeline_complete=False,vertex_write_ok=False,fragment_write_ok=False)
        self.assertEqual(reason(q),["module_lookup_misses","specialization_rejected","vertex_code_missing","fragment_code_missing"])
    def test_non_two_stage(self):
        q=self.fixture(stage_count=3,vertex_input_admitted=False,vertex_code_present=False,fragment_code_present=False,pipeline_complete=False,vertex_write_ok=False,fragment_write_ok=False)
        self.assertEqual(reason(q),["stage_count_not_two"])
    def test_dynamic_and_write_failure(self):
        q=self.fixture(vertex_write_ok=False,fragment_write_ok=False);q["dynamic_vertex"]=True
        self.assertEqual(reason(q),["dynamic_vertex"])
        q["dynamic_vertex"]=False;self.assertEqual(reason(q),["vertex_write_failed"])
        self.assertEqual(reason(self.fixture(fragment_write_ok=False)),["fragment_write_failed"])
    def test_contradictory_record(self):
        for q in (self.fixture(vertex_code_present=False),self.fixture(vertex_write_ok=False),self.fixture(module_lookup_misses=True)):
            with self.assertRaises(ValueError):reason(q)
    def test_aggregate(self):
        a=self.fixture();a["marker"]="b0v0d";b=self.fixture(fragment_write_ok=False);b["marker"]="a0v0d"
        f={"b0v0d-0.json":json.dumps(a).encode(),"a0v0d-1.json":json.dumps(b).encode()}
        q=aggregate(f,("a0v0d","b0v0d"))
        self.assertEqual(q["windows"][0]["reason_counts"],{"fragment_write_failed":1})
        self.assertEqual(q["windows"][1]["reason_counts"],{"complete":1})
        self.assertFalse(q["original_shader_identity_verified"])
        with self.assertRaises(ValueError):aggregate(f,("b0v0d",))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","controls"));p.add_argument("--source",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if a.mode=="stage":
        need(a.source.is_file() and not a.source.is_symlink() and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents)))
        with a.out.open("xb") as f:f.write(enhance(a.source.read_bytes()))
        print("WM01_OBSERVER_REASON_STAGE=PASS eligibility_unchanged=true")
        return 0
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    o=dict(status="AUTHORED_OBSERVER_REASON_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_guest=False,actual_capture=False,old_shader_identity_verified=False,XAPK=False)
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_OBSERVER_REASON_CONTROLS "+json.dumps(o,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())

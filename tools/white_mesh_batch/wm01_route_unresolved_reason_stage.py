"""Reason-only extension of the immutable Android Vulkan draw observer.

Do not promote unresolved draws to resolved, modify pipeline dispatch,
alter shader retention or publish original SPIR-V/layouts. Stage an
independent candidate for later source-free compilation and actual capture.
"""
import argparse,collections,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_android_layer_adapter as adapter
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_fifth_residual_light_route as route
from tools.white_mesh_batch import wm01_fifth_ambient_log_recovery as recovery

need=contract.need
BITS={
    1:"stage_count_not_two",2:"stage_array_absent",4:"vertex_input_state_absent",
    8:"shader_module_not_retained",16:"entry_name_not_admitted",32:"specialization_present",
    64:"vertex_input_layout_not_admitted",128:"vertex_stage_not_admitted",256:"fragment_stage_not_admitted",
    512:"dynamic_vertex_input",1024:"vertex_module_write_failed",2048:"fragment_module_write_failed",
}
KNOWN=sum(BITS)

def history():
    p=route.selected_admission()
    need(p["case_count"]==3 and p["full_aba_pair_evidence_views"]==0)
    for c in p["cases"]:
        for v in c["views"]:
            for arm in ("baseline","rollback"):
                x=v[arm]
                need(x["status"]=="WINDOW_CONTAINS_UNRESOLVED_COMMANDS" and x["draw_window_draws"]==x["repeat_window_draws"]==1 and x["empty0_draws"]==x["empty1_draws"]==0 and x["draw_repeat_commands_equal"] and x["empty_windows_equal"])
    return p

def instrument(raw):
    s=adapter.adapt(raw).decode()
    def r(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    r("    bool complete=false,dynamic=false;","    bool complete=false,dynamic=false;\n    uint32_t reason_mask=0;")
    r("            if(g.stageCount==2&&g.pStages&&g.pVertexInputState){",
      """            if(g.stageCount!=2)p.reason_mask|=1u;
            if(!g.pStages)p.reason_mask|=2u;
            if(!g.pVertexInputState)p.reason_mask|=4u;
            if(g.stageCount==2&&g.pStages&&g.pVertexInputState){""")
    r("                    if(m==d->shaders.end()||!s.pName||std::strlen(s.pName)>128||(s.pSpecializationInfo&&(s.pSpecializationInfo->mapEntryCount||s.pSpecializationInfo->dataSize)))continue;",
      """                    if(m==d->shaders.end())p.reason_mask|=8u;
                    if(!s.pName||std::strlen(s.pName)>128)p.reason_mask|=16u;
                    if(s.pSpecializationInfo&&(s.pSpecializationInfo->mapEntryCount||s.pSpecializationInfo->dataSize))p.reason_mask|=32u;
                    if(m==d->shaders.end()||!s.pName||std::strlen(s.pName)>128||(s.pSpecializationInfo&&(s.pSpecializationInfo->mapEntryCount||s.pSpecializationInfo->dataSize)))continue;""")
    r("                    p.complete=bool(p.vertex.code)&&bool(p.fragment.code);\n                }",
      """                    p.complete=bool(p.vertex.code)&&bool(p.fragment.code);
                }else p.reason_mask|=64u;""")
    r("            d->pipes[out[k]]=std::move(p);",
      """            if(!p.vertex.code)p.reason_mask|=128u;
            if(!p.fragment.code)p.reason_mask|=256u;
            if(p.dynamic)p.reason_mask|=512u;
            d->pipes[out[k]]=std::move(p);""")
    r('        bool complete=pipe.complete&&!pipe.dynamic&&write_module(path+".vert.spv",pipe.vertex)&&write_module(path+".frag.spv",pipe.fragment);',
      '''        // Preserve original short-circuit order and module-write decisions.
        uint32_t reason=pipe.reason_mask;
        bool complete=false;
        if(pipe.complete&&!pipe.dynamic){
            if(!write_module(path+".vert.spv",pipe.vertex))reason|=1024u;
            else if(!write_module(path+".frag.spv",pipe.fragment))reason|=2048u;
            else complete=true;
        }''')
    r('         <<",\\"dynamic_vertex\\":"<<(pipe.dynamic?"true":"false")',
      '         <<",\\"reason_mask\\":"<<reason<<",\\"dynamic_vertex\\":"<<(pipe.dynamic?"true":"false")')
    return s.encode()

def reasons(row):
    mask=row["reason_mask"];need(type(mask) is int and 0<=mask<=KNOWN and not mask&~KNOWN)
    need(type(row["complete"]) is bool and type(row["dynamic_vertex"]) is bool)
    need(bool(mask&512)==row["dynamic_vertex"])
    # Every incomplete record must have an observed rejection condition.
    # Complete may still contain incidental rejected extra metadata, e.g.
    # malformed pipeline input, which remains unadmitted by a separate gate.
    if row["complete"]:
        need(mask==0 and not row["dynamic_vertex"])
    else:
        need(mask!=0)
    need(not (mask&1024 and mask&2048))
    if mask&3072:need(not mask&1023)
    return [name for bit,name in BITS.items() if mask&bit]

def summarize(files,markers=route.MARKERS,validate=None):
    # Retain the prior strict parser and isolation logic. Do not derive a
    # module identity from rejection reasons or accept partial signatures.
    opts={} if validate is None else {"validate":validate}
    windows=contract.trace_windows(files,markers=markers,**opts)
    counts=collections.Counter();by_marker={m:collections.Counter() for m in markers};rows=0;incomplete=0
    for name,raw in files.items():
        if not name.endswith(".json"):continue
        row=json.loads(raw);z=reasons(row);rows+=1;incomplete+=not row["complete"]
        counts.update(z);by_marker[row["marker"]].update(z)
    need(rows==sum(map(len,windows.values())))
    return dict(draw_records=rows,incomplete_records=incomplete,reason_counts=dict(counts),
                marker_reason_counts={k:dict(v) for k,v in by_marker.items() if v},
                original_isolation_gate_unchanged=True,module_identity_from_reasons=False)

class Controls(unittest.TestCase):
    def test_historical_unresolved(self):history()
    def test_reason_schema(self):
        for bit,name in BITS.items():
            self.assertEqual(reasons(dict(reason_mask=bit,complete=False,dynamic_vertex=bit==512)),[name])
        self.assertEqual(reasons(dict(reason_mask=0,complete=True,dynamic_vertex=False)),[])
        for mask,c,d in ((0,False,False),(8,True,False),(512,False,False),(0,True,True),(4096,False,False),(True,False,False),(3072,False,False),(1024|8,False,False)):
            with self.subTest(mask=mask,c=c,d=d),self.assertRaises(ValueError):reasons(dict(reason_mask=mask,complete=c,dynamic_vertex=d))
    def test_unresolved_not_promoted(self):
        m=("a0v0e0","a0v0d","a0v0r","a0v0e1")
        files={}
        for i,k in enumerate(m[1:3]):
            files[k+"-"+str(i)+".json"]=json.dumps(dict(schema=1,marker=k,kind="draw_indexed",count=12,instances=1,complete=False,dynamic_vertex=False,reason_mask=8|128,vertex_entry="",fragment_entry="main",bindings=[],attributes=[],bound=[])).encode()
        q=summarize(files,m,lambda *_:None)
        self.assertEqual(q["incomplete_records"],2)
        self.assertEqual(q["reason_counts"],{"shader_module_not_retained":2,"vertex_stage_not_admitted":2})
        self.assertFalse(q["module_identity_from_reasons"])
        w=contract.trace_windows(files,markers=m,validate=lambda *_:None)
        self.assertEqual(contract.isolate(w,"a0v0",12)[0]["status"],"WINDOW_CONTAINS_UNRESOLVED_COMMANDS")
        self.assertIsNone(contract.isolate(w,"a0v0",12)[1])
    def test_resolved_unchanged(self):
        m=("a0v0e0","a0v0d","a0v0r","a0v0e1");files={}
        for i,k in enumerate(m[1:3]):
            stem=k+"-"+str(i);files[stem+".json"]=json.dumps(dict(schema=1,marker=k,kind="draw_indexed",count=12,instances=1,complete=True,dynamic_vertex=False,reason_mask=0,vertex_entry="main",fragment_entry="main",bindings=[],attributes=[],bound=[])).encode()
            for stage,model in (("vert",0),("frag",4)):
                files[stem+"."+stage+".spv"]=contract.Controls.fake_module(model,"main")
        q=summarize(files,m,lambda *_:None);self.assertEqual(q["incomplete_records"],0);self.assertEqual(q["reason_counts"],{})
        w=contract.trace_windows(files,markers=m,validate=lambda *_:None)
        self.assertEqual(contract.isolate(w,"a0v0",12)[0]["status"],"ISOLATED_INDEXED_DRAW_PAIR")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage"));p.add_argument("--source",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if a.mode=="stage":
        need(a.source.is_file() and not a.source.is_symlink() and not any(x.is_symlink() for x in (a.out,*a.out.parents)))
        with a.out.open("xb") as f:f.write(instrument(a.source.read_bytes()))
        print("WM01_ROUTE_REASON_STAGE=PASS reason_only=true dispatch_unchanged=true");return 0
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    o=dict(status="AUTHORED_ROUTE_REASON_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_guest=False,actual_source_packet=False,actual_unresolved_reason_observed=False,original_module_identity_verified=False,production_modified=False,game_runtime=False,XAPK=False)
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ROUTE_REASON "+json.dumps(o,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())

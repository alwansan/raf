"""Bounded specialization-aware observer, separate schema from the old gate.

Capture the actual VkSpecializationInfo mapping per stage, never alter pipeline
arguments, never equate raw module hashes with specialized program identity.
Private trace schema 2 is deliberately rejected by the historical parser.
"""
import argparse,collections,json,struct,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_route_unresolved_reason_stage as old
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_fifth_ambient_log_recovery as receipts
need=contract.need
PIN="d84df10e2d7ee22a305eb88973fcae83d07ede8c"
MAX_DATA=4096
MAX_ENTRIES=64
SIZES=(1,2,4,8)

def history():
    p=receipts.read(48071044102,PIN);q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48071044102,147493655549,"4f3369f2e0f8b1be6c7437126a0d799004017daa","success",35))
    need(p["artifact"]["log_and_api_metadata_agree"] is True and q["status"]=="OBSERVED_FIFTH_ORIGINAL_ROUTE_REJECTION_REASONS" and q["case_index"]==0)
    need((q["draw_records"],q["incomplete_records"],q["layer_off_on_frames_exact"],q["marker_windows"])==(12,8,48,24))
    need(q["reason_counts"]==dict(specialization_present=8,vertex_stage_not_admitted=8,fragment_stage_not_admitted=8))
    need(q["historical_raster_metrics_exact"] is q["historical_route_views_exact"] is q["both_clean_exit"] is True)
    need(q["original_module_identity_verified"] is q["game_runtime"] is False)
    return q

CPP=r'''
struct SpecValue {
    uint32_t id=0,offset=0;
    std::vector<uint8_t> bytes;
};
struct SpecSnapshot {
    size_t data_size=0;
    std::vector<SpecValue> values;
};
bool copy_spec(const VkSpecializationInfo* s,SpecSnapshot& out){
    if(!s||(!s->mapEntryCount&&!s->dataSize)){out=SpecSnapshot{};return true;}
    // All copies are bounded and owned by the pipeline, not caller pointers.
    // Unmapped bytes are deliberately not retained or serialized.
    if(!s->mapEntryCount||s->mapEntryCount>64||!s->pMapEntries||
       !s->dataSize||s->dataSize>4096||!s->pData)return false;
    SpecSnapshot tmp;tmp.data_size=s->dataSize;
    const auto* data=static_cast<const uint8_t*>(s->pData);
    for(uint32_t i=0;i<s->mapEntryCount;i++){
        const auto& e=s->pMapEntries[i];
        if((e.size!=1&&e.size!=2&&e.size!=4&&e.size!=8)||
           e.offset>s->dataSize||e.size>s->dataSize-e.offset)return false;
        for(const auto& v:tmp.values)if(v.id==e.constantID)return false;
        SpecValue v;v.id=e.constantID;v.offset=e.offset;
        v.bytes.assign(data+e.offset,data+e.offset+e.size);
        tmp.values.push_back(std::move(v));
    }
    std::sort(tmp.values.begin(),tmp.values.end(),[](const SpecValue& a,const SpecValue& b){return a.id<b.id;});
    out=std::move(tmp);return true;
}
void spec_json(std::ostream& f,const SpecSnapshot& s){
    static constexpr char hex[]="0123456789abcdef";
    f<<"{\"data_size\":"<<s.data_size<<",\"entries\":[";
    bool sep=false;
    for(const auto& v:s.values){
        if(sep)f<<",";sep=true;
        f<<"["<<v.id<<","<<v.offset<<",\"";
        for(uint8_t b:v.bytes)f<<hex[b>>4]<<hex[b&15];
        f<<"\"]";
    }
    f<<"]}";
}
'''

def instrument(raw):
    s=old.instrument(raw).decode()
    def r(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    r("struct Stage { std::shared_ptr<Bytes> code; std::string entry; };",CPP+"\nstruct Stage { std::shared_ptr<Bytes> code; std::string entry; SpecSnapshot spec; };")
    r('                    if(s.pSpecializationInfo&&(s.pSpecializationInfo->mapEntryCount||s.pSpecializationInfo->dataSize)){p.reason_mask|=32u;continue;}\n                    Stage st{m->second,s.pName};',
      '''                    Stage st{m->second,s.pName,{}};
                    if(!copy_spec(s.pSpecializationInfo,st.spec)){p.reason_mask|=32u;continue;}''')
    r('f<<"{\\"schema\\":1,\\"marker\\":"','f<<"{\\"schema\\":2,\\"marker\\":"')
    r('        f<<"]}\\n";f.close();if(!f)fail_capture(root);',
      '''        f<<"],\\"vertex_specialization\\":";spec_json(f,pipe.vertex.spec);
        f<<",\\"fragment_specialization\\":";spec_json(f,pipe.fragment.spec);
        f<<"}\\n";f.close();if(!f)fail_capture(root);''')
    return s.encode()

def mapped(packet):
    need(type(packet) is dict and set(packet)=={"data_size","entries"})
    n=packet["data_size"];entries=packet["entries"]
    need(type(n) is int and 0<=n<=MAX_DATA and type(entries) is list and len(entries)<=MAX_ENTRIES and bool(n)==bool(entries))
    last=-1;out=[]
    for e in entries:
        need(type(e) is list and len(e)==3)
        i,off,h=e
        need(type(i) is int and last<i<2**32 and type(off) is int and 0<=off<=n and type(h) is str and len(h) in tuple(2*x for x in SIZES))
        raw=bytes.fromhex(h);need(raw.hex()==h and len(raw)<=n-off)
        out.append((i,off,raw));last=i
    return n,tuple(out)

def scalar_spec_ids(module):
    # SPIR-V validation/selected-entry check is still mandatory externally.
    # Independently bind mapped IDs to declared scalar specialization types.
    need(len(module)>=20 and len(module)%4==0)
    words=struct.unpack("<"+"I"*(len(module)//4),module)
    need(words[0]==0x07230203)
    types={};constants={};decorations={};i=5
    while i<len(words):
        wc=words[i]>>16;op=words[i]&65535
        need(wc>0 and i+wc<=len(words));a=words[i+1:i+wc]
        if op==20:
            need(len(a)==1);types[a[0]]=4 # VkBool32
        elif op in (21,22):
            need(len(a)==(3 if op==21 else 2))
            if a[1] in (8,16,32,64):types[a[0]]=a[1]//8
        elif op in (48,49,50):
            need(len(a)>=2);constants[a[1]]=a[0]
        elif op==71 and len(a)>=2 and a[1]==1:
            need(len(a)==3 and a[0] not in decorations);decorations[a[0]]=a[2]
        i+=wc
    result={}
    for target,sid in decorations.items():
        need(target in constants and constants[target] in types and sid not in result)
        result[sid]=types[constants[target]]
    return result

def stage_identity(packet,module):
    n,rows=mapped(packet)
    declared=scalar_spec_ids(module)
    # Reject unknown IDs or size disagreement, even if a driver ignores them.
    need(all(declared.get(i)==len(b) for i,_,b in rows))
    # Keep raw mapping identity as well as semantic ID/value identity.
    return (n,tuple((i,off,b.hex()) for i,off,b in rows)),tuple((i,b.hex()) for i,_,b in rows)

def windows(files,markers=contract.MARKERS,validate=None):
    # Use the existing strict archive, serial, module, entry and layout checks
    # on a private schema1 projection, then restore full specialization
    # identity BEFORE comparing any draw window signatures.
    projected={};by_marker={m:[] for m in markers}
    for name,data in sorted(files.items()):
        if not name.endswith(".json"):
            projected[name]=data;continue
        d=json.loads(data);need(d["schema"]==2)
        v=d.pop("vertex_specialization");f=d.pop("fragment_specialization")
        vmap=mapped(v);fmap=mapped(f)
        need(type(d["reason_mask"]) is int)
        old.reasons(d)
        extra=None
        if d["complete"]:
            stem=name[:-5]
            vid=stage_identity(v,files[stem+".vert.spv"]);fid=stage_identity(f,files[stem+".frag.spv"])
            extra=(vid,fid)
        # Complete false remains unresolved even if one stage is captured.
        by_marker[d["marker"]].append(extra)
        d["schema"]=1;projected[name]=json.dumps(d).encode()
    opts={} if validate is None else dict(validate=validate)
    w=contract.trace_windows(projected,markers=markers,**opts)
    result={}
    for m,sigs in w.items():
        need(len(sigs)==len(by_marker[m]))
        out=[]
        for sig,spec in zip(sigs,by_marker[m],strict=True):
            need((sig[3] is None)==(spec is None))
            # The old isolate function only depends on positions 0..4 and the
            # full hashable tuple for multiset equality. Use a separate program
            # pair as its identity, retaining the raw pair inside each stage.
            if spec is None:out.append(sig);continue
            pair=tuple((h,semantic) for h,(_,semantic) in zip(sig[3],spec,strict=True))
            out.append((*sig[:3],pair,*sig[4:],tuple(raw for raw,_ in spec)))
        result[m]=out
    return result

def raw_pair(program_pair):
    need(program_pair is not None and len(program_pair)==2)
    return tuple(x[0] for x in program_pair)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_mapping(self):
        self.assertEqual(mapped(dict(data_size=8,entries=[[1,4,"01000000"],[2,0,"0200"]]))[1],((1,4,bytes.fromhex("01000000")),(2,0,bytes.fromhex("0200"))))
        for p in (dict(data_size=4,entries=[[1,3,"0100"]]),dict(data_size=4,entries=[[1,0,"0100"],[1,2,"0200"]]),dict(data_size=4,entries=[[2,0,"01"],[1,1,"02"]]),dict(data_size=0,entries=[[1,0,"01"]]),dict(data_size=4097,entries=[[1,0,"01"]]),dict(data_size=1,entries=[[1,0,"AB"]]),dict(data_size=3,entries=[[1,0,"010203"]])):
            with self.assertRaises(ValueError):mapped(p)
    @staticmethod
    def module(model):
        # Parser fixture only: no claim of valid executable module.
        b=contract.Controls.fake_module(model,"main")
        return b+struct.pack("<12I",(4<<16)|21,2,32,0,(4<<16)|50,2,3,0,(4<<16)|71,3,1,7)
    def test_declared_id_and_width(self):
        b=self.module(0);self.assertEqual(scalar_spec_ids(b),{7:4})
        self.assertEqual(stage_identity(dict(data_size=4,entries=[[7,0,"01000000"]]),b)[1],((7,"01000000"),))
        for p in (dict(data_size=4,entries=[[8,0,"01000000"]]),dict(data_size=2,entries=[[7,0,"0100"]])):
            with self.assertRaises(ValueError):stage_identity(p,b)
    def fixture(self):
        ms=("a0v0e0","a0v0d","a0v0r","a0v0e1");files={}
        for i,m in enumerate(ms[1:3]):
            stem=m+"-"+str(i);files[stem+".json"]=json.dumps(dict(schema=2,marker=m,kind="draw_indexed",count=12,instances=1,complete=True,dynamic_vertex=False,reason_mask=0,vertex_entry="main",fragment_entry="main",bindings=[],attributes=[],bound=[],vertex_specialization=dict(data_size=4,entries=[[7,0,"01000000"]]),fragment_specialization=dict(data_size=0,entries=[]))).encode()
            for stage,model in (("vert",0),("frag",4)):files[stem+"."+stage+".spv"]=self.module(model)
        return ms,files
    def test_same_modules_changed_values_not_same_command(self):
        ms,files=self.fixture();w=windows(files,ms,lambda *_:None)
        q,p=contract.isolate(w,"a0v0",12)
        self.assertEqual(q["status"],"ISOLATED_INDEXED_DRAW_PAIR")
        self.assertEqual(p[0][1],((7,"01000000"),));self.assertEqual(len(raw_pair(p)),2)
        # Old verifier cannot accidentally admit specialized records.
        with self.assertRaises(ValueError):contract.trace_windows(files,markers=ms,validate=lambda *_:None)
        k="a0v0r-1.json";d=json.loads(files[k]);d["vertex_specialization"]["entries"][0][2]="02000000";files[k]=json.dumps(d).encode()
        q,p=contract.isolate(windows(files,ms,lambda *_:None),"a0v0",12)
        self.assertEqual(q["status"],"WINDOW_COMMANDS_UNSTABLE");self.assertIsNone(p)
    def test_same_values_changed_mapping_not_same_command(self):
        ms,files=self.fixture();k="a0v0r-1.json";d=json.loads(files[k]);d["vertex_specialization"]=dict(data_size=8,entries=[[7,4,"01000000"]]);files[k]=json.dumps(d).encode()
        self.assertEqual(contract.isolate(windows(files,ms,lambda *_:None),"a0v0",12)[0]["status"],"WINDOW_COMMANDS_UNSTABLE")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage"));p.add_argument("--source",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if a.mode=="stage":
        history();need(a.source.is_file() and not a.source.is_symlink() and not any(x.is_symlink() for x in (a.out,*a.out.parents)))
        with a.out.open("xb") as f:f.write(instrument(a.source.read_bytes()))
        print("WM01_SPECIALIZATION_STAGE=PASS schema=2 dispatch_unchanged=true");return 0
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    o=dict(status="AUTHORED_SPECIALIZATION_OBSERVER_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_guest=False,actual_original_specialization_observed=False,original_module_identity_verified=False,production_modified=False,game_runtime=False,XAPK=False)
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SPECIALIZATION_CONTROLS "+json.dumps(o,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())

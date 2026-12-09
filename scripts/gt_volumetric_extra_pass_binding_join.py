"""Original ordinal12 private common member and DXBC declaration/access join.
Counts only. Serialized byte-offset lane model is a hypothesis, not upload semantics.
Unsupported member shapes, dynamic reads and unparsed instructions stay explicit.
"""
import argparse,contextlib,io,json,struct,unittest
from pathlib import Path
from scripts.gt_volumetric_extra_pass_parameter_layout import (
    inspect, TARGET, select, need, manifest, fingerprint, safe, SHADER_OWNERS,
    ORIGINAL_SHADER_OBJECTS, decoded_platforms, records, linked_program, stage_variants,
    declarations)
from scripts.gt_original_921_cb_layout import constant_buffer_lanes
from scripts.blur_cb_instruction import ARITY, read, operand
from scripts.t3_particle108_original_dxbc_declarations import shader_chunk, stage_declaration_counts
from scripts.t3_particle108_original_dxbc_operand_bindings import _private_stage_layout

def arr(x,k):
    a=x.get(k)
    need(type(a) is list and len(a)<=4096,"required_array")
    return a

def integer(x,lo=0,hi=65535):
    need(type(x) is int and lo<=x<=hi,"integer_bound")
    return x

def common_model(common, name_rows):
    names={}
    for n,i in name_rows:
        integer(i)
        need(type(n) is str and 0<len(n)<=1024 and i not in names and n not in names.values(),"name_table")
        names[i]=n
    def name(i):
        integer(i)
        need(i in names,"unresolved_name")
        return names[i]
    bindings={}
    for r in arr(common,"m_ConstantBufferBindings"):
        key=name(r["m_NameIndex"]);slot=integer(r["m_Index"],0,255)
        need(key not in bindings and slot not in bindings.values(),"duplicate_binding")
        bindings[key]=slot
    model={};total=0;unsupported=0;seen=set()
    for r in arr(common,"m_ConstantBuffers"):
        key=name(r["m_NameIndex"]);size=integer(r["m_Size"],1,2097152)
        need(key in bindings and key not in seen and size%4==0,"buffer")
        seen.add(key);members=[];member_names=set()
        structs=arr(r,"m_StructParams");bad=bool(structs)
        total+=len(structs)
        for field,matrix in (("m_MatrixParams",True),("m_VectorParams",False)):
            for m in arr(r,field):
                n=name(m["m_NameIndex"]);i=integer(m["m_Index"],0,size-1)
                typ=integer(m["m_Type"]);count=integer(m["m_ArraySize"],0,4096)
                dim=integer(m["m_RowCount" if matrix else "m_Dim"],1,4)
                need(n not in member_names,"duplicate_member")
                member_names.add(n);total+=1
                members.append(dict(name=n,index=i,type=typ,array_size=count,rows=dim if matrix else 1,
                                    columns=4 if matrix else dim,matrix=matrix))
        try:
            if bad:raise ValueError("struct_model_unadmitted")
            lanes=constant_buffer_lanes(dict(variant_size_bytes=size,members=members,structs=[]))
        except (ValueError,KeyError,IndexError,TypeError):
            lanes=None;unsupported+=1
        model[bindings[key]]=(size,lanes)
    need(seen==set(bindings),"unmatched_buffer")
    tex={};texnames=set()
    for r in arr(common,"m_TextureParams"):
        n=name(r["m_NameIndex"]);t=integer(r["m_Index"]);s=integer(r["m_SamplerIndex"],-1,65535)
        integer(r["m_Dim"])
        need(t not in tex and n not in texnames,"duplicate_texture")
        tex[t]=s;texnames.add(n)
    # -1 and 65535 mean no admitted association here; never synthesize one.
    return model,tex,total,unsupported

def declarations_join(layout,tex):
    keys={"srv":set(),"sampler":set(),"cbuffer":set(),"uav":set()}
    for family,op,indices in layout:
        need(family in keys and len(indices)==(2 if family=="cbuffer" else 1),"declaration_shape")
        slot=integer(indices[0])
        need(slot not in keys[family],"duplicate_declaration")
        keys[family].add(slot)
    t=set(tex);s={v for v in tex.values() if 0<=v<65535}
    return dict(texture_meta=len(t),sampler_meta_unique=len(s),
        texture_meta_unassociated=sum(not 0<=v<65535 for v in tex.values()),
        sampler_meta_aliases=sum(0<=v<65535 for v in tex.values())-len(s),
        texture_declared=len(keys["srv"]),sampler_declared=len(keys["sampler"]),
        texture_slot_matches=len(t&keys["srv"]),sampler_slot_matches=len(s&keys["sampler"]),
        texture_meta_only=len(t-keys["srv"]),sampler_meta_only=len(s-keys["sampler"]),
        texture_decl_only=len(keys["srv"]-t),sampler_decl_only=len(keys["sampler"]-s),
        uav_declared=len(keys["uav"])),keys

def address(model,compiled,slot,offset):
    if slot not in model:return "missing_slot"
    size,lanes=model[slot]
    if offset%4 or not 0<=offset<size:return "outside_allocation"
    if slot not in compiled or offset>=compiled[slot]:return "outside_compiled_span"
    if lanes is None:return "unsupported_model"
    return "named_candidate" if lanes[offset//4] is not None else "unmapped"

def sample_pair(inst):
    need(inst[0]&2047==69 and not inst[0]>>31 and (inst[0]>>24)&127==len(inst),"sample_header")
    at=1;items=[]
    for _ in range(4):
        x,at=operand(inst,at);items.append(x)
    need(at==len(inst) and items[0]["type"] in (0,2) and items[2]["type"]==7 and items[3]["type"]==6,"sample_roles")
    def slot(x):
        need(len(x["indices"])==1 and x["indices"][0]["relative"] is None and not x["modifier"],"sample_relative")
        return integer(x["indices"][0]["immediate"])
    return slot(items[2]),slot(items[3])

def access(code,stage,model,tex,compiled,keys):
    counts=stage_declaration_counts(code,stage)
    raw=shader_chunk(code);words=struct.unpack("<"+"I"*(len(raw)//4),raw)
    q=dict(instructions=0,arithmetic_attempted=0,arithmetic_decoded=0,arithmetic_failed=0,
        sample_attempted=0,sample_decoded=0,sample_failed=0,sample_exact_pair=0,sample_unmatched_pair=0,
        other_instructions=0,static_cb_reads=0,dynamic_cb_reads=0)
    seen=set();at=2
    while at<len(words):
        h=words[at];op=h&2047;n=words[at+1] if op==53 else (h>>24)&127
        inst=words[at:at+n];at+=n;q["instructions"]+=1
        if op in ARITY:
            q["arithmetic_attempted"]+=1
            try: reads=read(inst)
            except ValueError:q["arithmetic_failed"]+=1;continue
            q["arithmetic_decoded"]+=1
            for r in reads:
                if r["dynamic_index"]:q["dynamic_cb_reads"]+=1;continue
                q["static_cb_reads"]+=1
                seen.update((r["slot"],o) for o in r["byte_offsets"])
        elif op==69:
            q["sample_attempted"]+=1
            try:t,s=sample_pair(inst)
            except ValueError:q["sample_failed"]+=1;continue
            q["sample_decoded"]+=1
            if tex.get(t)==s and t in keys["srv"] and s in keys["sampler"]:q["sample_exact_pair"]+=1
            else:q["sample_unmatched_pair"]+=1
        else:q["other_instructions"]+=1
    need(q["instructions"]==counts["original_tokenized_instructions"],"instruction_census")
    categories={k:0 for k in ("missing_slot","outside_allocation","outside_compiled_span","unsupported_model","named_candidate","unmapped")}
    for slot,off in seen:categories[address(model,compiled,slot,off)]+=1
    q.update(unique_static_cb_lanes=len(seen),static_lane_partition=categories)
    return q

def join(p,entries,prior):
    previous=inspect(p,entries)
    need(all(previous[k]==prior[k] for k in previous),"prior_layout_replay")
    rows=[]
    for field,stage in (("progVertex",1),("progFragment",0)):
        prog=p[field];_,_,meta=stage_variants(prog)[0]
        code,_=linked_program(meta,entries,stage)
        common=prog["m_CommonParameters"]
        model,tex,total,unsupported=common_model(common,p["m_NameIndices"])
        compiled=declarations(code)
        need(set(compiled)==set(model),"compiled_cb_slots")
        layout=_private_stage_layout(code,stage)
        resources,keys=declarations_join(layout,tex)
        need(keys["cbuffer"]==set(compiled),"independent_cb_declarations")
        rows.append(dict(stage=stage,cb_count=len(model),cb_member_records=total,
            cb_unsupported_models=unsupported,cb_exact_spans=sum(compiled[k]==v[0] for k,v in model.items()),
            cb_contained_nonstrict_spans=sum(compiled[k]<v[0] for k,v in model.items()),
            cb_outside_spans=sum(compiled[k]>v[0] for k,v in model.items()),
            candidate_named_lanes=sum(sum(x is not None for x in v[1]) for v in model.values() if v[1] is not None),
            resources=resources,access=access(code,stage,model,tex,compiled,keys)))
    return rows

def observe(a):
    prior=json.loads(a.prior.read_text())
    need(prior["run"]==48278589821 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] is True and prior["private_cleanup_pass"] is True,"prior")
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
    t=matches[0];p=select(t);tables=[records(s) for platform,s in decoded_platforms(t) if platform==4]
    need(len(tables)==1,"table")
    rows=join(p,tables[0],prior["observed"])
    need(all(fingerprint(f)==pin for f,pin in pins.items()),"rehash")
    return dict(status="OBSERVED_ORIGINAL_VOLUMETRIC_BINDING_JOIN",prior_layout_replay=True,
        original_shader_objects=n,original_owners_rehashed=len(pins),original_owner_bytes=sum(p[0] for p in pins.values()),
        source_rehashed=True,original_pass_ordinal=12,stage_rows=rows,
        candidate_byte_offset_model_verified=False,complete_program_operand_coverage=False,
        runtime_parameter_semantics_verified=False,original_candidate_equivalence_verified=False,
        private_names_or_payload_exported=False,unity=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self):
        names=[("CB",0),("Member",1),("Tex",2)]
        m=dict(m_NameIndex=1,m_Index=0,m_Type=0,m_ArraySize=0,m_Dim=2)
        cb=dict(m_NameIndex=0,m_Size=64,m_VectorParams=[m],m_MatrixParams=[],m_StructParams=[])
        return dict(m_ConstantBuffers=[cb],m_ConstantBufferBindings=[dict(m_NameIndex=0,m_Index=2)],
            m_TextureParams=[dict(m_NameIndex=2,m_Index=3,m_SamplerIndex=4,m_Dim=2)]),names
    def test_member(self):
        c,n=self.fixture();m,t,total,u=common_model(c,n)
        self.assertEqual((t,total,u),({3:4},1,0))
        self.assertEqual(address(m,{2:32},2,0),"named_candidate")
    def test_hole_and_bounds(self):
        c,n=self.fixture();m,*_=common_model(c,n)
        self.assertEqual([address(m,{2:32},2,x) for x in (8,32,64)],["unmapped","outside_compiled_span","outside_allocation"])
        self.assertEqual(address(m,{},7,0),"missing_slot")
    def test_missing_array(self):
        c,n=self.fixture();del c["m_TextureParams"]
        with self.assertRaises(ValueError):common_model(c,n)
    def test_missing_name(self):
        c,n=self.fixture();n.pop()
        with self.assertRaises(ValueError):common_model(c,n)
    def test_duplicate_cb(self):
        c,n=self.fixture();c["m_ConstantBuffers"]*=2
        with self.assertRaises(ValueError):common_model(c,n)
    def test_duplicate_texture(self):
        c,n=self.fixture();c["m_TextureParams"]*=2
        with self.assertRaises(ValueError):common_model(c,n)
    def test_unsupported_member(self):
        c,n=self.fixture();c["m_ConstantBuffers"][0]["m_VectorParams"][0]["m_Type"]=9
        m,_,_,u=common_model(c,n)
        self.assertEqual((u,address(m,{2:32},2,0)),(1,"unsupported_model"))
    def test_overlap(self):
        c,n=self.fixture();n.append(("Other",3))
        c["m_ConstantBuffers"][0]["m_VectorParams"].append(dict(c["m_ConstantBuffers"][0]["m_VectorParams"][0],m_NameIndex=3))
        m,_,_,u=common_model(c,n);self.assertEqual(u,1)
        self.assertIsNone(m[2][1])
    def test_declaration_exact(self):
        q,k=declarations_join([("srv",88,(3,)),("sampler",90,(4,))],{3:4})
        self.assertEqual((q["texture_slot_matches"],q["sampler_slot_matches"]),(1,1))
    def test_declaration_same_count_wrong_slots(self):
        q,k=declarations_join([("srv",88,(4,)),("sampler",90,(3,))],{3:4})
        self.assertEqual((q["texture_slot_matches"],q["sampler_slot_matches"],q["texture_decl_only"]),(0,0,1))
    def test_declaration_duplicate(self):
        with self.assertRaises(ValueError):declarations_join([("srv",88,(3,))]*2,{3:4})
    def test_alias(self):
        q,k=declarations_join([("srv",88,(3,)),("srv",88,(5,)),("sampler",90,(4,))],{3:4,5:4,8:-1})
        self.assertEqual((q["sampler_meta_unique"],q["sampler_meta_aliases"],q["texture_meta_unassociated"]),(1,1,1))
    def test_sample_pair(self):
        tok=lambda typ: (typ<<12)|(1<<20)|2
        inst=[(9<<24)|69,tok(0),0,tok(0),1,tok(7),3,tok(6),4]
        self.assertEqual(sample_pair(inst),(3,4))
        with self.assertRaises(ValueError):sample_pair(inst[:-1])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","prior","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_VOLUMETRIC_BINDING_JOIN_CONTROLS_PASS="+str(r.testsRun));return
    try:
        q=observe(a)
        with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_VOLUMETRIC_BINDING_JOIN "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_VOLUMETRIC_BINDING_JOIN_INCONCLUSIVE "+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()

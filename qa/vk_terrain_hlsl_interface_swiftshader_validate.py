#!/usr/bin/env python3
"""Strict descriptor-map gate, isolated collision control and packed oracle."""
import re,sys,json
from pathlib import Path
NAMES=["normal","vertex_first","vertex_second","fragment_first","fragment_second","both_second","all_alias","restored"]
ROUTES=[[0,0,0,0],[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1],[0,1,0,1],[2,2,2,2],[0,0,0,0]]
CLEAR=(9,13,17,21)
REGS=((2,5),(3,7))
OFFSETS=((16,48),(32,64))
def require_unique(pairs):
    if len(set(pairs))!=len(pairs):raise ValueError("descriptor_collision")
def reflection(text,stage):
    result=[]
    for name,off in zip(("StageFirst","StageSecond"),OFFSETS[stage]):
        blocks=re.findall(rf'OpName (%\S+) "{name}"',text)
        assert len(blocks)==1,name
        block=blocks[0]
        assert re.search(rf"OpDecorate {re.escape(block)} Block\s*$",text,re.M)
        t=re.search(rf"^\s*{re.escape(block)} = OpTypeStruct (%\S+)\s*$",text,re.M)
        assert t
        v=re.search(rf"^\s*{re.escape(t.group(1))} = OpTypeVector (%\S+) 4\s*$",text,re.M)
        assert v and re.search(rf"^\s*{re.escape(v.group(1))} = OpTypeInt 32 0\s*$",text,re.M)
        assert re.search(rf"OpMemberDecorate {re.escape(block)} 0 Offset {off}\s*$",text,re.M)
        ptr=re.findall(rf"^\s*(%\S+) = OpTypePointer Uniform {re.escape(block)}\s*$",text,re.M)
        assert len(ptr)==1
        var=re.findall(rf"^\s*(%\S+) = OpVariable {re.escape(ptr[0])} Uniform\s*$",text,re.M)
        assert len(var)==1
        pair=[]
        for kind in ("DescriptorSet","Binding"):
            values=re.findall(rf"OpDecorate {re.escape(var[0])} {kind} (\d+)\s*$",text,re.M)
            assert len(values)==1
            pair.append(int(values[0]))
        result.append((name,var[0],tuple(pair),off))
    assert len(re.findall(r'OpVariable %\S+ Uniform\s*$',text,re.M))==2
    require_unique([r[2] for r in result])
    assert [r[2] for r in result]==[(0,b) for b in REGS[stage]]
    return result
def interface(text,stage):
    kind=("Vertex","Fragment")[stage]
    ep=re.findall(rf'^\s*OpEntryPoint {kind} %\S+ "main"([^\n]*)$',text,re.M)
    assert len(ep)==1,"entrypoint"
    entry=set(ep[0].split())
    result={"Input":{},"Output":{}}
    for var,loc in re.findall(r"OpDecorate (%\S+) Location (\d+)\s*$",text,re.M):
        assert var in entry,"location_not_entrypoint"
        m=re.search(rf"^\s*{re.escape(var)} = OpVariable (%\S+) (Input|Output)\s*$",text,re.M)
        assert m,"location_storage"
        ptr,storage=m.groups()
        t=re.search(rf"^\s*{re.escape(ptr)} = OpTypePointer {storage} (%\S+)\s*$",text,re.M)
        assert t,"location_pointer"
        v=re.search(rf"^\s*{re.escape(t.group(1))} = OpTypeVector (%\S+) ([234])\s*$",text,re.M)
        assert v and re.search(rf"^\s*{re.escape(v.group(1))} = OpTypeInt 32 0\s*$",text,re.M),"location_type"
        flat=bool(re.search(rf"OpDecorate {re.escape(var)} Flat\s*$",text,re.M))
        assert int(loc) not in result[storage],"duplicate_location"
        result[storage][int(loc)]=(int(v.group(2)),flat)
    return result
def expected(stage,extra):
    ins={0:(2,False)} if stage==0 else {0:(4,True)}
    if extra:ins[3 if stage==0 else 4]=(4,False if stage==0 else True)
    return ins
def contract(text,stage,extra):
    print(f"VTI_CHECK stage={stage} phase=register_offset",flush=True)
    records=reflection(text,stage)
    print(f"VTI_CHECK stage={stage} phase=interface",flush=True)
    maps=interface(text,stage)
    assert maps["Input"]==expected(stage,extra),("input_contract",stage,maps["Input"])
    assert set(maps["Output"])=={0} and maps["Output"][0][0]==4,("output_contract",stage,maps["Output"])
    return records,maps
def layout(paths):
    assert len(paths)==4
    records=[];maps=[]
    for i,p in enumerate(paths):
        stage=i%2
        print(f"VTI_PHASE variant={'retained' if i<2 else 'cleaned'} stage={stage} phase=reflection",flush=True)
        r,m=contract(Path(p).read_text(),stage,i<2)
        records.append([(a,c,d) for a,b,c,d in r]);maps.append(m)
    for stage in range(2):
        assert records[stage]==records[stage+2],"register_or_offset_drift"
        assert maps[stage]["Output"]==maps[stage+2]["Output"],"output_drift"
        assert maps[stage]["Input"][0]==maps[stage+2]["Input"][0],"input_drift"
    require_unique([a[1] for stage in records[2:] for a in stage])
    print("VTI_LAYOUT_PASS retained_extra=2 removed_extra=2 required_locations=4 unchanged_registers=4 unchanged_offsets=4")
    try:contract(Path(paths[1]).read_text(),1,False)
    except AssertionError as e:assert isinstance(e.args[0],tuple) and e.args[0][0]=="input_contract"
    else:raise AssertionError("retained extra input admitted")
    print("VTI_NEGATIVE_PASS host_only=1 retained_extra_rejected=1")
def diagnose(paths):
    assert len(paths)==6
    maps=[]
    for i,p in enumerate(paths):
        stage=i%2
        variant=("retained","baseline","inline_scalar")[i//2]
        text=Path(p).read_text()
        # Run the original exact resource reflection, not a permissive substitute.
        reflection(text,stage)
        m=interface(text,stage)
        want=expected(stage,False)
        extra=sorted(set(m["Input"])-set(want))
        missing=sorted(set(want)-set(m["Input"]))
        drift=sum(m["Input"][k]!=want[k] for k in set(want)&set(m["Input"]))
        print("VTI_DIAG "+json.dumps({"variant":variant,"stage":stage,"extra":extra,"missing":missing,"drift":drift,"calls":len(re.findall(r'\bOpFunctionCall\b',text)),"loads":len(re.findall(r'\bOpLoad\b',text)),"stores":len(re.findall(r'\bOpStore\b',text)),"access_chains":len(re.findall(r'\bOp(?:InBounds)?AccessChain\b',text))},sort_keys=True),flush=True)
        maps.append(m)
    # Reproduce the earlier *observed* baseline vertex survivor exactly. No assumption
    # is made about the previously unreached fragment contract.
    assert maps[0]["Input"]==expected(0,True)
    assert maps[1]["Input"]==expected(1,True)
    assert maps[2]["Input"]==expected(0,True),"baseline_vertex_population_changed"
    print("VTI_BASELINE_REPRODUCED vertex_extra=1",flush=True)
# Narrow textual proof for *this authored fixture*, not a general SPIR-V rewriter.
# Ignore quoted strings and comments when counting exact SSA identifiers.
def asm_ids(line):
    return [t for t in re.findall(r'"(?:\\.|[^"\\])*"|;[^\n]*|%[A-Za-z0-9_]+',line) if t.startswith("%")]
def prune_dead_input(text,kind,loc):
    assert kind in ("Vertex","Fragment") and loc in (3,4)
    lines=text.splitlines()
    ids=[asm_ids(s) for s in lines]
    found=re.findall(rf"^\s*OpDecorate (%[A-Za-z0-9_]+) Location {loc}\s*$",text,re.M)
    assert len(found)==1,"exact_extra_location"
    var=found[0]
    needle=re.escape(var)
    ep=[];defs=[];metadata=[];loads=[];unknown=[]
    for i,s in enumerate(lines):
        if var not in ids[i]:continue
        assert ids[i].count(var)==1,"repeated_var_reference"
        if re.fullmatch(rf'\s*OpEntryPoint {kind} %[A-Za-z0-9_]+ "main"(?: %[A-Za-z0-9_]+)+\s*',s):
            ep.append(i)
        elif re.fullmatch(rf"\s*{needle} = OpVariable %[A-Za-z0-9_]+ Input\s*",s):
            defs.append(i)
        elif re.fullmatch(rf'\s*OpName {needle} "(?:\\.|[^"\\])*"\s*',s) or re.fullmatch(rf"\s*OpDecorate {needle} (?:Location {loc}|Flat)\s*",s):
            metadata.append(i)
        else:
            load=re.fullmatch(rf"\s*(%[A-Za-z0-9_]+) = OpLoad %[A-Za-z0-9_]+ {needle}\s*",s)
            if load:loads.append((i,load.group(1)))
            else:unknown.append(i)
    assert len(ep)==len(defs)==1,"entrypoint_or_definition"
    assert not unknown,"unknown_extra_reference"
    # Remove a direct plain load only if its result has no other reference at all.
    # In particular no stores, arithmetic, access chains, composite ops, debug
    # references or pointer escape are silently accepted.
    for i,result in loads:
        assert [j for j,tokens in enumerate(ids) if result in tokens]==[i],"live_load_result"
        assert ids[i].count(result)==1,"repeated_load_result"
    skip=set(defs+metadata+[i for i,_ in loads])
    output=[]
    for i,s in enumerate(lines):
        if i in skip:continue
        if i==ep[0]:
            s,n=re.subn(rf" {needle}(?=\s|$)","",s)
            assert n==1,"entrypoint_edit"
        output.append(s)
    result="\n".join(output)+"\n"
    assert all(var not in asm_ids(s) for s in output),"remaining_extra_reference"
    return result,{"location":loc,"entrypoint_refs":1,"definitions":1,"metadata":len(metadata),"dead_loads":len(loads),"unknown":0,"live_loads":0}
def prune(stage,src,dst):
    stage_index={"vert":0,"frag":1}[stage]
    text=Path(src).read_text()
    contract(text,stage_index,True)
    loc=(3,4)[stage_index]
    kind=("Vertex","Fragment")[stage_index]
    # Log direct references before any edit; only authored instructions, no private data.
    target=re.findall(rf"^\s*OpDecorate (%[A-Za-z0-9_]+) Location {loc}\s*$",text,re.M)
    assert len(target)==1
    refs=[s.strip() for s in text.splitlines() if target[0] in asm_ids(s)]
    print("VTI_EXTRA_REFS "+json.dumps({"stage":stage,"location":loc,"references":refs},sort_keys=True),flush=True)
    out,proof=prune_dead_input(text,kind,loc)
    # The same original strict contract checks the textual result before assembly;
    # runner then assembles, validates, disassembles and runs the same strict gate.
    contract(out,stage_index,False)
    Path(dst).write_text(out)
    print("VTI_PRUNE_PASS "+json.dumps({"stage":stage,**proof},sort_keys=True),flush=True)
def selftest():
    src='''OpEntryPoint Vertex %main "main" %keep %extra
OpName %extra "extra"
OpDecorate %extra Location 3
%extra = OpVariable %ptr Input
%keep = OpVariable %ptr Input
%extra_suffix = OpLoad %vec %keep
; %extra appears here only in a comment
OpName %keep "%extra"
'''
    clean,p=prune_dead_input(src,"Vertex",3)
    assert p["dead_loads"]==0 and '%extra_suffix = OpLoad %vec %keep' in clean
    assert 'OpName %keep "%extra"' in clean and 'OpEntryPoint Vertex %main "main" %keep' in clean
    dead,p=prune_dead_input(src+'%dead = OpLoad %vec %extra\n',"Vertex",3)
    assert p["dead_loads"]==1 and "%dead" not in dead
    frag=src.replace("Vertex","Fragment").replace("Location 3","Location 4")+"OpDecorate %extra Flat\n"
    _,p=prune_dead_input(frag,"Fragment",4)
    assert p["metadata"]==3
    for suffix,why in (
        ("%dead = OpLoad %vec %extra\nOpStore %keep %dead\n","live_load_result"),
        ("%dead = OpLoad %vec %extra Volatile\n","unknown_extra_reference"),
        ("%alias = OpAccessChain %ptr %extra %index\n","unknown_extra_reference"),
        ("OpDecorate %extra RelaxedPrecision\n","unknown_extra_reference"),
        ('OpEntryPoint Vertex %other "other" %extra\n',"unknown_extra_reference"),
        ("%dead = OpLoad %vec %extra\nOpName %dead \"dead\"\n","live_load_result"),
    ):
        try:prune_dead_input(src+suffix,"Vertex",3)
        except AssertionError as e:assert str(e)==why,(why,str(e))
        else:raise AssertionError("unsafe control admitted")
    print("VTI_PRUNE_SELFTEST_PASS controls=9 accepted=3 rejected=6")
# Read-only bounded consumer census. No semantic-deadness claim follows from it.
def trace_graph(text,loc):
    lines=text.splitlines()
    ids=[asm_ids(s) for s in lines]
    found=re.findall(rf"^\s*OpDecorate (%[A-Za-z0-9_]+) Location {loc}\s*$",text,re.M)
    assert len(found)==1,"trace_location"
    start=found[0]
    defs={}
    for i,s in enumerate(lines):
        m=re.match(r"\s*(%[A-Za-z0-9_]+) = (Op[A-Za-z0-9_]+)\b",s)
        if m:
            assert m.group(1) not in defs,"duplicate_definition"
            defs[m.group(1)]=(i,m.group(2))
    todo=[(start,0)];seen=set();edges=[];blocked=False;local_pointers=set();locals_done=set()
    while todo:
        var,depth=todo.pop(0)
        if var in seen:continue
        if depth>8 or len(seen)>=64:
            blocked=True
            continue
        seen.add(var)
        for i,tokens in enumerate(ids):
            if var not in tokens:continue
            s=lines[i].strip()
            if var in defs and defs[var][0]==i:continue
            m=re.match(r"(?:(%[A-Za-z0-9_]+) = )?(Op[A-Za-z0-9_]+)\b",s)
            if not m:
                blocked=True
                continue
            dst,op=m.groups()
            if len(edges)>=128:
                blocked=True
                break
            edges.append({"depth":depth,"id":var,"opcode":op,"instruction":s})
            if op in ("OpName","OpDecorate","OpEntryPoint"):continue
            if dst:
                todo.append((dst,depth+1))
            elif op=="OpStore":
                # Also show references to the destination pointer, not merely SSA users.
                # This is a census, not a memory/alias proof.
                ptr=tokens[0]
                if len(tokens)!=2 or tokens[1]!=var:
                    blocked=True
                    continue
                local_pointers.add(ptr)
                if ptr not in locals_done:
                    locals_done.add(ptr)
                    todo.append((ptr,depth+1))
            else:
                blocked=True
    return {"location":loc,"visited":len(seen),"edges":edges,"bounded_or_unclassified":blocked,"store_pointers":sorted(local_pointers)}
def trace(stage,src):
    st={"vert":0,"frag":1}[stage]
    text=Path(src).read_text()
    contract(text,st,True)
    report=trace_graph(text,(3,4)[st])
    print("VTI_TRACE "+json.dumps({"stage":stage,**report},sort_keys=True),flush=True)
def admit_candidate(stage,src,dst):
    st={"vert":0,"frag":1}[stage]
    text=Path(src).read_text()
    reflection(text,st)
    m=interface(text,st)
    if m["Input"]==expected(st,False):
        contract(text,st,False)
        Path(dst).write_text(text)
        print(f"VTI_CANDIDATE_PASS stage={stage} method=official_passes",flush=True)
    else:
        # Unchanged proof and rejection semantics; no broadening of manual removal.
        prune(stage,src,dst)
        print(f"VTI_CANDIDATE_PASS stage={stage} method=existing_unused_proof",flush=True)
def trace_selftest():
    text='''OpEntryPoint Vertex %main "main" %extra
OpDecorate %extra Location 3
%extra = OpVariable %ptr Input
%local = OpVariable %localptr Function
%x = OpLoad %vec %extra
%y = OpCompositeExtract %uint %x 0
OpStore %local %y
%z = OpLoad %uint %local
OpStore %out %z
'''
    graph=trace_graph(text,3)
    assert {e["opcode"] for e in graph["edges"]}>={"OpLoad","OpCompositeExtract","OpStore"}
    assert "%local" in graph["store_pointers"] and "%out" in graph["store_pointers"]
    assert any(e["id"]=="%local" and e["opcode"]=="OpLoad" for e in graph["edges"])
    # Prefix and strings are not references; bound stops cycles.
    graph=trace_graph(text+'OpName %local "%extra"\n%extra_suffix = OpLoad %vec %other\n',3)
    assert not any("%extra_suffix" in e["instruction"] for e in graph["edges"])
    text+='OpReturnValue %z\n'
    assert trace_graph(text,3)["bounded_or_unclassified"]
    print("VTI_TRACE_SELFTEST_PASS controls=3")
# Authored fixture only. Fold exactly one typed struct construct/extract group.
# Prior spirv-val establishes SSA validity; this proof rejects all unclassified users.
def fold_composite(text,loc):
    assert loc in (3,4)
    lines=text.splitlines()
    refs=[asm_ids(s) for s in lines]
    defs={}
    for i,s in enumerate(lines):
        m=re.fullmatch(r"\s*(%[A-Za-z0-9_]+) = (Op[A-Za-z0-9_]+)(?: (.*?))?\s*",s)
        if m:
            ident,op,args=m.groups()
            assert ident not in defs,"duplicate_definition"
            defs[ident]=(i,op,(args or "").split())
    def users(ident):
        assert ident in defs,"undefined_id"
        return [i for i,a in enumerate(refs) if ident in a and i!=defs[ident][0]]
    var=re.findall(rf"^\s*OpDecorate (%[A-Za-z0-9_]+) Location {loc}\s*$",text,re.M)
    assert len(var)==1,"extra_location"
    var=var[0]
    assert defs[var][1]=="OpVariable" and defs[var][2][-1]=="Input","extra_storage"
    # Do not depend on friendly type ID names: derive type from the Input pointer.
    ptr=defs[defs[var][2][0]]
    assert ptr[1]=="OpTypePointer" and len(ptr[2])==2 and ptr[2][0]=="Input","pointer_type"
    typ=ptr[2][1]
    load=[key for key,(_,op,a) in defs.items() if op=="OpLoad" and a==[typ,var]]
    assert len(load)==1,"single_plain_load"
    load=load[0]
    li=defs[load][0]
    uses=users(load)
    assert len(uses)==1,"load_use_count"
    ci=uses[0]
    cons=[key for key,(i,op,a) in defs.items() if i==ci and op=="OpCompositeConstruct"]
    assert len(cons)==1,"load_not_struct_construct"
    cons=cons[0]
    struct,*members=defs[cons][2]
    assert defs[struct][1]=="OpTypeStruct","not_struct"
    member_types=defs[struct][2]
    assert len(members)==len(member_types)==loc-1,"struct_arity"
    assert members.count(load)==1,"repeated_extra_member"
    slot=members.index(load)
    assert slot==len(members)-1,"extra_member_slot"
    for member,member_type in zip(members,member_types):
        idx,op,args=defs[member]
        assert op=="OpLoad" and len(args)==2 and args[0]==member_type and idx<ci,"typed_member"
    # Restrict the entire proof to one basic block. No cross-block or call proof.
    def block(i):
        return max((j for j in range(i) if re.search(r" = OpLabel\s*$",lines[j])),default=-1)
    assert block(li)>=0 and block(li)==block(ci),"load_block"
    assert all(block(defs[m][0])==block(ci) for m in members),"member_block"
    edits={}
    extracted=[]
    for ui in users(cons):
        match=re.fullmatch(r"\s*(%[A-Za-z0-9_]+) = OpCompositeExtract (%[A-Za-z0-9_]+) "+re.escape(cons)+r" (\d+)\s*",lines[ui])
        assert match,"unsupported_struct_user"
        out,out_type,index=match.groups();index=int(index)
        assert 0<=index<len(members) and index!=slot,"extra_member_extracted"
        assert out_type==member_types[index],"extract_type"
        assert ci<ui and block(ui)==block(ci),"extract_block"
        edits[ui]=f"         {out} = OpCopyObject {out_type} {members[index]}"
        extracted.append(index)
    assert sorted(extracted)==list(range(slot)),"extract_population"
    # Only the now-unused construct and its direct extracts change. Original
    # zero-use removal guard must independently prove the extra load dead.
    out="\n".join(edits.get(i,s) for i,s in enumerate(lines) if i!=ci)+"\n"
    assert all(cons not in asm_ids(s) for s in out.splitlines()),"construct_survives"
    assert sum(load in asm_ids(s) for s in out.splitlines())==1,"load_survives"
    return out,{"location":loc,"member_count":len(members),"unused_member_index":slot,"extracted_indices":sorted(extracted),"typed_extracts":len(edits)}
def fold(stage,src,dst):
    st={"vert":0,"frag":1}[stage]
    text=Path(src).read_text()
    contract(text,st,True)
    out,proof=fold_composite(text,(3,4)[st])
    # Exactly the existing proof, with no relaxation for live load users.
    clean,removed=prune_dead_input(out,("Vertex","Fragment")[st],(3,4)[st])
    assert removed["dead_loads"]==1
    contract(clean,st,False)
    Path(dst).write_text(clean)
    print("VTI_FOLD_PASS "+json.dumps({"stage":stage,**proof,"zero_use_guard":removed},sort_keys=True),flush=True)
def fold_selftest():
    src='''OpEntryPoint Vertex %main "main" %keep %extra
OpDecorate %extra Location 3
%extra = OpVariable %ptr Input
%ptr = OpTypePointer Input %vec
%pair = OpTypeStruct %grid %vec
%label = OpLabel
%a = OpLoad %grid %keep
%b = OpLoad %vec %extra
%c = OpCompositeConstruct %pair %a %b
%d = OpCompositeExtract %grid %c 0
'''
    out,p=fold_composite(src,3)
    assert p["extracted_indices"]==[0] and "%d = OpCopyObject %grid %a" in out
    assert "%c =" not in out
    out,p=prune_dead_input(out,"Vertex",3)
    assert p["dead_loads"]==1
    for variant,why in (
        (src.replace("%grid %c 0","%vec %c 1"),"extra_member_extracted"),
        (src+"OpStore %local %c\n","unsupported_struct_user"),
        (src+"%z = OpCopyObject %vec %b\n","load_use_count"),
        (src.replace("%grid %c 0","%vec %c 0"),"extract_type"),
        (src.replace("%a %b","%b %a"),"extra_member_slot"),
        (src.replace("%d =","%new_label = OpLabel\n%d ="),"extract_block"),
        (src.replace("%d = OpCompositeExtract %grid %c 0\n",""),"extract_population"),
    ):
        try:fold_composite(variant,3)
        except AssertionError as e:assert str(e)==why,(why,str(e))
        else:raise AssertionError("unsafe fold admitted")
    frag=src.replace("Vertex","Fragment").replace("Location 3","Location 4").replace("%pair = OpTypeStruct %grid %vec","%pair = OpTypeStruct %grid %grid %vec").replace("%c = OpCompositeConstruct %pair %a %b","%e = OpLoad %grid %keep\n%c = OpCompositeConstruct %pair %a %e %b").replace("%d = OpCompositeExtract %grid %c 0","%d = OpCompositeExtract %grid %c 0\n%f = OpCompositeExtract %grid %c 1")
    out,p=fold_composite(frag,4)
    assert p["extracted_indices"]==[0,1] and "%f = OpCopyObject %grid %e" in out
    print("VTI_FOLD_SELFTEST_PASS controls=9 accepted=2 rejected=7")
def reference(mode,i):
    x,y=i%8,i//8
    if 7*(2*x+1)+8*(2*y+1)>=112:return CLEAR
    st=x%2;a,b=ROUTES[mode][2*st:2*st+2]
    def value(r,k):return 31-k if r==1 else k+1
    return tuple(value(a,8*st+k)+32*value(b,8*st+4+k) for k in range(4))
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VTI_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VTI_CAP color=RGBA32_UINT vertex=R16G16_UINT cb_range=80 registers=4 query=0 admitted=1")
    rows={}
    for line in lines:
        if line.startswith("VTI_ROW "):
            m=re.fullmatch(r"VTI_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
            assert m,line
            name,i,raw=m.groups();key=(name,int(i));assert key not in rows
            rows[key]=tuple(int(raw[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==512
    baseline=[reference(0,i) for i in range(64)]
    expected_fields=((0,0),(64,0),(0,64),(48,0),(0,36),(0,100),(0,0),(0,0))
    for mode,name in enumerate(NAMES):
        vals=[rows[name,i] for i in range(64)]
        assert vals==[reference(mode,i) for i in range(64)]
        visible=sum(v!=CLEAR for v in vals)
        delta=[sum(v!=baseline[i] for i,v in enumerate(vals) if i%2==stage) for stage in range(2)]
        route=ROUTES[mode]
        assert visible==28 and delta==[16 if 1 in route[:2] else 0,12 if 1 in route[2:] else 0]
        low=sum((a&31)!=(b&31) for v,w in zip(vals,baseline) for a,b in zip(v,w))
        high=sum((a>>5)!=(b>>5) for v,w in zip(vals,baseline) for a,b in zip(v,w))
        assert (low,high)==expected_fields[mode]
        route_text=",".join(map(str,route))
        exact(f"VTI_CASE name={name} routes={route_text} pixels=64 visible=28 vertex_delta={delta[0]} fragment_delta={delta[1]} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
        if mode>=6:assert vals==baseline
    assert sum(s.startswith("VTI_CASE ") for s in lines)==8
    exact("VTI_PASS cases=8 draws=8 pixels=512 exact_words=2048 vertex_pixels=128 fragment_pixels=96 restored=64 output_guard_bytes=256 cb_bytes=240 cb_tail_guards=96 descriptor_writes=32 registers=4")
    return rows
def compare(lines,ref):
    assert ref["schema"]==1 and ref["run"]==47062701850 and ref["job"]==144101877670 and ref["commit"]=="1e691c574f51a28110374871be14eafb66f24c66"
    assert ref["hashes"]["vti"]=="79357a9b2e04a120555753a3a012fa996ccf695691021942ff50ccbeb0e199da" and set(ref["rows"])==set(NAMES)
    rows=validate(lines)
    for mode,name in enumerate(NAMES):
        raw=ref["rows"][name]
        assert len(raw)==2048 and re.fullmatch(r"[0-9a-f]+",raw)
        for i in range(64):
            expected="".join(f"{w:08x}" for w in reference(mode,i))
            actual="".join(f"{w:08x}" for w in rows[name,i])
            assert raw[32*i:32*(i+1)]==expected==actual,(name,i)
    print("VTI_COMPARISON "+json.dumps({"status":"EXACT","positions":512,"exact_words":2048,"reference_run":47062701850},sort_keys=True))
def verify_proof(ref_path,*paths):
    ref=json.loads(Path(ref_path).read_text())
    assert ref["run"]==47062701850 and ref["commit"]=="1e691c574f51a28110374871be14eafb66f24c66" and ref["proof"]["controls"]==21
    assert len(paths)==5
    for i in range(2):
        records=[json.loads(s[len("VTI_FOLD_PASS "):]) for s in Path(paths[i]).read_text().splitlines() if s.startswith("VTI_FOLD_PASS ")]
        assert records==[ref["proof"]["folds"][i]]
    for p,expected in zip(paths[2:],["VTI_PRUNE_SELFTEST_PASS controls=9 accepted=3 rejected=6","VTI_TRACE_SELFTEST_PASS controls=3","VTI_FOLD_SELFTEST_PASS controls=9 accepted=2 rejected=7"]):
        assert Path(p).read_text().splitlines().count(expected)==1
    print("VTI_PROOF_PARITY_PASS folds=2 controls=21 reference_run=47062701850")
if __name__=="__main__":
    if sys.argv[1]=="proof":verify_proof(*sys.argv[2:])
    elif sys.argv[1]=="layout":layout(sys.argv[2:])
    elif sys.argv[1]=="diagnose":diagnose(sys.argv[2:])
    elif sys.argv[1]=="selftest":selftest()
    elif sys.argv[1]=="prune":prune(*sys.argv[2:])
    elif sys.argv[1]=="trace":trace(*sys.argv[2:])
    elif sys.argv[1]=="trace-selftest":trace_selftest()
    elif sys.argv[1]=="admit-candidate":admit_candidate(*sys.argv[2:])
    elif sys.argv[1]=="fold":fold(*sys.argv[2:])
    elif sys.argv[1]=="fold-selftest":fold_selftest()
    else:
        compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text()))

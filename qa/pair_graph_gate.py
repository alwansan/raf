"""Fail-closed binary witness for scalar, direct-load 2D texture/sampler pairs.

Only accepts one compute entry, separate scalar image/sampler descriptors,
OpLoad -> OpSampledImage -> OpImageSampleExplicitLod. No claim for arbitrary
SPIR-V (arrays, pointer aliases, calls, combined images, indirect control).
Expected set/binding pairs must come from a separately proven source contract,
never from OpName. Run spirv-val separately before invoking this checker.
"""
import argparse,collections,json,struct
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode

def graph(data):
    h,ins=decode(data)
    require(0<h[3]<=1000000,"bounded IDs")
    def op(i):return i[0]&65535
    def get(code):return [i for i in ins if op(i)==code]
    entries=get(15)
    require(len(entries)==1 and len(entries[0])>=4 and entries[0][1]==5,"single compute entry")
    # Functions/calls/indirect loads are outside this narrow contract.
    require(len(get(54))==1 and not get(57),"one function no calls")
    types={}
    for code in (25,26,27,32):
        for i in get(code):
            require(len(i)>=2 and 0<i[1]<h[3] and i[1] not in types,"type ID")
            types[i[1]]=i
    dec=collections.defaultdict(dict)
    for i in get(71):
        if len(i)>=3 and i[2] in (33,34):
            require(len(i)==4 and i[2] not in dec[i[1]],"unique decoration")
            dec[i[1]][i[2]]=i[3]
    variables={}
    for i in get(59):
        require(len(i)>=4 and i[2] not in variables,"variable ID")
        variables[i[2]]=i
    require(all(i in variables and set(v)=={33,34} for i,v in dec.items()),"complete direct decorations")
    require(len({(v[34],v[33]) for v in dec.values()})==len(dec),"unique descriptor slots")
    sampled={}
    for ident,i in variables.items():
        if i[3]!=0:continue
        require(ident in dec and i[1] in types,"direct UniformConstant descriptor")
        ptr=types[i[1]]
        require(op(ptr)==32 and len(ptr)==4 and ptr[2]==0 and ptr[3] in types,"scalar pointer")
        target=types[ptr[3]]
        if op(target)==25:
            require(len(target)>=9 and target[3]==1 and target[5:8]==[0,0,1],"scalar nonarray 2D sampled image")
            kind="image"
        elif op(target)==26:
            require(len(target)==2,"sampler type")
            kind="sampler"
        else:raise ValueError("unsupported UniformConstant descriptor")
        sampled[ident]=(kind,(dec[ident][34],dec[ident][33]),ptr[3])
    require(sampled,"sampled descriptors")
    loads={}
    for i in get(61):
        require(len(i)>=4 and i[2] not in loads,"unique load")
        loads[i[2]]=i
    pairs={};used=set()
    for i in get(86):
        require(len(i)==5 and i[2] not in pairs,"sampled image operands")
        require(i[3] in loads and i[4] in loads,"direct sampled image loads")
        a,b=loads[i[3]],loads[i[4]]
        require(a[3] in sampled and b[3] in sampled,"direct descriptor pointers")
        image,sampler=sampled[a[3]],sampled[b[3]]
        require(image[0]=="image" and sampler[0]=="sampler","typed association")
        require(a[1]==image[2] and b[1]==sampler[2],"load types")
        require(i[1] in types and op(types[i[1]])==27 and types[i[1]][2:]==[image[2]],"combined result type")
        pairs[i[2]]=image[1]+sampler[1];used.update((a[3],b[3]))
    require(pairs and used==set(sampled),"no unused or unresolved sampled descriptors")
    # 87-97 are ordinary sample/fetch/gather operations, not supported here
    # except the explicit-LOD instruction. Other image instructions are not
    # evaluated; this is a pair witness, not a general semantic validator.
    require(not any(get(code) for code in range(87,98) if code!=88),"unsupported sample opcode")
    actual=[]
    for i in get(88):
        require(len(i)>=6 and i[3] in pairs,"direct explicit LOD sample")
        actual.append(pairs[i[3]])
    require(len(actual)==len(pairs) and set(i[3] for i in get(88))==set(pairs),"one sample per pair result")
    return collections.Counter(actual)

def admit(data,wanted):
    require(type(wanted) is list and wanted and len(wanted)<=128,"expected pair rows")
    require(all(type(r) is list and len(r)==4 and all(type(v) is int and 0<=v<=65535 for v in r) for r in wanted),"expected typed slots")
    actual=graph(data)
    require(actual==collections.Counter(tuple(r) for r in wanted),"pair graph mismatch")
    return [list(p) for p,n in sorted(actual.items()) for _ in range(n)]

def controls(root):
    expected=[[0,8,0,13],[0,9,0,14]]
    accepted={}
    for stem in ("dual-a","dual-b","pair-correct","pair-restored"):
        data=(root/(stem+".spv")).read_bytes()
        accepted[stem]=admit(data,expected)
        print("PAIR_GATE_ACCEPT "+json.dumps({"module":stem,"pairs":accepted[stem]},sort_keys=True))
    cross=(root/"pair-crossed.spv").read_bytes()
    correct=(root/"pair-correct.spv").read_bytes()
    require(graph(cross)==collections.Counter({(0,8,0,14):1,(0,9,0,13):1}),"actual crossed graph")
    h,ins=decode(correct)
    def mutate(code,fn):
        out=[];done=False
        for i in ins:
            if not done and (i[0]&65535)==code:
                out.append(fn(i[:]));done=True
            else:out.append(i)
        require(done,"mutation anchor")
        return encode(h,out)
    # Controls 1-4 are valid modules plus bad pair contracts; the remaining
    # byte mutations test parser failure, not legal runtime SPIR-V.
    bad=[
        ("actual_crossed",cross,expected),
        ("missing_pair",correct,expected[:1]),
        ("duplicate_pair",correct,[expected[0],expected[0]]),
        ("wrong_set",correct,[[1,8,0,13],expected[1]]),
        ("truncated",correct[:-1],expected),
        ("wrong_magic",b"\0\0\0\0"+correct[4:],expected),
        ("sample_pointer_unresolved",mutate(86,lambda i:i[:3]+[h[3]]+i[4:]),expected),
        ("implicit_lod_unsupported",mutate(88,lambda i:[(i[0]&0xffff0000)|87]+i[1:]),expected),
    ]
    rejected={}
    for label,data,want in bad:
        try:admit(data,want)
        except ValueError as e:
            rejected[label]=str(e)
            print("PAIR_GATE_REJECT "+json.dumps({"control":label,"reason":str(e),"dispatch":False},sort_keys=True))
        else:raise ValueError("unexpectedly admitted "+label)
    require(len(rejected)==8,"control census")
    (root/"pair-gate-receipt.json").write_text(json.dumps({"accepted":accepted,"rejected":rejected,"scope":"authored direct-load scalar pair witness","guest":False,"admission":False},indent=2)+"\n")
    print("PAIR_GATE_PASS accepted=4 rejected=8 dispatches=0 admission=false")

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="mode",required=True)
    a=sub.add_parser("check")
    a.add_argument("module",type=Path);a.add_argument("expected",type=Path)
    b=sub.add_parser("controls");b.add_argument("root",type=Path)
    args=p.parse_args()
    if args.mode=="check":
        print(json.dumps({"pairs":admit(args.module.read_bytes(),json.loads(args.expected.read_text())),"scope":"direct scalar pair witness"},sort_keys=True))
    else:controls(args.root)

if __name__=="__main__":main()

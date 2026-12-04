#!/usr/bin/env python3
"""Independent source-free test of GT literal candidate scanner.
Scanner excerpts: 08e17e8bd76c2eb7603c46fd8e3b9950bae95be1.
Transfer path/need excerpts: 390fd3c4b44b313226d8a317ccbe18bd675c1f2e.
Only authored fixtures and a regular-file opener stub; not original closure.
"""
import hashlib,re,tempfile,itertools,json,sys
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
from types import SimpleNamespace
N=9
def need(ok,code):
    if not ok:raise ValueError(code)

def path(value):
    need(type(value) is str and value.startswith("Assets/") and "\\" not in value
         and "\x00" not in value and all(p not in ("",".","..") for p in value.split("/")),"transfer_path")
    return PurePosixPath(value)
plan=SimpleNamespace(N=N,need=need,path=path)
def regular_open(p):
    assert p.is_file() and not p.is_symlink()
    return p.open('rb'),p.stat().st_size
pixels=SimpleNamespace(regular_open=regular_open)
CHUNK=2*1024**2
MAX_PATTERN=4096
MAX_TOTAL=24*1024**3
ENCODINGS=("utf-8","utf-16-le","utf-16-be")

def patterns(owners):
    """Index exact original full/relative paths, basenames and Resources keys."""
    plan.need(len(owners)==plan.N,"path_owner_count")
    rows=defaultdict(set)
    seen=set()
    for g,meta in sorted(owners.items()):
        p=plan.path(meta)
        plan.need(p.name.endswith(".png.meta") and meta not in seen,"path_owner")
        seen.add(meta)
        rel=meta[:-5]
        q=PurePosixPath(rel)
        variants={("full_path",rel),("relative_path","/".join(q.parts[1:])),("basename",q.name)}
        for i,part in enumerate(q.parts[:-1]):
            if part=="Resources":
                key="/".join(q.parts[i+1:])
                variants.add(("resources_key",key[:-4]))
        for category,s in variants:
            plan.need(bool(s) and "\x00" not in s,"empty_path_pattern")
            for sep in ("/","\\"):
                value=s.replace("/",sep)
                for encoding in ENCODINGS:
                    b=value.encode(encoding)
                    plan.need(0<len(b)<=MAX_PATTERN,"path_pattern_bound")
                    # Exact case-sensitive Unicode; additionally ASCII-only case fold.
                    rows[(b.lower(),encoding,category)].add(rel)
    plan.need(0<len(rows)<=plan.N*4*2*3,"path_pattern_population")
    return rows

def scan_file(p,pin,compiled,owners,chunk=CHUNK):
    plan.need(type(chunk) is int and chunk>0,"chunk")
    width=max(len(k[0]) for k in compiled)
    carry=b"";digest=hashlib.sha256();total=0
    counts=Counter();targets=set()
    stream,size=pixels.regular_open(p)
    plan.need(size==pin[0],"path_scan_size")
    def consume(data,limit):
        # bytes.lower folds ASCII only. Non-ASCII case variants are not covered.
        data=data.lower()
        for (needle,encoding,category),rels in compiled.items():
            cursor=0
            while True:
                i=data.find(needle,cursor)
                if i<0 or i>=limit:break
                # An ambiguous basename/key is not evidence of which owner was used.
                kind="self_only" if rels<=owners else "other_or_ambiguous"
                counts[(category,encoding,kind)]+=1
                targets.update(rels-owners)
                cursor=i+1
    with stream:
        while True:
            b=stream.read(chunk)
            if not b:break
            total+=len(b);digest.update(b)
            data=carry+b;limit=max(0,len(data)-width+1)
            consume(data,limit);carry=data[limit:]
    consume(carry,len(carry))
    plan.need(total==pin[0] and digest.hexdigest()==pin[1],"path_scan_digest")
    return counts,targets

# Full-buffer independent oracle: all offsets, not carry windows or find loop.
def oracle(raw,compiled,own):
    data=raw.lower();counts=Counter();targets=set()
    for (needle,encoding,category),rels in compiled.items():
        n=sum(data.startswith(needle,i) for i in range(len(data)-len(needle)+1))
        if n:
            kind='self_only' if rels<=own else 'other_or_ambiguous'
            counts[(category,encoding,kind)]+=n
            targets.update(rels-own)
    return counts,targets

def main():
    owners={f'{i:032x}':f'Assets/Tex/Array{i}.png.meta' for i in range(1,10)}
    owners[f'{1:032x}']='Assets/Resources/A/Array1.png.meta'
    owners[f'{2:032x}']='Assets/Other/Array1.png.meta'
    owners[f'{3:032x}']='Assets/Tex/\u0141.png.meta'
    compiled=patterns(owners)
    cases=0;hits=0;alias=[];rejected=0
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture'
        def read(raw,own,chunk,pin=None):
            p.write_bytes(raw)
            return scan_file(p,pin or [len(raw),hashlib.sha256(raw).hexdigest()],compiled,own,chunk)
        fixtures=[]
        for enc,sep in itertools.product(ENCODINGS,('/', '\\')):
            text=sep.join(('Assets','Resources','A','Array1.png'))
            fixtures.append((text.upper()+text+sep.join(('A','Array1'))+'Array1.png').encode(enc))
        fixtures += [b'\xffArray1.pngArray1.png\x00', 'Assets/Tex/\u0141.png'.encode('utf-16-le'), b'\xff\x00']
        for raw,lead,own in itertools.product(fixtures,range(8),(set(),{'Assets/Resources/A/Array1.png'})):
            data=b'\xff'*lead+raw+b'\xff'*3
            want=oracle(data,compiled,own)
            for chunk in (1,2,3,5,7,13,31,64,127):
                got=read(data,own,chunk)
                assert got==want,(lead,chunk,got,want)
                hits+=sum(got[0].values());cases+=1
        # Distinct Unicode code points: U+0141 and U+0161 have different
        # Unicode lowercase forms, but the low byte 0x41 folds to 0x61.
        original='Assets/Tex/\u0141.png'
        different='Assets/Tex/\u0161.png'
        assert original.lower()!=different.lower()
        for enc in ENCODINGS:
            raw=different.encode(enc)
            count,_=read(raw,set(),3)
            observed=count[('full_path',enc,'other_or_ambiguous')]
            collision=original.encode(enc).lower()==raw.lower()
            assert observed==int(collision)
            alias.append({'encoding':enc,'bytefold_collision':collision,'literal_full_path_candidates':observed})
        for chunk,pin,reason in ((0,None,'chunk'),(3,[2,'0'*64],'path_scan_size'),(3,[1,'0'*64],'path_scan_digest')):
            try:read(b'x',set(),chunk,pin)
            except ValueError as e:assert str(e)==reason;rejected+=1
            else:raise AssertionError(reason)
    print(json.dumps({'python':sys.version.split()[0],'stream_cases':cases,'matched_candidate_occurrences':hits,'negative_controls':rejected,'unicode_alias':alias,'literal_candidates_only':True,'original_source':False,'runtime_semantic_closure':False},sort_keys=True))
if __name__=='__main__':main()

"""Authored-only independent byte-window oracle for exact GT scanner fragments."""
import hashlib,re,uuid,tempfile,random,json,types
from pathlib import Path
from collections import Counter

def need(ok,reason):
    if not ok:raise ValueError(reason)

CHUNK=2*1024**2
TEXT_CAP=32*1024**2
pixels=types.SimpleNamespace(regular_open=lambda p:(p.open('rb'),p.stat().st_size))

def patterns(guids):
    need(len(guids)==len(set(guids)) and 0<len(guids)<=64 and all(re.fullmatch("[0-9a-f]{32}",g) for g in guids),"guid_population")
    ascii={g.encode():g for g in guids};binary={}
    for g in guids:
        v=bytes.fromhex(g)
        # Common serialized byte orders only. Do not claim an exhaustive binary parser.
        for b in {v,uuid.UUID(hex=g).bytes_le,b"".join(v[i:i+4][::-1] for i in range(0,16,4))}:
            need(b not in binary or binary[b]==g,"ambiguous_binary_pattern")
            binary[b]=g
    return ascii,binary

def count_window(data,limit,patterns):
    result=Counter()
    for pat,g in patterns.items():
        off=0
        while True:
            pos=data.find(pat,off)
            if pos<0 or pos>=limit:break
            result[g]+=1;off=pos+1
    return result

def read_matches(path,expected,ascii,binary):
    # Keep 31 trailing bytes between chunks. Count each start position once.
    ac=Counter();bc=Counter();digest=hashlib.sha256();carry=b"";pieces=[];total=0
    stream,size=pixels.regular_open(path)
    need(size==expected[0],"file_size_drift")
    with stream:
        while True:
            chunk=stream.read(CHUNK)
            if not chunk:break
            total+=len(chunk);digest.update(chunk)
            if size<=TEXT_CAP:pieces.append(chunk)
            data=carry+chunk;limit=max(0,len(data)-31)
            ac.update(count_window(data.lower(),limit,ascii))
            bc.update(count_window(data,limit,binary))
            carry=data[limit:]
    ac.update(count_window(carry.lower(),len(carry),ascii));bc.update(count_window(carry,len(carry),binary))
    need(total==size and digest.hexdigest()==expected[1],"file_digest_drift")
    return ac,bc,b"".join(pieces) if ac and size<=TEXT_CAP else None

def oracle(data,pats):
    out=Counter()
    for pos in range(len(data)):
        for pat,g in pats.items():
            if data[pos:pos+len(pat)]==pat:out[g]+=1
    return out

def main():
    global CHUNK,TEXT_CAP
    rng=random.Random(120426)
    guids=['0123456789abcdef0011223344556677','fedcba9876543210aabbccddeeff0011','a'*32]
    ap,bp=patterns(guids)
    tests=0;max_extent=0;occurrences=0
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'authored.bin'
        for chunk in range(1,97):
            CHUNK=chunk
            for lead in range(0,36):
                data=bytes(rng.randrange(256) for _ in range(lead))+guids[0].upper().encode()+b'!'+guids[1].encode()+b'@'+b'A'*39+b'#'+b'\xaa'*20+b''.join(bp)+b'\x00'+guids[0].encode()
                p.write_bytes(data);pin=(len(data),hashlib.sha256(data).hexdigest());want_a=oracle(data.lower(),ap);want_b=oracle(data,bp)
                for cap in (0,len(data)):
                    TEXT_CAP=cap
                    a,b,raw=read_matches(p,pin,ap,bp)
                    assert a==want_a and b==want_b and raw==(data if cap>=len(data) and want_a else None),(chunk,lead,cap)
                    tests+=1;occurrences+=sum(a.values())+sum(b.values());max_extent=max(max_extent,len(data))
        negative=0
        for invalid,want in [((pin[0]+1,pin[1]),'file_size_drift'),((pin[0], '0'*64),'file_digest_drift')]:
            try:read_matches(p,invalid,ap,bp);raise AssertionError('accepted wrong pin')
            except ValueError as e:assert str(e)==want;negative+=1
        for bad in ([],[guids[0],guids[0]],['G'*32],['0'*31]):
            try:patterns(bad);raise AssertionError('accepted invalid population')
            except ValueError as e:assert str(e)=='guid_population';negative+=1
        q=bytes.fromhex(guids[0]);rev=b''.join(q[i:i+4][::-1] for i in range(0,16,4)).hex()
        try:patterns([guids[0],rev]);raise AssertionError('accepted ambiguous binary encoding')
        except ValueError as e:assert str(e)=='ambiguous_binary_pattern';negative+=1
    print(json.dumps(dict(positive=tests,negative=negative,total=tests+negative,occurrences=occurrences,max_extent=max_extent,chunk_range=[1,96],lead_range=[0,35],binary_patterns=len(bp),fragment_sha256=hashlib.sha256(Path(__file__).read_text().split('def patterns(',1)[1].split('def oracle(',1)[0].join(['def patterns(','']).encode()).hexdigest()),sort_keys=True))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Source-free independent pointer offset fixture oracle.

Exact function excerpts assembled from pinned GT blobs:
B46 26e2a4166fda46bbfee6d413376c0aa021589aa3;
rewriter 9bb51d708a550aa79f1009170dd70af99df6408f;
transfer plan 390fd3c4b44b313226d8a317ccbe18bd675c1f2e.
No original resources. The independently generated expected bytes test the
excerpted algorithm, not Unity import, general B46 admission or full census.
"""
import itertools
import json
import re
from pathlib import PurePosixPath
from types import SimpleNamespace

HEADER=re.compile(r"(?m)^---[ \t]+!u!(\d+)[ \t]+&(-?\d+)(?:[ \t]+stripped)?[ \t]*$")
TEXENV=re.compile(r"(?m)^    m_TexEnvs:[ \t]*(\[\]|\{\})?[ \t]*$")
SLOT=re.compile(r"(?m)^    - [^:\r\n]+:[ \t]*$")
SLOT_MAPPING=re.compile(r"(?m)^      [^:\r\n{}]+:[ \t]*$")
TEX=re.compile(r"(?m)^        m_Texture:[ \t]*(\{[^\r\n{}]*\})[ \t]*$")
NEXT=re.compile(r"(?m)^    m_[A-Za-z][A-Za-z0-9_]*:")
TEXT_LIMIT=4*1024*1024

class GuardError(ValueError): pass
def fail(code): raise GuardError(code)

def pointer(raw):
    if not raw.startswith("{") or not raw.endswith("}"): fail("bad_texture_pointer")
    fields={}
    for p in raw[1:-1].split(","):
        pair=p.strip().split(":",1)
        if len(pair)!=2 or pair[0].strip() in fields: fail("bad_texture_pointer")
        fields[pair[0].strip()]=pair[1].strip()
    if set(fields) not in ({"fileID"},{"fileID","guid","type"}): fail("bad_texture_pointer")
    if not re.fullmatch(r"-?\d+",fields["fileID"]): fail("bad_texture_pointer")
    fid=int(fields["fileID"])
    if fid<=-(2**63) or fid>=2**63: fail("bad_texture_pointer")
    if "guid" not in fields: return fid,None,None
    if not re.fullmatch("[a-fA-F0-9]{32}",fields["guid"]) or not re.fullmatch(r"\d+",fields["type"]):
        fail("bad_texture_pointer")
    kind=int(fields["type"])
    if kind>3: fail("bad_texture_pointer")
    return fid,fields["guid"].lower(),kind

def material_docs(source):
    heads=list(HEADER.finditer(source))
    if not heads: fail("missing_yaml_headers")
    result=[]; local={}
    for i,h in enumerate(heads):
        cls,fid=int(h[1]),int(h[2])
        if fid==0 or fid in local: fail("duplicate_or_zero_object_id")
        local[fid]=cls
        if cls==21: result.append(source[h.end():heads[i+1].start() if i+1<len(heads) else len(source)])
    if not result: fail("missing_material_records")
    return result,local

def texenv(doc):
    if len(re.findall(r"(?m)^  m_SavedProperties:[ \t]*$",doc))!=1: fail("invalid_saved_properties")
    matches=list(TEXENV.finditer(doc))
    if len(matches)!=1: fail("missing_or_duplicate_texenv")
    m=matches[0]
    next_field=NEXT.search(doc,m.end())
    region=doc[m.end():next_field.start() if next_field else len(doc)]
    # An explicit empty array cannot have nested slot data; accepting such
    # malformed YAML silently hides broken material-to-texture references.
    if m[1] in ("[]", "{}"):
        if region.strip(): fail("unexpected_texenv_content")
        return []
    sequence_slots=list(SLOT.finditer(region))
    mapping_slots=list(SLOT_MAPPING.finditer(region))
    # AssetRipper may preserve native Unity m_TexEnvs as a YAML mapping
    # rather than Unity's sequence-of-single-key-maps. Both are genuine;
    # reject mixed or malformed layouts instead of assuming absent textures.
    if sequence_slots and mapping_slots: fail("mixed_texenv_slot_encodings")
    slots=sequence_slots if sequence_slots else mapping_slots
    if not slots: fail("empty_or_unrecognized_texenv")
    if region[:slots[0].start()].strip(): fail("unrecognized_texenv_prefix")
    result=[]
    for i,slot in enumerate(slots):
        end=slots[i+1].start() if i+1<len(slots) else len(region)
        refs=TEX.findall(region[slot.end():end])
        if len(refs)!=1: fail("missing_or_duplicate_texture_pointer")
        result.append(pointer(refs[0]))
    if len(TEX.findall(region))!=len(result): fail("orphan_texture_pointer")
    return result


reg=SimpleNamespace(**{k:globals()[k] for k in ['HEADER','TEXENV','TEX','NEXT','TEXT_LIMIT','pointer','material_docs','texenv']})

N=9
FID=18700000
GUID=re.compile(r"[0-9a-f]{32}\Z")
def need(ok,code):
    if not ok:raise ValueError(code)

def path(value):
    need(type(value) is str and value.startswith("Assets/") and "\\" not in value
         and "\x00" not in value and all(p not in ("",".","..") for p in value.split("/")),"transfer_path")
    return PurePosixPath(value)


plan=SimpleNamespace(N=N,FID=FID,GUID=GUID,need=need,path=path)

TYPE=re.compile(r"(?:\{|,)[ \t]*type[ \t]*:[ \t]*([23])[ \t]*(?=,|\})")

def normalized(raw):
    plan.need(type(raw) is bytes and 0<len(raw)<=reg.TEXT_LIMIT and b"\x00" not in raw,"material_extent")
    bom=raw.startswith(b"\xef\xbb\xbf")
    text=raw.decode("utf-8-sig")
    crlf="\r\n" in text
    if crlf:
        text=text.replace("\r\n","\n")
        plan.need("\r" not in text and text.count("\n")==raw.count(b"\r\n"),"material_line_endings")
    else:plan.need("\r" not in text,"material_line_endings")
    return text,bom,crlf

def rebuild(text,bom,crlf):
    return (b"\xef\xbb\xbf" if bom else b"")+(text.replace("\n","\r\n") if crlf else text).encode("utf-8")

def rewrite(raw,rel,expected,guids):
    plan.need(plan.path(rel).suffix.lower()==".mat","material_path")
    target=set(guids)
    plan.need(len(target)==plan.N and len(guids)==plan.N and all(type(g) is str and plan.GUID.fullmatch(g) for g in target),"material_guid_scope")
    wanted={}
    for row in expected:
        plan.need(type(row) in (list,tuple) and len(row)==6,"material_slot_shape")
        p,d,j,fid,g,kind=row
        plan.need(p==rel and type(d) is int and d>=0 and type(j) is int and j>=0 and type(fid) is int
                  and fid==plan.FID and g in target and type(kind) is int and kind in (2,3),"material_slot_identity")
        plan.need((d,j) not in wanted,"material_slot_duplicate")
        wanted[(d,j)]=(fid,g,kind)
    plan.need(wanted,"material_empty_scope")
    text,bom,crlf=normalized(raw)
    plan.need(rebuild(text,bom,crlf)==raw,"material_roundtrip")
    docs,local=reg.material_docs(text)
    heads=list(reg.HEADER.finditer(text))
    offsets=[h.end() for h in heads if int(h[1])==21]
    plan.need(len(offsets)==len(docs),"material_doc_offsets")
    actual={};changes=[];expected_after=[]
    for di,(doc,offset) in enumerate(zip(docs,offsets,strict=True)):
        parsed=reg.texenv(doc)
        m=reg.TEXENV.search(doc)
        next_field=reg.NEXT.search(doc,m.end())
        region=doc[m.end():next_field.start() if next_field else len(doc)]
        pointers=list(reg.TEX.finditer(region))
        plan.need(len(pointers)==len(parsed),"material_pointer_offsets")
        after=list(parsed)
        for j,(p,ptr) in enumerate(zip(pointers,parsed,strict=True)):
            plan.need(reg.pointer(p[1])==ptr,"material_pointer_order")
            fid,g,kind=ptr
            if g not in target:continue
            plan.need(ptr==(plan.FID,g,kind) and kind in (2,3),"material_target_pointer")
            actual[(di,j)]=ptr
            if kind==3:
                hit=list(TYPE.finditer(p[1]))
                plan.need(len(hit)==1 and hit[0][1]=="3","material_type_token")
                pos=offset+m.end()+p.start(1)+hit[0].start(1)
                plan.need(text[pos]=="3","material_type_offset")
                changes.append(pos);after[j]=(fid,g,2)
        expected_after.append(after)
    plan.need(actual==wanted,"material_exact_scope")
    plan.need(len(set(changes))==len(changes),"material_edit_overlap")
    buf=list(text)
    for pos in changes:buf[pos]="2"
    result=rebuild("".join(buf),bom,crlf)
    plan.need(len(result)==len(raw) and sum(a!=b for a,b in zip(raw,result))==len(changes),"material_byte_delta")
    newdocs,newlocal=reg.material_docs("".join(buf))
    plan.need(local==newlocal and [reg.texenv(d) for d in newdocs]==expected_after,"material_after_graph")
    return result,len(changes)


# Independent fixture oracle: generate before and expected-after from semantic
# rows, not parsed offsets or replacement regex.
GUIDS=[f'{0xabc000+i:032x}' for i in range(9)]
OTHER='f'*32
REL='Assets/Test.mat'

def fixture(nl,bom,order,layout,unicode,case,kind_mode,tail,spaces):
    word='\u0627\u0644\u0648\u0627\u0646\U0001f308\u00e9' if unicode else 'ascii'
    head=f'%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!28 &2800000\nTexture2D:\n  m_Name: {word} 3\n'
    before=[head];after=[head];rows=[]
    for di in range(3):
        h=f'--- !u!21 &{2100000+di}\nMaterial:\n  m_Name: {word} {di}\n  m_SavedProperties:\n    m_TexEnvs:\n'
        before.append(h);after.append(h)
        prefix='    - ' if layout[di]==0 else '      '
        for si in range(11 if di==0 else 10):
            is_target=si!=0
            g=GUIDS[(di*10+si-1)%9] if is_target else OTHER
            fid=18700000 if is_target else 2800000
            kind=(2 if kind_mode==0 else 3 if kind_mode==1 else 2+(di+si)%2) if is_target else 3
            name=f'_Slot{si}{word}'
            if case:g=g.upper()
            def line(k):
                vals={'fileID':str(fid),'guid':g,'type':str(k)}
                return prefix+name+':\n        m_Texture: {'+(',\t' if spaces else ', ').join(x+(' :\t' if spaces else ': ')+vals[x] for x in order)+'}\n'
            before.append(line(kind));after.append(line(2 if is_target else kind))
            if is_target:rows.append((REL,di,si,fid,g.lower(),kind))
        suffix='    m_Floats: []\n  unrelated: 3\n'
        if di!=2:suffix+=f'--- !u!114 &{11400000+di}\nMonoBehaviour:\n  m_Name: {word} 3\n'
        before.append(suffix);after.append(suffix)
    if not tail:before[-1]=before[-1].rstrip('\n');after[-1]=after[-1].rstrip('\n')
    def enc(parts):return (b'\xef\xbb\xbf' if bom else b'')+''.join(parts).replace('\n',nl).encode('utf-8')
    return enc(before),enc(after),rows

def main():
    positives=0;edits=0
    for opts in itertools.product(('\n','\r\n'),(False,True),itertools.permutations(('fileID','guid','type')),((0,1,0),(1,0,1)),(False,True),(False,True),range(3),(False,True),(False,True)):
        raw,want,rows=fixture(*opts)
        result,n=rewrite(raw,REL,rows,GUIDS)
        assert len(rows)==28 and result==want and n==sum(r[-1]==3 for r in rows)
        assert sum(a!=b for a,b in zip(raw,result))==n
        positives+=1;edits+=n
    raw,want,rows=fixture('\n',False,('fileID','guid','type'),(0,1,0),True,False,1,True,False)
    bad=[(raw,rows[:-1],'material_exact_scope'),(raw,rows+[rows[0]],'material_slot_duplicate'),(raw,[(r[0],r[1],r[2],r[3],r[4],2) if i==0 else r for i,r in enumerate(rows)],'material_exact_scope'),(raw.replace(b'\n',b'\r\n',1),rows,'material_line_endings'),(raw.replace(b'type: 3}',b'type: 03}',2),rows,'material_type_token'),(raw.replace(b'&2100001',b'&2100000'),rows,'duplicate_or_zero_object_id')]
    for data,scope,reason in bad:
        try:rewrite(data,REL,scope,GUIDS)
        except ValueError as e:assert str(e)==reason,(reason,str(e))
        else:raise AssertionError(reason)
    # The rewriter does not detect a target outside TexEnv; the full consumer
    # census is essential. Never interpret this helper as full closure.
    hidden=f'  hiddenRef: {{fileID: 18700000, guid: {GUIDS[0]}, type: 3}}\n'.encode()
    raw2=raw+hidden;result,n=rewrite(raw2,REL,rows,GUIDS)
    assert result==want+hidden and n==28
    print(json.dumps({'positive_cases':positives,'rejection_controls':len(bad),'exact_type_byte_edits':edits,'outside_texenv_preserved_requires_census':True,'original_source':False,'unity':False,'transfer':False,'game_runtime':False},sort_keys=True))

if __name__=='__main__':main()

"""Plan byte-exact Material TexEnv type 3 -> 2 changes for authenticated array slots.

Uses the existing strict B46 reader and the exact per-material/doc/slot census.
No global GUID replacement, no rewrite of unrelated fields, no filesystem writes.
Caller must still require real same-instance binary and Unity binding evidence.
"""
from collections import defaultdict
import re
import unittest
from scripts import verify_exported_material_texture_links as reg
from tools.gt_full_b46_native_arrays import transfer_plan as plan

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

def rewrite_materials(materials,slots,guids):
    by_path=defaultdict(list)
    for row in slots:by_path[row[0]].append(row)
    plan.need(len(slots)==plan.SLOTS and set(by_path)==set(materials),"material_population")
    result={};edits=0
    for p in sorted(materials):
        new,n=rewrite(materials[p],p,by_path[p],guids)
        result[p]=new;edits+=n
    plan.need(edits==sum(r[-1]==3 for r in slots),"material_edit_population")
    return result,edits

class Controls(unittest.TestCase):
    G=[format(i,"032x") for i in range(1,10)]
    O="a"*32
    P="Assets/example.mat"
    def material(self,mapping=False,kind=3):
        prefix="      " if mapping else "    - "
        return ("%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n"+
            prefix+"_Array:\n        m_Texture: {fileID: 18700000, guid: "+self.G[0]+", type: "+str(kind)+"}\n"+
            prefix+"_Other:\n        m_Texture: {fileID: 2800000, guid: "+self.O+", type: 3}\n"+
            "    m_Floats: []\n  unrelated: 3\n").encode()
    def rows(self,kind=3):return [(self.P,0,0,18700000,self.G[0],kind)]
    def test_sequence_exact_byte(self):
        raw=self.material();new,n=rewrite(raw,self.P,self.rows(),self.G)
        self.assertEqual(n,1);self.assertEqual(new,raw.replace((self.G[0]+", type: 3").encode(),(self.G[0]+", type: 2").encode()))
    def test_mapping_exact_byte(self):
        raw=self.material(True);new,n=rewrite(raw,self.P,self.rows(),self.G)
        self.assertEqual(n,1);self.assertEqual(sum(a!=b for a,b in zip(raw,new)),1)
    def test_already_native_unchanged(self):
        raw=self.material(kind=2);self.assertEqual(rewrite(raw,self.P,self.rows(2),self.G),(raw,0))
    def test_crlf_and_bom(self):
        raw=b"\xef\xbb\xbf"+self.material().replace(b"\n",b"\r\n")
        new,n=rewrite(raw,self.P,self.rows(),self.G);self.assertEqual(n,1);self.assertEqual(len(new),len(raw))
        self.assertEqual(new.count(b"\r\n"),raw.count(b"\r\n"))
    def test_mixed_line_endings(self):
        raw=self.material().replace(b"\n",b"\r\n",1)
        with self.assertRaisesRegex(ValueError,"material_line_endings"):rewrite(raw,self.P,self.rows(),self.G)
    def test_kind_drift(self):
        with self.assertRaisesRegex(ValueError,"material_exact_scope"):rewrite(self.material( kind=2),self.P,self.rows(),self.G)
    def test_unlisted_target_slot(self):
        raw=self.material().replace(self.O.encode(),self.G[1].encode()).replace(b"2800000",b"18700000")
        with self.assertRaisesRegex(ValueError,"material_exact_scope"):rewrite(raw,self.P,self.rows(),self.G)
    def test_duplicate_slot(self):
        with self.assertRaisesRegex(ValueError,"material_slot_duplicate"):rewrite(self.material(),self.P,self.rows()*2,self.G)
    def test_reordered_fields(self):
        raw=self.material().replace(("fileID: 18700000, guid: "+self.G[0]+", type: 3").encode(),("type : 3, guid: "+self.G[0]+", fileID: 18700000").encode())
        new,n=rewrite(raw,self.P,self.rows(),self.G);self.assertEqual(n,1);self.assertIn(b"type : 2,",new)

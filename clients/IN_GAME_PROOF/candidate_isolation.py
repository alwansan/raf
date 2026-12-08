"""Isolate a single full-scene renderer from a shared original material.

Authored transformation only; no original assets, no shader code recovery,
no production writes. Caller must supply independently joined exact scene,
renderer/material/shader identities and the verified private candidate.
Keep original shared material bytes intact; create a private cloned material
with only its shader pointer changed, then change exactly one renderer slot.
No second build or A/B/rollback raster required.
"""
import hashlib
import re
import unittest

GUID = re.compile(r"[0-9a-f]{32}\Z")
HEADER = re.compile(rb"(?m)^--- !u!([0-9]+) &(-?[0-9]+)( stripped)?[ \t]*(?=\r?$)")
DOC_BOUNDARY = re.compile(rb"(?m)^---[^\r\n]*")
POINTER = re.compile(rb"\{fileID: (-?[0-9]+), guid: ([0-9a-f]{32}), type: ([0-9]+)\}")
MAX_SCENE = 160 * 1024**2

def need(ok, code):
    if not ok:
        raise ValueError(code)

def pointer(fid, guid, typ):
    need(type(fid) is int and fid != 0 and -(2**63) <= fid < 2**63 and
         isinstance(guid,str) and GUID.fullmatch(guid) and type(typ) is int and typ in (0,2,3),"invalid_pointer")
    need(typ!=0 or guid in ("0000000000000000f000000000000000","0000000000000000e000000000000000"),"invalid_builtin_pointer")
    return ("{fileID: %d, guid: %s, type: %d}" % (fid,guid,typ)).encode("ascii")

def doc_span(raw, cls, fid):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_SCENE and
         raw.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"),"invalid_document")
    need(type(fid) is int and fid != 0,"invalid_document_id")
    matches=[m for m in HEADER.finditer(raw) if int(m[2])==fid]
    need(len(matches)==1 and int(matches[0][1])==cls and matches[0][3] is None,"target_document_not_unique_exact")
    m=matches[0]
    end=DOC_BOUNDARY.search(raw,m.end())
    return m.end(),end.start() if end else len(raw)

def replace_exact(raw, start, end, before, after):
    need(raw[start:end]==before and before!=after,"wrong_preimage")
    result=raw[:start]+after+raw[end:]
    need(result[:start]==raw[:start] and result[start+len(after):]==raw[end:],"outside_bytes_changed")
    return result

def clone_material(raw, fid, original_shader, candidate_guid):
    a,b=doc_span(raw,21,fid)
    need(len(raw)<=4*1024**2 and len(list(DOC_BOUNDARY.finditer(raw)))==1,"material_document_count")
    d=raw[a:b]
    need(re.search(rb"(?m)^Material:[ \t]*(?=\r?$)",d) is not None,"material_root")
    hits=list(re.finditer(rb"(?m)^  m_Shader: (\{[^{}\r\n]+\})[ \t]*(?=\r?$)",d))
    need(len(hits)==1,"shader_field_not_unique")
    m=hits[0]
    old=pointer(*original_shader)
    new=pointer(4800000,candidate_guid,3)
    return replace_exact(raw,a+m.start(1),a+m.end(1),old,new)

def patch_renderer_slot(raw, renderer_id, original_material, clone_guid):
    a,b=doc_span(raw,23,renderer_id)
    need(b-a<=4*1024**2,"renderer_document_bound")
    d=raw[a:b]
    need(re.search(rb"(?m)^MeshRenderer:[ \t]*(?=\r?$)",d) is not None,"renderer_root")
    # Exactly one material array and exactly one slot. Reject any additional
    # list entry, inline list, noncanonical pointer or alternate YAML spelling.
    fields=list(re.finditer(rb"(?m)^  m_Materials:[^\r\n]*",d))
    need(len(fields)==1 and fields[0].group().strip()==b"m_Materials:","material_array_not_unique")
    m=fields[0]
    entries=re.match(rb"\r?\n  - (\{[^{}\r\n]+\})[ \t]*(?:\r?\n|$)",d[m.end():])
    need(entries is not None,"single_slot_not_observed")
    rest=d[m.end()+entries.end():]
    for line in rest.splitlines():
        if not line.strip() or line.lstrip().startswith(b"#"):continue
        need(re.match(rb"^  [A-Za-z_][A-Za-z0-9_]*:",line) is not None,"multi_slot_renderer_rejected")
        break
    start=a+m.end()+entries.start(1)
    end=a+m.end()+entries.end(1)
    old=pointer(*original_material)
    need(original_material[0]==2100000 and original_material[2] in (2,3),"unexpected_material_fileid")
    return replace_exact(raw,start,end,old,pointer(2100000,clone_guid,2))

def new_guids(source_material_sha, candidate_sha, scene_sha, renderer_id, occupied):
    need(all(isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) for x in (source_material_sha,candidate_sha,scene_sha)),"invalid_digest")
    need(type(renderer_id) is int and renderer_id!=0,"invalid_renderer_id")
    seed="raft-in-game-private-v1:"+source_material_sha+":"+candidate_sha+":"+scene_sha+":"+str(renderer_id)
    vals=tuple(hashlib.sha256((seed+":"+x).encode()).hexdigest()[:32] for x in ("shader","material"))
    need(len(set(vals))==2 and not(set(vals)&set(occupied)) and not any(x.startswith("0000000000000000") for x in vals),"namespace_collision")
    return vals

def clone_meta(guid):
    need(isinstance(guid,str) and GUID.fullmatch(guid),"invalid_guid")
    return ("fileFormatVersion: 2\nguid: "+guid+"\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 2100000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()

class Controls(unittest.TestCase):
    def setUp(self):
        self.old_shader=(48,"0000000000000000f000000000000000",0)
        self.old_mat=(2100000,"b"*32,2)
        self.new_shader="c"*32;self.new_mat="d"*32
        self.mat=b"%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_Shader: "+pointer(*self.old_shader)+b"\n  m_SavedProperties:\n    m_TexEnvs: []\n"
        self.doc=lambda n: ("--- !u!23 &%d\nMeshRenderer:\n  m_Materials:\n  - " % n).encode()+pointer(*self.old_mat)+b"\n  m_Enabled: 1\n"
        self.scene=b"%YAML 1.1\n"+self.doc(101)+self.doc(102)
    def test_clone_only_shader(self):
        out=clone_material(self.mat,2100000,self.old_shader,self.new_shader)
        self.assertEqual(out,self.mat.replace(pointer(*self.old_shader),pointer(4800000,self.new_shader,3)))
        self.assertIn(b"m_TexEnvs: []",out)
    def test_isolate_one_shared_consumer(self):
        out=patch_renderer_slot(self.scene,102,self.old_mat,self.new_mat)
        self.assertEqual(out,b"%YAML 1.1\n"+self.doc(101)+self.doc(102).replace(pointer(*self.old_mat),pointer(2100000,self.new_mat,2)))
        self.assertEqual(out.count(pointer(*self.old_mat)),1)
    def test_crlf_preserved(self):
        raw=self.scene.replace(b"\n",b"\r\n")
        out=patch_renderer_slot(raw,101,self.old_mat,self.new_mat)
        self.assertEqual(out.count(b"\r\n"),raw.count(b"\r\n"))
    def test_wrong_slot(self):
        with self.assertRaisesRegex(ValueError,"wrong_preimage"):
            patch_renderer_slot(self.scene,101,(2100000,"e"*32,2),self.new_mat)
    def test_duplicate_renderer(self):
        with self.assertRaisesRegex(ValueError,"target_document_not_unique"):
            patch_renderer_slot(self.scene+self.doc(101),101,self.old_mat,self.new_mat)
    def test_stripped_renderer(self):
        raw=self.scene.replace(b"&101\n",b"&101 stripped\n")
        with self.assertRaisesRegex(ValueError,"target_document_not_unique"):
            patch_renderer_slot(raw,101,self.old_mat,self.new_mat)
    def test_multi_slot_rejected(self):
        raw=self.scene.replace(b"  m_Enabled:",b"  - "+pointer(*self.old_mat)+b"\n  m_Enabled:",1)
        with self.assertRaisesRegex(ValueError,"multi_slot"):
            patch_renderer_slot(raw,101,self.old_mat,self.new_mat)
    def test_hidden_second_slot_rejected(self):
        raw=self.scene.replace(b"  m_Enabled:",b"  # comment\n\n  - "+pointer(*self.old_mat)+b"\n  m_Enabled:",1)
        with self.assertRaisesRegex(ValueError,"multi_slot"):
            patch_renderer_slot(raw,101,self.old_mat,self.new_mat)
    def test_invalid_builtin_rejected(self):
        with self.assertRaisesRegex(ValueError,"invalid_builtin"):
            pointer(48,"a"*32,0)
    def test_shader_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,"shader_field_not_unique"):
            clone_material(self.mat+b"  m_Shader: "+pointer(*self.old_shader)+b"\n",2100000,self.old_shader,self.new_shader)
    def test_guid_collision_rejected(self):
        args=("1"*64,"2"*64,"3"*64,101)
        vals=new_guids(*args,[])
        with self.assertRaisesRegex(ValueError,"namespace_collision"):
            new_guids(*args,[vals[0]])
    def test_no_change_rejected(self):
        with self.assertRaisesRegex(ValueError,"wrong_preimage"):
            patch_renderer_slot(self.scene,101,self.old_mat,"b"*32)
    def test_meta_fileid(self):
        self.assertIn(b"mainObjectFileID: 2100000",clone_meta(self.new_mat))

if __name__=="__main__":
    unittest.main(verbosity=2)

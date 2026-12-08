"""Fail-closed, source-free material pointer adapter for one verified normal map.

This pure byte transformation is NOT an installation transaction. Caller must
separately prove source identity, native Texture2D provenance, full project
fanout and a complete occupied-GUID census, then verify whole-project rollback.
No production admission, file writes, or inferred source keys.
"""
import re,unittest
from tools.white_mesh_batch import d_native_binding as binding

need=binding.need
SLOT="_BumpMap"
def guid(g):
    return type(g) is str and re.fullmatch("[0-9a-f]{32}",g) is not None and g!="0"*32

def material_body(raw):
    # The shared typed reader expects LF headers. Normalize only its read
    # view, never the source bytes used for patching and exact rollback.
    normalized=raw.replace(b"\r\n",b"\n")
    need(b"\r" not in normalized,"astc_binding_newline")
    return binding.clones.material_body(normalized)

def patch_one(raw,source,target,occupied_guids):
    need(type(raw) is bytes and 0<len(raw)<=8*1024*1024,"astc_binding_document")
    need(guid(source) and guid(target) and source!=target,"astc_binding_identity")
    need(type(occupied_guids) in (set,frozenset) and all(guid(g) for g in occupied_guids)
         and source in occupied_guids and target not in occupied_guids,"astc_binding_namespace")
    fid,doc=material_body(raw)
    before=binding.d.normalize_texenvs(doc["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(SLOT in before and before[SLOT][0]==(2800000,source,3),"astc_binding_slot")
    # Refuse aliases, including the same GUID appearing elsewhere in this
    # document. Never silently rewrite an unrelated texture consumer.
    need(sum(p[1]==source for p,uv in before.values() if p[0])==1
         and raw.lower().count(source.encode())==1 and target.encode() not in raw.lower(),"astc_binding_alias")
    pattern=rb"(?m)^([ \t]*m_Texture: \{fileID: 2800000, guid: )"+source.encode()+rb", type: 3(\}[ \t]*\r?)$"
    fixed,n=re.subn(pattern,lambda m:m[1]+target.encode()+b", type: 2"+m[2],raw)
    need(n==1 and len(fixed)==len(raw),"astc_binding_grammar")
    ef,parsed=material_body(fixed)
    after=binding.d.normalize_texenvs(parsed["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(ef==fid and set(after)==set(before),"astc_binding_delta")
    for name,(p,uv) in before.items():
        need(after[name]==((2800000,target,2) if name==SLOT else p,uv),"astc_binding_delta")
    rev,n=re.subn(rb"(?m)^([ \t]*m_Texture: \{fileID: 2800000, guid: )"+target.encode()+rb", type: 2(\}[ \t]*\r?)$",
                  lambda m:m[1]+source.encode()+b", type: 3"+m[2],fixed)
    need(n==1 and rev==raw,"astc_binding_rollback")
    return fixed

G="a"*32;H="b"*32;OTHER="c"*32
def pointer(g,typ=3):
    return "{fileID: 2800000, guid: "+g+", type: "+str(typ)+"}"
def fixture(normal=None,other=None):
    rows=(("_BumpMap",normal or pointer(G)),("_MainTex",other or pointer(OTHER)),("_DetailTex","{fileID: 0}"))
    return ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n"+"".join("    - "+k+":\n        m_Texture: "+p+"\n        m_Scale: {x: 2, y: 3}\n        m_Offset: {x: 0.25, y: -0.5}\n" for k,p in rows)+"    m_Floats:\n    - _Glossiness: 0.7\n").encode()
class Controls(unittest.TestCase):
    def test_exact_delta_and_crlf(self):
        for raw in (fixture(),fixture().replace(b"\n",b"\r\n")):
            fixed=patch_one(raw,G,H,{G,OTHER})
            self.assertEqual(fixed,raw.replace(pointer(G).encode(),pointer(H,2).encode()))
            self.assertIn(pointer(OTHER).encode(),fixed)
            self.assertIn(b"_Glossiness: 0.7",fixed)
    def test_wrong_identity_and_type(self):
        for raw in (fixture(normal=pointer(OTHER),other=pointer(G)),fixture(normal=pointer(G,2)),fixture(normal="{fileID: 0}")):
            with self.assertRaises(ValueError):patch_one(raw,G,H,{G,OTHER})
    def test_alias(self):
        with self.assertRaises(ValueError):patch_one(fixture(other=pointer(G)),G,H,{G,OTHER})
        with self.assertRaises(ValueError):patch_one(fixture()+b"  m_Name: "+G.encode()+b"\n",G,H,{G,OTHER})
    def test_namespace(self):
        for occupied in ({OTHER},{G,H,OTHER},{G,"bad"}):
            with self.assertRaises(ValueError):patch_one(fixture(),G,H,occupied)
        with self.assertRaises(ValueError):patch_one(fixture(other=pointer(H)),G,H,{G,OTHER})
        with self.assertRaises(ValueError):patch_one(fixture(),G,G,{G,OTHER})
    def test_bare_cr_and_case_insensitive_alias(self):
        with self.assertRaises(ValueError):patch_one(fixture().replace(b"\n",b"\r"),G,H,{G,OTHER})
        with self.assertRaises(ValueError):patch_one(fixture()+b"  m_Name: "+G.upper().encode()+b"\n",G,H,{G,OTHER})
        with self.assertRaises(ValueError):patch_one(fixture()+b"  m_Name: "+H.upper().encode()+b"\n",G,H,{G,OTHER})
    def test_noncanonical_pointer(self):
        with self.assertRaises(ValueError):
            patch_one(fixture().replace(pointer(G).encode(),pointer(G).replace("guid: ","guid:  ").encode()),G,H,{G,OTHER})
if __name__=="__main__":unittest.main()

"""Source-free contract for the next WM01 crossed normal/shader experiment.

No acquisition, editor, renderer, build or production changes here. Each arm
must be constructed from the same original material bytes; source candidate
admission and full export namespace checks are independent required gates.
"""
import re,unittest
from tools.white_mesh_batch import wm01_astc_selective_binding as normal
from tools.white_mesh_batch import wm01_scene_shader_transaction as shader
from tools.white_mesh_batch import wm01_scene_export_join as join
from tools.gt_shader_fanout import audit as fanout
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS

need=shader.need
ARMS=(("A",False,False),("N",True,False),("A_normal_rollback",False,False),
      ("S",False,True),("SN",True,True),("S_normal_rollback",False,True),
      ("A_final_rollback",False,False))
SHADER_LINE=rb"(?m)^  m_Shader:[ \t]*\{[^\r\n]*\}[ \t]*(?=\r?$)"

def exact_shader_reverse(changed,original):
    a=list(re.finditer(SHADER_LINE,original));b=list(re.finditer(SHADER_LINE,changed))
    need(len(a)==len(b)==1)
    return changed[:b[0].start()]+a[0].group()+changed[b[0].end():]

def compose(raw,material_guid,png_guid,native_guid,candidate_guid,redirect,occupied):
    """Return private arm bytes after both independent exact-delta checks."""
    need(type(raw) is bytes and 0<len(raw)<=8*1024**2)
    need(type(occupied) in (set,frozenset))
    need(all(normal.guid(g) for g in (material_guid,png_guid,native_guid,candidate_guid)))
    need(len({material_guid,png_guid,native_guid,candidate_guid})==4)
    need(material_guid in occupied and png_guid in occupied and not ({native_guid,candidate_guid}&(set(occupied)|set(RESERVED_META_GUIDS))))
    need(candidate_guid.encode() not in raw.lower() and native_guid.encode() not in raw.lower())
    fid,typed=normal.material_body(raw);need(fid==2100000)
    need(type(redirect) is tuple and len(redirect)==3 and redirect[2]=="0")
    need(join.compare_pointer(shader.material_doc(raw,fid)["m_Shader"],material_guid,redirect)=="exact_engine_reference")
    n=normal.patch_one(raw,png_guid,native_guid,occupied)
    s=shader.patch(raw,fid,redirect,candidate_guid,material_guid)
    sn=normal.patch_one(s,png_guid,native_guid,occupied|{candidate_guid})
    need(sn==shader.patch(n,fid,redirect,candidate_guid,material_guid))
    # Byte-exact inverse in both directions; no normalization outside the
    # two admitted pointer lines, even when shader line length changes.
    need(exact_shader_reverse(s,raw)==raw and exact_shader_reverse(sn,n)==n)
    def reverse_normal(blob):
        src=normal.pointer(native_guid,2).encode()
        dst=normal.pointer(png_guid,3).encode()
        need(blob.count(src)==1)
        return blob.replace(src,dst,1)
    need(reverse_normal(n)==raw and reverse_normal(sn)==s and exact_shader_reverse(reverse_normal(sn),raw)==raw)
    variants={(False,False):raw,(True,False):n,(False,True):s,(True,True):sn}
    need(len(set(variants.values()))==4)
    rows=[]
    for name,normal_on,shader_on in ARMS:
        b=variants[(normal_on,shader_on)];_,doc=normal.material_body(b)
        original=normal.binding.d.normalize_texenvs(typed["m_SavedProperties"]["m_TexEnvs"],exported=True)
        actual=normal.binding.d.normalize_texenvs(doc["m_SavedProperties"]["m_TexEnvs"],exported=True)
        need(set(actual)==set(original))
        for key,(pointer,uv) in original.items():
            expected=(2800000,native_guid,2) if normal_on and key=="_BumpMap" else pointer
            need(actual[key]==(expected,uv))
        expect=(4800000,candidate_guid,"3") if shader_on else redirect
        kind="exact_physical_reference" if shader_on else "exact_engine_reference"
        need(join.compare_pointer(shader.material_doc(b,fid)["m_Shader"],material_guid,expect)==kind)
        need({k:v for k,v in typed.items() if k not in ("m_Shader","m_SavedProperties")}=={k:v for k,v in doc.items() if k not in ("m_Shader","m_SavedProperties")})
        need({k:v for k,v in typed["m_SavedProperties"].items() if k!="m_TexEnvs"}=={k:v for k,v in doc["m_SavedProperties"].items() if k!="m_TexEnvs"})
        rows.append(dict(name=name,normal_native=normal_on,shader_candidate=shader_on,sha256=shader.sha(b),bytes=b))
    need(rows[0]["bytes"]==rows[2]["bytes"]==rows[-1]["bytes"]==raw and rows[3]["bytes"]==rows[5]["bytes"]==s)
    return rows

def candidate_source(scene_plan,candidate_root,verify_path,run):
    """Use prior admitted original-route bundle gate, not a filename/name match."""
    need(scene_plan["run_id"]==run and len(scene_plan["shader_source"])==2)
    owner,pid=scene_plan["shader_source"]
    source=dict(owner=owner,path_id=pid,raw_sha256=scene_plan["shader_source_sha256"])
    return shader.candidate_gate(candidate_root,verify_path,run,source)

class Controls(unittest.TestCase):
    def fixture(self):
        builtin=sorted(fanout.registry.BUILTIN)[0]
        g=normal.G;h=normal.H;m="d"*32;s="e"*32
        pointer=(46,builtin,"0")
        raw=normal.fixture().replace(b"Material:\n",("Material:\n  m_Shader: {fileID: 46, guid: "+builtin+", type: 0}\n").encode())
        return raw,m,g,h,s,pointer,{m,g,normal.OTHER}
    def test_factorial_and_exact_inverse(self):
        args=self.fixture()
        for raw in (args[0],args[0].replace(b"\n",b"\r\n")):
            rows=compose(raw,*args[1:])
            self.assertEqual([x["name"] for x in rows],[x[0] for x in ARMS])
            self.assertEqual(len({x["sha256"] for x in rows}),4)
            self.assertEqual(rows[0]["bytes"],rows[2]["bytes"])
            self.assertEqual(rows[0]["bytes"],rows[-1]["bytes"])
            self.assertEqual(rows[3]["bytes"],rows[5]["bytes"])
            self.assertNotEqual(rows[1]["bytes"],rows[4]["bytes"])
    def test_refuse_collisions_and_wrong_redirect(self):
        a=list(self.fixture())
        for i,value in ((3,a[2]),(4,a[3]),(4,normal.OTHER),(5,(47,a[5][1],"0")),(6,a[6]|{a[3]})):
            b=a[:];b[i]=value
            with self.assertRaises(ValueError):compose(*b)
    def test_refuse_extra_shader_and_normal_alias(self):
        a=list(self.fixture())
        for raw in (a[0].replace(b"  m_Shader:",b"  m_Shader: {fileID: 0}\n  m_Shader:",1),a[0].replace(normal.OTHER.encode(),normal.G.encode())):
            with self.assertRaises(ValueError):compose(raw,*a[1:])
    def test_candidate_requires_source_identity_and_current_run(self):
        import tempfile
        from pathlib import Path
        p=dict(run_id="1-1",shader_source=["fixture",5],shader_source_sha256="a"*64)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(ValueError):candidate_source(p,root,root/"missing","2-1")
            with self.assertRaises(FileNotFoundError):candidate_source(p,root,root/"missing","1-1")
if __name__=="__main__":unittest.main()

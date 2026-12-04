"""Authored synthetic fixture only; no original source or Unity."""
import tempfile,unittest
from dataclasses import replace
from pathlib import Path
from tools.white_mesh_batch import d_native_transfer_contract as t
from tools.gt_rank2_b46_missing_guid.test_census import material,pp,meta

def guid(i):return t.digest(("wm01-authored-"+str(i)).encode())[:32]

class Transfer(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name);self.assets=self.root/"Assets";self.assets.mkdir()
        self.native=[];self.mapping={}
        for i in range(12):
            g,h=guid(i),guid(20+i);p=self.assets/f"tex{i}.png";p.write_bytes(b"authored png")
            p.with_name(p.name+".meta").write_text(f"fileFormatVersion: 2\nguid: {g}\nTextureImporter:\n  textureShape: 1\n")
            raw=b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!28 &2800000\nTexture2D:\n  m_Name: authored\n"
            mb=f"fileFormatVersion: 2\nguid: {h}\nNativeFormatImporter:\n  mainObjectFileID: 2800000\n".encode()
            self.native.append(t.Native(g,h,raw,mb,t.digest(raw),t.digest(mb)));self.mapping[g]=h
        self.materials=[];j=0
        for i,n in enumerate((6,7,5,6,5)):
            p=self.assets/f"mat{i}.mat";refs=[pp(guid(k%12),3) for k in range(j,j+n)]+["{fileID: 0}"]*(9-n);j+=n
            material(p,guid(50+i),refs);raw=p.read_bytes();fixed,_,_=t.exact_patch(raw,self.mapping)
            self.materials.append(t.Change("Assets/"+p.name,t.digest(raw),fixed,t.digest(fixed)))
        material(self.assets/"unselected.mat",guid(60),[pp(guid(0),3),pp(guid(99),3)])
        p=self.assets/"source.shader";raw=b'//DummyShaderTextExporter\nShader "Authored/Test" { SubShader {} }\n';new=b'Shader "Authored/Test" { SubShader {} }\n'
        p.write_bytes(raw);meta(p,guid(61));self.shader=t.Change("Assets/source.shader",t.digest(raw),new,t.digest(new))
        self.folder=f"fileFormatVersion: 2\nguid: {guid(62)}\nfolderAsset: yes\nDefaultImporter:\n".encode()
        self.snapshot=t.inventory(self.root)
    def run_tx(self,observe=lambda:{"authored":True}):
        return t.transaction(self.root,self.snapshot,self.shader,self.materials,self.native,self.folder,t.digest(self.folder),observe)
    def exact(self):self.assertEqual(t.inventory(self.root),self.snapshot)
    def test_combined_scope_and_rollback(self):
        other=(self.assets/"unselected.mat").read_bytes()
        def observe():
            self.assertEqual((self.assets/"unselected.mat").read_bytes(),other)
            self.assertEqual(len(list((self.root/t.ROOT).glob("*.asset"))),12)
            return {"authored":True}
        r=self.run_tx(observe);self.assertEqual((r["selected_native_slots"],r["preserved_null_slots"],r["added_native_and_folder_files"]),(29,16,25));self.assertTrue(r["exact_rollback"]);self.exact()
    def test_observer_failure_rolls_back(self):
        def fail():raise ValueError("authored_failure")
        with self.assertRaisesRegex(ValueError,"authored_failure"):self.run_tx(fail)
        self.exact()
    def test_wrong_native_type_rolls_back(self):
        n=self.native[3];raw=n.asset.replace(b"!u!28",b"!u!89").replace(b"Texture2D:",b"Cubemap:")
        self.native[3]=replace(n,asset=raw,asset_sha=t.digest(raw))
        with self.assertRaisesRegex(ValueError,"large_native_texture2d_document"):self.run_tx()
        self.exact()
    def test_unapproved_material_edit(self):
        m=self.materials[0];raw=m.installed.replace(b"{x: 1, y: 1}",b"{x: 2, y: 1}",1)
        self.materials[0]=replace(m,installed=raw,installed_sha=t.digest(raw))
        with self.assertRaisesRegex(ValueError,"transfer_material_delta"):self.run_tx()
        self.exact()
    def test_preexisting_binary_guid(self):
        (self.assets/"opaque.bin").write_bytes(b"x"*1048570+bytes.fromhex(self.native[0].guid))
        self.snapshot=t.inventory(self.root)
        with self.assertRaisesRegex(ValueError,"transfer_preexisting_guid_token"):self.run_tx()
        self.exact()
    def test_dangling_guid_collision(self):
        material(self.assets/"unselected.mat",guid(60),[pp(self.native[1].guid,3)])
        self.snapshot=t.inventory(self.root)
        with self.assertRaisesRegex(ValueError,"transfer_missing_guid_collision"):self.run_tx()
        self.exact()
    def test_changed_snapshot(self):
        p=self.assets/"unselected.mat";p.write_bytes(p.read_bytes()+b"\n")
        with self.assertRaisesRegex(ValueError,"transfer_original_snapshot"):self.run_tx()
    def test_bad_native_commitment(self):
        self.native[0]=replace(self.native[0],asset_sha="0"*64)
        with self.assertRaisesRegex(ValueError,"transfer_native_commitment"):self.run_tx()
        self.exact()

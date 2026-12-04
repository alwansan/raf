"""Additional source-authentic persisted BC3 format and native meta identity gate.

The raw BC3 payload alone cannot distinguish linear UNorm from sRGB.
Apply to each saved binary descriptor using its own private original row,
after the existing independent payload, geometry and sampler checks.
No original resources needed for these synthetic controls.
"""
import re
import unittest
from tools.gt_rank2_b46_provider_export import audit as prior
import yaml

need=prior.old.need
# See the pinned scripts/gt_bc3_array_layout.py Unity 2021 GraphicsFormat mapping.
SRGB=100
UNORM=101

def expected_graphics_format(row):
    need(type(row.get("linear")) is bool,"source_color_space_type")
    return UNORM if row["linear"] else SRGB

def verify_format(desc,row):
    wanted=expected_graphics_format(row)
    actual=desc.get("format_enum")
    need(type(actual) is int and actual in (SRGB,UNORM),"saved_graphics_format_unknown")
    need(actual==wanted,"saved_graphics_format_mismatch")
    return wanted

class NativeMetaLoader(yaml.SafeLoader):
    """Typed YAML scalars with the existing no-alias/unique-key constraints."""
    def compose_node(self,parent,index):
        need(not self.check_event(yaml.AliasEvent),"native_meta_alias")
        return super().compose_node(parent,index)
    def construct_mapping(self,node,deep=False):
        result={}
        for k,v in node.value:
            key=self.construct_object(k,deep=deep)
            need(type(key) is str and key not in result,"native_meta_duplicate_key")
            result[key]=self.construct_object(v,deep=deep)
        return result

def verify_main_id(meta,row):
    """Require an exact parsed native-importer primary object ID, not a text mention."""
    g=row.get("guid");fid=row.get("fileId")
    need(type(g) is str and re.fullmatch("[0-9a-f]{32}",g) is not None
         and type(fid) is int and fid==18700000,"source_native_identity")
    need(type(meta) is str and len(meta)<=1024*1024 and "\x00" not in meta,"native_meta_extent")
    data=yaml.load(meta,Loader=NativeMetaLoader)
    need(type(data) is dict and data.get("guid")==g,"native_meta_guid")
    importer=data.get("NativeFormatImporter")
    need(type(importer) is dict and "TextureImporter" not in data,"native_meta_importer")
    actual=importer.get("mainObjectFileID")
    need(type(actual) is int and actual==fid,"native_meta_primary_id")
    return actual

class Controls(unittest.TestCase):
    G="abcdef0123456789abcdef0123456789"
    def row(self,linear=False):
        return dict(guid=self.G,fileId=18700000,linear=linear)
    def meta(self,fid=18700000):
        return "fileFormatVersion: 2\nguid: "+self.G+"\nNativeFormatImporter:\n  mainObjectFileID: "+str(fid)+"\n"
    def test_srgb_and_linear_exact(self):
        self.assertEqual(verify_format({"format_enum":100},self.row(False)),100)
        self.assertEqual(verify_format({"format_enum":101},self.row(True)),101)
    def test_identical_bc3_bytes_do_not_prove_color_space(self):
        for row,fmt in ((self.row(False),101),(self.row(True),100)):
            with self.assertRaisesRegex(ValueError,"saved_graphics_format_mismatch"):
                verify_format({"format_enum":fmt},row)
    def test_unknown_or_texture_format_enum(self):
        for fmt in (None,12,True,"100"):
            with self.assertRaisesRegex(ValueError,"saved_graphics_format_unknown"):
                verify_format({"format_enum":fmt},self.row())
    def test_linear_flag_is_not_coerced(self):
        for flag in (None,0,1,"false"):
            with self.assertRaisesRegex(ValueError,"source_color_space_type"):
                verify_format({"format_enum":100},self.row(flag))
    def test_native_primary_id_exact(self):
        self.assertEqual(verify_main_id(self.meta(),self.row()),18700000)
    def test_wrong_native_primary_id(self):
        for fid in (0,2800000,"'18700000'"):
            with self.assertRaisesRegex(ValueError,"native_meta_primary_id"):
                verify_main_id(self.meta(fid),self.row())
    def test_duplicate_or_wrong_root(self):
        with self.assertRaises(Exception):
            verify_main_id(self.meta()+"  mainObjectFileID: 18700000\n",self.row())
        with self.assertRaisesRegex(ValueError,"native_meta_importer"):
            verify_main_id(self.meta().replace("NativeFormatImporter","TextureImporter"),self.row())
    def test_alias_rejected(self):
        with self.assertRaisesRegex(ValueError,"native_meta_alias"):
            verify_main_id(self.meta()+"  extra: &a [*a]\n",self.row())
    def test_guid_mismatch(self):
        with self.assertRaisesRegex(ValueError,"native_meta_guid"):
            verify_main_id(self.meta().replace(self.G,"a"*32),self.row())

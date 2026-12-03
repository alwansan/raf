import unittest
import yaml
from tools.gt_terrain_alpha_native_import import diagnose as d
from tools.gt_terrain_alpha_native_import.test_audit import HEADER,DOC,OTHER
def tree():
    return {"image data":b"\x00\x01","m_Width":1,"m_Height":1,"m_MipCount":1,"m_TextureFormat":1,
            "m_ImageCount":1,"m_CompleteImageSize":2,"m_ColorSpace":0,"m_TextureDimension":2,"m_IsReadable":True,
            "m_TextureSettings":{"m_FilterMode":1,"m_Aniso":2,"m_MipBias":0.0,"m_WrapU":0,"m_WrapV":0,"m_WrapW":0}}
def fields(raw):return d.p.node_mapping(yaml.compose(raw,Loader=yaml.BaseLoader))
class Controls(unittest.TestCase):
    def test_source_admitted(self):self.assertEqual(d.source_classify(tree())[0],"admitted")
    def test_source_first(self):
        x=tree();x["m_Width"]=0;del x["m_IsReadable"]
        self.assertEqual(d.source_classify(x)[0],"dimensions")
    def test_extra_missing(self):
        for k,p in d.EXTRAS.items():
            x=tree();del x[k];self.assertEqual(d.source_classify(x)[0],p+"_missing")
    def test_extra_shapes(self):
        x=tree();x["m_TextureDimension"]=True;self.assertEqual(d.source_classify(x)[0],"dimension_shape")
        x=tree();x["m_IsReadable"]=2;self.assertEqual(d.source_classify(x)[0],"readable_value")
    def test_exact_isolate(self):
        st,shape,f,raw=d.isolate_classify((HEADER+OTHER+DOC).encode(),7)
        self.assertEqual((st,shape,raw),("admitted","absent",(HEADER+DOC).encode()))
    def test_versioned_empty_not_admitted(self):
        raw=(HEADER+DOC+"  m_StreamData: {serializedVersion: 2, offset: 0, size: 0, path: ''}\n").encode()
        self.assertEqual(d.isolate_classify(raw,7)[:2],("stream_shape","version2_empty"))
    def test_nonempty_stream(self):
        raw=(HEADER+DOC+"  m_StreamData: {offset: 0, size: 4, path: secret}\n").encode()
        self.assertEqual(d.isolate_classify(raw,7)[:2],("stream_nonempty","nonempty_or_unproven"))
    def test_pointer(self):
        raw=(HEADER+DOC.replace("fileID: 0","fileID: 5")).encode()
        self.assertEqual(d.isolate_classify(raw,7)[0],"pointer")
    def test_duplicate_and_utf8(self):
        self.assertEqual(d.isolate_classify((HEADER+DOC+DOC).encode(),7)[0],"headers")
        self.assertEqual(d.isolate_classify(b"\xff",7)[0],"utf8")
    def test_export_extra(self):
        x=tree()
        for raw,st in (("m_IsReadable: 1\n","admitted"),("m_IsReadable: true\n","extra_shape"),
                       ("m_IsReadable: 0\n","extra_drift"),("other: 1\n","extra_missing")):
            self.assertEqual(d.extra_export(x,fields(raw),"m_IsReadable"),st)
    def test_partition(self):
        self.assertEqual(d.partition(["admitted"]*65+["source_unadmitted"],d.EXPORT),{"admitted":65,"source_unadmitted":1})
        for v in (["admitted"]*65,["admitted"]*65+["private string"]):
            with self.assertRaises(ValueError):d.partition(v,d.EXPORT)
    def test_first_precedence(self):
        self.assertEqual(d.first("image_count","stream_shape"),"source_image_count")
        self.assertEqual(d.first("admitted","stream_shape"),"export_stream_shape")
if __name__=="__main__":unittest.main()

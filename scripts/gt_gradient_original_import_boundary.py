"""Bounded private pre-import census for an exact exported Gradient asset.

This is a serialized-input gate only. It does not load an original asset, establish
callback safety, or authenticate a runtime assembly. No private names or values
are printed. The same-run caller must separately prove the registered MonoScript
and compiled assembly pins before any Unity import.
"""
import argparse
import hashlib
import json
import math
import re
import struct
import tempfile
import unittest
from pathlib import Path

LIMIT = 8 * 1024 * 1024
GUID = re.compile(r"[0-9a-f]{32}")
HEADER = re.compile(rb"(?m)^--- !u!114 &(-?[0-9]{1,20})\r?$")
ROOT_KEYS = ("fileID", "guid", "type")

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def read(path, limit):
    need(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit, "file_bound")
    b = path.read_bytes()
    need(0 < len(b) <= limit, "file_bound")
    return b

def digest(b):
    return hashlib.sha256(b).hexdigest()

def fbits(v):
    need(type(v) in (int, float) and math.isfinite(v), "nonfinite")
    try:
        return struct.pack("<f", v)
    except (OverflowError, struct.error):
        raise ValueError("float_extent") from None

def decode_asset(raw, file_id):
    import yaml
    need(0 < len(raw) <= LIMIT and type(file_id) is int and file_id != 0, "asset_bound")
    headers = list(HEADER.finditer(raw))
    need(len(headers) == 1 and int(headers[0][1]) == file_id, "document_identity")
    need(len(re.findall(rb"(?m)^---(?:[ \t]|\r?$)", raw)) == 1, "document_population")
    prefix = raw[:headers[0].start()].replace(b"\r\n", b"\n")
    need(prefix in (b"", b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"), "document_prefix")
    body = raw[headers[0].end():]
    depth = events = 0
    for event in yaml.parse(body, Loader=yaml.SafeLoader):
        events += 1
        need(events <= 50000, "event_bound")
        need(not getattr(event, "anchor", None) and not getattr(event, "tag", None) and not isinstance(event, yaml.AliasEvent), "yaml_indirection")
        if isinstance(event, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
            depth += 1
            need(depth <= 32, "depth_bound")
        elif isinstance(event, (yaml.MappingEndEvent, yaml.SequenceEndEvent)):
            depth -= 1
    need(depth == 0, "depth_bound")
    class UniqueLoader(yaml.SafeLoader):
        pass
    def mapping(loader, node, deep=False):
        out = {}
        for kn, vn in node.value:
            k = loader.construct_object(kn, deep=deep)
            need(type(k) is str and k not in out, "duplicate_or_nonstring_key")
            out[k] = loader.construct_object(vn, deep=deep)
        return out
    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    doc = yaml.load(body, Loader=UniqueLoader)
    need(type(doc) is dict and set(doc) == {"MonoBehaviour"} and type(doc["MonoBehaviour"]) is dict, "root_document")
    return doc["MonoBehaviour"]

def pointers(doc, script_guid, script_id):
    expected = {"fileID": script_id, "guid": script_guid, "type": 3}
    need(type(script_id) is int and script_id == 11500000 and isinstance(script_guid, str) and GUID.fullmatch(script_guid) and int(script_guid, 16) != 0, "script_identity")
    need(doc.get("m_Script") == expected and type(doc["m_Script"]["fileID"]) is int and type(doc["m_Script"]["type"]) is int, "script_pointer")
    counts = dict(exact_script=0, null=0, nonnull_local=0, nonnull_external=0, unsupported=0)
    def walk(value, path):
        if type(value) is dict:
            if "fileID" in value:
                if path == ("m_Script",):
                    counts["exact_script"] += 1
                elif set(value) == {"fileID"} and type(value["fileID"]) is int:
                    counts["null" if value["fileID"] == 0 else "nonnull_local"] += 1
                elif set(value) == set(ROOT_KEYS) and type(value["fileID"]) is int and value["fileID"] != 0 and type(value["type"]) is int and value["type"] in (2, 3) and type(value["guid"]) is str and GUID.fullmatch(value["guid"]) and int(value["guid"], 16) != 0:
                    counts["nonnull_external"] += 1
                else:
                    counts["unsupported"] += 1
                return
            for k, v in value.items():
                walk(v, path + (k,))
        elif type(value) is list:
            for i, v in enumerate(value):
                walk(v, path + (i,))
    walk(doc, ())
    need(counts["exact_script"] == 1, "script_population")
    return counts

def active_keys(doc, query):
    fields = query["fields"]
    entries = query["entries"]
    root = doc.get(query["root"])
    need(type(fields) is list and len(fields) == 3 and all(type(x) is str for x in fields) and len(set(fields)) == 3 and type(entries) is list and len(entries) == 9 and type(root) is dict, "gradient_schema")
    counts = dict(arrays=0, gradients=0, color_count_exact=0, alpha_count_exact=0, mode_exact=0, rgb_exact=0, alpha_exact=0, color_times_exact=0, alpha_times_exact=0)
    for i, name in enumerate(fields):
        arr = root.get(name)
        need(type(arr) is list and len(arr) == 3, "gradient_array")
        counts["arrays"] += 1
        for j, g in enumerate(arr):
            e = entries[3*i+j]
            need(type(g) is dict and type(e) is dict and set(e) == {"mode","rgb","alpha","ct","at"}, "gradient_entry")
            c,a=g.get("m_NumColorKeys"),g.get("m_NumAlphaKeys")
            need(type(c) is int and type(a) is int and 0 <= c <= 8 and 0 <= a <= 8, "key_count")
            need(type(e["ct"]) is list and type(e["at"]) is list and type(e["rgb"]) is list and type(e["alpha"]) is list, "query_key_schema")
            need(len(e["rgb"]) == 3*len(e["ct"]) and len(e["alpha"]) == len(e["at"]) and all(type(t) is int and 0<=t<=65535 for t in e["ct"]+e["at"]) and type(e["mode"]) is int, "query_key_extent")
            need(type(g.get("m_Mode")) is int, "mode_schema")
            counts["gradients"] += 1
            counts["color_count_exact"] += int(c == len(e["ct"]))
            counts["alpha_count_exact"] += int(a == len(e["at"]))
            counts["mode_exact"] += int(g["m_Mode"] == e["mode"])
            rgb = [fbits(g["key"+str(k)][ch]) for k in range(c) for ch in ("r","g","b")]
            alpha = [fbits(g["key"+str(k)]["a"]) for k in range(a)]
            ct = [g["ctime"+str(k)] for k in range(c)]
            at = [g["atime"+str(k)] for k in range(a)]
            need(all(type(t) is int and 0<=t<=65535 for t in ct+at), "source_time_extent")
            counts["rgb_exact"] += int(rgb == [fbits(v) for v in e["rgb"]])
            counts["alpha_exact"] += int(alpha == [fbits(v) for v in e["alpha"]])
            counts["color_times_exact"] += int(ct == e["ct"])
            counts["alpha_times_exact"] += int(at == e["at"])
    return counts

def audit(asset, meta, query):
    need(digest(asset) == query["assetSha"] and digest(meta) == query["metaSha"], "original_input_pin")
    guid = re.findall(rb"(?m)^guid:[ \t]*([0-9a-f]{32})[ \t]*\r?$", meta)
    need(isinstance(query["assetGuid"], str) and GUID.fullmatch(query["assetGuid"]) and int(query["assetGuid"],16) != 0 and guid == [query["assetGuid"].encode()], "asset_meta_identity")
    need(type(query["scriptType"]) is int and query["scriptType"] == 3, "script_type")
    doc = decode_asset(asset, query["assetId"])
    refs = pointers(doc, query["scriptGuid"], query["scriptId"])
    keys = active_keys(doc, query)
    no_other_refs = not any(refs[k] for k in ("nonnull_local","nonnull_external","unsupported"))
    payload = keys["arrays"] == 3 and all(v == 9 for k,v in keys.items() if k != "arrays")
    return dict(scope="private_original_gradient_serialized_import_boundary",
                pointer_counts=refs, active_key_counts=keys, exact_script_pointer=True,
                unchanged_asset_and_meta_pins=True, no_other_explicit_nonnull_pointers=no_other_refs,
                exact_active_key_payload=payload, serialized_boundary_admitted=no_other_refs and payload,
                callback_safety_verified=False, loaded_monoscript_verified=False,
                original_serialized_asset_import_verified=False, runtime_reachability_verified=False,
                production=False, device=False, XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self):
        import yaml
        g=dict(m_NumColorKeys=2,m_NumAlphaKeys=2,m_Mode=0, key0=dict(r=-0.0,g=0.25,b=0.5,a=0.75),key1=dict(r=1.0,g=0.5,b=0.25,a=1.0),ctime0=0,ctime1=65535,atime0=0,atime1=65535)
        e=dict(mode=0,rgb=[-0.0,0.25,0.5,1.0,0.5,0.25],alpha=[0.75,1.0],ct=[0,65535],at=[0,65535])
        doc=dict(m_Script=dict(fileID=11500000,guid="a"*32,type=3),m_GameObject=dict(fileID=0),root={k:[dict(g) for _ in range(3)] for k in ("a","b","c")})
        meta=("guid: "+"b"*32+"\nNativeFormatImporter:\n  mainObjectFileID: 11400000\n").encode()
        q=dict(assetGuid="b"*32,assetId=11400000,scriptGuid="a"*32,scriptId=11500000,scriptType=3,root="root",fields=["a","b","c"],entries=[dict(e) for _ in range(9)],metaSha=digest(meta))
        return doc,meta,q
    def encode(self,doc):
        import yaml
        class NoAlias(yaml.SafeDumper):
            def ignore_aliases(self, data): return True
        return b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\n"+yaml.dump({"MonoBehaviour":doc},Dumper=NoAlias).encode()
    def check(self, doc, meta, q, raw=None):
        raw=self.encode(doc) if raw is None else raw
        q["assetSha"]=digest(raw)
        return audit(raw,meta,q)
    def test_exact(self):
        r=self.check(*self.fixture());self.assertTrue(r["serialized_boundary_admitted"]);self.assertFalse(r["callback_safety_verified"]);self.assertFalse(r["original_serialized_asset_import_verified"])
    def test_local(self):
        d,m,q=self.fixture();d["ref"]={"fileID":9};r=self.check(d,m,q);self.assertEqual(r["pointer_counts"]["nonnull_local"],1);self.assertFalse(r["serialized_boundary_admitted"])
    def test_external(self):
        d,m,q=self.fixture();d["ref"]={"fileID":9,"guid":"c"*32,"type":2};r=self.check(d,m,q);self.assertEqual(r["pointer_counts"]["nonnull_external"],1);self.assertFalse(r["serialized_boundary_admitted"])
    def test_unsupported(self):
        d,m,q=self.fixture();d["ref"]={"fileID":False};self.assertEqual(self.check(d,m,q)["pointer_counts"]["unsupported"],1)
    def test_script_drift(self):
        d,m,q=self.fixture();d["m_Script"]["fileID"]=42
        with self.assertRaisesRegex(ValueError,"script_pointer"):self.check(d,m,q)
    def test_asset_pin(self):
        d,m,q=self.fixture();q["assetSha"]="0"*64
        with self.assertRaisesRegex(ValueError,"original_input_pin"):audit(self.encode(d),m,q)
    def test_meta_identity(self):
        d,m,q=self.fixture();q["assetGuid"]="c"*32
        with self.assertRaisesRegex(ValueError,"asset_meta_identity"):self.check(d,m,q)
    def test_signed_zero(self):
        d,m,q=self.fixture();q["entries"][0]["rgb"]=[0.0,0.25,0.5,1.0,0.5,0.25]
        self.assertEqual(self.check(d,m,q)["active_key_counts"]["rgb_exact"],8)
    def test_time(self):
        d,m,q=self.fixture();q["entries"][0]["ct"]=[1,65535]
        self.assertEqual(self.check(d,m,q)["active_key_counts"]["color_times_exact"],8)
    def test_extra_document(self):
        d,m,q=self.fixture()
        with self.assertRaisesRegex(ValueError,"document_population"):self.check(d,m,q,self.encode(d)+b"\n--- !u!1 &5\nGameObject: {}\n")
    def test_duplicate_key(self):
        d,m,q=self.fixture();raw=self.encode(d).replace(b"MonoBehaviour:\n",b"MonoBehaviour:\n  m_GameObject: {fileID: 0}\n",1)
        with self.assertRaisesRegex(ValueError,"duplicate_or_nonstring_key"):self.check(d,m,q,raw)
    def test_alias(self):
        d,m,q=self.fixture();raw=self.encode(d).replace(b"MonoBehaviour:\n",b"MonoBehaviour:\n  alias: &x {fileID: 0}\n  ref: *x\n",1)
        with self.assertRaisesRegex(ValueError,"yaml_indirection"):self.check(d,m,q,raw)
    def test_bad_query_time(self):
        d,m,q=self.fixture();q["entries"][0]["at"]=[False,65535]
        with self.assertRaisesRegex(ValueError,"query_key_extent"):self.check(d,m,q)
    def test_wrong_document_id(self):
        d,m,q=self.fixture();q["assetId"]=17
        with self.assertRaisesRegex(ValueError,"document_identity"):self.check(d,m,q)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("asset","meta","query","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_IMPORT_BOUNDARY_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        b=read(a.asset,LIMIT);m=read(a.meta,1048576);q=json.loads(read(a.query,65536));r=audit(b,m,q)
        need(read(a.asset,LIMIT)==b and read(a.meta,1048576)==m,"input_drift")
        with a.out.open("x") as f:json.dump(r,f,sort_keys=True)
        print("GT_GRADIENT_IMPORT_BOUNDARY_CENSUS "+json.dumps(r,sort_keys=True))
    except Exception as e:
        reason=str(e)
        print("GT_GRADIENT_IMPORT_BOUNDARY_INCONCLUSIVE="+(reason if re.fullmatch(r"[a-z0-9_]{1,80}",reason) else "other"))
        raise SystemExit(2) from None

if __name__=="__main__":main()

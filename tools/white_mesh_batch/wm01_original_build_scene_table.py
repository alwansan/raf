"""Strict BuildSettings scene-array provenance from separate global owner.

The 82-owner scene audit contains globalgamemanagers.assets, not the
separately authenticated globalgamemanagers file. Reuse the previous exact
manifest acquisition and never publish scene names, paths, indices or hashes.
A scene array does not by itself prove a level-file index mapping.
"""
import argparse,contextlib,json,re,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_original_global_settings as prior

need=prior.need

def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47600942814.json").read_text());q=r["observation"]
    need(r["run_id"]==47600942814 and r["job_id"]==145928782923 and r["head_sha"]=="1e27292a64414fc99b5ed467ea067ec7f86c326b"
        and r["conclusion"]=="success" and q["global_owner_authenticated"] and q["global_owner_rehashed"]
        and q["settings"]["body_states"]["BuildSettings:decoded"]==1)
    r=json.loads(Path("clients/WHITE_MESH/actual-47932980298.json").read_text());s=r["observation"]
    need(r["run_id"]==47932980298 and r["job_id"]==147026050698 and r["head_sha"]=="b1f6d087102890801ba702a8f2178e1bc52ee6f5"
        and r["conclusion"]=="success" and s["status"]=="OBSERVED_SCENE_LOAD_BOOTSTRAP_ROUTES"
        and s["scene_load_provenance"]["build_settings"]["build_settings_headers"]==0)
    return q["settings"]

def string_array(d,k):
    if k not in d:return None
    v=d[k]
    if type(v) is not list or len(v)>4096 or not all(type(x) is str and len(x)<=4096 and "\x00" not in x for x in v):return None
    return v

def scene_report(d):
    keys=("scenes","m_Scenes")
    admitted=[(k,string_array(d,k)) for k in keys if string_array(d,k) is not None]
    q=dict(scene_array_field_state="absent" if not any(k in d for k in keys) else "unproved",
        scene_count=None,unique_nonempty_scene_count=None,duplicate_nonempty_scene_entries=None,
        scene_path_shape_counts={},explicit_index_owner_mapping_verified=False)
    if len(admitted)!=1:return q
    _,v=admitted[0];c=Counter()
    for x in v:
        if not x:c["empty"]+=1
        elif x.replace("\\","/").lower().endswith(".unity"):c["unity_scene_path"]+=1
        else:c["other_nonempty"]+=1
    unique=len(set(v)-{""})
    q.update(scene_array_field_state="exact_string_array",scene_count=len(v),unique_nonempty_scene_count=unique,
        duplicate_nonempty_scene_entries=len(v)-c["empty"]-unique,scene_path_shape_counts=dict(c))
    return q

def strict_body(obj):
    from UnityPy.helpers import TypeTreeHelper as T
    from UnityPy.streams import EndianBinaryReader,EndianBinaryWriter
    raw=obj.get_raw_data();need(0<len(raw)==obj.byte_size<=prior.MAX_BODY)
    need(obj.assets_file.unity_version=="2021.3.45f2")
    node=obj._get_typetree_node();endian=obj.reader.endian
    # The object reader and direct standalone reader must both consume the
    # complete body; the canonical writer must reproduce every original byte.
    a=obj.read_typetree(check_read=True)
    r=EndianBinaryReader(raw,endian=endian)
    b=T.read_typetree(node,r,as_dict=True,byte_size=len(raw),check_read=True)
    need(isinstance(a,dict) and a==b and r.Position==len(raw))
    w=EndianBinaryWriter(endian=endian);T.write_typetree(b,node,w)
    need(w.bytes==raw)
    return b

def inspect(path):
    import UnityPy
    f=UnityPy.load(str(path)).file
    objs=[obj for obj in f.objects.values() if obj.type.name=="BuildSettings"]
    need(len(objs)==1)
    obj=objs[0]
    q=dict(build_settings_headers=1,strict_body_exact=False,scene_array_field_state="unproved",
        scene_count=None,explicit_index_owner_mapping_verified=False)
    try:d=strict_body(obj)
    except Exception as e:
        q["strict_failure_type"]=type(e).__name__
        return q
    q.update(strict_body_exact=True,**scene_report(d))
    return q

def run(a,o):
    expected=history();box={};old=prior.inspect
    def capture(path):
        p=old(path);need(p==expected)
        box["scene"]=inspect(path)
        return p
    prior.inspect=capture
    try:
        with tempfile.TemporaryDirectory(prefix="wm01-build-settings-",dir=a.out.parent) as td:
            p={};prior.run(a.manifest,Path(td),p)
    finally:prior.inspect=old
    need(p["global_owner_authenticated"] and p["global_owner_rehashed"] and p["original_files_acquired"]==1
        and p["external_streams_acquired"]==0 and p["settings"]==expected and "scene" in box)
    o.update(status="OBSERVED_ORIGINAL_BUILD_SCENE_TABLE",phase="complete",measurement_complete=True,
        original_global_settings_receipt_reproduced=True,separate_global_owner_authenticated=True,
        separate_global_owner_rehashed=True,original_files_acquired=1,external_streams_acquired=0,
        scene_table=box["scene"],actual_scene_load_verified=False,actual_scene_selection_verified=False,
        scene_index_owner_mapping_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ORIGINAL_BUILD_SCENE_TABLE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ORIGINAL_BUILD_SCENE_TABLE" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_scene_array(self):
        q=scene_report({"scenes":["private/one.unity","private/one.unity","private/other.unity","","unusual"]})
        self.assertEqual(q["scene_count"],5)
        self.assertEqual(q["unique_nonempty_scene_count"],3)
        self.assertEqual(q["duplicate_nonempty_scene_entries"],1)
        self.assertEqual(q["scene_path_shape_counts"],{"unity_scene_path":3,"empty":1,"other_nonempty":1})
        self.assertNotIn("private",json.dumps(q))
    def test_unproved_and_ambiguous(self):
        self.assertEqual(scene_report({})["scene_array_field_state"],"absent")
        for d in ({"scenes":[1]},{"scenes":["a\x00"]},{"scenes":["a"],"m_Scenes":["a"]}):
            self.assertEqual(scene_report(d)["scene_array_field_state"],"unproved")
    def test_strict_canonical_body(self):
        import struct
        from types import SimpleNamespace as N
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as Node
        raw=struct.pack("<i",7)
        leaf=Node(1,"int","value",4,1,m_MetaFlag=0)
        node=Node(0,"BuildSettings","Base",-1,1,[leaf],m_MetaFlag=0)
        class Obj:
            byte_size=4
            assets_file=N(unity_version="2021.3.45f2")
            reader=N(endian="<")
            def get_raw_data(self):return raw
            def _get_typetree_node(self):return node
            def read_typetree(self,check_read):return {"value":7}
        self.assertEqual(strict_body(Obj()),{"value":7})
        class Bad(Obj):
            def read_typetree(self,check_read):return {"value":8}
        with self.assertRaises(Exception):strict_body(Bad())
if __name__=="__main__":raise SystemExit(main())

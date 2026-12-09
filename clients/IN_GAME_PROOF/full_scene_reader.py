"""Bounded streaming Unity scene index for a COMPLETE exported game.

Keep exact header identities and original bytes, including CRLF; only the
small target documents are decoded. Reuse the proven SceneDocs ancestry/body
checks with byte offsets. No source path or document contents enter receipts.
"""
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile
import unittest

MAX_SCENE=1024**3
MAX_LINE=16*1024**2
MAX_DOC=4*1024**2
MAX_DOCS=2_000_000
HEAD=re.compile(rb"---[ \t]+!u!([0-9]{1,10})[ \t]+&(-?(?:0|[1-9][0-9]{0,18}))(?:[ \t]+(stripped))?[ \t]*")

def need(ok,code):
    if not ok:raise ValueError(code)
def pin(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def open_scene(p):
    fd=os.open(p,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_CLOEXEC",0)|getattr(os,"O_NONBLOCK",0))
    return os.fdopen(fd,"rb")

class SceneText:
    def __init__(self,path):
        self.path=Path(path).absolute()
        need(self.path.suffix==".unity" and not any(p.is_symlink() for p in (self.path,*self.path.parents)),"full_scene_path")
        self.rows={}
        h=hashlib.sha256()
        with open_scene(self.path) as f:
            before=os.fstat(f.fileno())
            need(stat.S_ISREG(before.st_mode) and 0<before.st_size<=MAX_SCENE,"full_scene_file_bound")
            self.pin=pin(before);self.size=before.st_size
            previous=None;offset=0
            while True:
                line=f.readline(MAX_LINE+1)
                if not line:break
                need(len(line)<=MAX_LINE,"full_scene_line_bound")
                if offset==0:
                    need(line.removeprefix(b"\xef\xbb\xbf").startswith(b"%YAML"),"full_scene_yaml_preamble")
                if line.startswith(b"---"):
                    body=line.rstrip(b"\r\n")
                    m=HEAD.fullmatch(body)
                    need(m is not None,"full_scene_header_shape")
                    cls,fid=int(m[1]),int(m[2])
                    need(-(1<<63)<=fid<(1<<63) and fid!=0 and str(fid).encode()==m[2],"full_scene_anchor_shape")
                    need(fid not in self.rows,"full_scene_duplicate_anchor")
                    if previous is not None:self.rows[previous][3]=offset
                    # The first byte after the header line is the YAML body.
                    self.rows[fid]=[cls,bool(m[3]),offset+len(line),self.size]
                    previous=fid
                    need(len(self.rows)<=MAX_DOCS,"full_scene_document_budget")
                h.update(line);offset+=len(line)
            need(offset==self.size and pin(os.fstat(f.fileno()))==self.pin,"full_scene_changed")
            need(bool(self.rows),"full_scene_no_documents")
        self.sha256=h.hexdigest()
    def raw_slice(self,key):
        need(isinstance(key,slice) and key.step is None and type(key.start) is int and type(key.stop) is int and
             0<=key.start<key.stop<=self.size and key.stop-key.start<=MAX_DOC,"full_scene_body_bound")
        with open_scene(self.path) as f:
            need(pin(os.fstat(f.fileno()))==self.pin,"full_scene_changed")
            f.seek(key.start);raw=f.read(key.stop-key.start)
            need(len(raw)==key.stop-key.start and pin(os.fstat(f.fileno()))==self.pin,"full_scene_changed")
        return raw
    def __getitem__(self,key):
        return self.raw_slice(key).decode("utf-8").replace("\r\n","\n")

def context_manifest(text):
    # Exact full scene census; a single hierarchy root is not a reduced scene.
    # Explicit anchors exclude stripped prefab proxy documents; imported prefab
    # renderers may add objects but every explicit renderer must survive.
    ids=sorted(fid for fid,row in text.rows.items() if row[:2]==[23,False])
    renderer_headers=sum(row[0]==23 for row in text.rows.values())
    script_headers=sum(row[0]==114 for row in text.rows.values())
    need(1<len(ids)<=200_000 and renderer_headers>=len(ids) and script_headers>0
         and len(text.rows)>18,"full_scene_context")
    digest=hashlib.sha256("".join(str(i)+"\n" for i in ids).encode("ascii")).hexdigest()
    return dict(scene_documents=len(text.rows),scene_renderer_headers=renderer_headers,
                scene_explicit_renderer_count=len(ids),scene_renderer_anchor_sha=digest,
                scene_script_headers=script_headers),ids

def read_docs(path,scene_docs_class):
    text=SceneText(path)
    # Preserve the existing methods and root/type/ancestry validation exactly;
    # substitute only the byte-indexed body access and index construction.
    d=scene_docs_class.__new__(scene_docs_class)
    d.text=text;d.rows=text.rows;d.cache={}
    return d

class Controls(unittest.TestCase):
    def fixture(self,d,raw):
        p=Path(d)/"Scene.unity";p.write_bytes(raw);return p
    def test_byte_offsets_crlf_and_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d,"%YAML 1.1\r\n--- !u!1 &123\r\nGameObject:\r\n  m_Name: 世界\r\n--- !u!23 &-44 stripped\r\nMeshRenderer: {}\r\n".encode())
            t=SceneText(p);self.assertEqual(t.sha256,hashlib.sha256(p.read_bytes()).hexdigest())
            a=t.rows[123];b=t.rows[-44]
            self.assertEqual((a[0],a[1],b[0],b[1]),(1,False,23,True))
            self.assertEqual(t[a[2]:a[3]],"GameObject:\n  m_Name: 世界\n")
            self.assertEqual(t[b[2]:b[3]],"MeshRenderer: {}\n")
    def test_context_manifest(self):
        from types import SimpleNamespace
        rows={i:[1,False,0,1] for i in range(1,20)}
        rows.update({-9223372036854775808:[23,False,0,1],9223372036854775807:[23,False,0,1],
                     30:[23,True,0,1],31:[114,False,0,1]})
        m,ids=context_manifest(SimpleNamespace(rows=rows))
        self.assertEqual(ids,[-9223372036854775808,9223372036854775807])
        self.assertEqual(m["scene_renderer_headers"],3)
        self.assertEqual(m["scene_explicit_renderer_count"],2)
        self.assertEqual(m["scene_renderer_anchor_sha"],hashlib.sha256(b"-9223372036854775808\n9223372036854775807\n").hexdigest())
        del rows[31]
        with self.assertRaisesRegex(ValueError,"full_scene_context"):context_manifest(SimpleNamespace(rows=rows))
    def test_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d,b"%YAML 1.1\n--- !u!1 &1\nGameObject: {}\n--- !u!23 &1\nMeshRenderer: {}\n")
            with self.assertRaisesRegex(ValueError,"full_scene_duplicate_anchor"):SceneText(p)
    def test_bad_header_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d,b"%YAML 1.1\n--- !u!1 &01\nGameObject: {}\n")
            with self.assertRaisesRegex(ValueError,"full_scene_header_shape"):SceneText(p)
    def test_changed_file_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d,b"%YAML 1.1\n--- !u!1 &1\nGameObject: {}\n");t=SceneText(p)
            p.write_bytes(p.read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError,"full_scene_changed"):t[t.rows[1][2]:t.rows[1][3]]
    def test_document_budget(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d,b"%YAML 1.1\n--- !u!1 &1\nGameObject: {}\n--- !u!23 &2\nMeshRenderer: {}\n")
            with patch(__name__+".MAX_DOCS",1):
                with self.assertRaisesRegex(ValueError,"full_scene_document_budget"):SceneText(p)
    def test_body_budget(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d,b"%YAML 1.1\n--- !u!1 &1\nGameObject: {}\n");t=SceneText(p)
            with self.assertRaisesRegex(ValueError,"full_scene_body_bound"):t[0:t.size+1]

if __name__=="__main__":unittest.main(verbosity=2)

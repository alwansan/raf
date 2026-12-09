"""Insert only two diagnostic callbacks into the disposable exact owner sources.

No owner branch edits, no skipped SDK/build gates. Verify Git blob identity and
unique byte anchors before writing either file. No private data in output.
"""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

PINS = {
    "AndroidNativeBuild.cs": (
        "978009fd9658df98de57adf612ae0efa625f1bc4",
        b"            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions\n",
        b"            RaftIndependentProof.RaftProofBuildGate.Prepare();\n",
    ),
    "SdkScriptBindingResolver.cs": (
        "5daf4c7d13162c6cce483cec358a66bafe873944",
        b"            foreach (Edit edit in edits) File.WriteAllText(edit.Path, edit.Text, new UTF8Encoding(false));\n",
        b"            RaftIndependentProof.RaftProofSdkTransition.Record(edits.Select(edit => new KeyValuePair<string,string>(edit.Path, edit.Text)), identities.Keys, targets);\n",
    ),
}
CORE = "6a1f8ffacaa24dc82cfb525f17066946c9871bc3"

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()

def need(ok,code):
    if not ok: raise ValueError(code)

def patched(raw,pin,anchor,insert):
    need(blob(raw)==pin,"owner_source_pin")
    need(raw.count(anchor)==1 and insert not in raw,"owner_hook_anchor")
    changed=raw.replace(anchor,insert+anchor,1)
    need(changed.count(insert)==1 and changed.replace(insert,b"",1)==raw,"owner_hook_roundtrip")
    return changed

def stage(source,dest):
    need(source.resolve()!=dest.resolve() and dest.is_dir(),"owner_hook_destination")
    pairs=[]
    for name,(pin,anchor,insert) in PINS.items():
        original=source/name
        target=dest/name
        need(original.is_file() and target.is_file() and not original.is_symlink() and not target.is_symlink(),"owner_source_path")
        raw=original.read_bytes()
        need(target.read_bytes()==raw,"owner_staged_source_drift")
        pairs.append((target,patched(raw,pin,anchor,insert)))
    core=source/"SdkScriptBindingCore.cs"
    need(core.is_file() and not core.is_symlink() and blob(core.read_bytes())==CORE,"owner_core_pin")
    need((dest/core.name).is_file() and not (dest/core.name).is_symlink() and (dest/core.name).read_bytes()==core.read_bytes(),"owner_core_staging")
    for path,raw in pairs: path.write_bytes(raw)

class Controls(unittest.TestCase):
    def test_exact_insert(self):
        raw=b"a\nanchor\nb\n"
        self.assertEqual(patched(raw,blob(raw),b"anchor\n",b"hook\n"),b"a\nhook\nanchor\nb\n")
    def test_wrong_pin(self):
        with self.assertRaisesRegex(ValueError,"owner_source_pin"):
            patched(b"x",blob(b"y"),b"x",b"z")
    def test_ambiguous_anchor(self):
        raw=b"x\nx\n"
        with self.assertRaisesRegex(ValueError,"owner_hook_anchor"):
            patched(raw,blob(raw),b"x\n",b"z\n")
    def test_real_owner_sources(self):
        source=Path("android-port/Editor")
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)
            for name in (*PINS,"SdkScriptBindingCore.cs"):
                (dest/name).write_bytes((source/name).read_bytes())
            stage(source,dest)
            for name,(_,_,insert) in PINS.items():
                self.assertEqual((dest/name).read_bytes().replace(insert,b"",1),(source/name).read_bytes())
            self.assertEqual((dest/"SdkScriptBindingCore.cs").read_bytes(),(source/"SdkScriptBindingCore.cs").read_bytes())
            with self.assertRaisesRegex(ValueError,"owner_staged_source_drift"): stage(source,dest)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--project",type=Path)
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=[__file__])
        return
    need(a.project is not None,"owner_hook_project")
    base=Path(os.environ["RUNNER_TEMP"]).resolve()
    root=a.project.resolve()
    need(root.is_relative_to(base) and root!=base and root.name=="ExportedProject","owner_hook_private_project")
    stage(Path("android-port/Editor"),root/"Assets/Editor/RaftAndroid")
    print("RAFT_INDEPENDENT_OWNER_HOOKS PASS exact_owner_blobs=3 callbacks=2 owner_checks_unchanged=true")
if __name__=="__main__": main()

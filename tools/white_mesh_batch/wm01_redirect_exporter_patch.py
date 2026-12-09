"""Patch only the disposable, SHA-pinned public exporter.
An opt-in exact source owner+pathID skips engine redirection for one Material.
All absent selectors and other classes/identities use the original logic.
"""
import argparse,hashlib,unittest
from pathlib import Path

SOURCE="Source/AssetRipper.Export.UnityProjects/EngineAssets/EngineAssetsExporter.cs"
PIN="74181029996848ae223cc5f8019b6675d1d23170"
OWNER_ENV="RAFT_WM01_MATERIAL_SOURCE_OWNER"
PATH_ENV="RAFT_WM01_MATERIAL_SOURCE_PATH_ID"
ANCHOR="\t\tif (IsEngineFile(asset.Collection.Name, out UnityGuid engineGuid))"
INSERT="""\t\t// WM01 private opt-in: fall through to the ordinary export stack only
\t\t// for the independently authenticated original Material identity.
\t\tstring? wmOwner = System.Environment.GetEnvironmentVariable("RAFT_WM01_MATERIAL_SOURCE_OWNER");
\t\tstring? wmPath = System.Environment.GetEnvironmentVariable("RAFT_WM01_MATERIAL_SOURCE_PATH_ID");
\t\tif (asset is IMaterial && !string.IsNullOrEmpty(wmOwner) &&
\t\t\tstring.Equals(asset.Collection.Name, wmOwner, System.StringComparison.Ordinal) &&
\t\t\tstring.Equals(asset.PathID.ToString(System.Globalization.CultureInfo.InvariantCulture),
\t\t\t\twmPath, System.StringComparison.Ordinal))
\t\t{
\t\t\texportCollection = null;
\t\t\treturn false;
\t\t}
"""

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def render(raw,pin=PIN):
    if blob(raw)!=pin:raise ValueError("pinned_engine_exporter_source")
    s=raw.decode("utf-8")
    if s.count(ANCHOR)!=1 or OWNER_ENV in s or PATH_ENV in s:
        raise ValueError("engine_redirect_anchor")
    return s.replace(ANCHOR,INSERT+ANCHOR).encode("utf-8")

def main():
    p=argparse.ArgumentParser();p.add_argument("--tool-source",type=Path,required=True);a=p.parse_args()
    target=a.tool_source/SOURCE
    if any(x.is_symlink() for x in (target,*target.parents)):raise ValueError("unsafe_exporter_path")
    target.write_bytes(render(target.read_bytes()))
    print("WM01_EXACT_MATERIAL_REDIRECT_PATCH_STAGED=true")

class Controls(unittest.TestCase):
    def test_exact_opt_in_guard(self):
        raw=("head\n"+ANCHOR+"\nend\n").encode()
        out=render(raw,blob(raw)).decode()
        self.assertIn("asset is IMaterial",out)
        self.assertIn("asset.Collection.Name",out)
        self.assertIn("asset.PathID.ToString",out)
        self.assertIn("return false;",out)
        self.assertEqual(out.replace(INSERT,""),raw.decode())
    def test_wrong_pin_and_duplicate_anchor_fail(self):
        raw=ANCHOR.encode()
        with self.assertRaises(ValueError):render(raw)
        doubled=raw+raw
        with self.assertRaises(ValueError):render(doubled,blob(doubled))

if __name__=="__main__":main()

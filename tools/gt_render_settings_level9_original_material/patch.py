"""Temporary exporter experiment: retain one authenticated original Material
instead of a name/shader engine-cache redirect. All other decisions unchanged.
"""
import argparse
import hashlib
from pathlib import Path

REL=Path("Source/AssetRipper.Export.UnityProjects/EngineAssets/EngineAssetsExporter.cs")
BLOB="74181029996848ae223cc5f8019b6675d1d23170"
CACHE_REL=REL.with_name("PredefinedAssetCache.cs")
CACHE_BLOB="5c3f212eacf0762b82fe10222a08738f386090fd"
REDIRECT_REL=REL.parent.parent/"SingleRedirectExportCollection.cs"
REDIRECT_BLOB="58ecf9e070ec09699e83215af024bf5b11df3664"
MARKER="GT_LEVEL9_EXACT_CACHE_MATCH_USE_ORIGINAL"
ENV="RAFT_GT_LEVEL9_ORIGINAL_MATERIAL_ID"
ANCHOR='\t\telse if (Cache.Contains(asset, out long exportID, out UnityGuid guid, out _))\n\t\t{\n'
INSERT='''\t\t\t// GT diagnostic: only the authenticated native scene target.
\t\t\tif (asset is IMaterial && asset.Collection.Name == "sharedassets9.assets" &&
\t\t\t\tlong.TryParse(Environment.GetEnvironmentVariable("RAFT_GT_LEVEL9_ORIGINAL_MATERIAL_ID"),
\t\t\t\t\tSystem.Globalization.NumberStyles.AllowLeadingSign,
\t\t\t\t\tSystem.Globalization.CultureInfo.InvariantCulture, out long originalMaterialId) &&
\t\t\t\toriginalMaterialId != 0 && asset.PathID == originalMaterialId)
\t\t\t{
\t\t\t\tConsole.WriteLine("GT_LEVEL9_EXACT_CACHE_MATCH_USE_ORIGINAL");
\t\t\t\tgoto returnFalse;
\t\t\t}
'''
def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def compose(text):
    if text.count(ANCHOR)!=1 or MARKER in text or ENV in text:
        raise ValueError("engine_cache_anchor")
    out=text.replace(ANCHOR,ANCHOR+INSERT)
    if out.replace(INSERT,"")!=text or out.count(MARKER)!=1 or out.count(ENV)!=1:
        raise ValueError("engine_cache_scope")
    return out

def render(raw):
    if blob(raw)!=BLOB:raise ValueError("engine_exporter_blob_pin")
    return compose(raw.decode("utf-8")).encode("utf-8")

def apply(root):
    root=root.absolute()
    from scripts.w1_stage_zip2_owners import safe
    for rel,expected in ((REL,BLOB),(CACHE_REL,CACHE_BLOB),(REDIRECT_REL,REDIRECT_BLOB)):
        path=root/rel;safe(path)
        if not path.is_file() or blob(path.read_bytes())!=expected:
            raise ValueError("public_engine_code_pin")
    path=root/REL
    old=path.read_bytes();new=render(old)
    path.write_bytes(new)
    if path.read_bytes()!=new:raise ValueError("engine_patch_write")
    return hashlib.sha256(new).hexdigest()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--tool-source",type=Path,required=True)
    x=p.parse_args()
    print("GT_LEVEL9_EXACT_CACHE_EXPERIMENT_SHA256="+apply(x.tool_source))

from pathlib import Path
import sys
from scripts.raft_planar_depth_trial import main, patch, CALL, DEPTH, executable_only

dll, src, dst = sys.argv[1:]
main(dll, src, dst)
text = Path(src).read_bytes().decode('utf-8-sig')
assert __import__('hashlib').sha256(text.encode()).hexdigest() == '8a8df0f074bf9cb63c4bc9abb11fbba5f29e748279fa88511013f2b114c4e63d'
m = CALL.search(executable_only(text))
expression = patch(text)[m.start():m.end()+len(DEPTH)-1]
assert expression.count(DEPTH) == 1
root = Path(dst).parent
cache = root / 'RenderTexturesCache.cs'
source = cache.read_text()
assert source.count('RenderTexturesUpdater.EnsureInstance();') == 1
assert source.count('Utilities.Destroy(') == 2
# No scene lifetime updater in this one-frame fixture; leave keying, queue,
# allocation flags and the original temporary wrapper intact.
cache.write_text(source.replace('RenderTexturesUpdater.EnsureInstance();',';')
                 .replace('Utilities.Destroy(', 'UnityEngine.Object.Destroy('))
Path(dst).write_text("""using UnityEngine;
using UltimateWater.Internal;
internal class Allocator {
    class Target { public RenderTexture Texture; }
    Target _CurrentTarget;
    public Allocator(RenderTexture output){_CurrentTarget=new Target{Texture=output};}
    public TemporaryRenderTexture Allocate(){return """+expression+""";}
}
""")

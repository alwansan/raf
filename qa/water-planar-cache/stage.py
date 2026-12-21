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
code = executable_only(source)
counts = (code.count('class RenderTexturesUpdater'), code.count('RenderTexturesUpdater.EnsureInstance();'),
          code.count('.Destroy()'), code.count('OnApplicationQuit('))
print('RAFT_PLANAR_CACHE_SHAPE', *counts, flush=True)
# Pinned MethodDef 17701 has ExtensionAttribute and forwards its only
# argument directly to UnityEngine.Object.Destroy. Keep the cache verbatim.
# Update and Release each call MethodDef 17702 once. OnApplicationQuit
# delegates to Release (0x060048DB), not a third direct destruction.
if counts != (1, 1, 2, 1):
    raise ValueError('cache owner contract changed')
if code.count('.Destroy(') != 2:
    raise ValueError('unexpected cleanup overload')
Path(dst).write_text("""using UnityEngine;
using UltimateWater.Internal;
namespace UltimateWater.Internal {
    internal static class FixtureCleanup {
        internal static void Destroy(this UnityEngine.Object target) {
            UnityEngine.Object.Destroy(target);
        }
    }
}
internal class Allocator {
    class Target { public RenderTexture Texture; }
    Target _CurrentTarget;
    public Allocator(RenderTexture output){_CurrentTarget=new Target{Texture=output};}
    public TemporaryRenderTexture Allocate(){return """+expression+""";}
}
""")

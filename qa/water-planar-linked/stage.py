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
Path(dst).write_text("""using UnityEngine;
// Narrow adapter for the allocation signature; no cache pooling in this scene.
class Allocator {
    class Target { public RenderTexture Texture; }
    Target _CurrentTarget;
    public Allocator(RenderTexture output){_CurrentTarget=new Target{Texture=output};}
    static class RenderTexturesCache {
        public static RenderTexture GetTemporary(int width,int height,int depthBuffer,RenderTextureFormat format,bool linear,bool uav,bool mipMaps=false){
            if(!linear||uav||mipMaps)throw new System.InvalidOperationException();
            return new RenderTexture(width,height,depthBuffer,format,RenderTextureReadWrite.Linear);
        }
    }
    public RenderTexture Allocate(){return """+expression+""";}
}
""")

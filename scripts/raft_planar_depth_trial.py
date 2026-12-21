"""Isolated Android planar-camera depth trial. Never edit the input assembly."""
import hashlib
from pathlib import Path
import re
import sys
from scripts.instrument_android_runtime_operations import executable_only

PIN = '0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e'
TARGET = r'(?:this\.)?_CurrentTarget\.Texture\.'
CALL = re.compile(
    r'\bRenderTexturesCache\.GetTemporary\(\s*' + TARGET + r'width\s*,\s*'
    + TARGET + r'height\s*,\s*(?P<depth>0)\s*,\s*' + TARGET +
    r'format\s*,\s*(?:linear:\s*)?true\s*,\s*(?:uav:\s*)?false\s*,\s*(?:mipMaps:\s*)?false\s*\)'
)
DEPTH = '\n#if UNITY_ANDROID && !UNITY_EDITOR\n16\n#else\n0\n#endif\n'


def patch(text):
    code = executable_only(text)
    methods = list(re.finditer(r'\bvoid\s+RenderReflection\s*\([^;{}]*\)\s*\{', code))
    calls = list(CALL.finditer(code))
    if len(methods) != 1 or len(calls) != 1:
        raise ValueError('unexpected method or target count')
    m = calls[0]
    start = methods[0].end()
    if start >= m.start() or 'class PlanarReflection' not in code or 'namespace UltimateWater' not in code:
        raise ValueError('unexpected owner')
    level = 1
    for token in code[start:m.start()]:
        level += (token == '{') - (token == '}')
        if level <= 0:
            raise ValueError('not within reflection camera method')
    a, b = m.span('depth')
    return text[:a] + DEPTH + text[b:]


def main(dll, src, out):
    if hashlib.sha256(Path(dll).read_bytes()).hexdigest() != PIN:
        raise ValueError('assembly mismatch')
    original = Path(src).read_bytes().decode('utf-8-sig')
    changed = patch(original)
    m = CALL.search(executable_only(original))
    assert changed.replace(DEPTH, '0', 1) == original
    for invalid in (changed, original + '\n' + m.group(), original.replace('RenderReflection(', 'Other('),
                    original[:m.start('depth')] + '24' + original[m.end('depth'):]):
        try:
            patch(invalid)
        except ValueError:
            continue
        raise ValueError('accepted changed source')
    # Compile only the transformed allocation expression against a recording stub.
    expr = changed[m.start():m.end()+len(DEPTH)-1]
    harness = """
class RenderTexturesCache {
    public static int GetTemporary(int width,int height,int depthBuffer,int format,bool linear,bool uav,bool mipMaps){
        if(width!=64||height!=32||format!=2||!linear||uav||mipMaps)return -1;
        return depthBuffer;
    }
}
class Trial {
    class Target { public Target Texture => this; public int width=64,height=32,format=2; }
    Target _CurrentTarget = new Target();
    int Allocate(){return """ + expr + """;}
    public static int Main(string[] args){return new Trial().Allocate()==int.Parse(args[0])?0:1;}
}
"""
    Path(out).write_text(harness)
    print('RAFT_PLANAR_PATCH_PASS rollback controls 4 source', hashlib.sha256(original.encode()).hexdigest())


if __name__ == '__main__':
    main(*sys.argv[1:])

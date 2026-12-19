"""Guard only original shader registration calls during Editor prefab validation."""
import hashlib
import re
import sys
from pathlib import Path

DLL = '0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e'
TARGETS = {'MaskModule':3, 'DepthModule':1, 'DepthModule2':1, 'UnderwaterIME':4,
           'WaterDropsIME':1, 'WaterSimulationArea':4}
START = '''#if UNITY_EDITOR
        if (UnityEngine.Application.isPlaying || UltimateWater.Internal.ShaderUtility.Instance != null)
        {
#endif
'''
END = '''#if UNITY_EDITOR
        }
#endif
'''


def adapt(text, name):
    hits = list(re.finditer(r'\bvoid\s+OnValidate\s*\([^()]*\)\s*\{\s*\n',text))
    if len(hits) != 1 or 'namespace UltimateWater' not in text:
        raise ValueError(name+': unexpected validation method')
    start = hits[0].end()
    pos = start
    alias = re.match(r'[ \t]*(?:var|ShaderUtility)\s+(\w+)\s*=\s*ShaderUtility\.Instance;\s*\n',text[pos:])
    receiver = r'ShaderUtility\.Instance'
    if alias:
        receiver = re.escape(alias[1])
        pos += alias.end()
    use = re.compile(r'[ \t]*'+receiver+r'\.Use\([\w.]+\);[ \t]*\n')
    for i in range(TARGETS[name]):
        m = use.match(text,pos)
        if not m:
            raise ValueError(name+': unexpected registration '+str(i))
        pos = m.end()
    if use.match(text,pos):
        raise ValueError(name+': extra registration')
    rest = text[pos:].split('}',1)[0]
    if alias and re.search(r'\b'+receiver+r'\b',rest):
        raise ValueError(name+': escaping reference')
    output = text[:start]+START+text[start:pos]+END+text[pos:]
    if output.replace(START,'',1).replace(END,'',1) != text:
        raise ValueError(name+': runtime drift')
    return output


def main(root, dll, apply):
    if hashlib.sha256(dll.read_bytes()).hexdigest()!=DLL:
        raise ValueError('unknown original assembly')
    changes = {}
    for name in TARGETS:
        paths = [x for x in root.rglob(name+'.cs') if 'namespace UltimateWater' in x.read_text('utf-8-sig')]
        if len(paths)!=1:
            raise ValueError(name+': source count '+str(len(paths)))
        path = paths[0]
        raw = path.read_bytes()
        if path.is_symlink() or (apply and not path.with_suffix('.cs.meta').is_file()):
            raise ValueError('unsafe source or missing metadata')
        text = raw.decode('utf8')
        changed = adapt(text,name)
        changes[path] = changed.encode('utf8')
        print('WATER_EDITOR_SOURCE',name,hashlib.sha256(raw).hexdigest(),flush=True)
    if apply:
        for path,raw in changes.items():
            path.write_bytes(raw)
    print('WATER_EDITOR_GUARD methods=6 registrations=14 player_delta=0 applied='+str(apply))


if __name__ == '__main__':
    root,dll,mode=sys.argv[1:]
    if mode not in ('check','apply'):
        raise ValueError('mode')
    main(Path(root),Path(dll),mode=='apply')

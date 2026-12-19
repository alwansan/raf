"""Guard only original shader registration calls during Editor prefab validation."""
import hashlib
import re
import sys
from pathlib import Path

DLL = '0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e'
TARGETS = {'MaskModule':3, 'DepthModule':1, 'DepthModule2':1, 'UnderwaterIME':4,
           'WaterDropsIME':1, 'WaterSimulationArea':4}
PINS = {
    'MaskModule': '009bdd3388c728a3c4ef9810dffb57a86781713e8c57fde45ea42870d19540d1',
    'DepthModule': 'f9301b5dbc84462a325576e17178e6f07990ca85f18c2cab7a258175b42945f7',
    'DepthModule2': 'cab99e91332cbf7ac338ca9c66f50aef7ff62e0a0e58285bae90622fe55062e4',
    'UnderwaterIME': '66db60d6df3508d8299f4108a2bfaab803c729d17fdcf0def0a7b4cb5e7f5437',
    'WaterDropsIME': '70370aed79351ddbb739d6b5d8a8f153c20790b0f9db9671b369888e15537f40',
    'WaterSimulationArea': '93873d28ea435216a4f9899687d3902350811f9f73cc31223ea4c45a08e28131',
}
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
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or hashlib.sha256(raw).hexdigest()!=PINS[name]:
            raise ValueError('unsafe source or missing metadata')
        text = raw.decode('utf8')
        changed = adapt(text,name)
        changes[path] = changed.encode('utf8')
        print('WATER_EDITOR_SOURCE',name,hashlib.sha256(raw).hexdigest(),flush=True)
    if apply:
        for path,raw in changes.items():
            path.write_bytes(raw)
            player = path.read_bytes().replace(START.encode(),b'',1).replace(END.encode(),b'',1)
            if hashlib.sha256(player).hexdigest()!=PINS[path.stem]:
                raise ValueError('player source changed')
    print('WATER_EDITOR_GUARD methods=6 registrations=14 player_delta=0 applied='+str(apply))


if __name__ == '__main__':
    root,dll,mode=sys.argv[1:]
    if mode not in ('check','apply'):
        raise ValueError('mode')
    main(Path(root),Path(dll),mode=='apply')

"""Expose only the last original subshader in an isolated, digest-checked fixture."""
from pathlib import Path
import re

for key in (862,893):
    file=Path(f'tiny/Assets/Resources/D{key}.shader')
    text=file.read_text()
    first,last=[m.start() for m in re.finditer(r'(?im)^\s*SubShader\b',text)]
    before,primary,alternate=text[:first],text[first:last],text[last:]
    if primary.count('HLSLPROGRAM')!=1 or alternate.count('HLSLPROGRAM')!=1:
        raise ValueError('unexpected active program count')
    if primary.count('{')!=primary.count('}') or '_GlobalDisplacementMap3' not in alternate:
        raise ValueError('unexpected subshader boundary')
    if ('_BOUNDED_WATER' in alternate)!=(key==862):
        raise ValueError('alternate keyword mismatch')
    file.write_text(before+'\n'+alternate)
    print('RAFT_ALT_SELECTED',key,'install=false')

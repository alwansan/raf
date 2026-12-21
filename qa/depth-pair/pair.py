"""Private experiment only. No replacement of the original empty slot in source assets."""
from pathlib import Path
import re,hashlib

file=Path('tiny/Assets/Resources/D862.shader')
text=file.read_text()
first,last=[m.start() for m in re.finditer(r'(?im)^\s*SubShader\b',text)]
primary=text[first:last]
alternate=text[last:]
def block(s,token):
    start=re.search(r'(?im)^\s*'+token+r'\s*\{',s)
    assert start
    depth=1
    for i in range(start.end(),len(s)):
        depth+=(s[i]=='{')-(s[i]=='}')
        if depth==0:
            return start.start(),i+1
    raise ValueError('unbalanced block')

_,end=block(primary,'SubShader')
a,b=block(primary,'Pass')
x,y=block(alternate,'Pass')
assert primary[end:].strip()=='' and '_BOUNDED_WATER' not in primary[a:b]
assert '_BOUNDED_WATER' in alternate[x:y] and '_AdditiveMask' in alternate[x:y]
# Preserve both program bodies, the unmasked volume index and fallback.
candidate=text[:first]+primary[:a]+alternate[x:y]+'\n'+primary[a:]+alternate
assert candidate.count('HLSLPROGRAM')==3
file.write_text(candidate)
print('RAFT_PAIR_PRIVATE',hashlib.sha256(candidate.encode()).hexdigest(),'install=false')

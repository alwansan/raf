import hashlib
import io
from pathlib import Path
import sys
from UnityPy.files import SerializedFile
from UnityPy.streams import EndianBinaryReader
import texture2ddecoder as dec

src=Path(sys.argv[1])/'sharedassets0.assets'
data=b''.join(f.read_bytes() for f in sorted(src.glob('part-*')))
assert hashlib.sha256(data).hexdigest()=='0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3'
assets=SerializedFile(EndianBinaryReader(io.BytesIO(data))).objects
m=assets[22].read()
slot=dict(m.m_SavedProperties.m_TexEnvs)['_PatternArray'].m_Texture
assert m.m_Name=='Foundation3' and (slot.m_FileID,slot.m_PathID)==(0,2876)
o=assets[slot.m_PathID]
assert hashlib.sha256(o.get_raw_data()).hexdigest()=='a287efb1e00df0cc9586ae55a9ef2568208f379a3f4663811444cb1e78ec290d'
t=o.read_typetree()
assert (t['m_Format'],t['m_Width'],t['m_Height'],t['m_Depth'],t['m_MipCount'])==(100,1024,1024,2,11)
raw=bytes(t['image data'])
Path('tiny/pattern.bin').write_bytes(raw)
pos=0
with Path('tiny/Assets/Resources/Reference.bytes').open('wb') as out:
    for layer in range(2):
        for mip in range(11):
            w=1024>>mip
            n=((w+3)//4)**2*16
            out.write(dec.decode_bc3(raw[pos:pos+n],w,w))
            pos+=n
assert pos==len(raw)==2796256
print('RAFT_PATTERN_STAGE layers=2 mips=11')

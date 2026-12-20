"""Read only original scene settings and six selected texture payloads. No game data emitted."""
import hashlib
import sys
from pathlib import Path
from UnityPy.files import SerializedFile
from UnityPy.streams import EndianBinaryReader
from PIL import Image, ImageChops
import texture2ddecoder as dec

root=Path(sys.argv[1])
part=45*1024*1024
def owner(name,digest):
    file=root/name
    if file.is_dir():
        from io import BytesIO
        stream=BytesIO(b''.join(f.read_bytes() for f in sorted(file.glob('part-*'))))
    else:
        stream=file.open('rb')
    assert hashlib.file_digest(stream,'sha256').hexdigest()==digest
    stream.seek(0)
    return SerializedFile(EndianBinaryReader(stream))

def unique(asset,kind):
    obj,=[o for o in asset.objects.values() if o.type.name==kind]
    return obj.read_typetree()

def ptr(owner,ref):
    return owner.externals[ref['m_FileID']-1].path,ref['m_PathID']

level=owner('level1','9ca3a83f4d8841d4052a4899d0855a2bb0fcc87d5378b8c50fb17902cd2418a0')
settings=owner('globalgamemanagers','6d1288cd08b91d8c321ed2526503404b64b978819985b9b7fa5a9a146c29a8f5')
global_assets=owner('globalgamemanagers.assets','b549af329d48244d80f28cb3cce6cd0b17769176081c249dc4646e1d62c58e28')
shared=owner('sharedassets0.assets','0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3')
assert ptr(level,unique(level,'RenderSettings')['m_SkyboxMaterial'])==('sharedassets0.assets',8)
sky=shared.objects[8].read().m_Shader
assert shared.externals[sky.m_FileID-1].path=='globalgamemanagers.assets' and sky.m_PathID==15
assert global_assets.objects[15].read().m_ParsedForm.m_Name=='Azure[Sky]/Pixel Dynamic Cloud'
def payload(tex):
    s=tex.m_StreamData
    assert s.path=='sharedassets0.assets.resS'
    path=root/s.path
    offset=s.offset
    if path.is_dir():
        idx,offset=divmod(offset,part)
        assert offset+s.size<=part
        path=path/('part-%05d'%idx)
    with path.open('rb') as f:
        f.seek(offset)
        return f.read(s.size)

import struct

controller = level.objects[12008]
assert controller.type.name=='MonoBehaviour'
raw = controller.get_raw_data()
def ref(n):
    i,p = struct.unpack_from('<iq',raw,n)
    assert i>0
    return level.externals[i-1].path,p
assert ref(16)==('globalgamemanagers.assets',121)
script = global_assets.objects[121].read()
assert (script.m_Namespace,script.m_ClassName)==('UnityEngine.AzureSky','AzureSkyController')
assert ref(140)==('sharedassets0.assets',8)
shader = global_assets.objects[15].read_typetree()['m_ParsedForm']['m_SubShaders'][0]['m_Passes'][0]
names = {v:k for k,v in shader['m_NameIndices']}
slots = {names[x['m_NameIndex']]:(x['m_Index'],x['m_SamplerIndex'],x['m_Dim']) for x in shader['progFragment']['m_CommonParameters']['m_TextureParams']}
assert len(slots)==5
# Offsets from the original controller's serialized public field order.
expected = [
 (80,636,'MoonTexture',(2,1,2),'2528572bb847017cc0fda554a2edc302a8d3a3fa2ece886b8b7af73d2a28983e'),
 (92,973,'SunTexture',(1,0,2),'be3bebf6cf62a88cce90a6782861d1d7cef3b7808e1354035a6ec01b981ec892'),
 (104,992,'CloudNoise',(0,2,2),'df9b7961382f2af0eb334f2f27eddb47459968ff75e6ff301bb44524589c8b6c'),
 (116,2802,'StarfieldTexture',(4,3,4),'415ab42664a288b740223ce74cb103a9f42698db260d748be07709d2fe5af430'),
 (128,2801,'StarNoiseTexture',(3,4,4),'830e7984518189289e7b425bc54f39490b11559dbc6e1f71ed38eed080520229')]
count=0
for offset,key,name,layout,digest in expected:
    assert ref(offset)==('sharedassets0.assets',key)
    assert slots['_Azure_'+name]==layout
    t=shared.objects[key].read()
    assert t.m_ColorSpace==0 and t.m_ImageCount==(6 if layout[2]==4 else 1)
    data=payload(t)
    assert hashlib.sha256(data).hexdigest()==digest
    fmt=t.m_TextureFormat
    codec,decode={10:(1,dec.decode_bc1),12:(3,dec.decode_bc3),25:(7,dec.decode_bc7)}[fmt]
    pos=peak=0
    for face in range(t.m_ImageCount):
        for mip in range(t.m_MipCount):
            w=max(1,t.m_Width>>mip)
            length=((w+3)//4)**2*(8 if fmt==10 else 16)
            partdata=data[pos:pos+length]
            pos+=length
            img=Image.frombytes('RGBA',(w,w),partdata,'bcn',codec)
            alt=Image.frombytes('RGBA',(w,w),decode(partdata,w,w),'raw','BGRA')
            peak=max(peak,max(hi for lo,hi in ImageChops.difference(img,alt).getextrema()))
            count+=1
    print('RAFT_SKY_INPUT',key,'faces',t.m_ImageCount,'mips',t.m_MipCount,'peak',peak,flush=True)
    assert pos==len(data) and peak<=1
assert count==24
print('RAFT_SKY_INPUT_PASS textures=5 subresources=24 runtime_binding=false')

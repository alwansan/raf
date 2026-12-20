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
pins={
    353:'7120d29a22dd998b8d69f3bb0ca561ab7b595aacede42949bea06b5c0e523106',
    799:'5b0bf379fc22a380c8a5a38e40998ca1e6b68b5102f30730f06eba854037d2b6',
    821:'fd503cb04fd2f244b21bbf313154361f964cb6199513d1f0cd394b17980e6ef5',
    899:'acaabdb97b330324eef25184d8201384340dc5dd5be6f7cc763da76bc6360dab',
    1101:'39b1b44073231bb2e7208d6efb0fab84414a074a50f3ad6f410f7e607fa61576',
    1297:'9cf81b5f0b54e4bcad040140f4d5de8451009f3e3349b56b02d12d0d8bb3f534',
}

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
light=unique(level,'Light')
probe=unique(level,'ReflectionProbe')
assert light['m_Enabled'] and light['m_Type']==1 and light['m_Shadows']['m_Type']==2
assert probe['m_Enabled'] and probe['m_Mode']==1 and probe['m_Resolution']==128
q=unique(settings,'QualitySettings')
active=q['m_QualitySettings'][q['m_CurrentQuality']]
assert active['textureQuality']==0 and active['shadows']==2 and active['shadowCascades']==4
assert active['softParticles'] and active['realtimeReflectionProbes']
print('RAFT_SCENE_SOURCE sky_link=true directional_soft=true reflection=128 cascades=4 full_mips=true android_verified=false',flush=True)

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

def inspect(i):
    tex=shared.objects[i].read()
    data=payload(tex)
    assert hashlib.sha256(data).hexdigest()==pins[i]
    assert tex.m_ColorSpace==(0 if i==1101 else 1)
    w=tex.m_Width
    assert w==tex.m_Height
    pos=peak=0
    for mip in range(tex.m_MipCount):
        fmt=tex.m_TextureFormat
        assert fmt in (4,10,12)
        length=w*w*4 if fmt==4 else ((w+3)//4)**2*(8 if fmt==10 else 16)
        raw=data[pos:pos+length]
        assert len(raw)==length
        pos+=length
        if fmt==4:
            img=Image.frombytes('RGBA',(w,w),raw)
            assert img.tobytes()==raw
        else:
            img=Image.frombytes('RGBA',(w,w),raw,'bcn',1 if fmt==10 else 3)
            reader=dec.decode_bc1 if fmt==10 else dec.decode_bc3
            alt=Image.frombytes('RGBA',(w,w),reader(raw,w,w),'raw','BGRA')
            diff=ImageChops.difference(img,alt).getextrema()
            peak=max(peak,max(v for _,v in diff))
        if mip==0:
            ranges=img.getextrema()
            assert any(hi>lo for lo,hi in ranges)
            if i in (353,1297):assert ranges[3][1]>ranges[3][0]
        w=max(1,w//2)
    assert pos==len(data)
    print('RAFT_TEXTURE_SOURCE',i,'mips',tex.m_MipCount,'max_decoder_delta',peak,flush=True)
    return peak

peaks=[inspect(i) for i in pins]
assert max(peaks)<=1
print('RAFT_TEXTURE_SOURCE_PASS exact_payloads=6 android_pixels=false')

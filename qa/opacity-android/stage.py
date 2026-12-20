from pathlib import Path
import hashlib, os, shutil
import UnityPy
from PIL import Image
from scripts import gt_smoke34_source_bound_shader as smoke
from scripts import gt_particle108_unity_bindings as fire
from scripts import t3_particle108_private_shaderlab_variants as variants

root = Path(os.environ['RUNNER_TEMP'])/'t3-original-emitter'
zip2 = Path('zip2-source')
manifest = zip2/'RAFT_FILE_MANIFEST.tsv'
out = Path('tiny/Assets/Resources')
dest = root.parent/'private-smoke'
result = smoke.recover(root,manifest,dest)
shader = dest/'smoke34-original.shader'
assert hashlib.sha256(shader.read_bytes()).hexdigest()==result['candidate_shader_sha256']
shutil.copyfile(shader,out/'smoke.shader')

assets = UnityPy.load(str(root/'Raft_Data/sharedassets0.assets')).file
material=UnityPy.load(str(root/'Raft_Data/sharedassets1.assets')).file
m=material.objects[172].read()
assert m.m_Name=='PoisonCloud' and not m.m_ValidKeywords
def original(ptr,idx):
    assert ptr.m_FileID>0 and material.externals[ptr.m_FileID-1].path=='sharedassets0.assets' and ptr.m_PathID==idx
original(m.m_Shader,2442)
props=m.m_SavedProperties
for slot,idx in [('_MainTex',899),('_MainTexture',920)]:
    tex=dict(props.m_TexEnvs)[slot]
    original(tex.m_Texture,idx)
    assert (tex.m_Scale.x,tex.m_Scale.y,tex.m_Offset.x,tex.m_Offset.y)==(1,1,0,0)
vals=dict(props.m_Floats)
keys=['_AlphaMultiplier','_Distance','_Falloff','_Intensity','_InvFade','_OpacityClamp','_TransitionDistance','_Turbulence_Tiling','_UV_Slide1','_UV_Slide2']
tint=dict(props.m_Colors)['_TintColor']
import struct
assert 0.0658<vals['_OpacityClamp']<0.066
(out/'values.bytes').write_bytes(struct.pack('<14f',*[vals[k] for k in keys],tint.r,tint.g,tint.b,tint.a))
for idx,name,width,mips,fmt,pin in [
    (899,'noise',1024,11,10,'acaabdb97b330324eef25184d8201384340dc5dd5be6f7cc763da76bc6360dab'),
    (920,'mask',512,10,12,'315211a99d9da0920f482c8610c3ffe888ab9bc4e839649f6c9f1d5d961f3331')]:
    t = assets.objects[idx].read()
    assert (t.m_Width,t.m_Height,t.m_MipCount,t.m_TextureFormat,t.m_ColorSpace)==(width,width,mips,fmt,1)
    s = t.m_StreamData
    part,off = divmod(s.offset,45*1024*1024)
    with (zip2/'Raft/Raft_Data'/s.path/('part-%05d'%part)).open('rb') as f:
        f.seek(off)
        data=f.read(s.size)
    assert hashlib.sha256(data).hexdigest()==pin
    pos=0
    with (out/(name+'.bytes')).open('xb') as f:
        for level in range(mips):
            w=width>>level
            length=((w+3)//4)**2*(8 if fmt==10 else 16)
            img=Image.frombytes('RGBA',(w,w),data[pos:pos+length],'bcn',1 if fmt==10 else 3)
            f.write(img.tobytes())
            pos+=length
    assert pos==len(data)
print('RAFT_SMOKE_SOURCE shaders=1 materials=1 mips=21')

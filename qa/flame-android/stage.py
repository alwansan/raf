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
raw = root.parent/'raw'
raw.mkdir()
out = Path('tiny/Assets/Resources')
variants.probe(root,manifest,raw)
for name in ('fire','smoke'):
    dest = root.parent/('private-'+name)
    if name=='fire':
        result = fire.recover(root,manifest,raw,dest)
        shader = dest/'keyword-routed-private.shader'
    else:
        result = smoke.recover(root,manifest,dest)
        shader = dest/'smoke34-original.shader'
    assert hashlib.sha256(shader.read_bytes()).hexdigest()==result['candidate_shader_sha256']
    shutil.copyfile(shader,out/(name+'.shader'))

assets = UnityPy.load(str(root/'Raft_Data/sharedassets0.assets')).file
for key,shader in [(285,2440),(288,2442)]:
    m = assets.objects[key].read()
    assert m.m_Shader.m_PathID==shader and not m.m_ValidKeywords
    props = m.m_SavedProperties
    for slot,idx in [('_MainTex',899),('_MainTexture',1297)]:
        t = dict(props.m_TexEnvs)[slot]
        assert (t.m_Texture.m_FileID,t.m_Texture.m_PathID,t.m_Scale.x,t.m_Scale.y,t.m_Offset.x,t.m_Offset.y)==(0,idx,1,1,0,0)
    tint = dict(props.m_Colors)['_TintColor']
    assert (tint.r,tint.g,tint.b,tint.a)==(1,1,1,1)
    vals = dict(props.m_Floats)
    expected = dict(_Distance=1,_Falloff=.5,_Intensity=.2,_InvFade=1,_TransitionDistance=75,
                    _Turbulence_Tiling=1,_UV_Slide1=-.11,_UV_Slide2=-.11)
    expected.update(dict(_AlphaMultiplier=2,_BloomIntensity=1.5) if key==285 else dict(_AlphaMultiplier=1,_OpacityClamp=0))
    assert all(abs(vals[k]-v)<1e-6 for k,v in expected.items())

for idx,name,width,mips,fmt,pin in [
    (899,'noise',1024,11,10,'acaabdb97b330324eef25184d8201384340dc5dd5be6f7cc763da76bc6360dab'),
    (1297,'mask',512,1,12,'9cf81b5f0b54e4bcad040140f4d5de8451009f3e3349b56b02d12d0d8bb3f534')]:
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
print('RAFT_FLAME_SOURCE shaders=2 materials=2 mips=12')

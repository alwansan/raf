"""Use the production shader verbatim and stage linear source mips in Unity face order."""
import runpy
from pathlib import Path
import tempfile
from scripts.gt_install_water_sky import sky_candidate, sha, PINS

inputs=runpy.run_path('qa/visual-source/sky_inputs.py')
dest=Path('tiny/Assets/Resources')
with tempfile.TemporaryDirectory() as tmp:
    candidate=sky_candidate(inputs['root']/'globalgamemanagers.assets',Path(tmp))
    assert sha(candidate)==PINS[15]
    (dest/'sky.shader').write_bytes(candidate)
for _,idx,name,_,digest in inputs['expected']:
    t=inputs['shared'].objects[idx].read()
    data=inputs['payload'](t)
    assert sha(data)==digest
    fmt=t.m_TextureFormat
    pos=0
    with (dest/(name+'.bytes')).open('xb') as f:
        for face in range(t.m_ImageCount):
            for mip in range(t.m_MipCount):
                w=max(1,t.m_Width>>mip)
                n=((w+3)//4)**2*(8 if fmt==10 else 16)
                f.write(inputs['Image'].frombytes('RGBA',(w,w),data[pos:pos+n],'bcn',{10:1,12:3,25:7}[fmt]).tobytes())
                pos+=n
    assert pos==len(data)
print('RAFT_SKY_STAGE exact_shader=true linear_textures=5')

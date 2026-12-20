"""Resolve the real foundation material slot and retain independent original mips."""
import runpy
from pathlib import Path
from PIL import Image
import texture2ddecoder as dec

source=runpy.run_path('qa/visual-source/check.py')
assets=source['shared'].objects
m=assets[22].read()
assert m.m_Name=='Foundation3' and m.m_Shader.m_FileID==0 and m.m_Shader.m_PathID==2424
slot=dict(m.m_SavedProperties.m_TexEnvs)['_MetallicRPaintMaskGSmoothnessA'].m_Texture
assert (slot.m_FileID,slot.m_PathID)==(0,821)
tex=assets[slot.m_PathID].read()
assert (tex.m_Width,tex.m_Height,tex.m_TextureFormat,tex.m_ColorSpace,tex.m_MipCount)==(1024,1024,12,1,11)
data=source['payload'](tex)
dest=Path('tiny/Assets/Resources')
pos=0
for mip in range(3):
    w=1024>>mip
    block=data[pos:pos+w*w]
    pos+=w*w
    reference=Image.frombytes('RGBA',(w,w),dec.decode_bc3(block,w,w),'raw','BGRA')
    (dest/f'ref{mip}.bytes').write_bytes(reference.tobytes())
    if mip==0:
        assert reference.getextrema()==((0,0),(0,255),(0,255),(9,139))
        Image.frombytes('RGBA',(w,w),block,'bcn',3).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(dest/'Wood.png')

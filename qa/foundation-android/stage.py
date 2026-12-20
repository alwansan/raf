"""Use the authenticated base mip to check Android color transfer after Unity import."""
import runpy
from pathlib import Path
from PIL import Image

source=runpy.run_path('qa/visual-source/check.py')
tex=source['shared'].objects[799].read()
assert tex.m_ColorSpace==1 and tex.m_Width==tex.m_Height==1024
fmt=tex.m_TextureFormat
codec={10:1,12:3}[fmt]
data=source['payload'](tex)[:1024*1024//(2 if fmt==10 else 1)]
img=Image.frombytes('RGBA',(1024,1024),data,'bcn',codec)
dest=Path('tiny/Assets/Resources')
(dest/'reference.bytes').write_bytes(img.tobytes())
img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(dest/'Wood.png')

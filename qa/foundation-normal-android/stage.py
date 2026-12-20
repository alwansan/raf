"""Stage a linear tangent-space PNG and separate original BC3 bytes for runtime comparison."""
import math
import runpy
from pathlib import Path
from PIL import Image
import texture2ddecoder as dec

source=runpy.run_path('qa/visual-source/check.py')
tex=source['shared'].objects[1101].read()
assert tex.m_ColorSpace==0 and tex.m_Width==tex.m_Height==1024 and tex.m_TextureFormat==12
data=source['payload'](tex)[:1024*1024]
dest=Path('tiny/Assets/Resources')
(dest/'reference.bytes').write_bytes(dec.decode_bc3(data,1024,1024))
img=Image.frombytes('RGBA',(1024,1024),data,'bcn',3)
rg=bytearray()
for _,g,_,a in img.getdata():
    z=math.sqrt(max(0,1-(a/127.5-1)**2-(g/127.5-1)**2))
    rg.extend((a,g,round(127.5*(z+1))))
Image.frombytes('RGB',img.size,bytes(rg)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(dest/'Wood.png')

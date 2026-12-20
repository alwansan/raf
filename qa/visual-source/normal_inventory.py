"""Check DXT5nm XY preservation before Unity reimport. Only counts leave CI."""
import hashlib
import io
from pathlib import Path
import sys
from PIL import Image, ImageChops
import texture2ddecoder as dec
from UnityPy.files import SerializedFile
from UnityPy.streams import EndianBinaryReader


def join(name, target, digest):
    check = hashlib.sha256()
    for part in sorted((root/name).glob('part-*')):
        data = part.read_bytes()
        target.write(data)
        check.update(data)
    assert check.hexdigest() == digest
    target.seek(0)
    return target


root = Path(sys.argv[1])
owner = join('sharedassets0.assets', io.BytesIO(),
             '0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3')
assets = SerializedFile(EndianBinaryReader(owner))
import tempfile
maps = mips = pixels = zeros = mixed = peak = 0
with tempfile.TemporaryFile() as out:
    stream = join('sharedassets0.assets.resS', out,
                  '9169e628e6e7c6fcadfc20e8eae92218f9edbb33c573f6cc474f532437b50ff8')
    for key,obj in assets.objects.items():
        if obj.type.name != 'Texture2D':
            continue
        t = obj.read()
        if (t.m_TextureFormat,t.m_LightmapFormat,t.m_ColorSpace) != (12,3,0):
            continue
        s = t.m_StreamData
        if s.size:
            assert s.path == 'sharedassets0.assets.resS'
            stream.seek(s.offset)
            payload = stream.read(s.size)
            assert len(payload)==s.size
        else:
            payload = bytes(t.image_data)
        w,h = t.m_Width,t.m_Height
        offset = risk = nonopaque = 0
        for mip in range(t.m_MipCount):
            size = ((w+3)//4)*((h+3)//4)*16
            block = payload[offset:offset+size]
            assert len(block)==size
            offset += size
            img = Image.frombytes('RGBA',(w,h),block,'bcn',3)
            alt = Image.frombytes('RGBA',(w,h),dec.decode_bc3(block,w,h),'raw','BGRA')
            # AssetRipper UnpackNormal: X from alpha, Y from green,
            # output alpha from red. Zero output alpha risks XY dilation.
            for channel in ('A','G','R'):
                delta = ImageChops.difference(img.getchannel(channel),alt.getchannel(channel))
                peak = max(peak,delta.getextrema()[1])
            hist = img.getchannel('R').histogram()
            risk += hist[0]
            nonopaque += w*h-hist[255]
            pixels += w*h
            mips += 1
            w,h = max(1,w//2),max(1,h//2)
        assert offset==len(payload), (key,offset,len(payload))
        maps += 1
        zeros += risk
        mixed += int(nonopaque>0)
        if nonopaque:
            print('RAFT_NORMAL_ALPHA id',key,'nonopaque',nonopaque,'zero',risk)
print('RAFT_NORMAL_INVENTORY maps',maps,'mips',mips,'pixels',pixels,'nonopaque_maps',mixed,
      'zero_export_alpha',zeros,'max_decoder_delta',peak,'unity_reimport=false')
assert maps==242 and peak<=1

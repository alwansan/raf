"""Measure hypothetical ASTC round trips. Unity's actual per-asset formats are unknown."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from PIL import Image, ImageChops, ImageStat
import texture2ddecoder as dec

block = int(sys.argv[2])
assert block in (4, 6)
source = runpy.run_path(str(Path(__file__).with_name("check.py")))


def measure(i, folder):
    tex = source["shared"].objects[i].read()
    w = tex.m_Width
    fmt = tex.m_TextureFormat
    length = w*w*4 if fmt == 4 else ((w+3)//4)**2*(8 if fmt == 10 else 16)
    raw = source["payload"](tex)[:length]
    if fmt == 4:
        image = Image.frombytes("RGBA", (w,w), raw)
    else:
        image = Image.frombytes("RGBA", (w,w), raw, "bcn", 1 if fmt == 10 else 3)
    png, astc = folder/"source.png", folder/"test.astc"
    image.save(png)
    profile = "-cs" if tex.m_ColorSpace else "-cl"
    subprocess.run(["astcenc", profile, str(png), str(astc), f"{block}x{block}",
                    "-medium", "-j", "2", "-silent"], check=True, timeout=180)
    blob = astc.read_bytes()
    assert blob[:7] == bytes([0x13,0xab,0xa1,0x5c,block,block,1])
    assert blob[7:16] == w.to_bytes(3,"little")*2 + bytes([1,0,0])
    assert len(blob) == 16 + 16*((w+block-1)//block)**2
    result = Image.frombytes("RGBA",(w,w),dec.decode_astc(blob[16:],w,w,block,block),"raw","BGRA")
    diff = ImageChops.difference(image,result)
    rms = [round(x,3) for x in ImageStat.Stat(diff).rms]
    def mask(im):
        return im.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    flips = ImageChops.difference(mask(image),mask(result)).histogram()[255]
    print("RAFT_ASTC_SAMPLE",i,"block",block,"bytes",len(blob)-16,"rgba_rms",rms,
          "alpha128_flips",flips,"pixels",w*w,"profile",profile,flush=True)
    for before,after in zip(image.getextrema(),result.getextrema()):
        if before[1]-before[0] >= 64:
            assert after[1] > after[0], "lost channel variation"
    if image.getextrema()[3] == (255,255):
        assert result.getextrema()[3] == (255,255), "opaque alpha changed"


with tempfile.TemporaryDirectory() as tmp:
    for key in source["pins"]:
        measure(key,Path(tmp))
print("RAFT_ASTC_MEASURED block=%d textures=6 android_rendered=false" % block)

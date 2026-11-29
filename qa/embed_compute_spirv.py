"""Embed exactly four independently validated little-endian SPIR-V modules."""
import pathlib, struct, sys
out=pathlib.Path(sys.argv[1])
names=("first32","second32","first16","second16")
assert len(sys.argv)==6
with out.open("w") as f:
    f.write("#include <stdint.h>\n")
    for name,path in zip(names,sys.argv[2:]):
        data=pathlib.Path(path).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        words=struct.unpack("<"+"I"*(len(data)//4),data)
        assert words[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={\n")
        for i in range(0,len(words),8):
            f.write(",".join(f"0x{x:08x}u" for x in words[i:i+8])+",\n")
        f.write("};\n")

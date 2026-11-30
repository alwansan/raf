"""Bounded, source-free output-shape comparison; never serialize original names or bytes."""
import json
import re
import struct

def require(ok):
    if not ok:
        raise ValueError("unsupported_fragment_output_signature")

def semantic(name, index=None):
    name = name.lower()
    m = re.fullmatch(r"sv_target([0-9]*)", name)
    if m:
        suffix = int(m[1]) if m[1] else None
        target = index if index is not None else (suffix or 0)
        require(0 <= target < 8 and (suffix is None or suffix == target))
        return "target", target
    classes = {"sv_depth": "depth", "sv_depthgreaterequal": "depth_ge",
               "sv_depthlessequal": "depth_le", "sv_coverage": "coverage",
               "sv_stencilref": "stencil"}
    return classes.get(name, "other_system" if name.startswith("sv_") else "other_user"), None

def row(width, name, index=None):
    require(type(width) is int and 1 <= width <= 4)
    kind, target = semantic(name, index)
    return {"width": width, "semantic_class": kind, "target_index": target}

def original_shape(dxbc):
    # SM4/5 signature records: OSGN (24), OSG5 (28, stream),
    # OSG1 (32, stream and minimum precision). No fallback guessing.
    require(len(dxbc) >= 36 and dxbc[:4] == b"DXBC")
    total, count = struct.unpack_from("<II", dxbc, 24)
    table_end = 32 + 4 * count
    require(total == len(dxbc) and 0 < count <= 128 and table_end <= total)
    chunks = []
    layouts = {b"OSGN": (24, 0), b"OSG5": (28, 4), b"OSG1": (32, 4)}
    intervals = []
    for i in range(count):
        start = struct.unpack_from("<I", dxbc, 32 + 4*i)[0]
        require(table_end <= start <= total - 8)
        size = struct.unpack_from("<I", dxbc, start+4)[0]
        end = start+8+size
        require(end <= total and all(end <= a or start >= b for a,b in intervals))
        intervals.append((start,end))
        tag = dxbc[start:start+4]
        if tag in layouts:
            chunks.append((tag, dxbc[start+8:end]))
    require(len(chunks) == 1)
    tag, data = chunks[0]
    stride, prefix = layouts[tag]
    require(len(data) >= 8)
    count, first = struct.unpack_from("<II", data)
    stop = first + count*stride
    require(0 < count <= 32 and first == 8 and stop <= len(data))
    result = []
    for i in range(count):
        rec = first + i*stride
        if prefix:
            require(struct.unpack_from("<I", data, rec)[0] == 0)
        pos = rec+prefix
        name_offset, index = struct.unpack_from("<II", data, pos)
        mask = data[pos+20]
        require(stop <= name_offset < len(data) and 0 < mask <= 15)
        end = data.find(b"\0", name_offset, min(len(data), name_offset+129))
        require(end > name_offset)
        name = data[name_offset:end].decode("ascii")
        require(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name) is not None)
        result.append(row(mask.bit_count(), name, index))
    return result

def translated_shape(fields):
    require(0 < len(fields) <= 32)
    rows = []
    for typ, _name, sem in fields:
        m = re.fullmatch(r"(?:float|int|uint)([1-4]?)", typ)
        require(m is not None)
        rows.append(row(int(m[1] or "1"), sem))
    return rows

def comparison(translated, original):
    def key(r):
        return (r["semantic_class"], -1 if r["target_index"] is None else r["target_index"], r["width"])
    # This is width/class/target-index equality only, never lane or name identity.
    known = all(not r["semantic_class"].startswith("other_") for r in translated+original)
    return known and sorted(map(key, translated)) == sorted(map(key, original))

def collect(passes, variant, get_fields, out):
    require(variant in (0,1) and set(passes) == {2,5})
    rows = []
    for p in (2,5):
        fs, dxbc = passes[p]
        translated = original = None
        eligible = False
        try:
            fields = get_fields(fs, "SPIRV_Cross_Output")
            translated = translated_shape(fields)
            eligible = len(fields) == 1 and fields[0][0] == "float4" and fields[0][2].lower() in ("sv_target","sv_target0")
        except (ValueError, TypeError):
            pass
        try:
            original = original_shape(dxbc)
        except (ValueError, TypeError, struct.error):
            pass
        rows.append({"pass": p, "translated_count": None if translated is None else len(translated),
                     "original_count": None if original is None else len(original),
                     "translated": translated, "original": original,
                     "shape_match": None if translated is None or original is None else comparison(translated,original),
                     "strict_witness_shape_eligible": eligible})
    report = {"variant": variant, "passes": rows, "diagnostic_only": True,
              "channel_mapping_changed": False}
    # The caller must write here before the existing strict witness gate.
    out.write_text(json.dumps(report, sort_keys=True)+"\n")
    return rows

def selftest():
    # Authored synthetic signatures; never original shader data.
    def packet(entries, tag=b"OSGN"):
        stride,prefix = {b"OSGN":(24,0),b"OSG5":(28,4),b"OSG1":(32,4)}[tag]
        data = bytearray(8+stride*len(entries))
        struct.pack_into("<II",data,0,len(entries),8)
        for i,(name,index,mask) in enumerate(entries):
            p=8+i*stride+prefix
            offset=len(data)
            data.extend(name.encode("ascii")+b"\0")
            struct.pack_into("<IIIII",data,p,offset,index,0,3,index)
            data[p+20]=mask
        chunk=tag+struct.pack("<I",len(data))+data
        header=bytearray(36)
        header[:4]=b"DXBC"
        struct.pack_into("<IIII",header,20,1,len(header)+len(chunk),1,len(header))
        return bytes(header+chunk)
    t4=translated_shape([("float4","private_alias","SV_Target0")])
    t2=translated_shape([("float2","another_alias","SV_Target")])
    for tag in (b"OSGN",b"OSG5",b"OSG1"):
        require(comparison(t4,original_shape(packet([("SV_Target",0,15)],tag))))
    require(comparison(t2,original_shape(packet([("SV_Target",0,3)]))))
    require(not comparison(t4,original_shape(packet([("SV_Target",0,3)]))))
    require(not comparison(t4,original_shape(packet([("SV_Target",1,15)]))))
    require(not comparison(t4,original_shape(packet([("SV_Target",0,15),("SV_Depth",0,1)]))))
    require(not comparison(translated_shape([("float","secret_alias","TEXCOORD0")]),
                           original_shape(packet([("PRIVATE_SEMANTIC",0,1)]))))
    for bad in (packet([("SV_Target",0,0)]),packet([("SV_Target",0,16)]),
                packet([("SV_Target",8,15)]),packet([("SV_Target",0,15)])[:-1]):
        try:
            original_shape(bad)
        except ValueError:
            pass
        else:
            raise ValueError("negative_output_signature_control")
    # Both passes must be written even when the first is ineligible.
    import tempfile
    from pathlib import Path
    def synthetic_fields(fs, _):
        return fs
    with tempfile.TemporaryDirectory() as folder:
        dest=Path(folder)/"shape.json"
        rows=collect({2:([("float2","private_alias","SV_Target0")],packet([("SV_Target",0,3)])),
                      5:([("float4","other_alias","SV_Target1")],packet([("SV_Target",1,15)]))},
                     0,synthetic_fields,dest)
        require([r["pass"] for r in rows]==[2,5] and all(r["shape_match"] for r in rows)
                and not any(r["strict_witness_shape_eligible"] for r in rows)
                and "private_alias" not in dest.read_text() and "other_alias" not in dest.read_text()
                and "SV_Target" not in dest.read_text())
        rows=collect({2:([("float4","a","SV_Target0")],b"bad"),
                      5:([("float4","b","SV_Target0")],packet([("SV_Target",0,15)]))},
                     1,synthetic_fields,dest)
        require(rows[0]["shape_match"] is None and rows[1]["shape_match"] is True
                and rows[1]["strict_witness_shape_eligible"] is True)
    print("GT_FRAGMENT_OUTPUT_SHAPE_14_CONTROLS_PASS")

if __name__ == "__main__":
    selftest()

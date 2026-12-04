"""Authored saved-native-format boundary check, no original assets or Unity.
Exact saved_native, sampler and array_source excerpts from GT 215f66066b3d6ac3a0b719344f8d1e66c583da0e.
Stub independent binary reader and metadata identity.
"""
import json, math, re, sys, tempfile, types
from pathlib import Path

def need(ok,reason):
    if not ok:raise ValueError(reason)

def sampler(tree):
    s=tree.get("m_TextureSettings")
    need(isinstance(s,dict),"source_sampler")
    result={}
    for key,dest,limit in (("m_FilterMode","filter",2),("m_Aniso","aniso",16),("m_WrapU","wrapU",3),("m_WrapV","wrapV",3),("m_WrapW","wrapW",3)):
        v=s.get(key);need(type(v) is int and 0<=v<=limit,"source_sampler_enum");result[dest]=v
    bias=s.get("m_MipBias")
    need(type(bias) in (int,float) and math.isfinite(bias) and abs(bias)<=32,"source_sampler_bias")
    result["bias"]=float(bias)
    name=tree.get("m_Name")
    need(type(name) is str and 0<len(name)<=1024 and "\x00" not in name,"source_name")
    result["name"]=name
    return result

def array_source(tree):
    result = {}
    for key in ("m_Width","m_Height","m_Depth","m_MipCount"):
        value = tree.get(key)
        if type(value) is not int or not 0 < value <= 65536:
            raise ValueError("invalid_selected_array_geometry")
        result[key[2:].lower()] = value
    fmt = tree.get("m_Format", tree.get("m_TextureFormat"))
    result["format_enum"] = fmt if type(fmt) is int and 0 <= fmt <= 65535 else None
    stream = tree.get("m_StreamData")
    size = stream.get("size") if isinstance(stream, dict) else None
    result["stream_bytes"] = size if type(size) is int and 0 <= size <= 2**40 else None
    inline = tree.get("m_ImageData", tree.get("image data"))
    result["inline_data_bytes"] = len(inline) if isinstance(inline,(bytes,bytearray,list,tuple)) else None
    result["explicit_empty_stream_and_inline"] = result["stream_bytes"] == 0 and result["inline_data_bytes"] == 0
    result["payload_presence_unknown"] = result["stream_bytes"] is None or result["inline_data_bytes"] is None
    return result

old=types.SimpleNamespace(reg=types.SimpleNamespace(read=lambda p:p.read_text(),meta_identity=lambda t:(re.search(r'(?m)^guid: ([0-9a-f]{32})$',t)[1],False)))
grid=types.SimpleNamespace(obs=types.SimpleNamespace(array_source=array_source))

def saved_native(path,meta,row,raw):
    """Independent binary reader, no guessed offsets or external sidecar."""
    import UnityPy
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=128*1024**2,"saved_extent")
    data=old.reg.read(meta);g,folder=old.reg.meta_identity(data)
    need(g==row["guid"] and not folder and len(re.findall(r"(?m)^NativeFormatImporter:[ \t]*$",data))==1,"saved_meta")
    obj=[o for o in UnityPy.load(str(path)).objects if o.type.name=="Texture2DArray"]
    need(len(obj)==1 and obj[0].path_id==row["fileId"],"saved_class_id")
    tree=obj[0].read_typetree(check_read=False)
    desc=grid.obs.array_source(tree)
    need((desc["width"],desc["height"],desc["depth"],desc["mipcount"])==(row["width"],row["height"],row["depth"],row["mips"]),"saved_geometry")
    payload=tree.get("m_ImageData",tree.get("image data"))
    need(isinstance(payload,(bytes,bytearray,list,tuple)) and len(payload)==len(raw),"saved_inline_extent")
    stream=tree.get("m_StreamData")
    need(isinstance(stream,dict) and stream.get("size")==0 and stream.get("offset")==0 and not stream.get("path"),"saved_stream")
    need(bytes(payload)==raw,"saved_native_bytes")
    want={k:row[k] for k in ("name","filter","aniso","wrapU","wrapV","wrapW","bias")}
    need(sampler(tree)==want,"saved_sampler")
    return desc["depth"]*desc["mipcount"],len(raw)

def format_guard(desc,row):
    need(type(row.get("linear")) is bool,"saved_expected_color_space")
    want=101 if row["linear"] else 100
    need(type(desc.get("format_enum")) is int and desc["format_enum"]==want,"saved_graphics_format")

def main():
    import copy
    import inspect
    import hashlib
    module=types.ModuleType('UnityPy')
    sys.modules['UnityPy']=module
    raw=bytes(range(16))
    base=dict(m_Width=4,m_Height=4,m_Depth=1,m_MipCount=1,m_Format=100,m_Name='Authored',m_ImageData=raw,m_StreamData=dict(size=0,offset=0,path=''),m_TextureSettings=dict(m_FilterMode=1,m_Aniso=1,m_WrapU=0,m_WrapV=0,m_WrapW=0,m_MipBias=0.0))
    row=dict(guid='a'*32,fileId=18700000,width=4,height=4,depth=1,mips=1,linear=False,name='Authored',filter=1,aniso=1,wrapU=0,wrapV=0,wrapW=0,bias=0.0)
    cases=[('srgb_exact',False,100,True),('linear_exact',True,101,True),('srgb_to_linear',False,101,False),('linear_to_srgb',True,100,False),('unsupported_enum',False,12,False),('unknown_enum',False,0,False),('missing_format',False,None,False),('float_format',False,100.0,False),('bool_format',False,True,False),('string_format',False,'100',False),('missing_expected_linear',None,100,False),('truthy_expected_linear',1,101,False)]
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'a.asset';p.write_bytes(b'authored fixture, not a Unity file');m=p.with_name(p.name+'.meta');m.write_text('guid: '+'a'*32+'\nNativeFormatImporter:\n')
        for name,linear,fmt,want in cases:
            t=copy.deepcopy(base);r=copy.deepcopy(row)
            if fmt is None:t.pop('m_Format')
            else:t['m_Format']=fmt
            if linear is None:r.pop('linear')
            else:r['linear']=linear
            module.load=lambda path:types.SimpleNamespace(objects=[types.SimpleNamespace(type=types.SimpleNamespace(name='Texture2DArray'),path_id=18700000,read_typetree=lambda **kw:t)])
            old_pass=saved_native(p,m,r,raw)==(1,16)
            try:format_guard(array_source(t),r);guard_pass=True
            except ValueError:guard_pass=False
            rows.append(dict(case=name,old_accepts=old_pass,guard_accepts=guard_pass,expected=want,pass_=old_pass and guard_pass==want))
    assert all(r['pass_'] for r in rows),rows
    print(json.dumps(dict(controls=len(rows),passed=sum(r['pass_'] for r in rows),old_residual_acceptances=sum(r['old_accepts'] and not r['expected'] for r in rows),source_fragment_sha256=hashlib.sha256(inspect.getsource(saved_native).encode()).hexdigest(),rows=rows),sort_keys=True))
if __name__=='__main__':main()

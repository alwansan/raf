"""Bundle-only signed PathID parsing. Do not change original-source B05 rules.
Negative signed IDs are not automatically valid: the caller must resolve the
exact local object and expected type/identity. No string conversion or fallback.
"""
import math,struct
def signed_pptr(v):
    if type(v) is not dict or set(v)!={"m_FileID","m_PathID"}:raise ValueError("bundle_pointer_shape")
    fid,pid=v["m_FileID"],v["m_PathID"]
    if type(fid) is not int or type(pid) is not int or not 0<=fid<2**31 or not -2**63<=pid<2**63 or (fid and not pid):
        raise ValueError("bundle_pointer_component")
    return fid,pid

def uv_bits(uv):
    if len(uv)!=4 or any(type(x) not in (float,int) or not math.isfinite(x) for x in uv):raise ValueError("bundle_uv_schema")
    return [struct.unpack("<i",struct.pack("<f",x))[0] for x in uv]

def bundle_texenvs(entries):
    if type(entries) is not list:raise ValueError("bundle_texture_slots_schema")
    out={}
    for row in entries:
        if isinstance(row,(list,tuple)) and len(row)==2:name,v=row
        elif type(row) is dict and set(row)=={"m_First","m_Second"}:name,v=row["m_First"],row["m_Second"]
        else:raise ValueError("bundle_texture_slot_shape")
        if type(name) is not str or not name or name in out or type(v) is not dict or not {"m_Texture","m_Scale","m_Offset"}<=set(v):
            raise ValueError("bundle_texture_slot_identity")
        uv=[]
        for k in ("m_Scale","m_Offset"):
            vec=v[k]
            if type(vec) is not dict or set(vec)!={"x","y"}:raise ValueError("bundle_uv_schema")
            uv.extend((vec["x"],vec["y"]))
        uv_bits(uv)
        out[name]=(signed_pptr(v["m_Texture"]),tuple(uv))
    return out

def exact_local(owner,pointer,target):
    fid,pid=pointer
    return fid==0 and pid!=0 and pid==target.path_id and owner.assets_file is target.assets_file and owner.assets_file.objects.get(pid) is target

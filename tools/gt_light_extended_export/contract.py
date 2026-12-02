"""Exact scalar and cookie comparison contract from pinned level30 extended audit."""
from collections import Counter
import math
from tools.gt_light_same_export.audit import require
from tools.gt_original_light_hierarchy.audit import flag

FIELDS=(
 ("shadow_type","m_Shadows.m_Type","enum_shadow",True),
 ("shadow_resolution","m_Shadows.m_Resolution","enum_resolution",True),
 ("shadow_custom_resolution","m_Shadows.m_CustomResolution","int",False),
 ("shadow_strength","m_Shadows.m_Strength","float",True),
 ("shadow_bias","m_Shadows.m_Bias","float",True),
 ("shadow_normal_bias","m_Shadows.m_NormalBias","float",True),
 ("shadow_near_plane","m_Shadows.m_NearPlane","float",True),
 ("culling_mask","m_CullingMask.m_Bits","mask",True),
 ("render_mode","m_RenderMode","enum_render",True),
 ("spot_angle","m_SpotAngle","float",True),
 ("bounce_intensity","m_BounceIntensity","float",True),
 ("cookie_size","m_CookieSize","float",False),
 ("inner_spot_angle","m_InnerSpotAngle","float",False),
 ("color_temperature","m_ColorTemperature","float",False),
 ("use_color_temperature","m_UseColorTemperature","bool",False),
 ("lightmap_bake_type","m_Lightmapping","enum_bake",False))
BY_NAME={name:(path,typ,needed) for name,path,typ,needed in FIELDS}
TYPES={"enum_shadow":{0,1,2},"enum_resolution":{-1,0,1,2,3},"enum_render":{0,1,2},"enum_bake":{1,2,4}}

def field_value(d,path,typ):
    for part in path.split("."):
        if not isinstance(d,dict) or part not in d:return None,"missing"
        d=d[part]
    if typ=="bool":
        x,_=flag(d)
        return (int(x),"known") if type(x) is bool else (None,"schema")
    if typ=="float":
        return (float(d),"known") if type(d) in (int,float) and math.isfinite(d) and abs(d)<=1e20 else (None,"schema")
    if type(d) is not int:return None,"schema"
    if typ=="mask":
        return (d&0xffffffff,"known") if -(1<<31)<=d<1<<32 else (None,"schema")
    if typ in TYPES:return (d,"known") if d in TYPES[typ] else (None,"schema")
    return (d,"known") if -(1<<31)<=d<1<<31 else (None,"schema")

def equal(x,y,typ):
    return math.isclose(x,y,rel_tol=2e-6,abs_tol=2e-5) if typ=="float" else x==y

def null_pointer(d,source):
    if not isinstance(d,dict):return "unknown"
    k="m_PathID" if source else "fileID"
    if type(d.get(k)) is not int:return "unknown"
    if d[k]!=0:return "nonnull_unresolved"
    if source:return "null" if type(d.get("m_FileID")) is int and d["m_FileID"]==0 else "unknown"
    return "null" if set(d)=={"fileID"} else "unknown"

def compare_row(src,actual):
    rows=[]
    for name,path,typ,needed in FIELDS:
        sv,ss=field_value(src,path,typ);av,ats=field_value(actual,path,typ)
        st=("equal" if equal(sv,av,typ) else "drift") if ss==ats=="known" else "unknown"
        rows.append(dict(name=name,kind=typ,required=needed,source_state=ss,export_state=ats,
                         source_value=sv,export_value=av,comparison=st))
    cookie_s=null_pointer(src.get("m_Cookie"),True);cookie_e=null_pointer(actual.get("m_Cookie"),False)
    # Non-null references need a separate typed identity join, not pointer-presence equivalence.
    cookie_state="equal_null" if cookie_s==cookie_e=="null" else "null_drift" if cookie_s=="null" and cookie_e=="nonnull_unresolved" else "unresolved"
    return rows,dict(source=cookie_s,export=cookie_e,comparison=cookie_state)

def aggregate(cases):
    counts={name:Counter() for name in BY_NAME};cookies=Counter();active_shadow_types=Counter();all_shadow_types=Counter()
    for c in cases:
        require(len(c["fields"])==len(FIELDS) and [x["name"] for x in c["fields"]]==list(BY_NAME),"field_population")
        for row in c["fields"]:
            name=row["name"];path,typ,required=BY_NAME[name]
            require(row["kind"]==typ and row["required"] is required and row["comparison"] in ("equal","drift","unknown"),"field_schema")
            counts[name][row["comparison"]]+=1
            if row["source_state"]!="known":counts[name]["source_"+row["source_state"]]+=1
            if row["export_state"]!="known":counts[name]["export_"+row["export_state"]]+=1
        cookies[c["cookie"]["comparison"]]+=1
        st=c["fields"][0];label=str(st["source_value"]) if st["source_state"]=="known" else "unknown"
        require(label in {"0","1","2","unknown"},"shadow_type_schema")
        all_shadow_types[label]+=1
        if c["effective_active"]:active_shadow_types[label]+=1
    return dict(fields={k:dict(v) for k,v in counts.items()},cookie_pointer_observations=dict(cookies),
                source_shadow_type_population=dict(all_shadow_types),active_source_shadow_type_population=dict(active_shadow_types),
                required_source_export_equal=sum(counts[k]["equal"] for k,(_,_,need) in BY_NAME.items() if need),
                required_source_export_expected=len(cases)*sum(need for _,_,need in BY_NAME.values()),
                optional_source_export_equal=sum(counts[k]["equal"] for k,(_,_,need) in BY_NAME.items() if not need),
                optional_source_export_unknown=sum(counts[k]["unknown"] for k,(_,_,need) in BY_NAME.items() if not need),
                all_source_export_drift=sum(v["drift"] for v in counts.values())+cookies["null_drift"])

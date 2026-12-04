"""Source-free name boundary regression; no Unity or original payload."""
import math, json, copy

def need(ok, reason):
    if not ok: raise ValueError(reason)

def sampler(tree):
    s=tree.get("m_TextureSettings")
    need(isinstance(s,dict),"source_sampler")
    result={}
    for key,dest,limit in (("m_FilterMode","filter",2),("m_Aniso","aniso",16),("m_WrapU","wrapU",3),("m_WrapV","wrapV",3),("m_WrapW","wrapW",3)):
        v=s.get(key);need(type(v) is int and 0<=v<=limit,"source_sampler_"+dest);result[dest]=v
    bias=s.get("m_MipBias")
    need(type(bias) in (int,float) and math.isfinite(bias) and abs(bias)<=32,"source_sampler_bias")
    result["bias"]=float(bias)
    name=tree.get("m_Name")
    need(type(name) is str and 0<len(name)<=1024 and "\x00" not in name,"source_name")
    result["name"]=name
    return result

# Exact old source function, proposed change to allow explicit empty name only.
import inspect, hashlib
fragment=inspect.getsource(sampler)
namespace={"need":need,"math":math}
exec(fragment.replace('0<len(name)<=1024','len(name)<=1024'),namespace)
proposed=namespace['sampler']
base=dict(m_TextureSettings=dict(m_FilterMode=2,m_Aniso=4,m_WrapU=1,m_WrapV=2,m_WrapW=0,m_MipBias=.25))
MISSING=object()
cases=[('ordinary','Authored',True,True),('empty','',False,True),('space_only',' ',True,True),('boundary','x'*1024,True,True),('overlong','x'*1025,False,False),('missing',MISSING,False,False),('null',None,False,False),('integer',0,False,False),('bool',False,False,False),('list',[],False,False),('bytes',b'',False,False),('nul','a\0b',False,False)]
def run(f,t):
    try:return f(t),None
    except ValueError as e:return None,str(e)
rows=[]
for label,value,old_ok,new_ok in cases:
    t=copy.deepcopy(base)
    if value is not MISSING:t['m_Name']=value
    before=copy.deepcopy(t)
    a,ae=run(sampler,t);b,be=run(proposed,t)
    ok=(a is not None)==old_ok and (b is not None)==new_ok and t==before
    if b is not None:ok=ok and b['name']==value and (a is None or a==b)
    if ae:ok=ok and ae=='source_name'
    if be:ok=ok and be=='source_name'
    rows.append(dict(case=label,old_accept=a is not None,new_accept=b is not None,passed=ok))
for label,field,value in [('invalid_filter','m_FilterMode',3),('invalid_aniso','m_Aniso',17),('invalid_wrap','m_WrapW',4),('invalid_bias','m_MipBias',float('inf')),('bool_enum','m_FilterMode',True)]:
    t=copy.deepcopy(base);t['m_Name']='';t['m_TextureSettings'][field]=value
    a,ae=run(sampler,t);b,be=run(proposed,t)
    rows.append(dict(case=label,old_accept=a is not None,new_accept=b is not None,passed=a is None and b is None and ae==be and ae!='source_name'))
assert all(r['passed'] for r in rows),rows
print(json.dumps(dict(controls=len(rows),passed=sum(r['passed'] for r in rows),fragment_sha256=hashlib.sha256(fragment.encode()).hexdigest(),rows=rows),sort_keys=True))

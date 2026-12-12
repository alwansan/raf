"""Exact private source name join; no original names or per-name rows exported."""
import argparse,contextlib,io,json,sys
from pathlib import Path
from collections import Counter
from scripts.gt_original_volumetric_extra_pass import select
from scripts.gt_original_postfx_vendor_topology import SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,manifest,fingerprint,safe,need

PRIOR=Path("clients/GT/sessions/20261212-volumetric-managed-material-consumers-actual-48982993386.json")
INTEGRATION=Path("clients/GT/sessions/20261209-volumetric-extra-pass-integration-actual-48289326016.json")
FLAGS=dict(raw_names_or_values_exported=False,texture_runtime_binding_verified=False,material_runtime_contents_verified=False,interprocedural_order_verified=False,texture_value_provenance_verified=False,engine_implicit_binding_verified=False,production=False,game=False,device=False,XAPK=False)

def names(p):
    rows=p["m_NameIndices"]
    need(type(rows) is list and len(rows)<=4096,"texture_name_rows")
    out={}
    for n,i in rows:
        need(type(n) is str and 0<len(n)<=1024 and type(i) is int and 0<=i<=65535 and i not in out and n not in out.values(),"texture_name_index")
        out[i]=n
    return out

def texture_rows(prog,n):
    p=prog["m_CommonParameters"];rows=p["m_TextureParams"]
    need(type(rows) is list and len(rows)<=4096,"texture_rows")
    out=Counter()
    for r in rows:
        k=r["m_NameIndex"];need(type(k) is int and k in n,"texture_index")
        out[n[k]]+=1
    return out

def classify(rows,vertex,fragment,props):
    need(type(rows) is list and len(rows)>0,"texture_private_rows")
    seen=set();bins=[0]*4;stage=[0]*4;order=[0]*4
    frag_order=[0]*4
    for r in rows:
        need(type(r) is dict and set(r)=={"name","same_method","normal_cfg_can_reach_pass12","normal_cfg_dominates_pass12"},"texture_private_schema")
        n=r["name"];s,c,d=(r[k] for k in ("same_method","normal_cfg_can_reach_pass12","normal_cfg_dominates_pass12"))
        need(type(n) is str and 0<len(n)<=1024 and n not in seen and all(type(x) is bool for x in (s,c,d)) and (not d or c) and (not c or s),"texture_private_identity")
        seen.add(n)
        # Order classes: different method, same but no path, can reach but not dominating, dominates.
        o=3 if d else 2 if c else 1 if s else 0;order[o]+=1
        v,f=n in vertex,n in fragment
        stage[int(v)+2*int(f)]+=1
        if f:frag_order[o]+=1
        bins[0 if n not in props else 1 if props[n]==4 else 2]+=1
    return dict(managed_texture_keys=len(seen),vertex_texture_rows=sum(vertex.values()),fragment_texture_rows=sum(fragment.values()),
      vertex_distinct_names=len(vertex),fragment_distinct_names=len(fragment),
      vertex_ambiguous_names=sum(v!=1 for v in vertex.values()),fragment_ambiguous_names=sum(v!=1 for v in fragment.values()),
      stage_columns=["neither","vertex_only","fragment_only","both"],stage_counts=stage,
      order_columns=["different_method","same_method_no_normal_path","normal_path_not_dominating","normal_cfg_dominates"],order_counts=order,
      fragment_match_order_counts=frag_order,fragment_missing_managed_setter_names=len(set(fragment)-seen),
      fragment_unique_name_matches=sum(fragment[n]==1 for n in seen&set(fragment)),
      property_columns=["not_declared","texture_declared","other_type_declared"],property_counts=bins[:3],**FLAGS)

def calibrate():
    def row(n,s=False,c=False,d=False):return dict(name=n,same_method=s,normal_cfg_can_reach_pass12=c,normal_cfg_dominates_pass12=d)
    rs=[row("A",True,True,True),row("B",True,True),row("C",True),row("D")]
    q=classify(rs,Counter({"A":1,"D":1}),Counter({"A":1,"B":2,"Z":1}),{"A":4,"C":2})
    need(q["stage_counts"]==[1,1,1,1] and q["order_counts"]==[1,1,1,1],"texture_fixture_partition")
    need(q["fragment_match_order_counts"]==[0,0,1,1] and q["fragment_missing_managed_setter_names"]==1,"texture_fixture_order")
    need(q["fragment_unique_name_matches"]==1 and q["fragment_ambiguous_names"]==1 and q["property_counts"]==[2,1,1],"texture_fixture_ambiguity")
    need(classify([row("a")],Counter(),Counter({"A":1}),{})["stage_counts"]==[1,0,0,0],"texture_fixture_exact_case")
    for bad in ([row("A"),row("A")],[row("A",False,True)],[row("A",True,False,True)]):
        rejected=False
        try:classify(bad,Counter(),Counter(),{})
        except ValueError:rejected=True
        need(rejected,"texture_fixture_invalid")
    need(names({"m_NameIndices":[("A",4)]})=={4:"A"},"texture_fixture_name_index")
    need(texture_rows({"m_CommonParameters":{"m_TextureParams":[{"m_NameIndex":4}]}},{4:"A"})==Counter({"A":1}),"texture_fixture_rows")
    print("GT_TEXTURE_SOURCE_JOIN_CONTROLS_PASS=9")

def run(a):
    import UnityPy
    r=json.loads(PRIOR.read_text());q=r["observed"]
    need(r["run"]==48982993386 and r["conclusion"]=="success" and r["artifact_digest_locally_verified"] and q["receiver_counts"]==[5]+[0]*10 and q["distinct_literal_or_direct_id_names"]==5,"texture_prior")
    i=json.loads(INTEGRATION.read_text())["observed"];need(i["original_pass_ordinal"]==12 and i["integration"]["texture_reference_comparison"]["original_texture_names"]==2,"texture_integration_prior")
    managed=json.loads(a.private_keys.read_text());need(len(managed)==5,"texture_managed_population")
    m=manifest(a.zip2);pins={};matches=[];count=0
    for owner,pin in SHADER_OWNERS.items():
        p=a.source/owner;safe(p);need(m.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(p)==pin,"texture_source_pin");pins[p]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for o in env.file.objects.values():
                if o.type.name!="Shader":continue
                count+=1;need(count<=ORIGINAL_SHADER_OBJECTS,"texture_shader_population")
                t=o.read_typetree(check_read=True)
                if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur":matches.append(t)
            del env
        need(fingerprint(p)==pin,"texture_rehash")
    need(count==165 and len(pins)==14 and len(matches)==1,"texture_source_identity")
    tree=matches[0];p=select(tree);n=names(p)
    v=texture_rows(p["progVertex"],n);f=texture_rows(p["progFragment"],n)
    need(len(f)==2,"texture_fragment_prior_count")
    props={}
    for x in tree["m_ParsedForm"]["m_PropInfo"]["m_Props"]:
        k=x["m_Name"];typ=x["m_Type"];need(type(k) is str and k not in props and type(typ) is int,"texture_property_shape");props[k]=typ
    need(len(props)==1,"texture_property_prior_count")
    q=classify(managed,v,f,props)
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"texture_final_rehash")
    q.update(status="OBSERVED_ORIGINAL_TEXTURE_NAME_JOIN",original_shader_objects=count,original_owners_rehashed=len(pins),
      original_owner_bytes=sum(x[0] for x in pins.values()),original_pass_ordinal=12,original_property_count=len(props),prior_managed_run=48982993386,prior_integration_run=48289326016)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_ORIGINAL_TEXTURE_NAME_JOIN_OBSERVED")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","private-keys","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        if a.selftest:calibrate()
        else:run(a)
    except Exception as e:
        if a.selftest:raise
        print("GT_TEXTURE_SOURCE_JOIN_INCONCLUSIVE "+type(e).__name__,file=sys.stderr);raise SystemExit(2) from None

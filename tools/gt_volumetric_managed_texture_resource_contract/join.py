"""Exact private source name join; no original names or per-name rows exported."""
import argparse,contextlib,io,json,sys
from pathlib import Path
from collections import Counter
from scripts.gt_original_volumetric_extra_pass import select
from scripts.gt_original_postfx_vendor_topology import SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,manifest,fingerprint,safe,need

PRIOR=Path("clients/GT/sessions/20261212-volumetric-managed-material-consumers-actual-48982993386.json")
INTEGRATION=Path("clients/GT/sessions/20261209-volumetric-extra-pass-integration-actual-48289326016.json")
NAME_PRIOR=Path("clients/GT/sessions/20261212-volumetric-managed-texture-source-join-actual-48984014065.json")
VALUE_PRIOR=Path("clients/GT/sessions/20261212-volumetric-managed-texture-value-provenance-actual-48984974556.json")
WRITER_PRIOR=Path("clients/GT/sessions/20261212-volumetric-managed-texture-field-writers-actual-48985916705.json")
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


VALUE_COLUMNS=["unknown","null","typed_parameter","exact_owner_field_load","render_texture_get_temporary","typed_engine_return","direct_same_module_typed_return","other_typed_return","typed_texture_constructor"]
RELATION_COLUMNS=["unavailable_or_unknown","different_static_producer","same_static_producer","conditional_same_field_different_load"]
BASE_KEYS={"name","same_method","normal_cfg_can_reach_pass12","normal_cfg_dominates_pass12"}
EXTRA_KEYS={"value_kind","exact_draw_operands_admitted","draw_source_kind","draw_destination_kind","source_relation","destination_relation","direct_draw_to_setter_calls","direct_draw_to_setter_dominates_pass12","direct_setter_to_draw_calls","direct_setter_dominates_draw_call","setter_dominates_normal_returns"}
def value_summary(rows,fragment):
    need(type(rows) is list and len(rows)>0,"value_rows")
    total=[0]*9;frag=[0]*9;rs=[0]*4;rd=[0]*4
    same=other=forward=forward_dom=reverse=reverse_dom=returns=0
    draw=set()
    for r in rows:
        need(type(r) is dict and set(r)==BASE_KEYS|EXTRA_KEYS,"value_schema")
        k=r["value_kind"];a=r["source_relation"];b=r["destination_relation"]
        x=r["draw_source_kind"];y=r["draw_destination_kind"];z=r["exact_draw_operands_admitted"]
        need(all(type(n) is int and 0<=n<9 for n in (k,x,y)) and all(type(n) is int and 0<=n<4 for n in (a,b)) and type(z) is bool,"value_categories")
        need(z or (x==y==a==b==0),"value_unadmitted_blit")
        need(r["same_method"] or a==b==0,"value_cross_method_relation")
        need((a==0 or k>1 and x>1) and (b==0 or k>1 and y>1),"value_known_relation")
        u,v,w,t=(r[n] for n in ("direct_draw_to_setter_calls","direct_draw_to_setter_dominates_pass12","direct_setter_to_draw_calls","direct_setter_dominates_draw_call"))
        need(all(type(n) is int and 0<=n<=4096 for n in (u,v,w,t)) and v<=u and t<=w and (not r["same_method"] or u==v==w==t==0),"value_call_edges")
        need(type(r["setter_dominates_normal_returns"]) is bool,"value_returns")
        draw.add((z,x,y));total[k]+=1
        if r["name"] not in fragment:continue
        frag[k]+=1;rs[a]+=1;rd[b]+=1
        same+=int(r["same_method"]);other+=int(not r["same_method"])
        if not r["same_method"]:
            forward+=u;forward_dom+=v;reverse+=w;reverse_dom+=t;returns+=int(r["setter_dominates_normal_returns"])
    need(len(draw)==1,"value_unique_draw")
    z,x,y=next(iter(draw))
    return dict(status="OBSERVED_ORIGINAL_TEXTURE_STATIC_VALUE_PRODUCERS",value_columns=VALUE_COLUMNS,all_setter_value_counts=total,fragment_setter_value_counts=frag,
      relation_columns=RELATION_COLUMNS,fragment_source_relation_counts=rs,fragment_destination_relation_counts=rd,
      exact_blit_operands_admitted=z,draw_source_kind=x,draw_destination_kind=y,
      fragment_same_method_setters=same,fragment_cross_method_setters=other,
      cross_method_draw_to_setter_direct_calls=forward,cross_method_draw_to_setter_dominating_calls=forward_dom,
      cross_method_setter_to_draw_direct_calls=reverse,cross_method_setter_dominating_draw_calls=reverse_dom,
      cross_method_setters_dominating_normal_returns=returns,
      producer_site_identity_only=True,conditional_field_identity_only=True,exact_signature_resolution_verified=False,
      **FLAGS)

def value_calibrate():
    def row(n,s,k,a,b,forward=0,fd=0):
        return dict(name=n,same_method=s,normal_cfg_can_reach_pass12=s,normal_cfg_dominates_pass12=s,value_kind=k,exact_draw_operands_admitted=True,draw_source_kind=2,draw_destination_kind=4,source_relation=a,destination_relation=b,direct_draw_to_setter_calls=forward,direct_draw_to_setter_dominates_pass12=fd,direct_setter_to_draw_calls=0,direct_setter_dominates_draw_call=0,setter_dominates_normal_returns=True)
    rs=[row("a",True,4,1,2),row("b",False,3,0,0,1,1),row("c",True,0,0,0)]
    q=value_summary(rs,{"a","b"})
    need(q["fragment_setter_value_counts"]==[0,0,0,1,1,0,0,0,0],"value_fixture_kind")
    need(q["fragment_destination_relation_counts"]==[1,0,1,0] and q["fragment_source_relation_counts"]==[1,1,0,0],"value_fixture_relation")
    need(q["cross_method_draw_to_setter_direct_calls"]==q["cross_method_draw_to_setter_dominating_calls"]==1 and q["cross_method_setters_dominating_normal_returns"]==1,"value_fixture_calls")
    for bad in (row("a",False,4,1,2),row("a",True,4,1,2,1,1),row("a",False,3,0,0,1,2)):
        rejected=False
        try:value_summary([bad],{"a"})
        except ValueError:rejected=True
        need(rejected,"value_fixture_negative")
    print("GT_TEXTURE_VALUE_JOIN_CONTROLS_PASS=6")


FIELD_KEYS={"setter_field_present","draw_source_field_present","conditional_field_relation","setter_field_module_store_sites","setter_field_module_address_sites","setter_field_admitted_owner_stores","setter_field_store_value_counts","draw_source_field_module_store_sites","draw_source_field_module_address_sites","draw_source_field_admitted_owner_stores","draw_source_field_store_value_counts","direct_setter_caller_methods","direct_draw_caller_methods","common_direct_caller_methods","common_caller_ordered_site_pairs","common_caller_dominating_site_pairs","common_reaching_owner_methods"}
def validate_lifecycle(r):
    d=r["lifecycle"]
    need(type(d) is dict and set(d)==FIELD_KEYS,"writer_schema")
    a,b=d["setter_field_present"],d["draw_source_field_present"]
    need(type(a) is type(b) is bool and a==(r["value_kind"]==3) and b==(r["draw_source_kind"]==3),"writer_field_presence")
    rel=d["conditional_field_relation"]
    need(type(rel) is int and rel in ([1,2] if a and b else [0]),"writer_field_relation")
    for prefix,present in (("setter_field",a),("draw_source_field",b)):
        n,h,k=(d[prefix+x] for x in ("_module_store_sites","_module_address_sites","_admitted_owner_stores"))
        v=d[prefix+"_store_value_counts"]
        need(all(type(x) is int and 0<=x<=491490 for x in (n,h,k)) and k<=n and type(v) is list and len(v)==9 and all(type(x) is int and x>=0 for x in v) and sum(v)==k,"writer_counts")
        need(present or n==h==k==0,"writer_absent")
    if rel==2:
        need(all(d["setter_field"+x]==d["draw_source_field"+x] for x in ("_module_store_sites","_module_address_sites","_admitted_owner_stores","_store_value_counts")),"writer_equal_field")
    names=("direct_setter_caller_methods","direct_draw_caller_methods","common_direct_caller_methods","common_caller_ordered_site_pairs","common_caller_dominating_site_pairs","common_reaching_owner_methods")
    s,t,c,o,m,rch=(d[k] for k in names)
    need(all(type(x) is int and 0<=x<=22 for x in (s,t,c,rch)) and type(o) is type(m) is int and 0<=m<=o<=491490 and c<=min(s,t,rch),"writer_call_partition")
    need(not r["same_method"] or s==t==c==o==m==rch==0,"writer_same_method")
    return d

def lifecycle_summary(rows,fragment):
    need(type(rows) is list and rows,"writer_rows")
    frag=[];cross=[];draw_profiles=set();relation=[0]*3;kind_by_order=[[0]*9 for _ in range(2)]
    for r in rows:
        d=validate_lifecycle(r)
        draw_profiles.add((d["draw_source_field_present"],d["draw_source_field_module_store_sites"],d["draw_source_field_module_address_sites"],d["draw_source_field_admitted_owner_stores"],tuple(d["draw_source_field_store_value_counts"])))
        if r["name"] not in fragment:continue
        frag.append(d);relation[d["conditional_field_relation"]]+=1;kind_by_order[int(not r["same_method"])][r["value_kind"]]+=1
        if not r["same_method"]:cross.append(d)
    need(len(draw_profiles)==1,"writer_draw_identity")
    present,n,a,k,v=next(iter(draw_profiles))
    def total(key,scope):return sum(x[key] for x in scope)
    return dict(status="OBSERVED_ORIGINAL_TEXTURE_FIELD_WRITERS_AND_CALLER_SHAPES",
      fragment_setters=len(frag),fragment_field_setters=sum(x["setter_field_present"] for x in frag),
      fragment_field_relation_columns=["unavailable","distinct_field_definitions","same_conditional_field_definition"],fragment_field_relation_counts=relation,
      fragment_setter_order_columns=["same_method","cross_method"],fragment_setter_value_kind_by_order=kind_by_order,
      fragment_setter_field_module_store_sites=total("setter_field_module_store_sites",frag),
      fragment_setter_field_module_address_sites=total("setter_field_module_address_sites",frag),
      fragment_setter_field_admitted_owner_stores=total("setter_field_admitted_owner_stores",frag),
      fragment_setter_field_store_value_counts=[sum(x["setter_field_store_value_counts"][i] for x in frag) for i in range(9)],
      draw_source_field_present=present,draw_source_field_module_store_sites=n,draw_source_field_module_address_sites=a,draw_source_field_admitted_owner_stores=k,draw_source_field_store_value_counts=list(v),
      cross_method_fragment_setters=len(cross),**{key:total(key,cross) for key in ("direct_setter_caller_methods","direct_draw_caller_methods","common_direct_caller_methods","common_caller_ordered_site_pairs","common_caller_dominating_site_pairs","common_reaching_owner_methods")},
      direct_field_definition_only=True,owner_direct_call_graph_only=True,runtime_field_contents_verified=False,**FLAGS)

def lifecycle_calibrate():
    def row(n,same,kind,rel=0,common=0,ordered=0,dom=0):
        field=kind==3
        v=[0,0,0,0,1,0,0,0,0]
        return dict(name=n,same_method=same,value_kind=kind,draw_source_kind=3,lifecycle=dict(setter_field_present=field,draw_source_field_present=True,conditional_field_relation=rel,setter_field_module_store_sites=int(field),setter_field_module_address_sites=0,setter_field_admitted_owner_stores=int(field),setter_field_store_value_counts=v if field else [0]*9,draw_source_field_module_store_sites=1,draw_source_field_module_address_sites=0,draw_source_field_admitted_owner_stores=1,draw_source_field_store_value_counts=v,direct_setter_caller_methods=common,direct_draw_caller_methods=common,common_direct_caller_methods=common,common_caller_ordered_site_pairs=ordered,common_caller_dominating_site_pairs=dom,common_reaching_owner_methods=common))
    rs=[row("a",True,2),row("b",False,3,2,1,1,1)]
    q=lifecycle_summary(rs,{"a","b"})
    need(q["fragment_field_relation_counts"]==[1,0,1] and q["fragment_setter_value_kind_by_order"][0][2]==q["fragment_setter_value_kind_by_order"][1][3]==1,"writer_fixture_relation")
    need(q["fragment_setter_field_store_value_counts"][4]==q["draw_source_field_store_value_counts"][4]==1,"writer_fixture_values")
    need(q["common_direct_caller_methods"]==q["common_caller_dominating_site_pairs"]==1,"writer_fixture_callers")
    for bad in (row("a",False,2,2),row("a",True,3,2,1,1,1),row("a",False,3,2,1,1,2)):
        rejected=False
        try:lifecycle_summary([bad],{"a"})
        except ValueError:rejected=True
        need(rejected,"writer_fixture_negative")
    print("GT_TEXTURE_FIELD_WRITER_JOIN_CONTROLS_PASS=6")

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
    q=classify([{k:r[k] for k in BASE_KEYS} for r in managed],v,f,props)
    value=value_summary([{k:r[k] for k in BASE_KEYS|EXTRA_KEYS} for r in managed],set(f))
    lifecycle=lifecycle_summary(managed,set(f))
    wp=json.loads(WRITER_PRIOR.read_text());need(wp['run']==48985916705 and wp['conclusion']=='success' and wp['artifact_digest_locally_verified'] and lifecycle==wp['observed'],'resource_prior_exact_writer_replay')
    previous=json.loads(VALUE_PRIOR.read_text());need(previous['run']==48984974556 and previous['conclusion']=='success' and previous['artifact_digest_locally_verified'] and value==previous['observed'],'writer_prior_exact_value_replay')
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"texture_final_rehash")
    q.update(status="OBSERVED_ORIGINAL_TEXTURE_NAME_JOIN",original_shader_objects=count,original_owners_rehashed=len(pins),
      original_owner_bytes=sum(x[0] for x in pins.values()),original_pass_ordinal=12,original_property_count=len(props),prior_managed_run=48982993386,prior_integration_run=48289326016)
    prior=json.loads(NAME_PRIOR.read_text());need(prior["run"]==48984014065 and prior["conclusion"]=="success" and prior["artifact_digest_locally_verified"] and q==prior["observed"],"value_prior_exact_replay")
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    with a.value_output.open("x") as f:json.dump(value,f,sort_keys=True)
    with a.writer_output.open("x") as f:json.dump(lifecycle,f,sort_keys=True)
    print("GT_ORIGINAL_TEXTURE_VALUE_PRODUCERS_OBSERVED")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","private-keys","output","value-output","writer-output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        if a.selftest:calibrate();value_calibrate();lifecycle_calibrate()
        else:run(a)
    except Exception as e:
        if a.selftest:raise
        print("GT_TEXTURE_SOURCE_JOIN_INCONCLUSIVE "+type(e).__name__,file=sys.stderr);raise SystemExit(2) from None

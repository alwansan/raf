"""Read-only audit of four authorized worker-produced V2 safe aggregates.
Does NOT read source pixels, obtain assets, or certify provenance.
Python integers preserve Q16 product precision. Fail closed on inconsistent
counts, extent, metric partitions, or candidate selection.
"""
import json
from pathlib import Path
import sys
import unittest

SHAPES=((1024,1024,11),(256,256,9),(1024,1024,11),(512,512,10))
KEYS=(("packed","thorough"),("packed","weighted_exhaustive"),
      ("native","thorough"),("native","weighted_exhaustive"))
RAW_FIELDS=("texels","product_max","product_sum","green_max","green_sum","both_exact","gt_3","gt_12","gt_32")
D=1024*255;E=4*65536**2*255
def need(ok,code):
    if not ok:raise ValueError(code)
def integer(v):return type(v) is int and v>=0
def sizes(w,h,m):return [(max(1,w>>i),max(1,h>>i)) for i in range(m)]
def raw(r,n):
    need(set(r)==set(RAW_FIELDS) and all(integer(v) for v in r.values()),"raw_schema")
    need(r["texels"]==n and 0<=r["gt_32"]<=r["gt_12"]<=r["gt_3"]<=n-r["both_exact"]<=n,"raw_counts")
    for k in ("product","green"):
        a,b=r[k+"_max"],r[k+"_sum"];need(a<=65025 and a<=b<=a*n,"raw_range")
    need((r["both_exact"]==n)==(r["product_sum"]==r["green_sum"]==0),"raw_exact")
def stats(r,n,den):
    need(set(r)=={"max","sum","p95","nonzero"} and all(integer(x) for x in r.values()),"stat_schema")
    a,b,p,c=(r[k] for k in ("max","sum","p95","nonzero"))
    need(0<=p<=a<=den and c<=n and a<=b<=a*c and b>=c,"stat_range")
    need((a==0)==(c==0),"stat_exact")
    need((p==0)==(n-c>=(95*n+99)//100),"p95_zero")
def filter_metric(r,n,pden,gden,edge=False):
    need(r["samples"]==n,"sample_count")
    pk,gk,tk=("product","green","either_gt_byte") if edge else ("product_numerator","green_numerator","either_normalized_error_gt_byte")
    stats(r[pk],n,pden);stats(r[gk],n,gden)
    t=r[tk];need(set(t)=={"1","3","12","32"} and all(integer(v) for v in t.values()),"threshold_schema")
    need(0<=t["32"]<=t["12"]<=t["3"]<=t["1"]<=min(n,r[pk]["nonzero"]+r[gk]["nonzero"]),"threshold_counts")
    if not edge:
        o=r["outside_unit_disk"];need(type(o) is list and len(o)==2 and all(integer(x) and x<=n for x in o),"disk_counts")
def merge_raw(rows):
    return {k:(max(x[k] for x in rows) if k.endswith("_max") else sum(x[k] for x in rows)) for k in RAW_FIELDS}
def reconcile(total,rows,edge):
    pk,gk,tk=("product","green","either_gt_byte") if edge else ("product_numerator","green_numerator","either_normalized_error_gt_byte")
    need(total["samples"]==sum(r["samples"] for r in rows),"partition_samples")
    for k in (pk,gk):
        need(total[k]["max"]==max(r[k]["max"] for r in rows),"partition_max")
        for s in ("sum","nonzero"):need(total[k][s]==sum(r[k][s] for r in rows),"partition_sum")
        # Pooled p95 cannot be recovered from per-partition p95 alone.
    need(all(total[tk][t]==sum(r[tk][t] for r in rows) for t in total[tk]),"partition_threshold")
    if not edge:need(total["outside_unit_disk"]==[sum(r["outside_unit_disk"][i] for r in rows) for i in (0,1)],"partition_disk")
def edge_domains(x,m,t):
    n=132*(m+t*(m-1))
    counts={"all":n,"integer":132*m,"fractional":132*t*(m-1),"u_edge":48*n//132,"v_edge":48*n//132,"corner":36*n//132}
    need(set(x)==set(counts),"edge_domains")
    for k,count in counts.items():filter_metric(x[k],count,E**2,E,True)
    reconcile(x["all"],[x["integer"],x["fractional"]],True)
    reconcile(x["all"],[x[k] for k in ("u_edge","v_edge","corner")],True)
def objectives(r):
    v=[r["raw"][k] for k in ("product_max","product_sum","green_max","green_sum","gt_3","gt_12","gt_32")]
    for k in ("product_numerator","green_numerator"):v.extend(r["filter_all"][k][s] for s in ("max","p95","sum"))
    for d in ("all","u_edge","v_edge","corner"):
        for k in ("product","green"):v.extend(r["edge_filter"][d][k][s] for s in ("max","p95","sum"))
    need(len(v)==37,"objective_count")
    return v
def frontier(vectors):
    def dominates(a,b):return all(x<=y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))
    return [i for i,a in enumerate(vectors) if not any(dominates(b,a) for b in vectors)]
def admit(r,shape):
    w,h,m=shape;levels=sizes(w,h,m);tex=[a*b for a,b in levels]
    n=sum(tex);bc=sum(16*((a+3)//4)*((b+3)//4) for a,b in levels)
    need(r["schema"]=="RAFT_PRIVATE_NORMAL_CHAIN_COMPARISON_V2" and (r["mips"],r["texels"],r["raw_rgba_bytes"],r["astc4_bytes"])==(m,n,4*n,bc),"chain_extent")
    need((r["product_denominator_raw"],r["product_denominator_filtered"],r["green_denominator_filtered"])==(65025,D**2,D),"interior_denominator")
    need(all(r[k] is False for k in ("original_source_authentication_verified","actual_source_sampler_verified","actual_shader_semantics_verified","actual_gpu_verified","full_raster_verified","production","phone","game")),"claim_boundary")
    raw(r["native_raw"],n);need(r["native_raw"]["both_exact"]==n,"native_raw")
    ni=64*(4*m-3)
    filter_metric(r["native_filter"],ni,D**2,D)
    s=r["edge_model"];need(s["model_filter"] in ("point","bilinear_nearest_mip","trilinear") and all(s[k] in ("repeat","clamp","mirror") for k in ("model_wrap_u","model_wrap_v")),"edge_model")
    t=3 if s["model_filter"]=="trilinear" else 2
    need((s["product_denominator"],s["green_denominator"],s["samples_per_arm"])==(E**2,E,132*(m+t*(m-1))),"edge_denominator")
    need(all(s[k] is False for k in ("implicit_lod_modeled","mip_bias_modeled","anisotropy_modeled")),"edge_claim_boundary")
    edge_domains(r["native_edge"],m,t)
    rows=r["candidates"];need([(a["layout"],a["setting"]) for a in rows]==list(KEYS),"candidate_order")
    for a in rows:
        need(a["payload_bytes"]==bc,"candidate_bytes")
        rr=a["raw_per_mip"];need(len(rr)==m,"raw_levels")
        for z,c in zip(rr,tex):raw(z,c)
        raw(a["raw"],n);need(a["raw"]==merge_raw(rr),"raw_aggregate")
        filter_metric(a["filter_all"],ni,D**2,D)
        filter_metric(a["filter_integer"],64*m,D**2,D)
        filter_metric(a["filter_fractional"],192*(m-1),D**2,D)
        reconcile(a["filter_all"],[a["filter_integer"],a["filter_fractional"]],False)
        fi=a["filter_per_mip"];need(len(fi)==m,"interior_levels")
        for i,z in enumerate(fi):filter_metric(z,64 if i==m-1 else 256,D**2,D)
        reconcile(a["filter_all"],fi,False)
        ed=a["edge_filter"];edge_domains(ed,m,t)
        ei=a["edge_per_mip"];need(len(ei)==m,"edge_levels")
        for i,z in enumerate(ei):filter_metric(z,132 if i==m-1 else 132*(1+t),E**2,E,True)
        reconcile(ed["all"],ei,True)
    f=frontier([objectives(a) for a in rows]);p=r["pareto"]
    need(p["objectives"]==37 and p["selection_is_not_production_approval"] is True and p["nondominated"]==["/".join(KEYS[i]) for i in f],"pareto")
    return dict(mips=m,texels=n,rgba_bytes=4*n,astc_bytes=bc,interior_samples=ni,edge_samples=s["samples_per_arm"],
                native_raw_exact=n,nondominated=p["nondominated"],candidate_metrics=[{"layout":a["layout"],"setting":a["setting"],"raw":a["raw"],"interior":a["filter_all"],"edge":a["edge_filter"]["all"]} for a in rows])
def batch(reports):
    need(len(reports)==4,"batch_count")
    rows=[admit(r,s) for r,s in zip(reports,SHAPES)]
    sums={k:sum(r[k] for r in rows) for k in ("mips","texels","rgba_bytes","astc_bytes","interior_samples","edge_samples","native_raw_exact")}
    need(tuple(sums[k] for k in ("mips","texels","rgba_bytes","astc_bytes","interior_samples","native_raw_exact"))==(41,3233108,12932432,3233216,9728,3233108),"historical_geometry")
    return dict(schema="RAFT_NORMAL_ASTC_BATCH_GATE_V1",totals=sums,cases=rows,
                aggregate_consistency_verified=True,original_authentication_verified=False,original_gpu_verified=False,
                original_shader_semantics_verified=False,production=False,game=False,phone=False)
def read_local(path):
    need(path.is_file() and path.stat().st_size<=2*1024*1024,"report_size")
    # Reject duplicate JSON object keys and non-finite literals.
    def obj(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,"duplicate_key");d[k]=v
        return d
    return json.loads(path.read_text(),object_pairs_hook=obj,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite_json")))
def zeros_raw(n):return dict(texels=n,product_max=0,product_sum=0,green_max=0,green_sum=0,both_exact=n,gt_3=0,gt_12=0,gt_32=0)
def zeros(n,edge):
    def stat():return dict(max=0,sum=0,p95=0,nonzero=0)
    t={k:0 for k in ("1","3","12","32")}
    if edge:return dict(samples=n,product=stat(),green=stat(),either_gt_byte=t)
    return dict(samples=n,product_numerator=stat(),green_numerator=stat(),either_normalized_error_gt_byte=t,outside_unit_disk=[0,0])
def fixture(shape,mode="trilinear"):
    # Pure synthetic safe counter schema, not a codec invocation.
    w,h,m=shape;levels=sizes(w,h,m);n=sum(a*b for a,b in levels);bc=sum(16*((a+3)//4)*((b+3)//4) for a,b in levels)
    t=3 if mode=="trilinear" else 2;ni=64*(4*m-3);ne=132*(m+t*(m-1))
    def ed():return {k:zeros(z,True) for k,z in dict(all=ne,integer=132*m,fractional=132*t*(m-1),u_edge=48*ne//132,v_edge=48*ne//132,corner=36*ne//132).items()}
    return dict(schema="RAFT_PRIVATE_NORMAL_CHAIN_COMPARISON_V2",mips=m,texels=n,raw_rgba_bytes=4*n,astc4_bytes=bc,
        product_denominator_raw=65025,product_denominator_filtered=D**2,green_denominator_filtered=D,
        native_raw=zeros_raw(n),native_filter=zeros(ni,False),native_edge=ed(),
        edge_model=dict(model_filter=mode,model_wrap_u="repeat",model_wrap_v="clamp",product_denominator=E**2,green_denominator=E,samples_per_arm=ne,implicit_lod_modeled=False,mip_bias_modeled=False,anisotropy_modeled=False),
        candidates=[dict(layout=a,setting=b,payload_bytes=bc,raw=zeros_raw(n),raw_per_mip=[zeros_raw(x*y) for x,y in levels],
            filter_all=zeros(ni,False),filter_integer=zeros(64*m,False),filter_fractional=zeros(192*(m-1),False),filter_per_mip=[zeros(64 if i==m-1 else 256,False) for i in range(m)],
            edge_filter=ed(),edge_per_mip=[zeros(132 if i==m-1 else 132*(1+t),True) for i in range(m)]) for a,b in KEYS],
        pareto=dict(objectives=37,nondominated=["/".join(k) for k in KEYS],selection_is_not_production_approval=True),
        **{k:False for k in ("original_source_authentication_verified","actual_source_sampler_verified","actual_shader_semantics_verified","actual_gpu_verified","full_raster_verified","production","phone","game")})
class Controls(unittest.TestCase):
    def setUp(self):self.rows=[fixture(s,"point" if i==1 else "trilinear") for i,s in enumerate(SHAPES)]
    def test_batch(self):self.assertEqual(batch(self.rows)["totals"]["texels"],3233108)
    def test_missing_case(self):
        with self.assertRaisesRegex(ValueError,"batch_count"):batch(self.rows[:-1])
    def test_bad_raw(self):
        self.rows[0]["candidates"][0]["raw_per_mip"][0]["texels"]-=1
        with self.assertRaisesRegex(ValueError,"raw_counts"):batch(self.rows)
    def test_bad_edge(self):
        self.rows[0]["candidates"][0]["edge_filter"]["corner"]["samples"]-=1
        with self.assertRaisesRegex(ValueError,"sample_count"):batch(self.rows)
    def test_pareto(self):
        self.rows[0]["pareto"]["nondominated"]=["packed/thorough"]
        with self.assertRaisesRegex(ValueError,"pareto"):batch(self.rows)
    def test_claim(self):
        self.rows[0]["game"]=True
        with self.assertRaisesRegex(ValueError,"claim_boundary"):batch(self.rows)
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==5:
        try:print("NORMAL_ASTC_BATCH_GATE "+json.dumps(batch([read_local(Path(p)) for p in sys.argv[1:]]),sort_keys=True))
        except (ValueError,KeyError,TypeError,AttributeError,OSError,IndexError):
            print("NORMAL_ASTC_BATCH_REJECTED");sys.exit(1)
    else:raise SystemExit("expected --self-test or four V2 report files in case order")

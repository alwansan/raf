"""Reclassify every authored pixel independently. Unchanged historical tolerances.
A diagnostic pass is not proof of original game bindings or a production fix.
"""
import argparse,json,math,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.named_resource_draw_audit import classify
TOL=.0005
CHANGE=.005
def need(x,code):
    if not x:raise ValueError(code)
def read(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"file")
    return json.loads(p.read_text(encoding="utf-8"))
def expected(k,m):
    a=int(m in (1,3));ca=int(m in (2,3));out=[]
    for c in range(4):
        t=a if c%2==0 else 1-a
        n=ca if c%2==0 else 1-ca
        base=(.09,.14,.18,.23)[c]+t*(.39,.32,.26,.21)[c]+k*(.003,.004,.005,.006)[c]
        slope=(.07,.06,.05,.04)[c]
        lin=(t==1)^(m==4)
        sample=base+(.75*slope if lin else 0)
        tint=(.29,.36,.43,.5)[c]+n*(.43,.35,.27,.19)[c]+k*(.004,.005,.006,.007)[c]
        out.append(sample*tint)
    return out
def historical_prediction(k,m,index):
    # The previously observed effective index at UV(.375,.375), from actual Unity affine grid.
    a=int(m in (1,3));ca=int(m in (2,3));out=[]
    for c in range(4):
        t=a if c%2==0 else 1-a;n=ca if c%2==0 else 1-ca
        base=(.09,.14,.18,.23)[c]+t*(.39,.32,.26,.21)[c]+k*(.003,.004,.005,.006)[c]
        lin=(t==1)^(m==4)
        sample=base+(index*(.07,.06,.05,.04)[c] if lin else 0)
        tint=(.29,.36,.43,.5)[c]+n*(.43,.35,.27,.19)[c]+k*(.004,.005,.006,.007)[c]
        out.append(sample*tint)
    return out
def classify_readings(arm,quality):
    need(arm["quality"]==quality and len(arm["readings"])==48,"arm_population")
    rows=[dict(mode=m,draws=0,finiteChannels=0,matchedChannels=0,vertexMatched=0,fragmentMatched=0,changedExpected=0,changedObserved=0,restoredChannels=0,maxError=0.) for m in range(6)]
    raw={}
    for n,q in enumerate(arm["readings"]):
        k,m=divmod(n,6)
        need((q["seed"],q["mode"])==(k,m),"reading_key")
        need((q["quality"],q["anisoA"],q["anisoB"],q["filterA"],q["filterB"])==(quality,1,1,int(m==4),int(m!=4)),"reading_state")
        v=q["actual"]
        need(type(v) is list and len(v)==4 and all(type(x) in (int,float) and math.isfinite(x) and 0<=x<=2 for x in v),"reading_value")
        raw[k,m]=v
        want=expected(k,m);base=expected(k,0);actualbase=raw[k,0];row=rows[m]
        row["draws"]+=1
        for c in range(4):
            e=abs(v[c]-want[c]);match=e<=TOL
            row["finiteChannels"]+=1;row["matchedChannels"]+=int(match);row["maxError"]=max(row["maxError"],e)
            row["vertexMatched" if c<2 else "fragmentMatched"]+=int(match)
            if 0<m<5 and abs(want[c]-base[c])>CHANGE:
                row["changedExpected"]+=1;row["changedObserved"]+=int(match and abs(v[c]-actualbase[c])>CHANGE)
            if m==5:row["restoredChannels"]+=int(match and abs(v[c]-actualbase[c])<=TOL)
    for x,y in zip(rows,arm["rows"],strict=True):
        need(all(x[k]==y[k] for k in x if k!="maxError") and abs(x["maxError"]-y["maxError"])<=2e-7,"independent_aggregate")
    return raw,rows
def compare(r,run,prior,basis,legacy):
    need(r["initialQuality"]==2 and r["initialAniso"]==[1,1] and r["qualityRestored"] is True and r["sameManagedResourceObjects"] is True,"quality_restore")
    need(r["phase"]=="complete" and len(r["arms"])==3 and [a["arm"] for a in r["arms"]]==[0,1,2],"population")
    need(prior["actual_run"]==47398482657 and prior["conclusion"]=="success" and not prior["numerical_binding_witness_passed"] and prior["matched_channels"]==96 and prior["finite_channels"]==192,"prior_named")
    need(basis["run"]==48174262126 and basis["actual_observed"] and basis["independent_aggregate_pass"] and basis["cleanup_pass"],"prior_basis")
    bo=basis["observed"];need(bo["legacy"]["exact_prior_reproduction"] and bo["unity_float_routes"]["disable_B"]["associated_linear"]["linear_matches"]==104 and bo["unity_float_routes"]["default_A2"]["associated_linear"]["linear_matches"]==40,"prior_causality")
    need(legacy["actual_run"]==47400349564 and legacy["observed"]["environment_verified"],"prior_grid")
    old=legacy["observed"]["rows"]
    src=[x for x in old if x["seed"]==0 and x["mode"]==2 and x["u"]==x["v"]==.375]
    need(len(src)==1,"historical_coordinate")
    index=(src[0]["actual"][0]-.09)/.07
    need(.5<index<.75,"historical_index")
    results=[];actual=[];prediction_errors=[]
    for a,quality in enumerate((2,0,2)):
        arm=r["arms"][a]
        h=classify(dict(r,rows=arm["rows"]),run)
        need(h["environment_verified"],"environment")
        raw,rows=classify_readings(arm,quality);actual.append(raw)
        results.append(dict(arm=a,quality=quality,draws=sum(x["draws"] for x in rows),finite_channels=sum(x["finiteChannels"] for x in rows),matched_channels=sum(x["matchedChannels"] for x in rows),vertex_matches=sum(x["vertexMatched"] for x in rows),fragment_matches=sum(x["fragmentMatched"] for x in rows),changed_expected=sum(x["changedExpected"] for x in rows),changed_observed=sum(x["changedObserved"] for x in rows),restored_channels=rows[5]["restoredChannels"],max_error=max(x["maxError"] for x in rows),rows=rows,all_binding_arms_passed=h["all_binding_arms_passed"]))
        if a!=1:
            prediction_errors.extend(abs(x-y) for (k,m),v in raw.items() for x,y in zip(v,historical_prediction(k,m,index),strict=True))
    oldrows=prior["observed"]["rows"]
    prior_match=all(all(x[k]==y[k] for k in x if k!="maxError") and abs(x["maxError"]-y["maxError"])<=2e-7 for x,y in zip(results[0]["rows"],oldrows,strict=True))
    restore_errors=[abs(x-y) for k,v in actual[0].items() for x,y in zip(v,actual[2][k],strict=True)]
    changed_errors=[abs(x-y) for k,v in actual[0].items() for x,y in zip(v,actual[1][k],strict=True)]
    recovered=results[1]["all_binding_arms_passed"] and results[1]["matched_channels"]==192 and results[1]["changed_observed"]==128 and results[1]["restored_channels"]==32
    restored=max(restore_errors)<=1e-7
    causal=prior_match and recovered and restored and results[0]["matched_channels"]==results[2]["matched_channels"]==96 and sum(e>TOL for e in changed_errors)==96
    return dict(scope="authored_named_resource_quality_aba",arms=results,total_draws=144,total_finite_channels=576,tolerance=TOL,change_threshold=CHANGE,prior_named_aggregate_reproduced=prior_match,restored_all_192_lanes_exact_within_1e7=restored,max_restore_error=max(restore_errors),quality_intervention_changed_lanes=sum(e>TOL for e in changed_errors),historical_affine_prediction_lanes=len(prediction_errors),historical_affine_prediction_matched_lanes=sum(e<=TOL for e in prediction_errors),historical_affine_prediction_max_error=max(prediction_errors),numerical_binding_witness_recovered=recovered,causal_quality_correction_verified=causal,quality_restored=True,same_managed_resource_objects=True,actual_vulkan_sampler_descriptor_observed=False,actual_vulkan_descriptor_binding_observed=False,original_resource_binding_verified=False,original_source_acquired=False,game_render_verified=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_baseline_restore(self):
        for k in range(8):self.assertEqual(expected(k,0),expected(k,5))
    def test_swaps(self):
        for k in range(8):
            for m in range(1,5):
                self.assertTrue(all(abs(a-b)>CHANGE for a,b in zip(expected(k,0),expected(k,m))))
    def test_historical_linear_index(self):
        for k in range(8):
            for m in range(6):
                self.assertEqual(expected(k,m),historical_prediction(k,m,.75))
    def test_bad_population(self):
        with self.assertRaises(ValueError):classify_readings(dict(quality=2,readings=[]),2)
    def test_changed_quality_rejected(self):
        with self.assertRaises(ValueError):classify_readings(dict(quality=0,readings=[None]*48),2)
    def test_point_lanes_unchanged(self):
        for k in range(8):
            for m in range(6):
                a=expected(k,m);b=historical_prediction(k,m,.635467)
                self.assertEqual(sum(abs(x-y)<=TOL for x,y in zip(a,b)),2)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--run")
    for k in ("raw","prior","basis","legacy","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        z=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if z.wasSuccessful():print("GT_SH_NAMED_QUALITY_ABA_CONTROLS_PASS="+str(z.testsRun))
        raise SystemExit(0 if z.wasSuccessful() else 2)
    q=compare(read(a.raw,1048576),a.run,read(a.prior,65536),read(a.basis,262144),read(a.legacy,262144))
    with a.out.open("x") as h:json.dump(q,h,sort_keys=True)
    print("GT_SH_NAMED_QUALITY_ABA "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()

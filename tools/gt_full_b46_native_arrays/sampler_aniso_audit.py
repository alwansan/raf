"""Authored A/B sampler filtering and point-only named resource binding.

Do not fit the prior residual, relax tolerance, or change production sampler state.
Use independent ideal bilinear oracle and actual quality/texture settings.
"""
import argparse,json,math,os,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import texture_sample_grid_audit as base
from tools.gt_full_b46_native_arrays import point_resource_draw_audit as point
TOL=base.TOL
def need(ok):
    if not ok:raise ValueError("authored_sampler_aniso_contract")
def classify(r,run):
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True)
    need(r["phase"] in ("environment","import","draw","complete") and all(type(r[k]) is bool for k in (*base.FLAGS,"qualityRestored")))
    need(all(type(r[k]) is int and 0<=r[k]<=128 for k in ("addedFiles","missingFiles","changedFiles")) and r["compileErrors"] in (0,1))
    env=r["phase"]=="complete" and all(r[k] for k in (*base.FLAGS,"qualityRestored")) and r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles","compileErrors"))
    need(type(r["initialQuality"]) is int and 0<=r["initialQuality"]<=2 and all(type(r[k]) is int and 0<=r[k]<=16 for k in ("initialAnisoA","initialAnisoB")))
    need(type(r["rows"]) is list and len(r["rows"])<=128 and type(r["uploads"]) is list and len(r["uploads"])<=16)
    if env:need(len(r["rows"])==128 and len(r["uploads"])==16)
    upload_matches=0
    for key,q in zip([(k,i,j) for k in (0,7) for i in range(2) for j in range(4)],r["uploads"]):
        need(tuple(q[k] for k in ("seed","texture","pixel"))==key)
        upload_matches+=sum(abs(x-y)<=TOL for x,y in zip(base.vec(q["actual"]),base.pixels(key[1],key[0])[key[2]]))
    states=[Counter() for _ in range(8)];maxes=[0.]*8;rows=[];old={};settings=[None]*8
    for key,q in zip([(k,m,j,u,v) for k in (0,7) for m in range(8) for j,(u,v) in enumerate(base.GRID)],r["rows"]):
        k,m,j,u,v=key
        need(tuple(q[x] for x in ("seed","mode","index","u","v"))==key and type(q["finite"]) is bool)
        quality=r["initialQuality"] if m in (0,7) else 0 if m in (1,5,6) else 2 if m==4 else 1
        levels=[r["initialAnisoA"],r["initialAnisoB"]] if m in (0,7) else [8,8] if m in (3,4) else [1,1]
        filt=0 if m in (5,6) else 1
        need(q["quality"]==quality and [q["anisoA"],q["anisoB"]]==levels and q["filterA"]==q["filterB"]==filt)
        setting={x:q[x] for x in ("quality","anisoA","anisoB","filterA","filterB")}
        need(settings[m] is None or settings[m]==setting);settings[m]=setting
        z=base.vec(q["actual"]);need((all(x>=-100 for x in z))==q["finite"])
        p=[base.pixels(i,k) for i in range(2)]
        a,b=[base.sample(p[i],u,v,True) for i in range(2)]
        want=[a[0],b[1],a[2],b[3]]
        err=[abs(x-y) for x,y in zip(z,want)]
        c=states[m];c["draws"]+=1;c["channels"]+=4;c["finite_channels"]+=4 if q["finite"] else 0;c["matches"]+=sum(q["finite"] and x<=TOL for x in err);maxes[m]=max(maxes[m],*err)
        if m==0:old[k,j]=z
        if m==7 and (k,j) in old:c["matches_inherited_baseline"]+=sum(q["finite"] and abs(x-y)<=TOL for x,y in zip(z,old[k,j]))
        rows.append(dict(seed=k,mode=m,index=j,actual=z,analytic=want,errors=err))
    arms=[dict(mode=m,settings=settings[m],counts=dict(c),max_error=maxes[m],ideal_bilinear_passed=env and upload_matches==64 and c["channels"]==c["matches"]==64) for m,c in enumerate(states)]
    return dict(status="OBSERVED_AUTHORED_SAMPLER_ANISO_AB",source_free=True,environment_verified=env,phase=r["phase"],initial_quality=r["initialQuality"],initial_aniso=[r["initialAnisoA"],r["initialAnisoB"]],upload_matched_channels=upload_matches,
        arms=arms,rows=rows,quality_restored=r["qualityRestored"],inherited_restored=env and states[7]["matches_inherited_baseline"]==64,original_resource_binding_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_point_counterfactual(self):
        p=base.pixels(1,7)
        self.assertNotEqual(base.sample(p,.375,.375,False),base.sample(p,.375,.375,True))
    def test_center_oracle(self):
        p=base.pixels(0,0)
        for i,(u,v) in enumerate(base.CENTERS):self.assertEqual(base.sample(p,u,v,True),p[i])
def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();run=os.environ["GT_MIP_RUN_ID"]
    result=classify(json.loads((a.private/"gpu-result.json").read_text()),run)
    result["point_resource_draw"]=point.classify(json.loads((a.private/"point-result.json").read_text()),run) if (a.private/"point-result.json").is_file() else None
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("GT_AUTHORED_SAMPLER_ANISO_AB "+json.dumps(result,sort_keys=True))
    return 0 if result["environment_verified"] and result["point_resource_draw"] is not None and result["point_resource_draw"]["environment_verified"] else 2
if __name__=="__main__":raise SystemExit(main())

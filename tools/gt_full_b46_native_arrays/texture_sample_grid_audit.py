"""Authored 2x2 texture sampling calibration, independent CPU oracle.
Do not change the previous tolerance or declare original binding proof.
Raw bounded synthetic readings are intentionally retained to discriminate
integer load, point and linear filtering, UV orientation and precision.
"""
import argparse,json,math,os,unittest
from collections import Counter,defaultdict
from pathlib import Path
TOL=0.0005
FLAGS=("guardVerified","vulkan","cleanup","shaderFound","supported","propertyNames","floatTextureSupported")
CENTERS=((.25,.25),(.75,.25),(.25,.75),(.75,.75))
GRID=((.25,.25),(.375,.375),(.625,.625),(.75,.75),(.375,.625),(.625,.375),(.25,.75),(.75,.25))
def need(b):
    if not b:raise ValueError("authored_texture_sample_grid_contract")
def pixels(tex,seed):
    return [[.09+tex*.39+p*.07+seed*.003,.14+tex*.32+p*.06+seed*.004,.18+tex*.26+p*.05+seed*.005,.23+tex*.21+p*.04+seed*.006] for p in range(4)]
def clamp(i):return max(0,min(1,i))
def sample(p,u,v,linear):
    if not linear:return p[clamp(math.floor(u*2))+2*clamp(math.floor(v*2))]
    x=u*2-.5;y=v*2-.5;ix=math.floor(x);iy=math.floor(y);fx=x-ix;fy=y-iy
    return [sum(p[clamp(ix+dx)+2*clamp(iy+dy)][c]*wx*wy for dx,wx in ((0,1-fx),(1,fx)) for dy,wy in ((0,1-fy),(1,fy))) for c in range(4)]
def vec(q):
    need(type(q) is list and len(q)==4 and all(type(v) in (int,float) and math.isfinite(v) and -999<=v<=2 for v in q))
    return q
def predict(p,u,v,mode,alternate="expected"):
    linear=(mode in (2,3),mode in (1,3))
    if alternate=="point_only":linear=(False,False)
    elif alternate=="linear_only":linear=(True,True)
    elif alternate=="swapped_filter":linear=tuple(not x for x in linear)
    elif alternate=="flip_y":v=1-v
    elif alternate=="flip_x":u=1-u
    elif alternate=="swap_axes":u,v=v,u
    a,b=[sample(p[i],u,v,linear[i]) for i in range(2)]
    return [a[0],b[1],a[2],b[3]]
MODELS=("expected","point_only","linear_only","swapped_filter","flip_y","flip_x","swap_axes")
def classify(r,run):
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["phase"] in ("import","draw","complete","environment"))
    need(all(type(r[k]) is bool for k in FLAGS) and all(type(r[k]) is int and 0<=r[k]<=128 for k in ("addedFiles","missingFiles","changedFiles")) and r["compileErrors"] in (0,1))
    env=r["phase"]=="complete" and all(r[k] for k in FLAGS) and r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles","compileErrors"))
    need(type(r["uploads"]) is list and len(r["uploads"])<=16 and type(r["rows"]) is list and len(r["rows"])<=42)
    if env:need(len(r["uploads"])==16 and len(r["rows"])==42)
    uploads={};upload_error=0.;upload_matches=0
    expected_uploads=[(k,i,j) for k in (0,7) for i in range(2) for j in range(4)]
    for key,q in zip(expected_uploads,r["uploads"]):
        need(tuple(q[k] for k in ("seed","texture","pixel"))==key)
        z=vec(q["actual"]);want=pixels(key[1],key[0])[key[2]]
        errs=[abs(a-b) for a,b in zip(z,want)];upload_error=max(upload_error,*errs);upload_matches+=sum(x<=TOL for x in errs);uploads[key]=z
    cases=[(k,m,j,u,v) for k in (0,7) for m,uvs in enumerate((CENTERS,GRID,GRID,((.5,.5),))) for j,(u,v) in enumerate(uvs)]
    counts=defaultdict(Counter);maxes=defaultdict(float);models=defaultdict(Counter);rows=[]
    for key,q in zip(cases,r["rows"]):
        k,m,j,u,v=key;need(tuple(q[x] for x in ("seed","mode","index","u","v"))==key and type(q["finite"]) is bool)
        z=vec(q["actual"]);need((all(x>=-100 for x in z))==q["finite"])
        p=[pixels(i,k) for i in range(2)]
        want=predict(p,u,v,m);err=[abs(a-b) for a,b in zip(z,want)]
        counts[str(m)]["draws"]+=1;counts[str(m)]["finite_channels"]+=4 if q["finite"] else 0
        label=("load","point","linear")
        for i,e in enumerate(err):
            lane=0 if i%2==0 else 1
            group="load" if m==0 else "linear" if m==3 or (m==1 and lane==1) or (m==2 and lane==0) else "point"
            for bucket in (str(m),group,group+("_vertex" if i<2 else "_fragment")):
                counts[bucket]["channels"]+=1;counts[bucket]["matches"]+=int(q["finite"] and e<=TOL);maxes[bucket]=max(maxes[bucket],e)
        matching=[]
        for model in MODELS:
            alt=predict(p,u,v,m,model);n=sum(q["finite"] and abs(a-b)<=TOL for a,b in zip(z,alt));models[str(m)][model]+=n
            if n==4:matching.append(model)
        upload_want=None
        if all((k,i,jj) in uploads for i in range(2) for jj in range(4)):
            upload_want=predict([[uploads[k,i,jj] for jj in range(4)] for i in range(2)],u,v,m)
        rows.append(dict(seed=k,mode=m,index=j,u=u,v=v,finite=q["finite"],actual=z,analytic=want,from_cpu_readback=upload_want,absolute_errors=err,matching_models=matching))
    counts=dict(counts)
    def passed(k,n):return env and counts.get(k,{}).get("channels")==n and counts[k]["matches"]==n
    # 8 Load draws =32 channels; 32 mixed-filter draws =64 point+64 linear; 2 both-linear draws =8 extra linear.
    return dict(status="OBSERVED_AUTHORED_TEXTURE_SAMPLE_GRID",source_free=True,environment_verified=env,phase=r["phase"],
        cpu_upload_channels=4*len(uploads),cpu_upload_matched_channels=upload_matches,cpu_upload_max_error=upload_error,rows=rows,
        observation_counts={k:dict(v) for k,v in counts.items()},max_error_by_lane=dict(maxes),model_matches_by_mode={k:dict(v) for k,v in models.items()},
        load_passed=passed("load",32),point_passed=passed("point",64),linear_passed=passed("linear",72),
        original_resource_binding_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_texel_centers(self):
        p=pixels(0,0)
        for j,(u,v) in enumerate(CENTERS):
            self.assertEqual(sample(p,u,v,False),p[j]);self.assertEqual(sample(p,u,v,True),p[j])
    def test_quarter(self):
        self.assertAlmostEqual(sample(pixels(0,0),.375,.375,True)[0],.09+.75*.07)
    def test_midpoint(self):
        self.assertAlmostEqual(sample(pixels(1,7),.5,.5,True)[0],.09+.39+1.5*.07+7*.003)
    def test_axis_discriminator(self):
        p=[pixels(i,0) for i in range(2)]
        self.assertNotEqual(predict(p,.375,.625,1),predict(p,.375,.625,1,"swap_axes"))
    def test_filter_discriminator(self):
        p=[pixels(i,0) for i in range(2)]
        self.assertNotEqual(predict(p,.375,.375,1),predict(p,.375,.375,1,"point_only"))
def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=classify(json.loads((a.private/"gpu-result.json").read_text()),os.environ["GT_MIP_RUN_ID"])
    a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n")
    print("GT_AUTHORED_TEXTURE_SAMPLE_GRID "+json.dumps(o,sort_keys=True))
    return 0 if o["environment_verified"] else 2
if __name__=="__main__":raise SystemExit(main())

"""Independent non-affine four-texel weights and historical affine cross-check.
This is direct authored CPU Vulkan, not Unity sampler identification or game evidence.
"""
import argparse,json,math,struct,unittest
from pathlib import Path
GRID=((.25,.25),(.375,.375),(.625,.625),(.75,.75),(.375,.625),(.625,.375),(.25,.75),(.75,.25),(.5,.5),(.125,.875),(.3125,.6875),(.5,.25),(.75,.5))
MODES=("nearest","linear_no_aniso","linear_aniso_1","linear_aniso_2","linear_aniso_4","linear_aniso_8","linear_aniso_16","manual_load_bilinear")
FORMATS=("rgba32_float","rgba8_unorm")
TOL=.0005
def need(v,code):
    if not v:raise ValueError(code)
def unit(i):return tuple(float(j==i) for j in range(4))
def clamp(x):return max(0,min(1,x))
def weights(u,v):
    x=clamp(2*u-.5);y=clamp(2*v-.5)
    return ((1-x)*(1-y),x*(1-y),(1-x)*y,x*y)
def point_options(u,v):
    def axis(t):
        return (0,1) if t==.5 else (int(t>.5),)
    return [unit(x+2*y) for x in axis(u) for y in axis(v)]
def err(a,b):return max(abs(x-y) for x,y in zip(a,b,strict=True))
def separability(w):
    x=w[1]+w[3];y=w[2]+w[3]
    return err(w,((1-x)*(1-y),x*(1-y),(1-x)*y,x*y))
def basis_rows(raw):
    need(raw.is_dir() and not raw.is_symlink(),"raw_dir")
    out={};names=set()
    for f in range(2):
        for m in range(8):
            for j in range(len(GRID)):
                n=(f*8+m)*len(GRID)+j
                for s,t in enumerate(("a","b")):
                    p=raw/f"case-{n}-{t}.bin";names.add(p.name)
                    need(p.is_file() and not p.is_symlink() and p.stat().st_size==1024,"pixel_file")
                    q=list(struct.iter_unpack("<4f",p.read_bytes()))
                    need(len(q)==64 and all(all(math.isfinite(v) and -0.01<=v<=1.01 for v in a) for a in q),"pixel_range")
                    # Every invocation uses exactly the same UV and source.
                    need(all(a==q[0] for a in q),"nonuniform_tile")
                    out[f,m,j,s]=q[0]
    need({p.name for p in raw.iterdir()}==names,"file_population")
    return out
def historical(prior):
    need(prior["actual_run"]==47400349564 and prior["conclusion"]=="success","prior")
    q=prior["observed"]
    need(q["source_free"] and q["environment_verified"] and q["load_passed"] and q["point_passed"] and not q["linear_passed"] and q["observation_counts"]["linear"]=={"channels":72,"matches":8},"prior_scope")
    rows=[];seen=set()
    for z in q["rows"]:
        k,m,j,u,v=(z[x] for x in ("seed","mode","index","u","v"))
        need((k,m,j) not in seen and z["finite"],"prior_row")
        seen.add((k,m,j))
        if m==0:continue
        need((u,v) in GRID[:9],"prior_coordinate")
        for lane,value in enumerate(z["actual"]):
            t=lane%2
            if not (m==3 or (m==1 and t==1) or (m==2 and t==0)):continue
            # Independently reproduce the known authored affine texels, not fitted weights.
            base=(.09,.14,.18,.23)[lane]+t*(.39,.32,.26,.21)[lane]+k*(.003,.004,.005,.006)[lane]
            slope=(.07,.06,.05,.04)[lane]
            p=tuple(base+i*slope for i in range(4))
            rows.append((GRID.index((u,v)),int(lane>=2),p,value))
    need(len(seen)==42 and len(rows)==72,"prior_population")
    return rows
def analyze(out,old):
    need(len(out)==2*8*13*2,"basis_population")
    formats={}
    for f,fmt in enumerate(FORMATS):
        modes={}
        for m,name in enumerate(MODES):
            stages={}
            for s,stage in enumerate(("vertex","fragment")):
                match=0;point_match=0;max_error=0.;max_sum=0.;max_sep=0.;center_err=0.
                for j,(u,v) in enumerate(GRID):
                    w=out[f,m,j,s];e=err(w,weights(u,v))
                    match+=sum(abs(x-y)<=TOL for x,y in zip(w,weights(u,v)))
                    point_match+=int(any(err(w,p)<=TOL for p in point_options(u,v)))
                    max_error=max(max_error,e);max_sum=max(max_sum,abs(sum(w)-1));max_sep=max(max_sep,separability(w))
                    if (u,v) in ((.25,.25),(.75,.75),(.25,.75),(.75,.25)):center_err=max(center_err,e)
                need(max_sum<=.02,"invalid_weight_sum")
                if m==0:need(point_match==13,"point_control")
                if m==7:need(max_error<=1e-7,"manual_bilinear_control")
                stages[stage]=dict(analytic_matched_lanes=match,analytic_lanes=52,point_matching_samples=point_match,max_analytic_error=max_error,max_weight_sum_error=max_sum,max_separability_residual=max_sep,max_texel_center_error=center_err)
            historic=[]
            for j,s,p,value in old:
                historic.append(abs(sum(x*y for x,y in zip(out[f,m,j,s],p))-value))
            modes[name]=dict(stages=stages,stage_max_difference=max(err(out[f,m,j,0],out[f,m,j,1]) for j in range(13)),historical_affine_matched_lanes=sum(e<=TOL for e in historic),historical_affine_lanes=len(historic),historical_affine_max_error=max(historic))
        formats[fmt]=modes
    return dict(scope="authored_direct_cpu_vulkan_sampler_basis_discriminator",cases=208,pixel_vectors=208*2*64,float_lanes=208*2*64*4,unique_basis_vectors=416,coordinate_count=13,format_count=2,sampler_modes=8,point_control_pass=True,manual_bilinear_control_pass=True,historical_tolerance=TOL,formats=formats,historical_affine_rows=72,complete_historical_native_matches=[m for m,v in formats["rgba32_float"].items() if v["historical_affine_matched_lanes"]==72],original_source_acquired=False,unity_sampler_state_observed=False,same_driver_as_prior_unity_verified=False,original_resource_binding_verified=False,game_render_verified=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_centers(self):
        for j,uv in enumerate(((.25,.25),(.75,.25),(.25,.75),(.75,.75))):self.assertEqual(weights(*uv),unit(j))
    def test_mid(self):self.assertEqual(weights(.5,.5),(.25,)*4)
    def test_offdiag(self):self.assertEqual(weights(.375,.625),(.1875,.0625,.5625,.1875))
    def test_edge(self):self.assertEqual(weights(.125,.875),unit(2))
    def test_non_affine(self):
        w=(.5,0,0,.5)
        self.assertGreater(separability(w),.2)
        self.assertEqual(separability(weights(.375,.625)),0)
    def test_point_tie(self):self.assertEqual(len(point_options(.5,.5)),4)
    def test_point_not_linear(self):self.assertNotIn(weights(.375,.375),point_options(.375,.375))
    def test_old_reconstruct(self):
        w=weights(.375,.625);p=(0,1,2,3)
        self.assertEqual(sum(x*y for x,y in zip(w,p)),1.75)
    def test_wrong_size(self):
        with self.assertRaises(ValueError):analyze({},[])
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("raw","prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        z=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if z.wasSuccessful():print("GT_SH_SAMPLER_BASIS_CONTROLS_PASS="+str(z.testsRun))
        raise SystemExit(0 if z.wasSuccessful() else 2)
    need(a.prior.is_file() and not a.prior.is_symlink() and 0<a.prior.stat().st_size<=262144,"prior_file")
    q=analyze(basis_rows(a.raw),historical(json.loads(a.prior.read_text())))
    with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SH_SAMPLER_BASIS "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()

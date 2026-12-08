"""Independently verify authored Unity basis and compare direct Vulkan in same image.
Do not confuse matching numeric output with actual descriptor identity.
"""
import argparse,json,math,re,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_sampler_basis_canary.verify import GRID,FORMATS,MODES,TOL,weights,point_options,err,separability,basis_rows,historical,analyze
from tools.gt_full_b46_native_arrays.texture_sample_grid_audit import classify
ROUTES=("associated_point","associated_linear","inline_point_on_linear_texture","inline_linear_on_point_texture","manual_load_bilinear")
ARMS=("default_A","disable_B","default_A2","enable_level1_A","enable_level16_B","enable_level1_A2","force_level16","default_A3")
def need(v,code):
    if not v:raise ValueError(code)
def read(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"input_file")
    return p.read_text(encoding="utf-8")
def fingerprint(s):
    lines=s.splitlines()
    paths=("/usr/share/vulkan/icd.d/lvp_icd.x86_64.json","/usr/lib/x86_64-linux-gnu/libvulkan_lvp.so","/usr/lib/x86_64-linux-gnu/libvulkan.so.1")
    need(len(lines)==len(paths),"fingerprint_population")
    for line,path in zip(lines,paths,strict=True):
        need(re.fullmatch(r"[a-f0-9]{64}  "+re.escape(path),line) is not None,"fingerprint_shape")
    return tuple(line.split()[0] for line in lines)
def legacy_compare(q,prior):
    old=prior["observed"];need(q["environment_verified"] and q["load_passed"] and q["point_passed"],"legacy_environment")
    need(len(q["rows"])==len(old["rows"])==42,"legacy_population")
    errors=[]
    for x,y in zip(q["rows"],old["rows"],strict=True):
        need(all(x[k]==y[k] for k in ("seed","mode","index","u","v")) and x["finite"] and y["finite"],"legacy_key")
        errors.extend(abs(a-b) for a,b in zip(x["actual"],y["actual"],strict=True))
    need(len(errors)==168,"legacy_lanes")
    return dict(rows=42,channels=168,prior_matches=sum(e<=TOL for e in errors),max_prior_error=max(errors),prior_linear_matches=old["observation_counts"]["linear"]["matches"],current_linear_matches=q["observation_counts"]["linear"]["matches"],current_linear_max_error=q["max_error_by_lane"]["linear"],exact_prior_reproduction=all(e<=1e-7 for e in errors),within_historical_tolerance=all(e<=TOL for e in errors))
def expected_settings(initial_quality,initial_aniso,arm,mode):
    q=0 if arm==1 else 1 if 3<=arm<=5 else 2 if arm==6 else initial_quality
    a=16 if arm in (4,6) else 1 if arm in (3,5) else initial_aniso
    return q,a,int(mode in (1,2)),1,1
def parse_unity(r,run):
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["phase"]=="complete","unity_run")
    need(all(r[k] is True for k in ("guardVerified","vulkan","cleanup","shaderFound","supported","legacyCompleted","qualityRestored")),"unity_flags")
    need(r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles","compileErrors")),"unity_environment")
    need(type(r["initialQuality"]) is int and r["initialQuality"] in (0,1,2),"quality")
    ai=r["initialAniso"];tf=r["textureFormats"]
    need(type(ai) is list and len(ai)==2 and all(type(x) is int and 0<=x<=16 for x in ai),"aniso")
    need(type(tf) is list and len(tf)==2 and all(type(x) is int and x>0 for x in tf) and tf[0]!=tf[1],"formats")
    keys=[(f,a,m,j,s) for f in range(2) for a in range(8) for m in range(5) for j in range(13) for s in range(2)]
    need(len(r["rows"])==len(keys)==2080,"unity_population")
    out={}
    for key,row in zip(keys,r["rows"],strict=True):
        f,a,m,j,s=key
        need(tuple(row[k] for k in ("format","arm","mode","index","stage"))==key,"row_key")
        need((row["u"],row["v"])==GRID[j] and row["graphicsFormat"]==tf[f],"row_uv_format")
        need(tuple(row[k] for k in ("quality","aniso","filter","wrap","mips"))==expected_settings(r["initialQuality"],ai[f],a,m),"row_texture_state")
        v=row["actual"];need(type(v) is list and len(v)==4 and all(type(x) in (int,float) and math.isfinite(x) and -.01<=x<=1.01 for x in v),"row_value")
        need(abs(sum(v)-1)<=.02,"weight_sum")
        out[key]=tuple(v)
    return out
def summarize(out,native,old):
    result={}
    for f,fmt in enumerate(FORMATS):
        arms={}
        for a,arm in enumerate(ARMS):
            routes={}
            for m,mode in enumerate(ROUTES):
                samples=[(j,s,out[f,a,m,j,s]) for j in range(13) for s in range(2)]
                linear=[abs(x-y) for j,s,v in samples for x,y in zip(v,weights(*GRID[j]))]
                point=sum(any(err(v,p)<=TOL for p in point_options(*GRID[j])) for j,s,v in samples)
                historic=[abs(sum(x*y for x,y in zip(out[f,a,m,j,s],p))-value) for j,s,p,value in old]
                same=[dict(native_mode=name,matched_vectors=sum(err(v,native[f,n,j,s])<=TOL for j,s,v in samples),max_error=max(err(v,native[f,n,j,s]) for j,s,v in samples)) for n,name in enumerate(MODES)]
                if m==4:need(max(linear)<=1e-7,"manual_control")
                routes[mode]=dict(linear_matched_lanes=sum(e<=TOL for e in linear),lanes=104,linear_max_error=max(linear),point_matching_vectors=point,max_stage_difference=max(err(out[f,a,m,j,0],out[f,a,m,j,1]) for j in range(13)),max_separability_residual=max(separability(v) for j,s,v in samples),historical_affine_matched_lanes=sum(e<=TOL for e in historic),historical_affine_max_error=max(historic),same_image_native_modes=same)
            arms[arm]=routes
        result[fmt]=arms
    comparisons=[]
    for f,fmt in enumerate(FORMATS):
        for a,b,c,label in ((0,1,2,"disable_quality"),(3,4,5,"enable_aniso_level"),(0,6,7,"force_quality_and_level")):
            for m,route in enumerate(ROUTES):
                d=lambda x,y:max(err(out[f,x,m,j,s],out[f,y,m,j,s]) for j in range(13) for s in range(2))
                comparisons.append(dict(format=fmt,route=route,intervention=label,changed_max=d(a,b),restore_max=d(a,c),changed=d(a,b)>TOL,restored=d(a,c)<=TOL))
    return result,comparisons
class Controls(unittest.TestCase):
    def test_fingerprint(self):
        paths=("/usr/share/vulkan/icd.d/lvp_icd.x86_64.json","/usr/lib/x86_64-linux-gnu/libvulkan_lvp.so","/usr/lib/x86_64-linux-gnu/libvulkan.so.1")
        self.assertEqual(fingerprint("\n".join("a"*64+"  "+p for p in paths)),("a"*64,)*3)
    def test_bad_fingerprint(self):
        with self.assertRaises(ValueError):fingerprint("wrong")
    def test_quality(self):
        self.assertEqual([expected_settings(2,3,a,0)[:2] for a in range(8)],[(2,3),(0,3),(2,3),(1,1),(1,16),(1,1),(2,16),(2,3)])
    def test_inline_filter(self):
        self.assertEqual([expected_settings(0,1,0,m)[2] for m in range(5)],[0,1,1,0,0])
    def test_manual(self):
        self.assertEqual(weights(.375,.625),(.1875,.0625,.5625,.1875))
    def test_point_ties(self):
        self.assertEqual(len(point_options(.5,.5)),4)
    def test_wrong_population(self):
        with self.assertRaises(ValueError):parse_unity(dict(runId="wrong",unityVersion="2021.3.45f2",phase="complete"),"run")
    def test_separability(self):
        self.assertGreater(separability((.5,0,0,.5)),.2)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","native","prior","prior-native","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run")
    a=p.parse_args()
    if a.selftest:
        z=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if z.wasSuccessful():print("GT_SH_UNITY_SAMPLER_BASIS_CONTROLS_PASS="+str(z.testsRun))
        raise SystemExit(0 if z.wasSuccessful() else 2)
    old=json.loads(read(a.prior,262144));oldnative=json.loads(read(a.prior_native,262144))
    need(oldnative["run"]==48172102799 and oldnative["actual_observed"] and oldnative["cleanup_pass"] and oldnative["independent_aggregate_pass"],"prior_native")
    need(oldnative["observed"]["cases"]==208 and oldnative["observed"]["complete_historical_native_matches"]==[],"prior_negative")
    f1=fingerprint(read(a.private/"unity-driver.tsv",2048));f2=fingerprint(read(a.native/"native-driver.tsv",2048))
    need(f1==f2,"driver_files_differ")
    legacy=legacy_compare(classify(json.loads(read(a.private/"legacy-result.json",262144)),a.run),old)
    u=json.loads(read(a.private/"basis-result.json",2097152));out=parse_unity(u,a.run)
    oldrows=historical(old);native=basis_rows(a.native/"raw");native_report=analyze(native,oldrows)
    matrix,interventions=summarize(out,native,oldrows)
    report=dict(scope="authored_unity_same_image_native_sampler_basis_discriminator",unity_draws=2080,unity_basis_lanes=8320,native_draws=208,native_basis_lanes=106496,unity_version="2021.3.45f2",same_installed_icd_and_loader_file_fingerprints=True,configured_llvmpipe_icd=True,driver_file_fingerprints=list(f1),same_historical_driver_verified=False,initial_quality=u["initialQuality"],initial_aniso=u["initialAniso"],quality_restored=True,legacy=legacy,unity_matrix=matrix,interventions=interventions,native_same_image=native_report,manual_bilinear_control_pass=True,actual_vulkan_sampler_descriptor_observed=False,actual_vulkan_descriptor_binding_observed=False,original_source_acquired=False,original_resource_binding_verified=False,game_render_verified=False,production=False,device=False,XAPK=False)
    with a.out.open("x") as h:json.dump(report,h,sort_keys=True)
    # Only fixed aggregate numerical reports; no raw shader/data/paths.
    compact={k:v for k,v in report.items() if k not in ("unity_matrix","native_same_image","interventions")}
    compact["native_same_image_historical_matches"]=native_report["complete_historical_native_matches"]
    compact["native_float_linear_max_error"]=native_report["formats"]["rgba32_float"]["linear_no_aniso"]["stages"]["fragment"]["max_analytic_error"]
    compact["native_float_aniso_errors"]={n:v["stages"]["fragment"]["max_analytic_error"] for n,v in native_report["formats"]["rgba32_float"].items() if n.startswith("linear_aniso_")}
    compact["unity_float_routes"]={a:{m:dict(linear_matches=v["linear_matched_lanes"],linear_max=v["linear_max_error"],point_vectors=v["point_matching_vectors"],historical_matches=v["historical_affine_matched_lanes"],native_matches=[x["native_mode"] for x in v["same_image_native_modes"] if x["matched_vectors"]==26]) for m,v in routes.items()} for a,routes in matrix["rgba32_float"].items()}
    compact["interventions"]=interventions
    print("GT_SH_UNITY_SAMPLER_BASIS "+json.dumps(compact,sort_keys=True))
if __name__=="__main__":main()

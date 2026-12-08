"""Source-free Unity observer lifecycle diagnostic, no original data.

Keep production census schema and forwarding unchanged. Record private fixed
markers and one count snapshot at the ninth authored capture, separately from
the existing destroy-only census. Missing destroy is not a successful census.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_live_api_census.verify import parse

NAMES=("start","multiple","finish-enter","finish-inactive","finish-failed","finish-written")
def need(v,code):
    if not v:raise ValueError(code)
def once(s,a,b):
    need(s.count(a)==1,"patch_anchor")
    return s.replace(a,b,1)

HELPER=r'''
void census_diag_mark(const char* name){
    try{
        const char* root=std::getenv("GT_SH_CAPTURE_DIR");
        if(!root||std::strcmp(root,"/github/workspace/gt-mip-import-private/vktrace")!=0)return;
        const char one='1';
        exclusive_write(std::string("/github/workspace/gt-mip-import-private/api-life-")+name,&one,1);
    }catch(...){}
}
void census_diag_snapshot(){
    if(!census_active.load())return;
    if(census_counts[CAPTURED_DIRECT].load()+census_counts[CAPTURED_INDEXED].load()!=9)return;
    try{
        std::ostringstream out;out<<"GT_SH_API_CENSUS_V1\n";
        for(size_t i=0;i<METRIC_COUNT;i++)out<<metric_names[i]<<" "<<census_counts[i].load()<<"\n";
        out<<"END 1\n";auto s=out.str();
        if(s.size()<=16384)exclusive_write("/github/workspace/gt-mip-import-private/api-life-capture9.tsv",s.data(),s.size());
    }catch(...){}
}
'''
def patch_counts(s):
    s=once(s,"void census_start(){",HELPER+"\nvoid census_start(){")
    s=once(s,"if(census_devices.fetch_add(1)!=0){census_fail();return;}","if(census_devices.fetch_add(1)!=0){census_diag_mark(\"multiple\");census_fail();return;}\n    census_diag_mark(\"start\");")
    s=once(s,"if(!census_active.load())return;\n    hit(DEVICE_DESTROYED);","census_diag_mark(\"finish-enter\");\n    if(!census_active.load()){census_diag_mark(\"finish-inactive\");return;}\n    hit(DEVICE_DESTROYED);")
    s=once(s,"if(census_failed.load()){census_fail();return;}","if(census_failed.load()){census_diag_mark(\"finish-failed\");census_fail();return;}")
    s=once(s,"if(s.size()>16384||!exclusive_write(census_path,s.data(),s.size()))census_fail();","if(s.size()>16384||!exclusive_write(census_path,s.data(),s.size())){census_diag_mark(\"finish-failed\");census_fail();}else census_diag_mark(\"finish-written\");")
    return s
def prepare(a):
    tmp=a.out.parent/"counts-lifecycle.inc"
    with tmp.open("x") as f:f.write(patch_counts(a.counts.read_text()))
    subprocess.run([sys.executable,"-B",str(a.compose),str(a.layer),str(tmp),str(a.wrappers),str(a.out)],check=True)
    s=once(a.out.read_text(),'else hit(std::strcmp(kind,"draw_indexed")==0?CAPTURED_INDEXED:CAPTURED_DIRECT);','else {hit(std::strcmp(kind,"draw_indexed")==0?CAPTURED_INDEXED:CAPTURED_DIRECT);census_diag_snapshot();}')
    a.out.write_text(s)
def file_state(p,marker=False):
    if p.is_symlink():return "invalid",None
    if not p.exists():return "absent",None
    if not p.is_file() or not 0<p.stat().st_size<=16384:return "invalid",None
    try:
        raw=p.read_bytes()
        if marker:return ("valid",None) if raw==b"1" else ("invalid",None)
        return "valid",parse(raw.decode("ascii"))
    except (ValueError,UnicodeError,OSError):return "invalid",None
def assess(root,pixels):
    need(pixels["scope"]=="authored_unity_vulkan_mixed_direct_indexed_draw_capture" and pixels["captured_draws"]==9 and pixels["direct_draws"]==3 and pixels["indexed_draws"]==6 and pixels["exact_stage_modules"]==18 and pixels["exact_prior_pixel_replay"],"prior_authored_draws")
    marks={k:file_state(root/("api-life-"+k),True)[0] for k in NAMES}
    error=file_state(root/"api-census-error",True)[0]
    ss,snap=file_state(root/"api-life-capture9.tsv")
    fs,final=file_state(root/"api-census.tsv")
    def capture_exact(q):
        return bool(q is not None and q["CAPTURED_DIRECT"]==3 and q["CAPTURED_INDEXED"]==6 and q["DRAW_DIRECT"]>=3 and q["DRAW_INDEXED"]>=6)
    snap_exact=capture_exact(snap) and snap["DEVICE_CREATED"]==1 and snap["DEVICE_DESTROYED"]==0
    final_exact=capture_exact(final) and final["DEVICE_CREATED"]==1 and final["DEVICE_DESTROYED"]==1
    if any(v=="invalid" for v in marks.values()) or "invalid" in (ss,fs,error):state="invalid_file"
    elif marks["multiple"]=="valid":state="multiple_device_creation"
    elif marks["start"]!="valid":state="start_not_observed"
    elif not snap_exact:state="capture_snapshot_not_admitted"
    elif marks["finish-enter"]!="valid":state="destroy_hook_not_observed"
    elif marks["finish-inactive"]=="valid":state="destroy_hook_inactive"
    elif marks["finish-failed"]=="valid" or error=="valid":state="finish_or_counter_failure"
    elif marks["finish-written"]!="valid" or not final_exact:state="final_census_not_admitted"
    else:state="destroy_and_final_file_observed"
    return dict(scope="authored_unity_vulkan_census_lifecycle_diagnostic",
        state=state,markers=marks,error_marker=error,capture_snapshot_file=ss,final_file=fs,
        exact_authored_draw_replay=True,capture_snapshot_exact=bool(snap_exact),final_capture_and_device_counts_exact=bool(final_exact),
        snapshot_device_created=None if snap is None else snap["DEVICE_CREATED"],snapshot_device_destroyed=None if snap is None else snap["DEVICE_DESTROYED"],
        final_device_created=None if final is None else final["DEVICE_CREATED"],final_device_destroyed=None if final is None else final["DEVICE_DESTROYED"],
        complete_api_coverage_verified=False,original_source_acquired=False,original_binding_verified=False,
        original_runtime_descriptor_values_verified=False,production=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest="cmd",required=True)
    q=sp.add_parser("prepare")
    for k in ("layer","counts","wrappers","compose","out"):q.add_argument("--"+k,type=Path,required=True)
    q=sp.add_parser("audit")
    for k in ("private","draws","out"):q.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    if a.cmd=="prepare":prepare(a);return
    result=assess(a.private,json.loads(a.draws.read_text()))
    with a.out.open("x") as f:json.dump(result,f,sort_keys=True)
    print("GT_SH_API_LIFECYCLE "+json.dumps(result,sort_keys=True))
if __name__=="__main__":main()

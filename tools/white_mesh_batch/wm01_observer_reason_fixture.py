"""Verify emitted native observer records from an authored mock dispatch fixture."""
import argparse,json,subprocess,tempfile
from pathlib import Path
from tools.white_mesh_batch import wm01_observer_reason_telemetry as telemetry
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract

MARKERS=("complete","special","missing","dynamic","badinput","threestage","retained")
EXPECTED=(("complete",),("specialization_rejected","fragment_code_missing"),
          ("module_lookup_misses","fragment_code_missing"),("dynamic_vertex",),
          ("vertex_input_description_unadmitted",),("stage_count_not_two",),("complete",))
ROOT_ANCHOR='const char* root="/data/user/0/org.raft.qa.wm01native/files/wm01-layer-capture";'
def need(ok):telemetry.need(ok)

def fixture(a):
    p=json.loads(Path("clients/WHITE_MESH/actual-48031710123.json").read_text())
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48031710123,147358114216,"be52643ea19e8904cc33a4ef009edca1a736b7f1","success",6) and p["host_shared_library_build_verified"])
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);capture=root/"capture";capture.mkdir(mode=0o700)
        raw=telemetry.enhance(a.source.read_bytes()).decode()
        # Redirect only the private marker directory for this native fixture.
        raw=telemetry.replace(raw,ROOT_ANCHOR,'const char* root=std::getenv("WM01_FIXTURE_CAPTURE_DIR");if(!root||!*root)return;')
        (root/"observer-fixture.inc").write_text(raw)
        v=root/"test.vert";f=root/"test.frag"
        v.write_text("#version 450\nvoid main(){gl_Position=vec4(float(gl_VertexIndex==0),float(gl_VertexIndex==1),0,1);}\n")
        f.write_text("#version 450\nlayout(location=0) out vec4 color;void main(){color=vec4(.2,.4,.8,1);}\n")
        for src in (v,f):
            subprocess.run(["glslangValidator","-V","--target-env","vulkan1.1","-o",str(src)+".spv",str(src)],check=True,stdout=subprocess.DEVNULL,timeout=30)
        exe=root/"fixture"
        subprocess.run(["c++","-std=c++17","-O2","-pthread","-I"+str(root),"tools/white_mesh_batch/Wm01ObserverReasonFixture.cpp","-o",str(exe)],check=True,timeout=120)
        r=subprocess.run([str(exe),str(capture),str(v)+".spv",str(f)+".spv"],capture_output=True,text=True,timeout=30)
        need(r.returncode==0 and r.stdout.strip()=="WM01_OBSERVER_MOCK_DISPATCH=PASS shaders=2 pipelines=6 forwarded_draws=7 destroyed_shaders=2")
        files={x.name:x.read_bytes() for x in capture.iterdir() if x.is_file() and not x.is_symlink()}
        need(len(files)==11 and "capture-error" not in files)
        # The ordinary strict trace parser must still reject incomplete draws
        # for route identity, and independently validate the complete SPIR-V.
        windows=contract.trace_windows(files,markers=MARKERS)
        need([len(windows[m]) for m in MARKERS]==[1]*7)
        summary=telemetry.aggregate(files,MARKERS)
        for i,(row,expected) in enumerate(zip(summary["windows"],EXPECTED,strict=True)):
            need(row["marker"]==MARKERS[i] and row["records"]==1 and row["reason_counts"]=={k:1 for k in expected})
        for i,m in enumerate(MARKERS):
            need((windows[m][0][3] is not None)==(i in (0,6)))
        need(windows["complete"]==windows["retained"])
        for i in (0,6):
            need(files[f"{MARKERS[i]}-{i}.vert.spv"]==(root/"test.vert.spv").read_bytes())
            need(files[f"{MARKERS[i]}-{i}.frag.spv"]==(root/"test.frag.spv").read_bytes())
        return dict(status="OBSERVED_AUTHORED_NATIVE_MOCK_DISPATCH",mock_forwarded_draws=7,reason_records_exact=7,complete_module_records=2,incomplete_module_records=5,retained_pipeline_modules_exact=True,emission_parser_agreement=True,independent_spirv_validation=True,original_assets_loaded=False,actual_vulkan_driver=False,actual_android=False,old_shader_identity_verified=False,game_runtime=False,XAPK=False,reason_census=summary)
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    q=fixture(a);a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM01_OBSERVER_MOCK_FIXTURE "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()

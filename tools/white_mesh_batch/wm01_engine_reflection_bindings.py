"""Source-free actual engine reflection binding observation.
Authored renderer and known cube labels, no manual global binding. Distinguish
engine slots and decoded output from actual original shader/scene parity.
"""
import argparse,base64,json,math,struct,subprocess,unittest
from pathlib import Path
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar
LABELS=("a","b","a_rollback","zero_intensity","intensity_rollback","probes_off","probes_rollback")
FIELDS=("raw0","raw1","hdr0","hdr1","decoded0","decoded1","box0max","box0min","probe0","box1max","box1min","probe1","control")
WIDTH=18
def need(x):
    if not x:raise ValueError("engine_reflection_contract")
def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47608487625.json").read_text());q=r["observation"]
    need(r["run_id"]==47608487625 and r["job_id"]==145952515687 and r["head_sha"]=="2e9c1ca376f0177609277d3424d39a15379df094" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_SELECTED_REFLECTION_INSTRUCTIONS" and q["selected_lane"]==0 and q["selected_projected_key_ordinal"]==20 and q["merged_constant_buffer_offsets_exact"] is True and q["reflected_member_offsets"]==28)
    for i in range(2):
        n="unity_SpecCube"+str(i)
        need(q["translated_spirv"]["image_instruction_counts"][n]=={"OpImageSampleExplicitLod":1})
        need(q["merged_numeric"][n+"_HDR"]["merged_member_records"]==1)
def once(s,a,b):
    need(s.count(a)==1);return s.replace(a,b,1)
def stage(project,transport):
    history()
    p=project/"Assets/Editor/Wm01RuntimePlayerBuild.cs"
    s=once(p.read_text(),"PlayerSettings.colorSpace=ColorSpace.Linear;",'''PlayerSettings.SetMobileMTRendering(BuildTargetGroup.Android,false);PlayerSettings.graphicsJobs=false;
     Need(!PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android)&&!PlayerSettings.graphicsJobs);
     PlayerSettings.colorSpace=ColorSpace.Linear;''')
    p.write_text(s)
    t=Path("tools/white_mesh_batch/wm01_android_lifecycle_nodraw_transport.sh").read_text()
    t=once(t,'assert r["android_player"] is True and r["linear"] is True and r["no_draw_control"] is True\nassert type(r["explicit_draw_count"]) is int and r["explicit_draw_count"]==0 and type(r["authored_gpu_resource_count"]) is int and r["authored_gpu_resource_count"]==0\nprint("WM01_NODRAW_RECEIPT=PASS explicit_draws=0 authored_gpu_resources=0")',
        '''assert r["android_player"] is True and r["linear"] is True and r["graphics_multi_threaded"] is False
assert r["authored_control_exact"] is True and r["no_local_probes"] is True and len(r["rows"])==7
print("WM01_ENGINE_REFLECTION_GUEST_RECEIPT=PASS")''')
    transport.write_text(t);subprocess.run(["bash","-n",str(transport)],check=True)
def values(raw):
    need(len(raw)==WIDTH*16);return tuple(struct.iter_unpack("<4f",raw))
def authored(which):
    need(which in ("a","b"))
    return tuple((1+j/64,.5,2.,1.) if which=="a" else (2+j/64,.25,3.,1.) for j in range(WIDTH))
def authored_bytes(which):return b"".join(struct.pack("<4f",*x) for x in authored(which))
def matches(a,b):return sum(x==y for x,y in zip(values(a),values(b),strict=True))
def summarize(raw,want):
    v=values(raw);return dict(finite_vectors=sum(all(math.isfinite(x) for x in y) for y in v),
        uniform=len(set(v))==1,exact_authored_samples=matches(raw,want))
def verify(p,run,outcome,o):
    history();f=read_tar(p/"baseline.tar");need(set(f)=={"receipt.json"} and f["receipt.json"]==(p/"baseline-receipt.tmp").read_bytes())
    r=json.loads(f["receipt.json"])
    need(r["run_id"]==run and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe")
    need(r["android_player"] is r["linear"] is r["half_supported"] is r["float_target"] is r["authored_control_exact"] is r["no_local_probes"] is True and r["graphics_multi_threaded"] is False)
    need([x["label"] for x in r["rows"]]==list(LABELS))
    rows={};o["phase"]="raster_measurement"
    for x in r["rows"]:
        label=x["label"];need(x["settings_exact"] is x["repeat_exact"] is True and x["probe_usage"]==(0 if label=="probes_off" else 1) and x["reflection_intensity"]==(0 if label=="zero_intensity" else 1))
        need(len(x["field_base64"])==len(FIELDS));d=dict(zip(FIELDS,(base64.b64decode(b,validate=True) for b in x["field_base64"]),strict=True))
        need(all(len(v)==WIDTH*16 for v in d.values()) and d["control"]==authored_bytes("a"))
        rows[label]=d
    o["rows"]=[]
    for label,d in rows.items():
        want=authored_bytes("b" if label=="b" else "a")
        o["rows"].append(dict(label=label,fields={k:summarize(v,want) for k,v in d.items() if k!="control"}))
    a=rows["a"]
    o["contrast"]={label:{k:WIDTH-matches(a[k],rows[label][k]) for k in FIELDS[:-1]} for label in LABELS[1:]}
    o["all_rollback_fields_exact"]=all(rows[n]==a for n in ("a_rollback","intensity_rollback","probes_rollback"))
    o["custom_cube0_switch_exact"]=all(rows[n]["raw0"]==authored_bytes(n) for n in ("a","b"))
    o["custom_cube1_switch_exact"]=all(rows[n]["raw1"]==authored_bytes(n) for n in ("a","b"))
    o.update(status="OBSERVED_AUTHORED_ENGINE_REFLECTION_BINDINGS",phase="complete",clean_exit=outcome=="success",actual_guest_renderer=True,
        authored_control_samples_exact=WIDTH*7,field_captures=2*len(FIELDS)*len(LABELS),no_local_probes=True,manual_global_binding=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("project","transport","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="stage":stage(a.project,a.transport);return 0
    o=dict(status="INCONCLUSIVE",phase="history",original_assets_loaded=False,original_engine_binding_verified=False,original_runtime_hdr_values_verified=False,original_default_skybox_mode_verified=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:verify(a.guest,a.run_id,a.outcome,o)
    except Exception as e:o.update(failure_type=type(e).__name__)
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ENGINE_REFLECTION_BINDINGS "+json.dumps(o,sort_keys=True))
    return 0 if o.get("clean_exit") is True else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_samples(self):
        a,b=authored_bytes("a"),authored_bytes("b")
        self.assertEqual(matches(a,a),18);self.assertEqual(matches(a,b),0)
        self.assertEqual(summarize(a,a),dict(finite_vectors=18,uniform=False,exact_authored_samples=18))
    def test_stage(self):
        import tempfile,shutil
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);ed=p/"Assets/Editor";ed.mkdir(parents=True)
            shutil.copyfile("tools/white_mesh_batch/Wm01RuntimePlayerBuild.cs",ed/"Wm01RuntimePlayerBuild.cs")
            stage(p,p/"transport.sh")
            self.assertIn("WM01_ENGINE_REFLECTION_GUEST_RECEIPT", (p/"transport.sh").read_text())
if __name__=="__main__":raise SystemExit(main())

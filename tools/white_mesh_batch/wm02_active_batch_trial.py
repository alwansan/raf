"""Same-acquisition WM02 reference router plus bounded new active scene trials.
Reuse the admitted single-case contract without weakening it. Case 0 is not
replayed. Each new representative needs independent A/B/A and guest evidence.
"""
import argparse,contextlib,json,shutil,subprocess,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm02_active_batch_scope as scope
from tools.white_mesh_batch import wm02_active_scene_bundle_aba as aba
from tools.white_mesh_batch import wm02_active_guest_transport as guest
from tools.white_mesh_batch import wm02_active_guest_raster_contract as bridge
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior

need=scope.need;load=scope.load;sha=scope.sha
STATUS="PREPARED_WM02_ACTIVE_BATCH_WITH_ROUTER"
LIMIT=3

def history():
    scope.control_history();guest.history()

def trial_history():
    history()
    p=load(Path("clients/WHITE_MESH/actual-48351420250.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"],p["inherited_control_runs"])==
        (48351420250,148472730941,"6aeffc05dc22b8e42bae39a22ef6a82a99575083","success",7,5,[26]))
    need(p["cleanup_success"] and q["status"]=="AUTHORED_WM02_BATCH_TRIAL_CONTROLS" and q["controls"]==5 and q["errors"]==q["failures"]==0 and not q["actual_guest_draw"])
    p=load(Path("clients/WHITE_MESH/actual-48345753477-attempt2.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["attempt"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
        (48345753477,148459834059,2,"29ebd28f85d60ad228145fbbe2b8bc70860f5c1d","success",32,35))
    need(p["cleanup_success"] and q["run_id"]=="48345753477-2" and q["status"]=="OBSERVED_WM02_GUEST_ROUTE_WINDOWS")
    need(q["actual_route_capture"] and q["candidate_catalog_pair_matched"] and q["candidate_route"]["unique_projected_key"] and q["layer_off_on_frames_exact"] and q["exact_frames"]==48)
    need(not q["original_engine_selection_verified"] and not q["game_runtime"])

def stage(run,*,ubo_layout_boundary=False):
    need(type(ubo_layout_boundary) is bool);trial_history()
    def baseline(a,o,*xs):
        def compose(*ys):
            aba.router.sample4.prior.observe_composition(*ys)
            aba.router.prepare(*ys,run)
            if ubo_layout_boundary:
                from tools.white_mesh_batch import wm02_ubo_boundary_sidecar as boundary
                boundary.retain(*ys,run)
        aba.router.sample4.prior.prior.observe(a,*xs,o,composition_hook=compose)
        need(o["wm02_router_stage_ready"])
    return scope.stage(run,baseline_hook=baseline,status=STATUS,marker="WM02_ACTIVE_BATCH_ROUTER_STAGE")

def stage_gate(a):
    trial_history();s=load(a.stage)
    need(s["status"]==STATUS and s["source_rehash_gate_passed"] and s["wm02_both_export_inventories_unchanged"])
    need(s["wm02_router_stage_ready"] and s["wm02_router_stage_run"]==s["wm02_active_batch_run_id"]==a.run_id)
    need(s["wm02_same_export_signed_zero_hierarchy_exact_matrices"] and s["wm02_full_texture_closure_verified"] and s["wm02_active_batch_staged"])
    need((s["wm02_active_batch_active_renderers"],s["wm02_active_batch_pairs"],s["wm02_active_batch_materials"],s["wm02_active_batch_prior_representatives"])==(56,12,7,1))
    p=scope.ROOT/"batch-input.json";need(sha(p.read_bytes())==s["wm02_active_batch_input_sha256"])
    q=load(p);need(q["run_id"]==a.run_id)
    rows=q["rows"];safe=s["wm02_active_batch_cases"]
    need([x["ordinal"] for x in rows]==[x["ordinal"] for x in safe]==list(range(12)))
    for x,y in zip(rows,safe,strict=True):
        need(x["status"]==y["status"] and x["represented_renderers"]==y["represented_renderers"])
    need(rows[0]["status"]=="historical_representative" and sum(x["represented_renderers"] for x in rows)==56)
    need(sum(x["status"]=="packet_ready" for x in rows)==s["wm02_active_batch_new_packets"])
    return s,rows

def choose(rows,safe,limit=LIMIT):
    need(type(limit) is int and 1<=limit<=3)
    ready=[x for x in safe if x["ordinal"]!=0 and x["status"]=="packet_ready"]
    out=[];seen=set()
    # First use diverse materials, then remaining mesh pairs in rank order.
    for x in ready:
        if len(out)==limit:break
        if x["material_rank"] not in seen:
            out.append(x["ordinal"]);seen.add(x["material_rank"])
    for x in ready:
        if len(out)==limit:break
        if x["ordinal"] not in out:out.append(x["ordinal"])
    need(len(out)==min(limit,len(ready)) and len(set(out))==len(out) and all(rows[i]["status"]=="packet_ready" for i in out))
    return out

def stage_player(out):
    history();bridge.stage_player(out)
    p=out/prior.PLAYER;s=p.read_text()
    s=prior.replace(s,'x.textures.Length==3&&x.materials[0].slots.Length==5','x.textures.Length>=1&&x.textures.Length<=5&&x.materials[0].slots.Length==5')
    s=prior.replace(s,'q.case_index==0','q.case_index>0&&q.case_index<=11')
    p.write_text(s);subprocess.run(["bash","-n",str(out/prior.TRANSPORT)],check=True)

def select(a,o,*,selection=None):
    s,rows=stage_gate(a);r=load(a.router_verify)
    need(r["status"]==aba.router.OBSERVED and r["run_id"]==a.run_id and r["wm02_exact_integrated_shader_admitted"])
    need(r["wm02_router_totals"]["decoded"]==r["wm02_router_totals"]["calibrated_graph"]==31 and r["wm02_router_totals"]["metadata_exact"]==93)
    selected=choose(rows,s["wm02_active_batch_cases"]) if selection is None else selection(s,rows)
    need(type(selected) is list and 0<=len(selected)<=LIMIT and len(set(selected))==len(selected))
    need(all(type(i) is int and 1<=i<=11 and rows[i]["status"]=="packet_ready" for i in selected))
    need(not aba.ROUTER_PRIVATE.exists() and not aba.ROUTER_PROJECT.exists())
    aba.router.PRIVATE.rename(aba.ROUTER_PRIVATE);aba.router.PROJECT.rename(aba.ROUTER_PROJECT)
    o.update(status="PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN",phase="complete",selected_ordinals=selected,selected_new_pairs=len(selected),
        all_ready_new_pairs=s["wm02_active_batch_new_packets"],deferred_ready_new_pairs=s["wm02_active_batch_new_packets"]-len(selected),reference_catalog_pairs=31)

def case_projection(a,*,selection=None):
    s,rows=stage_gate(a);plan=load(a.plan)
    need(plan["status"]=="PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN" and plan["run_id"]==a.run_id)
    selected=choose(rows,s["wm02_active_batch_cases"]) if selection is None else selection(s,rows)
    need(plan["selected_ordinals"]==selected and type(selected) is list and len(set(selected))==len(selected))
    need(type(a.trial) is int and 1<=a.trial<=LIMIT and a.trial<=len(selected))
    i=selected[a.trial-1];row=rows[i];safe=s["wm02_active_batch_cases"][i]
    need(row["status"]==safe["status"]=="packet_ready")
    return dict(s,wm02_active_packet_input_sha256=row["input_sha256"],wm02_active_packet_depth=safe["depth"],
        wm02_active_packet_retained_documents=safe["documents"],wm02_active_packet_files=safe["files"],wm02_active_packet_texture_count=safe["textures"]),i

def prepare_case(a,o,*,selection=None):
    s,i=case_projection(a,selection=selection);o["case_index"]=i
    private=scope.ROOT/("case-%02d"%i);project=scope.ROOT/("project-%02d"%i)
    need(not aba.active.PRIVATE.exists() and not aba.active.PROJECT.exists())
    aba.prepare_case(a,o,s,private,project,aba.ROUTER_PRIVATE)
    private.rename(aba.active.PRIVATE);project.rename(aba.active.PROJECT)

def verify_case(a,o,*,selection=None):
    s,i=case_projection(a,selection=selection);o["case_index"]=i
    need(load(a.prepare)["case_index"]==i)
    aba.verify_case(a,o,s)

def guest_case(a,o,prepare,*,selection=None):
    s,i=case_projection(a,selection=selection);o["case_index"]=i
    need(load(a.bundle_verify)["case_index"]==load(a.aba_prepare)["case_index"]==i)
    if prepare:
        guest.prepare(a,case_index=i);o.update(status="PREPARED_WM02_BATCH_GUEST",phase="complete")
    else:guest.verify(a,o,case_index=i)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_diverse_new_cases(self):
        rows=[dict(ordinal=i,status="packet_ready",material_rank=(i-1)//2) for i in range(12)]
        rows[0]["status"]="historical_representative";rows[3]["status"]="texture_unproved"
        self.assertEqual(choose(rows,rows),[1,4,5])
        self.assertEqual(choose(rows,rows,1),[1])
    def test_no_repeat_and_empty(self):
        rows=[dict(ordinal=i,status="texture_unproved",material_rank=0) for i in range(12)]
        rows[0]["status"]="historical_representative";self.assertEqual(choose(rows,rows),[])
        rows[9]["status"]="packet_ready";self.assertEqual(choose(rows,rows),[9])
    def test_variable_depth_and_identity_partition(self):
        o,arms,digests=bridge.Controls().fixture()
        p=o["packet"];p["depth"]=10;p["retained_documents"]=22
        self.assertEqual(bridge.arm_plan(o,arms,digests,case_index=2)["depth"],10)
        with self.assertRaises(ValueError):bridge.arm_plan(o,arms,digests)
        p["retained_documents"]=20
        with self.assertRaises(ValueError):bridge.arm_plan(o,arms,digests,case_index=2)
    def test_player_stage(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"player";stage_player(p);s=(p/prior.PLAYER).read_text()
            self.assertIn("q.case_index>0&&q.case_index<=11",s);self.assertIn("x.textures.Length>=1&&x.textures.Length<=5",s)
            self.assertIn("stream.Length==48L*Size*Size*4",s)

def main():
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="stage":
        del sys.argv[1]
        opt="--ubo-layout-boundary" in sys.argv
        if opt:sys.argv.remove("--ubo-layout-boundary")
        return stage(sys.argv[sys.argv.index("--run-id")+1],ubo_layout_boundary=opt)
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage-player","router-stage-projection","select","prepare-case","verify-case","prepare-guest","verify-guest"))
    for k in ("out","stage","router-verify","plan","prepare","decoder","bundle-verify","aba-prepare","guest","build","thread","apk","player-stage"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--trial",type=int);p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="stage-player":trial_history();stage_player(a.player_stage);return 0
    if a.mode=="router-stage-projection":aba.project_receipt(stage_gate(a)[0],aba.router.STAGED,a.out);return 0
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,white_mesh_repair_verified=False,actual_guest_draw=False,android_runtime_draw_verified=False,production_modified=False,original_payload_exported=False,physical_phone=False,original_lighting_verified=False,actual_route_capture=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_BATCH_TRIAL_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                if a.mode=="select":select(a,o)
                elif a.mode=="prepare-case":prepare_case(a,o)
                elif a.mode=="verify-case":verify_case(a,o)
                else:guest_case(a,o,a.mode=="prepare-guest")
        except Exception as ex:o.update(failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_BATCH_TRIAL_"+a.mode.upper().replace("-","_")+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_BATCH_TRIAL_CONTROLS","PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN","PREPARED_WM02_ACTIVE_BUNDLE_ABA",aba.OBSERVED,"PREPARED_WM02_BATCH_GUEST",guest.STATUS) else 2
if __name__=="__main__":raise SystemExit(main())

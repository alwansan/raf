"""Isolate the missing WM02 case5 compiler variants without changing the material.
Build the identical source-bound scene under default, Keep All, restored
instancing stripping settings. Independently check each actual binary, not
only the compiler callback. A Keep All result is not a runtime repair claim.
"""
import argparse,contextlib,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger
from tools.white_mesh_batch import wm02_active_scene_bundle_aba as aba
from tools.white_mesh_batch import wm02_active_bundle_aba_contract as contract
from tools.white_mesh_batch import wm02_route_capture_contract as routes

need=trial.need;load=trial.load;sha=trial.sha
CASE=5;TRIAL=3
FOLDERS=("bundle-b-default","bundle-b","bundle-b-default-rollback")
LABELS=("default","keep_all","restored")
SETTINGS=("stripunused","keepall","stripunused")

def history():
    p=load(Path("clients/WHITE_MESH/actual-48352227530.json"));r=ledger.reconcile_first_actual(p)
    q=load(Path("clients/WHITE_MESH/actual-48358319096.json"));v=q["observation"]
    need((q["run_id"],q["job_id"],q["head_sha"],q["conclusion"],q["successful_steps"],q["authored_controls"])==
         (48358319096,148497587132,"5793f4c1f992cabf525373146e93e1566702c9b3","success",7,5))
    need(q["cleanup_success"] and v["actual_batch_reconciled"] and all(v[k]==x for k,x in r.items()))
    need(p["plan_observation"]["selected_ordinals"]==[1,2,5])
    c=p["case_observations"][TRIAL-1];need(c["ordinal"]==CASE and not c["guest"])
    v=c["verify"];need(v["phase"]=="serialized_arm_discrepancy" and not v["admitted"] and v["editor_aba_arms_built"]==3 and v["editor_aba_original_files_restored"])
    need(v["binary_checks"][0]["check"]==v["binary_checks"][2]["check"]=="complete")
    need(v["binary_checks"][1]["check"]=="binary_shader_catalog" and v["binary_checks"][1]["candidate_pass_states_exact_except_program_id"]==4)
    rows=[x["rows"][0] for x in v["candidate_scene_compiler_callbacks"]]
    need([x["kept_distinct"] for x in rows]==[4,13,4,2] and [x["missing_original"] for x in rows]==[4,0,4,0] and not any(x["removed_original"] for x in rows))
    return p["stage_observation"],rows

def actual_history():
    history()
    p=load(Path("clients/WHITE_MESH/actual-48360683767.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48360683767,148506076427,"b994e3fb1393bb92e0602f88cb0252e1e811af3b","success",7,4))
    need(p["cleanup_success"] and q["status"]=="AUTHORED_WM02_CASE5_RETENTION_CONTROLS" and q["controls"]==4 and q["errors"]==q["failures"]==0 and not q["actual_case5_retention_observed"])

def editor_source():
    s=aba.editor_source()
    a='''     Wm02IntegratedOriginalFilter.Begin(candidate,plan.lanes);
     try{arms.Add(new AbaArm{name="B",sha256=BuildArm(root,"bundle-b",p,candidate)});}
     finally{q.compiler_rows=Wm02IntegratedOriginalFilter.End();}'''
    b='''     arms.Add(new AbaArm{name="B",sha256=RetentionContrast(root,project,p,plan,candidate,q,run)});'''
    need(s.count(a)==1 and s.rstrip().endswith("}"))
    helper=Path(__file__).with_name("Wm02Case5RetentionMethods.cs.inc").read_text()
    need(helper.count("static string RetentionContrast(")==1)
    return s.replace(a,b).rstrip()[:-1]+helper+"\n}\n"

def scope_gate(a):
    actual_history();old,_=history();s,i=trial.case_projection(a);need(i==CASE and a.trial==TRIAL)
    ledger.compare_scope(old,load(a.stage),"48352227530-1",a.run_id)
    need(s["wm02_active_packet_depth"]==9 and s["wm02_active_packet_texture_count"]==3)
    return s

def prepare(a,o):
    scope_gate(a);prepare_scoped(a,o,CASE)

def prepare_scoped(a,o,case_index,*,selection=None):
    """Internal shared transaction; caller authenticates its own historical scope."""
    _,i=trial.case_projection(a,selection=selection);need(i==case_index)
    trial.prepare_case(a,o,selection=selection)
    need(o["case_index"]==case_index)
    f=aba.active.PROJECT/"Assets/Editor/Wm02ActiveBundleAba.cs"
    need(f.read_text()==aba.editor_source())
    f.write_text(editor_source());o["retention_experiment_editor_staged"]=True

def callback_sets(lanes,rows):
    need(type(rows) is list and 0<len(rows)<=32768)
    result=[]
    for i,l in enumerate(lanes):
        want={frozenset(x["keywords"]) for x in l["variants"]}
        cover={frozenset(x["keywords"]) for x in l["candidate_keys"]}
        rs=[x for x in rows if x["ordinal"]==i and x["stage"]=="Vertex"]
        need(all(x["platform"]=="Vulkan" and type(x["kept"]) is bool for x in rs))
        incoming={aba.router.strip.projected(l,x["keywords"]) for x in rs}
        kept={aba.router.strip.projected(l,x["keywords"]) for x in rs if x["kept"]}
        removed={aba.router.strip.projected(l,x["keywords"]) for x in rs if not x["kept"]}
        need(incoming<=cover and kept==incoming&want and not removed&want and removed==incoming-want)
        result.append(dict(want=want,incoming=incoming,kept=kept,missing=want-kept,removed=removed))
    need(len(result)==4 and all(type(x["ordinal"]) is int and 0<=x["ordinal"]<4 for x in rows))
    return result

def compare_callbacks(lanes,default,keep,restored):
    a,b,c=[callback_sets(lanes,x) for x in (default,keep,restored)]
    need(a==c and [len(x["missing"]) for x in a]==[4,0,4,0])
    need([len(x["kept"]) for x in a]==[4,13,4,2])
    need(all(x["kept"]<=y["kept"] for x,y in zip(a,b,strict=True)))
    missing=[x for r in a for x in r["missing"]]
    restored_keys=[y["kept"]-x["kept"] for x,y in zip(a,b,strict=True)]
    axis="INSTANCING_ON"
    complementary=all((k-{axis}) in x["kept"] for x in a for k in x["missing"])
    return dict(default_kept=[len(x["kept"]) for x in a],keep_all_kept=[len(x["kept"]) for x in b],
        restored_kept=[len(x["kept"]) for x in c],default_missing=[len(x["missing"]) for x in a],
        keep_all_missing=[len(x["missing"]) for x in b],restored_missing=[len(x["missing"]) for x in c],
        recovered_keys_by_pass=[len(x) for x in restored_keys],default_restored_key_sets_exact=True,
        missing_keys_all_instancing_axis=all(axis in k for k in missing),missing_keys_complementary_without_instancing_axis=complementary,
        recovered_all31=all(not x["missing"] for x in b))

def verify(a,o):
    s=scope_gate(a);verify_scoped(a,o,s,CASE)
    o["actual_case5_retention_observed"]=True

def verify_scoped(a,o,s,case_index):
    """Check identical reversible retention, independent of selected ordinal."""
    o["case_index"]=case_index
    need(load(a.prepare)["case_index"]==case_index and load(a.prepare)["retention_experiment_editor_staged"])
    private=aba.active.PRIVATE;plan=load(private/"aba-input.json");q=load(private/"case5-retention-build.json")
    o["retention_phase"]=q["phase"] if q["phase"] in ("entry","default","keep_all","restored","complete") else "unknown"
    o.update(settings_restored=q["settings_restored"],graphics_file_bytes_restored=q["graphics_file_bytes_restored"],
        original_material_instancing=q["original_material_instancing"],retention_arms_built=len(q["arms"] or []))
    need(q["run_id"]==a.run_id and q["input_sha256"]==sha((private/"aba-input.json").read_bytes())==load(a.prepare)["aba_input_sha256"])
    need(q["complete"] and q["phase"]=="complete" and q["settings_restored"] and q["graphics_file_bytes_restored"])
    need((q["before_setting"],q["keep_setting"],q["after_setting"])==SETTINGS)
    rows=q["arms"];need(tuple(x["label"] for x in rows)==LABELS and tuple(x["setting"] for x in rows)==SETTINGS)
    need(all(x["original_files_exact"] is True and x["material_instancing"] is q["original_material_instancing"] for x in rows))
    oracle=contract.packet_oracle(private,plan["input_sha256"])
    p=oracle["packet"];_,mat=aba.active.tx.selective.material_body((private/"payload"/p["material"]).read_bytes())
    flag=mat["m_EnableInstancingVariants"];need(type(flag) in (bool,int) and flag in (0,1) and bool(flag)==q["original_material_instancing"])
    o["original_saved_instancing_exact"]=True
    rp=load(aba.ROUTER_PRIVATE/"input.json")
    need(rp["lanes"]==plan["lanes"])
    o.update(compare_callbacks(rp["lanes"],*(x["compiler_rows"] for x in rows)))
    need(load(private/"aba-build.json")["compiler_rows"]==rows[1]["compiler_rows"])
    raw=(aba.ROUTER_PRIVATE/"bundle/wm02-integrated-original").read_bytes();need(sha(raw)==load(aba.ROUTER_PRIVATE/"build.json")["bundle_sha256"])
    parsed,entries=aba.router.load_shader(raw,rp["name"]);ref=routes.actual_catalog(rp,parsed,entries,a.decoder)
    binary=[]
    for z,folder in zip(rows,FOLDERS,strict=True):
        progress=dict(setting=z["setting"],label=z["label"])
        try:
            contract.inspect_arm(private/folder/"wm02-active",z["bundle_sha256"],oracle,"B",route_packet=rp,reference_catalog=ref,decoder=a.decoder,progress=progress)
            progress["catalog_exact"]=True
        except ValueError:
            progress["catalog_exact"]=False
        binary.append(progress)
    o["retention_binary_checks"]=binary
    need(all(x.get("candidate_pass_states_exact_except_program_id")==4 for x in binary))
    need(binary[0]["catalog_exact"]==binary[2]["catalog_exact"])
    need(not binary[0]["catalog_exact"] and binary[0]["check"]==binary[2]["check"]=="binary_shader_catalog")
    # Reuse all original strict independent A/B/A checks on the Keep All arm.
    aba.verify_case(a,o,s)
    o["retention_keep_all_catalog_exact"]=binary[1]["catalog_exact"]
    o["retention_effect_proven"]=o["recovered_all31"] and binary[1]["catalog_exact"] and o.get("admitted") is True
    o["instancing_axis_causal_discriminator"]=o["retention_effect_proven"] and o["missing_keys_all_instancing_axis"] and o["missing_keys_complementary_without_instancing_axis"]

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_editor_setting_only_and_restore(self):
        s=editor_source()
        self.assertEqual(s.count('RetentionContrast(root,project,p,plan,candidate,q,run)'),1)
        self.assertIn('FindProperty("m_InstancingStripping")',s)
        self.assertIn('RetentionWrite("keepall")',s);self.assertIn('if(RetentionRead()!=before)RetentionWrite(before)',s)
        self.assertIn('m.enableInstancing==originalInstancing',s)
        self.assertIn('Need(z.settings_restored&&z.graphics_file_bytes_restored)',s)
        self.assertNotIn('m.enableInstancing=',s.replace('m.enableInstancing==',''))
    def fixture(self):
        p,_,_=routes.Controls().fixture()
        lanes=p["lanes"]
        for i in (0,2):
            key=lanes[i]["keywords"][0]["name"]
            for row in lanes[i]["keywords"]:
                if row["name"]==key:row["name"]="INSTANCING_ON"
            for row in lanes[i]["variants"]+lanes[i]["candidate_keys"]:
                row["keywords"]=["INSTANCING_ON" if k==key else k for k in row["keywords"]]
        def rows(strip):
            return [dict(ordinal=i,stage="Vertex",platform="Vulkan",keywords=r["keywords"],kept=r["keywords"] in [v["keywords"] for v in l["variants"]])
                for i,l in enumerate(lanes) for r in l["candidate_keys"] if not(strip and i in (0,2) and "INSTANCING_ON" in r["keywords"])]
        return lanes,rows(True),rows(False)
    def test_exact_missing_axis_and_retention(self):
        lanes,a,b=self.fixture();q=compare_callbacks(lanes,a,b,a)
        self.assertEqual(q["recovered_keys_by_pass"],[4,0,4,0]);self.assertTrue(q["missing_keys_all_instancing_axis"])
        self.assertTrue(q["missing_keys_complementary_without_instancing_axis"] and q["recovered_all31"])
    def test_no_waiver_on_missing_or_removed(self):
        lanes,a,b=self.fixture()
        q=compare_callbacks(lanes,a,a,a);self.assertFalse(q["recovered_all31"])
        with self.assertRaises(ValueError):compare_callbacks(lanes,a,b,b)
        b[0]["kept"]=False
        with self.assertRaises(ValueError):compare_callbacks(lanes,a,b,a)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","prepare","verify"))
    for k in ("out","stage","plan","router-verify","prepare","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--trial",type=int,default=TRIAL);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=CASE,actual_case5_retention_observed=False,actual_guest_draw=False,game_runtime=False,white_mesh_repair_verified=False,production_modified=False,original_payload_exported=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_CASE5_RETENTION_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                if a.mode=="prepare":prepare(a,o)
                else:verify(a,o)
        except Exception as ex:o.update(status="INCONCLUSIVE",failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_CASE5_RETENTION_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_CASE5_RETENTION_CONTROLS","PREPARED_WM02_ACTIVE_BUNDLE_ABA",aba.OBSERVED) else 2
if __name__=="__main__":raise SystemExit(main())

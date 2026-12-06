"""Direct source-derived skybox raster sensitivity to synthetic numeric groups.

Use actual unmodified rebuilt skybox, five authenticated native texture
candidates, 40 non-engine source names, and fixed small finite test values.
This is a sensitivity experiment, not a recovered original runtime state.
"""
import argparse,contextlib,json,math,tempfile,unittest,struct
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_skybox_numeric_candidate_runtime as base
from tools.white_mesh_batch import wm01_skybox_matrix_access as audit
from tools.white_mesh_batch import wm01_skybox_matrix_uint_runtime as recent
from tools.white_mesh_batch import wm01_skybox_uniform_probe_runtime as probe
from tools.white_mesh_batch import wm01_skybox_stage_tagged_uniforms as tagged
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar
from scripts.t3_spirv_interface_name_drift import read_reflection

need=base.need
LABELS=("baseline","vertex_only","fragment_only","shared_only","exclusive_both","scalar_all","baseline_rollback","scalar_all_repeat")
MASKS=(0,1,2,4,3,7,0,7)
N=64

def history():
    old=recent.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47654323794.json").read_text());q=r["observation"]
    need(r["run_id"]==47654323794 and r["job_id"]==146097174239
        and r["head_sha"]=="bdfff400ed9cda7189b19161ffa0959716dcf5b5" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_AUTHORED_INTEGER_METADATA")
    s=q["summary"];need(s["uint_metadata_shape_calibrated"] and s["all_authored_scalar_metadata_and_loads_exact"]
        and s["raw_uint_int_shapes_equal"] and s["distinct_stage_coordinates"]==8)
    need(s["authored_shapes"]["uint"]==[[1,1,1,False,0]])
    r=json.loads(Path("clients/WHITE_MESH/actual-47653426616.json").read_text());q=r["observation"]
    need(r["run_id"]==47653426616 and r["job_id"]==146094359755
        and r["head_sha"]=="5a1f61a4d754167f5c6b56f7f17b164055e671d8" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SKYBOX_MATRIX_UINT_ANDROID"
        and q["authored_matrix_uint_controls_exact"] is q["all_diagnostic_matrix_uint_globals_exact"]
        is q["all_diagnostic_scalar_vector_lanes_exact"] is True)
    need(q["matrix_uint_counts"]["vertex"]["expected_exact_lanes"]==36 and q["matrix_uint_counts"]["fragment"]["expected_exact_lanes"]==1)
    r=json.loads(Path("clients/WHITE_MESH/actual-47655355676.json").read_text());q=r["observation"]
    need(r["run_id"]==47655355676 and r["job_id"]==146100422541
        and r["head_sha"]=="b9c95ed8afca51311c1c669989f3c8412bfa2a1b" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SOURCE_PERTURBATION_ANDROID"
        and q["synthetic_combined_nonblack_contrast_verified"] is True)
    p=q["perturbation"];need(p["baseline_rollback_exact"] and p["combined_repeat_exact"]
        and p["rows"]["scalar_vector"]["finite_nonblack"]==192
        and p["rows"]["combined"]["finite_nonblack"]==195)
    return old

def stage(a,o):
    old=history();q={};audit.audit(a,q)
    need(q["source_tables"]==old["source_tables"] and q["authored_matrix_controls"]==old["authored_matrix_controls"])
    # Independently calibrated raw integer shape plus exact compiled uint
    # reflection and direct stage-tagged load; raw enum alone is insufficient.
    for row in q["source_tables"]["fragment"]:
        x,=row["unsupported_rows"]
        need(x["metadata_shapes"]==[[1,1,1,False,0]] and x["source_shape"]["type"]=="uint"
             and x["actual_candidate_shapes"]==[x["source_shape"]]
             and x["counts"]["static_direct_load_candidate"]==1)
    src=base.prior.load(a.source/"input.json");saved={x["name"] for x in src["colors"]+src["floats"]}
    refs={s:read_reflection(a.source/"compiler-baseline"/(suffix+".spv")) for s,suffix in zip(tagged.SIDES,("vert","frag"))}
    cal,mapping=tagged.stage.calibrate(tagged.combined.tables_for("binding_control"));need(cal["stage_anchor_calibrated"])
    scalar,coverage=probe.inventory(refs,saved,tagged.combined.tables_for("raw_default")["vertex"],mapping)
    v=set(scalar["vertex"])-{0};f=set(scalar["fragment"])-{0}
    need(len(v-f)==4 and len(f-v)==28 and len(v&f)==1)
    items=[dict(property=x["property"],dimension=x["dimension"],kind="scalar_vector",
                group=4 if i in v&f else 1 if i in v else 2)
           for i,x in enumerate(scalar["items"]) if i!=0]
    need(Counter(x["group"] for x in items)=={1:4,2:28,4:1})
    for s,typ,kind,dim in (("vertex","mat4","matrix",16),("fragment","uint","uint",1)):
        items.extend(dict(property=n,dimension=dim,kind=kind,group=0)
            for n,(_,_,m,cls) in tagged.prior.original_inventory(refs[s],saved).items()
            if m["type"]==typ and not m.get("array") and cls!="known_engine_symbol")
    items.sort(key=lambda x:x["property"])
    need(Counter(x["kind"] for x in items)=={"scalar_vector":33,"matrix":6,"uint":1}
         and len({x["property"] for x in items})==40)
    texture_names={x["property"] for x in base.prior.load(a.texture_private/"Wm01SkyboxTextures.json")["items"]}
    need(not texture_names.intersection(x["property"] for x in items))
    base.stage(a)
    raw=(json.dumps(dict(run_id=a.run_id,items=items),sort_keys=True)+"\n").encode()
    dst=a.project/"Assets/Resources/Wm01SourcePerturbationInput.json";need(not dst.exists())
    dst.write_bytes(raw);dst.chmod(0o600)
    host=base.prior.load(a.packet);host.update(perturb_packet_sha256=base.prior.sha(raw),
        source_stage_member_candidates={"vertex":15,"fragment":30},perturb_source_names=40)
    a.packet.write_text(json.dumps(host,sort_keys=True)+"\n")
    t=a.transport.read_text()
    t=base.prior.engine.once(t,'"numeric_packet","clear"','"numeric_packet","source_perturbation","clear"')
    t=base.prior.engine.once(t,'r["numeric_packet_items"]==5','r["numeric_packet_items"]==5 and r["perturb_restore_exact"] is True and len(r["perturb_rows"])==8')
    t=base.prior.engine.once(t,'WM01_SKYBOX_NUMERIC_CANDIDATE_GUEST_RECEIPT=PASS','WM01_SOURCE_PERTURBATION_GUEST_RECEIPT=PASS')
    a.transport.write_text(t)
    import subprocess
    subprocess.run(["bash","-n",str(a.transport)],check=True)
    o.update(status="PREPARED_SCALAR_STAGE_PARTITION",phase="complete",source_stage_member_candidates=host["source_stage_member_candidates"],
        source_uint_structural_candidate_admitted=True,perturb_source_names=40,
        original_numeric_values_verified=False)

def classify(rows,host):
    need([x["label"] for x in rows]==list(LABELS) and [x["mask"] for x in rows]==list(MASKS))
    views={}
    for row in rows:
        need(row["global_readback_exact"] is True and len(row["samples"])==24)
        views[row["label"]]=[base.prior.decode(x,N) for x in row["samples"]]
    finite=lambda p:all(math.isfinite(x) for x in p)
    def pixels(v):return [p for j in range(0,24,4) for p in base.prior.rgb(v[j],N)]
    def independent(v):
        return sum(finite(x) and x==y for j in range(0,24,4)
            for x,y in zip(base.prior.rgb(v[j],N),base.prior.rgb(v[j+2],N),strict=True))
    summaries={}
    p=pixels(views["baseline"])
    for label,v in views.items():
        q=pixels(v)
        summaries[label]=dict(finite=sum(map(finite,q)),
            finite_nonblack=sum(finite(x) and x!=(0.,0.,0.) for x in q),
            dual_clear_independent=independent(v),
            repeat_exact=all(v[j]==v[j+1] for j in range(0,24,2)),
            finite_changed_from_baseline=sum(finite(x) and finite(y) and x!=y for x,y in zip(p,q,strict=True)),
            new_finite_nonblack=sum((not finite(x) or x==(0.,0.,0.)) and finite(y) and y!=(0.,0.,0.) for x,y in zip(p,q,strict=True)))
    return dict(rows=summaries,baseline_rollback_exact=views["baseline"]==views["baseline_rollback"],
                scalar_all_repeat_exact=views["scalar_all"]==views["scalar_all_repeat"],pixels_per_arm=6*N)

def verify(a,o):
    history();base.verify(a,o);need(o["status"]=="OBSERVED_SKYBOX_NUMERIC_CANDIDATE_ANDROID")
    host=base.prior.load(a.packet);r=json.loads(read_tar(a.guest/"baseline.tar")["receipt.json"])
    need(host["run_id"]==a.run_id and host["perturb_source_names"]==40
        and host["source_stage_member_candidates"]=={"vertex":15,"fragment":30}
        and r["perturb_packet_sha256"]==host["perturb_packet_sha256"] and r["perturb_restore_exact"] is True)
    q=classify(r["perturb_rows"],host)
    o.update(status="OBSERVED_SCALAR_STAGE_PARTITION_ANDROID",phase="complete",measurement_complete=True,
        source_stage_member_candidates=host["source_stage_member_candidates"],source_uint_structural_candidate_admitted=True,
        perturbation=q,perturb_source_names=40,perturb_restore_exact=True,
        original_numeric_values_verified=False,source_program_uniform_delivery_verified=False,
        original_game_repair_verified=False,source_program_arithmetic_equivalence_verified=False)
    o["scalar_all_prior_count_reproduced"]=q["baseline_rollback_exact"] and q["scalar_all_repeat_exact"] and q["rows"]["baseline"]["finite_nonblack"]==0 and q["rows"]["scalar_all"]["finite_nonblack"]==192 and q["rows"]["scalar_all"]["dual_clear_independent"]==6*N
    o["isolated_group_positive"]={k: q["baseline_rollback_exact"] and q["rows"][k]["repeat_exact"] and q["rows"][k]["dual_clear_independent"]==6*N and q["rows"][k]["new_finite_nonblack"]>0 for k in ("vertex_only","fragment_only","shared_only","exclusive_both")}

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("texture-private","layout","source","project","transport","packet","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCALAR_STAGE_PARTITION "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_SCALAR_STAGE_PARTITION","OBSERVED_SCALAR_STAGE_PARTITION_ANDROID") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        import base64
        return [dict(label=l,mask=m,global_readback_exact=True,
            samples=[base64.b64encode(struct.pack("<4f",float(m!=0),0,0,1)*N).decode()]*24)
            for l,m in zip(LABELS,MASKS)]
    def test_contrast(self):
        q=classify(self.fixture(),{})
        self.assertEqual(q["rows"]["scalar_all"]["new_finite_nonblack"],384)
        self.assertTrue(q["baseline_rollback_exact"] and q["scalar_all_repeat_exact"])
    def test_rollback_rejection(self):
        rows=self.fixture();rows[6]["samples"]=rows[5]["samples"]
        self.assertFalse(classify(rows,{})["baseline_rollback_exact"])
    def test_dual_clear_rejection(self):
        rows=self.fixture();rows[5]["samples"][2]=rows[0]["samples"][2]
        self.assertEqual(classify(rows,{})["rows"]["scalar_all"]["dual_clear_independent"],320)

if __name__=="__main__":raise SystemExit(main())

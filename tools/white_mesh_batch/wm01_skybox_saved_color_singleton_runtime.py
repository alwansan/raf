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
from tools.white_mesh_batch import wm01_skybox_vertex_field_providers as providers

need=base.need
LABELS=("baseline","constructor_only","saved_3_only","saved_4_only","saved_pair_only","constructor_saved_3","constructor_saved_4","constructor_saved_pair","constructor_synthetic_fragment","baseline_rollback","constructor_saved_3_repeat","constructor_saved_4_repeat","constructor_saved_pair_repeat")
MASKS=(0,33,64,128,192,97,161,225,63,0,97,161,225)
ORDINALS=(2,6,7,37)
PARTITIONS=("fields","methods","literals","other")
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
    r=json.loads(Path("clients/WHITE_MESH/actual-47657239587.json").read_text());q=r["observation"]
    need(r["run_id"]==47657239587 and r["job_id"]==146106391097 and r["head_sha"]=="e8e9a1ecb04a039bdf3ae56e610edbdf9d3f60ab"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_SCALAR_STAGE_PARTITION_ANDROID"
        and q["scalar_all_prior_count_reproduced"])
    p=q["perturbation"];need(p["baseline_rollback_exact"] and p["scalar_all_repeat_exact"]
        and [p["rows"][k]["finite_nonblack"] for k in ("baseline","fragment_only","exclusive_both","scalar_all")]==[0,4,192,192])
    r=json.loads(Path("clients/WHITE_MESH/actual-47658145618.json").read_text());q=r["observation"]
    need(r["run_id"]==47658145618 and r["job_id"]==146109298817 and r["head_sha"]=="c05ee809c2a425a6b36ba3140da5d7cfdd55cdda"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_SCALAR_VALUE_PROVENANCE" and q["all_scalar_names_exact_owner_setter"])
    rows=[x for x in q["provenance"]["anonymous_rows"] if x["group"]=="vertex_only"]
    need(tuple(x["ordinal"] for x in rows)==ORDINALS and all(x["dimension"]==1 for x in rows))
    r=json.loads(Path("clients/WHITE_MESH/actual-47659180167-attempt2.json").read_text());v=r["observation"]
    need(r["run_id"]==47659180167 and r["run_attempt"]==2 and r["job_id"]==146118705774
        and r["head_sha"]=="1c681e1822ea9fef50fca4988022a81173bf7203" and r["conclusion"]=="success"
        and v["status"]=="OBSERVED_VERTEX_SINGLETON_ANDROID" and v["conditional_vertex_contrasts_admitted"])
    p=v["perturbation"];need(p["baseline_rollback_exact"] and p["full_repeat_exact"]
        and [p["rows"][k]["finite_nonblack"] for k in ("baseline","fragment_only","add_v0","drop_v0")]==[0,4,192,4])
    r=json.loads(Path("clients/WHITE_MESH/actual-47660212716.json").read_text());q=r["observation"]
    need(r["run_id"]==47660212716 and r["job_id"]==146115800848 and r["head_sha"]=="fdc83273077428717bc69d185f51d8533e35ca60"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_VERTEX_FIELD_PROVIDERS")
    x=[x for x in q["vertex_provider_rows"] if x["ordinal"]==2];need(len(x)==1)
    need(x[0]["exact_field"]["finite_literal_stores"]==x[0]["exact_field"]["distinct_finite_literal_values"]==2)
    r=json.loads(Path("clients/WHITE_MESH/actual-47665850250.json").read_text());q=r["observation"]
    need(r["run_id"]==47665850250 and r["job_id"]==146133505208 and r["head_sha"]=="9444452728ccd34ae795dec6ba52f3108da376e1"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_VERTEX_LITERAL_REPLAY_ANDROID" and q["literal_candidate_contrasts_admitted"])
    p=q["perturbation"];need(p["constructor_repeat_exact"] and p["baseline_rollback_exact"]
        and [p["rows"][k]["finite_nonblack"] for k in ("baseline","fragment_only","constructor_candidate","other_literal_candidate")]==[0,4,192,4])
    r=json.loads(Path("clients/WHITE_MESH/actual-47668287853.json").read_text());q=r["observation"]
    need(r["run_id"]==47668287853 and r["job_id"]==146141223152 and r["head_sha"]=="273cb7231593a76b3baf5c413ae391f17929c0bb"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_SOURCE_CANDIDATE_JOINT_ANDROID"
        and q["source_candidate_joint_contrasts_admitted"] and q["source_only_explicit_candidate_nonblack"])
    p=q["perturbation"];need(p["baseline_rollback_exact"] and p["constructor_exact_repeat"]
        and [p["rows"][k]["finite_nonblack"] for k in ("baseline","constructor_only","saved_rgba_only","constructor_saved_rgba")]==[0,0,0,192])
    r=json.loads(Path("clients/WHITE_MESH/actual-47670294316.json").read_text());q=r["observation"]
    need(r["run_id"]==47670294316 and r["job_id"]==146147622326 and r["head_sha"]=="a026fbb5c62ccedc93cbddbc54d716d8b125c0bc"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_COLOR_PROVIDER_FORMULA"
        and q["ordinal"]==4 and q["formula"]["exact_provider_and_argument_expression"])
    return old

def provider_partition(rows):
    groups={}
    for x in rows:
        if x["group"]!="fragment_only":continue
        k=set(x["operand_kinds"])
        g=2 if k=={"direct_this_field"} else 4 if k=={"method_result"} else 8 if k=={"literal_f32"} and x["unique_finite_f32_literal"] else 16
        need(x["ordinal"] not in groups);groups[x["ordinal"]]=g
    need(Counter(groups.values())=={2:15,4:8,8:3,16:2})
    return groups

def candidate_bits(stores):
    finite=[s for s in stores if providers.finite_literal(s["literal"])]
    need(len(finite)==2 and len({s["literal"] for s in finite})==2)
    ctor=[s for s in finite if s["constructor"]];other=[s for s in finite if not s["constructor"]]
    need(len(ctor)==len(other)==1)
    return tuple(struct.unpack(">i",bytes.fromhex(s["literal"]))[0] for s in (ctor[0],other[0]))

def exact_literals(a,expected_name):
    # Recover only same-run authenticated managed literals. Never emit bits or identities.
    box={};old=providers.summarize
    def capture(pop,details,parsed,prev):
        q=old(pop,details,parsed,prev)
        name,=[n for n,x in pop.items() if x["ordinal"]==2 and x["group"]=="vertex_only"]
        need(name==expected_name)
        setters,fields=parsed;s,=setters[name]
        box["bits"]=candidate_bits(fields[s["field"]]["stores"])
        return q
    providers.summarize=capture
    try:q={};providers.verify(a,q)
    finally:providers.summarize=old
    previous=json.loads(Path("clients/WHITE_MESH/actual-47660212716.json").read_text())["observation"]
    need(q["status"]==previous["status"] and q["vertex_provider_rows"]==previous["vertex_provider_rows"] and len(box["bits"])==2)
    return box["bits"]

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
    vertex=tuple(i for i,x in enumerate(items) if x["kind"]=="scalar_vector" and x["group"]==1)
    need(vertex==ORDINALS)
    r=json.loads(Path("clients/WHITE_MESH/actual-47658145618.json").read_text())["observation"]["provenance"]["anonymous_rows"]
    groups=provider_partition(r)
    need(set(groups)=={i for i,x in enumerate(items) if x["kind"]=="scalar_vector" and x["group"]==2})
    for i,x in enumerate(items):
        x["group"]=1 if i==2 else groups.get(i,0)
    need(Counter(x["group"] for x in items)=={0:11,1:1,2:15,4:8,8:3,16:2})
    need(Counter(x["kind"] for x in items)=={"scalar_vector":33,"matrix":6,"uint":1}
         and len({x["property"] for x in items})==40)
    texture_names={x["property"] for x in base.prior.load(a.texture_private/"Wm01SkyboxTextures.json")["items"]}
    need(not texture_names.intersection(x["property"] for x in items))
    o["phase"]="recover_authenticated_vertex2_literals"
    ctor,other=exact_literals(a,items[2]["property"])
    numbers=base.prior.load(a.texture_private/"Wm01SkyboxNumbers.json")
    need(numbers["run_id"]==a.run_id and len(numbers["items"])==5)
    by={x["property"]:x for x in items}
    need(len({x["property"] for x in numbers["items"]})==5)
    for n in numbers["items"]:
        x=by[n["property"]]
        need((n["kind"]=="literal_f32" and x["group"]==8 and x["dimension"]==1 and len(n["bits"])==1)
            or (n["kind"]=="saved_rgba_candidate" and x["group"] in (2,4) and x["dimension"]==4 and len(n["bits"])==4))
    need(Counter(n["kind"] for n in numbers["items"])=={"literal_f32":3,"saved_rgba_candidate":2})
    need({n["property"] for n in numbers["items"] if n["kind"]=="saved_rgba_candidate"}=={items[3]["property"],items[4]["property"]}
        and items[3]["group"]==2 and items[4]["group"]==4)
    base.stage(a)
    raw=(json.dumps(dict(run_id=a.run_id,items=items,constructor_bits=ctor,other_literal_bits=other),sort_keys=True)+"\n").encode()
    dst=a.project/"Assets/Resources/Wm01SourcePerturbationInput.json";need(not dst.exists())
    dst.write_bytes(raw);dst.chmod(0o600)
    host=base.prior.load(a.packet);host.update(perturb_packet_sha256=base.prior.sha(raw),
        source_stage_member_candidates={"vertex":15,"fragment":30},perturb_source_names=40)
    a.packet.write_text(json.dumps(host,sort_keys=True)+"\n")
    t=a.transport.read_text()
    t=base.prior.engine.once(t,'"numeric_packet","clear"','"numeric_packet","source_perturbation","clear"')
    t=base.prior.engine.once(t,'r["numeric_packet_items"]==5','r["numeric_packet_items"]==5 and r["perturb_restore_exact"] is True and len(r["perturb_rows"])==13')
    t=base.prior.engine.once(t,'WM01_SKYBOX_NUMERIC_CANDIDATE_GUEST_RECEIPT=PASS','WM01_SOURCE_PERTURBATION_GUEST_RECEIPT=PASS')
    a.transport.write_text(t)
    import subprocess
    subprocess.run(["bash","-n",str(a.transport)],check=True)
    o.update(status="PREPARED_SAVED_COLOR_SINGLETON",phase="complete",source_stage_member_candidates=host["source_stage_member_candidates"],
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
    def contrast(a,b):
        return dict(finite_changed=sum(finite(x) and finite(y) and x!=y for x,y in zip(pixels(views[a]),pixels(views[b]),strict=True)),
                    exact_all_bytes=views[a]==views[b])
    comparisons=[dict(ordinal=n,alone_vs_baseline=contrast("baseline","saved_"+str(n)+"_only"),
        with_constructor_vs_constructor_only=contrast("constructor_only","constructor_saved_"+str(n)),
        with_constructor_vs_pair=contrast("constructor_saved_pair","constructor_saved_"+str(n))) for n in (3,4)]
    repeats={str(n):views["constructor_saved_"+str(n)]==views["constructor_saved_"+str(n)+"_repeat"] for n in (3,4,"pair")}
    return dict(rows=summaries,baseline_rollback_exact=views["baseline"]==views["baseline_rollback"],
        constructor_candidate_repeats=repeats,pixels_per_arm=6*N,saved_color_comparisons=comparisons)

def verify(a,o):
    history();base.verify(a,o);need(o["status"]=="OBSERVED_SKYBOX_NUMERIC_CANDIDATE_ANDROID")
    host=base.prior.load(a.packet);r=json.loads(read_tar(a.guest/"baseline.tar")["receipt.json"])
    need(host["run_id"]==a.run_id and host["perturb_source_names"]==40
        and host["source_stage_member_candidates"]=={"vertex":15,"fragment":30}
        and r["perturb_packet_sha256"]==host["perturb_packet_sha256"] and r["perturb_restore_exact"] is True)
    q=classify(r["perturb_rows"],host)
    o.update(status="OBSERVED_SAVED_COLOR_SINGLETON_ANDROID",phase="complete",measurement_complete=True,
        source_stage_member_candidates=host["source_stage_member_candidates"],source_uint_structural_candidate_admitted=True,
        perturbation=q,perturb_source_names=40,perturb_restore_exact=True,
        original_numeric_values_verified=False,source_program_uniform_delivery_verified=False,
        original_game_repair_verified=False,source_program_arithmetic_equivalence_verified=False)
    o["source_candidate_reference_reproduced"]=q["baseline_rollback_exact"] and [q["rows"][k]["finite_nonblack"] for k in ("baseline","constructor_only","saved_pair_only","constructor_saved_pair","constructor_synthetic_fragment")]==[0,0,0,192,192]
    o["saved_color_singleton_contrasts_admitted"]=o["source_candidate_reference_reproduced"] and all(q["constructor_candidate_repeats"].values()) and all(x["repeat_exact"] and x["dual_clear_independent"]==6*N for x in q["rows"].values())
    o["conditional_coverage_sufficient_saved_ordinals"]=[n for n in (3,4) if o["saved_color_singleton_contrasts_admitted"] and q["rows"]["constructor_saved_"+str(n)]["finite_nonblack"]==192]
    o["exact_original_il_literal_candidates_replayed"]=1
    o["saved_rgba_candidates_replayed"]=2
    o["original_runtime_field_value_verified"]=False

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("texture-private","layout","source","project","transport","packet","guest","out","manifest","exe"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAVED_COLOR_SINGLETON "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_SAVED_COLOR_SINGLETON","OBSERVED_SAVED_COLOR_SINGLETON_ANDROID") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        import base64
        return [dict(label=l,mask=m,global_readback_exact=True,
            samples=[base64.b64encode(struct.pack("<4f",float(m!=0),0,0,1)*N).decode()]*24)
            for l,m in zip(LABELS,MASKS)]
    def test_contrast(self):
        q=classify(self.fixture(),{})
        self.assertEqual(q["rows"]["constructor_saved_pair"]["new_finite_nonblack"],384)
        self.assertTrue(q["baseline_rollback_exact"] and all(q["constructor_candidate_repeats"].values()))
    def test_rollback_rejection(self):
        rows=self.fixture();rows[9]["samples"]=rows[2]["samples"]
        self.assertFalse(classify(rows,{})["baseline_rollback_exact"])
    def test_candidate_bits(self):
        self.assertEqual(candidate_bits([dict(literal="3f800000",constructor=True),dict(literal="bf800000",constructor=False)]),(1065353216,-1082130432))
    def test_dual_clear_rejection(self):
        rows=self.fixture();rows[2]["samples"][2]=rows[0]["samples"][2]
        self.assertEqual(classify(rows,{})["rows"]["saved_3_only"]["dual_clear_independent"],320)

if __name__=="__main__":raise SystemExit(main())

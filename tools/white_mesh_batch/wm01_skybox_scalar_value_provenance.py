"""Link the proven scalar/vector perturbation population to exact original
managed setter operands. Only anonymous diagnostic ordinals and fixed
classifications are public in the receipt; no names, field values or IL.
Static setter provenance is not runtime value reconstruction.
"""
import argparse,contextlib,json,tempfile,unittest,math,struct
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_source_perturbation_runtime as recent
from tools.white_mesh_batch import wm01_skybox_matrix_access as audit
from tools.white_mesh_batch import wm01_skybox_stage_tagged_uniforms as tagged
from tools.white_mesh_batch import wm01_skybox_uniform_probe_runtime as probe
from tools.white_mesh_batch import wm01_skybox_numeric_operands as operands
from tools.white_mesh_batch import wm01_skybox_numeric_setters as numeric
from scripts.t3_spirv_interface_name_drift import read_reflection

need=tagged.need;ROOT=tagged.ROOT
GROUPS=("vertex_only","fragment_only","shared")
VALUE_TYPES={"System.Single":"float","System.Int32":"int","System.UInt32":"uint",
    "UnityEngine.Color":"color","UnityEngine.Vector4":"vec4","UnityEngine.Vector3":"vec3",
    "UnityEngine.Vector2":"vec2","UnityEngine.Matrix4x4":"matrix"}

def history():
    prior=recent.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47655355676.json").read_text());q=r["observation"]
    need(r["run_id"]==47655355676 and r["job_id"]==146100422541
        and r["head_sha"]=="b9c95ed8afca51311c1c669989f3c8412bfa2a1b" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SOURCE_PERTURBATION_ANDROID" and q["synthetic_combined_nonblack_contrast_verified"])
    need(q["perturbation"]["rows"]["scalar_vector"]["finite_nonblack"]==192 and q["perturb_source_names"]==40)
    return prior

def population():
    packet=tagged.binding.native.load(ROOT/"input.json");saved={x["name"] for x in packet["colors"]+packet["floats"]}
    refs={s:read_reflection(ROOT/"compiler-baseline"/(suffix+".spv")) for s,suffix in zip(tagged.SIDES,("vert","frag"))}
    cal,mapping=tagged.stage.calibrate(tagged.combined.tables_for("binding_control"));need(cal["stage_anchor_calibrated"])
    p,_=probe.inventory(refs,saved,tagged.combined.tables_for("raw_default")["vertex"],mapping)
    v=set(p["vertex"])-{0};f=set(p["fragment"])-{0};need((len(v-f),len(f-v),len(v&f))==(4,28,1))
    scalar={x["property"]:(x["dimension"],"shared" if i in v&f else "vertex_only" if i in v else "fragment_only")
        for i,x in enumerate(p["items"]) if i}
    other=[]
    for s,t in (("vertex","mat4"),("fragment","uint")):
        other.extend(n for n,(_,_,m,cls) in tagged.prior.original_inventory(refs[s],saved).items()
            if m["type"]==t and not m.get("array") and cls!="known_engine_symbol")
    all_names=sorted(set(scalar)|set(other));need(len(scalar)==33 and len(other)==7 and len(all_names)==40)
    return {n:dict(ordinal=i,dimension=scalar[n][0],group=scalar[n][1],saved=n in saved)
        for i,n in enumerate(all_names) if n in scalar}

def literal_finite(d):
    if d["kind"]!="literal_f32" or d["value_type"]!="System.Single":return False
    return math.isfinite(struct.unpack(">f",bytes.fromhex(d["literal"]))[0])

def classify(pop,details,images):
    byname=defaultdict(list)
    for d in details:
        if d["prop"] in pop:byname[d["prop"]].append(d)
    texture=[d for d in details if d["prop"] in images and d["setter_kind"]=="global_texture"]
    need(len(texture)==5 and len({d["caller"] for d in texture})==1);owner=texture[0]["caller"]
    rows=[];groups=defaultdict(Counter);fields=defaultdict(set);methods=defaultdict(set);writers=defaultdict(set)
    for n,x in sorted(pop.items(),key=lambda a:a[1]["ordinal"]):
        ds=byname[n];need(ds and all(d["setter_kind"]=="global_numeric_or_other" and d["caller"]==owner for d in ds))
        c=groups[x["group"]];c["source_names"]+=1;c["setter_sites"]+=len(ds)
        q=Counter(d["kind"] for d in ds)
        c["multiple_setter_names"]+=len(ds)>1;c["saved_material_names"]+=x["saved"]
        types=Counter(VALUE_TYPES.get(d["value_type"],"other") for d in ds)
        # Exact single literal setter site is still not a lifecycle/runtime claim.
        exact_literal=len(ds)==1 and literal_finite(ds[0])
        c["unique_finite_f32_literal_names"]+=exact_literal
        direct=[d for d in ds if d["kind"]=="direct_this_field"]
        method=[d for d in ds if d["kind"]=="method_result"]
        c["direct_field_names"]+=bool(direct);c["method_result_names"]+=bool(method)
        c["unresolved_or_other_operand_names"]+=any(d["kind"] not in ("literal_f32","literal_i32","direct_this_field","method_result") for d in ds)
        direct_keys=set();method_keys=set()
        for d in direct:
            key=(d["operand_name"],d["operand_type"]);need(d["writes"] is not None)
            fields[key].add(x["group"]);direct_keys.add(key)
            writers[key].add(d["writes"])
        for d in method:
            key=(d["operand_name"],d["operand_type"]);methods[key].add(x["group"]);method_keys.add(key)
        c["direct_field_with_observed_writes_names"]+=any(d["writes"]>0 for d in direct)
        c["direct_field_without_observed_writes_names"]+=bool(direct) and all(d["writes"]==0 for d in direct)
        c["saved_rgba_candidate_names"]+=x["saved"] and len(ds)==1 and ds[0]["value_type"] in ("UnityEngine.Color","UnityEngine.Vector4")
        c["unique_direct_field_names"]+=len(ds)==1 and len(direct_keys)==1
        c["unique_method_result_names"]+=len(ds)==1 and len(method_keys)==1
        for k,v in q.items():c["sites_"+k]+=v
        rows.append(dict(**x,setter_sites=len(ds),operand_kinds=dict(q),setter_value_types=dict(types),
             unique_finite_f32_literal=exact_literal,distinct_direct_fields=len(direct_keys),
             distinct_method_results=len(method_keys),direct_field_with_observed_writes=any(d["writes"]>0 for d in direct)))
    need(len(rows)==len(pop))
    return dict(groups={g:dict(groups[g]) for g in GROUPS if g in groups},anonymous_rows=rows,
        distinct_direct_fields=len(fields),distinct_method_results=len(methods),
        direct_fields_shared_across_partitions=sum(len(v)>1 for v in fields.values()),
        method_results_shared_across_partitions=sum(len(v)>1 for v in methods.values()),
        direct_field_write_count_disagreements=sum(len(v)>1 for v in writers.values()))

def verify(a,o):
    old=history();q={};audit.audit(a,q)
    need(q["source_tables"]==old["source_tables"] and q["authored_matrix_controls"]==old["authored_matrix_controls"])
    pop=population();details=[];groups={};images=set()
    old_parse=numeric.parse;old_summarize=numeric.summarize
    def parse(raw,targets):
        numeric.parse=old_parse
        try:events,ds=operands.parse_details(raw,targets)
        finally:numeric.parse=parse
        details.extend(ds);return events
    def summarize(g,events,im):
        groups.update(g);images.update(im);return old_summarize(g,events,im)
    numeric.parse=parse;numeric.summarize=summarize
    o["phase"]="exact_original_managed_provider_census"
    try:proof={};numeric.run(a,proof)
    finally:numeric.parse=old_parse;numeric.summarize=old_summarize
    previous=operands.history()
    need(proof["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_SETTERS" and proof["numeric_groups"]==previous["numeric_groups"])
    need(proof["managed_files_authenticated"]==152 and proof["managed_methods_scanned"]==185632)
    p=classify(pop,details,images)
    need({k:v["source_names"] for k,v in p["groups"].items()}=={"vertex_only":4,"fragment_only":28,"shared":1})
    o.update(status="OBSERVED_SCALAR_VALUE_PROVENANCE",phase="complete",measurement_complete=True,
        provenance=p,scalar_vector_source_names=33,managed_files_authenticated=152,
        managed_methods_scanned=185632,all_scalar_names_exact_owner_setter=True,
        actual_numeric_values_verified=False,original_managed_execution_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCALAR_VALUE_PROVENANCE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SCALAR_VALUE_PROVENANCE" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        pop={"privateA":dict(ordinal=0,dimension=1,group="vertex_only",saved=False),
             "privateB":dict(ordinal=5,dimension=4,group="fragment_only",saved=True)}
        def row(n,k,kind,vt,operand=None,writes=None,literal=None):
            return dict(prop=n,setter_kind=k,caller="privateOwner",kind=kind,value_type=vt,
                operand_name=operand,operand_type=vt,writes=writes,literal=literal)
        im={str(i) for i in range(5)}
        ds=[row(n,"global_texture","other","other") for n in im]+[
            row("privateA","global_numeric_or_other","literal_f32","System.Single",literal="3f800000"),
            row("privateB","global_numeric_or_other","direct_this_field","UnityEngine.Color","privateField",2)]
        return pop,ds,im
    def test_partition(self):
        p,d,i=self.fixture();q=classify(p,d,i)
        self.assertEqual(q["groups"]["vertex_only"]["unique_finite_f32_literal_names"],1)
        self.assertEqual(q["groups"]["fragment_only"]["saved_rgba_candidate_names"],1)
        self.assertEqual(q["groups"]["fragment_only"]["direct_field_with_observed_writes_names"],1)
        self.assertNotIn("private",json.dumps(q))
    def test_competing_setters(self):
        p,d,i=self.fixture();d.append(dict(d[5]))
        self.assertEqual(classify(p,d,i)["groups"]["vertex_only"]["unique_finite_f32_literal_names"],0)
    def test_nonfinite(self):
        self.assertFalse(literal_finite(dict(kind="literal_f32",value_type="System.Single",literal="7f800000")))

if __name__=="__main__":raise SystemExit(main())

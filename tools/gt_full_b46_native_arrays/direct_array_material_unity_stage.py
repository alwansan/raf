"""Prepare private original array ShaderLab wrappers for Unity compiler checks.
No original payload committed/published. Diagnostic selectors only. Regenerate
authenticated original prerequisites and exact pinned combined sources; retain
all source route/ordinal/orphan identities in ephemeral manifest. The actual
Unity check is separate and must not be inferred from this staging receipt.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_original_921_keyword_routes import keyword_routes,shaderlab_layout
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import direct_array_varying_ab as ab
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import direct_array_orphan_candidate as orphan
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
from tools.gt_full_b46_native_arrays import original_array_material_plan as material
need=gate.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PASS="STAGED_PRIVATE_ORIGINAL_ARRAY_MATERIAL_DIAGNOSTIC"
MARKER=re.compile(r"\bgt_array_diag_marker_p\d+_v\d+\b")
def sha(b):return hashlib.sha256(b).hexdigest()
def marked(text,pass_index,route_index):
    need(type(pass_index) is int and 0<=pass_index<20 and type(route_index) is int and 0<=route_index<1024,"diagnostic_marker_scope")
    need(not MARKER.search(text),"diagnostic_marker_collision")
    name=f"gt_array_diag_marker_p{pass_index}_v{route_index}"
    # An unused authored function makes preprocessing route identity explicit;
    # it does not change either entrypoint or any original expression.
    return f"float {name}() {{ return 0.0; }}\n"+text
def prepare(c,dirs,codes):
    parsed,table,rows,pairs,consumers,npass,nsub=c
    need(nsub==1 and all(p["m_Type"]==0 for s in parsed["m_SubShaders"] for p in s["m_Passes"]),"source_pass_scope")
    pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
    packet,_=keyword_routes(parsed,pairlist,orphans,passes);routes=candidate.exact_route_pairs(parsed,rows,pairs,packet)
    need(list(routes)==[(0,i) for i in range(npass)] and sum(map(len,routes.values()))==len(pairs),"source_route_scope")
    layout,_=shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),
        allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    cache={};pass_codes=[];counts=Counter();expected=[];projected_starts=[]
    used={k for pair in pairs for k in pair};os=[k for k in rows if k not in used]
    need(len(os)==len(orphans) and all(o[2]==1 for o in os),"orphan_scope")
    meta=lambda k:json.loads(rows[k][0])
    for scope,group in routes.items():
        out=[];expected_pass=[]
        projected=[]
        for o in os:
            if o[:2]!=scope:continue
            status,v,f,bit=orphan.project(o,group,meta,parsed["m_KeywordNames"])
            need(status=="vertexlight_projection_candidate" and bit=="VERTEXLIGHT_ON" and orphan.verify_varyings(codes[rows[o][2]],codes[rows[f][2]])>=0,"projected_source_identity")
            projected.append((o,f))
        projected_starts.append(len(group))
        for j,(v,f) in enumerate(list(group)+projected):
            _,text,original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
            spans,_=pin.combined_pin_spans(text,original)
            need(len(spans)==sum(map(len,original)),"source_pin_population")
            counts["original_source_pins"]+=len(spans)
            source=marked(text,scope[1],j)
            # Compile the exact selected diagnostic branch with the already
            # proven original source pins; no second permutation test.
            with tempfile.TemporaryDirectory(prefix="gt-source-interface-") as tmp:
                folder=Path(tmp)
                _,vs,_=pin.compile_one(source,1,folder,"expected-vs")
                _,fs,_=pin.compile_one(source,0,folder,"expected-fs")
            need(set(vs)==original[0] and set(fs)==original[1]
                 and all(vs.get(k)==t for k,t in fs.items()),"expected_original_interface")
            expected_pass.append({"vertex_outputs":vs,"fragment_inputs":fs})
            counts["cpu_expected_interface_locations"]+=len(vs)+len(fs)
            out.append(source);counts["projected_routes" if j>=len(group) else "source_pair_routes"]+=1
            if j>=len(group):counts["projected_source_pins"]+=len(spans)
        pass_codes.append(out);expected.append(expected_pass)
    wrapper=candidate.wrap(layout,pass_codes)
    need(counts["projected_routes"]==len(orphans) and counts["source_pair_routes"]==len(pairs),"projected_population")
    need(len(MARKER.findall(wrapper))==len(pairs)+len(orphans) and len(set(MARKER.findall(wrapper)))==len(pairs)+len(orphans),"wrapper_marker_population")
    need(wrapper.count("#error Unmapped_original_keyword_set")==npass,"wrapper_fallback_guard")
    manifest={"schema":1,"original_shader_ParsedForm_full_private":parsed,"original_passes":passes,
              "paired":pairlist,"unpaired":orphans,"keyword_routes":packet}
    return wrapper,[len(x) for x in pass_codes],manifest,counts,len(orphans),consumers,expected,projected_starts

def stage(a,out):
    p=json.loads((BASE/"direct-array-combined-pin-actual-47374904650.json").read_text());q=p["observed"]
    u=json.loads((BASE/"sparse-varying-unity-actual-47376791649.json").read_text());r=u["observed"]
    need(p["actual_run"]==47374904650 and p["conclusion"]=="success" and q["all_binary_pairs_verified"] is True
         and q["binary_witness_counts"]["source_location_operands_verified"]==3820
         and u["actual_run"]==47376791649 and u["conclusion"]=="success"
         and r["explicit_location_effect_witness"] is True and r["semantic_only_sparse_passed"] is False,"prior_evidence")
    api=json.loads((BASE/"unity-variant-api-actual-47380685020.json").read_text())
    need(api["actual_run"]==47380685020 and api["conclusion"]=="success"
         and len(api["observed"]["rows"])==16,"api_calibration")
    for row in api["observed"]["rows"]:
        if row["target"]==0 and row["external"]==0 and row["stage"]==0:
            need(row["markerExact"] is True and row["format"]=="bare_snippet_table"
                 and row["validated_vertex_modules"]==row["validated_fragment_modules"]==1
                 and row["decode_or_validation_failures"]==0,"api_combined_contract")
    pr=json.loads((BASE/"direct-array-orphan-candidate-actual-47386165353.json").read_text());z=pr["observed"]
    need(pr["actual_run"]==47386165353 and pr["conclusion"]=="success" and z["all_projected_candidates_verified"] is True and z["original_missing_fragment_program_recovered"] is False and z["projected_candidate_counts"]["source_location_operands_verified"]==804,"prior_projected_witness")
    ar=json.loads((BASE/"sampler-aniso-actual-47402205870.json").read_text());z=ar["observed"]
    need(ar["actual_run"]==47402205870 and ar["conclusion"]=="success" and z["point_resource_draw"]["all_binding_arms_passed"] is True and z["arms"][1]["ideal_bilinear_passed"] is True and z["inherited_restored"] is True,"authored_gpu_calibration")
    uv=json.loads((BASE/"original-array-projected-unity-actual-47389758610.json").read_text())
    need(uv["actual_run"]==47389758610 and uv["conclusion"]=="success" and uv["observed"]["all_diagnostic_unity_interfaces_exact"] is True,"prior_original_unity_compilation")
    project=a.project.resolve();private=a.private.resolve()
    need(project.is_dir() and (project/"Assets").is_dir() and private.is_dir()
         and project!=private and project not in private.parents and private not in project.parents
         and not (private/"compile-plan.json").exists(),"private_destination")
    assets=project/"Assets"/"GTPrivateArray";need(not assets.exists(),"private_shader_destination");assets.mkdir(mode=0o700)
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    with tempfile.TemporaryDirectory(prefix="gt-array-unity-stage-private-",dir=a.out.parent) as tmp:
        root=Path(tmp);source=root/"source";out["phase"]="source_acquisition"
        acq=zip2.stage(a.zip2,source,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="source_cohort";cohort,codes=abi.load_cohort(source,known)
        out["phase"]="program_prerequisites";dirs=abi.regenerate(codes,root/"programs")
        out["phase"]="private_wrapper_generation";counts=Counter();plan=[];orphans=0;weighted=0
        for i,(_,c) in enumerate(sorted(cohort.items())):
            text,routes,manifest,cnt,norphan,consumers,expected,projected_starts=prepare(c,dirs,codes)
            raw=text.encode("utf8");name=f"GTPrivateArray/{i:02d}.shader";path=project/"Assets"/name
            path.write_bytes(raw)
            (root/f"manifest-{i:02d}.json").write_text(json.dumps(manifest),encoding="utf8")
            plan.append({"asset":"Assets/"+name,"sha256":sha(raw),"routes":routes,"consumers":consumers,"expected_interfaces":expected,"projected_starts":projected_starts})
            counts.update(cnt);orphans+=norphan;weighted+=consumers
        need(len(plan)==5 and sum(len(x["routes"]) for x in plan)==20 and counts["source_pair_routes"]==401
             and counts["projected_routes"]==72 and counts["projected_source_pins"]==804
             and counts["original_source_pins"]==counts["cpu_expected_interface_locations"]==4624 and orphans==72 and weighted==28,"complete_source_scope")
        out["phase"]="material_plan";probe_count=material.material_plan(source,known,cohort,project,private,plan)
        out["phase"]="source_rehash";need(direct.verify_staged(source,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    (private/"compile-plan.json").write_text(json.dumps({"schema":1,"shaders":plan}),encoding="utf8")
    out.update(status=PASS,phase="complete",private_source_cleanup=True,private_wrapper_count=5,private_pass_count=20,
               private_route_count=473,private_paired_route_count=401,private_projected_route_count=72,private_projected_source_pins=804,private_original_source_pins=4624,cpu_expected_interface_locations=4624,unpaired_vertex_records_preserved_during_generation=72,
               weighted_array_slot_count=28,source_material_count=24,source_array_count=9,source_edge_count=28,private_probe_count=probe_count)
class Controls(unittest.TestCase):
    def test_marker(self):
        text=marked("float x;",2,3)
        self.assertEqual(MARKER.findall(text),["gt_array_diag_marker_p2_v3"])
        self.assertTrue(text.endswith("\nfloat x;"))
    def test_collision(self):
        with self.assertRaisesRegex(ValueError,"diagnostic_marker_collision"):marked("float gt_array_diag_marker_p0_v0;",0,1)
    def test_bad_index(self):
        with self.assertRaisesRegex(ValueError,"diagnostic_marker_scope"):marked("float x;",0,1024)
    def test_wrapper_markers(self):
        layout='Shader "Authored" { SubShader { Pass {\n'+candidate.ANCHOR+'\n} } }'
        text=candidate.wrap(layout,[[marked("float x;",0,0),marked("float y;",0,1)]])
        self.assertEqual(set(MARKER.findall(text)),{"gt_array_diag_marker_p0_v0","gt_array_diag_marker_p0_v1"})
        self.assertIn("#error Unmapped_original_keyword_set",text)
def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--project",type=Path,required=True);p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_PRIVATE_ORIGINAL_ARRAY_MATERIAL_DIAGNOSTIC",phase="start",original_missing_fragment_program_recovered=False,original_stage_sharing_verified=False,production=False,unity=False,device=False,XAPK=False,original_payload_exported=False,original_runtime_keyword_selection_verified=False,same_export_rejoin=False)
    try:
        with (a.out.parent/"gt-array-unity-stage-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):stage(a,out)
    except Exception:out["rejection"]="private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_ARRAY_UNITY_BINARY_STAGE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())

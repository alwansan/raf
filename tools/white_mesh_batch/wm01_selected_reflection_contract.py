"""Exact source parameter audit of the observed lane0/key20 reflection contract.
No retranslation, Unity or stream acquisition. Projected key order follows
the admitted integrated catalog, not source permutation ordinal. Distinguish
declared bindings from actual texture instructions and runtime values.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain
from scripts.a12_shader_parameter_decode import parse_parameter_blob
need=cover.need
# Fixed public Unity built-in names only; no original arbitrary names reported.
CUBES=("unity_SpecCube0","unity_SpecCube1")
NUMERIC=("unity_SpecCube0_HDR","unity_SpecCube1_HDR","unity_SpecCube0_BoxMax","unity_SpecCube0_BoxMin","unity_SpecCube0_ProbePosition","unity_SpecCube1_BoxMax","unity_SpecCube1_BoxMin","unity_SpecCube1_ProbePosition","unity_IndirectSpecColor","unity_SHAr","unity_SHAg","unity_SHAb","unity_SHBr","unity_SHBg","unity_SHBb","unity_SHC")
SAMPLERS=("samplerunity_SpecCube0","samplerunity_SpecCube1","sampler_unity_SpecCube0","sampler_unity_SpecCube1")
def history():
    cover.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47601840757.json").read_text())
    need(r["run_id"]==47601840757 and r["job_id"]==145931597486 and r["head_sha"]=="a6968beec83b5247fff17fd492e44dfbdd76b1f0" and r["conclusion"]=="success")
    cases=r["observation"]["cases"];need([x["case_index"] for x in cases]==[0,3])
    for x in cases:
        need(x["status"]=="OBSERVED_SECOND_COHORT_SOURCE_AMBIENT_ONLY_CONTRAST" and x["route"]["same_modules_across_contexts"] is True and x["route"]["catalog_pairs"]==524)
        need(len(x["route"]["markers"])==6 and all(m["catalog_key_unique"] and m["catalog_pair_exact"] and m["lane_ordinal"]==0 and m["key_ordinal"]==20 for m in x["route"]["markers"]))
def projected(parsed,lane):
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    v,f,p,ov,of=lane
    rows=[(frozenset(domain.route.keyword_key(k,len(names))),k) for k in p]
    keys=[x[0] for x in rows];need(len(keys)==len(set(keys))==80)
    groups,fixed,superset=cover.plan(keys,flags)
    mapping={tuple(sorted(names[i] for i in k-fixed)):original for k,original in rows}
    need(len(mapping)==80)
    return [(k,v[mapping[k]],f[mapping[k]]) for k in sorted(mapping)]
def classify(layout):
    resources=layout["resources"]
    numeric=[x for g in layout["groups"] for x in g["members"]]+[x for g in layout["groups"] for s in g["structs"] for x in s["members"]]
    def resource(n):
        a=[r for r in resources if r["name"]==n]
        return dict(count=len(a),kind_counts=dict(Counter(str(r["kind"]) for r in a)),
            texture_flag_counts=dict(Counter(str(r["texture_flags"]) for r in a if r["kind"]==0)),
            texture_kind_exact=len(a)==1 and a[0]["kind"]==0)
    def member(n):
        a=[r for r in numeric if r["name"]==n]
        return dict(count=len(a),shape_counts=dict(Counter(str(r["rows"])+"x"+str(r["columns"]) for r in a)),
            single_float4_shape=len(a)==1 and sorted((a[0]["rows"],a[0]["columns"]))==[1,4] and not a[0]["matrix"])
    return dict(cube_resources={n:resource(n) for n in CUBES},known_sampler_records={n:resource(n)["count"] for n in SAMPLERS},
        known_numeric_members={n:member(n) for n in NUMERIC},total_resource_records=len(resources),
        total_numeric_records=len(numeric))
def pair_observe(table,v,f,cache):
    out={}
    for stage,x in (("vertex",v),("fragment",f)):
        idx=x["parameter_index"];need(type(idx) is int and 0<=idx<len(table))
        if idx not in cache:
            d={};q=parse_parameter_blob(table[idx][1],private_layout=d)
            need(q["complete_original_parameter_schema"] is True and q["bytes_consumed"]==len(table[idx][1]))
            cache[idx]=classify(d)
        out[stage]=cache[idx]
    return out
def hook(parsed,table,distinct,routes,root,measurements,out):
    need(len(routes)==7 and measurements[0]["light_mode"]=="ForwardBase" and len(parsed["m_KeywordNames"])==37)
    rows=projected(parsed,routes[0]);cache={}
    all_rows=[pair_observe(table,v,f,cache) for _,v,f in rows]
    selected=all_rows[20]
    census={}
    for stage in ("vertex","fragment"):
        census[stage]=dict(cube_presence={n:sum(x[stage]["cube_resources"][n]["texture_kind_exact"] for x in all_rows) for n in CUBES},
            hdr_member_presence={n:sum(x[stage]["known_numeric_members"][n]["count"]>0 for x in all_rows) for n in NUMERIC[:2]})
    out.update(selected_lane=0,selected_projected_key_ordinal=20,lane_pairs=len(rows),selected_binding_metadata=selected,
        lane_binding_census=census,unique_parameter_blobs_parsed=len(cache),projected_key_private=True,
        actual_shader_instructions_verified=False,actual_engine_resource_binding_verified=False,
        original_runtime_hdr_values_verified=False)
def run(a,o):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
    cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    p={};cover.prior.direct.run(cfg,p,multi_geometry_hook=lambda *args:cover.prior.observe(*args,program_hook=lambda *x:hook(*x[:-1],o)))
    need(p["source_owners_rehashed"] is True and o["lane_pairs"]==80)
    o.update(status="OBSERVED_SELECTED_SOURCE_REFLECTION_PARAMETER_CONTRACT",phase="complete",source_owners_rehashed=True)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SELECTED_REFLECTION_CONTRACT "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_resource_shape(self):
        d=dict(resources=[dict(name=CUBES[0],kind=0,texture_flags=6),dict(name="private_name",kind=0,texture_flags=4)],
            groups=[dict(members=[dict(name=NUMERIC[0],rows=1,columns=4,matrix=False)],structs=[])])
        q=classify(d);self.assertTrue(q["cube_resources"][CUBES[0]]["texture_kind_exact"])
        self.assertFalse(q["cube_resources"][CUBES[1]]["texture_kind_exact"])
        self.assertTrue(q["known_numeric_members"][NUMERIC[0]]["single_float4_shape"])
        self.assertNotIn("private_name",json.dumps(q))
    def test_duplicate_not_admitted(self):
        x=dict(name=CUBES[0],kind=0,texture_flags=6)
        q=classify(dict(resources=[x,x],groups=[]));self.assertFalse(q["cube_resources"][CUBES[0]]["texture_kind_exact"])
if __name__=="__main__":raise SystemExit(main())

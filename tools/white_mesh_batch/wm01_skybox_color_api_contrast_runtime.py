"""Actual Android Vulkan Color/Vector global API contrast on authenticated saved candidates.

Private numeric readbacks and source pixels are consumed only in the guarded job.
Only aggregate differences are emitted. No original runtime value or scene claim.
"""
import argparse,base64,contextlib,hashlib,json,math,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_color_singleton_runtime as prior
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar

need=prior.need
N=prior.N
LABELS=("baseline","constructor_only","raw_3","color_3","raw_4","color_4","raw_pair","color_pair","color_3_repeat","color_4_repeat","raw_pair_repeat","color_pair_repeat","baseline_rollback")
MASKS=(0,33,97,97,161,161,225,225,97,161,225,225,0)
COLOR_MASKS=(0,0,0,64,0,128,0,192,64,128,0,192,0)

def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47671329366.json").read_text());q=r["observation"]
    need(r["run_id"]==47671329366 and r["job_id"]==146150906721
        and r["head_sha"]=="be593c09c5b649d2b61eb0ac5b5a43c749a126bb" and r["conclusion"]=="success"
        and q["saved_color_singleton_contrasts_admitted"] and q["conditional_coverage_sufficient_saved_ordinals"]==[3,4])
    r=json.loads(Path("clients/WHITE_MESH/actual-47673485336.json").read_text());q=r["observation"]
    need(r["run_id"]==47673485336 and r["job_id"]==146157810730
        and r["head_sha"]=="da8ab55b502478c9944ea0c6802fd674d76e2e1a" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_FIELD_WRITERS" and q["writer_provenance"]["exact_writer_expressions"]==7
        and q["writer_provenance"]["total_direct_writer_sites"]==9 and q["original_runtime_numeric_value_verified"] is False)

def sha(b):return hashlib.sha256(b).hexdigest()

def stage(a,o):
    history();prior.stage(a,o)
    p=json.loads((a.project/"Assets/Resources/Wm01SourcePerturbationInput.json").read_text())
    nums=json.loads((a.project/"Assets/Resources/Wm01SkyboxNumbers.json").read_text())
    need(p["run_id"]==nums["run_id"]==a.run_id and len(p["items"])==40 and len(nums["items"])==5)
    hashes=[]
    for i in (3,4):
        n,=[n for n in nums["items"] if n["property"]==p["items"][i]["property"]]
        need(n["kind"]=="saved_rgba_candidate" and len(n["bits"])==4)
        hashes.append(sha(struct.pack("<4i",*n["bits"])))
    host=json.loads(a.packet.read_text());host["private_saved_vector_hashes"]=hashes
    a.packet.write_text(json.dumps(host,sort_keys=True)+"\n")
    o.update(status="PREPARED_COLOR_API_CONTRAST",phase="complete",saved_candidate_input_hashes_joined=2)

def vector(s):
    need(type(s) is str and len(s)==24)
    b=base64.b64decode(s,validate=True)
    need(len(b)==16 and all(math.isfinite(v) for v in struct.unpack("<4f",b)))
    return b

def lane_equal(a,b):return sum(a[i:i+4]==b[i:i+4] for i in range(0,16,4))

def classify(rows,hashes):
    need(len(hashes)==2 and len(rows)==13)
    need([x["label"] for x in rows]==list(LABELS) and [x["mask"] for x in rows]==list(MASKS)
        and [x["color_mask"] for x in rows]==list(COLOR_MASKS))
    views={};readbacks={};summaries={}
    finite=lambda p:all(math.isfinite(x) for x in p)
    def pixels(v):return [p for j in range(0,24,4) for p in prior.base.prior.rgb(v[j],N)]
    for row in rows:
        label=row["label"];need(row["global_readback_exact"] is True and len(row["samples"])==24)
        v=[prior.base.prior.decode(x,N) for x in row["samples"]];views[label]=v
        pair=[]
        for kind in ("vector","color"):
            a=[vector(s) for s in row[kind+"_before"]];b=[vector(s) for s in row[kind+"_after"]]
            need(len(a)==len(b)==2 and a==b);pair.append(a)
        readbacks[label]=pair
        for j,bit in enumerate((64,128)):
            if not row["mask"]&bit:need(pair[0][j]==readbacks["baseline"][0][j] and pair[1][j]==readbacks["baseline"][1][j])
            elif not row["color_mask"]&bit:need(sha(pair[0][j])==hashes[j])
        q=pixels(v)
        independent=sum(finite(x) and x==y for j in range(0,24,4)
            for x,y in zip(prior.base.prior.rgb(v[j],N),prior.base.prior.rgb(v[j+2],N),strict=True))
        summaries[label]=dict(finite=sum(map(finite,q)),finite_nonblack=sum(finite(x) and x!=(0.,0.,0.) for x in q),
            dual_clear_independent=independent,repeat_exact=all(v[j]==v[j+1] for j in range(0,24,2)))
    need(all(x["finite"]==x["dual_clear_independent"]==6*N and x["repeat_exact"] for x in summaries.values()))
    need([summaries[k]["finite_nonblack"] for k in ("baseline","constructor_only","raw_3","raw_4","raw_pair")]==[0,0,192,192,192])
    repeats={k:views[k]==views[k+"_repeat"] and readbacks[k]==readbacks[k+"_repeat"]
        for k in ("color_3","color_4","raw_pair","color_pair")}
    rollback=views["baseline"]==views["baseline_rollback"] and readbacks["baseline"]==readbacks["baseline_rollback"]
    need(rollback and all(repeats.values()))
    comparisons=[]
    for name,ordinals in (("3",[3]),("4",[4]),("pair",[3,4])):
        a,b="raw_"+name,"color_"+name
        comparisons.append(dict(case=name,
            vector_getter_equal_lanes=[lane_equal(readbacks[a][0][i-3],readbacks[b][0][i-3]) for i in ordinals],
            color_getter_equal_lanes=[lane_equal(readbacks[a][1][i-3],readbacks[b][1][i-3]) for i in ordinals],
            color_api_vector_getter_matches_input=[sha(readbacks[b][0][i-3])==hashes[i-3] for i in ordinals],
            finite_rgb_changed=sum(x!=y for x,y in zip(pixels(views[a]),pixels(views[b]),strict=True)),
            raster_all_bytes_equal=views[a]==views[b]))
    return dict(rows=summaries,pixels_per_arm=6*N,comparisons=comparisons,baseline_rollback_exact=rollback,cross_arm_repeats=repeats)

def verify(a,o):
    history();prior.base.verify(a,o);need(o["status"]=="OBSERVED_SKYBOX_NUMERIC_CANDIDATE_ANDROID")
    host=json.loads(a.packet.read_text());r=json.loads(read_tar(a.guest/"baseline.tar")["receipt.json"])
    need(host["run_id"]==a.run_id and host["perturb_source_names"]==40
        and host["source_stage_member_candidates"]=={"vertex":15,"fragment":30}
        and r["perturb_packet_sha256"]==host["perturb_packet_sha256"] and r["perturb_restore_exact"] is True)
    q=classify(r["perturb_rows"],host["private_saved_vector_hashes"])
    o.update(status="OBSERVED_COLOR_API_CONTRAST_ANDROID",phase="complete",measurement_complete=True,
        color_api_contrasts_admitted=True,perturbation=q,original_numeric_values_verified=False,
        original_runtime_field_value_verified=False,original_game_repair_verified=False,
        source_program_uniform_delivery_verified=False,source_program_arithmetic_equivalence_verified=False,
        saved_candidate_api_contrast_only=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("texture-private","layout","source","project","transport","packet","guest","out","manifest","exe"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_API_CONTRAST "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_COLOR_API_CONTRAST","OBSERVED_COLOR_API_CONTRAST_ANDROID") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        enc=lambda b:base64.b64encode(b).decode()
        z=struct.pack("<4f",0,0,0,0);a=struct.pack("<4f",.25,.5,.75,1);b=struct.pack("<4f",.5,.75,.25,1)
        black=enc(struct.pack("<4f",0,0,0,1)*N);positive=enc(struct.pack("<4f",.25,.5,.75,1)*N)
        rows=[]
        for l,m,c in zip(LABELS,MASKS,COLOR_MASKS):
            vals=[enc(a if m&64 else z),enc(b if m&128 else z)]
            samples=[positive if m&192 and j<12 else black for j in range(24)]
            rows.append(dict(label=l,mask=m,color_mask=c,samples=samples,global_readback_exact=True,
                vector_before=list(vals),vector_after=list(vals),color_before=list(vals),color_after=list(vals)))
        return rows,[sha(a),sha(b)]
    def test_exact_api(self):
        rows,h=self.fixture();q=classify(rows,h)
        self.assertTrue(all(x["raster_all_bytes_equal"] for x in q["comparisons"]))
        self.assertEqual(q["comparisons"][2]["vector_getter_equal_lanes"],[4,4])
    def test_conversion_admitted(self):
        rows,h=self.fixture();v=base64.b64encode(struct.pack("<4f",.125,.5,.75,1)).decode()
        for row in rows:
            if row["color_mask"]&64:
                row["vector_before"][0]=row["vector_after"][0]=v
        q=classify(rows,h);self.assertEqual(q["comparisons"][0]["vector_getter_equal_lanes"],[3])
        self.assertEqual(q["comparisons"][0]["color_api_vector_getter_matches_input"],[False])
    def test_reject_mutations(self):
        for kind in ("hash","rollback","readback","color_mask"):
            rows,h=self.fixture()
            if kind=="hash":h[0]=h[1]
            elif kind=="rollback":rows[-1]["samples"]=rows[2]["samples"]
            elif kind=="readback":rows[3]["vector_after"][0]=rows[0]["vector_after"][0]
            else:rows[3]["color_mask"]=0
            with self.assertRaises(Exception):classify(rows,h)
    def test_private_bits(self):
        rows,h=self.fixture();q=json.dumps(classify(rows,h))
        self.assertNotIn(h[0],q);self.assertNotIn(rows[2]["vector_before"][0],q)

if __name__=="__main__":raise SystemExit(main())

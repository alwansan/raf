"""Source-free audit of actual native camera candidate coverage.

A clear-only submission cannot disprove fragment equivalence. The receipt
has exact image comparisons but not a runtime route marker. Do not infer
the selected public keywords or original fragment identity.
"""
import copy
import json
import unittest
from collections import Counter
from tools.gt_full_b46_native_arrays import priority_native_engine_camera_gate as gate

PRIOR=gate.BASE/"priority-native-engine-camera-integration-actual-47531915536.json"
COMPILER=gate.BASE/"priority-public-engine-route-probe-actual-47516486589.json"
BITS=("directional","lightprobe_sh","shadows_screen","vertexlight_on","instancing_on")

def audit(r,compiler):
    partitions=gate.route_partition(compiler)
    o=r["observed"]
    gate.need(r["actual_run"]==47531915536 and r["job_conclusion"]=="success"
              and o["engine_camera_comparisons_complete"] is True
              and o["engine_camera_counts"]=={"complete_witnesses":3,"mixed_paired_projected_image_match":3,"not_visited":0,"valid_candidates":48}
              and o["original_runtime_keyword_route_verified"] is False
              and o["original_fragment_identity_proven"] is False,"coverage_prior")
    rows=o["context_rows"]
    gate.need(len(rows)==3 and {x["witness"] for x in rows}=={0,1,2},"coverage_witnesses")
    counts=Counter();classes=[];bit_separators=[];details=[]
    for w in rows:
        q=w["engine_camera_comparison"]
        gate.need(w["mesh_exact"] is True and w["shaders_exact"] is True and q["baseline_controls_exact"] is True,"coverage_witness_gate")
        engine=q["engine"];candidates=q["candidates"]
        result=gate.compare_population(engine,candidates)
        gate.need(result["all_candidate_comparisons_complete"] is True and all(q[k]==v for k,v in result.items()),"coverage_replayed_comparison")
        m=set(result["paired_image_matches"]+result["projected_image_matches"])
        zero=set();same=set();other=set();covered_diff=set()
        for row in candidates:
            mask=row["mask"]
            if row["covered"]==0:
                gate.need(row["rgbDiff"]==row["rgbaDiff"]==engine["covered"],"coverage_clear_delta")
                zero.add(mask)
            elif row["covered"]==engine["covered"]:
                same.add(mask)
                if row["rgbaDiff"]:covered_diff.add(mask)
            else:other.add(mask)
        gate.need(zero|same|other==gate.MASKS and not(zero&same or zero&other or same&other) and m<=same,"coverage_partition")
        sep=[name for i,name in enumerate(BITS) if zero and same and all(x&(1<<i) for x in zero) and all(not x&(1<<i) for x in same)]
        bit_separators.append(set(sep));classes.append((m,zero,same,other))
        counts.update(exact_rgba_image_match=len(m),zero_coverage=len(zero),same_coverage=len(same),other_nonzero_coverage=len(other),same_coverage_rgba_difference=len(covered_diff),
                      zero_coverage_paired=sum(partitions[x]=="paired" for x in zero),
                      zero_coverage_projected=sum(partitions[x]=="projected_candidate" for x in zero))
        details.append(dict(witness=w["witness"],engine_covered=engine["covered"],matching_image_candidates=len(m),zero_coverage_candidates=len(zero),same_coverage_rgba_difference=len(covered_diff)))
    common=set.intersection(*(x[0] for x in classes));common_zero=set.intersection(*(x[1] for x in classes))
    return dict(status="OBSERVED_NATIVE_CAMERA_COVERAGE_PARTITION",prior_run=47531915536,witnesses=3,candidate_rows=48,counts=dict(counts),common_image_match_masks=len(common),common_zero_coverage_masks=len(common_zero),
                common_matching_paired=sum(partitions[x]=="paired" for x in common),common_matching_projected=sum(partitions[x]=="projected_candidate" for x in common),
                exact_common_coverage_separator_bits=sorted(set.intersection(*bit_separators)),witness_details=details,
                source_free=True,actual_new_render=False,original_runtime_keyword_route_verified=False,original_fragment_identity_proven=False,zero_coverage_proves_fragment_mismatch=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=json.loads(PRIOR.read_text());cls.compiler=json.loads(COMPILER.read_text())
    def test_actual(self):
        q=audit(self.r,self.compiler)
        self.assertEqual(q["counts"]["zero_coverage"],24)
        self.assertEqual(q["counts"]["exact_rgba_image_match"],24)
        self.assertEqual(q["counts"]["same_coverage_rgba_difference"],0)
        self.assertEqual(q["exact_common_coverage_separator_bits"],["instancing_on"])
        self.assertEqual((q["common_matching_paired"],q["common_matching_projected"]),(4,4))
        self.assertFalse(q["original_runtime_keyword_route_verified"])
    def test_coverage_delta_rejected(self):
        r=copy.deepcopy(self.r)
        q=r["observed"]["context_rows"][0]["engine_camera_comparison"]
        next(x for x in q["candidates"] if x["covered"]==0)["rgbDiff"]-=1
        with self.assertRaises(ValueError):audit(r,self.compiler)
    def test_missing_mask_rejected(self):
        r=copy.deepcopy(self.r)
        r["observed"]["context_rows"][0]["engine_camera_comparison"]["candidates"].pop()
        with self.assertRaises(ValueError):audit(r,self.compiler)
    def test_forged_route_identity_rejected(self):
        r=copy.deepcopy(self.r);r["observed"]["original_runtime_keyword_route_verified"]=True
        with self.assertRaises(ValueError):audit(r,self.compiler)
    def test_forged_match_rejected(self):
        r=copy.deepcopy(self.r)
        r["observed"]["context_rows"][0]["engine_camera_comparison"]["paired_image_matches"]=[1]
        with self.assertRaises(ValueError):audit(r,self.compiler)

if __name__=="__main__":
    print("GT_NATIVE_CAMERA_COVERAGE "+json.dumps(audit(json.loads(PRIOR.read_text()),json.loads(COMPILER.read_text())),sort_keys=True))

"""Fail-closed comparison contract and private staging for native engine-routed camera draws.

A matched image is evidence of output parity, never proof of a runtime keyword
identity. Projected candidates remain separate even if their images match.
The source-free controls do not acquire source assets or use Unity.
"""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
MASKS=set(range(1,32,2))
PAIRED={1,3,5,7,17,19,21,23}
PROJECTED=MASKS-PAIRED

def need(ok,code):
    if not ok:raise ValueError(code)

def route_partition(receipt):
    q=receipt["observed"]
    need(receipt["actual_run"]==47516486589 and receipt["full_gate_pass"] is True and q["all_engine_routes_compiler_and_interface_verified"] is True and q["common_exact_interface_routes"]==16 and q["common_exact_paired_routes"]==8 and q["common_exact_projected_candidates"]==8 and q["whole_combined_container_byte_equal"]==16 and q["original_fragment_identity_proven"] is False,"engine_camera_prior_compiler")
    arms=q["arms"]
    need(len(arms)==2 and [a["arm"] for a in arms]==["explicit_selector","engine_pragma"],"engine_camera_prior_arms")
    for arm in arms:
        rows=arm["route_observations"]
        need(len(rows)==16 and all(type(r["mask"]) is int for r in rows) and {r["mask"] for r in rows}==MASKS,"engine_camera_prior_masks")
        need(all(r["partition"]==("paired" if r["mask"] in PAIRED else "projected_candidate") and r["combined_module_state"]=="unity_pair_exact_source_interface" and r["combined_marker_exact"] is True for r in rows),"engine_camera_prior_partition")
    return {m:"paired" if m in PAIRED else "projected_candidate" for m in sorted(MASKS)}

def prior_full_camera(receipt):
    q=receipt["observed"]
    need(receipt["actual_run"]==47527145889 and q["full_wrapper_comparison_complete"] is True and q["full_wrapper_counts"].get("exact_rgba_both_lights")==6 and q["full_wrapper_counts"].get("chromatic")==3 and q["all_context_controls_exact"] is True and q["original_runtime_keyword_route_verified"] is False,"engine_camera_prior_draw")

def compare_population(engine,rows):
    """All 16 explicitly drawn candidate masks are required, including projected.

    Data must be gathered with the same native geometry/material, original state,
    camera, fixed light, clear and geometry control, and repeated engine frame.
    RGB/RGBA differences use the existing 1e-5 tolerance. This function reports
    matching image candidates; it cannot observe a runtime keyword.
    """
    flags=("completed","geometryExact","propertiesExact","finite","repeatExact","noShaderError")
    def flags_ok(q):
        need(all(type(q[k]) is bool for k in flags),"engine_camera_flags")
        return all(q[k] for k in flags)
    need(type(engine["covered"]) is int and 0<=engine["covered"]<=4096,"engine_camera_coverage")
    valid_engine=flags_ok(engine) and engine["covered"]>0
    need(len(rows)<=16 and all(type(r["mask"]) is int and r["mask"] in MASKS for r in rows) and len({r["mask"] for r in rows})==len(rows),"engine_camera_candidate_population")
    valid=0;matches=[];rgb_only=[];unproved=[]
    for r in rows:
        need(type(r["covered"]) is int and 0<=r["covered"]<=4096 and all(type(r[k]) is int and 0<=r[k]<=4096 for k in ("rgbDiff","rgbaDiff")) and r["rgbDiff"]<=r["rgbaDiff"],"engine_camera_candidate_counts")
        if not(flags_ok(r) and valid_engine):
            unproved.append(r["mask"]);continue
        valid+=1
        if r["covered"]!=engine["covered"]:continue
        if r["rgbaDiff"]==0:matches.append(r["mask"])
        elif r["rgbDiff"]==0:rgb_only.append(r["mask"])
    missing=sorted(MASKS-{r["mask"] for r in rows})
    paired=sorted(set(matches)&PAIRED);projected=sorted(set(matches)&PROJECTED)
    complete=valid_engine and valid==16 and not missing
    if not complete:state="comparison_unproved"
    elif not matches:state="no_exact_rgba_candidate"
    elif paired and projected:state="mixed_paired_projected_image_match"
    elif projected:state="projected_only_image_match"
    elif len(paired)==1:state="unique_paired_image_match"
    else:state="ambiguous_paired_image_match"
    return dict(state=state,engine_valid=valid_engine,valid_candidates=valid,missing_masks=missing,unproved_masks=sorted(unproved),paired_image_matches=paired,projected_image_matches=projected,rgb_only_matches=sorted(rgb_only),all_candidate_comparisons_complete=complete,original_runtime_keyword_route_verified=False,original_fragment_identity_proven=False)

def stage_engine_arms(a,out):
    """Stage only in the existing private authenticated native draw workspace.

    Re-use the compiler-proved generation path; this does not invoke Unity or
    install anything. The next renderer adapter must authenticate the hashes,
    render all candidates, and keep explicit and automatic arms distinct.
    """
    from tools.gt_full_b46_native_arrays import priority_public_engine_route_probe as engine
    proof=route_partition(json.loads((BASE/"priority-public-engine-route-probe-actual-47516486589.json").read_text()))
    prior_full_camera(json.loads((BASE/"priority-native-full-wrapper-camera-actual-47527145889.json").read_text()))
    dest=a.private/"priority-native-draw-private"
    plan=json.loads((dest/"draw-geometry-plan.json").read_text())
    need(plan["schema"]==1 and len(plan["meshes"])==3 and set(plan["pairedMasks"])==PAIRED and plan["mask"]==3,"engine_camera_native_packet")
    need(not any((dest/n).exists() for n in ("engine-explicit.shader","engine-automatic.shader","engine-camera-plan.json")),"engine_camera_destination")
    tmpout={}
    with tempfile.TemporaryDirectory(prefix="native-engine-camera-",dir=a.private) as d:
        work=Path(d);project=work/"project";private=work/"editor"
        (project/"Assets").mkdir(parents=True);private.mkdir()
        engine.run(SimpleNamespace(zip2=a.zip2,private=a.private,receipt=a.receipt,project=project,editor_private=private),tmpout)
        need(tmpout["status"]=="STAGED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE" and tmpout["source_unchanged"] is True and tmpout["source_scope"]==dict(shaders=1,passes=4,paired_routes=8,projected_candidates=8,renderer_weight=5883),"engine_camera_source_stage")
        cp=json.loads((private/"compile-plan.json").read_text())
        need(cp["schema"]==1 and len(cp["shaders"])==2,"engine_camera_source_stage")
        arms=[]
        for i,row in enumerate(cp["shaders"]):
            need(row["engineRouted"] is bool(i) and row["asset"]=="Assets/GTPrivateArray/%02d.shader"%i and len(row["masks"])==16 and set(row["masks"])==MASKS and row["routes"][0]==16 and sum(row["routes"])==41 and sum(row["subPassCounts"])==4 and row["consumers"]==5883,"engine_camera_source_arm")
            need(row["masks"]==cp["shaders"][0]["masks"] and row["expected_interfaces"]==cp["shaders"][0]["expected_interfaces"],"engine_camera_source_arm")
            raw=(project/row["asset"]).read_bytes()
            need(hashlib.sha256(raw).hexdigest()==row["sha256"],"engine_camera_source_hash")
            name=("engine-explicit.shader","engine-automatic.shader")[i]
            (dest/name).write_bytes(raw)
            arms.append(dict(file=name,sha256=row["sha256"],engineRouted=bool(i)))
        rows=[dict(ordinal=j,mask=m,partition=proof[m]) for j,m in enumerate(cp["shaders"][0]["masks"])]
        (dest/"engine-camera-plan.json").write_text(json.dumps(dict(schema=1,arms=arms,routes=rows),separators=(",",":"))+"\n")
    out.update(engine_camera_prepared=True,engine_camera_arms=2,engine_camera_paired_candidates=8,engine_camera_projected_candidates=8,engine_camera_native_witnesses=3,original_runtime_keyword_route_verified=False)

class Controls(unittest.TestCase):
    def sample(self,mask=None,**overrides):
        q=dict(completed=True,geometryExact=True,propertiesExact=True,finite=True,repeatExact=True,noShaderError=True,covered=100)
        if mask is not None:q.update(mask=mask,rgbDiff=4,rgbaDiff=4)
        q.update(overrides);return q
    def population(self,matches=()):
        return [self.sample(m,**({"rgbDiff":0,"rgbaDiff":0} if m in matches else {})) for m in sorted(MASKS)]
    def test_unique_never_proves_route(self):
        q=compare_population(self.sample(),self.population((3,)))
        self.assertEqual(q["state"],"unique_paired_image_match")
        self.assertFalse(q["original_runtime_keyword_route_verified"])
    def test_mixed_and_projected(self):
        self.assertEqual(compare_population(self.sample(),self.population((3,11)))["state"],"mixed_paired_projected_image_match")
        self.assertEqual(compare_population(self.sample(),self.population((11,)))["state"],"projected_only_image_match")
    def test_ambiguous(self):
        self.assertEqual(compare_population(self.sample(),self.population((1,3)))["state"],"ambiguous_paired_image_match")
    def test_missing_and_invalid(self):
        self.assertEqual(compare_population(self.sample(),self.population((3,))[:-1])["state"],"comparison_unproved")
        rows=self.population((3,));rows[-1]["finite"]=False
        self.assertEqual(compare_population(self.sample(),rows)["state"],"comparison_unproved")
    def test_clear_and_alpha(self):
        self.assertEqual(compare_population(self.sample(covered=0),self.population((3,)))["state"],"comparison_unproved")
        rows=self.population();rows[1].update(rgbDiff=0,rgbaDiff=1)
        q=compare_population(self.sample(),rows)
        self.assertEqual(q["state"],"no_exact_rgba_candidate");self.assertEqual(q["rgb_only_matches"],[3])
    def test_duplicate_and_invalid_delta(self):
        rows=self.population();rows[-1]["mask"]=1
        with self.assertRaises(ValueError):compare_population(self.sample(),rows)
        rows=self.population();rows[0].update(rgbDiff=1,rgbaDiff=0)
        with self.assertRaises(ValueError):compare_population(self.sample(),rows)
    def test_actual_pinned_prior_receipts(self):
        r=json.loads((BASE/"priority-public-engine-route-probe-actual-47516486589.json").read_text())
        p=route_partition(r)
        self.assertEqual({m for m,k in p.items() if k=="paired"},PAIRED)
        prior_full_camera(json.loads((BASE/"priority-native-full-wrapper-camera-actual-47527145889.json").read_text()))
        r["observed"]["arms"][0]["route_observations"][0]["partition"]="projected_candidate"
        with self.assertRaises(ValueError):route_partition(r)

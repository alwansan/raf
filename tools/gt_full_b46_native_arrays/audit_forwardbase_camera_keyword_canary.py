"""Bounded, source-free camera keyword witness. No original runtime inference."""
import argparse,json,os,re,unittest
from pathlib import Path

CASES=("clear","reference_0_31","reference_31_0","baseline","vertex_lights","baseline_after_vertex","shadows","baseline_after_shadows","probe_blend_request","baseline_after_probe","dual_baseline","dual_instancing_request","dual_baseline_return")
BITS=("DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON")
def need(ok,reason):
    if not ok:raise ValueError(reason)

def expected_regions(i):
    return (1,2) if i>=10 else () if i==0 else (0,)

def region(r):
    fields=("clearPixels","markerPixels","invalidPixels")
    need(all(type(r[k]) is int and 0<=r[k]<=64 for k in fields) and sum(r[k] for k in fields)==64,"region_counts")
    v,f=r["vertexMask"],r["fragmentMask"]
    need(type(v) is int and type(f) is int and -1<=v<32 and -1<=f<32 and (v>=0)==(f>=0) and (v<0 or r["markerPixels"]==64),"region_mask")
    state="clear" if r["clearPixels"]==64 else "marker" if v>=0 else "unproved"
    return dict(state=state,clear=r["clearPixels"],marker=r["markerPixels"],invalid=r["invalidPixels"],vertex_mask=v,fragment_mask=f)

def observe(row,i):
    need(row["index"]==i,"row_index")
    bools=("completed","exception","forward","referenceEnabled","directionalEnabled","shadowRequested","probeBlendRequested","instancingRequested","configurationExact")
    need(all(type(row[k]) is bool for k in bools),"row_bools")
    for k in ("visibleCount","pointCount","pixelLightCount","probeCount"):
        need(type(row[k]) is int and 0<=row[k]<=100000,"row_counts")
    regions=[region(x) for x in (row.get("regions") or [])]
    need(len(regions) in (0,4),"row_regions")
    expect=expected_regions(i)
    coverage=len(regions)==4 and all(r["state"]==("marker" if j in expect else "clear") for j,r in enumerate(regions))
    config=row["visibleCount"]==(0 if i==0 else 2 if i>=10 else 1) and row["pointCount"]==(4 if i==4 else 0) and row["pixelLightCount"]==1 and row["referenceEnabled"]==(i in (1,2)) and row["directionalEnabled"] and row["shadowRequested"]==(i==6) and row["probeBlendRequested"]==(i==8) and row["instancingRequested"]==(i==11) and row["configurationExact"]
    masks=[[regions[j]["vertex_mask"],regions[j]["fragment_mask"]] for j in expect] if coverage else []
    ref=(0,31) if i==1 else (31,0) if i==2 else (-1,-1)
    reference_exact=(row["referenceVertex"],row["referenceFragment"])==ref and (i not in (1,2) or masks==[list(ref)])
    good=row["completed"] and not row["exception"] and row["forward"] and config and coverage and reference_exact
    return dict(case=CASES[i],completed=row["completed"],exception=row["exception"],forward=row["forward"],configuration_exact=config,coverage_exact=coverage,reference_exact=reference_exact,valid_observation=good,probe_count=row["probeCount"],masks=masks,regions=regions)

RESTORE_FIELDS=("activeRtRestored","shadowQualityRestored","shadowDistanceRestored","pixelLightCountRestored","sunRestored")
def restoration(q):
    keys=RESTORE_FIELDS+("sunMatchedBeforeLightTeardown",)
    need(all(type(q[k]) is bool for k in keys),"restoration_flags")
    states={k:q[k] for k in RESTORE_FIELDS}
    need(q["settingsRestored"]==all(states.values()),"restoration_partition")
    return dict(fields=states,sun_matched_before_light_teardown=q["sunMatchedBeforeLightTeardown"])

def summarize(q):
    restore=restoration(q)
    rows=q["rows"];need(type(rows) is list and len(rows)<=len(CASES),"row_population")
    report=[observe(r,i) for i,r in enumerate(rows)]
    def observed(i):
        return report[i]["masks"] if i<len(report) and report[i]["valid_observation"] else None
    def returned(a,b):return observed(a) is not None and observed(a)==observed(b)
    def delta(a,b,bit):
        x,y=observed(a),observed(b)
        if x is None or y is None or len(x)!=len(y):return None
        return [[bool(v&bit),bool(w&bit)] for l,r in zip(x,y,strict=True) for v,w in zip(l,r,strict=True)]
    complete=q["phase"]=="complete" and q["shaderImported"] and not q["shaderImportHasError"] and q["settingsRestored"] and q["publicKeywordStateUnchanged"] and len(report)==len(CASES) and all(x["valid_observation"] for x in report)
    return dict(status="OBSERVED_SOURCE_FREE_FORWARD_CAMERA_KEYWORDS",phase=q["phase"],source_free=True,synthetic_scope_complete=complete,shader_imported=q["shaderImported"],shader_import_has_error=q["shaderImportHasError"],settings_restored=q["settingsRestored"],restoration=restore,public_keyword_state_unchanged=q["publicKeywordStateUnchanged"],instancing_supported=q["instancingSupported"],observations=report,valid_observations=sum(x["valid_observation"] for x in report),reference_controls_exact=observed(0)==[] and observed(1)==[[0,31]] and observed(2)==[[31,0]],baseline_return=dict(after_vertex=returned(3,5),after_shadows=returned(3,7),after_probe=returned(3,9),dual_after_instancing=returned(10,12)),engine_bit_before_after=dict(vertexlight=delta(3,4,8),shadows=delta(5,6,4),lightprobe=delta(7,8,2),instancing=delta(10,11,16)),bit_order=list(BITS),original_runtime_keyword_route_verified=False,actual_android_rendering_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_restore_partition(self):
        q=dict.fromkeys(RESTORE_FIELDS,True);q.update(settingsRestored=True,sunMatchedBeforeLightTeardown=False)
        self.assertTrue(all(restoration(q)["fields"].values()))
        q["sunRestored"]=False
        with self.assertRaisesRegex(ValueError,"restoration_partition"):restoration(q)
        q["settingsRestored"]=False
        self.assertFalse(restoration(q)["fields"]["sunRestored"])
    def test_region(self):
        self.assertEqual(region(dict(clearPixels=64,markerPixels=0,invalidPixels=0,vertexMask=-1,fragmentMask=-1))["state"],"clear")
        self.assertEqual(region(dict(clearPixels=0,markerPixels=64,invalidPixels=0,vertexMask=0,fragmentMask=31))["state"],"marker")
        self.assertEqual(region(dict(clearPixels=0,markerPixels=64,invalidPixels=0,vertexMask=-1,fragmentMask=-1))["state"],"unproved")
    def test_invalid(self):
        with self.assertRaises(ValueError):region(dict(clearPixels=64,markerPixels=1,invalidPixels=0,vertexMask=-1,fragmentMask=-1))
        with self.assertRaises(ValueError):region(dict(clearPixels=63,markerPixels=1,invalidPixels=0,vertexMask=0,fragmentMask=1))
    def test_expected(self):
        self.assertEqual([expected_regions(i) for i in (0,1,9,10,12)],[(),(0,),(0,),(1,2),(1,2)])

def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    f=a.private/"forwardbase-camera-result.json";r=dict(status="INCONCLUSIVE_SOURCE_FREE_FORWARD_CAMERA_KEYWORDS",phase="editor_result_missing",source_free=True,production=False,device=False,XAPK=False)
    try:
        if not f.is_file():
            codes=set()
            for n in ("editor.log","editor-stdout.log"):
                g=a.private/n
                if g.is_file() and g.stat().st_size<=32*1024**2:codes.update(re.findall(r"\berror (CS[0-9]{4})\b",g.read_text(errors="replace")))
            r["compiler_codes"]=sorted(codes)[:32]
        else:
            q=json.loads(f.read_text())
            need(q["runId"]==os.environ["GT_MIP_RUN_ID"] and q["unityVersion"]=="2021.3.45f2","run_guard")
            need(q["phase"] in ("complete","blocked") and all(q[k] is True for k in ("sourceFree","guardVerified","vulkan","linear")),"editor_guard")
            need(all(type(q[k]) is bool for k in ("shaderImported","shaderImportHasError","settingsRestored","publicKeywordStateUnchanged","instancingSupported")),"receipt_flags")
            r=summarize(q)
    except Exception:r["phase"]="receipt_contract_unproved"
    a.out.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n");print("GT_FORWARD_CAMERA_KEYWORDS "+json.dumps(r,sort_keys=True))
    return 0 if r.get("synthetic_scope_complete") and r.get("reference_controls_exact") else 2

if __name__=="__main__":raise SystemExit(main())

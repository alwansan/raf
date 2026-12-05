"""Count-only audit of authored camera/material uniform upload in Vulkan.
A matching packed synthetic declaration is not an original shader ABI proof.
"""
import argparse,itertools,json,math,re,unittest
from collections import Counter
from pathlib import Path

TOL=0.0001
KEYS=list(itertools.product(range(2),range(2),range(2),range(3),range(2)))
NAMES=("constant","material_vector","global_vector","camera_position","object_translation","light_color","light_direction")
EXPECTED={
  0:((.125,.25,.5,1),(.125,.25,.5,1)),
  1:((.125,.25,.375,.5),(.625,.75,.875,1)),
  2:((.75,.5,.25,.125),(-.25,.375,.625,.875)),
  3:((0,0,-5,1),(.5,.25,-4,1)),
  4:((.25,.5,.75,1),(-.25,.125,.5,1)),
}
def need(x,code):
    if not x:raise ValueError(code)
def vector(v):
    return type(v) is list and len(v)==4 and all(type(x) in (int,float) and math.isfinite(x) for x in v)
def eq(a,b):
    return len(a)==len(b)==4 and all(abs(x-y)<=TOL for x,y in zip(a,b))
def classify(a,b,c,lane):
    if any(x is None for x in (a,b,c)):return "unproved"
    if not eq(a,c):return "return_drift"
    if lane in EXPECTED:
        x,y=EXPECTED[lane]
        return "authored_values_exact" if eq(a,x) and eq(b,y) else "authored_value_mismatch"
    return "changes_and_returns" if not eq(a,b) else "unchanged_and_returns"

def audit(raw,run_id):
    need(raw["runId"]==run_id and re.fullmatch(r"[0-9]+-[0-9]+-[0-9a-f]{40}",run_id) and raw["unityVersion"]=="2021.3.45f2","guard")
    for k in ("sourceFree","guardVerified","vulkan","linear","shaderImportsExact","shaderNoErrors","settingsRestored","publicKeywordsUnchanged"):
        need(type(raw[k]) is bool,"guard")
    need(raw["sourceFree"] and raw["guardVerified"] and raw["vulkan"] and raw["linear"],"guard")
    rows=raw["rows"];need(len(rows)<=len(KEYS),"row_scope")
    obs={};counts=Counter()
    for expected,row in zip(KEYS,rows):
        k=tuple(row[f] for f in ("tag","context","arm","caseIndex","stage"))
        need(k==expected and all(type(v) is int for v in k),"row_scope")
        flags=("completed","exception","configExact","forward","keywordsExact","clearExact","cornerClear")
        need(all(type(row[f]) is bool for f in flags),"row_flags")
        regions=row["regions"];need(len(regions) in (0,7),"regions")
        ok=all(row[f] for f in flags if f!="exception") and not row["exception"] and len(regions)==7
        values=[]
        for lane,r in enumerate(regions):
            need(r["lane"]==lane and all(type(r[f]) is int and 0<=r[f]<=16 for f in ("finitePixels","uniformPixels")) and r["uniformPixels"]<=r["finitePixels"],"region_counts")
            value=r["value"];need(value==[] or vector(value),"region_vector")
            values.append(value if r["finitePixels"]==r["uniformPixels"]==16 and vector(value) else None)
        valid=ok and len(values)==7 and values[0] is not None and eq(values[0],EXPECTED[0][0])
        counts["valid_rows"]+=int(valid)
        counts["valid_regions"]+=sum(v is not None for v in values) if valid else 0
        if valid:obs[k]=values
    def val(tag,context,arm,ci,stage,lane):
        row=obs.get((tag,context,arm,ci,stage));return None if row is None else row[lane]
    report=[];states=Counter();cross=Counter()
    for tag,context,stage in itertools.product(range(2),repeat=3):
        lanes=[]
        for lane,name in enumerate(NAMES):
            reference=[val(tag,context,0,i,stage,lane) for i in range(3)]
            packed=[val(tag,context,1,i,stage,lane) for i in range(3)]
            ar=classify(*reference,lane);ap=classify(*packed,lane)
            comparison="unproved" if any(v is None for v in reference+packed) else "same" if all(eq(x,y) for x,y in zip(reference,packed)) else "different"
            states["reference_"+ar]+=1;states["packed_"+ap]+=1;cross[comparison]+=1
            lanes.append(dict(lane=name,reference=ar,packed=ap,arm_comparison=comparison))
        report.append(dict(tag="forward_base" if tag==0 else "untagged",context="direct_command" if context==0 else "mesh_renderer",stage="vertex" if stage==0 else "fragment",lanes=lanes))
    # Compare camera context on an identical synthetic declaration, never infer
    # lighting validity from an unchanged zero or mere equality of both arms.
    contexts=[]
    for tag,arm,stage in itertools.product(range(2),repeat=3):
        values=[]
        for lane,name in enumerate(NAMES):
            a=[val(tag,0,arm,i,stage,lane) for i in range(3)]
            b=[val(tag,1,arm,i,stage,lane) for i in range(3)]
            result="unproved" if any(x is None for x in a+b) else "same" if all(eq(x,y) for x,y in zip(a,b)) else "different"
            values.append(dict(lane=name,comparison=result))
        contexts.append(dict(tag=tag,arm=arm,stage=stage,lanes=values))
    complete=raw["phase"]=="complete" and raw["shaderImportsExact"] and raw["shaderNoErrors"] and raw["settingsRestored"] and raw["publicKeywordsUnchanged"] and counts["valid_rows"]==48 and counts["valid_regions"]==336
    return dict(status="OBSERVED_AUTHORED_UNIFORM_BINDING_CONTEXT",source_free=True,phase="complete",actual_observed=complete,valid_rows=counts["valid_rows"],valid_regions=counts["valid_regions"],rows_expected=48,regions_expected=336,shader_no_errors=raw["shaderNoErrors"],settings_restored=raw["settingsRestored"],public_keywords_unchanged=raw["publicKeywordsUnchanged"],response_states=dict(states),arm_comparison_states=dict(cross),per_lane=report,context_comparisons=contexts,original_shader_uniform_layout_verified=False,original_scene_lighting_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_authored_exact(self):
        a,b=EXPECTED[1]
        self.assertEqual(classify(a,b,a,1),"authored_values_exact")
        self.assertEqual(classify(a,a,a,1),"authored_value_mismatch")
    def test_light_classification(self):
        a=[1,0,0,0];b=[0,1,0,0]
        self.assertEqual(classify(a,b,a,5),"changes_and_returns")
        self.assertEqual(classify(a,a,a,5),"unchanged_and_returns")
        self.assertEqual(classify(a,b,b,5),"return_drift")
        self.assertEqual(classify(a,None,a,5),"unproved")
    def test_finite(self):
        self.assertFalse(vector([1,2,3,float("nan")]))
        self.assertFalse(vector([1,2,True,3]))

def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--run-id",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_AUTHORED_UNIFORM_BINDING_CONTEXT",source_free=True,phase="blocked",production=False,device=False,XAPK=False)
    try:
        path=a.private/"uniform-context-result.json";need(path.is_file() and not path.is_symlink() and path.stat().st_size<=4*1024*1024,"private_result")
        out=audit(json.loads(path.read_text()),a.run_id)
    except Exception as e:
        if type(e) is ValueError and len(e.args)==1 and e.args[0] in ("guard","row_scope","row_flags","regions","region_counts","region_vector","private_result"):out["rejection"]=e.args[0]
        else:out["rejection"]="private_contract_unproved"
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print("GT_UNIFORM_BINDING_CONTEXT "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

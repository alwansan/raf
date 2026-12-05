"""Admit only fixed, authored renderer SH coefficient GPU readback aggregates."""
import argparse,json,re,unittest
from pathlib import Path
FLAGS=("guardVerified","vulkan","linear","shaderImported","shaderNoError","instancingSupported","settingsRestored","publicKeywordsUnchanged")
FRAME_FLAGS=("propertyBlocksExact","configurationExact","forward","finite","instancing")
COUNTS=("left","right","outside","invalid","repeatDelta")
def need(x,code):
    if not x:raise ValueError(code)
def classify(raw,run):
    need(set(raw)==set(FLAGS)|{"runId","phase","frames"} and raw["runId"]==run and re.fullmatch(r"\d+-\d+-[0-9a-f]{40}",run),"sh_run")
    need(all(type(raw[k]) is bool for k in FLAGS),"sh_flags")
    need(raw["phase"] in ("guard","camera","complete","blocked"),"sh_phase")
    rows=raw["frames"];need(isinstance(rows,list) and len(rows)<=12,"sh_population")
    for i,r in enumerate(rows):
        need(set(r)==set(FRAME_FLAGS)|set(COUNTS)|{"index","method","step","mask","restoreDelta"},"sh_schema")
        need(all(type(r[k]) is int for k in ("index","method","step","mask","restoreDelta",*COUNTS)) and all(type(r[k]) is bool for k in FRAME_FLAGS),"sh_types")
        need((r["index"],r["method"],r["instancing"],r["step"])==(i,i//6,bool((i//3)%2),i%3),"sh_case_order")
        need(all(0<=r[k]<=4096 for k in COUNTS) and r["left"]+r["right"]<=4096 and -1<=r["mask"]<=31 and -1<=r["restoreDelta"]<=4096,"sh_range")
        need(r["restoreDelta"]==-1 if i%3!=2 else r["restoreDelta"]>=0,"sh_restore_population")
    trusted=raw["phase"]=="complete" and len(rows)==12 and all(raw[k] for k in FLAGS)
    out=[]
    for i in range(4):
        a=rows[i*3:i*3+3]
        valid=trusted and len(a)==3 and all(r["propertyBlocksExact"] and r["configurationExact"] and r["forward"] and r["finite"] and r["left"]>=224 and r["right"]>=224 and not (r["outside"] or r["invalid"] or r["repeatDelta"]) and r["mask"]>=0 for r in a)
        masks=[r["mask"] for r in a]
        valid=bool(valid and a[2]["restoreDelta"]==0 and len(set(masks))==1 and all((r["left"],r["right"])==(a[0]["left"],a[0]["right"]) for r in a))
        expected=19 if i%2 else 3
        out.append(dict(method=("vectors","arrays")[i//2],instancing_requested=bool(i%2),masks=masks,exact_authored_sh_gpu_inputs=valid,prior_paired_mask_reproduced=valid and masks==[expected]*3,frames=a))
    usable=[dict(method=r["method"],instancing_requested=r["instancing_requested"],mask=r["masks"][0]) for r in out if r["prior_paired_mask_reproduced"]]
    return dict(status="OBSERVED_AUTHORED_RENDERER_SH_INPUTS" if trusted else "INCONCLUSIVE_AUTHORED_RENDERER_SH_INPUTS",trusted=trusted,groups=out,usable_paired_cases=usable,exact_gpu_groups=sum(r["exact_authored_sh_gpu_inputs"] for r in out),source_free=True,original_sh_inputs_verified=False,original_scene_lighting_verified=False,original_runtime_keyword_route_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    runid="123-1-"+"a"*40
    def fixture(self):
        rows=[]
        for i in range(12):
            rows.append(dict(index=i,method=i//6,step=i%3,instancing=bool((i//3)%2),left=361,right=361,outside=0,invalid=0,mask=19 if (i//3)%2 else 3,repeatDelta=0,restoreDelta=0 if i%3==2 else -1,propertyBlocksExact=True,configurationExact=True,forward=True,finite=True))
        return dict(runId=self.runid,phase="complete",frames=rows,**dict.fromkeys(FLAGS,True))
    def test_complete(self):self.assertEqual(len(classify(self.fixture(),self.runid)["usable_paired_cases"]),4)
    def test_wrong_route(self):
        r=self.fixture()
        for i in range(3,6):r["frames"][i]["mask"]=3
        q=classify(r,self.runid);self.assertEqual(q["exact_gpu_groups"],4);self.assertEqual(len(q["usable_paired_cases"]),3)
    def test_clear_and_cpu_reject(self):
        r=self.fixture();r["frames"][0]["left"]=0;r["frames"][4]["propertyBlocksExact"]=False
        self.assertEqual(classify(r,self.runid)["exact_gpu_groups"],2)
    def test_restore_and_drift(self):
        r=self.fixture();r["frames"][2]["restoreDelta"]=1;r["frames"][4]["mask"]=3
        self.assertEqual(classify(r,self.runid)["exact_gpu_groups"],2)
    def test_guard(self):
        r=self.fixture();r["settingsRestored"]=False
        self.assertFalse(classify(r,self.runid)["trusted"])
    def test_reject_unknown(self):
        r=self.fixture();r["frames"][0]["unexpected"]=0
        with self.assertRaises(ValueError):classify(r,self.runid)

def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    q=dict(status="INCONCLUSIVE_AUTHORED_RENDERER_SH_INPUTS",source_free=True,production=False,device=False,XAPK=False)
    try:
        f=a.private/"sh-input-result.json";need(f.is_file() and not f.is_symlink() and f.stat().st_size<65536,"sh_receipt")
        g=a.private/"editor-output-private";need(g.is_file() and g.stat().st_size<=256 and g.read_text().strip()==a.run_id,"sh_editor_guard")
        q=classify(json.loads(f.read_text()),a.run_id)
    except (OSError,ValueError,TypeError,KeyError):pass
    a.out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_FORWARD_BASE_SH_INPUT "+json.dumps(q,sort_keys=True))
    return 0 if q.get("trusted") is True else 2
if __name__=="__main__":raise SystemExit(main())

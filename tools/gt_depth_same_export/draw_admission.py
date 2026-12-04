"""Private pass texture-name admission and independent bounded Unity draw receipt."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import unittest
from tools.gt_depth_same_export import audit, editor_admission as old
from scripts.w1_recover_depth_passes import SOURCE_IDENTITY, OBJECT_SHA256, TARGET, digest

PAIRS=((0,2),(0,5),(1,2))
PATTERN=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,255}")
def need(ok,phase):
    if not ok: raise ValueError(phase)
def texture_names(p):
    rows=p["m_NameIndices"]
    lookup=dict((i,n) for n,i in rows)
    need(len(lookup)==len(rows),"unique_name_index")
    names=set()
    for stage in ("progVertex","progFragment"):
        params=p[stage].get("m_CommonParameters",{}).get("m_TextureParams",[])
        slots=set()
        for row in params:
            slot=row["m_Index"];key=row["m_NameIndex"]
            need(type(slot) is int and slot>=0 and slot not in slots and key in lookup,"texture_slot")
            slots.add(slot)
            name=lookup[key]
            need(type(name) is str and PATTERN.fullmatch(name) and name!="_GTAuthoredDepthRead","texture_name")
            names.add(name)
    need(len(names)==2,"two_distinct_textures")
    return sorted(names)
def derive(parsed,wrapper,commitments):
    need(parsed["m_Name"]==TARGET,"shader_identity")
    subs=parsed["m_SubShaders"]
    need([len(s["m_Passes"]) for s in subs]==[6,3],"topology")
    result=[]
    for si,pi in PAIRS:
        p=subs[si]["m_Passes"][pi]
        need(digest(p["m_State"])==commitments[(si,pi)],"source_state")
        names=texture_names(p)
        for name in names:
            need(re.search(r"\bTexture2D(?:\s*<[^;\n>]+>)?\s+"+re.escape(name)+r"\s*(?:;|:)",wrapper) is not None,"scalar_texture_declaration")
        result.append(dict(subshader=si,passIndex=pi,textures=names))
    return result
def prepare(source,private,summary,canary,run,state):
    import UnityPy
    need(old.RUN.fullmatch(run) and audit.original_unchanged(source),"source")
    owner,pid=SOURCE_IDENTITY
    env=UnityPy.load(str(source/"Raft_Data"/owner))
    obj=env.file.objects[pid]
    need(obj.type.name=="Shader" and hashlib.sha256(obj.get_raw_data()).hexdigest()==OBJECT_SHA256,"object")
    parsed=obj.read_typetree()["m_ParsedForm"]
    rows=old.load(summary)["pass_state_commitments"]
    commitments={(x["subshader"],x["pass_index"]):x["state_sha256"] for x in rows}
    need(len(rows)==len(commitments)==9,"state_population")
    shader=private/"input.shader"
    need(old.digest(shader)==old.WRAPPER,"wrapper")
    request=dict(runId=run,passes=derive(parsed,shader.read_text(),commitments))
    old.write_new(private/"draw-request.json",(json.dumps(request,sort_keys=True)+"\n").encode())
    old.write_new(private/"draw-canary.txt",canary.read_bytes())
    old.write_new(state,(json.dumps(dict(run=run,request=old.digest(private/"draw-request.json"),canary=old.digest(private/"draw-canary.txt")),sort_keys=True)+"\n").encode())
    return dict(status="PASS_DEPTH_DRAW_REQUEST_ADMISSION",source_passes=3,texture_slots=6,private_names_disclosed=False)
def verify_row(r,run):
    counts={"selectedPassCount":6,"calibrationCases":2,"calibrationPassed":2,"drawCases":12,"finiteCases":12}
    flags={"canaryRemoved":True,"sourceRuntimeBindingVerified":False,"androidSelectionVerified":False,"allPassesRendered":False,"device":False,"XAPK":False}
    need(isinstance(r,dict) and set(r)==set(counts)|set(flags)|{"runId","phase","testedPasses","nonclearCases","textureResponseCases"},"schema")
    need(r["runId"]==run and r["phase"]=="complete" and r["testedPasses"]==[2,5],"route")
    need(all(type(r[k]) is int and r[k]==v for k,v in counts.items()),"counts")
    need(all(r[k] is v for k,v in flags.items()),"flags")
    for k,maximum in (("nonclearCases",6),("textureResponseCases",4)):
        need(isinstance(r[k],list) and len(r[k])==2 and all(type(x) is int and 0<=x<=maximum for x in r[k]),"response_bounds")
    return dict(status="PASS_DEPTH_EXPLICIT_UNITY_DRAW" if all(x>0 for x in r["nonclearCases"]) and all(x>0 for x in r["textureResponseCases"]) else "INCONCLUSIVE_DEPTH_DRAW_RESPONSE",
                selected_passes=r["testedPasses"],calibration_passed=r["calibrationPassed"],finite_cases=r["finiteCases"],
                nonclear_cases=r["nonclearCases"],texture_response_cases=r["textureResponseCases"],
                source_runtime_binding_verified=False,android_selection_verified=False,all_passes_rendered=False,device=False,XAPK=False,production=False)
def verify(private,state,run):
    s=old.load(state)
    need(s["run"]==run and old.digest(private/"draw-request.json")==s["request"] and old.digest(private/"draw-canary.txt")==s["canary"],"private_request_unchanged")
    return verify_row(old.load(private/"draw-result.json",4096),run)
class Controls(unittest.TestCase):
    def row(self):
        return dict(runId="test",phase="complete",testedPasses=[2,5],selectedPassCount=6,calibrationCases=2,calibrationPassed=2,drawCases=12,finiteCases=12,nonclearCases=[3,3],textureResponseCases=[1,2],canaryRemoved=True,sourceRuntimeBindingVerified=False,androidSelectionVerified=False,allPassesRendered=False,device=False,XAPK=False)
    def test_exact(self): self.assertEqual(verify_row(self.row(),"test")["status"],"PASS_DEPTH_EXPLICIT_UNITY_DRAW")
    def test_clear(self):
        r=self.row();r["nonclearCases"]=[0,3];self.assertEqual(verify_row(r,"test")["status"],"INCONCLUSIVE_DEPTH_DRAW_RESPONSE")
    def test_nonresponsive(self):
        r=self.row();r["textureResponseCases"]=[0,2];self.assertEqual(verify_row(r,"test")["status"],"INCONCLUSIVE_DEPTH_DRAW_RESPONSE")
    def test_uncalibrated(self):
        r=self.row();r["calibrationPassed"]=1
        with self.assertRaises(ValueError): verify_row(r,"test")
    def test_extra(self):
        r=self.row();r["private"]="no"
        with self.assertRaises(ValueError): verify_row(r,"test")
    def test_runtime_claim(self):
        r=self.row();r["sourceRuntimeBindingVerified"]=True
        with self.assertRaises(ValueError): verify_row(r,"test")
    def test_pass(self):
        r=self.row();r["testedPasses"]=[2,2]
        with self.assertRaises(ValueError): verify_row(r,"test")
    def test_bounds(self):
        r=self.row();r["textureResponseCases"]=[5,2]
        with self.assertRaises(ValueError): verify_row(r,"test")
    def test_texture_slots(self):
        p={"m_NameIndices":[["_A",1],["_B",2]],"progVertex":{"m_CommonParameters":{}},
           "progFragment":{"m_CommonParameters":{"m_TextureParams":[{"m_Index":0,"m_NameIndex":1},{"m_Index":1,"m_NameIndex":2}]}}}
        self.assertEqual(texture_names(p),["_A","_B"])
        p["progFragment"]["m_CommonParameters"]["m_TextureParams"][1]["m_Index"]=0
        with self.assertRaises(ValueError): texture_names(p)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["prepare","verify"])
    for k in ("source","private","summary","canary","state","report"): p.add_argument("--"+k,type=Path)
    p.add_argument("--run",required=True)
    a=p.parse_args()
    try:
        report=prepare(a.source,a.private,a.summary,a.canary,a.run,a.state) if a.mode=="prepare" else verify(a.private,a.state,a.run)
    except Exception:
        report=dict(status="INCONCLUSIVE_DEPTH_DRAW_"+a.mode.upper(),production=False,device=False,XAPK=False)
        if a.mode=="verify":
            try:
                r=old.load(a.private/"draw-result.json",4096)
                if r.get("runId")==a.run and r.get("phase") in ("request","canary_import","depth_calibration","explicit_original_draw","cleanup","complete"):
                    report["phase"]=r["phase"]
            except Exception: pass
    a.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_DEPTH_DRAW "+json.dumps(report,sort_keys=True))
    return 0 if report["status"].startswith("PASS_") else 2
if __name__=="__main__": raise SystemExit(main())

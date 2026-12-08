"""Actual original Gradient active-key payload through authored Unity API and serialization.
No original code, original asset document, or private data in artifacts.
"""
import argparse,json,hashlib,math,re,unittest
from pathlib import Path
from scripts import gt_gradient_original_editor_import as original
from scripts import gt_gradient_original_import_boundary as boundary
from scripts import gt_gradient_texture_toolchain_preseed as tool
from scripts import gt_gradient_texture_pointer_matrix_pinned_toolchain as lock

need=boundary.need
NAMES=("first","second","third")
CODE=("Assets/Editor/GTGradientTextureNative.cs","Assets/GTTextureReferenceWitness.cs")
FLAGS="modeSupported created initialCounts initialMode initialRgb initialAlpha initialTimes reloaded reloadCounts reloadMode reloadRgb reloadAlpha reloadTimes evaluationExact evaluationFinite".split()
def read(p,n=1048576):return boundary.read(p,n)
def jread(p,n=1048576):return json.loads(read(p,n))
def write(p,b):
    with p.open("xb") as f:f.write(b)
def dump(p,o):write(p,(json.dumps(o,sort_keys=True,allow_nan=False)+"\n").encode())
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):b=read(p,8*1048576);return [len(b),sha(b)]

def entries(c):
    need(type(c) is dict and set(c)=={"identity","asset","script","keys"},"capture")
    keys=c["keys"];need(type(keys) is list and len(keys)==3 and all(type(x) is list and len(x)==3 for x in keys),"key_population")
    out=[]
    for row in keys:
        for k in row:
            e=original.entry(k)
            need(type(e["mode"]) is int and e["mode"] in (0,1,2),"mode")
            for t in ("ct","at"):
                a=e[t];need(2<=len(a)<=8 and all(type(x) is int and 0<=x<=65535 for x in a) and a==sorted(a),"time_extent")
            need(len(e["rgb"])==3*len(e["ct"]) and len(e["alpha"])==len(e["at"]),"key_extent")
            for v in e["rgb"]+e["alpha"]:boundary.fbits(v)
            out.append(e)
    return out

def stage(a):
    p=jread(a.prior);need(p["run"]==48069201001 and p["conclusion"]=="success" and p["independent_aggregate_pass"] and p["cleanup_pass"],"prior")
    e=entries(jread(a.capture,8*1048576));need(not a.project.exists() and not a.private.exists(),"fresh_stage")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True)
    a.private.mkdir(mode=0o700)
    write(a.project/CODE[0],read(a.editor));write(a.project/CODE[1],read(a.witness))
    write(a.project/"Packages/manifest.json",tool.MANIFEST)
    write(a.project/"ProjectSettings/ProjectVersion.txt",tool.VERSION)
    dump(a.private/"texture-query.json",dict(runId=a.run,entries=e))
    s=dict(run=a.run,capture=pin(a.capture),query=pin(a.private/"texture-query.json"),code={k:pin(a.project/k) for k in CODE})
    dump(a.private/"keys-state.json",s)
    print("GT_ORIGINAL_KEYS_ENGINE_STAGED=9")

def verify(a):
    s=jread(a.private/"keys-state.json");q=jread(a.private/"texture-query.json");need(s["run"]==q["runId"]==a.run,"run")
    need(s["capture"]==pin(a.capture) and s["query"]==pin(a.private/"texture-query.json") and q["entries"]==entries(jread(a.capture,8*1048576)),"source_pin")
    need(set(s["code"])==set(CODE) and all(pin(a.project/k)==v for k,v in s["code"].items()),"code_pin")
    need({p.relative_to(a.project).as_posix() for p in (a.project/"Assets").rglob("*.cs")}==set(CODE) and not any((a.project/"Assets").rglob("*.dll")),"isolation")
    need(read(a.project/"Packages/manifest.json")==tool.MANIFEST and lock.exact_lock(read(a.project/"Packages/packages-lock.json")),"toolchain")
    need(read(a.private/"editor-output-private").decode().strip()==a.run,"guard")
    r=jread(a.private/"gradient-keys-result.json")
    need(set(r)=={"runId","unityVersion","phase","exceptionKind","guard","isolated","queryExact","saved","reopened","complete","rows"} and r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2","result_schema")
    need(type(r["phase"]) is int and 0<=r["phase"]<=4 and type(r["exceptionKind"]) is int and 0<=r["exceptionKind"]<=5 and len(r["rows"])==9,"result_extent")
    for k in ("guard","isolated","queryExact","saved","reopened","complete"):need(type(r[k]) is bool,"result_flag")
    counts={k:0 for k in FLAGS};present=0
    for i,x in enumerate(r["rows"]):
        if x is None:continue
        need(set(x)=={"slot","phase",*FLAGS} and x["slot"]==i and type(x["phase"]) is int and 0<=x["phase"]<=2,"row_schema")
        need(all(type(x[k]) is bool for k in FLAGS),"row_flag")
        present+=1
        for k in FLAGS:counts[k]+=int(x[k])
    complete=bool(r["complete"] and r["phase"]==r["exceptionKind"]==0 and r["guard"] and r["isolated"] and r["queryExact"] and r["saved"] and r["reopened"] and present==9 and all(v==9 for v in counts.values()))
    saved=False; saved_counts={}
    if r["saved"]:
        asset=read(a.project/"Assets/GTGradientKeys.asset",8*1048576)
        m=boundary.HEADER.search(asset);need(m is not None,"saved_header")
        d=boundary.decode_asset(asset,int(m[1]))
        # The witness has three directly declared arrays, no original script.
        saved_counts=boundary.active_keys({"root":d},dict(root="root",fields=list(NAMES),entries=q["entries"]))
        saved=saved_counts["arrays"]==3 and all(v==9 for k,v in saved_counts.items() if k!="arrays")
    out=dict(scope="actual_original_active_gradient_keys_authored_engine_roundtrip",phase=r["phase"],exception_kind=r["exceptionKind"],rows_present=present,counts=counts,
             original_source_pins_exact=True,authored_code_pins_exact=True,pinned_toolchain_exact=True,engine_roundtrip_exact=complete,
             independent_saved_active_keys_exact=saved,saved_active_key_counts=saved_counts,evaluation_samples_per_gradient=17,
             original_managed_code_executed=False,original_gradient_asset_loaded=False,original_pointer_remapped=False,callback_safety_verified=False,production=False,device=False,XAPK=False)
    dump(a.out,out);print("GT_ORIGINAL_KEYS_ENGINE_CENSUS "+json.dumps(out,sort_keys=True))
    need(complete and saved,"keys_engine_incomplete")

class Controls(unittest.TestCase):
    def fixture(self):
        d=dict(m_NumColorKeys=2,m_NumAlphaKeys=2,m_Mode=0,ctime0=0,ctime1=65535,atime0=0,atime1=65535,key0=dict(r=0.0,g=0.25,b=1.0,a=0.0),key1=dict(r=1.0,g=0.5,b=0.0,a=1.0))
        return dict(identity={},asset={},script={},keys=[[dict(d) for i in range(3)] for j in range(3)])
    def test_nine(self):self.assertEqual(len(entries(self.fixture())),9)
    def test_missing(self):
        d=self.fixture();d["keys"].pop()
        with self.assertRaises(ValueError):entries(d)
    def test_mode(self):
        d=self.fixture();d["keys"][0][0]["m_Mode"]=9
        with self.assertRaises(ValueError):entries(d)
    def test_time(self):
        d=self.fixture();d["keys"][0][0]["ctime1"]=65536
        with self.assertRaises(ValueError):entries(d)
    def test_nonfinite(self):
        d=self.fixture();d["keys"][0][0]["key0"]=dict(r=float("nan"),g=0,b=0,a=0)
        with self.assertRaises(ValueError):entries(d)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("capture","prior","project","private","editor","witness","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_ORIGINAL_KEYS_ENGINE_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="stage":stage(a)
        else:verify(a)
    except Exception as e:
        c=str(e);print("GT_ORIGINAL_KEYS_ENGINE_INCONCLUSIVE="+(c if re.fullmatch(r"[a-z0-9_]{1,80}",c) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()

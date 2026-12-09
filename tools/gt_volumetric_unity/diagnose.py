"""Bounded independent A/B hybrid bundle diagnostics. Never export log lines."""
import argparse,json,re,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import read,sha,decode,need

CATS=("couldn't open include file","failed to open source file","redefinition","undeclared identifier",
      "no matching","shader error","compilation failed","failed to build assetbundle","building assetbundle failed",
      "not supported","internal error","out of memory","failed to write","packoffset","invalid semantic","entry point","other")
EXCEPTIONS=("","io","invalid_operation","argument","build_failed","other")
BOOL_FIELDS=("guardVerified","androidVulkanOnly","assetsRemoved","sourceUnchanged","buildCalled","buildReturned",
             "manifestPresent","bundleExists","shaderErrorChecked","shaderHasError","bundleBuilt","gamePlayerBuilt")
COUNT_FIELDS=("passCount","compilerErrors","initialCompilerErrors","bundleBytes")
STR_FIELDS=("runId","arm","unityVersion","phase","sourceSha256","bundleSha256","exceptionCategory")
FIELDS=set(BOOL_FIELDS+COUNT_FIELDS+STR_FIELDS+("errorCounts",))

def editor_contract(r,arm,run):
    need(type(r) is dict and set(r)==FIELDS,"schema")
    need(r["runId"]==run and r["arm"]==arm and r["unityVersion"]=="2021.3.45f2","identity")
    need(all(type(r[k]) is bool for k in BOOL_FIELDS),"bool")
    need(r["guardVerified"] and r["androidVulkanOnly"] and r["assetsRemoved"] and not r["gamePlayerBuilt"],"guard")
    need(all(type(r[k]) is int for k in COUNT_FIELDS),"integer")
    need(0<=r["passCount"]<=128 and all(-1<=r[k]<=1000000 for k in COUNT_FIELDS[1:3]) and
         0<=r["bundleBytes"]<=128*1024**2,"count_bound")
    need(r["phase"] in ("not_started","source","import","bundle","complete") and r["exceptionCategory"] in EXCEPTIONS,"category")
    need(type(r["errorCounts"]) is list and len(r["errorCounts"])==len(CATS) and
         all(type(n) is int and 0<=n<=1000000 for n in r["errorCounts"]),"log_counts")
    for k in ("sourceSha256","bundleSha256"):
        need(type(r[k]) is str and (r[k]=="" or re.fullmatch("[0-9a-f]{64}",r[k]) is not None),"digest")
    need(not r["buildReturned"] or r["buildCalled"],"build_order")
    need(not r["manifestPresent"] or r["buildReturned"],"manifest_order")
    need(r["bundleExists"] or r["bundleBytes"]==0,"file")
    need(r["bundleBuilt"]==(r["phase"]=="complete"),"phase")
    if r["bundleBuilt"]:
        need(r["buildReturned"] and r["manifestPresent"] and r["bundleExists"] and r["bundleBytes"]>0 and
             r["shaderErrorChecked"] and not r["shaderHasError"] and r["compilerErrors"]==0 and
             r["sourceUnchanged"] and r["passCount"]==13,"built")
    return r

def classify_log(raw):
    # Match only fixed vocabularies inside the probe interval. These line
    # counts are not distinct compiler errors or a confirmed causal finding.
    lines=raw.decode("utf-8","replace").splitlines()
    begins=[i for i,x in enumerate(lines) if x.strip()=="GT_DIAG_PRIVATE_ARM_BEGIN"]
    ends=[i for i,x in enumerate(lines) if x.strip()=="GT_DIAG_PRIVATE_ARM_END"]
    bounded=len(begins)==len(ends)==1 and begins[0]<ends[0]
    counts=[0]*len(CATS)
    if bounded:
        for x in lines[begins[0]+1:ends[0]]:
            s=x.lower()
            matches=[i for i,k in enumerate(CATS[:-1]) if k in s]
            if matches:counts[matches[0]]+=1
            elif re.search(r"\b(?:error|exception|failed)\b",s):counts[-1]+=1
    return dict(interval_admitted=bounded,category_line_counts=counts)

def observe(a):
    need(re.fullmatch("[0-9]+-[0-9]+-[0-9a-f]{40}",a.run) is not None,"run")
    need(read(a.private/"editor-output-private",128).decode().strip()==a.run,"marker")
    exitcode=read(a.private/"editor-exit-code",32).decode().strip()
    need(exitcode in ("0","1","2"),"exit")
    r=editor_contract(json.loads(read(a.private/"diagnostic-private.json",16384)),a.arm,a.run)
    saved=json.loads(read(a.private/"source-digests-private.json",4096))
    need(saved["run"]==a.run and saved["arm"]==a.arm,"staged")
    need(sha(a.private/"input-private.shader",4*1024**2)==saved["digest"]==r["sourceSha256"],"source")
    need(not any((a.project/"Assets").rglob("*.shader")) and not any((a.project/"Assets").rglob("*.mat")),"assets_cleanup")
    logs=classify_log(read(a.private/"editor.log",32*1024**2))
    d=None;failed=False
    if r["bundleBuilt"]:
        bundle=a.private/"bundle/gtprobe"
        need(sha(bundle,128*1024**2)==r["bundleSha256"] and bundle.stat().st_size==r["bundleBytes"],"bundle")
        try:d=decode(bundle,"Hidden/BilateralBlur",13,12,a.decoder,a.private)
        except Exception:failed=True
    accepted=bool(d and d["all_passes_have_both_stages"] and all(x>0 for x in d["selected_zero_keyword_stage_routes"])
                  and d["selected_unique_modules"]>0 and d["selected_unique_modules"]==d["selected_vulkan11_valid_modules"])
    need((exitcode=="0")==r["bundleBuilt"],"exit_bundle")
    return dict(status="OBSERVED_VOLUMETRIC_HYBRID_DIAGNOSIS",run=a.run,arm=a.arm,unity=True,android_vulkan_only=True,
        source_digest_matched=True,guard_verified=True,private_assets_removed=True,editor_exit=int(exitcode),
        phase=r["phase"],pass_count=r["passCount"],initial_compiler_errors=r["initialCompilerErrors"],
        compiler_errors=r["compilerErrors"],build_called=r["buildCalled"],build_returned=r["buildReturned"],
        manifest_present=r["manifestPresent"],bundle_exists=r["bundleExists"],bundle_bytes=r["bundleBytes"],
        shader_error_checked=r["shaderErrorChecked"],shader_has_error=r["shaderHasError"],source_unchanged=r["sourceUnchanged"],
        editor_bundle_built=r["bundleBuilt"],exception_category=r["exceptionCategory"],category_columns=list(CATS),
        editor_error_counts=r["errorCounts"],private_log_diagnostic=logs,decoded=d,decode_failed=failed,accepted=accepted,
        causal_failure_confirmed=False,original_numeric_visual_verified=False,runtime_parameter_semantics_verified=False,
        private_names_or_payload_exported=False,production=False,device=False,XAPK=False)

def compare(rows,run):
    need(len(rows)==2 and {r["arm"] for r in rows}=={"vendor","hybrid"},"arm_population")
    need(all(r["status"]=="OBSERVED_VOLUMETRIC_HYBRID_DIAGNOSIS" and r["run"]==run and r["guard_verified"] and
             r["source_digest_matched"] and r["private_assets_removed"] for r in rows),"same_run")
    by={r["arm"]:r for r in rows}
    v,h=(by[k] for k in ("vendor","hybrid"))
    kind={(False,False):"both_unaccepted",(True,False):"vendor_only_accepted",
          (False,True):"hybrid_only_accepted",(True,True):"both_accepted"}[(v["accepted"],h["accepted"])]
    return dict(status="OBSERVED_VOLUMETRIC_HYBRID_AB",comparison=kind,run=run,arms=[v,h],
        separate_editor_projects=True,causal_failure_confirmed=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self):
        r={k:False for k in BOOL_FIELDS}
        r.update({k:0 for k in COUNT_FIELDS});r.update({k:"" for k in STR_FIELDS})
        r.update(runId="run",arm="hybrid",unityVersion="2021.3.45f2",phase="bundle",guardVerified=True,
                 androidVulkanOnly=True,assetsRemoved=True,passCount=13,buildCalled=True,buildReturned=True,
                 sourceSha256="a"*64,errorCounts=[0]*len(CATS),shaderErrorChecked=True,sourceUnchanged=True)
        return r
    def test_null_manifest(self):self.assertFalse(editor_contract(self.fixture(),"hybrid","run")["manifestPresent"])
    def test_manifest_order(self):
        r=self.fixture();r.update(buildReturned=False,manifestPresent=True)
        with self.assertRaises(ValueError):editor_contract(r,"hybrid","run")
    def test_wrong_arm(self):
        with self.assertRaises(ValueError):editor_contract(self.fixture(),"vendor","run")
    def test_extra_private_field(self):
        r=self.fixture();r["raw"]="private"
        with self.assertRaises(ValueError):editor_contract(r,"hybrid","run")
    def test_false_success(self):
        r=self.fixture();r.update(bundleBuilt=True,phase="complete")
        with self.assertRaises(ValueError):editor_contract(r,"hybrid","run")
    def test_fixed_log(self):
        s=b"error outside\nGT_DIAG_PRIVATE_ARM_BEGIN\nShader error private-name\nfailed to write other\nunknown exception\nGT_DIAG_PRIVATE_ARM_END\n"
        q=classify_log(s);self.assertTrue(q["interval_admitted"]);self.assertEqual(sum(q["category_line_counts"]),3)
    def test_unbounded_log(self):self.assertFalse(classify_log(b"error\n")["interval_admitted"])
    def test_compare(self):
        rows=[dict(arm=x,status="OBSERVED_VOLUMETRIC_HYBRID_DIAGNOSIS",run="run",guard_verified=True,
                   source_digest_matched=True,private_assets_removed=True,accepted=x=="vendor") for x in ("vendor","hybrid")]
        self.assertEqual(compare(rows,"run")["comparison"],"vendor_only_accepted")
        with self.assertRaises(ValueError):compare(rows,"other")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--compare",action="store_true")
    for k in ("private","project","decoder","output","artifacts"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("vendor","hybrid"));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_VOLUMETRIC_DIAG_CONTROLS_PASS="+str(r.testsRun));return
    try:
        q=compare([json.loads(read(x,65536)) for x in a.artifacts.rglob("diagnosis.json")],a.run) if a.compare else observe(a)
    except Exception:q=dict(status="INCONCLUSIVE_VOLUMETRIC_HYBRID_DIAGNOSIS",production=False,device=False,XAPK=False,private_names_or_payload_exported=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_VOLUMETRIC_DIAG "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

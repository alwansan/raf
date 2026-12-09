"""Isolated one-kernel public histogram candidate, keeping the proven gather body.

The original source has one kernel; the authenticated public source has two.
Disable only the additional kernel pragma, not the function body or gather code.
Use a strictly authored GUID for import calibration; never claim original GUID.
"""
import argparse
import json
import re
import tempfile
import unittest
from pathlib import Path
from tools.gt_postfx_histogram_android_bundle import audit as b
from tools.gt_postfx_vendor_android_bundle.audit import need,sha,write,record
from scripts.gt_zip2_payloads import safe

GUID="c11bc1c08ec04970a70c2fa2f9e99e41"
DIRECTIVE=b"#pragma kernel KEyeHistogramClear"
META=("fileFormatVersion: 2\nguid: "+GUID+"\nComputeShaderImporter:\n  externalObjects: {}\n  currentAPIMask: 4\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()
PATTERN=rb"(?m)^#pragma kernel (\w+)[ \t]*\r?$"

def one_entry(source):
    need(re.findall(PATTERN,source)==[b"KEyeHistogram",b"KEyeHistogramClear"],"source_kernel_order")
    need(source.count(DIRECTIVE)==1,"clear_pragma_count")
    candidate=source.replace(DIRECTIVE,b"// "+DIRECTIVE,1)
    need(re.findall(PATTERN,candidate)==[b"KEyeHistogram"],"one_kernel_source")
    need(candidate.replace(b"// "+DIRECTIVE,DIRECTIVE,1)==source,"source_delta")
    return candidate

def stage(a):
    # Reuse the authenticated two-kernel stage, then edit only the disposable copy.
    b.stage(a)
    packet_path=a.private/"input.json"
    packet=json.loads(packet_path.read_text())
    need(packet["runId"]==a.run_id and len(packet["files"])==17,"base_packet")
    source=a.project/b.DEST;editor=a.project/"Assets/Editor/PostfxHistogramBundle.cs"
    for p in (source,editor,packet_path):safe(p)
    before=source.read_bytes()
    need(sha(before)==packet["computeSha256"],"base_source_sha")
    candidate=one_entry(before)
    source.write_bytes(candidate)
    editor.write_bytes((Path(__file__).parent/"PostfxHistogramBundle.cs").read_bytes())
    meta=Path(str(source)+".meta")
    need(not meta.exists(),"fresh_meta");write(meta,META)
    packet["baseComputeSha256"]=sha(before)
    packet["computeSha256"]=sha(candidate);packet["metaSha256"]=sha(META)
    packet["files"]=[record(a.project/x["path"],a.project,(a.project/x["path"]).read_bytes()) for x in packet["files"]]
    packet["files"].append(record(meta,a.project,META))
    need(len(packet["files"])==18 and source.read_bytes()==candidate and meta.read_bytes()==META,"stage_count")
    packet_path.write_text(json.dumps(packet,sort_keys=True))
    print("GT_HISTOGRAM_SINGLE_STAGE_PASS kernels=1 files=18 authoredGUID=true pragmaOnly=true")

def route(tree):
    need(tree.get("m_Name")=="EyeHistogram","compute_name")
    vs=tree.get("variants");need(type(vs) is list and len(vs)==1,"variant_count")
    ks=vs[0].get("kernels");need(type(ks) is list and len(ks)==1,"kernel_count")
    k=ks[0];need(k.get("name")=="KEyeHistogram","kernel_name")
    need(k.get("globalKeywords")==[] and k.get("localKeywords")==[],"kernel_keywords")
    vm=k.get("variantMap")
    need(type(vm) is list and len(vm)==1 and isinstance(vm[0],(tuple,list)) and len(vm[0])==2 and type(vm[0][1]) is dict,"kernel_variant")
    e=vm[0][1];need(e.get("threadGroupSize")==[16,16,1],"kernel_group")
    return e

def verify(a):
    q=dict(status="INCONCLUSIVE_POSTFX_HISTOGRAM_SINGLE_KERNEL",original_guid_verified=False,original_runtime_verified=False,
           original_program_equivalence=False,device=False,production=False,XAPK=False)
    try:
        inp=json.loads((a.private/"input.json").read_text())
        need(inp["runId"]==a.run_id and len(inp["files"])==18,"run_id")
        for f in inp["files"]:
            p=a.project/f["path"];safe(p);need(sha(p.read_bytes())==f["sha256"],"stage_bytes")
        q["staged_files_unchanged"]=18
        s=(a.project/b.DEST).read_bytes()
        need(re.findall(PATTERN,s)==[b"KEyeHistogram"] and s.count(b"// "+DIRECTIVE)==1,"source_kernel_order")
        need(sha(s.replace(b"// "+DIRECTIVE,DIRECTIVE,1))==inp["baseComputeSha256"],"source_delta")
        q["pragma_only_source_delta"]=True
        need((a.private/"editor-output-private").read_text().strip()==a.run_id,"editor_guard")
        child=(a.private/"editor-exit-code").read_text().strip();q["editor_child_exit"]=int(child)
        err=0
        for n in ("editor.log","editor-stdout.log"):
            p=a.private/n;need(p.is_file() and p.stat().st_size<128*1024*1024,"editor_log")
            err+=sum(bool(re.search(r"(?:Compute shader error|Shader error in|GLSL compilation failed|Internal error compiling shader|error compiling shader|error CS[0-9]{4})",x,re.I)) for x in p.read_text(errors="replace").splitlines())
        q["log_error_lines"]=err
        r=json.loads((a.project/"ProbeResults/editor.json").read_text())
        q["editor_phase"]=r.get("phase","missing")
        for k in ("preErrors","postErrors","kernelsBefore","kernelsAfter","resourceBefore","resourceAfter","authoredIdentityBefore","authoredIdentityAfter"):q[k]=r[k]
        need(child=="0" and err==0 and r["runId"]==a.run_id and r["phase"]=="complete" and r["androidVulkanOnly"] and r["bundleBuilt"],"editor_result")
        need(r["preErrors"]==r["postErrors"]==0 and r["kernelsBefore"]==r["kernelsAfter"]==1 and r["resourceBefore"] is True and r["resourceAfter"] is True,"editor_identity")
        need(r["authoredIdentityBefore"] is True and r["authoredIdentityAfter"] is True and (a.project/(b.DEST+".meta")).read_bytes()==META,"authored_identity")
        p=a.project/"ProbeResults/Private/histogram";safe(p);need(0<p.stat().st_size<=64*1024*1024 and r["bundleBytes"]==p.stat().st_size,"bundle_extent")
        import UnityPy
        objs=[o for o in UnityPy.load(str(p)).objects if o.type.name=="ComputeShader"];need(len(objs)==1,"class72_count")
        entry=route(objs[0].read_typetree())
        with tempfile.TemporaryDirectory() as t:
            hits=[]
            for raw in b.leaves(entry):hits+=b.decode(raw,a.decoder,Path(t),[16,16,1])
        need(len(hits)==1,"module_count")
        prior=json.loads(a.prior.read_text())
        need(prior["run"]==48245809045 and prior["conclusion"]=="success" and prior["observed"]["original_vendor_exact_cases"]==4,"prior")
        pin=prior["android_bundle"]["vulkan_modules"][0]
        exact=(hits[0]["sha256"],hits[0]["bytes"],hits[0]["group"])==(pin["sha256"],pin["bytes"],pin["group"])
        q.update(bundle_bytes=p.stat().st_size,serialized_class72=1,serialized_kernels=1,vulkan_module=hits[0],gather_module_exact=exact,authored_local_file_id=7200000,
                 source_numeric_prior_run=48245809045,source_numeric_prior_exact_cases=4)
        need(exact,"gather_module_drift")
        q["status"]="OBSERVED_POSTFX_HISTOGRAM_SINGLE_KERNEL_EXACT_GATHER"
    except Exception as e:
        allowed={"run_id","stage_bytes","source_kernel_order","source_delta","editor_guard","editor_log","editor_result","editor_identity","authored_identity","bundle_extent","class72_count","compute_name","variant_count","kernel_count","kernel_name","kernel_keywords","kernel_variant","kernel_group","serialized_depth","serialized_extent","serialized_fields","module_count","prior","gather_module_drift"}
        q["failure"]=str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__
    write(a.out,json.dumps(q,sort_keys=True).encode())
    print("GT_HISTOGRAM_SINGLE_KERNEL "+json.dumps(q,sort_keys=True))
    return 0 if q["status"]=="OBSERVED_POSTFX_HISTOGRAM_SINGLE_KERNEL_EXACT_GATHER" else 2

class Controls(unittest.TestCase):
    def test_minimal_delta(self):
        x=b"#pragma kernel KEyeHistogram\nvoid Gather(){}\n#pragma kernel KEyeHistogramClear\nvoid Clear(){}\n"
        self.assertEqual(one_entry(x),x.replace(DIRECTIVE,b"// "+DIRECTIVE))
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"source_kernel_order"):one_entry(b"#pragma kernel KEyeHistogram\n")
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"source_kernel_order"):one_entry(b"#pragma kernel KEyeHistogram\n"+DIRECTIVE+b"\n"+DIRECTIVE+b"\n")
    def test_reversed(self):
        with self.assertRaisesRegex(ValueError,"source_kernel_order"):one_entry(DIRECTIVE+b"\n#pragma kernel KEyeHistogram\n")
    def fixture(self):return dict(m_Name="EyeHistogram",variants=[dict(kernels=[dict(name="KEyeHistogram",globalKeywords=[],localKeywords=[],variantMap=[["",dict(threadGroupSize=[16,16,1])]])])])
    def test_route(self):self.assertEqual(route(self.fixture())["threadGroupSize"],[16,16,1])
    def test_extra_kernel(self):
        t=self.fixture();t["variants"][0]["kernels"].append(dict(name="KEyeHistogramClear"))
        with self.assertRaisesRegex(ValueError,"kernel_count"):route(t)
    def test_group(self):
        t=self.fixture();t["variants"][0]["kernels"][0]["variantMap"][0][1]["threadGroupSize"]=[16,1,1]
        with self.assertRaisesRegex(ValueError,"kernel_group"):route(t)
    def test_wrong_kernel(self):
        t=self.fixture();t["variants"][0]["kernels"][0]["name"]="KEyeHistogramClear"
        with self.assertRaisesRegex(ValueError,"kernel_name"):route(t)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify","selftest"))
    for k in ("project","private","out","decoder","prior"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_HISTOGRAM_SINGLE_KERNEL_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    if a.mode=="stage":
        try:stage(a);return 0
        except Exception as e:print("GT_HISTOGRAM_SINGLE_STAGE_INCONCLUSIVE="+type(e).__name__);return 2
    return verify(a)
if __name__=="__main__":raise SystemExit(main())

"""Strict aggregate-only verifier of source-free template/push invocation fixture."""
import argparse,json,re,unittest
from pathlib import Path
NAMES=["vkCreateDescriptorUpdateTemplate","vkCreateDescriptorUpdateTemplateKHR","vkUpdateDescriptorSetWithTemplate","vkUpdateDescriptorSetWithTemplateKHR","vkDestroyDescriptorUpdateTemplate","vkDestroyDescriptorUpdateTemplateKHR","vkCmdPushDescriptorSetKHR","vkCmdPushDescriptorSetWithTemplateKHR"]
MODES=("calls","lookup","disabled")
EXPECTED=(2,1,1,1,1,2,1,1)
def need(ok,why):
    if not ok:raise ValueError(why)
def parse(raw,mode):
    need(mode in MODES and 0<len(raw)<=8192 and raw.endswith("\n"),"extent")
    lines=raw.splitlines()
    need(len(lines)==len(NAMES)+2 and lines[0]=="GT_SH_TEMPLATE_INVOCATION_V1" and lines[-1]=="END 1","boundary")
    rows={}
    for j,(name,line) in enumerate(zip(NAMES,lines[1:-1],strict=True)):
        m=re.fullmatch(r"(vk[A-Za-z0-9]+) ([0-9]{1,10}) ([0-9]{1,10}) ([0-9]{1,10}) ([0-9]{1,10}) ([0-9]{1,10}) ([0-9]{1,10})",line)
        need(m is not None and m[1]==name,"schema")
        q,a,c,r,s,b=map(int,m.groups()[1:])
        need(all(x<=2147483647 for x in (q,a,c,r,s,b)) and a<=q,"count_partition")
        target=EXPECTED[j] if mode=="calls" else 0
        need(c==r==target and b==0 and s==(target if j<2 else 0),"invocation_partition")
        rows[name]=dict(lookups=q,available_lookups=a,invocations=c,returned=r,successful_create=s,missing_downstream=b)
    # Explicit fixture procedure availability is separately validated by the native fixture.
    # Loader query traffic is deliberately not assumed to equal application query count.
    return rows
def build(mode):
    return "GT_SH_TEMPLATE_INVOCATION_V1\n"+"".join(f"{n} 4 3 {c} {c} {c if j<2 else 0} 0\n" for j,n in enumerate(NAMES) for c in [EXPECTED[j] if mode=="calls" else 0])+"END 1\n"
class Controls(unittest.TestCase):
    def test_calls(self):self.assertEqual(sum(x["invocations"] for x in parse(build("calls"),"calls").values()),10)
    def test_lookup(self):self.assertEqual(sum(x["invocations"] for x in parse(build("lookup"),"lookup").values()),0)
    def test_disabled(self):self.assertEqual(sum(x["invocations"] for x in parse(build("disabled"),"disabled").values()),0)
    def test_lookup_not_invocation(self):self.assertEqual(parse(build("lookup"),"lookup")[NAMES[2]]["lookups"],4)
    def reject(self,raw,mode="calls"):
        with self.assertRaises(ValueError):parse(raw,mode)
    def test_missing_end(self):self.reject(build("calls").replace("END 1\n",""))
    def test_duplicate(self):self.reject(build("calls").replace(NAMES[1]+" ",NAMES[0]+" "))
    def test_extra(self):self.reject(build("calls").replace("END 1\n","RAW_HANDLE 1\nEND 1\n"))
    def test_alias_double(self):self.reject(build("calls").replace(NAMES[3]+" 4 3 1 1 0 0",NAMES[3]+" 4 3 2 2 0 0"))
    def test_missing_forward(self):self.reject(build("calls").replace(NAMES[2]+" 4 3 1 1 0 0",NAMES[2]+" 4 3 1 0 0 1"))
    def test_create_error(self):self.reject(build("calls").replace(NAMES[0]+" 4 3 2 2 2 0",NAMES[0]+" 4 3 2 2 1 0"))
    def test_query_partition(self):self.reject(build("calls").replace(" 4 3 "," 1 3 ",1))
    def test_void_success(self):self.reject(build("calls").replace(NAMES[7]+" 4 3 1 1 0 0",NAMES[7]+" 4 3 1 1 1 0"))
    def test_lookup_contamination(self):self.reject(build("calls"),"lookup")
    def test_disabled_contamination(self):self.reject(build("calls"),"disabled")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--root",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_TEMPLATE_INVOCATION_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    result={}
    for mode in MODES:
        for arm in ("baseline","observed"):
            log=a.root/(mode+"-"+arm+".log")
            need(log.is_file() and not log.is_symlink() and log.stat().st_size<=8192,"fixture_log")
            need(log.read_text().splitlines()==["GT_SH_TEMPLATE_FIXTURE_MODE="+mode,"GT_SH_TEMPLATE_CPU_VULKAN_PASS=1"],"fixture_result")
        raw=a.root/(mode+".tsv")
        need(raw.is_file() and not raw.is_symlink() and raw.stat().st_size<=8192,"count_file")
        result[mode]=parse(raw.read_text(encoding="ascii"),mode)
    q=dict(scope="authored_cpu_vulkan_template_push_invocation_only",modes=result,exact_invocations=sum(x["invocations"] for x in result["calls"].values()),baseline_and_observed_completed=6,core_khr_alias_counts_verified=True,lookup_only_zero_calls=True,disabled_push_procs_rejected=True,query_counts_are_invocation_counts=False,descriptor_values_verified=False,shader_pixels_verified=False,original_binding_verified=False,original_source_acquired=False,complete_api_coverage_verified=False,production=False,device=False,XAPK=False)
    with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SH_TEMPLATE_INVOCATION "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()

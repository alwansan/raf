"""Strict separate template counter schema; no descriptor data."""
import argparse,json,re,unittest
NAMES=["vkCreateDescriptorUpdateTemplate","vkCreateDescriptorUpdateTemplateKHR","vkUpdateDescriptorSetWithTemplate","vkUpdateDescriptorSetWithTemplateKHR","vkDestroyDescriptorUpdateTemplate","vkDestroyDescriptorUpdateTemplateKHR","vkCmdPushDescriptorSetKHR","vkCmdPushDescriptorSetWithTemplateKHR"]
def need(x,m):
    if not x:raise ValueError(m)
def parse(raw):
    need(0<len(raw)<=8192 and raw.endswith("\n"),"extent")
    lines=raw.splitlines()
    need(len(lines)==10 and lines[0]=="GT_SH_TEMPLATE_INVOCATION_V1" and lines[-1]=="END 1","boundary")
    rows={}
    for i,(name,line) in enumerate(zip(NAMES,lines[1:-1],strict=True)):
        need(re.fullmatch(r"(vk[A-Za-z0-9]+)( [0-9]{1,10}){6}",line) is not None and line.split()[0]==name,"schema")
        q,a,c,r,s,b=map(int,line.split()[1:])
        need(all(x<=2147483647 for x in (q,a,c,r,s,b)) and a<=q and r<=c and b==0 and s<=r and (i<2 or s==0),"partition")
        rows[name]=dict(lookups=q,available_lookups=a,invocations=c,returned=r,successful_create=s,missing_downstream=b)
    return rows
def result(rows):
    need(set(rows)==set(NAMES),"population")
    return dict(scope="original_derived_isolated_ninth_capture_template_prefix_counts_only",entry_points=rows,invocations=sum(x["invocations"] for x in rows.values()),returns=sum(x["returned"] for x in rows.values()),in_flight_at_snapshot=sum(x["invocations"]-x["returned"] for x in rows.values()),gdpa_lookups_only=True,query_counts_are_invocation_counts=False,zero_counts_prove_absence=False,atomic_with_core_prefix=False,per_draw_attribution_verified=False,original_runtime_descriptor_values_verified=False,original_binding_verified=False,mapped_memory_bytes_read=False,complete_api_coverage_verified=False,production=False,device=False,XAPK=False)
def synthetic(row="1 1 0 0 0 0"):
    return "GT_SH_TEMPLATE_INVOCATION_V1\n"+"".join(n+" "+row+"\n" for n in NAMES)+"END 1\n"
class Controls(unittest.TestCase):
    def test_lookup(self):self.assertEqual(result(parse(synthetic()))["invocations"],0)
    def test_inflight(self):self.assertEqual(result(parse(synthetic("1 1 2 1 0 0")))["in_flight_at_snapshot"],8)
    def test_no_lookup_call(self):self.assertEqual(result(parse(synthetic("0 0 1 1 0 0")))["invocations"],8)
    def reject(self,s):
        with self.assertRaises(ValueError):parse(s)
    def test_bad_order(self):self.reject(synthetic().replace(NAMES[1],NAMES[0]))
    def test_extra(self):self.reject(synthetic().replace("END 1","RAW_HANDLE 1\nEND 1"))
    def test_truncation(self):self.reject(synthetic()[:-1])
    def test_missing_downstream(self):self.reject(synthetic("1 1 1 0 0 1"))
    def test_return_overflow(self):self.reject(synthetic("1 1 1 2 0 0"))
    def test_query_partition(self):self.reject(synthetic("1 2 0 0 0 0"))
    def test_void_success(self):self.reject(synthetic("1 1 1 1 1 0"))
    def test_count_overflow(self):self.reject(synthetic("2147483648 1 0 0 0 0"))
    def test_zero_not_absence(self):self.assertFalse(result(parse(synthetic("0 0 0 0 0 0")))["zero_counts_prove_absence"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");a=p.parse_args()
    if not a.selftest:p.error("only selftest until original prefix integration")
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_SH_LIVE_TEMPLATE_PREFIX_CONTROLS_PASS="+str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)

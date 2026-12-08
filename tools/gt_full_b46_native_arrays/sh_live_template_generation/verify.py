"""Fixed aggregate generation census. Same template lock, no payload or handle output."""
import argparse,json,re,unittest
from pathlib import Path
NAMES=["CREATE","ORDINARY","PUSH","OTHER","ORDINARY_ELIGIBLE","ORDINARY_LAYOUT_UNKNOWN","ORDINARY_LAYOUT_UNSUPPORTED","ORDINARY_ENTRY_UNSUPPORTED","ENTRY_ROWS","ELEMENTS","ENTRY_UBO","ENTRY_DYNAMIC_UBO","ENTRY_STORAGE","ENTRY_DYNAMIC_STORAGE","ENTRY_OTHER","ENTRY_ARRAY","ENTRY_NONZERO_OFFSET","ENTRY_NONZERO_STRIDE","UPDATE","UPDATE_SAME_GENERATION","UPDATE_DIFFERENT_GENERATION","UPDATE_TEMPLATE_UNKNOWN","UPDATE_SET_UNKNOWN","UPDATE_TEMPLATE_UNSUPPORTED","DESTROY","DESTROY_KNOWN","DESTROY_UNKNOWN","LIVE_TEMPLATES","LIVE_LAYOUTS","LIVE_SETS","LIVE_POOLS","CORE_CREATE","KHR_CREATE","CORE_UPDATE","KHR_UPDATE","CORE_DESTROY","KHR_DESTROY","PUSH_TEMPLATE_CALLS","ERROR"]
def need(x,m):
    if not x:raise ValueError(m)
def parse(raw):
    ls=raw.splitlines();need(0<len(raw)<=8192 and raw.endswith("\n") and len(ls)==len(NAMES)+2 and ls[0]=="GT_SH_TEMPLATE_GENERATION_V1" and ls[-1]=="END 1","boundary")
    q={}
    for k,l in zip(NAMES,ls[1:-1],strict=True):
        need(re.fullmatch(k+r" [0-9]{1,10}",l) is not None,"schema");q[k]=int(l.split()[1]);need(q[k]<=2147483647,"count")
    need(q["ERROR"]==0,"observer_error")
    def part(total,*parts):need(q[total]==sum(q[k] for k in parts),"partition_"+total.lower())
    part("CREATE","ORDINARY","PUSH","OTHER");part("CREATE","CORE_CREATE","KHR_CREATE")
    part("ORDINARY","ORDINARY_ELIGIBLE","ORDINARY_LAYOUT_UNKNOWN","ORDINARY_LAYOUT_UNSUPPORTED","ORDINARY_ENTRY_UNSUPPORTED")
    part("ENTRY_ROWS","ENTRY_UBO","ENTRY_DYNAMIC_UBO","ENTRY_STORAGE","ENTRY_DYNAMIC_STORAGE","ENTRY_OTHER")
    need(max(q["ENTRY_ARRAY"],q["ENTRY_NONZERO_OFFSET"],q["ENTRY_NONZERO_STRIDE"])<=q["ENTRY_ROWS"],"entry_bounds")
    part("UPDATE","CORE_UPDATE","KHR_UPDATE");part("UPDATE","UPDATE_SAME_GENERATION","UPDATE_DIFFERENT_GENERATION","UPDATE_TEMPLATE_UNKNOWN","UPDATE_SET_UNKNOWN","UPDATE_TEMPLATE_UNSUPPORTED")
    part("DESTROY","CORE_DESTROY","KHR_DESTROY");part("DESTROY","DESTROY_KNOWN","DESTROY_UNKNOWN")
    need(q["CREATE"]-q["DESTROY_KNOWN"]==q["LIVE_TEMPLATES"],"live_generations")
    need(max(q[k] for k in ("LIVE_TEMPLATES","LIVE_LAYOUTS","LIVE_SETS","LIVE_POOLS"))<=32768,"live_bound")
    return q
def report(q,scope):
    return dict(scope=scope,metrics=q,metric_count=len(NAMES),same_generation_only_not_structural_compatibility=True,consecutive_binding_rollover_not_admitted=True,unsupported_or_unknown_not_vulkan_error=True,zero_counts_prove_absence=False,descriptor_payload_read=False,mapped_memory_bytes_read=False,original_identifiers_exported=False,original_payload_exported=False,per_draw_attribution_verified=False,original_binding_verified=False,complete_api_coverage_verified=False,full_lifetime_census_verified=False,production=False,device=False,XAPK=False)
def text(q):return "GT_SH_TEMPLATE_GENERATION_V1\n"+"".join(k+" "+str(q.get(k,0))+"\n" for k in NAMES)+"END 1\n"
def authored(q):
    exact=dict(CREATE=7,ORDINARY=4,PUSH=3,OTHER=0,ORDINARY_ELIGIBLE=4,ORDINARY_LAYOUT_UNKNOWN=0,ORDINARY_LAYOUT_UNSUPPORTED=0,ORDINARY_ENTRY_UNSUPPORTED=0,ENTRY_ROWS=14,ELEMENTS=21,ENTRY_UBO=14,ENTRY_ARRAY=7,ENTRY_NONZERO_OFFSET=14,ENTRY_NONZERO_STRIDE=14,UPDATE=4,UPDATE_SAME_GENERATION=4,DESTROY=7,DESTROY_KNOWN=7,CORE_CREATE=5,KHR_CREATE=2,CORE_UPDATE=2,KHR_UPDATE=2,CORE_DESTROY=5,KHR_DESTROY=2,PUSH_TEMPLATE_CALLS=3)
    need(q=={k:exact.get(k,0) for k in NAMES},"authored_exact")
def join(q,t):
    r=t["entry_points"]
    for name,key,field in (("vkCreateDescriptorUpdateTemplate","CORE_CREATE","successful_create"),("vkCreateDescriptorUpdateTemplateKHR","KHR_CREATE","successful_create"),("vkUpdateDescriptorSetWithTemplate","CORE_UPDATE","returned"),("vkUpdateDescriptorSetWithTemplateKHR","KHR_UPDATE","returned"),("vkDestroyDescriptorUpdateTemplate","CORE_DESTROY","returned"),("vkDestroyDescriptorUpdateTemplateKHR","KHR_DESTROY","returned"),("vkCmdPushDescriptorSetWithTemplateKHR","PUSH_TEMPLATE_CALLS","returned")):
        need(q[key]==r[name][field],"same_lock_"+key.lower())
    need(t["core_prefix_revalidated_exact"] and t["validated_captured_stages"]==18,"core_prefix")
class Controls(unittest.TestCase):
    def test_zero(self):self.assertEqual(parse(text({}))["CREATE"],0)
    def test_reused(self):
        q=dict(CREATE=3,ORDINARY=3,ORDINARY_ELIGIBLE=3,CORE_CREATE=3,DESTROY=2,DESTROY_KNOWN=2,CORE_DESTROY=2,LIVE_TEMPLATES=1)
        self.assertEqual(parse(text(q))["LIVE_TEMPLATES"],1)
    def test_unknown(self):
        q=dict(UPDATE=1,KHR_UPDATE=1,UPDATE_TEMPLATE_UNKNOWN=1);self.assertEqual(parse(text(q))["UPDATE_TEMPLATE_UNKNOWN"],1)
    def bad(self,q):
        with self.assertRaises(ValueError):parse(text(q))
    def test_create_partition(self):self.bad(dict(CREATE=1))
    def test_ordinary_partition(self):self.bad(dict(CREATE=1,ORDINARY=1,KHR_CREATE=1))
    def test_entry_partition(self):self.bad(dict(ENTRY_ROWS=1))
    def test_entry_bounds(self):self.bad(dict(ENTRY_ARRAY=1))
    def test_update_partition(self):self.bad(dict(UPDATE=1,KHR_UPDATE=1))
    def test_destroy_partition(self):self.bad(dict(DESTROY=1,KHR_DESTROY=1))
    def test_live(self):self.bad(dict(LIVE_TEMPLATES=1))
    def test_error(self):self.bad(dict(ERROR=1))
    def test_bound(self):self.bad(dict(LIVE_SETS=32769))
    def test_truncate(self):
        with self.assertRaises(ValueError):parse(text({})[:-1])
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path);p.add_argument("--template",type=Path);p.add_argument("--pixel",type=Path);p.add_argument("--prior-pixel",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_TEMPLATE_GENERATION_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        need(a.raw.is_file() and not a.raw.is_symlink() and 0<a.raw.stat().st_size<=8192,"file")
        q=parse(a.raw.read_text(encoding="ascii"))
        if a.template:
            t=json.loads(a.template.read_text());join(q,t);r=report(q,"original_derived_isolated_ninth_capture_template_generation_metadata");r["same_template_lock_return_partition_verified"]=True
        else:
            authored(q);px=json.loads(a.pixel.read_text());old=json.loads(a.prior_pixel.read_text());need(old["run"]==48141038437 and old["conclusion"]=="success" and px==old["observed"],"prior_pixel")
            r=report(q,"authored_cpu_vulkan_template_generation_preflight");r["exact_prior_pixel_replay"]=True;r["exact_float_lanes"]=6144
        with a.out.open("x") as f:json.dump(r,f,sort_keys=True)
        print("GT_SH_TEMPLATE_GENERATION "+json.dumps(r,sort_keys=True))
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        print("GT_SH_TEMPLATE_GENERATION_INCONCLUSIVE="+(str(e) if re.fullmatch(r"[a-z_]{1,80}",str(e)) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()

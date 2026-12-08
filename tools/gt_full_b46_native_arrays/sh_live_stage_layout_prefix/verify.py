"""Validate fixed count-only reports and independent authored A/B/A pixels.
Original mode checks partition and ninth-capture population only; it does not
claim static use, shader semantic identity, submitted draw provenance or payloads.
"""
import argparse,json,re,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_stage_layout_link_canary.verify import read_pixels,reflected,REQ
from tools.gt_full_b46_native_arrays.sh_multiset_secondary_canary.verify import expected,pixels,CLEAR,abi
NAMES="DRAWS SECONDARY_DRAWS STAGES PARSED PARSE_UNSUPPORTED ROOTS ROOT_MATCH ROOT_COLLISION ROOT_NO_PIPE ROOT_NO_COMMAND ROOT_PIPELINE_STALE ROOT_LAYOUT_UNSUPPORTED ROOT_LAYOUT_DIFFERENT ROOT_NO_SET ROOT_STALE_SET ROOT_NO_BINDING ROOT_TYPE ROOT_COUNT ROOT_VISIBILITY MATCH_SLOTS DYNAMIC_SLOTS STATIC_SLOTS VERTEX_MATCH_SLOTS FRAGMENT_MATCH_SLOTS ERROR".split()
PART=NAMES[NAMES.index("ROOT_MATCH"):NAMES.index("MATCH_SLOTS")]
def need(v,why):
    if not v:raise ValueError(why)
def parse(raw):
    lines=raw.splitlines()
    need(0<len(raw)<=8192 and raw.endswith("\n") and len(lines)==len(NAMES)+2 and lines[0]=="GT_SH_STAGE_LAYOUT_PREFIX_V1" and lines[-1]=="END 1","boundary")
    q={}
    for k,l in zip(NAMES,lines[1:-1],strict=True):
        need(re.fullmatch(k+r" [0-9]{1,10}",l) is not None,"schema")
        q[k]=int(l.split()[1]);need(q[k]<=2147483647,"count")
    need(q["ERROR"]==0,"observer")
    need(q["STAGES"]==2*q["DRAWS"] and q["PARSED"]+q["PARSE_UNSUPPORTED"]==q["STAGES"] and q["SECONDARY_DRAWS"]<=q["DRAWS"],"stage_partition")
    need(q["ROOTS"]==sum(q[k] for k in PART),"root_partition")
    need(q["MATCH_SLOTS"]==q["DYNAMIC_SLOTS"]+q["STATIC_SLOTS"]==q["VERTEX_MATCH_SLOTS"]+q["FRAGMENT_MATCH_SLOTS"],"slot_partition")
    need(q["ROOT_MATCH"]<=q["MATCH_SLOTS"]<=4096*q["ROOT_MATCH"] and q["ROOTS"]<=256*q["PARSED"],"slot_extent")
    return q
def text(q):return "GT_SH_STAGE_LAYOUT_PREFIX_V1\n"+"".join(k+" "+str(q.get(k,0))+"\n" for k in NAMES)+"END 1\n"
EXPECTED=dict(DRAWS=9,SECONDARY_DRAWS=4,STAGES=18,PARSED=18,ROOTS=36,ROOT_MATCH=36,MATCH_SLOTS=45,DYNAMIC_SLOTS=45,VERTEX_MATCH_SLOTS=9,FRAGMENT_MATCH_SLOTS=36)
def authored(q):need(q=={k:EXPECTED.get(k,0) for k in NAMES},"authored_exact")
def read(p,limit=8192):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"file")
    return p.read_text(encoding="ascii")
class Controls(unittest.TestCase):
    def test_exact(self):authored(parse(text(EXPECTED)))
    def test_unknown(self):self.assertEqual(parse(text(dict(DRAWS=1,STAGES=2,PARSED=1,PARSE_UNSUPPORTED=1,ROOTS=1,ROOT_NO_COMMAND=1)))["ROOT_NO_COMMAND"],1)
    def test_partition(self):
        with self.assertRaises(ValueError):parse(text(dict(DRAWS=1,STAGES=2)))
    def test_root_partition(self):
        with self.assertRaises(ValueError):parse(text(dict(ROOTS=1)))
    def test_slot_partition(self):
        with self.assertRaises(ValueError):parse(text(dict(MATCH_SLOTS=1)))
    def test_slot_extent(self):
        with self.assertRaises(ValueError):parse(text(dict(ROOTS=1,ROOT_MATCH=1)))
    def test_error(self):
        with self.assertRaises(ValueError):parse(text(dict(ERROR=1)))
    def test_schema(self):
        with self.assertRaises(ValueError):parse(text({}).replace("ROOTS 0","ROOTS 0 extra"))
    def test_overflow(self):
        with self.assertRaises(ValueError):parse(text(dict(DRAWS=2147483648)))
    def test_truncated(self):
        with self.assertRaises(ValueError):parse(text({})[:-1])
    def test_collision_not_match(self):
        q=parse(text(dict(DRAWS=1,STAGES=2,PARSED=2,ROOTS=1,ROOT_COLLISION=1)))
        self.assertEqual(q["ROOT_MATCH"],0)
    def test_stale_not_authored(self):
        q=dict(EXPECTED);q.update(ROOT_MATCH=35,ROOT_STALE_SET=1)
        with self.assertRaises(ValueError):authored(parse(text(q)))
    def test_unsupported_not_authored(self):
        q=dict(EXPECTED);q.update(PARSED=17,PARSE_UNSUPPORTED=1)
        with self.assertRaises(ValueError):authored(parse(text(q)))
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--authored",action="store_true")
    for k in ("raw","vert","frag","positive","negative","restored","prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_STAGE_PREFIX_SCHEMA_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    q=parse(read(a.raw));need(q["DRAWS"]==9 and q["STAGES"]==18,"ninth_capture_population")
    if a.authored:
        authored(q)
        v=json.loads(read(a.vert,1048576));f=json.loads(read(a.frag,1048576));abi(f)
        need({1:reflected(v,"vert"),16:reflected(f,"frag")}==REQ,"reflection")
        prior=json.loads(read(a.prior,65536));old=prior["observed"]
        need(prior["run"]==48168349244 and prior["actual_observed"] and prior["independent_aggregate_pass"] and prior["cleanup_pass"],"prior")
        need(old["recorded_vertex_slot_joins"]==9 and old["recorded_fragment_slot_joins"]==36 and old["recorded_draws"]==9,"prior_join")
        pos=read_pixels(a.positive);neg=read_pixels(a.negative);rest=read_pixels(a.restored)
        need(pos==expected() and rest==pos and all(x==pixels(CLEAR) for x in neg.values()),"pixel_replay")
        need(sum(pos[k]!=neg[k] for k in pos)==old["changed_attachments"]==16,"intervention")
    report=dict(scope="authored_cpu_vulkan_exact_original_capable_stage_prefix" if a.authored else "original_derived_isolated_recording_stage_layout_prefix",metric_count=len(NAMES),metrics=q,declared_ubo_roots_only=True,exact_layout_generation_only=True,recording_only=True,prior_authored_stage_pixel_replay_verified=a.authored,authored_exact_float_lanes=15360 if a.authored else 0,shader_static_use_verified=False,semantic_identity_verified=False,complete_api_coverage_verified=False,submitted_draw_attribution_verified=False,offset_values_read=False,descriptor_payload_read=False,mapped_memory_bytes_read=False,original_identifiers_exported=False,original_binding_verified=False,original_source_acquired=False if a.authored else True,production=False,device=False,XAPK=False)
    with a.out.open("x") as h:json.dump(report,h,sort_keys=True)
    print("GT_SH_STAGE_PREFIX "+json.dumps(report,sort_keys=True))
if __name__=="__main__":main()

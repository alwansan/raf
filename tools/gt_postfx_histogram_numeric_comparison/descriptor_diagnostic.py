"""Exact public Android gather module descriptor diagnostic; no original asset reads."""
import argparse,json,tempfile,unittest
from pathlib import Path
from scripts.gt_nonfft_compute_translation import KINDS,reflection_schema
from scripts.gt_zip2_payloads import safe
from tools.gt_postfx_histogram_numeric_comparison.audit import GROUP,need,reflected_map,vendor

SAFE_TYPES=("float","int","uint","bool","vec2","vec3","vec4","ivec2","ivec3","ivec4",
            "uvec2","uvec3","uvec4","texture2D","sampler2D","sampler","uimageBuffer","imageBuffer","image2D")
REASONS=("entry_point","descriptor_population","descriptor_shape","descriptor_overlap",
         "parameter_or_texture_shape","parameter_layout","texel_shape","storage_shape","module_group")
def type_class(t,types):
    if not isinstance(t,str):return "unknown"
    if t in SAFE_TYPES:return t
    return "struct" if t in types else "other"
def bounded(v):
    return v if type(v) is int and 0<=v<=16777216 else None
def summarize(j,path):
    reflection_schema(j)
    eps=j.get("entryPoints",[])
    need(len(eps)==1 and eps[0].get("mode")=="comp" and eps[0].get("workgroup_size")==GROUP,"entry_point")
    types=j.get("types",{})
    need(type(types) is dict and len(types)<=4096,"type_population")
    rows=[]
    for kind in KINDS:
        for row in j.get(kind,[]):
            typ=row.get("type")
            members=types.get(typ,{}).get("members",[]) if isinstance(typ,str) else []
            need(type(members) is list and len(members)<=128 and all(type(m) is dict for m in members),"member_population")
            rows.append(dict(kind=kind,type_class=type_class(typ,types),
                block_size=bounded(row.get("block_size")),array_rank=len(row.get("array",[])),
                members=[dict(type_class=type_class(m.get("type"),types),offset=bounded(m.get("offset")),
                              array_stride=bounded(m.get("array_stride")),array_rank=len(m.get("array",[]))) for m in members]))
    need(len(rows)<=128,"row_population")
    # Observe the original admission verbatim, but do not use this diagnostic to admit a dispatch.
    try:
        reflected_map(j,path)
        reason="accepted"
    except ValueError as e:
        need(str(e) in REASONS,"unexpected_strict_failure")
        reason=str(e)
    return dict(kind_counts={k:len(j.get(k,[])) for k in KINDS},
                rows=rows,total_rows=len(rows),strict_result=reason,
                strict_admitted=reason=="accepted")
def run(a):
    prior=json.loads(a.prior.read_text())
    need(prior["run"]==48232967195 and prior["conclusion"]=="success" and prior["private_cleanup_pass"],"prior")
    with tempfile.TemporaryDirectory(prefix="public-histogram-reflect-",dir=a.scratch) as td:
        _,r=vendor(a.project,Path(td),prior,mapper=summarize)
    return dict(status="OBSERVED_POSTFX_PUBLIC_HISTOGRAM_DESCRIPTOR_BOUNDARY",prior_run=48232967195,
        exact_prior_module_sha_verified=True,**r,original_source_read=False,dispatches=0,
        original_program_equivalence=False,original_runtime_verified=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def fixture(self,**kw):
        base=dict(entryPoints=[dict(mode="comp",workgroup_size=GROUP)],types={"_1":{"members":[{"type":"vec4","offset":0}]}})
        base.update(kw)
        return base
    def row(self,t,b=0,**kw):return dict(type=t,set=0,binding=b,**kw)
    def test_combined(self):
        j=self.fixture(ubos=[self.row("_1",block_size=16)],textures=[self.row("sampler2D",1)],ssbos=[self.row("_1",2)])
        q=summarize(j,Path("unused"))
        self.assertEqual((q["kind_counts"]["textures"],q["strict_result"]),(1,"descriptor_population"))
    def test_push(self):
        j=self.fixture(push_constants=[dict(type="_1")],separate_images=[self.row("texture2D",1)],ssbos=[self.row("_1",2)])
        q=summarize(j,Path("unused"))
        self.assertEqual((q["kind_counts"]["push_constants"],q["strict_result"]),(1,"descriptor_population"))
    def test_extra_sampler(self):
        j=self.fixture(ubos=[self.row("_1")],separate_images=[self.row("texture2D",1)],ssbos=[self.row("_1",2)],separate_samplers=[self.row("sampler",3)])
        q=summarize(j,Path("unused"))
        self.assertEqual((q["total_rows"],q["strict_result"]),(4,"descriptor_population"))
    def test_multiple_ubo(self):
        j=self.fixture(ubos=[self.row("_1"),self.row("_1",1)])
        q=summarize(j,Path("unused"))
        self.assertEqual(q["kind_counts"]["ubos"],2)
    def test_shape_metadata_only(self):
        j=self.fixture(ubos=[self.row("_1",block_size=16,name="private_name")],images=[self.row("uimageBuffer",1)])
        q=summarize(j,Path("unused"))
        self.assertEqual(q["rows"][0]["members"],[dict(type_class="vec4",offset=0,array_stride=None,array_rank=0)])
        self.assertNotIn("private_name",json.dumps(q))
    def test_unknown_type_not_exported(self):
        q=summarize(self.fixture(images=[self.row("arbitrary_identifier")]),Path("unused"))
        self.assertEqual(q["rows"][0]["type_class"],"other")
        self.assertNotIn("arbitrary_identifier",json.dumps(q))
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("project","scratch","prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_POSTFX_VENDOR_DESCRIPTOR_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        for path in (a.project,a.scratch,a.prior,a.out):safe(path)
        need(not a.out.exists() and not a.out.resolve().is_relative_to(a.project.resolve()),"output_scope")
        q=run(a)
        with a.out.open("x") as out:json.dump(q,out,sort_keys=True)
        print("GT_POSTFX_VENDOR_DESCRIPTOR_DIAGNOSTIC "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        # Never emit private payload or arbitrary exception text.
        print("GT_POSTFX_VENDOR_DESCRIPTOR_INCONCLUSIVE="+type(e).__name__);return 2
if __name__=="__main__":raise SystemExit(main())

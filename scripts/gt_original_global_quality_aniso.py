"""Bounded source-only native QualitySettings anisotropy census.
No runtime selection, source edits, names, raw objects or scene loads.
"""
import argparse,hashlib,json,unittest
from pathlib import Path

SIZE=1914356
SHA="6d1288cd08b91d8c321ed2526503404b64b978819985b9b7fa5a9a146c29a8f5"
PLATFORMS=("Standalone","Android")
FLAGS=dict(runtime_quality_selection_verified=False,original_runtime_sampler_verified=False,
           production_setting_changed=False,original_identifiers_exported=False,
           original_payload_exported=False,production=False,device=False,XAPK=False)
def need(ok,code):
    if not ok:raise ValueError(code)
def pin(p):
    need(not any(x.is_symlink() for x in (p,*p.parents)) and p.is_file()
         and p.stat().st_nlink==1 and p.stat().st_size==SIZE,"source_file")
    need(hashlib.sha256(p.read_bytes()).hexdigest()==SHA,"source_sha")
def index(n,count):
    need(type(n) is int and -1<=n<count,"quality_index")
    return n
def map_entries(value,count):
    if type(value) is dict:
        seq=list(value.items())
    elif type(value) is list:
        seq=[]
        for r in value:
            if type(r) in (list,tuple) and len(r)==2:seq.append(tuple(r))
            elif type(r) is dict and set(r)=={"first","second"}:seq.append((r["first"],r["second"]))
            else:raise ValueError("platform_map_shape")
    else:raise ValueError("platform_map_shape")
    need(len(seq)<=128,"platform_bound")
    out={}
    for key,v in seq:
        need(type(key) is str and 0<len(key)<=128 and key not in out,"platform_key")
        out[key]=index(v,count)
    return out
def summarize(data):
    need(type(data) is dict and type(data.get("m_QualitySettings")) is list,"quality_schema")
    levels=data["m_QualitySettings"];n=len(levels)
    need(1<=n<=64,"quality_population")
    modes=[]
    for row in levels:
        need(type(row) is dict and "anisotropicTextures" in row,"quality_level_schema")
        v=row["anisotropicTextures"]
        need(type(v) is int and 0<=v<=2,"anisotropy_enum")
        modes.append(v)
    current_present="m_CurrentQuality" in data
    current=index(data["m_CurrentQuality"],n) if current_present else -1
    default_present="m_PerPlatformDefaultQuality" in data
    defaults=map_entries(data["m_PerPlatformDefaultQuality"],n) if default_present else {}
    def select(i):return modes[i] if i>=0 else -1
    # Only fixed platform names appear in the aggregate; no quality-level names
    # or unrelated platform entries leave the runner.
    indices=[defaults.get(k,-1) for k in PLATFORMS]
    return dict(status="OBSERVED_ORIGINAL_SERIALIZED_GLOBAL_QUALITY_ANISO",
        quality_levels=n,anisotropic_mode_columns=["Disable","Enable","ForceEnable"],
        level_mode_counts=[modes.count(i) for i in range(3)],
        serialized_current_field_present=current_present,serialized_current_index=current,
        serialized_current_mode=select(current),serialized_default_map_present=default_present,
        serialized_default_entries=len(defaults),platform_columns=list(PLATFORMS),
        platform_default_present=[k in defaults for k in PLATFORMS],
        platform_default_indices=indices,platform_default_modes=[select(i) for i in indices],**FLAGS)
def observe(path):
    stage="source_pin"
    try:
        pin(path)
        stage="serialized_owner"
        import UnityPy
        env=UnityPy.load(str(path));owner=env.file
        need(owner is not None and hasattr(owner,"objects"),"owner")
        objs=[o for o in owner.objects.values() if int(o.type)==47]
        need(len(objs)==1 and objs[0].type.name=="QualitySettings","quality_object_population")
        stage="typetree"
        data=objs[0].read_typetree()
        stage="schema"
        result=summarize(data)
        stage="rehash"
        pin(path)
        result["source_rehashed"]=True;result["source_bytes"]=SIZE
        result["quality_objects"]=1
        return result
    except Exception:
        return dict(status="INCONCLUSIVE_ORIGINAL_GLOBAL_QUALITY_ANISO",failure_stage=stage,**FLAGS)
class Controls(unittest.TestCase):
    def sample(self):
        return {"m_QualitySettings":[{"name":"private_a","anisotropicTextures":0},
                 {"name":"private_b","anisotropicTextures":1},{"name":"private_c","anisotropicTextures":2}],
                "m_CurrentQuality":2,"m_PerPlatformDefaultQuality":{"Standalone":1,"Android":0,"private_other":2}}
    def test_partition(self):
        r=summarize(self.sample());self.assertEqual(r["level_mode_counts"],[1,1,1])
        self.assertEqual(r["serialized_current_mode"],2);self.assertEqual(r["platform_default_modes"],[1,0])
    def test_no_private_names(self):
        r=json.dumps(summarize(self.sample()));self.assertNotIn("private_",r)
    def test_no_runtime_claim(self):
        r=summarize(self.sample());self.assertTrue(all(r[k] is False for k in FLAGS))
    def test_missing_current(self):
        d=self.sample();del d["m_CurrentQuality"];r=summarize(d)
        self.assertFalse(r["serialized_current_field_present"]);self.assertEqual(r["serialized_current_mode"],-1)
    def test_missing_map(self):
        d=self.sample();del d["m_PerPlatformDefaultQuality"];r=summarize(d)
        self.assertFalse(r["serialized_default_map_present"]);self.assertEqual(r["platform_default_modes"],[-1,-1])
    def test_explicit_unknown(self):
        d=self.sample();d["m_CurrentQuality"]=-1;d["m_PerPlatformDefaultQuality"]={"Android":-1}
        r=summarize(d);self.assertTrue(r["serialized_current_field_present"])
        self.assertEqual(r["platform_default_present"],[False,True]);self.assertEqual(r["platform_default_modes"],[-1,-1])
    def test_pair_list(self):
        d=self.sample();d["m_PerPlatformDefaultQuality"]=[("Standalone",1),{"first":"Android","second":0}]
        self.assertEqual(summarize(d)["platform_default_modes"],[1,0])
    def test_duplicate_platform(self):
        d=self.sample();d["m_PerPlatformDefaultQuality"]=[("Android",0),("Android",1)]
        with self.assertRaisesRegex(ValueError,"platform_key"):summarize(d)
    def test_invalid_platform_index(self):
        d=self.sample();d["m_PerPlatformDefaultQuality"]={"Android":3}
        with self.assertRaisesRegex(ValueError,"quality_index"):summarize(d)
    def test_invalid_current_index(self):
        d=self.sample();d["m_CurrentQuality"]=True
        with self.assertRaisesRegex(ValueError,"quality_index"):summarize(d)
    def test_invalid_enum(self):
        for v in (True,-1,3,1.0,"1"):
            d=self.sample();d["m_QualitySettings"][0]["anisotropicTextures"]=v
            with self.assertRaisesRegex(ValueError,"anisotropy_enum"):summarize(d)
    def test_missing_enum(self):
        d=self.sample();del d["m_QualitySettings"][0]["anisotropicTextures"]
        with self.assertRaisesRegex(ValueError,"quality_level_schema"):summarize(d)
    def test_empty_population(self):
        with self.assertRaisesRegex(ValueError,"quality_population"):summarize({"m_QualitySettings":[]})
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    p.add_argument("--source",type=Path);p.add_argument("--output",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_ORIGINAL_GLOBAL_QUALITY_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    need(a.source is not None and a.output is not None,"args")
    r=observe(a.source)
    with a.output.open("x") as f:json.dump(r,f,sort_keys=True)
    print("GT_ORIGINAL_GLOBAL_QUALITY_ANISO "+json.dumps(r,sort_keys=True))
    return 0 if r["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())

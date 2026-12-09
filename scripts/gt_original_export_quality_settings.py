"""Compare source-authenticated class47 and unmodified full-export QualitySettings.
No private names/values/paths or payloads are emitted. No runtime or edit.
A mismatch is an observed diagnostic, not a fix or a reason to infer defaults.
"""
import argparse,contextlib,io,json,math,re,struct,tempfile,unittest
from pathlib import Path
import yaml
from scripts.gt_original_global_quality_aniso import pin,summarize,map_entries,index,need
from scripts.gt_zip2_payloads import fingerprint,safe,manifest

FIELDS=("anisotropicTextures","textureQuality","pixelLightCount","antiAliasing",
        "shadows","shadowResolution","shadowDistance","shadowCascades","lodBias",
        "maximumLODLevel","vSyncCount","softParticles","softVegetation",
        "realtimeReflectionProbes","shadowProjection","shadowNearPlaneOffset")
FLOAT_FIELDS=frozenset(("shadowDistance","lodBias","shadowNearPlaneOffset"))
CATEGORIES=("exact_scalar","float32_equivalent","different","source_missing",
            "export_missing","both_missing","unadmitted_scalar")
FLAGS=dict(runtime_quality_selection_verified=False,original_runtime_sampler_verified=False,
           production_setting_changed=False,original_identifiers_exported=False,
           original_payload_exported=False,unity=False,production=False,device=False,XAPK=False)

class StrictLoader(yaml.SafeLoader):
    def compose_node(self,parent,index):
        need(not self.check_event(yaml.AliasEvent),"yaml_alias")
        return super().compose_node(parent,index)
    def construct_mapping(self,node,deep=False):
        out={}
        for k,v in node.value:
            key=self.construct_object(k,deep=deep)
            need(type(key) is str and key not in out,"yaml_duplicate_or_nonstring_key")
            out[key]=self.construct_object(v,deep=deep)
        return out

def exported(raw):
    need(type(raw) is bytes and 0<len(raw)<=1024*1024,"export_bound")
    text=raw.decode("utf-8-sig")
    lines=text.splitlines()
    need(len(lines)>=4 and lines[0]=="%YAML 1.1" and lines[1]=="%TAG !u! tag:unity3d.com,2011:","yaml_header")
    need(re.fullmatch(r"--- !u!47 &-?[0-9]+",lines[2]) is not None,"yaml_class")
    need(not any(x.startswith(("---","%","...")) for x in lines[3:]),"yaml_single_document")
    q=yaml.load("\n".join(lines[3:]),Loader=StrictLoader)
    need(type(q) is dict and set(q)=={"QualitySettings"} and type(q["QualitySettings"]) is dict,"export_shape")
    return q["QualitySettings"]

def levels(data):
    need(type(data) is dict and type(data.get("m_QualitySettings")) is list,"quality_levels")
    rows=data["m_QualitySettings"]
    need(1<=len(rows)<=64,"quality_count")
    names=[]
    for r in rows:
        need(type(r) is dict and type(r.get("name")) is str and 0<len(r["name"])<=256,"quality_name")
        names.append(r["name"])
    need(len(set(names))==len(names),"duplicate_quality_name")
    return names,dict(zip(names,rows))

def scalar(v,field):
    if field in FLOAT_FIELDS:
        if type(v) not in (int,float) or not math.isfinite(v):return None
        try:return struct.pack(">f",v)
        except (OverflowError,struct.error):return None
    if type(v) is int and -(2**31)<=v<2**31:return v
    # Unity native typetrees can express serialized bool as true/false; YAML
    # uses 0/1. Admit only fields whose documented serialized shape is bool.
    if type(v) is bool and field in ("softParticles","softVegetation","realtimeReflectionProbes"):return int(v)
    return None

def cell(a,b,field):
    x=field in a;y=field in b
    if not x or not y:return 5 if not x and not y else 3 if not x else 4
    av,bv=a[field],b[field];aa,bb=scalar(av,field),scalar(bv,field)
    if aa is None or bb is None:return 6
    if aa!=bb:return 2
    return 1 if field in FLOAT_FIELDS and av!=bv else 0

INDEX_COLUMNS=("absent","valid_named_tier","explicit_unknown_minus_one","invalid_noninteger","invalid_out_of_range")
SELECTION_COLUMNS=("both_absent","source_absent","export_absent","explicit_unknown",
    "same_named_tier","different_named_tier","source_invalid","export_invalid","both_invalid")

def index_observation(value,names):
    # Keep malformed values separate, never coerce/clamp or choose defaults.
    if type(value) is not int:return 3,None
    if value==-1:return 2,None
    if not 0<=value<len(names):return 4,None
    return 1,names[value]

def raw_default_map(data):
    if "m_PerPlatformDefaultQuality" not in data:return {}
    value=data["m_PerPlatformDefaultQuality"]
    if type(value) is dict:seq=list(value.items())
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
        out[key]=v
    return out

def index_summary(data,names):
    defaults=raw_default_map(data)
    values=[index_observation(v,names)[0] for v in defaults.values()]
    chosen=[index_observation(data["m_CurrentQuality"],names) if "m_CurrentQuality" in data else (0,None)]
    chosen.extend(index_observation(defaults[p],names) if p in defaults else (0,None) for p in ("Standalone","Android"))
    return chosen,[values.count(i) for i in range(1,5)],len(defaults)

def selection(a,b):
    ac,av=a;bc,bv=b
    if ac>=3 or bc>=3:return 8 if ac>=3 and bc>=3 else 6 if ac>=3 else 7
    # Absent source defaults must never be interpreted as a runtime default.
    return 0 if ac==bc==0 else 1 if ac==0 else 2 if bc==0 else 3 if ac==2 or bc==2 else 4 if av==bv else 5

def compare(a,b):
    an,aa=levels(a);bn,bb=levels(b)
    joined=[n for n in an if n in bb]
    rows=[]
    for field in FIELDS:
        c=[0]*len(CATEGORIES)
        for n in joined:c[cell(aa[n],bb[n],field)]+=1
        rows.append(c)
    ax,am,ac=index_summary(a,an);bx,bm,bc=index_summary(b,bn)
    return dict(status="OBSERVED_SOURCE_EXPORT_QUALITY_SETTINGS_COMPARISON",
        field_columns=list(FIELDS),category_columns=list(CATEGORIES),field_counts=rows,
        original_levels=len(an),exported_levels=len(bn),exact_name_pairs=len(joined),
        source_only_levels=len(an)-len(joined),export_only_levels=len(bn)-len(joined),
        exact_ordered_tier_names=an==bn,
        selection_columns=["serialized_current","Standalone","Android"],
        selection_category_columns=list(SELECTION_COLUMNS),
        selection_categories=[selection(x,y) for x,y in zip(ax,bx,strict=True)],
        selection_index_category_columns=list(INDEX_COLUMNS),
        source_selection_index_categories=[x[0] for x in ax],export_selection_index_categories=[x[0] for x in bx],
        default_map_index_category_columns=list(INDEX_COLUMNS[1:]),
        source_default_map_index_counts=am,export_default_map_index_counts=bm,
        source_default_map_entries=ac,export_default_map_entries=bc,
        source_default_map_present="m_PerPlatformDefaultQuality" in a,
        export_default_map_present="m_PerPlatformDefaultQuality" in b,
        invalid_selection_indices_detected=any(x[0]>=3 for x in ax+bx) or sum(am[2:]+bm[2:])>0,
        invalid_indices_coerced_or_repaired=False,
        comparison_is_serialized_not_runtime=True,**FLAGS)

STAGES=("args","source_pin","manifest_owner","source_class47","prior_source_replay","source_tier_schema",
        "export_file","export_read_pin","export_yaml","export_tier_schema","comparison","rehash","output_scope","output")
CODES=frozenset(("source_file","source_sha","manifest_owner","source_class47","prior_source_replay",
    "quality_levels","quality_count","quality_name","duplicate_quality_name","quality_index",
    "quality_schema","quality_population","quality_level_schema","anisotropy_enum","platform_map_shape",
    "platform_bound","platform_key","export_file","export_read_pin","export_bound","yaml_header",
    "yaml_class","yaml_single_document","export_shape","yaml_alias","yaml_duplicate_or_nonstring_key",
    "export_rehash","args","output_scope"))

def diagnostic(stage,e):
    need(stage in STAGES,"diagnostic_stage")
    code=e.args[0] if isinstance(e,ValueError) and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in CODES else "unclassified"
    return stage+":"+code

def source_data(source,zip2,prior,mark):
    mark("source_pin");pin(source)
    mark("manifest_owner");r=manifest(zip2)
    need(r.get("Raft_Data/globalgamemanagers",())[1:]==fingerprint(source),"manifest_owner")
    mark("source_class47")
    import UnityPy
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        env=UnityPy.load(str(source));objects=[o for o in env.file.objects.values() if int(o.type)==47]
        need(len(objects)==1 and objects[0].type.name=="QualitySettings","source_class47")
        a=objects[0].read_typetree();del env
    mark("prior_source_replay")
    old=json.loads(prior.read_text(encoding="utf-8"))
    expected=summarize(a);expected.update(source_rehashed=True,source_bytes=1914356,quality_objects=1)
    need(old["run"]==48204153247 and old["conclusion"]=="success" and old["independent_aggregate_pass"] is True and old["private_cleanup_pass"] is True and old["observed"]==expected,"prior_source_replay")
    return a

def source_preflight(a):
    # Diagnostic only: report shape and bounded scalar admissions without
    # exposing names or original values; a bad name schema remains unknown.
    rows=a.get("m_QualitySettings")
    need(type(rows) is list and 1<=len(rows)<=64 and all(type(x) is dict for x in rows),"quality_levels")
    names=[x.get("name") for x in rows]
    valid=[n for n in names if type(n) is str and 0<len(n)<=256]
    absent=sum("name" not in x for x in rows)
    matrix=[]
    for k in FIELDS:
        present=sum(k in x for x in rows)
        admitted=sum(k in x and scalar(x[k],k) is not None for x in rows)
        matrix.append([len(rows)-present,present-admitted,admitted])
    return dict(status="OBSERVED_ORIGINAL_QUALITY_SOURCE_PREFLIGHT",
                source_tiers=len(rows),source_name_counts=[absent,len(rows)-absent-len(valid),len(valid)],
                distinct_valid_names=len(set(valid)),source_name_join_admitted=len(valid)==len(rows)==len(set(valid)),
                field_columns=list(FIELDS),field_category_columns=["missing","unadmitted","admitted"],field_counts=matrix,
                source_prior_replayed=True,**FLAGS)

def observe(source,zip2,project,prior,mark):
    a=source_data(source,zip2,prior,mark)
    mark("source_tier_schema");levels(a)
    mark("export_file");p=project/"ProjectSettings/QualitySettings.asset";safe(p)
    need(p.is_file() and 0<p.stat().st_size<=1024*1024,"export_file")
    mark("export_read_pin");fp=fingerprint(p);raw=p.read_bytes()
    need(len(raw)==fp[0] and __import__("hashlib").sha256(raw).hexdigest()==fp[1],"export_read_pin")
    mark("export_yaml");b=exported(raw)
    mark("export_tier_schema");levels(b)
    mark("comparison");q=compare(a,b)
    mark("rehash");pin(source);need(fingerprint(p)==fp,"export_rehash")
    q.update(source_prior_replayed=True,source_rehashed=True,export_quality_file_rehashed=True,export_quality_file_unchanged=True)
    return q

class Controls(unittest.TestCase):
    def sample(self):
        return {"m_QualitySettings":[{"name":"private_A","anisotropicTextures":0,"shadowDistance":12.5,"softParticles":True},{"name":"private_B","anisotropicTextures":2,"shadowDistance":42.0,"softParticles":False}],"m_CurrentQuality":1}
    def test_exact(self):
        q=compare(self.sample(),self.sample());self.assertEqual(q["exact_name_pairs"],2);self.assertEqual(q["field_counts"][0],[2,0,0,0,0,0,0]);self.assertEqual(q["selection_categories"],[4,0,0]);self.assertNotIn("private_",json.dumps(q))
    def test_reorder(self):
        b=self.sample();b["m_QualitySettings"].reverse();b["m_CurrentQuality"]=0
        q=compare(self.sample(),b);self.assertFalse(q["exact_ordered_tier_names"]);self.assertEqual(q["field_counts"][0][0],2);self.assertEqual(q["selection_categories"][0],4)
    def test_reorder_wrong_selection(self):
        b=self.sample();b["m_QualitySettings"].reverse()
        self.assertEqual(compare(self.sample(),b)["selection_categories"][0],5)
    def test_renamed_level(self):
        b=self.sample();b["m_QualitySettings"][0]["name"]="different"
        q=compare(self.sample(),b);self.assertEqual((q["exact_name_pairs"],q["source_only_levels"],q["export_only_levels"]),(1,1,1))
    def test_missing_both(self):
        q=compare(self.sample(),self.sample());self.assertEqual(q["field_counts"][1][5],2)
    def test_missing_one(self):
        b=self.sample();del b["m_QualitySettings"][0]["anisotropicTextures"];b["m_QualitySettings"][1]["textureQuality"]=0
        q=compare(self.sample(),b);self.assertEqual(q["field_counts"][0][4],1);self.assertEqual(q["field_counts"][1][3],1)
    def test_diff(self):
        b=self.sample();b["m_QualitySettings"][0]["anisotropicTextures"]=2
        self.assertEqual(compare(self.sample(),b)["field_counts"][0][2],1)
    def test_float32(self):
        self.assertEqual(cell({"lodBias":0.1},{"lodBias":0.10000000149011612},"lodBias"),1)
        self.assertEqual(cell({"lodBias":0.1},{"lodBias":0.2},"lodBias"),2)
    def test_bool_only(self):
        self.assertEqual(cell({"softParticles":True},{"softParticles":1},"softParticles"),0)
        self.assertEqual(cell({"anisotropicTextures":True},{"anisotropicTextures":1},"anisotropicTextures"),6)
    def test_unadmitted(self):
        self.assertEqual(cell({"lodBias":math.nan},{"lodBias":1},"lodBias"),6)
        self.assertEqual(cell({"anisotropicTextures":"1"},{"anisotropicTextures":1},"anisotropicTextures"),6)
    def test_default_absence(self):
        b=self.sample();b["m_PerPlatformDefaultQuality"]={"Android":1}
        self.assertEqual(compare(self.sample(),b)["selection_categories"],[4,0,1])
    def test_default_unknown(self):
        a=self.sample();b=self.sample();a["m_PerPlatformDefaultQuality"]={"Android":-1};b["m_PerPlatformDefaultQuality"]={"Android":0}
        self.assertEqual(compare(a,b)["selection_categories"][2],3)
    def test_duplicate_name(self):
        b=self.sample();b["m_QualitySettings"][1]["name"]="private_A"
        with self.assertRaisesRegex(ValueError,"duplicate_quality_name"):compare(self.sample(),b)
    def fixture(self,body):
        return ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!47 &1\n"+body).encode()
    def test_yaml(self):
        self.assertEqual(exported(self.fixture("QualitySettings:\n  m_CurrentQuality: 1\n"))["m_CurrentQuality"],1)
    def test_yaml_duplicate(self):
        with self.assertRaisesRegex(ValueError,"yaml_duplicate"):exported(self.fixture("QualitySettings:\n  m_CurrentQuality: 1\n  m_CurrentQuality: 2\n"))
    def test_yaml_alias(self):
        with self.assertRaisesRegex(ValueError,"yaml_alias"):exported(self.fixture("QualitySettings:\n  a: &a 1\n  b: *a\n"))
    def test_yaml_wrong_class(self):
        with self.assertRaisesRegex(ValueError,"yaml_class"):exported(self.fixture("QualitySettings: {}\n").replace(b"!u!47",b"!u!129"))
    def test_yaml_extra_doc(self):
        with self.assertRaisesRegex(ValueError,"yaml_single_document"):exported(self.fixture("QualitySettings: {}\n---\nQualitySettings: {}\n"))
    def test_scope(self):
        q=compare(self.sample(),self.sample());self.assertTrue(all(q[k] is False for k in FLAGS))


    def test_preflight_shape(self):
        q=source_preflight(self.sample());self.assertEqual(q["source_name_counts"],[0,0,2]);self.assertTrue(q["source_name_join_admitted"]);self.assertEqual(q["field_counts"][0],[0,0,2])
    def test_preflight_missing_name(self):
        a=self.sample();del a["m_QualitySettings"][0]["name"]
        q=source_preflight(a);self.assertEqual(q["source_name_counts"],[1,0,1]);self.assertFalse(q["source_name_join_admitted"])
    def test_preflight_duplicate_name(self):
        a=self.sample();a["m_QualitySettings"][1]["name"]="private_A"
        q=source_preflight(a);self.assertEqual(q["distinct_valid_names"],1);self.assertFalse(q["source_name_join_admitted"])
    def test_preflight_scalar_partition(self):
        a=self.sample();a["m_QualitySettings"][0]["anisotropicTextures"]="private"
        q=source_preflight(a);self.assertEqual(q["field_counts"][0],[0,1,1]);self.assertNotIn("private",json.dumps(q))
    def test_safe_diagnostic_code(self):
        self.assertEqual(diagnostic("export_yaml",ValueError("yaml_header")),"export_yaml:yaml_header")
        self.assertEqual(diagnostic("export_yaml",ValueError("private")),"export_yaml:unclassified")
    def test_safe_diagnostic_exception(self):
        self.assertEqual(diagnostic("source_class47",RuntimeError("private")),"source_class47:unclassified")


    def test_export_current_out_of_range(self):
        b=self.sample();b["m_CurrentQuality"]=2
        q=compare(self.sample(),b);self.assertEqual(q["selection_categories"],[7,0,0]);self.assertEqual(q["export_selection_index_categories"],[4,0,0]);self.assertTrue(q["invalid_selection_indices_detected"]);self.assertFalse(q["invalid_indices_coerced_or_repaired"])
    def test_export_current_wrong_type(self):
        b=self.sample();b["m_CurrentQuality"]=True
        self.assertEqual(compare(self.sample(),b)["export_selection_index_categories"][0],3)
    def test_export_negative_invalid_not_unknown(self):
        b=self.sample();b["m_CurrentQuality"]=-2
        self.assertEqual(compare(self.sample(),b)["export_selection_index_categories"][0],4)
    def test_invalid_platform_when_source_absent(self):
        b=self.sample();b["m_PerPlatformDefaultQuality"]={"Android":99}
        q=compare(self.sample(),b);self.assertEqual(q["selection_categories"][2],7);self.assertEqual(q["export_default_map_index_counts"],[0,0,0,1])
    def test_invalid_unrelated_platform_counted(self):
        b=self.sample();b["m_PerPlatformDefaultQuality"]={"private_platform":False,"Android":1}
        q=compare(self.sample(),b);self.assertEqual(q["selection_categories"],[4,0,1]);self.assertEqual(q["export_default_map_index_counts"],[1,0,1,0]);self.assertTrue(q["invalid_selection_indices_detected"]);self.assertNotIn("private_platform",json.dumps(q))
    def test_map_duplicates_remain_rejected(self):
        b=self.sample();b["m_PerPlatformDefaultQuality"]=[("Android",0),("Android",1)]
        with self.assertRaisesRegex(ValueError,"platform_key"):compare(self.sample(),b)
    def test_map_bad_shape_remains_rejected(self):
        b=self.sample();b["m_PerPlatformDefaultQuality"]=[{"Android":0}]
        with self.assertRaisesRegex(ValueError,"platform_map_shape"):compare(self.sample(),b)
    def test_both_invalid(self):
        a=self.sample();b=self.sample();a["m_CurrentQuality"]="private";b["m_CurrentQuality"]=2
        q=compare(a,b);self.assertEqual(q["selection_categories"][0],8);self.assertNotIn("private",json.dumps(q))
    def test_source_invalid(self):
        a=self.sample();a["m_CurrentQuality"]=-2
        self.assertEqual(compare(a,self.sample())["selection_categories"][0],6)
    def test_invalid_does_not_drop_scalar_comparison(self):
        b=self.sample();b["m_CurrentQuality"]=4;b["m_QualitySettings"][0]["anisotropicTextures"]=1
        q=compare(self.sample(),b);self.assertEqual(q["field_counts"][0],[1,0,1,0,0,0,0])

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--source-preflight",action="store_true")
    for k in ("source","zip2","project","prior","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_EXPORT_QUALITY_SETTINGS_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    stage="args"
    def mark(s):
        nonlocal stage
        stage=s
    try:
        need(all(getattr(a,k) is not None for k in ("source","zip2","prior","output")) and ((a.project is None)==a.source_preflight),"args")
        if a.source_preflight:
            data=source_data(a.source,a.zip2,a.prior,mark)
            mark("source_tier_schema");q=source_preflight(data)
            mark("rehash");pin(a.source);q.update(source_rehashed=True,source_bytes=1914356)
        else:q=observe(a.source,a.zip2,a.project,a.prior,mark)
        mark("output_scope");safe(a.output)
        need(not a.output.is_relative_to(a.zip2) and (a.project is None or not a.output.is_relative_to(a.project)),"output_scope")
        mark("output")
        with a.output.open("x",encoding="utf-8") as out:json.dump(q,out,sort_keys=True)
        print("GT_EXPORT_QUALITY_SETTINGS "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        print("GT_EXPORT_QUALITY_SETTINGS_INCONCLUSIVE="+diagnostic(stage,e));return 2
if __name__=="__main__":raise SystemExit(main())

"""Source-free, authored diagnostic candidates; never edit production settings."""
import argparse, copy, hashlib, json, re, unittest
from pathlib import Path

MAP, CURRENT, TIERS = "m_PerPlatformDefaultQuality", "m_CurrentQuality", "m_QualitySettings"

def need(ok, code):
    if not ok:
        raise ValueError(code)

def names(obj):
    rows=obj.get(TIERS)
    need(type(rows) is list and 1<=len(rows)<=64,"tiers")
    need(all(type(r) is dict and type(r.get("name")) is str and 0<len(r["name"])<=256 for r in rows),"names")
    n=[r["name"] for r in rows]
    need(len(set(n))==len(n),"duplicate_names")
    return n

def valid(i,n):
    return type(i) is int and 0<=i<n

def candidates(source,exported):
    # Authored model only. No inference, coercion, or output file mutation.
    need(type(source) is dict and type(exported) is dict,"shape")
    need(MAP not in source,"source_map_present")
    sn,en=names(source),names(exported)
    need(sn==en,"tier_order")
    si,ei=source.get(CURRENT),exported.get(CURRENT)
    need(valid(si,len(sn)) and valid(ei,len(en)) and si==ei,"current")
    m=exported.get(MAP)
    need(type(m) is dict and 0<len(m)<=128,"export_map")
    # Actual observed boundary is positive out-of-range only; reject explicit
    # unknown (-1), negative malformed entries, bool and other types.
    need(all(type(k) is str and 0<len(k)<=128 and type(v) is int and v>=0 for k,v in m.items()),"map_entry")
    kept={k:v for k,v in m.items() if valid(v,len(en))}
    need(0<len(kept)<len(m),"mixed_map")
    a,b=copy.deepcopy(exported),copy.deepcopy(exported)
    a[MAP],b[MAP]=kept,{}
    return a,b

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()

def public_audit(root,receipt):
    e=(root/"Source/AssetRipper.SourceGenerated.Extensions/QualitySettingsExtensions.cs").read_bytes()
    p=(root/"Source/AssetRipper.Processing/Editor/EditorFormatProcessor.cs").read_bytes()
    need(blob(e)=="94897cdbd41e718567df3b0ebda0a2437ff34580" and blob(p)=="d3e5c2af3a58fb6301c8b9c1982516b55c5be525","public_blob")
    t=e.decode("utf-8-sig");p=p.decode("utf-8-sig")
    need("settings.PerPlatformDefaultQuality?.SetDefaultPlatformQuality();" in t and t.count("dictionary.Clear();")==1 and "dictionary.Capacity = 14;" in t and "dictionary.Add(str, (int)qualityLevel);" in t,"map_rebuild")
    need(re.search(r"case IQualitySettings qualitySettings:\s*qualitySettings\.ConvertToEditorFormat\(\);",p) is not None,"editor_dispatch")
    pairs=re.findall(r"dictionary\.Add\(BuildTargetGroup\.(\w+), QualityLevel\.(\w+)\);",t)
    counts={k:sum(v==k for _,v in pairs) for k in ("Simple","Good","Fantastic")}
    need(len(pairs)==len(dict(pairs))==14 and counts=={"Simple":5,"Good":1,"Fantastic":8},"public_labels")
    need(dict(pairs).get("Android")=="Simple" and dict(pairs).get("Standalone")=="Fantastic","public_platforms")
    r=json.loads(receipt.read_text(encoding="utf-8"));q=r["observed"]
    need(r["run"]==48262315777 and r["conclusion"]=="success" and r["independent_aggregate_pass"] is True and r["private_cleanup_pass"] is True,"prior_receipt")
    need(q["source_default_map_present"] is False and q["source_default_map_entries"]==0 and q["export_default_map_present"] is True and q["export_default_map_entries"]==14 and q["export_default_map_index_counts"]==[6,0,0,8],"prior_map")
    need(q["source_selection_index_categories"]==[1,0,0] and q["export_selection_index_categories"]==[1,4,1] and q["selection_categories"]==[4,7,1],"prior_selection")
    need(q["exact_name_pairs"]==5 and q["exact_ordered_tier_names"] is True and len(q["field_counts"])==16 and all(sum(row)==5 and row[0]+row[1]==5 for row in q["field_counts"]),"prior_tiers")
    return {"status":"PUBLIC_EXPORTER_DEFAULT_TABLE_AGGREGATE_MATCH","prior_run":48262315777,"public_label_counts":counts,"actual_valid":6,"actual_out_of_range":8,"exact_enum_values_verified":False,"exact_private_row_values_verified":False,"original_default_inferred":False,"policy_selected":False,"unity":False,"production":False,"device":False,"XAPK":False}

class Controls(unittest.TestCase):
    def setUp(self):
        self.s={TIERS:[{"name":f"Authored{i}","other":i} for i in range(5)],CURRENT:2}
        self.e=copy.deepcopy(self.s)
        self.e[MAP]={**{f"Valid{i}":i%5 for i in range(6)},**{f"Invalid{i}":5 for i in range(8)}}
        self.e["unknown_field"]={"keep":[1,2]}
    def test_candidates(self):
        a,b=candidates(self.s,self.e)
        self.assertEqual(a[MAP],{k:v for k,v in self.e[MAP].items() if k.startswith("Valid")})
        self.assertEqual(b[MAP],{})
    def test_no_nonmap_delta(self):
        for c in candidates(self.s,self.e):
            self.assertEqual({k:v for k,v in c.items() if k!=MAP},{k:v for k,v in self.e.items() if k!=MAP})
    def test_inputs_unchanged(self):
        s,e=copy.deepcopy(self.s),copy.deepcopy(self.e)
        a,b=candidates(self.s,self.e)
        self.assertEqual((self.s,self.e),(s,e))
        a[TIERS][0]["other"]=99
        self.assertEqual(b[TIERS][0]["other"],0)
        self.assertEqual(self.e[TIERS][0]["other"],0)
    def test_source_map(self):
        self.s[MAP]={}
        with self.assertRaisesRegex(ValueError,"source_map_present"):candidates(self.s,self.e)
    def test_tier_order(self):
        self.e[TIERS].reverse()
        with self.assertRaisesRegex(ValueError,"tier_order"):candidates(self.s,self.e)
    def test_duplicate(self):
        self.e[TIERS][1]["name"]=self.e[TIERS][0]["name"]
        with self.assertRaisesRegex(ValueError,"duplicate_names"):candidates(self.s,self.e)
    def test_current_mismatch(self):
        self.e[CURRENT]=1
        with self.assertRaisesRegex(ValueError,"current"):candidates(self.s,self.e)
    def test_current_invalid(self):
        self.s[CURRENT]=True
        with self.assertRaisesRegex(ValueError,"current"):candidates(self.s,self.e)
    def test_unknown_default(self):
        self.e[MAP]["Invalid0"]=-1
        with self.assertRaisesRegex(ValueError,"map_entry"):candidates(self.s,self.e)
    def test_negative_default(self):
        self.e[MAP]["Invalid0"]=-2
        with self.assertRaisesRegex(ValueError,"map_entry"):candidates(self.s,self.e)
    def test_bool_default(self):
        self.e[MAP]["Invalid0"]=True
        with self.assertRaisesRegex(ValueError,"map_entry"):candidates(self.s,self.e)
    def test_string_default(self):
        self.e[MAP]["Invalid0"]="5"
        with self.assertRaisesRegex(ValueError,"map_entry"):candidates(self.s,self.e)
    def test_all_valid(self):
        self.e[MAP]={"Valid":0}
        with self.assertRaisesRegex(ValueError,"mixed_map"):candidates(self.s,self.e)
    def test_all_invalid(self):
        self.e[MAP]={"Invalid":5}
        with self.assertRaisesRegex(ValueError,"mixed_map"):candidates(self.s,self.e)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest",action="store_true")
    ap.add_argument("--upstream",type=Path)
    ap.add_argument("--receipt",type=Path)
    a=ap.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_QUALITY_DEFAULT_CANDIDATE_CONTROLS_PASS="+str(r.testsRun))
    elif a.upstream and a.receipt:
        print("GT_QUALITY_DEFAULT_PUBLIC_SOURCE "+json.dumps(public_audit(a.upstream,a.receipt),sort_keys=True))
    else:ap.error("choose --selftest or --upstream and --receipt")

if __name__=="__main__":
    main()

"""Private exact generated-default join and in-memory candidates; no production write."""
import argparse,copy,json,unittest
from pathlib import Path
from scripts.gt_original_export_quality_settings import (compare,source_data,exported,raw_default_map,levels,pin)
from scripts.gt_zip2_payloads import fingerprint,safe
from scripts.gt_quality_default_candidate import candidates,MAP,CURRENT,TIERS,need

PUBLIC_RECEIPT=Path("clients/GT/sessions/20261209-quality-exporter-exact-map-actual-48273385856.json")
ORIGINAL_RECEIPT=Path("clients/GT/sessions/20261209-original-export-quality-index-partition-actual-48262315777.json")
EDITOR_RECEIPT=Path("clients/GT/sessions/20261209-quality-default-unity-editor-actual-48270299646.json")

def load_receipts(public,original,editor):
    p=json.loads(public.read_text());o=json.loads(original.read_text());e=json.loads(editor.read_text())
    need(p["run"]==48273385856 and p["conclusion"]=="success" and p["independent_public_source_join"] is True and p["observed"]["clear_rebuild_controls"]==4,"public_receipt")
    q=p["observed"];m=q["public_map"]
    need(q["exact_enums"]=={"Simple":2,"Good":3,"Fantastic":5} and type(m) is dict and len(m)==14 and all(type(k) is str and type(v) is int for k,v in m.items()),"public_table")
    need(m["Android"]==2 and m["Standalone"]==5 and m["WebGL"]==3 and sorted(m.values())==[2]*5+[3]+[5]*8,"public_values")
    need(o["run"]==48262315777 and o["conclusion"]=="success" and o["independent_aggregate_pass"] is True and o["private_cleanup_pass"] is True,"original_receipt")
    need(e["run"]==48270299646 and e["conclusion"]=="success" and e["all_cleanup_pass"] is True and e["observed"]["tier_field_delta"]==[0,0,0] and e["observed"]["api_initial_indices"]==[2,2,2] and e["observed"]["policy_selected"] is False,"editor_receipt")
    return m,o["observed"]

def join(source,export,public):
    need(MAP not in source,"source_map_present")
    an,_=levels(source);bn,_=levels(export)
    need(len(an)==5 and an==bn,"five_exact_tiers")
    need(type(export.get(MAP)) is dict,"export_map_type")
    m=raw_default_map(export)
    need(all(type(v) is int for v in m.values()),"noninteger_map_value")
    shared=set(m)&set(public)
    eq=sum(m[k]==public[k] for k in shared)
    # Never admit a partial match, even when aggregate counts happen to agree.
    need(set(m)==set(public) and eq==len(public)==14,"exact_public_table_mismatch")
    before_a,before_b=copy.deepcopy(source),copy.deepcopy(export)
    a,b=candidates(source,export)
    need(source==before_a and export==before_b,"input_mutation")
    other=lambda x:{k:v for k,v in x.items() if k!=MAP}
    need(other(a)==other(b)==other(export),"nonmap_delta")
    need(a[MAP]=={k:v for k,v in public.items() if 0<=v<5} and b[MAP]=={},"candidate_partition")
    # Compare original fields again, with map/current independent.
    baseline=compare(source,export);ca=compare(source,a);cb=compare(source,b)
    for row in (ca,cb):
        need(row["field_counts"]==baseline["field_counts"] and row["exact_ordered_tier_names"] and row["selection_categories"][0]==4,"candidate_original_fields")
    return dict(status="OBSERVED_EXACT_ORIGINAL_EXPORT_PUBLIC_MAP_JOIN",exact_public_pairs=eq,
        exported_entries=len(m),source_map_present=False,source_tiers=5,
        exact_ordered_tier_names=True,original_field_matches=sum(row[0]+row[1] for row in baseline["field_counts"]),
        candidate_map_counts=[len(a[MAP]),len(b[MAP])],
        candidate_invalid_counts=[sum(not 0<=v<5 for v in c[MAP].values()) for c in (a,b)],
        candidate_nonmap_exact=[True,True],candidate_current_preserved=[True,True],
        input_objects_unchanged=True,private_values_exported=False,
        production=False,device=False,XAPK=False,policy_selected=False,
        original_runtime_verified=False,android_player_built=False)

def observe(args):
    m,prior=load_receipts(args.public,args.original,args.editor)
    a=source_data(args.source,args.zip2,args.source_prior,lambda _:None)
    f=args.project/"ProjectSettings/QualitySettings.asset";safe(f)
    need(f.is_file() and 0<f.stat().st_size<=1024*1024,"file")
    fp=fingerprint(f);raw=f.read_bytes()
    import hashlib
    need((len(raw),hashlib.sha256(raw).hexdigest())==fp,"read_pin")
    b=exported(raw)
    replay=compare(a,b);replay.update(source_prior_replayed=True,source_rehashed=True,export_quality_file_rehashed=True,export_quality_file_unchanged=True)
    need(replay==prior,"prior_exact_aggregate_replay")
    q=join(a,b,m)
    pin(args.source);need(fingerprint(f)==fp,"file_changed")
    q.update(prior_exact_aggregate_replayed=True,source_rehashed=True,export_file_unchanged=True)
    return q

class Controls(unittest.TestCase):
    def setUp(self):
        self.m,_=load_receipts(PUBLIC_RECEIPT,ORIGINAL_RECEIPT,EDITOR_RECEIPT)
        from scripts.gt_original_export_quality_settings import FIELDS
        self.a={TIERS:[{"name":"Authored"+str(i),**{k:i for k in FIELDS}} for i in range(5)],CURRENT:2}
        self.b=copy.deepcopy(self.a);self.b[MAP]=copy.deepcopy(self.m)
    def test_exact(self):
        q=join(self.a,self.b,self.m)
        self.assertEqual((q["exact_public_pairs"],q["original_field_matches"],q["candidate_map_counts"],q["candidate_invalid_counts"]),(14,80,[6,0],[0,0]))
    def test_same_count_wrong_value(self):
        self.b[MAP]["Android"]=3
        with self.assertRaisesRegex(ValueError,"exact_public_table_mismatch"):join(self.a,self.b,self.m)
    def test_same_count_wrong_key(self):
        self.b[MAP]["AuthoredReplacement"]=self.b[MAP].pop("WiiU")
        with self.assertRaisesRegex(ValueError,"exact_public_table_mismatch"):join(self.a,self.b,self.m)
    def test_swapped_values(self):
        self.b[MAP]["Android"],self.b[MAP]["WebGL"]=self.b[MAP]["WebGL"],self.b[MAP]["Android"]
        with self.assertRaisesRegex(ValueError,"exact_public_table_mismatch"):join(self.a,self.b,self.m)
    def test_bool(self):
        self.b[MAP]["Android"]=True
        with self.assertRaisesRegex(ValueError,"noninteger_map_value"):join(self.a,self.b,self.m)
    def test_source_map(self):
        self.a[MAP]={}
        with self.assertRaisesRegex(ValueError,"source_map_present"):join(self.a,self.b,self.m)
    def test_order(self):
        self.b[TIERS].reverse()
        with self.assertRaisesRegex(ValueError,"five_exact_tiers"):join(self.a,self.b,self.m)
    def test_current(self):
        self.b[CURRENT]=1
        with self.assertRaisesRegex(ValueError,"current"):join(self.a,self.b,self.m)
    def test_unchanged(self):
        before=copy.deepcopy((self.a,self.b));join(self.a,self.b,self.m);self.assertEqual((self.a,self.b),before)
    def test_extra(self):
        self.b[MAP]["AuthoredExtra"]=2
        with self.assertRaisesRegex(ValueError,"exact_public_table_mismatch"):join(self.a,self.b,self.m)
    def test_missing(self):
        del self.b[MAP]["Android"]
        with self.assertRaisesRegex(ValueError,"exact_public_table_mismatch"):join(self.a,self.b,self.m)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","project","source-prior","public","original","editor","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_EXACT_QUALITY_MAP_JOIN_CONTROLS_PASS="+str(r.testsRun));return
    try:
        q=observe(a)
        a.output.write_text(json.dumps(q,sort_keys=True)+"\n")
        print("GT_EXACT_QUALITY_MAP_JOIN "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_EXACT_QUALITY_MAP_JOIN_INCONCLUSIVE "+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()

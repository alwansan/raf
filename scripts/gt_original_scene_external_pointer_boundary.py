"""Read-only bounded exact external tuple census on the already visited G4 documents.
No scene expansion, projection, import or runtime resolution claim.
Only count partitions leave the private runner.
"""
import argparse,json,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
import yaml
from scripts.gt_original_scene_dependency_closure import (
    LABELS,DIRECT,closure,bucket,scan,inspect,parse_document,pointers,
    capture_pins,pairs,relative,fingerprint,read_json,need,
)
from scripts.gt_original_scene_consumer_admission import HEADER,LIMIT,safe
from scripts.gt_full_nonfft_scene_script_lineage import lineage_index
from scripts.gt_compute_same_export_identity import metas

TRACE=("absent","ambiguous","not_exportable","invalid_source","exact")
META=("absent","ambiguous","asset_missing_or_directory","unique_asset")
DEST=("not_unique_asset","type3_importer_opaque","type2_header_unavailable","type2_local_id_absent","type2_header_ambiguous_or_stripped","type2_class_unproven","type2_class_mismatch","type2_header_and_trace_class_exact")
PRIOR=("other","known_compute_exact","known_script_exact")
MAX_ASSET=32*1024*1024
MAX_META=1024*1024
MAX_HEADERS=65536
MAX_TRACE=256*1024*1024

def trace_match(rows):
    if not rows:return 0,None
    if len(rows)!=1:return 1,None
    r=rows[0]
    if r.get("exportable") is not True:return 2,None
    s=r.get("source");c=r.get("class_id")
    if not (type(s) is dict and set(s)=={"owner","path_id"} and isinstance(s["owner"],str)
            and 0<len(s["owner"])<=1024 and type(s["path_id"]) is int and s["path_id"]!=0
            and -2**63<=s["path_id"]<2**63 and type(c) is int and 0<c<=2**31-1):
        return 3,None
    return 4,c

def meta_match(paths):
    if not paths:return 0,None
    if len(paths)!=1:return 1,None
    m=paths[0];safe(m)
    need(m.is_file() and m.suffix==".meta" and 0<m.stat().st_size<=MAX_META,"meta_file")
    a=m.with_suffix("");safe(a)
    return (3,a) if a.is_file() else (2,None)

def header_match(path,local,cls):
    """Physical native YAML header only, never infer imported IDs from filenames."""
    safe(path)
    if not path.is_file() or not 0<path.stat().st_size<=MAX_ASSET:return 2
    with path.open("rb") as f:
        first=f.readline(1025);second=f.readline(1025)
        # Prior native ComputeShader text admission uses utf-8-sig. Permit only
        # a single leading UTF-8 BOM, retaining exact header and tuple checks.
        if first.startswith(b"\xef\xbb\xbf"):first=first[3:]
        if not re.fullmatch(rb"%YAML 1\.1\r?\n",first) or not re.fullmatch(rb"%TAG !u! tag:unity3d\.com,2011:\r?\n",second):return 2
        seen=set();hits=[];n=0
        while True:
            line=f.readline(LIMIT+1)
            if not line:break
            if len(line)>LIMIT:return 2
            if not line.startswith(b"---"):continue
            m=HEADER.fullmatch(line)
            if not m:return 2
            n+=1
            if n>MAX_HEADERS:return 2
            c,i=int(m[1]),int(m[2])
            if i==0 or not -2**63<=i<2**63:return 2
            if i in seen:return 4
            seen.add(i)
            if i==local:hits.append((c,line.rstrip(b"\r\n").endswith(b" stripped")))
        if not n:return 2
        if not hits:return 3
        if len(hits)!=1 or hits[0][1]:return 4
        if cls is None:return 5
        return 7 if hits[0][0]==cls else 6

def classify(key,index,metadata,known,project):
    g,local,t=key
    tr,c=trace_match(index.get(key,()))
    meta,asset=meta_match(metadata.get(g,()))
    if asset is None:return (tr,meta,0,0)
    dst=1 if t==3 else header_match(asset,local,c)
    candidate=known.get(key)
    # A known tuple must also be the exact previously pinned path and class.
    role=0
    if candidate is not None and tr==4 and asset==project/candidate[1] and c==candidate[2]:
        if candidate[0]==1 and dst==7:role=1
        elif candidate[0]==2 and t==3:role=2
    return tr,meta,dst,role

def collect(headers,seeds,load):
    refs=Counter()
    def capture(ids):
        docs=load(ids)
        need(set(docs)==ids,"capture_partition")
        for local,body in docs.items():
            try:r=pointers(parse_document(body,LABELS[headers[local][0]]))
            except (ValueError,UnicodeError,yaml.YAMLError,RecursionError):continue
            for _,(file,g,t) in r:
                if g is not None:refs[(g,file,t)]+=1
        return docs
    old=closure(headers,seeds,capture)
    need([sum(n for (_,_,t),n in refs.items() if t==k) for k in (2,3)]==old["external_edges"],"external_occurrences")
    need(len(refs)==old["distinct_external"],"external_distinct")
    return old,refs

def scene(path,rows,targets,script_guid):
    by=defaultdict(list)
    for r in rows:by[r["scene_local_id"]].append(r)
    guids=set(targets);headers,docs=scan(path,set(by),guids);direct=[0]*len(DIRECT)
    for local,body in docs.items():
        need(headers[local]==(114,False),"consumer_identity")
        _,links,_=inspect(body,local,by[local],guids,script_guid)
        for target,cat in links:
            if cat=="other_local":direct[bucket(headers.get(target))]+=1
    def load(ids):
        h,d=scan(path,ids,guids);need(h==headers,"header_replay");return d
    old,refs=collect(headers,set(by),load)
    old["direct_other_local_partition"]=direct
    return old,refs

def partition(refs,classified):
    distinct=[[0]*len(x) for x in (TRACE,META,DEST,PRIOR)]
    occurrences=[[0]*len(x) for x in (TRACE,META,DEST,PRIOR)]
    cross=[[0]*len(DEST) for _ in (2,3)]
    for key,n in refs.items():
        need(type(n) is int and n>0,"edge_count")
        row=classified[key]
        for i,b in enumerate(row):
            need(type(b) is int and 0<=b<len(distinct[i]),"category")
            distinct[i][b]+=1;occurrences[i][b]+=n
        cross[key[2]-2][row[2]]+=n
    need(all(sum(x)==len(refs) for x in distinct) and all(sum(x)==sum(refs.values()) for x in occurrences),"partition")
    return dict(distinct_tuples=len(refs),occurrences=sum(refs.values()),distinct_partitions=distinct,occurrence_partitions=occurrences,type_destination_occurrence_matrix=cross)

# Fixed authored codes only; never stringify private exceptions or export paths.
FAILURE_CODES=frozenset((
    "prior","frontier","prior_replay","capture","capture_partition","scene_pin",
    "consumer_identity","header_replay","external_occurrences","external_distinct",
    "scene_rehash","exact_closure","population","types","trace_size","trace_shape",
    "trace_bound","trace_row","assets_root","meta_population_bound","meta_total_bound",
    "ambiguous_meta_guid","selected_file_bound","meta_file","edge_count","category",
    "partition","prior_known_occurrences","scene_partition","selected_rehash",
    "meta_replay","capture_replay","symlinked_original_or_stage",
    "hardlinked_original_or_stage","unexpected_source_or_stage_kind",
))
def failure_code(exc):
    if type(exc) is ValueError and len(exc.args)==1 and type(exc.args[0]) is str and exc.args[0] in FAILURE_CODES:
        return exc.args[0]
    if isinstance(exc,json.JSONDecodeError):return "private_json_error"
    if isinstance(exc,UnicodeError):return "private_unicode_error"
    if isinstance(exc,OSError):return "private_os_error"
    if isinstance(exc,KeyError):return "private_key_error"
    if isinstance(exc,TypeError):return "private_type_error"
    if isinstance(exc,ValueError):return "other_private_value_error"
    return "other_private_error"

def known_boundary(total):
    need(total["occurrence_partitions"][3][1]>=9 and total["occurrence_partitions"][3][2]>=9,"prior_known_occurrences")

def failure_report(stage,exc,total=None):
    r=dict(status="INCONCLUSIVE_G4_BOUNDED_EXTERNAL_POINTER_BOUNDARY",
           failure_stage=stage,failure_code=failure_code(exc),production=False,device=False,XAPK=False)
    # Only validated count partitions, never coordinates/paths/identifiers.
    if stage in ("classify_prior_known","classify_scene_partition") and total is not None:
        r["diagnostic_global_aggregate"]=total
        r["diagnostic_only"]=True
        r["original_export_unchanged"]=False # final rehash was not reached
    return r

def observe(a):
    stage="prior";total=None
    try:
        old=read_json(a.prior_receipt,65536);end=read_json(a.frontier_receipt,65536)
        need(old["run"]==47615118116 and old["conclusion"]=="success" and old["cleanup_pass"] is True and old["independent_aggregate_pass"] is True,"prior")
        need(end["run"]==47648827119 and end["conclusion"]=="success" and end["cleanup_pass"] is True and end["whole_frontier_verified"] is True and end["reciprocal_pairs"]==6520 and end["unresolved_pairs"]==0,"frontier")
        need(read_json(a.replay,65536)==old["observed"],"prior_replay")
        stage="capture"
        p=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        wanted=capture_pins(a,p);need(len(wanted)==9,"capture")
        results=[];all_refs=Counter()
        for rel in sorted({r["scene_rel"] for r in p["rows"]}):
            path=a.project/relative(rel);need(fingerprint(path)==tuple(p["files"][rel]),"scene_pin")
            q,refs=scene(path,[r for r in p["rows"] if r["scene_rel"]==rel],p["targets"],p["query"]["guid"])
            results.append((q,refs));all_refs.update(refs)
            need(fingerprint(path)==tuple(p["files"][rel]),"scene_rehash")
        need(sorted((q for q,_ in results),key=lambda q:json.dumps(q,sort_keys=True))==old["observed"]["scene_aggregates"],"exact_closure")
        need(len(results)==3 and sorted(len(r) for _,r in results)==[3,3,4] and sum(all_refs.values())==31,"population")
        need([sum(n for (_,_,t),n in all_refs.items() if t==k) for k in (2,3)]==[18,13],"types")
        stage="trace_and_meta"
        safe(a.trace);need(0<a.trace.stat().st_size<=MAX_TRACE,"trace_size")
        trace=json.loads(a.trace.read_bytes());index=lineage_index(trace)
        selected={g for g,_,_ in all_refs};metadata=metas(a.project/"Assets",selected)
        known={(g,7200000,2):(1,relative(v),72) for g,v in p["targets"].items()}
        q=p["query"];known[(q["guid"],11500000,3)]=(2,relative(q["path"]),115)
        # Pin only the selected metadata and physical assets; never publish paths/digests.
        selected_files=set()
        for paths in metadata.values():
            for m in paths:
                safe(m);selected_files.add(m)
                f=m.with_suffix("");safe(f)
                if f.is_file():selected_files.add(f)
        need(len(selected_files)<=64 and sum(f.stat().st_size for f in selected_files)<=512*1024*1024,"selected_file_bound")
        pins={f:fingerprint(f) for f in selected_files}
        stage="classify_tuple"
        classified={k:classify(k,index,metadata,known,a.project) for k in all_refs}
        stage="classify_partition"
        total=partition(all_refs,classified)
        rows=[partition(r,classified) for _,r in results]
        stage="classify_prior_known"
        known_boundary(total)
        stage="classify_scene_partition"
        need(sum(x["distinct_tuples"] for x in rows)==10 and sum(x["occurrences"] for x in rows)==31,"scene_partition")
        stage="rehash"
        need({f:fingerprint(f) for f in selected_files}==pins,"selected_rehash")
        need(metas(a.project/"Assets",selected)==metadata,"meta_replay")
        need(capture_pins(a,p)==wanted and pairs(p["rows"],p["query"],p["targets"])==wanted,"capture_replay")
        return dict(status="OBSERVED_G4_BOUNDED_EXTERNAL_POINTER_BOUNDARY",scene_count=3,prior_frontier_reciprocal=6520,prior_closure_replayed=True,visited_documents=192,global_aggregate=total,scene_aggregates=sorted(rows,key=lambda q:json.dumps(q,sort_keys=True)),partition_columns=[list(x) for x in (TRACE,META,DEST,PRIOR)],type_rows=[2,3],original_export_unchanged=True,physical_selected_files_rehashed=len(pins),complete_scene_closure_verified=False,external_runtime_resolution_verified=False,all_external_dependencies_verified=False,projection_authorized=False,original_scene_loaded=False,dispatch_executed=False,production=False,device=False,XAPK=False)
    except Exception as exc:
        return failure_report(stage,exc,total)

class Controls(unittest.TestCase):
    def row(self,**kwargs):
        r=dict(exportable=True,class_id=72,source=dict(owner="fixture",path_id=8));r.update(kwargs);return r
    def file(self,root,lines):
        p=root/"x.asset";p.write_bytes(b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"+lines);return p
    def test_trace_absent(self):self.assertEqual(trace_match([]),(0,None))
    def test_trace_duplicate(self):self.assertEqual(trace_match([self.row(),self.row()]),(1,None))
    def test_trace_nonexportable(self):self.assertEqual(trace_match([self.row(exportable=False)]),(2,None))
    def test_trace_bad_source(self):self.assertEqual(trace_match([self.row(source={"owner":"fixture","path_id":True})]),(3,None))
    def test_trace_exact(self):self.assertEqual(trace_match([self.row()]),(4,72))
    def test_meta_missing(self):self.assertEqual(meta_match([]),(0,None))
    def test_meta_duplicate(self):self.assertEqual(meta_match([Path("a"),Path("b")]),(1,None))
    def test_meta_orphan(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.asset.meta";p.write_text("guid: authored\n");self.assertEqual(meta_match([p]),(2,None))
    def test_native_exact(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(header_match(self.file(Path(d),b"--- !u!72 &7200000\nComputeShader:\n"),7200000,72),7)
    def test_native_local_id_not_inferred(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(header_match(self.file(Path(d),b"--- !u!72 &7200001\nComputeShader:\n"),7200000,72),3)
    def test_native_wrong_class(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(header_match(self.file(Path(d),b"--- !u!114 &7200000\nMonoBehaviour:\n"),7200000,72),6)
    def test_native_class_unproven(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(header_match(self.file(Path(d),b"--- !u!72 &7200000\nComputeShader:\n"),7200000,None),5)
    def test_native_stripped(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(header_match(self.file(Path(d),b"--- !u!72 &7200000 stripped\nComputeShader:\n"),7200000,72),4)
    def test_native_duplicate(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(header_match(self.file(Path(d),b"--- !u!72 &7200000\nComputeShader:\n--- !u!72 &7200000\nComputeShader:\n"),7200000,72),4)
    def test_opaque_importer(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);a=r/"fixture.cs";a.write_text("class Fixture {}");m=r/"fixture.cs.meta";m.write_text("guid: authored\n");k=("a"*32,11500000,3)
            self.assertEqual(classify(k,{k:[self.row(class_id=115)]},{k[0]:[m]},{},r),(4,3,1,0))
            self.assertEqual(classify(k,{k:[self.row(class_id=115)]},{k[0]:[m]},{k:(2,"fixture.cs",115)},r),(4,3,1,2))
    def test_no_cross_type_or_local_alias(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);a=self.file(r,b"--- !u!72 &7200000\nComputeShader:\n");m=a.with_suffix(".asset.meta");m.write_text("guid: authored\n");k=("a"*32,7200000,2)
            self.assertEqual(classify(k,{(k[0],k[1],3):[self.row()]},{k[0]:[m]},{},r),(0,3,5,0))
            self.assertEqual(classify(k,{(k[0],k[1]+1,2):[self.row()]},{k[0]:[m]},{},r),(0,3,5,0))
    def test_partition(self):
        a=("a"*32,1,2);b=("b"*32,2,3);q=partition(Counter({a:6,b:3}),{a:(4,3,7,1),b:(4,3,1,2)})
        self.assertEqual((q["distinct_tuples"],q["occurrences"]),(2,9));self.assertEqual(q["occurrence_partitions"][3],[0,6,3])
    def test_non_yaml(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"binary.asset";p.write_bytes(b"\x00\x01");self.assertEqual(header_match(p,1,72),2)

    def test_utf8_bom_native_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.file(Path(d),b"--- !u!72 &7200000\nComputeShader:\n")
            p.write_bytes(b"\xef\xbb\xbf"+p.read_bytes())
            self.assertEqual(header_match(p,7200000,72),7)
    def test_utf8_bom_crlf_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.file(Path(d),b"--- !u!72 &7200000\nComputeShader:\n")
            p.write_bytes(b"\xef\xbb\xbf"+p.read_bytes().replace(b"\n",b"\r\n"))
            self.assertEqual(header_match(p,7200000,72),7)
    def test_double_bom_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.file(Path(d),b"--- !u!72 &7200000\nComputeShader:\n")
            p.write_bytes(b"\xef\xbb\xbf\xef\xbb\xbf"+p.read_bytes())
            self.assertEqual(header_match(p,7200000,72),2)
    def test_known_partition_shortfall_diagnostic(self):
        k=("a"*32,7200000,2);r=("b"*32,11500000,3)
        q=partition(Counter({k:9,r:9}),{k:(4,3,2,0),r:(4,3,1,2)})
        with self.assertRaisesRegex(ValueError,"prior_known_occurrences") as caught:known_boundary(q)
        failure=failure_report("classify_prior_known",caught.exception,q)
        self.assertEqual(failure["failure_code"],"prior_known_occurrences")
        self.assertEqual(failure["diagnostic_global_aggregate"]["occurrence_partitions"][3],[9,0,9])
        self.assertFalse(failure["original_export_unchanged"])
        self.assertTrue(failure["diagnostic_only"])
        self.assertFalse(failure["status"].startswith("OBSERVED_"))
    def test_known_partition_pass(self):
        k=("a"*32,7200000,2);r=("b"*32,11500000,3)
        known_boundary(partition(Counter({k:9,r:9}),{k:(4,3,7,1),r:(4,3,1,2)}))
    def test_private_failure_no_leak(self):
        for exc in (ValueError("/private/source/identifier"),KeyError("private_guid"),OSError("private_path")):
            result=failure_report("classify_tuple",exc,{"private":"must not leak"})
            self.assertNotIn("diagnostic_global_aggregate",result)
            self.assertNotIn("identifier",json.dumps(result))
            self.assertNotIn("private_guid",json.dumps(result))
            self.assertNotIn("private_path",json.dumps(result))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    for k in ("project","scratch","trace","prior-receipt","frontier-receipt","replay","output"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_G4_EXTERNAL_POINTER_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    need(all(getattr(a,k.replace("-","_")) is not None for k in ("project","scratch","trace","prior-receipt","frontier-receipt","replay","output","run")),"args")
    q=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
    print("GT_G4_ORIGINAL_EXTERNAL_POINTER_BOUNDARY "+json.dumps(q,sort_keys=True))
    return 0 if q["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())

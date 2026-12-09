"""Prove exact original EyeHistogram class72 migration in a fresh private export.
No original binary or paths are published; no runtime or Player proof.
"""
import argparse,contextlib,hashlib,io,json,re,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts.gt_zip2_payloads import manifest,fingerprint,safe
from scripts.gt_compute_typed_program_census import OWNERS,PINS,entries
from scripts.gt_compute_same_export_identity import metas,document,CATEGORIES
from scripts.gt_full_nonfft_scene_script_lineage import lineage_index
from scripts.verify_export_lineage import identity,pointer
from scripts.gt_install_original_compute_resources import snapshot
from scripts.gt_original_postfx_same_export_transaction import need
from scripts.restore_postfx_compute import restore,verified_source
from scripts.restore_postfx_shaders import download,PREFIX,INCLUDES,sources
from scripts.restore_tmp_shaders import rewrite_includes

TARGET="EyeHistogram"
DEST="Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute"
KERNELS={"KEyeHistogram","KEyeHistogramClear"}
def source_target(root,zip2):
    import UnityPy
    records=manifest(zip2);seen=set();hits=[]
    for owner,pin in OWNERS.items():
        p=root/owner;safe(p)
        need(records.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(p)==pin,"source_owner")
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for o in env.file.objects.values():
                if o.type.name!="ComputeShader":continue
                k=(owner,int(o.path_id));need(k in PINS and k not in seen,"source_population");seen.add(k)
                digest,n=PINS[k];need(hashlib.sha256(o.get_raw_data()).hexdigest()==digest,"source_object")
                t=o.read_typetree();ks=entries(t,n)
                if t.get("m_Name")==TARGET:
                    names=[x["name"] for x in ks]
                    need(n==2 and set(names)==KERNELS,"source_kernels")
                    hits.append((k,names))
            del env
        need(fingerprint(p)==pin,"source_rehash")
    need(seen==set(PINS) and len(hits)==1,"source_target")
    return hits[0]
def exact_target(project,trace,key):
    index=lineage_index(trace)
    rows=[r for r in trace["objects"] if r.get("class_id")==72 and identity(r["source"])==key]
    need(len(rows)==1 and rows[0].get("exportable") is True,"source_trace")
    f,g,t=pointer(rows[0]["export"])
    need((f,t)==(7200000,"2") and int(g,16)!=0 and len(index.get((g,f,2),[]))==1,"trace_tuple")
    # Fail closed even when a different class or local ID shares this GUID.
    all_guid=[r for r in trace["objects"] if isinstance(r.get("export"),dict) and isinstance(r["export"].get("guid"),str) and r["export"]["guid"].lower()==g]
    need(len(all_guid)==1,"trace_guid_collision")
    md=metas(project/"Assets",{g});need(len(md.get(g,[]))==1,"meta_identity")
    old=md[g][0].with_suffix("");safe(old)
    need(document(old,TARGET)==CATEGORIES[-1] and list((project/"Assets").rglob("EyeHistogram.asset"))==[old],"document_identity")
    return old,g
def migration(project,backup,old,g,raw,include_sources,original_names):
    need(project.is_absolute() and backup.is_absolute() and not backup.exists() and not backup.is_relative_to(project),"migration_scope")
    before=snapshot(project);files,dirs=before
    output=project/DEST;om=Path(str(output)+".meta");oldmeta=Path(str(old)+".meta")
    original=old.read_bytes();meta=oldmeta.read_bytes()
    inc={}
    for n in ("Common.cginc","EyeAdaptation.cginc"):
        p=project/INCLUDES/n;safe(p)
        expected=rewrite_includes(include_sources[n],include_sources,INCLUDES).encode("utf-8")
        need(p.read_bytes()==expected,"include_identity");inc[n]=p.read_text()
    text=verified_source(raw);program=rewrite_includes(text,inc,INCLUDES).encode("utf-8")
    names=re.findall(r"(?m)^#pragma kernel (\w+)",text)
    need(len(names)==2 and set(names)==set(original_names)==KERNELS,"vendor_kernel_join")
    importer=("fileFormatVersion: 2\nguid: "+g+"\nComputeShaderImporter:\n  externalObjects: {}\n  currentAPIMask: 4\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode("utf-8")
    expected=dict(files)
    for p in (old,oldmeta):need(expected.pop(p.relative_to(project).as_posix())==fingerprint(p),"old_pin")
    newdirs=set()
    for p,b in ((output,program),(om,importer)):
        safe(p);r=p.relative_to(project).as_posix()
        need(r not in files and not p.exists(),"destination_conflict")
        expected[r]=(len(b),hashlib.sha256(b).hexdigest())
        for parent in p.parents:
            if parent==project:break
            r=parent.relative_to(project).as_posix()
            if r not in dirs:newdirs.add(r)
    restore(project,backup,raw)
    saved=backup/old.relative_to(project)
    need(saved.read_bytes()==original and Path(str(saved)+".meta").read_bytes()==meta,"backup_exact")
    need(not old.exists() and not oldmeta.exists() and output.read_bytes()==program and om.read_bytes()==importer,"output_identity")
    need(metas(project/"Assets",{g})=={g:[om]},"unique_migrated_guid")
    need(snapshot(project)==(expected,dirs|newdirs),"migration_snapshot")
    return dict(original_kernel_names_match=2,kernel_order_match=original_names==names,original_export_guid_preserved=True,original_meta_backup_exact=True,original_asset_backup_exact=True,unique_resource_path=True,exact_migration_delta=True,old_asset_removed=True,vendor_source_authenticated=True,original_type2_fileid=7200000,imported_local_fileid_verified=False,original_program_equivalence=False)
def run(a):
    p=json.loads(a.prior.read_text())
    need(p["run"]==46813075704 and p["conclusion"]=="success" and p["vendor_verification"]["compute_kernels"]==2 and p["official_job_log_verified"],"prior")
    r=json.loads(a.retained.read_text())
    need(r["status"]=="INSTALLED_ORIGINAL_POSTFX_EXACT_EXPORT_VENDOR_PROGRAMS" and r["installation_retained"] and r["target_counts"]==[0,0,0,0,0,0,14] and r["no_generated_fallbacks"] and r["source_and_trace_rehashed"],"retained")
    key,names=source_target(a.source,a.zip2)
    safe(a.trace);trace_pin=fingerprint(a.trace);need(0<trace_pin[0]<=256*1024*1024,"trace_bound")
    trace=json.loads(a.trace.read_text());old,g=exact_target(a.project,trace,key)
    vendor,includes,_=sources(json.loads(a.vendor_manifest.read_text()),download)
    need(len(vendor)==len(includes)==14,"vendor_population")
    raw=download(PREFIX+"EyeHistogram.compute")
    q=migration(a.project,a.backup,old,g,raw,includes,names)
    need(fingerprint(a.trace)==trace_pin and all(fingerprint(a.source/owner)==pin for owner,pin in OWNERS.items()),"source_rehash")
    return dict(q,status="OBSERVED_POSTFX_HISTOGRAM_SAME_EXPORT_MIGRATION",original_owners=3,original_objects_authenticated=9,exact_source_trace_meta_target=1,source_and_trace_rehashed=True,shader_install_retained=True,unity=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def fixture(self,root):
        project=root/"project";old=project/"Assets/ComputeShader/EyeHistogram.asset";old.parent.mkdir(parents=True)
        old.write_text("%YAML 1.1\n--- !u!72 &7200000\nComputeShader:\n  m_Name: EyeHistogram\n")
        g="a"*32;Path(str(old)+".meta").write_text("fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter: {}\n")
        k=("resources.assets",1);r=dict(class_id=72,source=dict(owner=k[0],path_id=k[1]),exportable=True,export=dict(file_id=7200000,guid=g,type=2))
        return project,old,g,k,dict(schema_version=1,export_instance="b"*32,objects=[r])
    def test_exact(self):
        with tempfile.TemporaryDirectory() as t:
            p,o,g,k,tr=self.fixture(Path(t));self.assertEqual(exact_target(p,tr,k),(o,g))
    def test_absent(self):
        with tempfile.TemporaryDirectory() as t:
            p,o,g,k,tr=self.fixture(Path(t));tr["objects"]=[]
            with self.assertRaises(ValueError):exact_target(p,tr,k)
    def test_wrong_tuple(self):
        with tempfile.TemporaryDirectory() as t:
            p,o,g,k,tr=self.fixture(Path(t));tr["objects"][0]["export"]["type"]=3
            with self.assertRaisesRegex(ValueError,"trace_tuple"):exact_target(p,tr,k)
    def test_foreign_guid(self):
        with tempfile.TemporaryDirectory() as t:
            p,o,g,k,tr=self.fixture(Path(t));tr["objects"].append(dict(class_id=21,source=dict(owner="other",path_id=2),exportable=True,export=dict(file_id=2100000,guid=g,type=2)))
            with self.assertRaisesRegex(ValueError,"trace_guid_collision"):exact_target(p,tr,k)
    def test_duplicate_meta(self):
        with tempfile.TemporaryDirectory() as t:
            p,o,g,k,tr=self.fixture(Path(t));(p/"Assets/other.asset.meta").write_bytes(Path(str(o)+".meta").read_bytes())
            with self.assertRaisesRegex(ValueError,"meta_identity"):exact_target(p,tr,k)
    def test_wrong_name(self):
        with tempfile.TemporaryDirectory() as t:
            p,o,g,k,tr=self.fixture(Path(t));o.write_text(o.read_text().replace("EyeHistogram","Other"))
            with self.assertRaisesRegex(ValueError,"document_identity"):exact_target(p,tr,k)
    def test_migration(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p,o,g,k,tr=self.fixture(root)
            inc={"Common.cginc":"// common","EyeAdaptation.cginc":"#define HISTOGRAM_BINS 64\n#define HISTOGRAM_THREAD_X 16\n#define HISTOGRAM_THREAD_Y 16\n"}
            for n,v in inc.items():
                x=p/INCLUDES/n;x.parent.mkdir(parents=True,exist_ok=True);x.write_text(v)
            text='#include "Common.cginc"\n#include "EyeAdaptation.cginc"\n#pragma kernel KEyeHistogram\n#pragma kernel KEyeHistogramClear\n'
            with patch(__name__+".verified_source",return_value=text),patch("scripts.restore_postfx_compute.verified_source",return_value=text):
                q=migration(p,root/"backup",o,g,b"fixture",inc,["KEyeHistogram","KEyeHistogramClear"])
            self.assertTrue(q["exact_migration_delta"]);self.assertTrue(q["original_export_guid_preserved"]);self.assertFalse(q["imported_local_fileid_verified"])
    def test_include_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p,o,g,k,tr=self.fixture(root)
            x=p/INCLUDES/"Common.cginc";x.parent.mkdir(parents=True);x.write_text("// wrong")
            before=snapshot(p)
            with self.assertRaisesRegex(ValueError,"include_identity"):migration(p,root/"backup",o,g,b"fixture",{"Common.cginc":"// correct"},list(KERNELS))
            self.assertEqual(snapshot(p),before)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","project","trace","prior","retained","vendor-manifest","backup","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_POSTFX_HISTOGRAM_SAME_EXPORT_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        for p in (a.source,a.zip2,a.project,a.trace,a.prior,a.retained,a.vendor_manifest,a.backup,a.output):safe(p)
        need(not a.output.exists() and not a.output.is_relative_to(a.project),"output_scope")
        q=run(a)
        with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_POSTFX_HISTOGRAM_SAME_EXPORT "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        allowed={"prior","retained","source_owner","source_population","source_object","source_kernels","source_rehash","source_target","source_trace","trace_tuple","trace_guid_collision","meta_identity","document_identity","migration_scope","include_identity","vendor_kernel_join","old_pin","destination_conflict","backup_exact","output_identity","unique_migrated_guid","migration_snapshot","trace_bound","vendor_population","output_scope"}
        print("GT_POSTFX_HISTOGRAM_SAME_EXPORT_INCONCLUSIVE="+(str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__));return 2
if __name__=="__main__":raise SystemExit(main())

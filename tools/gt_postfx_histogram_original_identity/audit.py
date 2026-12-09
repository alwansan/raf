"""Actual same-export class72 identity projected into private one-kernel Android import. No original assets published."""
import argparse
import json
import re
import tempfile
import unittest
from pathlib import Path
from tools.gt_postfx_histogram_android_bundle import audit as b
from tools.gt_postfx_vendor_android_bundle.audit import need,sha,write,record
from scripts.gt_zip2_payloads import safe

import contextlib,hashlib,io
from scripts.gt_compute_typed_program_census import OWNERS,PINS,entries
from scripts.gt_zip2_payloads import manifest,fingerprint
from scripts.gt_postfx_histogram_same_export import exact_target
from scripts.restore_postfx_compute import restore
from scripts.restore_postfx_shaders import download,PREFIX
from tools.gt_postfx_histogram_single_kernel import audit as single

TARGET="EyeHistogram"
DIRECTIVE=single.DIRECTIVE
PATTERN=single.PATTERN
one_entry=single.one_entry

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
                    need(n==1 and names==["KEyeHistogram"] and ks[0]["variantMap"][0][1].get("threadGroupSize")==[16,16,1],"source_kernels")
                    hits.append((k,names))
            del env
        need(fingerprint(p)==pin,"source_rehash")
    need(seen==set(PINS) and len(hits)==1,"source_target")
    return hits[0]

def importer(guid):
    need(re.fullmatch(r"[a-f0-9]{32}",guid) is not None and int(guid,16)!=0 and guid!=single.GUID,"export_guid")
    return single.META.replace(single.GUID.encode(),guid.encode(),1)

def project_migration(project,private,old,export,guid,packet,raw):
    oldmeta=Path(str(old)+".meta")
    safe(old);safe(oldmeta)
    oldpin=fingerprint(old);metapin=fingerprint(oldmeta)
    dest=project/b.DEST;dm=Path(str(dest)+".meta")
    candidate=dest.read_bytes();need(sha(candidate)==packet["computeSha256"] and dm.read_bytes()==single.META,"authored_stage")
    rel=old.relative_to(export)
    p=project/rel;pm=Path(str(p)+".meta")
    need(p!=dest and not p.exists() and not pm.exists(),"projection_conflict")
    safe(p);safe(pm)
    write(p,old.read_bytes());write(pm,oldmeta.read_bytes())
    need(fingerprint(p)==oldpin and fingerprint(pm)==metapin,"projection_identity")
    dest.unlink();dm.unlink()
    backup=private/"original-backup"
    restore(project,backup,raw)
    two=dest.read_bytes()
    need(sha(two)==packet["baseComputeSha256"] and one_entry(two)==candidate,"program_delta")
    need(dm.read_bytes()==importer(guid),"migration_meta")
    saved=backup/rel
    need(fingerprint(saved)==oldpin and fingerprint(Path(str(saved)+".meta"))==metapin,"backup_exact")
    need(not p.exists() and not pm.exists(),"old_removed")
    dest.write_bytes(candidate)
    need(dest.read_bytes()==candidate and dm.read_bytes()==importer(guid),"candidate_exact")
    need(fingerprint(old)==oldpin and fingerprint(oldmeta)==metapin,"export_rehash")
    return dict(exact_original_projection=True,exact_backup_pair=True,original_export_pair_unchanged=True,unique_original_export_guid=True,original_type2_fileid=7200000,private_migration=True)

def stage(a):
    for p in (a.source,a.zip2,a.export,a.trace,a.project,a.private,a.out,a.single_prior):safe(p)
    need(not a.out.exists() and not a.out.is_relative_to(a.project) and not a.project.exists(),"output_scope")
    prior=json.loads(a.single_prior.read_text())
    need(prior["run"]==48247232968 and prior["conclusion"]=="success" and prior["observed"]["gather_module_exact"],"single_prior")
    key,names=source_target(a.source,a.zip2);need(names==["KEyeHistogram"],"source_kernels")
    tp=fingerprint(a.trace);need(0<tp[0]<=256*1024*1024,"trace_bound")
    old,guid=exact_target(a.export,json.loads(a.trace.read_text()),key)
    single.stage(a)
    packet_path=a.private/"input.json";packet=json.loads(packet_path.read_text())
    raw=download(PREFIX+"EyeHistogram.compute")
    q=project_migration(a.project,a.private,old,a.export,guid,packet,raw)
    editor=a.project/"Assets/Editor/PostfxHistogramBundle.cs"
    editor.write_bytes((Path(__file__).parent/"PostfxHistogramBundle.cs").read_bytes())
    packet["expectedGuid"]=guid;packet["metaSha256"]=sha(importer(guid))
    packet["files"]=[record(a.project/x["path"],a.project,(a.project/x["path"]).read_bytes()) for x in packet["files"]]
    need(len(packet["files"])==18,"stage_count")
    need(fingerprint(a.trace)==tp and all(fingerprint(a.source/owner)==pin for owner,pin in OWNERS.items()),"source_rehash")
    q.update(status="OBSERVED_POSTFX_HISTOGRAM_ORIGINAL_EXPORT_PROJECTION",original_owners=3,original_objects_authenticated=9,exact_source_trace_meta_target=1,source_and_trace_rehashed=True,full_export_mutated=False,original_guid_imported=False,production=False,device=False,XAPK=False)
    packet["originalProjection"]=q
    packet_path.write_text(json.dumps(packet,sort_keys=True))
    write(a.out,json.dumps(q,sort_keys=True).encode())
    print("GT_HISTOGRAM_ORIGINAL_EXPORT_PROJECTION "+json.dumps(q,sort_keys=True))

def route(tree):
    need(tree.get("m_Name")=="EyeHistogram","compute_name")
    vs=tree.get("variants");need(type(vs) is list and len(vs)==1,"variant_count")
    ks=vs[0].get("kernels");need(type(ks) is list and len(ks)==1,"kernel_count")
    k=ks[0];need(k.get("name")=="KEyeHistogram","kernel_name")
    need(k.get("globalKeywords")==[] and k.get("localKeywords")==[],"kernel_keywords")
    vm=k.get("variantMap")
    need(type(vm) is list and len(vm)==1 and isinstance(vm[0],(tuple,list)) and len(vm[0])==2 and type(vm[0][1]) is dict,"kernel_variant")
    e=vm[0][1];need(e.get("threadGroupSize")==[16,16,1],"kernel_group")
    return e

def verify(a):
    q=dict(status="INCONCLUSIVE_POSTFX_HISTOGRAM_ORIGINAL_IDENTITY",original_export_guid_verified=False,original_runtime_verified=False,
           original_program_equivalence=False,device=False,production=False,XAPK=False)
    try:
        inp=json.loads((a.private/"input.json").read_text())
        need(inp["runId"]==a.run_id and len(inp["files"])==18,"run_id")
        proj=inp["originalProjection"]
        need(proj["status"]=="OBSERVED_POSTFX_HISTOGRAM_ORIGINAL_EXPORT_PROJECTION" and proj["source_and_trace_rehashed"] and proj["exact_backup_pair"] and proj["exact_original_projection"] and not proj["full_export_mutated"],"projection_receipt")
        expected_meta=importer(inp["expectedGuid"])
        for f in inp["files"]:
            p=a.project/f["path"];safe(p);need(sha(p.read_bytes())==f["sha256"],"stage_bytes")
        q["staged_files_unchanged"]=18
        s=(a.project/b.DEST).read_bytes()
        need(re.findall(PATTERN,s)==[b"KEyeHistogram"] and s.count(b"// "+DIRECTIVE)==1,"source_kernel_order")
        need(sha(s.replace(b"// "+DIRECTIVE,DIRECTIVE,1))==inp["baseComputeSha256"],"source_delta")
        q["pragma_only_source_delta"]=True
        need((a.private/"editor-output-private").read_text().strip()==a.run_id,"editor_guard")
        child=(a.private/"editor-exit-code").read_text().strip();q["editor_child_exit"]=int(child)
        err=0
        for n in ("editor.log","editor-stdout.log"):
            p=a.private/n;need(p.is_file() and p.stat().st_size<128*1024*1024,"editor_log")
            err+=sum(bool(re.search(r"(?:Compute shader error|Shader error in|GLSL compilation failed|Internal error compiling shader|error compiling shader|error CS[0-9]{4})",x,re.I)) for x in p.read_text(errors="replace").splitlines())
        q["log_error_lines"]=err
        r=json.loads((a.project/"ProbeResults/editor.json").read_text())
        q["editor_phase"]=r.get("phase","missing")
        for k in ("preErrors","postErrors","kernelsBefore","kernelsAfter","resourceBefore","resourceAfter","originalExportIdentityBefore","originalExportIdentityAfter"):q[k]=r[k]
        need(child=="0" and err==0 and r["runId"]==a.run_id and r["phase"]=="complete" and r["androidVulkanOnly"] and r["bundleBuilt"],"editor_result")
        need(r["preErrors"]==r["postErrors"]==0 and r["kernelsBefore"]==r["kernelsAfter"]==1 and r["resourceBefore"] is True and r["resourceAfter"] is True,"editor_identity")
        need(r["originalExportIdentityBefore"] is True and r["originalExportIdentityAfter"] is True and (a.project/(b.DEST+".meta")).read_bytes()==expected_meta,"original_export_identity")
        p=a.project/"ProbeResults/Private/histogram";safe(p);need(0<p.stat().st_size<=64*1024*1024 and r["bundleBytes"]==p.stat().st_size,"bundle_extent")
        import UnityPy
        objs=[o for o in UnityPy.load(str(p)).objects if o.type.name=="ComputeShader"];need(len(objs)==1,"class72_count")
        entry=route(objs[0].read_typetree())
        with tempfile.TemporaryDirectory() as t:
            hits=[]
            for raw in b.leaves(entry):hits+=b.decode(raw,a.decoder,Path(t),[16,16,1])
        need(len(hits)==1,"module_count")
        prior=json.loads(a.prior.read_text())
        need(prior["run"]==48245809045 and prior["conclusion"]=="success" and prior["observed"]["original_vendor_exact_cases"]==4,"prior")
        pin=prior["android_bundle"]["vulkan_modules"][0]
        exact=(hits[0]["sha256"],hits[0]["bytes"],hits[0]["group"])==(pin["sha256"],pin["bytes"],pin["group"])
        q.update(bundle_bytes=p.stat().st_size,serialized_class72=1,serialized_kernels=1,vulkan_module=hits[0],gather_module_exact=exact,imported_original_export_local_file_id=7200000,
                 source_numeric_prior_run=48245809045,source_numeric_prior_exact_cases=4)
        need(exact,"gather_module_drift")
        q["original_export_guid_verified"]=True
        q["source_projection_verified"]=True
        q["status"]="OBSERVED_POSTFX_HISTOGRAM_ORIGINAL_EXPORT_IDENTITY_EXACT_GATHER"
    except Exception as e:
        allowed={"run_id","stage_bytes","source_kernel_order","source_delta","editor_guard","editor_log","editor_result","editor_identity","original_export_identity","projection_receipt","export_guid","bundle_extent","class72_count","compute_name","variant_count","kernel_count","kernel_name","kernel_keywords","kernel_variant","kernel_group","serialized_depth","serialized_extent","serialized_fields","module_count","prior","gather_module_drift"}
        q["failure"]=str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__
    write(a.out,json.dumps(q,sort_keys=True).encode())
    print("GT_HISTOGRAM_SINGLE_KERNEL "+json.dumps(q,sort_keys=True))
    return 0 if q["status"]=="OBSERVED_POSTFX_HISTOGRAM_ORIGINAL_EXPORT_IDENTITY_EXACT_GATHER" else 2

class Controls(unittest.TestCase):
    def test_importer(self):
        g="a"*32;self.assertIn(("guid: "+g).encode(),importer(g));self.assertNotIn(single.GUID.encode(),importer(g))
    def test_authored_guid_rejected(self):
        with self.assertRaisesRegex(ValueError,"export_guid"):importer(single.GUID)
    def test_zero_guid_rejected(self):
        with self.assertRaisesRegex(ValueError,"export_guid"):importer("0"*32)
    def test_bad_guid(self):
        with self.assertRaisesRegex(ValueError,"export_guid"):importer("not-a-guid")
    def test_minimal_delta(self):
        x=b"#pragma kernel KEyeHistogram\nvoid Gather(){}\n#pragma kernel KEyeHistogramClear\nvoid Clear(){}\n"
        self.assertEqual(one_entry(x),x.replace(DIRECTIVE,b"// "+DIRECTIVE))
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"source_kernel_order"):one_entry(b"#pragma kernel KEyeHistogram\n")
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"source_kernel_order"):one_entry(b"#pragma kernel KEyeHistogram\n"+DIRECTIVE+b"\n"+DIRECTIVE+b"\n")
    def test_reversed(self):
        with self.assertRaisesRegex(ValueError,"source_kernel_order"):one_entry(DIRECTIVE+b"\n#pragma kernel KEyeHistogram\n")
    def fixture(self):return dict(m_Name="EyeHistogram",variants=[dict(kernels=[dict(name="KEyeHistogram",globalKeywords=[],localKeywords=[],variantMap=[["",dict(threadGroupSize=[16,16,1])]])])])
    def test_route(self):self.assertEqual(route(self.fixture())["threadGroupSize"],[16,16,1])
    def test_extra_kernel(self):
        t=self.fixture();t["variants"][0]["kernels"].append(dict(name="KEyeHistogramClear"))
        with self.assertRaisesRegex(ValueError,"kernel_count"):route(t)
    def test_group(self):
        t=self.fixture();t["variants"][0]["kernels"][0]["variantMap"][0][1]["threadGroupSize"]=[16,1,1]
        with self.assertRaisesRegex(ValueError,"kernel_group"):route(t)
    def test_wrong_kernel(self):
        t=self.fixture();t["variants"][0]["kernels"][0]["name"]="KEyeHistogramClear"
        with self.assertRaisesRegex(ValueError,"kernel_name"):route(t)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify","selftest"))
    for k in ("project","private","out","decoder","prior","source","zip2","export","trace","single-prior"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_HISTOGRAM_SINGLE_KERNEL_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    if a.mode=="stage":
        try:stage(a);return 0
        except Exception as e:
            allowed={"source_owner","source_population","source_object","source_kernels","source_rehash","source_target","source_trace","trace_tuple","trace_guid_collision","meta_identity","document_identity","export_guid","authored_stage","projection_conflict","projection_identity","program_delta","migration_meta","backup_exact","old_removed","candidate_exact","export_rehash","output_scope","single_prior","trace_bound","stage_count"}
            print("GT_HISTOGRAM_ORIGINAL_STAGE_INCONCLUSIVE="+(str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__));return 2
    return verify(a)
if __name__=="__main__":raise SystemExit(main())

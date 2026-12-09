"""Same-export PostFX Shader48 exact GUID staging and isolated Vulkan verification.
Only aggregate evidence leaves the runner. No Player or original program equivalence.
"""
import argparse,json,re,unittest,tempfile
from pathlib import Path
from scripts import gt_original_postfx_same_export_transaction as tx
from scripts.gt_original_postfx_vendor_topology import vendor_counts
from tools.gt_postfx_vendor_android_bundle.audit import need,sha,write,record,verify_editor,classify
from scripts.gt_zip2_payloads import safe
from scripts.restore_postfx_shaders import INCLUDES
def relpath(p):
    need(type(p) is str and p.startswith("Assets/") and "\\" not in p and "\0" not in p and "\r" not in p and "\n" not in p,"relative_path")
    need(all(s not in ("",".","..") for s in p.split("/")),"relative_path")
    return p
def guid_from_meta(b):
    m=re.findall(rb"(?m)^guid: ([0-9a-f]{32})[ \t]*\r?$",b)
    need(len(m)==1 and int(m[0],16)!=0 and re.search(rb"(?m)^ShaderImporter:[ \t]*\r?$",b),"shader_meta")
    return m[0].decode("ascii")
def copy_payload(project,paths,changed,meta,additions,payload):
    rows=[];files=[];seen=set();guids=set()
    def copy(p,b):
        safe(p);need(p.is_file() and p.read_bytes()==b,"installed_bytes")
        rel=relpath(p.relative_to(project).as_posix())
        need(rel.casefold() not in seen,"payload_collision");seen.add(rel.casefold())
        write(payload/rel,b);r=record(payload/rel,payload,b);files.append(r);return r
    for name,p in sorted(paths.items()):
        b=changed[p];m=meta[p];g=guid_from_meta(m)
        need(g not in guids,"guid_collision");guids.add(g)
        r=copy(p,b);mr=copy(Path(str(p)+".meta"),m)
        counts=vendor_counts(b.decode("utf-8"));need(counts is not None,"vendor_topology")
        rows.append(dict(r,name=name,guid=g,localId=4800000,metaSha256=mr["sha256"],passes=counts))
    for p,b in sorted(additions.items()):copy(p,b)
    return rows,files
def prior(a):
    u=json.loads(a.unity_prior.read_text())
    q=u["observed"];need(u["run"]==48225373576 and u["head"]=="7334041aebe189a698ffee90673e0baf267216b1" and u["conclusion"]=="success" and u["independent_aggregate_pass"] and u["private_cleanup_pass"],"unity_prior")
    need(q["target_counts"]==[0,0,0,14] and q["topology_counts"]==[0,0,14] and q["serialized_passes_counted"]==69 and q["editor_child_exit"]==q["pre_errors"]==q["post_errors"]==q["log_error_lines"]==0,"unity_prior")
    t=json.loads(a.transaction_prior.read_text())
    q=t["observed"];need(t["run"]==48220426484 and t["conclusion"]=="success" and t["independent_aggregate_pass"] and t["private_cleanup_pass"],"transaction_prior")
    need(q["target_counts"]==[0,0,0,0,0,0,14] and q["transaction_executed"] and q["full_project_byte_exact_rollback"],"transaction_prior")
def stage(a):
    prior(a);need(not a.project.exists() and not a.private.exists(),"fresh_stage")
    a.project.mkdir(mode=0o700);a.private.mkdir(mode=0o700);payload=a.private/"payload"
    packet={}
    def observer(project,paths,changed,meta,additions):
        need(not packet and not payload.exists(),"fresh_payload")
        rows,files=copy_payload(project,paths,changed,meta,additions,payload)
        need(len(rows)==14 and len(files)==43 and sum(sum(r["passes"]) for r in rows)==69 and sum(len(r["passes"]) for r in rows)==16,"payload_count")
        packet.update(runId=a.run_id,shaders=rows,files=files)
    # Keep the full export separate from the private isolated Unity project.
    from types import SimpleNamespace
    source=SimpleNamespace(source=a.source,zip2=a.zip2,project=a.export,trace=a.trace,prior=a.prior,vendor_manifest=a.vendor_manifest,backup=a.backup)
    q=tx.run(source,observer=observer)
    need(q["target_counts"]==[0,0,0,0,0,0,14] and q["transaction_executed"] and q["full_project_byte_exact_rollback"] and q["source_and_trace_rehashed"] and bool(packet),"transaction_admission")
    for r in packet["files"]:need(sha((payload/r["path"]).read_bytes())==r["sha256"],"payload_rehash")
    # Stage only the authored editor code before the guarded method entry.
    code=Path(__file__).parent/"PostfxExactExportBundle.cs"
    b=code.read_bytes();p=a.project/"Assets/Editor/PostfxExactExportBundle.cs";write(p,b)
    packet["editorSha256"]=sha(b)
    write(a.project/"Packages/manifest.json",b'{"dependencies":{}}\n')
    write(a.project/"ProjectSettings/ProjectVersion.txt",b"m_EditorVersion: 2021.3.45f2\n")
    write(a.private/"input.json",json.dumps(packet,sort_keys=True).encode())
    out=dict(status="STAGED_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE",source_and_trace_rehashed=True,source_export_targets=14,source_shader_objects=q["original_shader_objects"],original_meta_pairs=14,payload_files=43,source_passes=69,source_subshaders=16,full_export_byte_exact_rollback=True,exact_transaction_bytes_copied=True,original_identifiers_exported=False,production=False,device=False,XAPK=False)
    write(a.out,json.dumps(out,sort_keys=True).encode());print("GT_POSTFX_EXACT_EXPORT_STAGE "+json.dumps(out,sort_keys=True))
def verify(a):
    q=dict(status="INCONCLUSIVE_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE",original_program_equivalence=False,all_variants_verified=False,game_runtime_verified=False,production=False,device=False,XAPK=False)
    try:
        inp=json.loads((a.private/"input.json").read_text());need(inp["runId"]==a.run_id,"run_id")
        need(len(inp["shaders"])==14 and len(inp["files"])==43,"payload_count")
        for r in inp["files"]:
            rel=relpath(r["path"]);p=a.project/rel;src=a.private/"payload"/rel
            safe(p);safe(src);need(sha(p.read_bytes())==sha(src.read_bytes())==r["sha256"],"source_bytes")
        need(sha((a.project/"Assets/Editor/PostfxExactExportBundle.cs").read_bytes())==inp["editorSha256"],"editor_bytes")
        q["payload_files_unchanged"]=43
        need((a.private/"editor-output-private").read_text().strip()==a.run_id,"editor_guard")
        child=(a.private/"editor-exit-code").read_text().strip();q["editor_child_exit"]=int(child)
        errors=0
        for n in ("editor.log","editor-stdout.log"):
            p=a.private/n;need(p.is_file() and p.stat().st_size<128*1024*1024,"editor_log")
            errors+=sum(bool(re.search(r"Shader error in|GLSL compilation failed|Internal error compiling shader|error compiling shader|error CS[0-9]{4}",l,re.I)) for l in p.read_text(errors="replace").splitlines())
        q["log_error_lines"]=errors
        r=json.loads((a.project/"ProbeResults/editor.json").read_text());q["editor_phase"]=r.get("phase","missing")
        for k in ("imported","preErrors","postErrors","exactGuidsBefore","exactGuidsAfter","findMatchesBefore","findMatchesAfter"):q[k]=r[k]
        need(child=="0" and errors==0,"editor_exit_or_log")
        bundle=a.project/"ProbeResults/Private/postfx-vendor";need(0<bundle.stat().st_size<=128*1024*1024,"bundle_bound")
        b=bundle.read_bytes();verify_editor(r,a.run_id,len(b))
        need(r["exactGuidsBefore"]==r["exactGuidsAfter"]==14,"editor_guid_identity")
        need(0<=r["findMatchesBefore"]<=14 and 0<=r["findMatchesAfter"]<=14,"editor_find_boundary")
        import UnityPy
        trees=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
        c,t,n=classify(inp["shaders"],trees)
        q.update(bundle_bytes=len(b),bundle_sha256=sha(b),target_counts=c,topology_counts=t,serialized_passes_counted=n)
        need(c==[0,0,0,14] and t==[0,0,14] and n==69,"serialized_vulkan_topology")
        q.update(status="OBSERVED_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE",original_export_guid_localfileid_import_verified=True,original_export_meta_bytes_unchanged=True)
    except Exception as e:
        allowed={"run_id","payload_count","source_bytes","editor_bytes","editor_guard","editor_log","editor_exit_or_log","bundle_bound","editor_receipt","editor_errors","editor_bundle","editor_guid_identity","editor_find_boundary","serialized_vulkan_topology","partition","relative_path"}
        q["failure"]=str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__
    write(a.out,json.dumps(q,sort_keys=True).encode());print("GT_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE "+json.dumps(q,sort_keys=True))
    return 0 if q["status"]=="OBSERVED_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE" else 2
class Controls(unittest.TestCase):
    def test_rel(self):self.assertEqual(relpath("Assets/Shader/Example.shader"),"Assets/Shader/Example.shader")
    def test_escape(self):
        for p in ("Assets/../x","Assets//x","Assets/a\\b","/Assets/x","Assets/a\nb"):
            with self.assertRaisesRegex(ValueError,"relative_path"):relpath(p)
    def test_guid(self):self.assertEqual(guid_from_meta(b"fileFormatVersion: 2\nguid: "+b"a"*32+b"\nShaderImporter:\n"),"a"*32)
    def test_guid_reject(self):
        for m in (b"guid: "+b"0"*32+b"\nShaderImporter:\n",b"guid: "+b"a"*32+b"\n",b"guid: "+b"a"*32+b"\nguid: "+b"b"*32+b"\nShaderImporter:\n"):
            with self.assertRaisesRegex(ValueError,"shader_meta"):guid_from_meta(m)
    def fixture(self,t):
        root=Path(t);project=root/"export";p=project/"Assets/Example.shader";p.parent.mkdir(parents=True)
        b=b'Shader "Hidden/Post FX/Fixture" { SubShader { Pass { CGPROGRAM\n#pragma vertex vert\nENDCG } } }'
        m=b"fileFormatVersion: 2\nguid: "+b"a"*32+b"\nShaderImporter:\n"
        p.write_bytes(b);Path(str(p)+".meta").write_bytes(m);return root,project,p,b,m
    def test_copy(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,b,m=self.fixture(t)
            rows,files=copy_payload(project,{"Hidden/Post FX/Fixture":p},{p:b},{p:m},{},root/"payload")
            self.assertEqual((rows[0]["localId"],rows[0]["guid"],len(files)),(4800000,"a"*32,2));self.assertEqual((root/"payload/Assets/Example.shader.meta").read_bytes(),m)
    def test_copy_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,b,m=self.fixture(t)
            with self.assertRaisesRegex(ValueError,"installed_bytes"):copy_payload(project,{"x":p},{p:b+b"x"},{p:m},{},root/"payload")
    def test_observer_transaction(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,b,m=self.fixture(t);old=b'Shader "Hidden/Post FX/Fixture" { SubShader { Pass {} } }';p.write_bytes(old)
            cap=[]
            def observer(project,paths,changed,meta,additions):
                cap.append(copy_payload(project,paths,changed,meta,additions,root/"payload"))
            q=tx.transaction(project,root/"backup",{"Hidden/Post FX/Fixture":p},{"Hidden/Post FX/Fixture":b.decode()},{"Fixture.cginc":"// fixture"},b"notice",observer=observer)
            self.assertTrue(q["full_project_byte_exact_rollback"]);self.assertEqual(p.read_bytes(),old);self.assertEqual(len(cap),1);self.assertEqual((root/"payload/Assets/Example.shader.meta").read_bytes(),m)
    def test_observer_failure_rollback(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,b,m=self.fixture(t);old=b'Shader "Hidden/Post FX/Fixture" { SubShader { Pass {} } }';p.write_bytes(old)
            before=tx.snapshot(project)
            def observer(*args):raise RuntimeError("fixture")
            with self.assertRaisesRegex(RuntimeError,"fixture"):tx.transaction(project,root/"backup",{"Hidden/Post FX/Fixture":p},{"Hidden/Post FX/Fixture":b.decode()},{},b"notice",observer=observer)
            self.assertEqual(tx.snapshot(project),before)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify","selftest"))
    for k in ("source","zip2","export","trace","prior","vendor-manifest","backup","project","private","out","unity-prior","transaction-prior"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_POSTFX_EXACT_EXPORT_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    if a.mode=="stage":
        try:stage(a);return 0
        except Exception as e:
            print("GT_POSTFX_EXACT_EXPORT_STAGE_INCONCLUSIVE="+type(e).__name__);return 2
    return verify(a)
if __name__=="__main__":raise SystemExit(main())

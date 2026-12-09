"""Official public PostFX vendor shader-only Android Vulkan bundle boundary.
No original source, original GUIDs, player, graphics draw or production mutation.
"""
import argparse,hashlib,json,re,shutil,unittest
from pathlib import Path
from scripts.restore_postfx_shaders import sources,download,INCLUDES
from scripts.restore_tmp_shaders import rewrite_includes
from scripts.gt_original_postfx_vendor_topology import vendor_counts,original_counts
def need(v,code):
    if not v:raise ValueError(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:f.write(b)
def record(p,root,b):return dict(path=p.relative_to(root).as_posix(),sha256=sha(b))
def stage(a):
    need(not a.project.exists() and not a.private.exists(),"fresh_stage")
    vendor,includes,license=sources(json.loads(Path("config/postfx-v1-shader-sources.json").read_text()),download)
    need(len(vendor)==len(includes)==14,"vendor_count")
    a.project.mkdir(mode=0o700);a.private.mkdir(mode=0o700)
    rows=[];files=[]
    for i,(name,s) in enumerate(sorted(vendor.items())):
        counts=vendor_counts(s);need(counts is not None,"vendor_topology")
        p=a.project/"Assets/PostFX"/("%02d.shader"%i)
        b=rewrite_includes(s,includes,INCLUDES).encode("utf-8")
        write(p,b);r=record(p,a.project,b);files.append(r);rows.append(dict(r,name=name,passes=counts))
    need(sum(sum(r["passes"]) for r in rows)==69 and sum(len(r["passes"]) for r in rows)==16,"prior_topology")
    for name,s in sorted(includes.items()):
        p=a.project/INCLUDES/name;b=rewrite_includes(s,includes,INCLUDES).encode("utf-8");write(p,b);files.append(record(p,a.project,b))
    p=a.project/INCLUDES/"LICENSE.md";write(p,license);files.append(record(p,a.project,license))
    p=a.project/"Assets/Editor/PostfxVendorBundle.cs";b=(Path(__file__).parent/"PostfxVendorBundle.cs").read_bytes();write(p,b);files.append(record(p,a.project,b))
    write(a.project/"Packages/manifest.json",b'{"dependencies":{}}\n')
    write(a.project/"ProjectSettings/ProjectVersion.txt",b"m_EditorVersion: 2021.3.45f2\n")
    inp=dict(runId=a.run_id,shaders=rows,files=files)
    write(a.private/"input.json",json.dumps(inp,sort_keys=True).encode())
    print("GT_POSTFX_VENDOR_STAGE_PASS shaders=14 includes=14 passes=69")
def verify_editor(r,run_id,bundle_size):
    need(r["runId"]==run_id and r["phase"]=="complete","editor_receipt")
    need(r["imported"]==14 and r["preErrors"]==r["postErrors"]==r["shaderHasError"]==0,"editor_errors")
    need(r["androidVulkanOnly"] is True and r["bundleBuilt"] is True and r["bundleBytes"]==bundle_size>0,"editor_bundle")
def classify(rows,trees):
    wanted={r["name"]:r["passes"] for r in rows};by={}
    for t in trees:
        name=t.get("m_ParsedForm",{}).get("m_Name")
        if name in wanted:by.setdefault(name,[]).append(t)
    c=[0]*4;top=[0]*3;serialized=0
    for name,passes in wanted.items():
        hits=by.get(name,[])
        if not hits:c[0]+=1;continue
        if len(hits)!=1:c[1]+=1;continue
        t=hits[0]
        if list(t.get("platforms",[]))!=[18] or not t.get("compressedBlob"):
            c[2]+=1;continue
        c[3]+=1
        counts=original_counts(t)
        if counts is None:top[0]+=1
        elif counts!=passes:top[1]+=1;serialized+=sum(counts)
        else:top[2]+=1;serialized+=sum(counts)
    need(sum(c)==len(wanted) and sum(top)==c[-1],"partition")
    return c,top,serialized
def verify(a):
    q=dict(status="INCONCLUSIVE_POSTFX_VENDOR_ANDROID_BUNDLE",original_guid_verified=False,original_program_equivalence=False,all_variants_verified=False,production=False,device=False,XAPK=False)
    try:
        inp=json.loads((a.private/"input.json").read_text());need(inp["runId"]==a.run_id,"run_id")
        for r in inp["files"]:
            p=a.project/r["path"];need(not p.is_symlink() and sha(p.read_bytes())==r["sha256"],"source_bytes")
        q["staged_files_unchanged"]=len(inp["files"])
        need((a.private/"editor-output-private").read_text().strip()==a.run_id,"editor_guard")
        child=(a.private/"editor-exit-code").read_text().strip();q["editor_child_exit"]=int(child)
        errors=0
        for n in ("editor.log","editor-stdout.log"):
            p=a.private/n
            need(p.is_file() and p.stat().st_size<128*1024*1024,"editor_log")
            errors+=sum(bool(re.search(r"Shader error in|GLSL compilation failed|Internal error compiling shader|error compiling shader|error CS[0-9]{4}",l,re.I)) for l in p.read_text(errors="replace").splitlines())
        q["log_error_lines"]=errors
        r=json.loads((a.project/"ProbeResults/editor.json").read_text());q["editor_phase"]=r.get("phase","missing")
        q["imported"]=r["imported"];q["pre_errors"]=r["preErrors"];q["post_errors"]=r["postErrors"]
        need(child=="0" and errors==0,"editor_exit_or_log")
        bundle=a.project/"ProbeResults/Private/postfx-vendor";need(0<bundle.stat().st_size<=128*1024*1024,"bundle_bound")
        b=bundle.read_bytes();verify_editor(r,a.run_id,len(b))
        import UnityPy
        trees=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
        c,t,n=classify(inp["shaders"],trees)
        q.update(bundle_bytes=len(b),bundle_sha256=sha(b),target_columns=["missing","ambiguous","wrong_platform_or_empty_blob","unique_vulkan_nonempty_blob"],target_counts=c,topology_columns=["unadmitted","different","exact_ordered_counts"],topology_counts=t,serialized_passes_counted=n)
        need(c==[0,0,0,14],"serialized_vulkan_target_population")
        q["status"]="OBSERVED_POSTFX_VENDOR_ANDROID_BUNDLE"
    except Exception as e:
        q["failure"]=str(e) if type(e) is ValueError and str(e) in {"run_id","source_bytes","editor_guard","editor_log","editor_exit_or_log","bundle_bound","editor_receipt","editor_errors","editor_bundle","serialized_vulkan_target_population","partition"} else type(e).__name__
    write(a.out,json.dumps(q,sort_keys=True).encode())
    print("GT_POSTFX_VENDOR_ANDROID_BUNDLE "+json.dumps(q,sort_keys=True))
    return 0 if q["status"]=="OBSERVED_POSTFX_VENDOR_ANDROID_BUNDLE" else 2
class Controls(unittest.TestCase):
    def row(self):return [{"name":"Fixture","passes":[2]}]
    def tree(self,platform=18,n=2):return {"m_ParsedForm":{"m_Name":"Fixture","m_SubShaders":[{"m_Passes":[{"m_Type":0} for _ in range(n)]}]},"platforms":[platform],"compressedBlob":[1]}
    def test_exact(self):self.assertEqual(classify(self.row(),[self.tree()]),([0,0,0,1],[0,0,1],2))
    def test_missing(self):self.assertEqual(classify(self.row(),[])[0],[1,0,0,0])
    def test_duplicate(self):self.assertEqual(classify(self.row(),[self.tree(),self.tree()])[0],[0,1,0,0])
    def test_wrong_platform(self):self.assertEqual(classify(self.row(),[self.tree(4)])[0],[0,0,1,0])
    def test_empty_blob(self):self.assertEqual(classify(self.row(),[dict(self.tree(),compressedBlob=[])])[0],[0,0,1,0])
    def test_topology_different(self):self.assertEqual(classify(self.row(),[self.tree(n=1)])[1],[0,1,0])
    def test_editor_exact(self):verify_editor(dict(runId="x",phase="complete",imported=14,preErrors=0,postErrors=0,shaderHasError=0,androidVulkanOnly=True,bundleBuilt=True,bundleBytes=4),"x",4)
    def test_editor_errors(self):
        with self.assertRaisesRegex(ValueError,"editor_errors"):verify_editor(dict(runId="x",phase="complete",imported=14,preErrors=0,postErrors=1,shaderHasError=0,androidVulkanOnly=True,bundleBuilt=True,bundleBytes=4),"x",4)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify","selftest"))
    for k in ("project","private","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_POSTFX_VENDOR_BUNDLE_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    if a.mode=="stage":stage(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())

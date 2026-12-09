"""Authenticated public EyeHistogram compute -> isolated Android Vulkan bundle.
Only aggregate results leave the runner; no original GUID or game proof.
"""
import argparse,hashlib,json,re,struct,subprocess,tempfile,unittest
from pathlib import Path
from scripts.restore_postfx_shaders import sources,download,PREFIX,INCLUDES
from scripts.restore_postfx_compute import verified_source
from scripts.restore_tmp_shaders import rewrite_includes
from scripts.probe_directx_shader_bridge import inspect
from scripts.gt_zip2_payloads import safe
from tools.gt_postfx_vendor_android_bundle.audit import need,sha,write,record

DEST="Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute"
NAMES=("KEyeHistogram","KEyeHistogramClear")
GROUPS=([16,16,1],[16,1,1])
MAGICS=(b"\x03\x02\x23\x07",b"LOMS")
def stage(a):
    need(not a.project.exists() and not a.private.exists(),"fresh_stage")
    vendors,includes,license=sources(json.loads(Path("config/postfx-v1-shader-sources.json").read_text()),download)
    need(len(vendors)==len(includes)==14,"source_count")
    raw=download(PREFIX+"EyeHistogram.compute");source=verified_source(raw)
    need(re.findall(r"(?m)^#pragma kernel (\w+)",source)==list(NAMES),"kernel_names")
    a.project.mkdir(mode=0o700);a.private.mkdir(mode=0o700)
    files=[]
    def add(rel,b):
        p=a.project/rel;write(p,b);files.append(record(p,a.project,b))
    for n,s in sorted(includes.items()):
        add(INCLUDES+n,rewrite_includes(s,includes,INCLUDES).encode("utf-8"))
    add(INCLUDES+"LICENSE.md",license)
    add(DEST,rewrite_includes(source,{n:includes[n] for n in ("Common.cginc","EyeAdaptation.cginc")},INCLUDES).encode("utf-8"))
    add("Assets/Editor/PostfxHistogramBundle.cs",(Path(__file__).parent/"PostfxHistogramBundle.cs").read_bytes())
    write(a.project/"Packages/manifest.json",b'{"dependencies":{}}\n')
    write(a.project/"ProjectSettings/ProjectVersion.txt",b"m_EditorVersion: 2021.3.45f2\n")
    need(len(files)==17,"stage_count")
    packet=dict(runId=a.run_id,files=files,computeSha256=sha((a.project/DEST).read_bytes()))
    write(a.private/"input.json",json.dumps(packet,sort_keys=True).encode())
    print("GT_POSTFX_HISTOGRAM_ANDROID_STAGE_PASS kernels=2 includes=14 files=17")
def leaves(v,depth=0):
    need(depth<=12,"serialized_depth")
    if isinstance(v,(bytes,bytearray)):
        if len(v)>=20:
            need(len(v)<=1048576,"serialized_extent");yield bytes(v)
    elif isinstance(v,(list,tuple)):
        need(len(v)<=1048576,"serialized_extent")
        if len(v)>=20 and all(type(x) is int and 0<=x<=255 for x in v):yield bytes(v)
        else:
            for x in v:yield from leaves(x,depth+1)
    elif isinstance(v,dict):
        need(len(v)<=128,"serialized_fields")
        for x in v.values():yield from leaves(x,depth+1)
def validate(data,group,work):
    r=inspect(data)
    need(r["container"]=="SPIR-V" and r["entrypoint_execution_models"]=={5:1} and r["declared_local_workgroup_sizes"]==[group],"module_group")
    p=work/"module.spv";p.write_bytes(data)
    need(subprocess.run(["spirv-val","--target-env","vulkan1.1",str(p)],capture_output=True,timeout=30).returncode==0,"module_validator")
    return dict(sha256=sha(data),bytes=len(data),group=group,validator_exit=0)
def decode(raw,decoder,work,group):
    hits=[]
    for magic in MAGICS:
        at=raw.find(magic,0,min(len(raw),260))
        if at<0:continue
        for pad in range(4):
            if pad and raw[-pad:]!=b"\0"*pad:continue
            payload=raw[at:len(raw)-pad if pad else len(raw)]
            if len(payload)<20:continue
            if magic==MAGICS[0]:data=payload;encoding="raw_spirv"
            else:
                p=subprocess.run([str(decoder)],input=payload,capture_output=True,timeout=15)
                if p.returncode!=0:continue
                data=p.stdout;encoding="smolv"
            try:r=validate(data,group,work)
            except (ValueError,struct.error,KeyError):continue
            hits.append(dict(r,encoding=encoding));break
    need(len(hits)<=1,"ambiguous_payload");return hits
def routes(tree):
    need(tree.get("m_Name")=="EyeHistogram","compute_name")
    vs=tree.get("variants");need(type(vs) is list and len(vs)==1,"variant_count")
    ks=vs[0].get("kernels");need(type(ks) is list and len(ks)==2,"kernel_count")
    out=[]
    for k,name,group in zip(ks,NAMES,GROUPS,strict=True):
        need(k.get("name")==name,"kernel_order")
        need(k.get("globalKeywords")==[] and k.get("localKeywords")==[],"kernel_keywords")
        vm=k.get("variantMap");need(type(vm) is list and len(vm)==1 and isinstance(vm[0],(tuple,list)) and len(vm[0])==2 and type(vm[0][1]) is dict,"kernel_variant")
        entry=vm[0][1];need(entry.get("threadGroupSize")==group,"kernel_group");out.append(entry)
    return out
def classify(tree,decoder,work):
    rs=routes(tree);out=[]
    for row,group in zip(rs,GROUPS,strict=True):
        hits=[]
        for raw in leaves(row):hits+=decode(raw,decoder,work,group)
        need(len(hits)==1,"module_count");out.append(hits[0])
    need(len({x["sha256"] for x in out})==2,"module_distinct");return out
def verify(a):
    q=dict(status="INCONCLUSIVE_POSTFX_HISTOGRAM_ANDROID_BUNDLE",original_guid_verified=False,original_program_equivalence=False,device=False,production=False,game_runtime_verified=False,XAPK=False)
    try:
        inp=json.loads((a.private/"input.json").read_text());need(inp["runId"]==a.run_id and len(inp["files"])==17,"run_id")
        for f in inp["files"]:
            p=a.project/f["path"];safe(p);need(sha(p.read_bytes())==f["sha256"],"stage_bytes")
        q["staged_files_unchanged"]=17
        need((a.private/"editor-output-private").read_text().strip()==a.run_id,"editor_guard")
        child=(a.private/"editor-exit-code").read_text().strip();q["editor_child_exit"]=int(child)
        err=0
        for n in ("editor.log","editor-stdout.log"):
            p=a.private/n;need(p.is_file() and p.stat().st_size<128*1024*1024,"editor_log")
            err+=sum(bool(re.search(r"(?:Compute shader error|Shader error in|GLSL compilation failed|Internal error compiling shader|error compiling shader|error CS[0-9]{4})",x,re.I)) for x in p.read_text(errors="replace").splitlines())
        q["log_error_lines"]=err
        r=json.loads((a.project/"ProbeResults/editor.json").read_text());q["editor_phase"]=r.get("phase","missing")
        for k in ("preErrors","postErrors","kernelsBefore","kernelsAfter","resourceBefore","resourceAfter"):q[k]=r[k]
        need(child=="0" and err==0 and r["runId"]==a.run_id and r["phase"]=="complete" and r["androidVulkanOnly"] and r["bundleBuilt"],"editor_result")
        need(r["preErrors"]==r["postErrors"]==0 and r["kernelsBefore"]==r["kernelsAfter"]==2 and r["resourceBefore"] is True and r["resourceAfter"] is True,"editor_identity")
        p=a.project/"ProbeResults/Private/histogram";safe(p);need(0<p.stat().st_size<=64*1024*1024 and r["bundleBytes"]==p.stat().st_size,"bundle_extent")
        import UnityPy
        objs=[o for o in UnityPy.load(str(p)).objects if o.type.name=="ComputeShader"];need(len(objs)==1,"class72_count")
        with tempfile.TemporaryDirectory() as temp:
            modules=classify(objs[0].read_typetree(),a.decoder,Path(temp))
        q.update(status="OBSERVED_POSTFX_HISTOGRAM_ANDROID_BUNDLE",bundle_bytes=p.stat().st_size,bundle_sha256=sha(p.read_bytes()),serialized_kernels=2,vulkan_modules=modules,serialized_class72=1)
    except Exception as e:
        allowed={"run_id","stage_bytes","editor_guard","editor_log","editor_result","editor_identity","bundle_extent","class72_count","compute_name","variant_count","kernel_count","kernel_order","kernel_keywords","kernel_variant","kernel_group","serialized_depth","serialized_extent","serialized_fields","module_group","module_validator","ambiguous_payload","module_count","module_distinct"}
        q["failure"]=str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__
    write(a.out,json.dumps(q,sort_keys=True).encode())
    print("GT_POSTFX_HISTOGRAM_ANDROID_BUNDLE "+json.dumps(q,sort_keys=True))
    return 0 if q["status"]=="OBSERVED_POSTFX_HISTOGRAM_ANDROID_BUNDLE" else 2
class Controls(unittest.TestCase):
    def tree(self):return dict(m_Name="EyeHistogram",variants=[dict(kernels=[dict(name=n,globalKeywords=[],localKeywords=[],variantMap=[["",dict(threadGroupSize=g,code=[1]*20)]]) for n,g in zip(NAMES,GROUPS)])])
    def test_routes(self):self.assertEqual([r["threadGroupSize"] for r in routes(self.tree())],list(GROUPS))
    def test_wrong_name(self):
        t=self.tree();t["m_Name"]="Other"
        with self.assertRaisesRegex(ValueError,"compute_name"):routes(t)
    def test_wrong_count(self):
        t=self.tree();t["variants"][0]["kernels"].pop()
        with self.assertRaisesRegex(ValueError,"kernel_count"):routes(t)
    def test_wrong_order(self):
        t=self.tree();t["variants"][0]["kernels"].reverse()
        with self.assertRaisesRegex(ValueError,"kernel_order"):routes(t)
    def test_wrong_group(self):
        t=self.tree();t["variants"][0]["kernels"][0]["variantMap"][0][1]["threadGroupSize"]=[16,1,1]
        with self.assertRaisesRegex(ValueError,"kernel_group"):routes(t)
    def test_variant(self):
        t=self.tree();t["variants"][0]["kernels"][1]["variantMap"]=[]
        with self.assertRaisesRegex(ValueError,"kernel_variant"):routes(t)
    def test_leaves(self):self.assertEqual(list(leaves({"a":[1]*20,"b":[16,16,1]})),[bytes([1]*20)])
    def test_no_module(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaisesRegex(ValueError,"module_count"):classify(self.tree(),Path("/nonexistent"),Path(t))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify","selftest"))
    for k in ("project","private","out","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_POSTFX_HISTOGRAM_ANDROID_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    if a.mode=="stage":
        try:stage(a);return 0
        except Exception as e:print("GT_POSTFX_HISTOGRAM_ANDROID_STAGE_INCONCLUSIVE="+type(e).__name__);return 2
    return verify(a)
if __name__=="__main__":raise SystemExit(main())

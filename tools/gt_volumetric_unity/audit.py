"""Independent fixed-schema Unity shader-only bundle evidence, no private identifiers."""
import argparse,contextlib,hashlib,io,json,re,struct,subprocess,tempfile,unittest
from pathlib import Path
from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_original_postfx_vendor_topology import need

ARMS=(("standalone",1,0,"Hidden/GTOrdinal12Isolated"),("hybrid",13,12,"Hidden/BilateralBlur"))
PHASES={"not_started","source","import","bundle","complete"}
CATS={"","redefinition","undeclared identifier","no matching","syntax error","packoffset","invalid semantic",
      "constant buffer","unsupported","cannot convert","entry point","overlap","other","exception"}

def read(path,cap):
    need(not path.is_symlink() and path.is_file() and 0<path.stat().st_size<=cap,"file_bound")
    return path.read_bytes()

def sha(path,cap):return hashlib.sha256(read(path,cap)).hexdigest()

def route_indices(program,entries):
    out=[]
    for _,_,row in stage_variants(program):
        n=row.get("m_BlobIndex")
        need(type(n) is int and 0<=n<len(entries),"blob_index")
        out.append((n,not any(row.get(k) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices"))))
    need(len(out)<=512,"route_bound")
    return out

def module_records(raw,decoder):
    out=[]
    for m in unity_vulkan_modules(raw):
        if m[:4]==b"LOMS":
            r=subprocess.run([str(decoder)],input=m,capture_output=True,timeout=15)
            need(r.returncode==0 and 20<=len(r.stdout)<=16*1024**2,"smolv")
            m=r.stdout
        out.append((spirv_execution_models(m),m))
    need(0<len(out)<=16,"module_population")
    return out

def pass_coverage(passes,entries,get_modules,ordinal):
    need(0<=ordinal<len(passes)<=13,"pass_scope")
    cache={};models=[];selected={};selected_zero=[]
    for pi,p in enumerate(passes):
        v=route_indices(p["progVertex"],entries);f=route_indices(p["progFragment"],entries)
        if not f:f=v
        counts=[]
        for stage,rows in ((0,v),(4,f)):
            found=0;zero=0
            for i,empty in rows:
                if i not in cache:cache[i]=get_modules(entries[i][1])
                hits=[m for kinds,m in cache[i] if stage in kinds]
                if hits:
                    found+=1;zero+=int(empty)
                    if pi==ordinal:
                        for m in hits:selected[hashlib.sha256(m).digest()]=m
            counts.append(found)
            if pi==ordinal:selected_zero.append(zero)
        models.append(counts)
    return models,selected_zero,list(selected.values())

def decode(bundle,expected,count,ordinal,decoder,private):
    import UnityPy
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
        matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]==expected]
        need(len(matches)==1 and list(matches[0]["platforms"])==[18],"shader_identity")
        t=matches[0];subs=t["m_ParsedForm"]["m_SubShaders"]
        need(len(subs)==1 and len(subs[0]["m_Passes"])==count,"pass_count")
        tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform")
        entries=records(tables[0][1])
        models,zero,modules=pass_coverage(subs[0]["m_Passes"],entries,lambda b:module_records(b,decoder),ordinal)
        valid=0
        for i,m in enumerate(modules):
            target=private/("module-"+str(i)+".spv");target.write_bytes(m)
            p=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(target)],capture_output=True,timeout=30)
            valid+=int(p.returncode==0)
            target.unlink()
    return dict(serialized_pass_count=count,vertex_routes_by_pass=[m[0] for m in models],
        fragment_routes_by_pass=[m[1] for m in models],selected_zero_keyword_stage_routes=zero,
        selected_unique_modules=len(modules),selected_vulkan11_valid_modules=valid,
        all_passes_have_both_stages=all(v>0 and f>0 for v,f in models),vulkan_only=True)

def verify_editor(q,run):
    need(type(q) is dict and set(q)=={"runId","unityVersion","guardVerified","androidVulkanOnly","assetsRemoved","arms","gamePlayerBuilt"},"editor_schema")
    need(q["runId"]==run and q["unityVersion"]=="2021.3.45f2" and q["guardVerified"] is True and q["androidVulkanOnly"] is True and q["assetsRemoved"] is True and q["gamePlayerBuilt"] is False,"editor_identity")
    need(type(q["arms"]) is list and [a.get("id") for a in q["arms"]]==[a[0] for a in ARMS],"arm_scope")
    for r in q["arms"]:
        need(set(r)=={"id","phase","passCount","compilerErrors","sourceUnchanged","bundleBuilt","sourceSha256","bundleSha256","errorCategory"},"arm_schema")
        need(r["phase"] in PHASES and r["errorCategory"] in CATS,"fixed_categories")
        need(type(r["passCount"]) is int and 0<=r["passCount"]<=128 and type(r["compilerErrors"]) is int and -1<=r["compilerErrors"]<=100000,"bounded_counts")
        need(type(r["sourceUnchanged"]) is bool and type(r["bundleBuilt"]) is bool,"bool_fields")
        for k in ("sourceSha256","bundleSha256"):
            need(type(r[k]) is str and (r[k]=="" or re.fullmatch("[0-9a-f]{64}",r[k]) is not None),"digest_shape")
    return q["arms"]

def verify(a):
    need(re.fullmatch("[0-9]+-[0-9]+-[0-9a-f]{40}",a.run) is not None,"run")
    need(read(a.private/"editor-output-private",128).decode().strip()==a.run,"guard")
    exitcode=read(a.private/"editor-exit-code",32).decode().strip()
    need(exitcode in ("0","1","2"),"editor_exit")
    q=json.loads(read(a.private/"unity-result-private.json",8192))
    rows=verify_editor(q,a.run)
    need(not any((a.project/"Assets").rglob("*.shader")) and not any((a.project/"Assets").rglob("*.mat")),"cleanup")
    saved=json.loads(read(a.private/"source-digests-private.json",4096))
    need(saved["run"]==a.run and set(saved["digests"])=={"standalone","hybrid"},"source_receipt")
    results=[]
    for r,(id,count,ordinal,name) in zip(rows,ARMS,strict=True):
        same=sha(a.private/(id+"-private.shader"),4*1024**2)==saved["digests"][id]
        need(same,"input_drift")
        matched=r["sourceSha256"]==saved["digests"][id]
        row=dict(arm=id,phase=r["phase"],pass_count=r["passCount"],compiler_errors=r["compilerErrors"],
            error_category=r["errorCategory"],source_digest_matched=matched,editor_bundle_built=r["bundleBuilt"],
            decoded=None,accepted=False)
        if r["bundleBuilt"]:
            bundle=a.private/(id+"-bundle")/"gtprobe"
            need(matched and r["sourceUnchanged"] and r["phase"]=="complete" and r["passCount"]==count and r["compilerErrors"]==0,"editor_success")
            need(sha(bundle,128*1024**2)==r["bundleSha256"],"bundle_digest")
            try:
                row["decoded"]=decode(bundle,name,count,ordinal,a.decoder,a.private)
                d=row["decoded"]
                row["accepted"]=d["all_passes_have_both_stages"] and all(x>0 for x in d["selected_zero_keyword_stage_routes"]) and d["selected_unique_modules"]>0 and d["selected_unique_modules"]==d["selected_vulkan11_valid_modules"]
            except (ValueError,KeyError,TypeError,IndexError,OSError,subprocess.TimeoutExpired):row["decode_failed"]=True
        results.append(row)
    accepted=sum(r["accepted"] for r in results)
    return dict(status="OBSERVED_VOLUMETRIC_UNITY_SHADER_BUNDLES",unity=True,android_vulkan_only=True,
        guard_verified=True,private_assets_removed=True,editor_exit=int(exitcode),arms=results,accepted_arms=accepted,
        runtime_parameter_semantics_verified=False,original_numeric_visual_verified=False,production=False,device=False,XAPK=False,
        private_names_or_payload_exported=False)

class Controls(unittest.TestCase):
    def good(self):
        return dict(runId="run",unityVersion="2021.3.45f2",guardVerified=True,androidVulkanOnly=True,assetsRemoved=True,gamePlayerBuilt=False,
            arms=[dict(id=x[0],phase="complete",passCount=x[1],compilerErrors=0,sourceUnchanged=True,bundleBuilt=True,sourceSha256="a"*64,bundleSha256="b"*64,errorCategory="") for x in ARMS])
    def test_valid(self):self.assertEqual(len(verify_editor(self.good(),"run")),2)
    def test_wrong_run(self):
        with self.assertRaises(ValueError):verify_editor(self.good(),"other")
    def test_extra_private_field(self):
        q=self.good();q["arms"][0]["raw"]="private"
        with self.assertRaises(ValueError):verify_editor(q,"run")
    def test_unbounded_category(self):
        q=self.good();q["arms"][0]["errorCategory"]="private compiler identifier"
        with self.assertRaises(ValueError):verify_editor(q,"run")
    def test_wrong_bool(self):
        q=self.good();q["arms"][0]["compilerErrors"]=False
        with self.assertRaises(ValueError):verify_editor(q,"run")
    def test_missing_guard(self):
        q=self.good();q["guardVerified"]=False
        with self.assertRaises(ValueError):verify_editor(q,"run")
    def test_route_bounds(self):
        p={"m_SubPrograms":[{"m_BlobIndex":1}]}
        with self.assertRaises(ValueError):route_indices(p,[(0,b"x")])
    def test_combined_blob(self):
        p={"progVertex":{"m_SubPrograms":[{"m_BlobIndex":0}]},"progFragment":{"m_SubPrograms":[]}}
        rows,zero,modules=pass_coverage([p],[(0,b"x")],lambda b:[({0},b"v"),({4},b"f")],0)
        self.assertEqual((rows,zero,len(modules)),([[1,1]],[1,1],2))
    def test_wrong_model(self):
        p={"progVertex":{"m_SubPrograms":[{"m_BlobIndex":0}]},"progFragment":{"m_SubPrograms":[]}}
        rows,zero,modules=pass_coverage([p],[(0,b"x")],lambda b:[({0},b"v")],0)
        self.assertEqual((rows,zero,len(modules)),([[1,0]],[1,0],1))

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","project","decoder","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run")
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_VOLUMETRIC_UNITY_CONTROLS_PASS="+str(r.testsRun));return
    try:q=verify(a)
    except Exception:q={"status":"INCONCLUSIVE_VOLUMETRIC_UNITY_RECEIPT","production":False,"device":False,"XAPK":False,"private_names_or_payload_exported":False}
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_VOLUMETRIC_UNITY "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q.get("accepted_arms")==2 and q.get("editor_exit")==0 else 2)
if __name__=="__main__":main()

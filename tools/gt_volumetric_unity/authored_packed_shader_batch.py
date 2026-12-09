"""Four independent single-pass authored shaders; reuse calibrated graph and hypotheses."""
import argparse,contextlib,io,json,tempfile,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records
from tools.gt_volumetric_unity.compiled_reflection import reflect,paired
from tools.gt_volumetric_unity.authored_name_canary import name_table,common_rows,blob_rows
from tools.gt_volumetric_unity.authored_packed_binding_canary import ARMS,SHADER,anchored,paired_descriptors,hypotheses
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants
from tools.gt_volumetric_unity.byte_provenance import STAGES

def fixtures():
    header,body=SHADER.split("\nSubShader {\n",1)
    need(body.endswith("}\n}\n"),"source_footer")
    parts=body[:-4].split("Pass {\n")
    need(parts[0]=="" and len(parts)==5 and all(x.endswith("}\n") for x in parts[1:]),"source_parts")
    result=[]
    for i,(arm,part) in enumerate(zip(ARMS,parts[1:],strict=True)):
        props=[l for l in header.splitlines() if any(l.startswith("_GTPacked"+n+" ") for n,_ in arm)]
        need(len(props)==len(arm),"properties")
        result.append('Shader "Hidden/GTPackedBatch'+str(i)+'" {\nProperties {\n'+"\n".join(props)+'\n}\nSubShader {\nPass {\n'+part+"}\n}\n")
    return result
FIXTURES=fixtures()

def snapshot_gate(p):
    root=p/"batch-snapshots"
    need(root.is_dir() and not root.is_symlink() and {x.name for x in root.iterdir()}==set(STAGES),"snapshot_population")
    for stage in STAGES:
        d=root/stage
        need(d.is_dir() and not d.is_symlink(),"snapshot_directory")
        expected={"complete"}|{f"{kind}-{i}.bytes" for i in range(4) for kind in ("input","asset")}
        need({x.name for x in d.iterdir()}==expected and read(d/"complete",32)==b"complete","snapshot_members")
        for i,s in enumerate(FIXTURES):
            need(read(d/f"input-{i}.bytes",65536)==read(d/f"asset-{i}.bytes",65536)==s.encode(),"snapshot_drift")

def admitted_editor(q,run):
    need(q["runId"]==run and q["unityVersion"]=="2021.3.45f2" and q["phase"]=="complete" and q["exceptionCategory"]=="","editor_identity")
    need(all(q[k] is True for k in ("guardVerified","androidVulkanOnly","assetsRemoved","buildCalled","buildReturned","manifestPresent","bundleExists","bundleBuilt")) and q["gamePlayerBuilt"] is False,"editor_gate")
    need(type(q["bundleBytes"]) is int and 0<q["bundleBytes"]<=128*1024**2,"bundle_extent")
    need(type(q["rows"]) is list and len(q["rows"])==4,"editor_population")
    for i,row in enumerate(q["rows"]):
        need(row["ordinal"]==i and row["activePassCount"]==row["serializedSubshaderCount"]==row["serializedPassCount"]==1,"editor_topology")
        need(row["initialErrors"]==row["finalErrors"]==0 and row["shaderHasError"] is False,"compiler")
        need(all(row[k] is True for k in ("exactName","sourceExact","shaderErrorChecked","materialCreated")),"asset_gate")
    return True

def diagnostic(p,run):
    out={"receipt_admitted":False,"editor_exit":None,"marker_matched":False}
    try:
        out["marker_matched"]=read(p/"editor-output-private",256).decode().strip()==run
        code=read(p/"editor-exit-code",32).decode().strip()
        if code in ("0","1","2"):out["editor_exit"]=int(code)
        q=json.loads(read(p/"batch-result.json",16384))
        if not out["marker_matched"] or q.get("runId")!=run:return out
        out["receipt_admitted"]=True
        for k in ("guardVerified","androidVulkanOnly","assetsRemoved","buildCalled","buildReturned","manifestPresent","bundleExists","bundleBuilt","gamePlayerBuilt"):
            if type(q.get(k)) is bool:out[k]=q[k]
        for k,allowed in (("phase",("not_started","source","import","bundle","complete")),("exceptionCategory",("","io","invalid_operation","argument","build_failed","other"))):
            if q.get(k) in allowed:out[k]=q[k]
        if type(q.get("rows")) is list and len(q["rows"])==4:
            out["rows"]=[]
            for row in q["rows"]:
                x={}
                for k in ("ordinal","activePassCount","serializedSubshaderCount","serializedPassCount","initialErrors","finalErrors"):
                    if type(row.get(k)) is int and -1<=row[k]<=1000000:x[k]=row[k]
                for k in ("exactName","sourceExact","shaderErrorChecked","shaderHasError","materialCreated"):
                    if type(row.get(k)) is bool:x[k]=row[k]
                out["rows"].append(x)
    except (ValueError,KeyError,TypeError,OSError):pass
    return out

def observe(a):
    import UnityPy
    p=a.private
    need(read(p/"editor-output-private",256).decode().strip()==a.run,"run_guard")
    need(read(p/"editor-exit-code",32).decode().strip()=="0","editor_exit")
    q=json.loads(read(p/"batch-result.json",16384));admitted_editor(q,a.run)
    for i,s in enumerate(FIXTURES):need(read(p/f"input-{i}.shader",65536)==s.encode(),"source")
    snapshot_gate(p)
    need(not any((a.project/"Assets").rglob("*.shader")) and not any((a.project/"Assets").rglob("*.mat")),"assets_cleanup")
    bundle=p/"bundle/gtprobe"
    need(sha(bundle,128*1024**2)==q["bundleSha256"] and bundle.stat().st_size==q["bundleBytes"],"bundle")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
    targets={f"Hidden/GTPackedBatch{i}" for i in range(4)};by={}
    for t in trees:
        n=t["m_ParsedForm"]["m_Name"]
        if n in targets:
            need(n not in by,"duplicate_shader");by[n]=t
    need(set(by)==targets,"shader_population")
    out=[];rows=[];validated=set()
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        for pi,arm in enumerate(ARMS):
            t=by[f"Hidden/GTPackedBatch{pi}"]
            need(list(t["platforms"])==[18],"platform")
            subs=t["m_ParsedForm"]["m_SubShaders"]
            need(len(subs)==1 and len(subs[0]["m_Passes"])==1,"pass_count")
            tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform_table")
            entries=records(tables[0][1]);cache={};pass_=subs[0]["m_Passes"][0]
            names=name_table(pass_["m_NameIndices"]);v=stage_variants(pass_["progVertex"]);f=stage_variants(pass_["progFragment"])
            reflections=[];route_rows=[];pass_rows=[]
            for model,route_list,prog in ((0,v,pass_["progVertex"]),(4,f or v,pass_["progFragment"] if f else pass_["progVertex"])):
                need(len(route_list)==3,"route_population")
                unique={}
                for bucket,i,meta in route_list:
                    need(not any(meta.get(k) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")),"keywords")
                    idx=meta["m_BlobIndex"];need(type(idx) is int and 0<=idx<len(entries),"blob_index")
                    if idx not in cache:cache[idx]=module_records(entries[idx][1],a.decoder)
                    found=[m for models,m in cache[idx] if model in models];need(len(found)==1,"stage_module")
                    raw=found[0]
                    if raw not in unique:
                        target=Path(tmp)/f"{pi}-{model}-{len(unique)}.spv";target.write_bytes(raw)
                        unique[raw]=reflect(target,model);validated.add(raw)
                    if model==4:
                        _,textures=common_rows(prog,names)
                        coords=paired_descriptors(raw,unique[raw])
                        r=anchored(arm,textures,coords)
                        # Same identity must be retained across all three player routes.
                        if pass_rows:need(r==pass_rows,"route_drift")
                        else:pass_rows=r
                        b=blob_rows(entries,prog,bucket,i)
                        need(b is not None,"parameter_blob")
                        route_rows.append(dict(bucket=bucket,index=i,blob_member_records=sum(map(len,b[0].values())),
                            blob_texture_records=sum(map(len,b[1].values())),blob_sampler_records=sum(map(len,b[2].values()))))
                need(len(unique)==1,"unique_stage")
                reflections.append(next(iter(unique.values())))
            pair=paired(*reflections);need(pair["matched"] and pair["fragment_inputs"]>0,"paired_interface")
            need(len(pass_rows)==len(arm),"anchored_rows")
            rows.extend(dict(r,pass_=pi,**{"pass":pi}) for r in pass_rows)
            out.append(dict(ordinal=pi,stage_routes=6,paired_interface=pair,resources=pass_rows,parameter_routes=route_rows))
    return dict(status="OBSERVED_AUTHORED_PACKED_SHADER_BATCH",run=a.run,source_free=True,source_snapshots_exact=24,
                accepted_shaders=4,validated_unique_modules=len(validated),stage_routes=len(ARMS)*6,pass_rows=out,
                image_hypotheses=hypotheses(rows,"image_word","image_coordinate"),
                sampler_hypotheses=hypotheses(rows,"sampler_word","sampler_coordinate"),
                authored_identity_anchored=True,original_binding_verified=False,runtime_parameter_semantics_verified=False,
                production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def good(self):
        return dict(runId="r",unityVersion="2021.3.45f2",phase="complete",exceptionCategory="",guardVerified=True,
            androidVulkanOnly=True,assetsRemoved=True,buildCalled=True,buildReturned=True,manifestPresent=True,bundleExists=True,
            bundleBuilt=True,gamePlayerBuilt=False,bundleBytes=100,rows=[dict(ordinal=i,activePassCount=1,serializedSubshaderCount=1,
            serializedPassCount=1,initialErrors=0,finalErrors=0,shaderHasError=False,exactName=True,sourceExact=True,
            shaderErrorChecked=True,materialCreated=True) for i in range(4)])
    def test_fixture(self):
        self.assertEqual(len(FIXTURES),4)
        for i,s in enumerate(FIXTURES):
            self.assertIn(f'Hidden/GTPackedBatch{i}',s);self.assertEqual(s.count("HLSLPROGRAM"),1)
            self.assertEqual(s.count("ENDHLSL"),1);self.assertEqual(s.count("Pass {"),1)
            for n,k in ARMS[i]:self.assertIn("Texture"+k+"<float4> _GTPacked"+n+";",s)
    def test_fixture_distinct(self):self.assertEqual(len(set(FIXTURES)),4)
    def test_good(self):self.assertTrue(admitted_editor(self.good(),"r"))
    def test_wrong_name(self):
        q=self.good();q["rows"][2]["exactName"]=False
        with self.assertRaises(ValueError):admitted_editor(q,"r")
    def test_wrong_pass(self):
        q=self.good();q["rows"][2]["serializedPassCount"]=4
        with self.assertRaises(ValueError):admitted_editor(q,"r")
    def test_missing_shader(self):
        q=self.good();q["rows"].pop()
        with self.assertRaises(ValueError):admitted_editor(q,"r")
    def test_source_drift(self):
        q=self.good();q["rows"][0]["sourceExact"]=False
        with self.assertRaises(ValueError):admitted_editor(q,"r")
    def test_compiler(self):
        q=self.good();q["rows"][1]["finalErrors"]=1
        with self.assertRaises(ValueError):admitted_editor(q,"r")
    def test_wrong_run(self):
        with self.assertRaises(ValueError):admitted_editor(self.good(),"other")
    def test_player(self):
        q=self.good();q["gamePlayerBuilt"]=True
        with self.assertRaises(ValueError):admitted_editor(q,"r")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true");ap.add_argument("--emit-shaders",type=Path)
    for k in ("private","project","decoder","output"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run");a=ap.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_PACKED_BATCH_CONTROLS_PASS="+str(r.testsRun));return
    if a.emit_shaders:
        for i,s in enumerate(FIXTURES):
            with (a.emit_shaders/f"input-{i}.shader").open("x") as f:f.write(s)
        return
    d=diagnostic(a.private,a.run);print("GT_PACKED_BATCH_EDITOR "+json.dumps(d,sort_keys=True))
    try:q=observe(a)
    except Exception as e:q=dict(status="INCONCLUSIVE_AUTHORED_PACKED_SHADER_BATCH",category=type(e).__name__,reason=str(e)[:120],editor=d,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_PACKED_BATCH "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()

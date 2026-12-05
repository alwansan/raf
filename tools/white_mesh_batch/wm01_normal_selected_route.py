"""Observe actual Vulkan draw modules for the authenticated case2 normal contrast.
Only bounded aggregate counts and unambiguous catalog ordinals leave the runner.
This does not prove original full-game route selection or texture semantics.
"""
import argparse,collections,json,re,subprocess,tarfile,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_normal_scene_contrast as normal
from tools.white_mesh_batch import wm01_sample_scene_bundle as bundles
from tools.white_mesh_batch import wm01_scene_bundle_probe as catalog
from tools.white_mesh_batch import wm01_integrated_original_routes as ir
from tools.white_mesh_batch import wm01_android_layer_canary as layer
prior=normal.prior
need=normal.need;load=normal.load;sha=normal.sha
NAMES=normal.NAMES
MARKERS=tuple(n.lower()+"_v"+str(v) for n in NAMES for v in range(2))
LIMIT=64*1024*1024

def history():
    normal.history()
    a=load(Path("clients/WHITE_MESH/actual-47571454733.json"));q=a["observation"];g=a["transport"]
    need(a["run_id"]==47571454733 and a["job_id"]==145835033487 and a["head_sha"]=="0346f79df4328a350bf8c21fa036af2478382fd6" and a["conclusion"]=="success" and a["authored_controls"]==51)
    need(q["status"]=="OBSERVED_TARGETED_NORMAL_BINDING_CONTRAST" and q["private_frames"]==64 and q["only_normal_binding_changed"] is q["repeat_rollback_exact"] is q["baseline_historical_counters_exact"] is True and g["layer_disabled_exact"] is g["four_input_byte_comparisons"] is g["clean_exit"] is True)
    need(a["bundle_observation"]["total_exact_candidate_pairs_across_cases"]==2096)
    need([v["view"] for v in q["views"]]==[0,1] and [v["comparisons"][0]["changed_rgb_positions"] for v in q["views"]]==[240,237] and all(v["comparisons"][2]["changed_rgb_positions"]==0 for v in q["views"]))
    for v in q["views"]:need(all(x["coverage"]["dual_background_union_mask_equal"] is True for x in v["comparisons"]))
    b=load(Path("clients/WHITE_MESH/actual-47515658915.json"));r=b["route"]
    need(b["run_id"]==47515658915 and b["job_id"]==145660510835 and b["head_sha"]=="73bf4a1faa53c32da88739345ae424c594e30a75" and b["conclusion"]=="success" and r["status"]=="OBSERVED_FULL_DIAGNOSTIC_MODULE_PAIRS" and r["integrated_exact_contexts"]==8 and r["both_clean_exit"] is True)
    return q

def stage(out):
    history();normal.stage_runtime(out)
    p=out/prior.PLAYER;s=p.read_text()
    s=prior.replace(s,'static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){','static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label,string marker=null,string id=null){')
    s=prior.replace(s,'     cam.Render();RenderTexture.active=rt;','     if(marker!=null){Need(id!=null);Atomic(marker,id);}\n     cam.Render();RenderTexture.active=rt;')
    s=prior.replace(s,'}finally{RenderTexture.active=before;}','}finally{RenderTexture.active=before;if(marker!=null&&File.Exists(marker))File.Delete(marker);}')
    s=prior.replace(s,'void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file){','void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file,string marker){')
    s=prior.replace(s,'mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,bg+"_draw"));','mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,bg+"_draw",bg=="black"?marker:null,arm.name.ToLowerInvariant()+"_v"+v));')
    s=prior.replace(s,'Observe(scene,q,input,arm,stream);','Observe(scene,q,input,arm,stream,Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture","marker"));')
    s=prior.replace(s,'Directory.CreateDirectory(root);Atomic(Path.Combine(root,"ready")','Directory.CreateDirectory(root);string trace=Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture");Need(!Directory.Exists(trace));Directory.CreateDirectory(trace);Atomic(Path.Combine(root,"ready")')
    p.write_text(s)
    p=out/prior.TRANSPORT;t=p.read_text()
    t=prior.replace(t,'mode=actual;[[ "\x24{5:?mode}" == actual ]]',r'''mode=actual;[[ "\x24{5:?mode}" == actual ]]
arm="\x24{6:?arm}";[[ "$arm" == baseline || "$arm" == observed ]]
layer="$(realpath "\x24{7:?layer}")";test -f "$layer"
reset_layer(){
  adb shell settings put global enable_gpu_debug_layers 0 >/dev/null
  adb shell settings delete global gpu_debug_app >/dev/null
  adb shell settings delete global gpu_debug_layers >/dev/null
  adb shell settings delete global gpu_debug_layer_app >/dev/null
}'''.replace(r'\x24',chr(36)))
    t=prior.replace(t,'    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true','    reset_layer || true\n    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true\n    adb shell rm -f /data/local/tmp/libVkLayer_GT_fire34_draw.so >/dev/null 2>&1 || true')
    start=t.index("phase=layer_disabled\n");end=t.index("phase=launch\n",start)
    t=t[:start]+r'''phase=layer_config
reset_layer
[[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 0 ]]
if [[ "$arm" == observed ]];then
  adb push "$layer" /data/local/tmp/libVkLayer_GT_fire34_draw.so >"$priv/layer-push.log" 2>&1
  adb shell chmod 644 /data/local/tmp/libVkLayer_GT_fire34_draw.so
  adb shell run-as "$pkg" cp /data/local/tmp/libVkLayer_GT_fire34_draw.so libVkLayer_GT_fire34_draw.so
  adb exec-out run-as "$pkg" cat libVkLayer_GT_fire34_draw.so >"$priv/layer-readback.so"
  cmp -s "$layer" "$priv/layer-readback.so";rm -f "$priv/layer-readback.so"
  adb shell settings put global enable_gpu_debug_layers 1
  adb shell settings put global gpu_debug_app "$pkg"
  adb shell settings put global gpu_debug_layers VK_LAYER_GT_fire34_draw_observer
  [[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 1 ]]
  [[ "$(adb shell settings get global gpu_debug_app | tr -d '\r')" == "$pkg" ]]
  [[ "$(adb shell settings get global gpu_debug_layers | tr -d '\r')" == VK_LAYER_GT_fire34_draw_observer ]]
  touch "$priv/layer-enabled-exact"
else
  touch "$priv/layer-disabled-exact"
fi
'''+t[end:]
    t=prior.replace(t,'phase=ack\npid=',r'''phase=private_trace_pull
timeout 90 adb shell -T "run-as $pkg tar -C files/wm01-layer-capture -cf - ." 2>"$priv/trace-pull.log" | head -c 67108865 >"$priv/trace.tar"
[[ "$(wc -c <"$priv/trace.tar")" -le 67108864 ]]
phase=ack
pid=''')
    t=prior.replace(t,'"$pkg" baseline "$priv/crash-matched"','"$pkg" "$arm" "$priv/crash-matched"')
    t=prior.replace(t,'python3 - "$priv" "$apk_sha" "$run" <<\'PY\'','python3 - "$priv" "$apk_sha" "$run" "$arm" <<\'PY\'')
    t=prior.replace(t,'layer_disabled_exact=(p/"layer-disabled-exact").is_file(),','layer_arm=sys.argv[4],layer_disabled_exact=(p/"layer-disabled-exact").is_file(),layer_enabled_exact=(p/"layer-enabled-exact").is_file(),')
    t=prior.replace(t,'assert q["clean_exit"] and q["four_input_byte_comparisons"] and q["layer_disabled_exact"]','assert q["clean_exit"] and q["four_input_byte_comparisons"] and ((q["layer_arm"]=="baseline" and q["layer_disabled_exact"] and not q["layer_enabled_exact"]) or (q["layer_arm"]=="observed" and q["layer_enabled_exact"] and not q["layer_disabled_exact"]))')
    t=prior.replace(t,'phase=complete\n','reset_layer\nphase=complete\n')
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)
    print("WM01_NORMAL_ROUTE_STAGE=PASS markers=8 source_free=true")

def archive(path):
    need(path.is_file() and 1024<=path.stat().st_size<=LIMIT and path.stat().st_size%512==0)
    with path.open("rb") as f:
        f.seek(-1024,2);need(f.read()==b"\0"*1024)
    out={};total=0
    with tarfile.open(path,"r:") as t:
        for m in t:
            n=m.name.removeprefix("./")
            if m.isdir() and n in ("","."):continue
            need(m.isfile() and not m.issym() and not m.islnk() and n not in out and (n=="capture-error" or re.fullmatch(r"(?:etc|packed|unpacked|etc_rollback)_v[01]-[0-9]{1,3}\.(?:json|vert\.spv|frag\.spv)",n)))
            need(0<m.size<=2*1024*1024 and len(out)<769)
            total+=m.size;need(total<=LIMIT);f=t.extractfile(m);need(f is not None)
            raw=f.read(m.size+1);need(len(raw)==m.size);out[n]=raw
    return out

def collect(files,index_count,validate):
    need("capture-error" not in files and type(index_count) is int and index_count>0)
    rows={m:[] for m in MARKERS};seen=set();total=0
    for n,raw in sorted(files.items()):
        if not n.endswith(".json"):continue
        stem=n[:-5];m=stem.rsplit("-",1)[0];r=json.loads(raw);total+=1;seen.add(n)
        need(m in rows and r["schema"]==1 and r["marker"]==m and type(r["count"]) is int and type(r["instances"]) is int)
        for ext in (".vert.spv",".frag.spv"):
            if stem+ext in files:seen.add(stem+ext)
        if r["kind"]!="draw_indexed" or r["count"]!=index_count:continue
        need(r["instances"]==1 and r["complete"] is True and r["dynamic_vertex"] is False and r["vertex_entry"] and r["fragment_entry"])
        v=files[stem+".vert.spv"];f=files[stem+".frag.spv"];validate(v,0);validate(f,4)
        rows[m].append((sha(v),sha(f)))
    need(total<=256 and set(files)==seen)
    return rows,total

def classify(rows,pairs):
    need(set(rows)==set(MARKERS))
    by_pair=collections.defaultdict(list)
    for key,pair in pairs.items():
        need(pair is not None);by_pair[pair].append(key)
    ordinals={lane:{k:i for i,k in enumerate(sorted(k for l,k in pairs if l==lane))} for lane in {l for l,k in pairs}}
    result=[];selected={}
    for m in MARKERS:
        xs=rows[m];r=dict(marker=m,target_draw_count=len(xs),target_unique=len(xs)==1)
        if len(xs)==1:
            selected[m]=xs[0];keys=by_pair.get(xs[0],[])
            r.update(catalog_pair_exact=bool(keys),catalog_key_candidates=len(keys),catalog_key_unique=len(keys)==1)
            if len(keys)==1:
                l,k=keys[0];r.update(lane_ordinal=l,key_ordinal=ordinals[l][k])
        result.append(r)
    same=[]
    for v in range(2):
        p=[selected.get(n.lower()+"_v"+str(v)) for n in NAMES]
        same.append(dict(view=v,all_four_comparable=all(x is not None for x in p),etc_rollback_pair_exact=p[0] is not None and p[0]==p[3],packed_unpacked_pair_exact=p[1] is not None and p[1]==p[2],all_four_pair_exact=p[0] is not None and all(x==p[0] for x in p)))
    return dict(markers=result,unique_target_markers=sum(r["target_unique"] for r in result),catalog_exact_markers=sum(r.get("catalog_pair_exact") is True for r in result),unique_catalog_key_markers=sum(r.get("catalog_key_unique") is True for r in result),views=same)

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",case_index=2,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_lighting_verified=False,original_shader_sampling_semantics_verified=False,original_game_route_verified=False,original_payload_exported=False,XAPK=False)
    try:
        historical=history();b=load(a.baseline_verify);need(b["status"]=="OBSERVED_TARGETED_NORMAL_BINDING_CONTRAST" and b["views"]==historical["views"] and b["private_frames"]==64 and b["repeat_rollback_exact"] is True)
        build=normal.runtime.build_gate(a.build,a.thread,a.run_id,a.apk);normal.runtime.case_gate(load(a.bundle_verify),2)
        o["phase"]="paired_transport"
        for root,arm in ((a.baseline,"baseline"),(a.observed,"observed")):
            g=load(root/"guest-safe.json");d=load(root/"boot-diagnostic-safe.json")
            need(g["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["layer_arm"]==arm)
            need(g["layer_disabled_exact"] is (arm=="baseline") and g["layer_enabled_exact"] is (arm=="observed"))
            need(g["clean_exit"] is g["process_exit_observed"] is g["four_input_byte_comparisons"] is g["raster_pulled"] is True and g["fatal_signal_count"]==g["java_fatal_count"]==g["matched_process_records"]==0)
        for n in ("input.json","bundle","integrated-bundle","mesh-bundle","receipt.json","traced-raster.rgba"):
            need((a.baseline/n).read_bytes()==(a.observed/n).read_bytes())
        need((a.baseline/"traced-raster.rgba").stat().st_size==normal.TOTAL)
        o.update(layer_off_on_frames_exact=64,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True)
        o["phase"]="trace";need(archive(a.baseline/"trace.tar")=={})
        q=load(a.observed/"input.json");need(q["run_id"]==a.run_id and q["case_index"]==2)
        rows,total=collect(archive(a.observed/"trace.tar"),q["index_count"],layer.validate);o["all_observed_draws"]=total
        o["phase"]="catalog"
        packet=load(normal.ROOT/"input.json");built=load(normal.ROOT/"scene-bundle-build.json")
        need(packet["run_id"]==built["run_id"]==a.run_id and built["input_sha256"]==sha((normal.ROOT/"input.json").read_bytes()))
        _,tree=bundles.read_arm(normal.ROOT/"scene-bundles/case2/B/wm01-traced-scene",packet["cases"][2],built["arms"][7],1,{})
        need(tree is not None)
        shader_packet=load(ir.P/"input.json");need(shader_packet["run_id"]==a.run_id)
        pairs=catalog.catalog(tree,shader_packet,a.decoder)
        need(len(pairs)==524 and all(x is not None for x in pairs.values()))
        o.update(catalog_pairs=len(pairs),distinct_module_pairs=len(set(pairs.values())))
        o["phase"]="attribution";o.update(classify(rows,pairs))
        need(o["unique_target_markers"]==o["catalog_exact_markers"]==8 and all(v["etc_rollback_pair_exact"] for v in o["views"]))
        o.update(status="OBSERVED_CASE2_SELECTED_VULKAN_MODULE_PAIRS",phase="complete",actual_selected_module_pairs_verified=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NORMAL_SELECTED_ROUTE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_CASE2_SELECTED_VULKAN_MODULE_PAIRS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p);self.assertIn("layer-enabled-exact",(p/prior.TRANSPORT).read_text());self.assertIn("wm01-layer-capture",(p/prior.PLAYER).read_text())
    def test_catalog_ambiguity(self):
        rows={m:[("a","b")] for m in MARKERS}
        q=classify(rows,{(0,("k",)):("a","b"),(1,("z",)):("a","b")})
        self.assertEqual((q["unique_target_markers"],q["catalog_exact_markers"],q["unique_catalog_key_markers"]),(8,8,0))
        self.assertTrue(all(x["all_four_pair_exact"] for x in q["views"]))
    def test_missing_duplicate_and_rollback(self):
        rows={m:[("a","b")] for m in MARKERS};rows["packed_v0"]=[];rows["unpacked_v1"]=[("a","b")]*2;rows["etc_rollback_v0"]=[("c","d")]
        q=classify(rows,{(0,("k",)):("a","b")})
        self.assertEqual((q["unique_target_markers"],q["catalog_exact_markers"]),(6,5))
        self.assertFalse(q["views"][0]["etc_rollback_pair_exact"])
    def test_collect_orphans(self):
        with self.assertRaises(ValueError):collect({"etc_v0-0.vert.spv":b"x"},3,lambda *_:None)
        with self.assertRaises(ValueError):collect({"capture-error":b"x"},3,lambda *_:None)
    def test_collect_target(self):
        r=dict(schema=1,marker="etc_v0",kind="draw_indexed",count=3,instances=1,complete=True,dynamic_vertex=False,vertex_entry="main",fragment_entry="main")
        files={"etc_v0-0.json":json.dumps(r).encode(),"etc_v0-0.vert.spv":b"v","etc_v0-0.frag.spv":b"f"}
        x,n=collect(files,3,lambda *_:None);self.assertEqual((n,x["etc_v0"]), (1,[(sha(b"v"),sha(b"f"))]))
        r["instances"]=2;files["etc_v0-0.json"]=json.dumps(r).encode()
        with self.assertRaises(ValueError):collect(files,3,lambda *_:None)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("out","baseline","observed","baseline-verify","build","thread","apk","bundle-verify","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())

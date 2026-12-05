"""Actual case2 isolated storage-channel sensitivity, exact selected route.

Never promote a native encoding from this diagnostic. Every channel gets an
independent layer-off/on guest pair; all source and pixel payloads stay private.
"""
import argparse,json,re,shutil,tarfile,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_normal_selected_route as route
from tools.white_mesh_batch import wm01_normal_fragment_sites as sites
from tools.white_mesh_batch import wm01_normal_route_resource_census as census
from tools.white_mesh_batch import wm01_normal_channel_intervention as channel
from tools.white_mesh_batch import wm01_normal_channel_player_stage as player
normal=route.normal;prior=route.prior;runtime=normal.runtime
need=route.need;load=route.load;sha=route.sha
MARKERS=tuple(n.lower()+"_v"+str(v) for n in channel.ARMS for v in range(2))
FILES=("bundle","integrated-bundle","mesh-bundle","input.json")

def history():
    h=sites.history()
    a=load(Path("clients/WHITE_MESH/actual-47578147512.json"));q=a["observation"]
    need(a["run_id"]==47578147512 and a["job_id"]==145856191028 and a["head_sha"]=="7b390890157587a57a7d809240909e066970cbb2" and a["conclusion"]=="success" and a["authored_controls"]==67)
    need(q["status"]=="OBSERVED_CASE2_STATIC_SELECTED_FRAGMENT_SITES" and q["exact_route_markers"]==8 and q["layer_off_on_frames_exact"]==64)
    need(q["prior_selected_route_reproduced"] is True and q["observation"]["exact_markers"]==8)
    need(all(x["state"]=="exact_named_texture2D" and x["target_static_sites"]==1 and x["target_site_kinds"]=={"implicit_lod":1} and x["metadata_rows"]==3 and x["complete"] is x["all_named_graphs_exact"] is True for x in q["observation"]["markers"]))
    need(a["route"]["markers"]==h["markers"] and a["bundle_observation"]["total_exact_candidate_pairs_across_cases"]==2096)
    return h

def marked_player(s):
    s=player.player(s)
    replace=player.once
    s=replace(s,'static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){','static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label,string marker=null,string id=null){')
    s=replace(s,'     cam.Render();RenderTexture.active=rt;','     if(marker!=null){Need(id!=null);Atomic(marker,id);}\n     cam.Render();RenderTexture.active=rt;')
    s=replace(s,'}finally{RenderTexture.active=before;}','}finally{RenderTexture.active=before;if(marker!=null&&File.Exists(marker))File.Delete(marker);}')
    s=replace(s,'void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file){','void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file,string marker){')
    s=replace(s,'mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,bg+"_draw"));','mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,bg+"_draw",bg=="black"?marker:null,arm.name.ToLowerInvariant()+"_v"+v));')
    s=replace(s,'Observe(scene,q,input,arm,stream);','Observe(scene,q,input,arm,stream,Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture","marker"));')
    s=replace(s,'Directory.CreateDirectory(root);Atomic(Path.Combine(root,"ready")','Directory.CreateDirectory(root);string trace=Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture");Need(!Directory.Exists(trace));Directory.CreateDirectory(trace);Atomic(Path.Combine(root,"ready")')
    return s

def stage(out):
    history()
    route.stage(out) # reuse the exact transport and lifecycle settings
    (out/prior.PLAYER).write_text(marked_player(player.SOURCE.read_text()))
    print("WM01_CHANNEL_ACTUAL_STAGE=PASS source_free=true markers=8")

def prepare(a):
    history();need(a.channel in channel.CHANNELS)
    normal.prepare(a)
    p=load(a.guest/"input.json");base=(a.guest/"integrated-bundle").read_bytes()
    need(sha(base)==p["normal_packed_sha"] and len(base)==p["normal_bytes"]==5592404)
    variant,q=channel.intervene(base,1024,1024,11,a.channel)
    need(q["changed_target_texels"]==1398101 and q["unchanged_other_channel_bytes"]==4194303)
    (a.guest/"mesh-bundle").write_bytes(variant)
    p.pop("normal_packed_sha");p.pop("normal_unpacked_sha")
    p.update(channel_intervention=True,channel=a.channel,normal_base_sha=sha(base),normal_variant_sha=sha(variant))
    (a.guest/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    print("WM01_CHANNEL_INPUT=PASS channel="+a.channel+" full_mips=11")

def archive(path,markers):
    need(path.is_file() and 1024<=path.stat().st_size<=route.LIMIT and path.stat().st_size%512==0)
    with path.open("rb") as f:
        f.seek(-1024,2);need(f.read()==b"\0"*1024)
    out={};total=0
    with tarfile.open(path,"r:") as t:
        for m in t:
            n=m.name.removeprefix("./")
            if m.isdir() and n in ("","."):continue
            need(m.isfile() and not m.issym() and not m.islnk() and n not in out)
            z=re.fullmatch(r"([a-z_]+_v[01])-[0-9]{1,3}\.(json|vert\.spv|frag\.spv)",n)
            need(z is not None and z[1] in markers and 0<m.size<=2*1024*1024 and len(out)<24)
            total+=m.size;need(total<=route.LIMIT);f=t.extractfile(m);need(f is not None)
            raw=f.read(m.size+1);need(len(raw)==m.size);out[n]=raw
    return out

def targets(files,index_count,validate):
    need(type(index_count) is int and index_count>0 and len(files)==24)
    selected={};fragments={};seen=set()
    for n,raw in sorted(files.items()):
        if not n.endswith(".json"):continue
        stem=n[:-5];m=stem.rsplit("-",1)[0];r=json.loads(raw)
        need(m in MARKERS and m not in selected and r["marker"]==m and r["schema"]==1)
        need(r["kind"]=="draw_indexed" and type(r["count"]) is int and r["count"]==index_count and type(r["instances"]) is int and r["instances"]==1)
        need(r["complete"] is True and r["dynamic_vertex"] is False and r["vertex_entry"] and r["fragment_entry"])
        v=files[stem+".vert.spv"];f=files[stem+".frag.spv"];validate(v,0);validate(f,4)
        selected[m]=(sha(v),sha(f));fragments[m]=f;seen.update((n,stem+".vert.spv",stem+".frag.spv"))
    need(set(selected)==set(MARKERS) and seen==set(files) and len(set(selected.values()))==1)
    return selected,fragments

def admit_guest(root,arm,run,build,p):
    g=load(root/"guest-safe.json");d=load(root/"boot-diagnostic-safe.json");r=load(root/"receipt.json")
    need(g["run_id"]==p["run_id"]==r["run_id"]==run and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["layer_arm"]==arm)
    need(g["layer_disabled_exact"] is (arm=="baseline") and g["layer_enabled_exact"] is (arm=="observed"))
    need(g["clean_exit"] is g["process_exit_observed"] is g["four_input_byte_comparisons"] is g["raster_pulled"] is True and g["fatal_signal_count"]==g["java_fatal_count"]==g["matched_process_records"]==0)
    need(r["input_sha256"]==sha((root/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True and r["unity_version"]=="2021.3.45f2")
    need(r["case_index"]==2 and r["channel"]==p["channel"] and r["channel_changed_texels"]==1398101 and r["frames_written"]==64)
    for k in ("normal_base_exact","normal_variant_exact","normal_rollback_exact","only_normal_binding_changed","channel_payload_isolated","native_object_reused","native_rollback_exact","normal_dimensions_exact","normal_unique_slot_exact","normal_source_sampler_exact","sampler_filter_exact","sampler_aniso_exact","sampler_bias_exact","sampler_wrap_u_exact","sampler_wrap_v_exact","sampler_wrap_w_exact"):
        need(r[k] is True)
    need([x["name"] for x in r["arms"]]==list(channel.ARMS))
    for i,x in enumerate(r["arms"]):
        need(normal.admit_scene_state(x) and x["channel_payload_exact"] is (i>0))
        need(all(x[k] is True for k in runtime.ARM_FLAGS) and x["shader_supported_rows"]==x["shader_names_exact"]==x["keyword_rows_exact"]==1 and x["hierarchy_depth"]==p["depth"] and x["texture_partition"]==x["texture_shapes_exact"]==x["nonnull_exact"]==3 and x["uv_exact"]==x["exposed_slot_rows"]==9 and x["null_exact"]==6)
    return r

def checkpoint(root):
    # Bounded failure evidence only; no private values, hashes or raw paths.
    try:
        r=load(root/"receipt.json")
        names=("start","environment","input","load","scene_identity","normal_slot","normal_dimensions","normal_unique_slot","normal_source_sampler","native_base","channel_payload","binding_population","rollback","unload","complete",*("draw_"+n for n in channel.ARMS))
        return dict(receipt_present=True,phase=r.get("phase") if r.get("phase") in names else "unknown",
            failed_phase=r.get("failed_phase") if r.get("failed_phase") in names else None,
            failure_line=r.get("failure_line") if type(r.get("failure_line")) is int and 0<=r["failure_line"]<=1000 else None,
            frames_written=r.get("frames_written") if type(r.get("frames_written")) is int and 0<=r["frames_written"]<=64 else None,
            native_object_reused=r.get("native_object_reused") is True,channel_payload_isolated=r.get("channel_payload_isolated") is True,
            native_rollback_exact=r.get("native_rollback_exact") is True)
    except Exception:return dict(receipt_present=False)

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",channel=a.channel,case_index=2,game_runtime=False,physical_phone=False,
        original_lighting_verified=False,original_encoding_verified=False,shader_channel_consumption_proven=False,
        white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    try:
        h=history();need(a.channel in channel.CHANNELS)
        build=runtime.build_gate(a.build,a.thread,a.run_id,a.apk);runtime.case_gate(load(a.bundle_verify),2)
        o["phase"]="input";p=load(a.baseline/"input.json")
        need(p["case_index"]==2 and p["channel"]==a.channel and p["channel_intervention"] is True)
        for f in FILES:need((a.baseline/f).read_bytes()==(a.observed/f).read_bytes())
        base=(a.baseline/"integrated-bundle").read_bytes();variant=(a.baseline/"mesh-bundle").read_bytes()
        need(sha(base)==p["normal_base_sha"] and sha(variant)==p["normal_variant_sha"])
        source=load(normal.ROOT/"source-mip-private.json");packet=load(normal.ROOT/"input.json")
        need(source["run_id"]==packet["run_id"]==a.run_id and source["input_sha256"]==sha((normal.ROOT/"input.json").read_bytes()))
        _,_,x=normal.target(packet,source);raw=bytes.fromhex(x["private_payload_hex"])
        need(sha(raw)==x["payload_sha256"] and len(raw)==x["payload_bytes"])
        variants,_=normal.native.payloads(raw,x["width"],x["height"],x["mips"])
        need(base==variants["packed"])
        o["payload_audit"]=channel.audit(base,variant,1024,1024,11,a.channel)
        o["phase"]="paired_guest";o["guest_checkpoints"]={arm:checkpoint(root) for root,arm in ((a.baseline,"baseline"),(a.observed,"observed"))}
        r=admit_guest(a.baseline,"baseline",a.run_id,build,p);admit_guest(a.observed,"observed",a.run_id,build,p)
        for f in ("receipt.json","traced-raster.rgba"):need((a.baseline/f).read_bytes()==(a.observed/f).read_bytes())
        o.update(layer_off_on_frames_exact=64,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True,same_native_object_verified=True)
        o["phase"]="raster";pixels=(a.baseline/"traced-raster.rgba").read_bytes()
        o["raster"]=channel.measure_receipt(r["arms"],pixels)
        # Match the prior exact ETC and packed diagnostic counters, not only
        # output shape. All channels use the same baseline.
        old=load(Path("clients/WHITE_MESH/actual-47574459937.json"))["observation"]["views"]
        clear=bytes((0,0,0,255))*(128*128);F=normal.FRAME
        for v in (0,1):
            a0=pixels[(v*8+1)*F:(v*8+2)*F];b0=pixels[(16+v*8+1)*F:(16+v*8+2)*F]
            need(normal.coverage.raster.measure(clear,a0)==old[v]["baseline"])
            need(normal.coverage.raster.measure(clear,b0)==old[v]["comparisons"][0]["second_metrics"])
        o["historical_baselines_exact"]=True
        o["phase"]="trace";need(archive(a.baseline/"trace.tar",MARKERS)=={})
        selected,fragments=targets(archive(a.observed/"trace.tar",MARKERS),p["index_count"],route.layer.validate)
        o["phase"]="catalog"
        root=normal.ROOT;built=load(root/"scene-bundle-build.json")
        need(packet["run_id"]==built["run_id"]==a.run_id and built["input_sha256"]==sha((root/"input.json").read_bytes()))
        _,tree=route.bundles.read_arm(root/"scene-bundles/case2/B/wm01-traced-scene",packet["cases"][2],built["arms"][7],1,{})
        shader=load(route.ir.P/"input.json");need(tree is not None and shader["run_id"]==a.run_id)
        pairs=route.catalog.catalog(tree,shader,a.decoder);need(len(pairs)==524 and len(set(pairs.values()))==436 and all(x is not None for x in pairs.values()))
        lane0=sorted(k for lane,k in pairs if lane==0);need(len(lane0)>20)
        expected=(0,lane0[20]);pair=next(iter(selected.values()))
        need([k for k,v in pairs.items() if v==pair]==[expected])
        o.update(exact_route_markers=8,all_same_module_pair=True,lane_ordinal=0,key_ordinal=20)
        o["phase"]="static_site"
        q=census.selected_fragment_census(tree,shader,pairs,selected,fragments,load(a.integrated_verify),channel_intervention=True)
        need(q["exact_markers"]==8 and all(m["complete"] is m["all_named_graphs_exact"] is True and m["state"]=="exact_named_texture2D" and m["metadata_rows"]==3 and m["candidate_keys"]==1 and m["target_static_sites"]==1 and m["target_site_kinds"]=={"implicit_lod":1} for m in q["markers"]))
        o.update(static_named_sample_sites_exact=True,status="OBSERVED_CASE2_ISOLATED_NORMAL_CHANNEL",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_NORMAL_CHANNEL_ACTUAL "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_CASE2_ISOLATED_NORMAL_CHANNEL" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_staging(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p);s=(p/prior.PLAYER).read_text()
            self.assertIn("arm.name.ToLowerInvariant()",s)
            self.assertIn("native_rollback_exact",s)
            self.assertIn("wm01-layer-capture",s)
    def test_targets(self):
        files={}
        for m in MARKERS:
            stem=m+"-0";files[stem+".json"]=json.dumps(dict(marker=m,schema=1,kind="draw_indexed",count=3,instances=1,complete=True,dynamic_vertex=False,vertex_entry="main",fragment_entry="main")).encode()
            files[stem+".vert.spv"]=b"v";files[stem+".frag.spv"]=b"f"
        q,f=targets(files,3,lambda *_:None);self.assertEqual(len(q),8);self.assertEqual(len(f),8)
        files[MARKERS[0]+"-0.frag.spv"]=b"changed"
        with self.assertRaises(ValueError):targets(files,3,lambda *_:None)
        del files[MARKERS[0]+"-0.frag.spv"]
        with self.assertRaises(ValueError):targets(files,3,lambda *_:None)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"));p.add_argument("--channel",choices=channel.CHANNELS)
    for k in ("out","guest","baseline","observed","build","thread","apk","bundle-verify","decoder","integrated-verify"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int,default=2);a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)

if __name__=="__main__":raise SystemExit(main())

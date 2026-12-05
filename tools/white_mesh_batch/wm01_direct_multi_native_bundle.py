"""All ten original texture dependencies of the deferred three-slot renderer.
Exact source material packet retained privately; texture-only bundle, no
pretended material or shader binding, no substitute shader or texture.
"""
import argparse,contextlib,gc,json,re,tempfile,unittest
from pathlib import Path
from collections import defaultdict,Counter
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import wm01_direct_multi_geometry_metadata as prior
P=prior.P
def need(ok):direct.need(ok,"multi_native_contract")
def history():
    prior.history();prior.failed_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47463771779.json").read_text());q=a["observation"]
    need(a["run"]==47463771779 and a["head"]=="eb2c1ea1eada0e1f731f2aa3d62c13ee9f386388" and a["conclusion"]=="failure" and a["authored_controls"]==11 and q["isolation_measurement_complete"] is True and q["isolated_repeat_observation_exact"] is True and q["original_geometry_and_readability_exact"] is False)
    for r in [q["rows"][3],*q["solo_rows"]]:
        need(r["normalized_geometry_exact"] is True and r["readability_exact"] is True and r["channel_delta"]["differences"]==[dict(attribute=1,category="high_nibble_removed",field="dimension")])
    direct.texture_history()
    b=json.loads(Path("clients/WHITE_MESH/actual-47403704458.json").read_text());s=b["observation"]
    need(b["run"]==47403704458 and b["conclusion"]=="success" and s["multi_texture_providers_rehashed"] is True and s["multi_extra_texture_bytes_read"]==9786816 and s["multi_extra_native_mips_decoded"]==57)
def material_gate(rows):
    need(type(rows) is list and len(rows)==3 and [r["shader_ordinal"] for r in rows]==[0,1,1])
    for i,r in enumerate(rows):
        slots=r["slots"];need(r["ordinal"]==i and len(slots)==9 and len({x["name"] for x in slots})==9 and sum(x["texture"]!=-1 for x in slots)==[5,3,2][i])
        need(all(type(x["texture"]) is int and -1<=x["texture"]<10 and len(x["uv_bits"])==4 and all(type(b) is int and -2**31<=b<2**31 for b in x["uv_bits"]) for x in slots))
        need(r["keywords"]==sorted(set(r["keywords"])))
        need(all(len(r[k])==len({x["name"] for x in r[k]}) for k in ("colors","floats","ints")))
    need({x["texture"] for r in rows for x in r["slots"] if x["texture"]!=-1}==set(range(10)))
    need([len(rows[i]["colors"]) for i in (1,2)]==[2,2] and [len(rows[i]["floats"]) for i in (1,2)]==[16,16] and [len(rows[i]["keywords"]) for i in (1,2)]==[2,1])
def provider_gate(sizes):
    need(type(sizes) is list and 1<=len(sizes)<=6 and all(type(n) is int and 0<n<=direct.MAX_STREAM_TOTAL for n in sizes) and sum(sizes)<=4804912896)
def packet_gate(packet,material,run,root):
    from tools.gt_top_engine_cohort_payload import mip_census as mip
    need(packet["run_id"]==material["run_id"]==run and packet["candidate_sha256"]==prior.prior.meshes.digest((root/"materials.json").read_bytes()))
    material_gate(material["materials"]);items=packet["items"];need(len(items)==10)
    for i,x in enumerate(items):
        need(x["raw_file"]==f"native{i}.raw" and type(x["srgb"]) is bool and x["format"] in (10,12) and 0<x["raw_bytes"]<=32*1024**2)
        raw=(root/x["raw_file"]).read_bytes()
        need(len(raw)==x["raw_bytes"]==sum(r[3] for r in mip.layout(x["width"],x["height"],x["mips"],x["format"])) and prior.prior.meshes.digest(raw)==x["raw_sha256"])
    need(sum(x["raw_bytes"] for x in items)<=17476520+9786816 and sum(x["mips"] for x in items)<=191)
    need(sum(items[i]["raw_bytes"] for i in material["additional_texture_ordinals"])==9786816 and sum(items[i]["mips"] for i in material["additional_texture_ordinals"])==57)
    need(material["additional_texture_ordinals"]==sorted({x["texture"] for r in material["materials"][1:] for x in r["slots"] if x["texture"]!=-1}))
    return items
def capture(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.gt_zip2_payloads import fingerprint
    from tools.white_mesh_batch import active_scene_native_mip as native
    from tools.white_mesh_batch.wm01_direct_material_bundle import source_row
    from tools.gt_top_engine_cohort_payload import mip_census as mip
    need(out["multi_metadata_closure_complete"] is True)
    row=closure.select_multi(rows,materials);refs=[tuple(x) for x in row["material_refs"]];need(row["material_slot"]==0 and len(refs)==len(set(refs))==3)
    cache={}
    def file(n):
        if n not in cache:cache[n]=UnityPy.load(str(paths[n])).file
        return cache[n]
    def obj(k,typ):
        o,why=closure.typed_key(file,paths,k,typ);need(why=="typed");return o
    target_rows=[];shaders=[];target_sets=[]
    for i,k in enumerate(refs):
        t=obj(k,"Material").read_typetree();ext=[x.path for x in file(k[0]).externals]
        sh=resolve_pointer(k[0],ext,t["m_Shader"]);need(sh is not None)
        st=obj(sh,"Shader").read_typetree()["m_ParsedForm"]["m_PropInfo"]["m_Props"]
        tex={p["m_Name"] for p in st if p["m_Type"]==4};need(len(tex)==9)
        m=source_row(t,k[0],ext,normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
        need({x["name"] for x in m["slots"]}==tex)
        target_rows.append(m);shaders.append(sh);target_sets.append({x["target"] for x in m["slots"] if x["target"] is not None})
    need(shaders[0]==shader and shaders[1]==shaders[2]!=shader and [len(s) for s in target_sets]==[5,3,2] and len(set().union(*target_sets))==10)
    targets=sorted(set().union(*target_sets));lookup={k:i for i,k in enumerate(targets)}
    for i,m in enumerate(target_rows):
        m.update(ordinal=i,shader_ordinal=int(i>0))
        for x in m["slots"]:
            t=x.pop("target");x["texture"]=-1 if t is None else lookup[t]
    material_gate(target_rows)
    q=P/"direct-native";q.mkdir(mode=0o700,parents=True)
    material=dict(run_id=a.run_id,materials=target_rows,additional_texture_ordinals=sorted(lookup[t] for t in target_sets[1]|target_sets[2]))
    (q/"materials.json").write_text(json.dumps(material,sort_keys=True)+"\n")
    req=defaultdict(list);items={}
    for i,k in enumerate(targets):
        name,off,size,x=native.descriptor(obj(k,"Texture2D").read_typetree(check_read=False))
        need("Raft_Data/"+name in records and 0<=off and off+size<=records["Raft_Data/"+name][1])
        req[name].append((i,off,size));items[i]=x
    cache.clear();gc.collect()
    sizes=[records["Raft_Data/"+name][1] for name in sorted(req)];provider_gate(sizes)
    out.update(multi_native_provider_count=len(req),multi_native_provider_bytes_planned=sum(sizes),multi_native_provider_bytes_authenticated=0,multi_native_providers_rehashed=0,multi_native_chains_completed=0)
    decoded=0
    for name,ranges in sorted(req.items()):
        out["phase"]="multi_native_authenticate_provider"
        with tempfile.TemporaryDirectory(prefix="multi-native-",dir=root) as d:
            progress={};src=direct.acquire_streams(a,Path(d),records,{name},progress);pin=tuple(records["Raft_Data/"+name][1:])
            need(progress["stream_provider_bytes_authenticated"]==pin[0])
            data=mip.capture(src/name,pin,ranges)
            for i,_,size in ranges:
                raw=bytes(data.pop(i));x=items[i];need(len(raw)==size)
                obs=direct.texture_chain_observation(raw,mip.layout(x["width"],x["height"],x["mips"],x["format"]),x["format"])
                need(obs["decoded_mips"]==x["mips"]);decoded+=obs["decoded_mips"]
                x.update(raw_file=f"native{i}.raw",raw_sha256=prior.prior.meshes.digest(raw),raw_bytes=size);(q/x["raw_file"]).write_bytes(raw)
                out["multi_native_chains_completed"]+=1
            need(not data and fingerprint(src/name)==pin)
            out["multi_native_providers_rehashed"]+=1;out["multi_native_provider_bytes_authenticated"]+=pin[0]
    packet=dict(run_id=a.run_id,candidate_sha256=prior.prior.meshes.digest((q/"materials.json").read_bytes()),items=[items[i] for i in range(10)])
    packet_gate(packet,material,a.run_id,q)
    (q/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n");(q/"candidate.sha256").write_text(packet["candidate_sha256"]+"\n")
    out.update(multi_native_packet_ready=True,multi_native_material_rows=3,multi_native_slots=27,multi_native_nonnull_slots=10,multi_native_null_slots=17,multi_native_uv_rows=27,multi_native_source_shader_dependencies=2,multi_native_mips=decoded,multi_native_bytes=sum(x["raw_bytes"] for x in items.values()),multi_native_material_numeric_counts=[{k:len(r[k]) for k in ("colors","floats","ints")} for r in target_rows],multi_native_material_keywords=[len(r["keywords"]) for r in target_rows])
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not P.exists() and not prior.prior.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,run_id=run,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            direct.run(a,o,multi_geometry_hook=capture)
            need(o["source_owners_rehashed"] is True and o["multi_native_packet_ready"] is True and o["multi_native_providers_rehashed"]==o["multi_native_provider_count"])
            o["status"]="PREPARED_ORIGINAL_MULTI_NATIVE"
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="multi_native_contract" if str(e)=="multi_native_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_NATIVE_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_ORIGINAL_MULTI_NATIVE" else 2
def verify(stage_path,out,run):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,original_material_binding_verified=False,original_renderer_draw_verified=False,engine_routes_verified=False)
    try:
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from tools.gt_top_engine_mip_import import audit as base
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_ORIGINAL_MULTI_NATIVE" and s["source_owners_rehashed"] is True and s["multi_native_providers_rehashed"]==s["multi_native_provider_count"])
        q=P/"direct-native";packet=json.loads((q/"input.json").read_text());material=json.loads((q/"materials.json").read_text());items=packet_gate(packet,material,run,q)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["status"]=="BUILT" and r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True)
        path=P/"bundle"/"wm01-multi-native";need(path.is_file() and 0<path.stat().st_size<=64*1024**2)
        data=path.read_bytes();need(prior.prior.meshes.digest(data)==r["bundle_sha256"])
        env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        assets=serialized_container(owners[0],owners[0].read_typetree(),{f"wm01_multi_native{i}":"Texture2D" for i in range(10)},o)
        need(o["container_entries"]==10 and o["container_external_or_null"]==0 and sum(z.type.name=="Texture2D" for z in env.objects)==10 and not any(z.type.name in ("Shader","Material","Mesh") for z in env.objects))
        rows=[];o["rows"]=rows
        for i,x in enumerate(items):
            obj=assets[f"wm01_multi_native{i}"];t=obj.read_typetree(check_read=False)
            raw=bytes(obj.read().get_image_data());ref=(q/x["raw_file"]).read_bytes()
            rows.append(dict(ordinal=i,geometry_exact=(t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"],t["m_ColorSpace"])==(x["width"],x["height"],x["mips"],x["format"],int(x["srgb"])),sampler_exact=base.source_sampler(t)==x["source_sampler"],compressed_bytes_exact=raw==ref,mips=x["mips"],raw_bytes=len(raw)))
        need(all(z["geometry_exact"] and z["sampler_exact"] and z["compressed_bytes_exact"] for z in rows))
        need(sum(z["mips"] for z in rows)==s["multi_native_mips"] and sum(z["raw_bytes"] for z in rows)==s["multi_native_bytes"])
        o.update(status="OBSERVED_ORIGINAL_MULTI_NATIVE_TEXTURE_BUNDLE",phase="complete",texture_rows_exact=10,mips_exact=sum(z["mips"] for z in rows),raw_bytes_exact=sum(z["raw_bytes"] for z in rows),bundle_bytes=len(data),private_material_packet_verified=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_native_contract" if str(e)=="multi_native_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_NATIVE_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ORIGINAL_MULTI_NATIVE_TEXTURE_BUNDLE" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_provider(self):provider_gate([10,20])
    def test_provider_cap(self):
        with self.assertRaises(ValueError):provider_gate([direct.MAX_STREAM_TOTAL+1])
    def test_provider_count(self):
        with self.assertRaises(ValueError):provider_gate([1]*7)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id)
if __name__=="__main__":raise SystemExit(main())

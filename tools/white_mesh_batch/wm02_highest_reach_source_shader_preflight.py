"""WM02: distinct highest-reach physical Shader48 cohort preflight.
Join exact original identity, exported ShaderLab and all sixteen material
saved-property and typed Texture2D references. No source payload publication,
new provider, shader replacement, Unity build or white-pixel inference.
"""
import argparse,json,unittest
from pathlib import Path
from collections import Counter,defaultdict
from types import SimpleNamespace
import yaml
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from tools.white_mesh_batch import wm01_other_source_shader_priority as prior
from tools.white_mesh_batch import wm01_cohort_material_texture_preflight as pre
from tools.white_mesh_batch import wm01_missing_texture_storage_audit as storage
from tools.white_mesh_batch import wm01_untested_saved_set_dependencies as dep

tx=prior.tx;need=prior.need;load=prior.load
STATUS="OBSERVED_WM02_HIGHEST_REACH_SOURCE_SHADER_PREFLIGHT"

def history():
    prior.history()
    r=load(Path("clients/WHITE_MESH/actual-48282136950.json"));q=r["observation"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["authored_controls"],r["successful_steps"])==
         (48282136950,148227216073,"1b611dc86a63f4ec7a694dc749edbbbd126dc9cd","success",4,16))
    need(r["cleanup_success"] and q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["other_shader_read_only_inventory_exact"])
    need((q["other_shader_distinct_source_identities"],q["other_shader_ranked_materials"],q["other_shader_ranked_slots"],q["other_shader_exact_material_bodies"],q["other_shader_outside_staged_slots"])==(71,707,20925,704,6))
    row=q["ranked_source_shader_groups"][0]
    need(row["rank"]==1 and row["materials"]==row["exact_material_bodies"]==16 and row["source_slots"]==row["mesh_renderer_slots"]==16718 and row["shader_export_class"]=="exportable_physical_candidate" and row["shader_export_pointer_source_group_count"]==1)
    return row

def choose(groups,weights,mesh,target):
    other={k:v for k,v in groups.items() if k!=target}
    need(bool(other))
    ranked=sorted(other,key=lambda k:(-sum(weights.get(m,0) for m in other[k]),-sum(mesh.get(m,0) for m in other[k]),-len(other[k]),k))
    k=ranked[0]
    need(len(ranked)==1 or sum(weights.get(m,0) for m in other[k])>sum(weights.get(m,0) for m in other[ranked[1]]))
    return k,other[k]

def shader_profile(text,original_name):
    name=exported_shader_identity(text)
    need(isinstance(name,str) and bool(name))
    v=pass_coverage(text)
    return dict(shader_name_exact=name==original_name,exported_dummy_marker="//DummyShaderTextExporter" in text,
                exported_subshader_pass_counts=",".join(map(str,v["subshader_pass_counts"])),
                exported_pass_count=v["pass_count"],exported_programmed_passes=v["passes_with_complete_program"],
                exported_pass_braces_balanced=v["pass_braces_balanced"],
                exported_all_subshaders_programmed=v["all_subshaders_programmed"])

def classify_material(row,env,refs,physical,states):
    exact,closed=dep.material_gate(row,env)
    # material_measure's physical map includes only actual verified texture types.
    complete=bool(exact and closed and all(physical[k] in ("png_importer","other_typed_storage") for k in refs))
    ready=bool(complete and all(states[k][0] in storage.READY for k in refs))
    return exact,complete,ready

def inspect(project,w,t,target,matches,hits,stats,details,progress,*,extra,contrast_hook=None):
    old=history();src=details["source"];folder=src.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in src.records and not p.name.endswith((".resS",".resource"))}
    snap=tx.transfer.inventory(project)
    materials,weights,mesh,classes=prior.scan(src,staged,target,matches,hits,stats,progress)
    groups,_=prior.partition(materials,weights);k,selected=choose(groups,weights,mesh,target);selected=set(selected)
    need(len(groups)==72 and len(selected)==old["materials"] and sum(weights[m] for m in selected)==sum(mesh[m] for m in selected)==old["source_slots"])
    need(k!=target)
    progress["phase"]="wm02_exact_original_shader_and_export_body"
    obj=src.obj(k,"Shader");tree=obj.read_typetree(check_read=False);parsed=tree["m_ParsedForm"];name=parsed["m_Name"]
    need(type(name) is str and bool(name))
    sub=parsed["m_SubShaders"];need(type(sub) is list and 0<len(sub)<=64)
    passes=[len(s["m_Passes"]) for s in sub];need(all(0<=v<=256 for v in passes))
    platforms=tree["platforms"];need(type(platforms) is list and len(platforms)<=128 and all(type(v) is int for v in platforms))
    target_rows=tx.join.inspect_targets(w,{(48,*x) for x in groups}|{(21,*m) for m in selected})
    info,sp,_=target_rows[(48,*k)]
    need(info["classification"]=="exportable_physical_candidate" and sp is not None and sp[0]==4800000 and str(sp[2])=="3")
    need(sum(row[1]==sp for key,row in target_rows.items() if key[0]==48)==1)
    shader_rev=defaultdict(set);mat_rev=defaultdict(set)
    for r in w["objects"]:
        if r["class_id"] not in (21,48) or not r["exportable"]:continue
        p=tx.traces.row_pointer(r);(shader_rev if r["class_id"]==48 else mat_rev)[p[:2]].add(tx.traces.row_source(r))
    need(shader_rev[sp[:2]]=={k})
    mp={}
    for m in selected:
        info,p,_=target_rows[(21,*m)]
        need(info["classification"]=="exportable_physical_candidate" and p is not None and p[0]==2100000 and str(p[2]) in ("2","3") and mat_rev[p[:2]]=={m})
        mp[m]=p
    idx=tx.transfer.meta_index(project,*snap)
    ix=tx.resources.file_index(project,{sp[1]}|{p[1] for p in mp.values()})
    path,meta=ix[sp[1]];need(path.suffix.lower()==".shader" and 0<path.stat().st_size<=8*1024**2 and "ShaderImporter:" in meta and idx[sp[1]]==(path.relative_to(project).as_posix(),False))
    raw=path.read_bytes();profile=shader_profile(raw.decode("utf-8-sig"),name)
    profile.update(original_subshader_pass_counts=",".join(map(str,passes)),original_pass_count=sum(passes),original_platform_count=len(platforms),
                   original_d3d11_platform_present=4 in platforms,original_vulkan_platform_present=18 in platforms,
                   original_shader_raw_bytes=len(obj.get_raw_data()),exported_shader_bytes=len(raw),
                   shader_topology_counts_equal=profile["exported_subshader_pass_counts"]==",".join(map(str,passes)))
    extra.update(profile)
    progress["phase"]="wm02_source_material_texture_references"
    refs={};mats={};types=Counter();keys=set()
    for m in sorted(selected):
        material=src.obj(m,"Material").read_typetree(check_read=False)
        need(src.resolve(m[0],material["m_Shader"])==k)
        env=normalize_texenvs(material["m_SavedProperties"]["m_TexEnvs"])
        need(len(env)<=128)
        rr=set();unproved=0
        for (f,p),_ in env.values():
            if not p:continue
            z=src.resolve(m[0],dict(m_FileID=f,m_PathID=p))
            if z is None or z[0] not in staged:types["outside_or_unresolved"]+=1;unproved+=1;continue
            try:typ=src.file(z[0]).objects[z[1]].type.name
            except Exception:types["object_unproved"]+=1;unproved+=1;continue
            if typ!="Texture2D":types["other_texture_class"]+=1;unproved+=1;continue
            types["texture2d"]+=1;rr.add(z)
        keys.update(rr);refs[m]=rr;mats[m]=(material,env,unproved)
    need(len(keys)<=2048)
    b=load(tx.ROOT/"b02.json");need(w["export_instance"]==b["export_instance"]==t["export_instance"])
    by_ptr,by_guid,_=tx.traces.trace_indexes(w,b)
    targets=pre.inspect_texture_targets(w,keys);rev=defaultdict(set)
    for r in w["objects"]:
        if r["class_id"]==28 and r["exportable"]:
            p=tx.traces.row_pointer(r);rev[(p[1],p[0])].add(tx.traces.row_source(r))
    trace={};trace_states={}
    for z in sorted(keys):
        status,p=pre.texture_trace_state(z,targets,rev,by_ptr,staged);trace_states[z]=status
        if p is not None:trace[(28,*z)]=p
    ix.update(tx.resources.file_index(project,{p[1] for p in trace.values()}))
    progress["phase"]="wm02_texture_physical_and_descriptor_classification"
    physical={};states={};cache={};out=Counter()
    def provider(n,pin):
        if n not in cache:cache[n]=storage.provider_state(folder,n,pin)
        return cache[n]
    for z in sorted(keys):
        p=trace.get((28,*z))
        if p is None:physical[z]="trace_unproved"
        else:
            physical[z]=storage.physical_state(p[1],p,idx,ix,tx.transfer.reg)
        try:states[z]=storage.payload_state(src.obj(z,"Texture2D").read(),src.records,provider)
        except Exception:states[z]=("source_object_unproved",None,0)
        out["wm02_texture_physical_"+physical[z]]+=1
        out["wm02_texture_descriptor_"+states[z][0]]+=1
    for n,s in cache.items():
        need(storage.provider_state(folder,n,src.records["Raft_Data/"+n])==s)
        out["wm02_provider_"+s]+=1
        out["wm02_provider_pinned_bytes_"+s]+=src.records["Raft_Data/"+n][1]
    # Missing PNG or unrelated GUID never becomes a substitute texture.
    typed_ix={p[1]:ix[p[1]] for z in keys if physical[z] in ("png_importer","other_typed_storage") for p in [trace[(28,*z)]]}
    progress["phase"]="wm02_exact_material_saved_values_uv_and_edges"
    for m in sorted(selected):
        material,env,unproved=mats[m];fid,g,_=mp[m];asset=ix[g][0]
        body=tx.resources.document(asset,fid,21)
        exp=yaml.load(body,Loader=tx.fanout.UniqueLoader)["Material"];typed=tx.candidate.typed_material(body)
        need(tx.join.compare_pointer(exp["m_Shader"],g,sp)=="exact_physical_reference")
        row=tx.join.material_measure(material,exp,typed,m[0],g,src.resolve,trace,typed_ix)
        good,closed,ready=classify_material(row,env,refs[m],physical,states)
        good=good and not unproved;closed=closed and good;ready=ready and closed
        for label,flag in (("saved_values_edges_exact",good),("physical_closed",closed),("descriptor_ready",ready)):
            out["wm02_material_"+label]+=int(flag);out["wm02_slots_"+label]+=weights[m]*int(flag)
        out["wm02_texenv_slots"]+=len(env)
        for label,n in row["slot_counts"].items():
            need(label in ("missing_slots","extra_slots","uv_exact","null_exact","nonnull_pointer_uv_physical_exact","nonnull_pointer_uv_target_missing","texture_UV_transform_drift","null_texture_pointer_drift","texture_source_trace_unavailable","local_texture_pointer_drift","texture_pointer_drift","slot_unproved"))
            out["wm02_texenv_"+label]+=n
    need(tx.transfer.inventory(project)==snap and path.read_bytes()==raw)
    need(sum(v for x,v in out.items() if x.startswith("wm02_texture_physical_"))==len(keys))
    need(out["wm02_material_saved_values_edges_exact"]<=16 and out["wm02_material_descriptor_ready"]<=out["wm02_material_physical_closed"]<=out["wm02_material_saved_values_edges_exact"])
    out.update(wm02_selected_materials=16,wm02_source_mesh_renderer_slots=16718,wm02_distinct_texture2d_identities=len(keys),
               wm02_texture2d_nonnull_memberships=types["texture2d"],wm02_nontexture2d_or_unresolved_memberships=sum(v for key,v in types.items() if key!="texture2d"),
               wm02_source_shader_unique=True,wm02_inventory_exact=True,wm02_additional_provider_acquired=False,
               wm02_actual_white_defect_verified=False,wm02_original_shader_program_parity_verified=False,wm02_gt_exact_identity_crosscheck_complete=False)
    if contrast_hook is not None:
        need(callable(contrast_hook))
        contrast_hook(src,project,w,b,t,k,selected,refs,weights,physical,states,trace,dict(out)|profile)
        need(tx.transfer.inventory(project)==snap and path.read_bytes()==raw)
    return dict(out)|profile

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,
             production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return inspect(*args,extra=extra)
        captured.update(prior.census.observe(src,chosen,out,audit));out["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and captured["wm02_selected_materials"]==16)
        out.update(captured,status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:out.update(extra,failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n");print("WM02_HIGHEST_REACH_PREFLIGHT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(history()["source_slots"],16718)
    def test_unique_rank(self):
        a,b,c=("a",1),("b",2),("c",3);g={a:[1],b:[2],c:[3]}
        self.assertEqual(choose(g,{1:50,2:8,3:4},{1:50,2:8,3:4},a),(b,[2]))
        with self.assertRaises(ValueError):choose(g,{2:5,3:5},{2:5,3:4},a)
    def test_exported_dummy_not_source_program(self):
        p=shader_profile('Shader "Original" { SubShader { Pass {} } } //DummyShaderTextExporter',"Original")
        self.assertTrue(p["shader_name_exact"] and p["exported_dummy_marker"]);self.assertEqual(p["exported_programmed_passes"],0)
        p=shader_profile('Shader "Other" { SubShader { Pass {} } }',"Original")
        self.assertFalse(p["shader_name_exact"])
    def test_missing_texture_blocks_closure(self):
        row=dict(slot_counts=dict(uv_exact=1,nonnull_pointer_uv_target_missing=1),numeric_container_status={"floats":"MATCH"},saved_keywords_exact=True)
        self.assertEqual(classify_material(row,{"slot":None},{1},{1:"no_registered_guid"},{1:("stream_not_in_export_input","x",1)}),(True,False,False))

if __name__=="__main__":raise SystemExit(main())

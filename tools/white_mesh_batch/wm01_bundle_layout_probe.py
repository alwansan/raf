"""Compare pinned UnityPy convenience reader and actual serialized-file tables
on one newly built, source-free Android bundle. No private source asset input.
"""
import argparse,hashlib,json,struct,re
from collections import Counter
from pathlib import Path
import UnityPy
from UnityPy.files.SerializedFile import SerializedFile
from UnityPy.files.BundleFile import BundleFile
from tools.white_mesh_batch.bundle_material_refs import bundle_texenvs,signed_pptr,exact_local,uv_bits

def census(env):
    files=[];bundles=[];seen=set()
    def walk(x):
        if id(x) in seen:return
        seen.add(id(x))
        if isinstance(x,SerializedFile):files.append(x);return
        if isinstance(x,BundleFile):bundles.append(x)
        for f in getattr(x,"files",{}).values():walk(f)
    walk(env)
    for f in env.cabs.values():walk(f)
    objects=[o for f in files for o in f.objects.values()]
    direct=Counter(str(int(o.type)) for o in objects)
    convenience=Counter(str(int(o.type)) for o in env.objects)
    out=dict(serialized_files=len(files),bundle_files=len(bundles),direct_class_ids=dict(direct),environment_class_ids=dict(convenience),direct_assetbundle_count=direct.get("142",0),environment_assetbundle_count=convenience.get("142",0))
    return objects,out

def verify(project,private,run,module_mode=None,material_probe=False,mesh_probe=False,multistream_probe=False,flag_probe=False):
    p=project/"ProbeResults";b=p/"Private/wm01-layout";r=json.loads((p/"build-safe.json").read_text())
    assert r["run_id"]==run==(private/"editor-output-private").read_text().strip() and (private/"editor-exit-code").read_text().strip()=="0"
    assert r["status"]=="OBSERVED_AUTHORED_ANDROID_BUNDLE" and r["android_vulkan"] and r["names"]==5+int(mesh_probe)+int(multistream_probe)+3*int(flag_probe) and r["manifest_bundles"]==1 and r.get("mesh_probe",False) is mesh_probe and r.get("multistream_probe",False) is multistream_probe and r.get("flag_probe",False) is flag_probe and (not multistream_probe or mesh_probe) and (not flag_probe or mesh_probe)
    if module_mode is not None:
        expected_modules={} if module_mode=="empty" else {"com.unity.modules.assetbundle":"1.0.0"}
        if module_mode=="runtime_modules":expected_modules.update({"com.unity.modules.jsonserialize":"1.0.0","com.unity.modules.androidjni":"1.0.0"})
        assert json.loads((private/"manifest-before.json").read_text())["dependencies"]==expected_modules
        assert json.loads((project/"Packages/manifest.json").read_text())["dependencies"]==expected_modules
    raw=b.read_bytes();assert len(raw)==r["bundle_bytes"] and hashlib.sha256(raw).hexdigest()==r["bundle_sha256"]
    env=UnityPy.load(raw);objects,out=census(env)
    out.update(status="OBSERVED_AUTHORED_BUNDLE_LAYOUT",source_assets_authored=True,original_payload_exported=False,game_runtime=False,unity_version=r["unity_version"],bundle_bytes=len(raw),unityfs_header=raw.startswith(b"UnityFS\0"))
    expected={"wm01_shader":48,"wm01_native0":28,"wm01_native1":28,"wm01_material0":21,"wm01_routes":200}
    if mesh_probe:expected["wm01_mesh_fixture"]=43
    if multistream_probe:expected["wm01_mesh_multi_fixture"]=43
    if flag_probe:expected.update({f"wm01_flag_fixture{i}":43 for i in range(3)})
    matches=[o for o in objects if int(o.type)==142]
    out["container_rows"]=0;out["address_matches"]=0;out["local_typed_addresses"]=0
    if len(matches)==1:
        owner=matches[0];t=owner.read_typetree();rows=t.get("m_Container",[])
        out["container_rows"]=len(rows)
        seen=set();resolved={}
        for row in rows:
            if isinstance(row,(list,tuple)) and len(row)==2:key,info=row
            elif isinstance(row,dict) and set(row)=={"first","second"}:key,info=row["first"],row["second"]
            elif isinstance(row,dict) and set(row)=={"m_First","m_Second"}:key,info=row["m_First"],row["m_Second"]
            else:continue
            key=key.casefold()
            if key in seen:continue
            seen.add(key)
            if key not in expected:continue
            out["address_matches"]+=1
            pp=info["asset"];x=owner.assets_file.objects.get(pp["m_PathID"]) if pp["m_FileID"]==0 else None
            if x is not None and int(x.type)==expected[key]:out["local_typed_addresses"]+=1;resolved[key]=x
    out["exact_address_table_verified"]=len(matches)==1 and out["container_rows"]==out["address_matches"]==out["local_typed_addresses"]==len(expected)
    if material_probe:
        assert out["exact_address_table_verified"]
        m=resolved["wm01_material0"];t=m.read_typetree()
        saved=bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
        assert set(saved)=={"_MainTex"}
        pp,uv=saved["_MainTex"]
        shader=signed_pptr(t["m_Shader"])
        assert exact_local(m,pp,resolved["wm01_native0"]) and exact_local(m,shader,resolved["wm01_shader"])
        assert uv_bits(uv)==uv_bits((2,0.5,-0.25,0))
        out.update(material_signed_parser_exact=True,material_texture_edges=1,material_shader_edges=1,
            negative_texture_path_ids=int(pp[1]<0),negative_shader_path_ids=int(shader[1]<0),
            negative_container_object_path_ids=sum(x.path_id<0 for x in resolved.values()),
            authored_uv_exact=True,material_probe=True)
    if mesh_probe:
        from tools.white_mesh_batch.d_android_mesh_bundle_contract import exact
        from UnityPy.helpers.ResourceReader import get_resource_data
        assert out["exact_address_table_verified"] and out["direct_class_ids"]==out["environment_class_ids"] and out["direct_class_ids"].get("43")==1+int(multistream_probe)+3*int(flag_probe)
        raw_vertices=struct.pack("<15f",-1,0,0,0,0,1,0,0,1,0,0,1,0,0.5,1)
        raw_indices=struct.pack("<3H",0,1,2)
        expected_geometry=dict(vertex_count=3,vertex_bytes=60,vertex_stride=20,vertex_sha256=hashlib.sha256(raw_vertices).hexdigest(),
            index_bytes=6,index_sha256=hashlib.sha256(raw_indices).hexdigest(),index_format=0,
            attributes=[dict(attribute=0,stream=0,offset=0,format=0,dimension=3),dict(attribute=4,stream=0,offset=12,format=0,dimension=2)],
            submeshes=[dict(index_start=0,index_count=3,topology=0,base_vertex=0,first_vertex=0,vertex_count=3)])
        obj=resolved["wm01_mesh_fixture"];tree=obj.read_typetree(check_read=False)
        out["mesh_probe"]=True
        out["mesh_streamed"]=bool(tree["m_StreamData"]["size"])
        g=exact(expected_geometry,tree,lambda name,off,size:get_resource_data(name,obj.assets_file,off,size))
        out.update(authored_mesh_geometry_exact=True,mesh_vertex_bytes=g["vertex_bytes"],mesh_index_bytes=g["index_bytes"],
            mesh_vertex_attributes=len(g["attributes"]),mesh_submeshes=len(g["submeshes"]),mesh_runtime_readback=False,mesh_draw_verified=False)
    if multistream_probe:
        from tools.white_mesh_batch.d_android_mesh_bundle_contract import observe_geometry,exact_serialized
        from tools.white_mesh_batch.d_android_mesh_contract import serialized_descriptor,layout_diagnosis,descriptor
        obj=resolved["wm01_mesh_multi_fixture"];tree=obj.read_typetree(check_read=False)
        read=lambda name,off,size:get_resource_data(name,obj.assets_file,off,size)
        g=observe_geometry(tree,read)
        s=serialized_descriptor(g,g,[("fixture",1)],[("fixture",1)],0)
        # Independent authored inputs; compare the combined serialized bytes.
        vertices=struct.pack("<12f",-1,0,0,1,0,0,1,1,0,-1,1,0)+struct.pack("<8f",0,0,1,0,1,1,0,1)
        indices=struct.pack("<6H",0,1,2,0,2,3)
        active=[(i,*c) for i,c in enumerate(s["channels"]) if c[3]]
        expected=[(0,0,0,0,3),(4,1,0,0,2)]
        raw_exact=s["vertex_count"]==4 and s["vertex_bytes"]==80 and s["vertex_sha256"]==hashlib.sha256(vertices).hexdigest()
        index_exact=s["index_format"]==0 and s["index_bytes"]==12 and s["index_sha256"]==hashlib.sha256(indices).hexdigest()
        channels_exact=active==expected;submesh_exact=s["submesh_ranges"]==[[0,6,0,0,0,4]]
        # Exact full channel table is independently checked against the
        # actual bundle reader; never infer original game stream offsets.
        assert exact_serialized(s,tree,read)==s
        runtime_eligible=True
        try:descriptor(g,g,[("fixture",1)],[("fixture",1)],0)
        except ValueError:runtime_eligible=False
        out.update(multistream_probe=True,multistream_vertex_bytes=s["vertex_bytes"],multistream_index_bytes=s["index_bytes"],
            multistream_vertices_exact=raw_exact,multistream_indices_exact=index_exact,multistream_active_channels_exact=channels_exact,
            multistream_submesh_exact=submesh_exact,multistream_single_stream_eligible=runtime_eligible,
            multistream_streamed=bool(tree["m_StreamData"]["size"]),multistream_layout=layout_diagnosis(s),
            multistream_authored_exact=raw_exact and index_exact and channels_exact and submesh_exact,
            dual_player_sources_compiled=(module_mode=="runtime_modules"),dual_player_executed=False)
        if not out["multistream_authored_exact"] or runtime_eligible:out["status"]="INCONCLUSIVE_AUTHORED_MULTISTREAM_LAYOUT"
    if flag_probe:
        from tools.white_mesh_batch.d_android_mesh_bundle_contract import observe_geometry,geometry_comparison
        from tools.white_mesh_batch.d_android_mesh_contract import serialized_descriptor
        baseline=resolved["wm01_mesh_fixture"]
        def read_descriptor(obj):
            tree=obj.read_typetree(check_read=False)
            raw=observe_geometry(tree,lambda name,off,size:get_resource_data(name,obj.assets_file,off,size))
            return serialized_descriptor(raw,raw,[("fixture",1)],[("fixture",1)],0),tree.get("m_IsReadable") is True
        source,readable=read_descriptor(baseline)
        assert readable and source["channels"][4]==[0,12,0,2]
        assert len(r["flag_rows"])==3
        out["flag_observations"]=[]
        for i,imp in enumerate(r["flag_rows"]):
            assert imp["ordinal"]==i and imp["input_dimension_high"] is (i!=1) and imp["input_readable"] is (i==0)
            assert all(type(imp[k]) is bool for k in ("editor_readable","editor_geometry_metadata_exact","staged_bytes_preserved"))
            assert type(imp["editor_uv_dimension"]) is int and 0<=imp["editor_uv_dimension"]<=255
            expected=__import__("copy").deepcopy(source)
            if i!=1:expected["channels"][4][3]=18
            actual,readable=read_descriptor(resolved[f"wm01_flag_fixture{i}"])
            compared=geometry_comparison(expected,actual)
            row=dict(imp,bundle_readable=readable,bundle_uv_dimension=actual["channels"][4][3],
                geometry_vs_input=compared,geometry_vs_baseline=geometry_comparison(source,actual),
                readability_exact=readable is (i==0))
            out["flag_observations"].append(row)
        out.update(flag_probe=True,flag_rows_observed=len(out["flag_observations"]),
            hypothesis_discriminator_only=True,original_flag_encoding_verified=False,original_readability_change_authorized=False)
    out["module_mode"]=module_mode
    out["manifest_preserved"]=module_mode is not None
    return out
def failure_observation(project,private,run,error):
    from tools.white_mesh_batch.wm01_runtime_preflight_diagnostics import classify,readlog
    logs=[readlog(private/"editor.log"),readlog(private/"editor-stdout.log")]
    c=classify(logs)
    compiler=set()
    pattern=r"(?P<file>Wm01BundleLayoutProbe\.cs|Wm01AndroidMeshBundleBuild\.cs|Wm01AndroidMeshRuntime\.cs|Wm01AndroidMeshReadback\.cs)\((?P<line>\d+),(?P<column>\d+)\):\s*error\s+(?P<code>CS\d{4})\b"
    for s in logs:
        for m in re.finditer(pattern,s):
            compiler.add((m["file"],int(m["line"]),int(m["column"]),m["code"]))
    guard=private/"editor-output-private";child=private/"editor-exit-code";report=project/"ProbeResults/build-safe.json"
    code=child.read_text().strip() if child.is_file() else ""
    out=dict(status="INCONCLUSIVE",failure_type=type(error).__name__,source_assets_authored=True,game_runtime=False,
        wrapper_guard_exact=guard.is_file() and guard.read_text().strip()==run,
        child_exit=int(code) if code.isdecimal() and int(code)<=255 else None,
        build_receipt_present=report.is_file(),bundle_present=(project/"ProbeResults/Private/wm01-layout").is_file(),
        compiler_error_codes=c["compiler_error_codes"],categories=c["categories"],
        compiler_errors=[dict(file=f,line=l,column=n,code=k) for f,l,n,k in sorted(compiler)])
    if report.is_file():
        try:
            r=json.loads(report.read_text())
            phase=r.get("phase")
            out["editor_phase"]=phase if phase in {"entry","author","flag_import","flag_stage","flag_import_refresh","flag_import_observe","build","complete"} else "unknown"
            out["editor_run_exact"]=r.get("run_id")==run
            out["editor_flag_rows_observed"]=min(3,len(r.get("flag_rows",[])))
            category=r.get("failure_category")
            out["editor_failure_category"]=category if category in {"InvalidOperationException","IOException","ArgumentException","FileNotFoundException","NullReferenceException","UnityException"} else "other_or_empty"
        except (ValueError,TypeError,OSError):out["editor_receipt_parse_failed"]=True
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("project",type=Path);p.add_argument("private",type=Path);p.add_argument("run");p.add_argument("--module-mode",choices=("empty","assetbundle","runtime_modules"));p.add_argument("--material-probe",action="store_true");p.add_argument("--mesh-probe",action="store_true");p.add_argument("--multistream-probe",action="store_true");p.add_argument("--flag-probe",action="store_true");a=p.parse_args()
    try:out=verify(a.project,a.private,a.run,a.module_mode,a.material_probe,a.mesh_probe,a.multistream_probe,a.flag_probe)
    except Exception as e:out=failure_observation(a.project,a.private,a.run,e)
    (a.private/"layout-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_AUTHORED_ANDROID_BUNDLE_LAYOUT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="OBSERVED_AUTHORED_BUNDLE_LAYOUT" else 2
if __name__=="__main__":raise SystemExit(main())

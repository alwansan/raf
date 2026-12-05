"""Replace the exact dummy shader ONLY in the private diagnostic export.

Reuse the original-source recovery and previously qualified CPU pin path for
this one traced Shader48. All 33 authentic pairs and eight *projected*
vertex-only candidates stay distinguished. Synthetic selectors do not
represent original Unity keyword selection; never promote this file.
"""
import hashlib,json,tempfile,unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate

def need(ok,code):gate.need(ok,code)

def check_candidate(q,counts,projected,route_counts):
    need(q.get("source_pass_count")==q.get("actual_shaderlab_pass_count")==q.get("actual_shaderlab_programmed_pass_count")==4 and q.get("actual_shaderlab_source_pass_topology_exact") is True and q.get("actual_shaderlab_all_passes_programmed") is True,"shader_candidate_pass_scope")
    need(q.get("exported_shader_name_matches_source") is True and q.get("actual_shaderlab_dummy_marker") is False and q.get("actual_shaderlab_no_subprogram_marker") is False,"shader_candidate_identity")
    need(q.get("source_authored_property_count")==35 and q.get("authored_property_names_types_exact") is True and q.get("authored_property_defaults_exact") is True,"shader_candidate_property_scope")
    need(counts.get("source_pair_routes")==33 and counts.get("projected_routes")==projected==8 and len(route_counts)==4 and sum(route_counts)==41,"shader_candidate_route_scope")

def regenerate(codes,root):
    from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
    need(len(codes)==58,"shader_candidate_program_scope")
    root.mkdir(mode=0o700)
    dirs={ident:root/("program-%03d"%i) for i,ident in enumerate(sorted(codes))}
    def one(ident):
        folder=dirs[ident];folder.mkdir(mode=0o700)
        result=abi.translate(codes[ident],ident[0],folder)
        return abi.tr.state_of(result,ident,codes[ident])
    with ThreadPoolExecutor(max_workers=2) as workers:
        states=Counter(workers.map(one,sorted(codes)))
    need(states=={abi.tr.STATES[0]:58},"shader_candidate_translation")
    return dirs

def install_private(root,plan,w1,project,private,baseline,verify_links):
    import UnityPy
    from tools.gt_top_resource_closure import probe
    from tools.gt_shader_fanout import audit as native
    from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
    from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
    from tools.gt_full_b46_native_arrays import direct_array_projected_unity_stage as projected
    from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as closure
    need(baseline.get("shader_export_classification")=="DUMMY_SHADERLAB_EXPORT" and baseline.get("exact_shader_importer_identity") is True and baseline.get("original_program_inventory_observed") is True,"shader_candidate_baseline")
    keys={tuple(row["shader"]) for row in plan["rows"]}
    need(len(keys)==1,"shader_candidate_source_scope");owner,pid=next(iter(keys))
    trace,bad,_=gate.trace_index(w1,{48},{(48,owner,pid)})
    need(not bad and set(trace)=={(48,owner,pid)},"shader_candidate_source_scope")
    guid,fid=trace[(48,owner,pid)]
    need(fid==4800000,"shader_candidate_importer")
    path,meta=probe.file_index(project,{guid})[guid]
    meta_path=path.with_name(path.name+".meta")
    need(path.suffix.lower()==".shader" and not path.is_symlink() and not meta_path.is_symlink(),"shader_candidate_importer")
    before=native.snapshot(path,32*1024*1024)
    before_meta=native.snapshot(meta_path,4*1024*1024)
    need("//DummyShaderTextExporter" in before.decode("utf-8-sig"),"shader_candidate_baseline")
    env=UnityPy.load(str(root/"Raft_Data"/owner))
    obj=env.file.objects.get(pid)
    need(obj is not None and obj.type.name=="Shader","shader_candidate_source_scope")
    tree=obj.read_typetree(check_read=False);parsed=tree["m_ParsedForm"]
    subs,passes,rows,codes,pairs=direct.program_inventory(tree)
    need((subs,passes,len(rows),len(codes),len(pairs))==(1,4,74,58,33),"shader_candidate_program_scope")
    tables=[abi.records(parts) for platform,parts in abi.decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"shader_candidate_source_table")
    # Prepare and CPU-compile all exact branches and separately label projected
    # candidates using the same original-source compiler path as the prior test.
    with tempfile.TemporaryDirectory(prefix="gt-same-export-shader-candidate-",dir=private) as tmp:
        dirs=regenerate(codes,Path(tmp)/"programs")
        wrapper,route_counts,manifest,counts,orphans,_,expected,projected_starts=projected.prepare((parsed,tables[0],rows,pairs,0,passes,subs),dirs,codes)
        need(len(manifest["paired"])==33 and len(manifest["unpaired"])==8 and sum(map(len,expected))==41 and sum(projected_starts)==33,"shader_candidate_route_scope")
        q=closure.inspect_text(parsed,wrapper)
        check_candidate(q,counts,orphans,route_counts)
        candidate=wrapper.encode("utf-8")
        need(0<len(candidate)<=32*1024*1024 and candidate!=before,"shader_candidate_extent")
        # Replace only the actual traced shader text in the disposable project.
        # No .meta mutation, importer GUID rewrite, material edit or publishing.
        need(native.snapshot(path,32*1024*1024)==before and native.snapshot(meta_path,4*1024*1024)==before_meta,"shader_candidate_prewrite_drift")
        try:
            path.write_bytes(candidate)
            need(native.snapshot(path,32*1024*1024)==candidate and native.snapshot(meta_path,4*1024*1024)==before_meta,"shader_candidate_readback")
            post=closure.inspect_text(parsed,native.snapshot(path,32*1024*1024).decode("utf-8"))
            check_candidate(post,counts,orphans,route_counts)
            need(verify_links(),"shader_candidate_graph_drift")
            folder=private/"unity-shader-admission"
            folder.mkdir(mode=0o700)
            (folder/"00.shader").write_bytes(candidate)
            (folder/"00.shader.meta").write_bytes(before_meta)
            item=dict(asset="Assets/GTPrivateArray/00.shader",sha256=hashlib.sha256(candidate).hexdigest(),
                metaSha256=hashlib.sha256(before_meta).hexdigest(),guid=guid,fileId=fid,
                routes=route_counts,consumers=630,expected_interfaces=expected,projected_starts=projected_starts)
            (folder/"compile-plan.json").write_text(json.dumps(dict(schema=1,shaders=[item])),encoding="utf-8")
        except Exception:
            path.write_bytes(before);raise
    return dict(private_diagnostic_shader_candidate_installed=True,private_shader_meta_unchanged=True,
        private_diagnostic_shader_candidate_structure=post,private_shader_candidate_exact_source_pairs=33,
        private_shader_candidate_projected_vertex_only_routes=8,private_shader_candidate_cpu_compiled_routes=41,
        private_shader_candidate_original_programs_regenerated=58,private_shader_candidate_selector_scope="synthetic_diagnostic_only",
        private_shader_candidate_cpu_interface_counts=dict(counts),private_shader_candidate_graph_and_material_exact=True,private_unity_admission_packet_prepared=True,
        original_shader_asset_restored=False,original_engine_route_verified=False,original_missing_fragment_program_recovered=False,
        unity_shader_import_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self):
        q=dict(source_pass_count=4,actual_shaderlab_pass_count=4,actual_shaderlab_programmed_pass_count=4,
            actual_shaderlab_source_pass_topology_exact=True,actual_shaderlab_all_passes_programmed=True,
            exported_shader_name_matches_source=True,actual_shaderlab_dummy_marker=False,actual_shaderlab_no_subprogram_marker=False,
            source_authored_property_count=35,authored_property_names_types_exact=True,authored_property_defaults_exact=True)
        return q,dict(source_pair_routes=33,projected_routes=8),8,[9,12,12,8]
    def test_exact_shape(self):
        check_candidate(*self.fixture())
    def test_dummy_or_wrong_property_rejected(self):
        for field,value in (("actual_shaderlab_dummy_marker",True),("authored_property_defaults_exact",False),("actual_shaderlab_pass_count",1)):
            q,c,p,r=self.fixture();q[field]=value
            with self.assertRaises(ValueError):check_candidate(q,c,p,r)
    def test_projected_not_exact(self):
        q,c,p,r=self.fixture();c["source_pair_routes"]=41;c["projected_routes"]=0
        with self.assertRaises(ValueError):check_candidate(q,c,0,r)

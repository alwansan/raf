"""Compare exact traced native Mesh43 geometry to authenticated original buffers.
Only count-only classifications; no payloads, names, GUIDs or digests exported.
"""
import unittest
from collections import Counter,defaultdict
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate

FIELDS=("vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges","compressed_attributes","bind_pose_matrices","bone_name_hashes","variable_bone_weights")

def need(ok,code):gate.need(ok,code)

def compare_record(before,after,compare):
    need(set(before)==set(after)==set(FIELDS),"mesh_field_scope")
    diff,zeros=compare(before,after)
    need(len(set(diff))==len(diff) and set(diff)<=set(FIELDS) and type(zeros) is int and zeros>=0,"mesh_compare_contract")
    return diff,zeros

def source_rows(root,keys,known,providers):
    import UnityPy
    from scripts import gt_verify_original_mesh_export as mesh
    from tools.gt_full_b46_native_arrays.flagged_remaining_draw_stage import verified_remaining_ranges
    by_owner=defaultdict(set);trees={};ranges=defaultdict(list)
    for owner,pid in keys:by_owner[owner].add(pid)
    for owner,pids in sorted(by_owner.items()):
        env=UnityPy.load(str(root/"Raft_Data"/owner))
        for pid in sorted(pids):
            o=env.file.objects.get(pid)
            need(o is not None and o.type.name=="Mesh","mesh_source_class")
            key=(owner,pid);tree=o.read_typetree(check_read=False)
            trees[key]=tree
            name,off,size=mesh.source_stream_descriptor(tree["m_StreamData"])
            if size:
                rel="Raft_Data/"+name
                need(rel in providers and rel in known,"mesh_stream_provider")
                ranges[rel].append((key,off,size))
        del env
    captures={}
    for rel,rs in ranges.items():
        rec=known[rel]
        captures.update(verified_remaining_ranges(root/rel,(rec[1],rec[2]),rs))
    need(set(trees)==keys and len(captures)==sum(map(len,ranges.values())),"mesh_source_population")
    return trees,captures

def audit(root,plan,rt,project,known):
    from scripts import gt_verify_original_mesh_export as mesh
    from scripts.compare_exported_mesh_geometry import load_mesh_yaml
    from tools.gt_top_resource_closure import probe
    from tools.gt_shader_fanout import audit as native
    keys={tuple(row["mesh"]) for row in plan["rows"]}
    need(len(keys)==130,"mesh_closure_scope")
    traced,bad,_=gate.trace_index(rt,{43},{(43,*k) for k in keys})
    need(not bad and len(traced)==130 and len(set(traced.values()))==130,"mesh_trace_scope")
    paths=probe.file_index(project,{v[0] for v in traced.values()})
    trees,captures=source_rows(root,keys,known,set(plan["providers"]))
    counts=Counter();fields=Counter()
    counts["source_streamed_meshes"]=len(captures)
    counts["source_inline_meshes"]=len(keys)-len(captures)
    for key,tree in sorted(trees.items()):
        try:
            payload=mesh.source_byte_array(tree["m_VertexData"]["m_DataSize"])
            if key in captures:
                streamed=bytes(captures.pop(key))
                need(not payload or payload==streamed,"mesh_source_conflicting_payload")
                payload=streamed
            indices=mesh.source_byte_array(tree["m_IndexBuffer"])
            before=mesh.geometry(tree,payload,indices)
            counts["source_geometry_rows"]+=1
            counts["source_vertex_bytes"]+=len(payload);counts["source_index_bytes"]+=len(indices)
        except (KeyError,TypeError,ValueError,OverflowError):
            counts["source_geometry_unproved"]+=1;continue
        guid,fid=traced[(43,*key)]
        try:
            path=paths[guid][0]
            text=native.snapshot(path,native.MAX_FILE).decode("utf-8-sig")
            # Existing standalone Mesh parser deliberately rejects ambiguous
            # multiple anchors; do not replace with a guessed document.
            exported=load_mesh_yaml(mesh.full_mesh_document_body(text,fid),document_body=True)
            vertex=mesh.hex_payload(exported["m_VertexData"]["_typelessdata"])
            mesh.require_inline_export_storage(exported,vertex)
            index=mesh.hex_payload(exported["m_IndexBuffer"])
            after=mesh.geometry(exported,vertex,index,exported=True)
            counts["export_geometry_rows"]+=1
            counts["export_vertex_bytes"]+=len(vertex);counts["export_index_bytes"]+=len(index)
            diff,zeros=compare_record(before,after,mesh.compare_geometry)
            counts["bind_pose_signed_zero_only_components"]+=zeros
            fields.update(diff)
            counts["mesh_geometry_exact" if not diff else "mesh_geometry_drift"]+=1
        except (KeyError,TypeError,ValueError,OverflowError,OSError):
            counts["export_geometry_unproved"]+=1
    need(counts["source_geometry_unproved"]+counts["export_geometry_unproved"]+counts["mesh_geometry_exact"]+counts["mesh_geometry_drift"]==130,"mesh_result_partition")
    return dict(actual_mesh_closure_observed=True,mesh_closure_counts=dict(counts),mesh_geometry_field_drift_counts=dict(fields),all_actual_export_mesh_geometry_exact=counts["mesh_geometry_exact"]==130,original_mesh_bytes_verified=counts["mesh_geometry_exact"]==130)

class Controls(unittest.TestCase):
    def test_exact_and_channel_drift(self):
        from scripts.gt_verify_original_mesh_export import compare_geometry
        a={k:0 for k in FIELDS};b=dict(a)
        self.assertEqual(compare_record(a,b,compare_geometry),([],0))
        b["vertex_channels"]=1
        self.assertEqual(compare_record(a,b,compare_geometry),(["vertex_channels"],0))
    def test_missing_field(self):
        a={k:0 for k in FIELDS};b=dict(a);del b["index_buffer"]
        with self.assertRaises(ValueError):compare_record(a,b,lambda x,y:([],0))
    def test_unrecognized_field_not_emitted(self):
        a={k:0 for k in FIELDS}
        with self.assertRaises(ValueError):compare_record(a,a,lambda x,y:(["private"],0))

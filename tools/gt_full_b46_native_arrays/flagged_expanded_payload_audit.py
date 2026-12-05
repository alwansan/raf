"""Expanded cohort payload audit, read-only, count-only.
Run only against the authenticated expanded input and fresh same-instance traces.
Source metadata/geometry, exported saved values and native pointers are separate
from texture payload parity, compiled shader route and actual Unity import.
"""
import hashlib,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import gt_verify_original_mesh_export as mesh
from scripts.compare_exported_mesh_geometry import load_mesh_yaml
from scripts.gt_material_route_values import compare
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts.w1_probe_original_shader_links import resolve_pointer
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_mesh_closure as mc
from tools.gt_full_b46_native_arrays import flagged_export_material_closure as matc
from tools.gt_full_b46_native_arrays.flagged_export_empty_keyword_repair import keyword_state
from tools.gt_full_b46_native_arrays.flagged_expanded_scene_link_audit import target_maps

MAX_RANGES=636
MAX_RAW=32*1024**2
MAX_PROVIDER=4*1024**3
CHUNK=2*1024**2
def need(ok,code):gate.need(ok,code)

def capture_ranges(path,pin,ranges):
    # All selected mesh ranges from a provider are captured in the same full
    # authenticated read, including overlap, without relying on an earlier hash.
    need(type(pin) is tuple and len(pin)==2 and type(pin[0]) is int and 0<pin[0]<=MAX_PROVIDER and zip2.PIN.fullmatch(pin[1]),"expanded_mesh_provider_pin")
    need(0<len(ranges)<=MAX_RANGES and len({k for k,_,_ in ranges})==len(ranges),"expanded_mesh_range_count")
    need(all(type(o) is int and type(n) is int and 0<=o and 0<n and o+n<=pin[0] for _,o,n in ranges),"expanded_mesh_range_extent")
    need(sum(n for _,_,n in ranges)<=MAX_RAW,"expanded_mesh_range_budget")
    zip2.safe(path);need(path.is_file(),"expanded_mesh_provider_kind")
    ordered=sorted(ranges,key=lambda r:r[1]);active=[];i=0;pos=0
    h=hashlib.sha256();chunks={k:bytearray() for k,_,_ in ranges}
    with path.open("rb") as f:
        need(path.stat().st_size==pin[0],"expanded_mesh_provider_size")
        while pos<pin[0]:
            block=f.read(min(CHUNK,pin[0]-pos));need(bool(block),"expanded_mesh_provider_truncated")
            end=pos+len(block);h.update(block)
            while i<len(ordered) and ordered[i][1]<end:
                active.append(ordered[i]);i+=1
            for key,off,n in active:
                lo,hi=max(off,pos),min(off+n,end)
                if lo<hi:chunks[key].extend(block[lo-pos:hi-pos])
            active=[r for r in active if r[1]+r[2]>end];pos=end
        need(not f.read(1) and h.hexdigest()==pin[1],"expanded_mesh_provider_sha")
    need(all(len(chunks[k])==n for k,_,n in ranges),"expanded_mesh_range_capture")
    return chunks

def source_trees(root,known,keys):
    import UnityPy
    owners=defaultdict(list)
    for cls,owner,pid in keys:owners[owner].append((cls,pid))
    for owner,rows in sorted(owners.items()):
        rel="Raft_Data/"+owner;path=root/rel
        need(rel in known and zip2.fingerprint(path)==(known[rel][1],known[rel][2]),"expanded_payload_owner_hash")
        env=UnityPy.load(str(path));f=env.file;ext=[v.path for v in f.externals]
        for cls,pid in sorted(rows):
            o=f.objects.get(pid);key=(cls,owner,pid)
            if o is None or int(o.type)!=cls:yield key,None,ext;continue
            try:tree=o.read_typetree(check_read=False)
            except (KeyError,TypeError,ValueError,AttributeError,OverflowError):tree=None
            yield key,tree,ext
        del f,env

def trace_kind(key,maps,bad,aliases):
    if key in aliases:return "trace_alias"
    if key in bad:return "trace_unproved"
    if key not in maps:return "trace_missing"
    return "trace_exact"

def mesh_audit(root,known,plan,maps,bad,aliases,project):
    keys={tuple(k) for k in plan["targets"] if k[0]==43}
    need(len(keys)==636,"expanded_mesh_scope")
    trees={};ranges=defaultdict(list);streams={};counts=Counter();drift=Counter()
    for key,tree,_ in source_trees(root,known,keys):
        try:
            need(tree is not None,"expanded_mesh_tree")
            name,off,n=mesh.source_stream_descriptor(tree["m_StreamData"])
            if n:
                rel="Raft_Data/"+name
                need(rel in plan["providers"] and rel in known,"expanded_mesh_provider")
                ranges[rel].append((key,off,n));streams[key]=n
            trees[key]=tree
        except (KeyError,TypeError,ValueError,OverflowError):counts["source_geometry_unproved"]+=1
    need(sum(streams.values())<=MAX_RAW,"expanded_mesh_range_budget")
    captures={}
    for rel,rows in sorted(ranges.items()):
        r=known[rel];captures.update(capture_ranges(root/rel,(r[1],r[2]),rows))
    paths=probe.file_index(project,{maps[k][0] for k in keys if trace_kind(k,maps,bad,aliases)=="trace_exact"})
    for key,tree in trees.items():
        try:
            vb=mesh.source_byte_array(tree["m_VertexData"]["m_DataSize"])
            if key in streams:
                data=bytes(captures.pop(key));need(not vb or vb==data,"expanded_mesh_stream_conflict");vb=data
            ib=mesh.source_byte_array(tree["m_IndexBuffer"]);before=mesh.geometry(tree,vb,ib)
            counts["source_geometry_rows"]+=1;counts["source_vertex_bytes"]+=len(vb);counts["source_index_bytes"]+=len(ib)
        except (KeyError,TypeError,ValueError,OverflowError):counts["source_geometry_unproved"]+=1;continue
        status=trace_kind(key,maps,bad,aliases)
        if status!="trace_exact":counts[status]+=1;continue
        g,fid=maps[key]
        try:
            text=native.snapshot(paths[g][0],native.MAX_FILE).decode("utf-8-sig")
            exp=load_mesh_yaml(mesh.full_mesh_document_body(text,fid),document_body=True)
            ev=mesh.hex_payload(exp["m_VertexData"]["_typelessdata"]);mesh.require_inline_export_storage(exp,ev)
            ei=mesh.hex_payload(exp["m_IndexBuffer"]);after=mesh.geometry(exp,ev,ei,exported=True)
            diff,z=mc.compare_record(before,after,mesh.compare_geometry)
            counts["export_geometry_rows"]+=1;counts["export_vertex_bytes"]+=len(ev);counts["export_index_bytes"]+=len(ei)
            counts["signed_zero_bind_pose_components"]+=z;drift.update(diff)
            counts["geometry_drift" if diff else "geometry_exact"]+=1
        except (KeyError,TypeError,ValueError,OverflowError,OSError):counts["export_geometry_unproved"]+=1
    partition=("source_geometry_unproved","trace_alias","trace_unproved","trace_missing","export_geometry_unproved","geometry_drift","geometry_exact")
    need(sum(counts[k] for k in partition)==636,"expanded_mesh_partition")
    return dict(counts=dict(counts),field_drift_counts=dict(drift),all_geometry_exact=counts["geometry_exact"]==636)

def shader_pointer_state(source,actual,key,guid,ext,maps,bad,aliases):
    try:
        ptr=source["m_Shader"];target=resolve_pointer(key[1],ext,ptr)
        if target is None:
            return "source_null_shader_unadmitted"
        sk=(48,*target);state=trace_kind(sk,maps,bad,aliases)
        if state!="trace_exact":return "shader_"+state
        p=actual["m_Shader"]
        # This audit uses strict_mapping (int scalar), unlike UniqueLoader.
        if type(p) is not dict or not set(p) in ({"fileID"},{"fileID","guid","type"}):return "shader_pointer_unproved"
        normalized={k:str(v) if k in ("fileID","type") and type(v) is int else v for k,v in p.items()}
        return "shader_pointer_exact" if gate.doc_pointer(normalized,guid)==maps[sk] else "shader_pointer_drift"
    except (KeyError,TypeError,ValueError):return "shader_pointer_unproved"

def material_audit(root,known,plan,maps,bad,aliases,project):
    keys={tuple(k) for k in plan["targets"] if k[0]==21}
    need(len(keys)==203,"expanded_material_scope")
    deps={tuple(row[1:]) for row in plan["direct_dependencies"]}
    textures={k[1:]:maps[k] for k in deps if k[0] in (28,84,89,117,187) and trace_kind(k,maps,bad,aliases)=="trace_exact"}
    need(len(textures)<=507,"expanded_texture_scope")
    paths=probe.file_index(project,{maps[k][0] for k in keys if trace_kind(k,maps,bad,aliases)=="trace_exact"})
    counts=Counter();shader=Counter();linked=set()
    for key,tree,ext in source_trees(root,known,keys):
        if tree is None:counts["source_tree_unproved"]+=1;continue
        state=trace_kind(key,maps,bad,aliases)
        if state!="trace_exact":counts[state]+=1;continue
        g,fid=maps[key]
        try:
            exp=strict_mapping(probe.document(paths[g][0],fid,21))
            need(set(exp)=={"Material"} and type(exp["Material"]) is dict,"expanded_material_document")
            actual=exp["Material"]
            c,l=matc.compare_material(tree,actual,key[1:],g,lambda owner,p:resolve_pointer(owner,ext,p),textures,normalize_texenvs,probe.uv_equal,compare,keyword_state)
            counts.update(c);linked.update(l);counts["typed_material_documents"]+=1
            shader[shader_pointer_state(tree,actual,key,g,ext,maps,bad,aliases)]+=1
        except (KeyError,TypeError,ValueError,OverflowError,OSError):counts["native_document_unproved"]+=1
    need(sum(counts[k] for k in ("source_tree_unproved","trace_alias","trace_unproved","trace_missing","typed_material_documents","native_document_unproved"))==203,"expanded_material_partition")
    return dict(counts=dict(counts),shader_pointer_states=dict(shader),unique_texture_targets_linked_exact=len(linked),all_saved_values_and_texture_links_exact=counts["materials_all_texenv_exact"]==counts["materials_all_numeric_exact"]==counts["materials_saved_keyword_partition_exact"]==203,all_shader_pointers_exact=shader["shader_pointer_exact"]==203)

def audit(root,known,plan,project,rt,mt,tt):
    instance=rt.get("export_instance")
    need(type(instance) is str and gate.GUID.fullmatch(instance) and instance!=gate.ZERO and instance==mt.get("export_instance")==tt.get("export_instance"),"expanded_payload_instance")
    keys={tuple(k) for k in plan["targets"]}|{tuple(row[1:]) for row in plan["direct_dependencies"]}
    maps,bad,aliases=target_maps(((rt,{43}),(mt,{21,48}),(tt,{28,84,89,117,187})),keys)
    needed=set(plan["owners"])|set(plan["providers"])
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in needed),"expanded_payload_source_hash")
    g=mesh_audit(root,known,plan,maps,bad,aliases,project);m=material_audit(root,known,plan,maps,bad,aliases,project)
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in needed),"expanded_payload_source_hash")
    return dict(mesh=g,material=m,source_unchanged=True,texture_payload_parity_verified=False,original_engine_route_verified=False,actual_unity_import_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_range_overlap_and_boundary(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"provider";raw=bytes(range(256))*10000;p.write_bytes(raw)
            pin=(len(raw),hashlib.sha256(raw).hexdigest())
            r=[("a",CHUNK-3,8),("b",CHUNK-1,4),("c",0,1)]
            self.assertEqual({k:bytes(v) for k,v in capture_ranges(p,pin,r).items()},{k:raw[o:o+n] for k,o,n in r})
    def test_reject_drift_or_invalid_range(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"provider";p.write_bytes(b"abcd");pin=(4,hashlib.sha256(b"abcd").hexdigest())
            for rows in ([("a",3,2)],[("a",0,1),("a",1,1)],[("a",0,0)]):
                with self.assertRaises(ValueError):capture_ranges(p,pin,rows)
            p.write_bytes(b"abce")
            with self.assertRaises(ValueError):capture_ranges(p,pin,[("a",0,1)])
    def test_trace_classification(self):
        k=(43,"a",1);v=("a"*32,43)
        self.assertEqual(trace_kind(k,{k:v},set(),set()),"trace_exact")
        self.assertEqual(trace_kind(k,{},set(),set()),"trace_missing")
        self.assertEqual(trace_kind(k,{k:v},set(),{k}),"trace_alias")
        self.assertEqual(trace_kind(k,{}, {k},set()),"trace_unproved")
    def test_shader_source_pointer_independent(self):
        k=(21,"a",1);s=(48,"b",2);g="a"*32;sg="b"*32
        src={"m_Shader":{"m_FileID":1,"m_PathID":2}}
        exp={"m_Shader":{"fileID":48,"guid":sg,"type":3}}
        self.assertEqual(shader_pointer_state(src,exp,k,g,["b"],{s:(sg,48)},set(),set()),"shader_pointer_exact")
        self.assertEqual(shader_pointer_state(src,exp,k,g,["b"],{},set(),set()),"shader_trace_missing")
        self.assertEqual(shader_pointer_state(src,exp,k,g,["b"],{s:(sg,49)},set(),set()),"shader_pointer_drift")

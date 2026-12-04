"""Independent source-only WM01 cohort and Mesh43 index/stream observation.
Never assert source/export identity from population agreement. Original paths,
IDs, shader bytes, mesh bytes and stream offsets stay runner-private.
"""
import argparse,contextlib,gc,json,struct,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace

TOPOLOGY=(4,33,8,58)
MAX_GROUPS=64
MAX_TOPOLOGY_MATCHES=8
MAX_PAYLOAD=64*1024**2
PASS="OBSERVED_WM01_INDEPENDENT_SOURCE_COHORT"
def need(ok,code):
    if not ok:raise ValueError(code)

def index_observation(n,fmt,raw,ranges):
    need(type(n) is int and n>0 and type(fmt) is int and fmt in (0,1) and type(raw) is bytes and 0<len(raw)<=MAX_PAYLOAD,"source_index_schema")
    width=(2,4)[fmt];need(len(raw)%width==0 and type(ranges) in (tuple,list) and 0<len(ranges)<=64,"source_index_extent")
    checked=degenerate=invalid=0;intervals=[]
    for row in ranges:
        need(type(row) in (list,tuple) and len(row)==6 and all(type(x) is int for x in row),"source_index_schema")
        first,count,topology,base,first_vertex,vertices=row
        need(topology==0 and count>0 and count%3==0 and first>=0 and first%width==0 and first+width*count<=len(raw) and base>=0 and first_vertex>=0 and vertices>0 and first_vertex+vertices<=n,"source_index_extent")
        intervals.append((first,first+width*count))
        # Read the original index byte sequence; PC little-endian hypothesis.
        # Do not repack, remap, remove degenerate triangles, or infer visibility.
        f=struct.Struct("<HHH" if width==2 else "<III")
        for a,b,c in f.iter_unpack(memoryview(raw)[first:first+width*count]):
            checked+=1;degenerate+=len({a,b,c})!=3
            invalid+=sum(base+x>=n for x in (a,b,c))
    intervals.sort();need(all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:])),"source_index_overlap")
    return dict(submeshes=len(ranges),triangles=checked,repeated_index_triangles=degenerate,out_of_vertex_range_indices=invalid)

def mesh_observation(tree,records):
    from scripts import gt_verify_original_mesh_export as geo
    v=tree["m_VertexData"];n=v["m_VertexCount"];index=geo.source_byte_array(tree["m_IndexBuffer"])
    raw=geo.source_byte_array(v["m_DataSize"]);name,off,size=geo.source_stream_descriptor(tree["m_StreamData"])
    need(type(n) is int and n>0 and (len(raw)>0 or size>0),"source_mesh_extent")
    if size:
        rec=records.get("Raft_Data/"+name)
        need(rec is not None and 0<size<=MAX_PAYLOAD and off+size<=rec[1],"source_stream_extent")
    extent=size or len(raw)
    need(extent<=MAX_PAYLOAD,"source_mesh_extent")
    ranges=[tuple(x[k] for k in ("firstByte","indexCount","topology","baseVertex","firstVertex","vertexCount")) for x in tree["m_SubMeshes"]]
    a=index_observation(n,tree["m_IndexFormat"],index,ranges)
    channels=v["m_Channels"]
    need(type(channels) is list and 0<len(channels)<=32 and all(type(x.get(k)) is int and 0<=x[k]<=255 for x in channels for k in ("stream","offset","format","dimension")),"source_channel_schema")
    active=[x for x in channels if x["dimension"]!=0]
    return dict(**a,vertex_count=n,vertex_extent=extent,stream_reference=bool(size),stream_bytes_read=False,
        stream_manifest_extent_valid=True,inline_bytes_read=bool(raw),active_channels=len(active),active_streams=len({x["stream"] for x in active}),
        high_nibble_dimensions=sum(x["dimension"]>=16 for x in active),vertex_extent_divisible=extent%n==0)

def run(a,out):
    import UnityPy
    from scripts.gt_zip2_payloads import fingerprint
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.w1_recover_graphics_programs import decoded_platforms,records as program_records
    from scripts.t3_original_top_shader_dxbc_feasibility import summarize
    from tools.white_mesh_batch import all_owner_census as owners
    from tools.white_mesh_batch import active_scene_five_materials as cohort
    with tempfile.TemporaryDirectory(prefix="wm01-direct-source-",dir=a.out.parent) as temp:
        root=Path(temp);empty=root/"empty";empty.mkdir()
        cfg=SimpleNamespace(original=empty,manifest=a.manifest)
        out["phase"]="authenticate_serialized_owners"
        paths,records=owners.acquire(cfg,None,root,out)
        groups=defaultdict(set);stats=Counter()
        out["phase"]="source_material_shader_groups"
        for name,path in sorted(paths.items()):
            env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
            for pid,obj in f.objects.items():
                if obj.type.name!="Material":continue
                stats["materials"]+=1
                try:k=resolve_pointer(name,ext,obj.read_typetree(check_read=False)["m_Shader"])
                except Exception:stats["pointer_unproved"]+=1;continue
                if k is None:stats["null_shader"]+=1
                elif k[0] not in paths:stats["owner_unproved"]+=1
                else:groups[k].add((name,pid))
            del f,env;gc.collect()
        out["source_material_census"]=dict(stats)
        candidates=[(k,v) for k,v in groups.items() if len(v)==5]
        out["five_material_shader_groups"]=len(candidates)
        need(0<len(candidates)<=MAX_GROUPS,"source_candidate_budget")
        matches=[];unproved=0
        out["phase"]="source_shader_topology"
        for k,materials in sorted(candidates):
            env=UnityPy.load(str(paths[k[0]]));f=env.file
            try:
                obj=f.objects.get(k[1]);need(obj is not None and obj.type.name=="Shader","source_shader_type")
                tree=obj.read_typetree();p=tree["m_ParsedForm"]
                if len(p["m_PropInfo"]["m_Props"])!=16 or len(p["m_SubShaders"])!=1 or len(p["m_SubShaders"][0]["m_Passes"])!=4:continue
                tables=[program_records(data) for platform,data in decoded_platforms(tree) if platform==4]
                need(len(tables)==1,"source_shader_program_table")
                s=summarize(p,tables[0])
                t=(s["original_source_Shader48_pass_count"],s["matched_vertex_fragment_permutation_pairs"],s["unmatched_vertex_permutations"],s["distinct_original_linked_D3D11_programs"])
                if t==TOPOLOGY and s["unmatched_fragment_permutations"]==s["non_normal_passes_not_stage_linked"]==0:matches.append((k,materials))
            except Exception:unproved+=1
            finally:del f,env;gc.collect()
        out.update(topology_matching_groups=len(matches),candidate_shader_unproved=unproved)
        need(0<len(matches)<=MAX_TOPOLOGY_MATCHES,"source_topology_population")
        accepted=[];out["phase"]="source_active_graph_census"
        for _,materials in matches:
            safe={}
            try:rows=cohort.collect_exact(paths,materials,safe)
            except ValueError as e:
                if str(e) in {"D_source_population_drift","D_no_exact_graph_for_material"}:continue
                raise
            accepted.append((materials,rows,safe))
        out["matching_active_graph_populations"]=len(accepted)
        need(len(accepted)==1,"source_cohort_not_unique")
        materials,rows,safe=accepted[0]
        out.update(safe);meshkeys=sorted({tuple(r["mesh"]) for r in rows})
        need(len(meshkeys)==15,"source_mesh_population")
        out["phase"]="source_mesh_index_and_stream_contract"
        measures=[]
        for key in meshkeys:
            env=UnityPy.load(str(paths[key[0]]));f=env.file
            obj=f.objects.get(key[1]);need(obj is not None and obj.type.name=="Mesh","source_mesh_type")
            q=mesh_observation(obj.read_typetree(),records)
            expected={len(r["material_refs"]) for r in rows if tuple(r["mesh"])==key}
            q["ordered_slot_submesh_count_exact"]=expected=={q["submeshes"]}
            measures.append(q);del obj,f,env;gc.collect()
        out.update(meshes_observed=len(measures),meshes_with_stream_reference=sum(x["stream_reference"] for x in measures),
            mesh_stream_bytes_acquired=0,mesh_index_triangles=sum(x["triangles"] for x in measures),
            mesh_repeated_index_triangles=sum(x["repeated_index_triangles"] for x in measures),
            mesh_out_of_vertex_range_indices=sum(x["out_of_vertex_range_indices"] for x in measures),
            mesh_ordered_slot_submesh_count_exact=sum(x["ordered_slot_submesh_count_exact"] for x in measures),
            mesh_high_nibble_dimension_rows=sum(x["high_nibble_dimensions"] for x in measures),
            mesh_stream_manifest_extents_valid=all(x["stream_manifest_extent_valid"] for x in measures))
        out["phase"]="source_rehash"
        need(all(fingerprint(p)==tuple(records["Raft_Data/"+n][1:]) for n,p in paths.items()),"source_owner_rehash")
        out.update(source_owners_rehashed=True,status=PASS,phase="complete")
def main():
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",same_export_identity_verified=False,original_payload_exported=False,game_runtime=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception as e:
        # Never report private exception strings, filenames or serialized IDs.
        out.update(failure_type=type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_INDEPENDENT_SOURCE_COHORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())

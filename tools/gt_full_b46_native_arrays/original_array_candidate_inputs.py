"""Bounded original material/mesh draw candidate input closure.

Select one exact mesh/material representative per source shader when possible.
Authenticate only explicitly referenced stream providers; no invented mesh,
texture, shader keyword state or unsupported format. Private plan and raw
buffers are ephemeral; publish count-only receipts, not source identities.
"""
import argparse,contextlib,gc,hashlib,json,math,os,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import gt_verify_original_mesh_export as geo
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.w1_probe_original_shader_links import resolve_pointer
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import original_array_draw_input_census as base
from tools.gt_full_b46_native_arrays import original_array_gpu_source as arrays
from tools.gt_top_engine_cohort_payload import mip_census as mips
from tools.gt_top_resource_closure import prestage
need=direct.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
MAX_PROVIDER=3*1024**3
MAX_RAW=256*1024**2
TEXTURES=base.TEXTURES
property_counts=base.property_counts
material_keywords=base.material_keywords
relation_counts=base.relation_counts
mesh_for=base.mesh_for
def read_renderers(source,known,index,selected,shader_info,capture):
    import UnityPy
    counters=Counter();props=Counter();routes=Counter();keyword_states=Counter();renderers=[];filters=defaultdict(list);selected_seen=set()
    for owner in sorted(direct.OWNERS):
        rel="Raft_Data/"+owner;rec=known[rel];path=source/"Raft"/rel
        need(zip2.fingerprint(path)==(rec[1],rec[2]),"owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
        for obj in f.objects.values():
            key=(owner,obj.path_id);kind=obj.type.name
            if key in selected:
                need(kind=="Material" and key not in selected_seen,"selected_material_identity");selected_seen.add(key)
                tree=obj.read_typetree();shader=resolve_pointer(owner,ext,tree["m_Shader"])
                need(shader==selected[key],"selected_shader_pointer")
                parsed,packet=shader_info[shader]
                p=property_counts(tree,parsed,index,owner,ext);props.update(p)
                state,k,invalid=material_keywords(tree);keyword_states[state]+=1;keyword_states["invalid_keyword_occurrences"]+=len(invalid)
                routes.update(relation_counts(k,packet,set(parsed["m_KeywordNames"])))
                continue
            if kind=="MeshFilter":
                tree=obj.read_typetree()
                if "m_GameObject" in tree and "m_Mesh" in tree:
                    go=resolve_pointer(owner,ext,tree["m_GameObject"]);mesh=resolve_pointer(owner,ext,tree["m_Mesh"])
                    if go is not None:filters[go].append(mesh)
                counters["mesh_filters_scanned"]+=1
                continue
            if not kind.endswith("Renderer"):continue
            tree=obj.read_typetree();counters["renderer_objects_scanned"]+=1
            rows=tree.get("m_Materials")
            if not isinstance(rows,list):
                counters["renderer_without_material_list"]+=1;continue
            need(len(rows)<=4096,"renderer_slot_budget")
            matched=[]
            for i,p in enumerate(rows):
                target=resolve_pointer(owner,ext,p)
                if target in selected:matched.append((i,target))
            if not matched:continue
            need(len(renderers)<20000,"selected_renderer_budget")
            # Retain only a compact private pointer packet, never names or mesh bytes.
            minimal={k:tree[k] for k in ("m_GameObject","m_Mesh","m_Enabled") if k in tree}
            renderers.append((kind,owner,ext,minimal,len(rows),matched))
        del f,env;gc.collect()
    need(selected_seen==set(selected) and props["array_edges"]==28,"source_material_scope")
    meshes=set();rendered_materials=set();joins=[]
    for kind,owner,ext,tree,n,matched in renderers:
        counters["selected_renderers"]+=1;counters["selected_slots"]+=len(matched)
        counters["selected_mesh_renderer" if kind=="MeshRenderer" else "selected_skinned_renderer" if kind=="SkinnedMeshRenderer" else "selected_other_renderer"]+=1
        enabled=tree.get("m_Enabled");counters["selected_enabled" if enabled in (True,1) else "selected_disabled" if enabled in (False,0) else "selected_enabled_unknown"]+=1
        state,mesh=mesh_for(kind,tree,owner,ext,filters);counters[state]+=1
        rendered_materials.update(target for _,target in matched)
        if mesh is None:label="null_or_unresolved_mesh"
        elif mesh[0] not in index:label="mesh_owner_unstaged"
        elif index[mesh[0]].get(mesh[1])!="Mesh":label="mesh_type_unproved"
        else:label="typed_mesh";meshes.add(mesh);joins.append((mesh,n,matched))
        counters[label+"_renderers"]+=1;counters[label+"_slots"]+=len(matched)
    need(len(meshes)<=1024,"typed_mesh_budget")
    mesh_counts={};out=Counter()
    for owner in sorted({k[0] for k in meshes}):
        env=UnityPy.load(str(source/"Raft"/("Raft_Data/"+owner)));f=env.file
        for key in sorted(k for k in meshes if k[0]==owner):
            obj=f.objects.get(key[1]);need(obj is not None and obj.type.name=="Mesh","typed_mesh_identity")
            tree=obj.read_typetree(check_read=False);subs=tree.get("m_SubMeshes")
            if type(subs) is list and 0<len(subs)<=4096:
                mesh_counts[key]=len(subs);out["mesh_submesh_tables_verified"]+=1
                out["submeshes"]+=len(subs)
            else:out["mesh_submesh_tables_unproved"]+=1
        del f,env;gc.collect()
    direct_materials=set()
    for mesh,n,matched in joins:
        size=mesh_counts.get(mesh)
        if size is None:label="submesh_count_unproved"
        elif size!=n:label="material_submesh_count_differs"
        else:
            label="exact_material_submesh_count"
            need(all(0<=i<size for i,_ in matched),"submesh_slot_index")
            direct_materials.update(t for _,t in matched)
        out[label+"_renderers"]+=1;out[label+"_slots"]+=len(matched)
    out.update(distinct_typed_meshes=len(meshes),distinct_renderer_materials=len(rendered_materials),distinct_exact_submesh_materials=len(direct_materials))
    capture.extend((mesh,target) for mesh,n,matched in joins if mesh_counts.get(mesh)==n for _,target in matched)
    return dict(renderer_counts=dict(counters),mesh_counts=dict(out),material_property_counts=dict(props),material_keyword_states=dict(keyword_states),material_pass_candidate_counts=dict(routes))
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin():
    p=json.loads((BASE/"original-array-draw-input-census-actual-47412687978.json").read_text());q=p["observed"]
    need(p["actual_run"]==47412687978 and p["conclusion"]=="success" and q["renderer_counts"]["typed_mesh_slots"]==825 and q["mesh_counts"]["distinct_typed_meshes"]==180,"prior_scope")
def objects(root,known,keys,index):
    import UnityPy
    for owner in sorted({k[0] for k in keys}):
        rel="Raft_Data/"+owner;path=root/"Raft"/rel;rec=known[rel]
        need(zip2.fingerprint(path)==(rec[1],rec[2]),"owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
        for key in sorted(k for k in keys if k[0]==owner):
            obj=f.objects.get(key[1]);need(obj is not None and obj.type.name==index[owner][key[1]],"object_identity")
            yield key,obj.read_typetree(check_read=False),ext
        del f,env;gc.collect()
def provider(known,name,off,size):
    if not name:return None
    rel=prestage.exact_rel(name);rec=known.get(rel)
    need(rec is not None and 0<size<=pixels.MAX_PAYLOAD and 0<=off and off+size<=rec[1],"stream_extent")
    return rel
def mesh_record(t,known):
    vd=t["m_VertexData"];n=vd["m_VertexCount"];ch=vd["m_Channels"];subs=t["m_SubMeshes"];fmt=t["m_IndexFormat"]
    need(type(n) is int and 0<n<=2000000 and type(ch) is list and 0<len(ch)<=14 and len(subs)==1 and fmt in (0,1),"mesh_layout")
    # Require exact single-stream, noncompressed, triangle mesh source.
    channels=[tuple(c[k] for k in geo.CHANNEL_FIELDS) for c in ch]
    need(all(all(type(x) is int for x in c) and 0<=c[0]<=3 and 0<=c[1]<=255 and 0<=c[2]<=11 and 0<=c[3]<=4 for c in channels),"mesh_channels")
    active=[(i,*c) for i,c in enumerate(channels) if c[3]]
    need(active and active[0][0]==0 and active[0][3]==0 and active[0][4]==3 and {c[1] for c in active}=={0},"mesh_position_stream")
    need(all(type(v.get("m_NumItems")) is int and v["m_NumItems"]==0 for v in t["m_CompressedMesh"].values() if isinstance(v,dict)),"mesh_compressed")
    idx=geo.source_byte_array(t["m_IndexBuffer"]);inline=geo.source_byte_array(vd["m_DataSize"])
    name,off,size=geo.source_stream_descriptor(t["m_StreamData"]);rel=provider(known,name,off,size)
    vb=size if rel else len(inline)
    need(0<vb<=pixels.MAX_PAYLOAD and vb%n==0 and 0<len(idx)<=pixels.MAX_PAYLOAD,"mesh_buffer_extent")
    stride=vb//n;fmt_sizes=(4,2,1,1,2,2,1,1,2,2,4,4)
    end=0
    for _,_,offset,form,dim in active:
        need(offset>=end and offset+fmt_sizes[form]*dim<=stride,"mesh_channel_extent")
        end=offset+fmt_sizes[form]*dim
    sub=tuple(subs[0][k] for k in geo.SUBMESH_FIELDS);first,count,topology,base_v,first_v,vcount=sub
    unit=2 if fmt==0 else 4
    need(all(type(x) is int and x>=0 for x in sub) and topology==0 and count>0 and count%3==0 and first%unit==0 and first+count*unit<=len(idx) and first_v+vcount<=n,"mesh_submesh_extent")
    return dict(kind="mesh",provider=rel,offset=off,bytes=vb,indexBytes=len(idx),indexSha=sha(idx),inlineSha=sha(inline) if inline else None,vertices=n,stride=stride,channels=channels,submesh=sub,indexFormat=fmt)
def texture_record(t,kind,known):
    if kind=="Texture2DArray":
        q,raw=arrays.source_record(t,known)
        return dict(kind=kind,provider=q["provider"],offset=q["offset"],bytes=q["rawBytes"],inlineSha=sha(raw) if raw else None,mips=q["mips"],layers=q["depth"],format=q["format"])
    need(kind=="Texture2D","texture_class")
    w,h,n,f=(t[k] for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
    need(t.get("m_MipsStripped",0) in (0,None) and t.get("m_ImageCount")==1 and t.get("m_TextureDimension")==2,"texture_shape")
    levels=mips.layout(w,h,n,f);size=sum(x[3] for x in levels)
    need(t.get("m_CompleteImageSize")==size and 0<size<=pixels.MAX_PAYLOAD,"texture_chain_extent")
    inline=geo.source_byte_array(t["image data"])
    stream=t.get("m_StreamData") or dict(path="",offset=0,size=0)
    name=prestage.stream_name(stream.get("path"),stream.get("offset"),stream.get("size"))
    rel=provider(known,name,stream["offset"],stream["size"])
    need((not inline and stream["size"]==size) if rel else len(inline)==size,"texture_storage")
    return dict(kind=kind,provider=rel,offset=stream["offset"],bytes=size,inlineSha=sha(inline) if inline else None,mips=n,layers=1,format=f)
def choose(candidates,known):
    # Greedy deterministic one per shader, minimizing added provider bytes.
    # Report unselected shader groups, not an inferred complete cohort.
    selected=[];providers=set();raw_keys=set();raw_bytes=0
    for shader in sorted({c["shader"] for c in candidates}):
        choices=[]
        for c in candidates:
            if c["shader"]!=shader:continue
            additional=set(c["providers"])-providers
            cost=sum(known[x][1] for x in additional)
            extra=sum(n for k,n in c["raw"] if k not in raw_keys)
            if sum(known[x][1] for x in providers)+cost<=MAX_PROVIDER and raw_bytes+extra<=MAX_RAW:
                choices.append((cost,extra,c["mesh"],c["material"],c))
        if not choices:continue
        cost,extra,_,_,c=min(choices,key=lambda x:x[:4]);selected.append(c);providers.update(c["providers"]);raw_keys.update(k for k,n in c["raw"]);raw_bytes+=extra
    return selected,providers,raw_bytes
def inventory(a,out):
    pin();p=a.private.resolve();root=p/"source-owners";known=zip2.manifest(a.zip2)
    need(not root.exists(),"private_root")
    out["phase"]="source_owners";z=zip2.stage(a.zip2,root,["Raft_Data/"+n for n in direct.OWNERS],byte_budget=zip2.MAX_BYTES)
    need(z["files_selected"]==82 and z["original_bytes_verified"]==819595355,"owner_scope")
    out["phase"]="source_joins";cohort,codes=abi.load_cohort(root,known)
    index,materials,objects_count,ar=direct.scan_owners(root,known);cnt,edges=direct.partition(index,materials);groups,states=direct.shader_scope(index,edges)
    need(objects_count==1209137 and len(materials)==1556 and ar==9 and len(edges)==28 and not states and set(groups)==set(cohort),"source_scope")
    mat={e[0]:e[3] for e in edges};need(len(mat)==24,"material_scope")
    info={};shader_ord={k:i for i,k in enumerate(sorted(cohort))}
    for k,(parsed,table,rows,pairs,consumers,npass,nsub) in cohort.items():
        pl,orphan,passes=abi.layout_records(parsed,rows,pairs);packet,_=keyword_routes(parsed,pl,orphan,passes);info[k]=(parsed,packet)
    del codes,cohort;gc.collect()
    capture=[];q=read_renderers(root,known,index,mat,info,capture)
    need(len(capture)==825 and len({m for m,t in capture})==180 and len({t for m,t in capture})==19,"renderer_scope")
    pairs=sorted(set(capture));need(len(pairs)<=825,"mesh_material_pairs")
    out["phase"]="source_descriptors";materials_info={};texture_keys=set();mesh_infos={};counts=Counter()
    for key,t,ext in objects(root,known,{v for _,v in pairs},index):
        saved=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);state,k,invalid=material_keywords(t)
        parsed,packet=info[mat[key]];props={v["m_Name"]:v for v in parsed["m_PropInfo"]["m_Props"]}
        targets=set();unsupported=False
        for name,((fid,pid),uv) in saved.items():
            target=resolve_pointer(key[0],ext,{"m_FileID":fid,"m_PathID":pid})
            if uv is None or name not in props or props[name]["m_Type"]!=4:unsupported=True
            if target is None:continue
            if target[0] not in index or index[target[0]].get(target[1]) not in ("Texture2D","Texture2DArray"):unsupported=True;continue
            targets.add(target)
        texture_keys.update(targets)
        routes=relation_counts(k,packet,set(parsed["m_KeywordNames"]))
        # Exact empty saved projection candidates are diagnostic only, not runtime admission.
        route_count=routes["exact_paired_keyword_set"]
        materials_info[key]=dict(targets=targets,eligible=not unsupported and k is not None and route_count>0,exact_routes=route_count)
        counts["materials_descriptor_eligible" if materials_info[key]["eligible"] else "materials_descriptor_unproved"]+=1
    for key,t,ext in objects(root,known,{m for m,_ in pairs},index):
        try:mesh_infos[key]=mesh_record(t,known);counts["mesh_descriptor_eligible"]+=1
        except (ValueError,KeyError,TypeError):counts["mesh_descriptor_unproved"]+=1
    tex={}
    for key,t,ext in objects(root,known,texture_keys,index):
        try:tex[key]=texture_record(t,index[key[0]][key[1]],known);counts["texture_descriptor_eligible"]+=1
        except (ValueError,KeyError,TypeError):counts["texture_descriptor_unproved"]+=1
    cand=[]
    for mesh,material in pairs:
        mi=materials_info[material]
        if mesh not in mesh_infos or not mi["eligible"] or not mi["targets"]<=set(tex):continue
        targets=sorted(mi["targets"]);records=[(mesh,mesh_infos[mesh])]+[(k,tex[k]) for k in targets]
        cand.append(dict(shader=shader_ord[mat[material]],mesh=mesh,material=material,targets=targets,exact_routes=mi["exact_routes"],providers=sorted({r["provider"] for k,r in records if r["provider"]}),raw=[(k,r["bytes"]+r.get("indexBytes",0)) for k,r in records]))
    selected,providers,raw_bytes=choose(cand,known);need(len(providers)<=32 and len(selected)<=5,"bounded_selection")
    records={}
    for c in selected:
        records[c["mesh"]]=mesh_infos[c["mesh"]]
        for t in c["targets"]:records[t]=tex[t]
    plan=dict(schema=1,selected=selected,records=[dict(key=list(k),**r) for k,r in sorted(records.items())],providers=sorted(providers))
    (p/"candidate-plan.json").write_text(json.dumps(plan,sort_keys=True,separators=(",",":")))
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
    need(all(re.fullmatch(r"Raft_Data/[A-Za-z0-9_.-]+\.(resS|resource)",x) for x in providers),"provider_checkout_scope")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as f:
        f.write("has_providers="+("true" if providers else "false")+"\n")
        if providers:
            f.write("sparse<<GT_PROVIDER_END\n/RAFT_FILE_MANIFEST.tsv\n")
            for rel in sorted(providers):f.write("/Raft/"+rel+"\n")
            f.write("GT_PROVIDER_END\n")
    out.update(status="INVENTORIED_ORIGINAL_ARRAY_DRAW_CANDIDATES",phase="complete",source_unchanged=True,descriptor_counts=dict(counts),source_mesh_material_pairs=len(pairs),source_texture_targets=len(texture_keys),eligible_pairs=len(cand),shader_groups_with_eligible_pairs=len({c["shader"] for c in cand}),selected_shader_groups=len(selected),selected_meshes=len({c["mesh"] for c in selected}),selected_materials=len({c["material"] for c in selected}),selected_textures=len({t for c in selected for t in c["targets"]}),selected_exact_diagnostic_routes=sum(c["exact_routes"] for c in selected),provider_count=len(providers),provider_bytes=sum(known[x][1] for x in providers),selected_payload_bytes=raw_bytes)
def finalize(a,out):
    pin();p=a.private.resolve();root=p/"source-owners";known=zip2.manifest(a.zip2)
    plan=json.loads((p/"candidate-plan.json").read_text());need(plan["schema"]==1 and len(plan["selected"])<=5,"private_plan")
    provider_keys=plan["providers"];proot=p/"source-providers";need(len(provider_keys)<=32,"provider_budget")
    out["phase"]="provider_stage"
    if provider_keys:
        need(zip2.manifest(a.providers)==known,"provider_manifest")
        z=zip2.stage(a.providers,proot,provider_keys,byte_budget=MAX_PROVIDER);need(z["files_selected"]==len(provider_keys),"provider_scope")
    rows={tuple(r["key"]):{k:v for k,v in r.items() if k!="key"} for r in plan["records"]};need(len(rows)==len(plan["records"]) and len(rows)<=256,"record_count")
    # Re-read exact source objects after provider checkout, not staged descriptors alone.
    index=defaultdict(dict)
    for k,r in rows.items():index[k[0]][k[1]]="Mesh" if r["kind"]=="mesh" else r["kind"]
    counts=Counter();verified=set()
    out["phase"]="candidate_payloads"
    for key,t,ext in objects(root,known,set(rows),index):
        r=rows[key];kind=r["kind"]
        now=mesh_record(t,known) if kind=="mesh" else texture_record(t,kind,known)
        need(json.loads(json.dumps(now))==r,"descriptor_rejoin")
        if kind=="mesh":inline=geo.source_byte_array(t["m_VertexData"]["m_DataSize"])
        else:inline=geo.source_byte_array(t.get("m_ImageData",t.get("image data")) or b"")
        if r["provider"]:
            rec=known[r["provider"]];raw=pixels.verified_range(proot/"Raft"/r["provider"],(rec[1],rec[2]),r["offset"],r["bytes"])
            need(not inline or kind=="mesh" and raw==inline,"inline_stream_conflict")
        else:raw=inline;need(sha(raw)==r["inlineSha"],"inline_identity")
        need(len(raw)==r["bytes"],"raw_extent")
        if kind=="mesh":
            ix=geo.source_byte_array(t["m_IndexBuffer"]);need(sha(ix)==r["indexSha"],"index_identity")
            g=geo.geometry(t,raw,ix);need(g["vertex_count"]==r["vertices"] and g["vertex_buffer"][0]==len(raw) and g["index_buffer"][0]==len(ix),"geometry_identity")
            first,count,top,bv,fv,vc=r["submesh"];unit=2 if r["indexFormat"]==0 else 4
            # Actual index values, no clamping or reinterpretation.
            import struct
            codes=struct.iter_unpack("<H" if unit==2 else "<I",ix[first:first+count*unit])
            need(all(fv<=v[0]+bv<fv+vc and v[0]+bv<r["vertices"] for v in codes),"index_range")
            counts["mesh_payloads"]+=1;counts["mesh_vertex_bytes"]+=len(raw);counts["mesh_index_bytes"]+=len(ix);counts["mesh_vertices"]+=r["vertices"];counts["mesh_triangle_indices"]+=count
        else:
            counts["texture_payloads"]+=1;counts["texture_bytes"]+=len(raw);counts["texture_mip_extents"]+=r["mips"]*r["layers"];counts["array_payloads" if kind=="Texture2DArray" else "texture2d_payloads"]+=1
        verified.add(key)
    need(verified==set(rows),"payload_coverage")
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    for rel in provider_keys:need(zip2.fingerprint(proot/"Raft"/rel)==(known[rel][1],known[rel][2]),"provider_rehash")
    n=sum(all(tuple(k) in verified for k in [c["mesh"],*c["targets"]]) for c in plan["selected"])
    need(n==len(plan["selected"]),"selected_coverage")
    out.update(status="OBSERVED_ORIGINAL_ARRAY_DRAW_CANDIDATE_INPUTS",phase="complete",source_unchanged=True,selected_shader_groups=len(plan["selected"]),selected_complete_payload_groups=n,verified_payload_counts=dict(counts),provider_count=len(provider_keys),original_shader_math_drawn=False,engine_route_verified=False)
class Controls(unittest.TestCase):
    def test_choose(self):
        a=dict(shader=0,mesh=("a",1),material=("a",2),providers=["x"],raw=[(("a",1),4)])
        b=dict(shader=0,mesh=("a",3),material=("a",2),providers=[],raw=[(("a",3),8)])
        c=dict(shader=1,mesh=("a",3),material=("a",4),providers=[],raw=[(("a",3),8)])
        q,p,n=choose([a,b,c],{"x":("plain",100,"x")});self.assertEqual(q,[b,c]);self.assertEqual(n,8);self.assertEqual(p,set())
    def test_provider_extent(self):
        with self.assertRaises(ValueError):provider({"Raft_Data/a.resS":("plain",4,"x")},"a.resS",3,2)
    def test_mesh_missing(self):
        with self.assertRaises((KeyError,ValueError)):mesh_record({}, {})
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("inventory","finalize"))
    for k in ("zip2","private","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--providers",type=Path);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_DRAW_CANDIDATE_INPUTS",phase="start",original_payload_exported=False,original_material_values_exported=False,original_mesh_identifiers_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/("candidate-"+a.mode+".log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            (inventory if a.mode=="inventory" else finalize)(a,out)
    except Exception:out["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_ORIGINAL_ARRAY_DRAW_CANDIDATE_INPUTS "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

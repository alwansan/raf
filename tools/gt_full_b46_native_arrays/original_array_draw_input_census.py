"""Direct original renderer/mesh/material and keyword candidate census.

No shader compilation, export or inferred engine route. Only exact typed
source PPtrs, saved property schemas and serialized pass relations. Count
exact matches and compatible extensions separately; absence of a saved
keyword is not evidence of an engine keyword being disabled.
"""
import argparse,contextlib,gc,json,math,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.b44_verify_material_colors import normalize_colors
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.w1_probe_original_shader_links import resolve_pointer
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
need=direct.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PASS="OBSERVED_ORIGINAL_ARRAY_DRAW_INPUT_CENSUS"
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z",re.ASCII)
TEXTURES=frozenset(("Texture2D","Texture2DArray","Texture3D","Cubemap","CubemapArray","RenderTexture"))
def names(v):
    if type(v) is str:v=v.split()
    need(type(v) is list and len(v)<=1024 and all(type(x) is str and IDENT.fullmatch(x) for x in v) and len(set(v))==len(v),"material_keyword_schema")
    return frozenset(v)
def material_keywords(t):
    legacy=names(t["m_ShaderKeywords"]) if "m_ShaderKeywords" in t else None
    valid=names(t["m_ValidKeywords"]) if "m_ValidKeywords" in t else None
    invalid=names(t["m_InvalidKeywords"]) if "m_InvalidKeywords" in t else frozenset()
    if legacy is None and valid is None:return "absent",None,invalid
    if legacy is not None and valid is not None and legacy not in (valid,valid|invalid):
        return "conflicting",None,invalid
    k=valid if valid is not None else legacy
    if k&invalid:return "conflicting",None,invalid
    return "serialized_valid" if valid is not None else "serialized_legacy",k,invalid
def numeric_map(rows,integer=False):
    need(type(rows) is list and len(rows)<=4096,"saved_numeric_schema")
    result={}
    for row in rows:
        if type(row) in (tuple,list) and len(row)==2:k,v=row
        elif type(row) is dict and set(row)=={"m_First","m_Second"}:k,v=row["m_First"],row["m_Second"]
        else:raise ValueError("saved_numeric_entry")
        need(type(k) is str and k and k not in result and (type(v) is int if integer else type(v) in (int,float) and math.isfinite(v)),"saved_numeric_value")
        result[k]=v
    return result
def property_counts(tree,parsed,index,owner,ext):
    p=tree["m_SavedProperties"];need(type(p) is dict,"saved_properties")
    tex=normalize_texenvs(p["m_TexEnvs"]);col=normalize_colors(p["m_Colors"]);flo=numeric_map(p["m_Floats"]);ints=numeric_map(p.get("m_Ints",[]),True)
    props={q["m_Name"]:q for q in parsed["m_PropInfo"]["m_Props"]}
    need(len(props)==len(parsed["m_PropInfo"]["m_Props"]),"declared_property_population")
    out=Counter()
    for kind,rows,types in (("tex",tex,{4}),("color",col,{0,1}),("float",flo,{2,3}),("int",ints,set())):
        for name,val in rows.items():
            out[kind+"_saved"]+=1
            prop=props.get(name)
            out[kind+("_undeclared" if prop is None else "_declared_type_exact" if prop["m_Type"] in types else "_declared_type_unproved")]+=1
            if kind!="tex":continue
            (fid,pid),uv=val
            out["tex_uv_exact" if uv is not None else "tex_uv_absent"]+=1
            target=resolve_pointer(owner,ext,{"m_FileID":fid,"m_PathID":pid})
            label="null" if target is None else "owner_unstaged" if target[0] not in index else index[target[0]].get(target[1],"target_absent")
            out["tex_target_"+(label if label in TEXTURES|{"null","owner_unstaged","target_absent"} else "other_class")]+=1
            if label=="Texture2DArray":
                need(prop is not None and prop["m_Type"]==4 and prop["m_DefTexture"]["m_TexDim"]==5,"source_array_declared_type")
                out["array_edges"]+=1
    return out
def relation_counts(k,packet,shader_names):
    out=Counter()
    if k is None:
        out["material_keyword_unproved_passes"]=len(packet);return out
    out["material_keywords_in_shader_universe"]=len(k&shader_names);out["material_keywords_outside_shader_universe"]=len(k-shader_names)
    for row in packet:
        u={x["name"] for x in row["keyword_universe"]};enabled=k&u
        paired=[frozenset(x["enabled"]) for x in row["routes"]];orphan=[frozenset(x) for x in row["unmatched_vertex_keywords"]]
        need(len(set(paired+orphan))==len(paired)+len(orphan),"pass_route_identity")
        pe=sum(x==enabled for x in paired);oe=sum(x==enabled for x in orphan)
        pc=sum(enabled<=x for x in paired);oc=sum(enabled<=x for x in orphan)
        out["material_passes"]+=1
        out["exact_paired_keyword_set" if pe else "exact_orphan_keyword_set" if oe else "no_exact_keyword_set"]+=1
        out["compatible_paired_candidates"]+=pc;out["compatible_orphan_candidates"]+=oc
        out["compatible_paired_none" if pc==0 else "compatible_paired_unique" if pc==1 else "compatible_paired_multiple"]+=1
        out["compatible_total_none" if pc+oc==0 else "compatible_total_unique" if pc+oc==1 else "compatible_total_multiple"]+=1
        out["passes_with_saved_keywords_outside_pass"]+=int(bool(k-u))
        out["passes_with_nonmaterial_required_candidates"]+=int(any(enabled<x for x in paired+orphan if enabled<=x))
    return out
def mesh_for(kind,tree,owner,ext,filters):
    if kind=="SkinnedMeshRenderer":
        return "skinned_mesh_pointer",resolve_pointer(owner,ext,tree["m_Mesh"]) if "m_Mesh" in tree else None
    if kind!="MeshRenderer":return "other_renderer",None
    go=resolve_pointer(owner,ext,tree["m_GameObject"]) if "m_GameObject" in tree else None
    choices=filters.get(go,[])
    if go is None or not choices:return "mesh_filter_missing",None
    if len(choices)!=1:return "mesh_filter_ambiguous",None
    return "mesh_filter_unique",choices[0]
def read_renderers(source,known,index,selected,shader_info):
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
    return dict(renderer_counts=dict(counters),mesh_counts=dict(out),material_property_counts=dict(props),material_keyword_states=dict(keyword_states),material_pass_candidate_counts=dict(routes))
def actual(a,out):
    p=json.loads((BASE/"bc3-context-readback-actual-47410892914.json").read_text());q=p["observed"]
    need(p["actual_run"]==47410892914 and p["conclusion"]=="success" and q["all_eleven_residuals_explained"] is True and q["lookup_matched_channels"]==80496,"prior_pixel_evidence")
    known=zip2.manifest(a.zip2);names_=["Raft_Data/"+n for n in direct.OWNERS]
    with tempfile.TemporaryDirectory(prefix="gt-array-draw-input-private-",dir=a.out.parent) as tmp:
        root=Path(tmp)/"source";out["phase"]="source_acquisition"
        acq=zip2.stage(a.zip2,root,names_,byte_budget=zip2.MAX_BYTES);need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="material_shader_cohort";cohort,codes=abi.load_cohort(root,known)
        index,materials,objects,arrays=direct.scan_owners(root,known);counts,edges=direct.partition(index,materials);groups,states=direct.shader_scope(index,edges)
        need(objects==1209137 and len(materials)==1556 and arrays==9 and len(edges)==28 and not states and set(groups)==set(cohort),"source_scope")
        selected={}
        for material,_,_,shader in edges:need(selected.setdefault(material,shader)==shader,"material_shader_identity")
        need(len(selected)==24,"selected_material_count")
        info={}
        for key,(parsed,table,rows,pairs,consumers,npass,nsub) in cohort.items():
            pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs);packet,_=keyword_routes(parsed,pairlist,orphans,passes)
            info[key]=(parsed,packet)
        need(len(info)==5 and sum(len(x[1]) for x in info.values())==20,"shader_pass_scope")
        del codes,cohort;gc.collect()
        out["phase"]="draw_input_census";result=read_renderers(root,known,index,selected,info);out.update(result)
        out["phase"]="source_rehash";need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True,source_scope=dict(shaders=5,passes=20,materials=24,array_edges=28,arrays=9))
class Controls(unittest.TestCase):
    def test_keyword_modes(self):
        self.assertEqual(material_keywords({"m_ShaderKeywords":"A B"})[1],frozenset(("A","B")))
        self.assertEqual(material_keywords({"m_ValidKeywords":["A"],"m_InvalidKeywords":["B"],"m_ShaderKeywords":"A B"})[1],frozenset(("A",)))
        self.assertEqual(material_keywords({"m_ValidKeywords":["A"],"m_ShaderKeywords":"B"})[0],"conflicting")
    def test_keyword_reject(self):
        with self.assertRaises(ValueError):names(["A","A"])
    def test_relation(self):
        row=dict(keyword_universe=[dict(name="A"),dict(name="B")],routes=[dict(enabled=["A"]),dict(enabled=["A","B"])],unmatched_vertex_keywords=[["B"]])
        q=relation_counts(frozenset(("A",)),[row],{"A","B"})
        self.assertEqual(q["exact_paired_keyword_set"],1);self.assertEqual(q["compatible_paired_candidates"],2);self.assertEqual(q["compatible_paired_multiple"],1)
        q=relation_counts(frozenset(("B",)),[row],{"A","B"});self.assertEqual(q["exact_orphan_keyword_set"],1);self.assertEqual(q["compatible_paired_candidates"],1)
    def test_numeric(self):
        self.assertEqual(numeric_map([("A",.5),{"m_First":"B","m_Second":2}]),{"A":.5,"B":2})
        with self.assertRaises(ValueError):numeric_map([("A",float("nan"))])
    def test_mesh_filter(self):
        ptr={"m_FileID":0,"m_PathID":3};tree={"m_GameObject":ptr}
        self.assertEqual(mesh_for("MeshRenderer",tree,"a",[],{("a",3):[("a",4)]}),("mesh_filter_unique",("a",4)))
        self.assertEqual(mesh_for("MeshRenderer",tree,"a",[],{("a",3):[("a",4),("a",5)]}),("mesh_filter_ambiguous",None))
def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_DRAW_INPUT_CENSUS",phase="start",original_payload_exported=False,original_material_values_exported=False,original_mesh_identifiers_exported=False,original_engine_keyword_route_verified=False,original_shader_math_drawn=False,production=False,device=False,XAPK=False)
    try:
        with (a.out.parent/"gt-array-draw-input-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_ORIGINAL_ARRAY_DRAW_INPUT_CENSUS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())

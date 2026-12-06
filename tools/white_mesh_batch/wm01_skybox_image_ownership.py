"""Private source-only census of five exact skybox image dependencies.

Recover the source pair again, and scan the same authenticated owner map while
it is available. Exact field/property/name coincidences are candidate edges,
not proof of shader-global setters, script execution or runtime descriptors.
No source payloads, identifiers, names or private pointers leave the runner.
"""
import argparse,contextlib,json,re,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_source_skybox_pair as pair
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.w1_probe_original_shader_links import resolve_pointer

need=pair.need
base=pair.prior.base
closure=pair.prior.closure
TEXTURES={"Texture2D","Cubemap","Texture2DArray","Texture3D","RenderTexture"}
SCAN={"MonoBehaviour","Material","RenderSettings","LightingSettings","LightingDataAsset","ReflectionProbe"}|TEXTURES
MAX_BODIES=16000
MAX_BYTES=256*1024**2
MAX_NODES=100000
IDENT=re.compile(r"[A-Za-z_]\w*\Z")
def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47625556911.json").read_text());q=r["observation"]
    need(r["run_id"]==47625556911 and r["job_id"]==146006131734 and r["head_sha"]=="3f8d1840dadc0f10dba3adf31541cc65e179c0d2" and r["conclusion"]=="success")
    need(q["measurement_complete"] is True and q["original_image_input_roles"]=={"unresolved_owner":{"texture2D":3,"textureCube":2}} and q["material_saved_texture_count"]==0)
    need(q["actual_runtime_input_values_verified"] is q["original_texture_ownership_verified"] is q["black_sky_root_cause_verified"] is False)
    need(q["metadata_comparison"]["fragment"]==[] and len(q["metadata_comparison"]["vertex"])==3)
    return q

def metadata_names(tree):
    p,entries,rows=pair.exact_stages(tree);names=original_name_registry(p["m_NameIndices"])
    fragment=next(r for _,r,_ in rows if r["ident"][0]==0)
    common=p["progFragment"]["m_CommonParameters"];layout={}
    q=parse_parameter_blob(entries[fragment["parameter_index"]][1],private_layout=layout)
    need(q["complete_original_parameter_schema"] is True)
    a={};b={}
    def put(dst,slot,name):
        need(type(slot) is int and slot>=0 and slot not in dst and type(name) is str and IDENT.fullmatch(name))
        dst[slot]=name
    for x in common["m_TextureParams"]:put(a,x["m_Index"],names[x["m_NameIndex"]])
    for x in layout["resources"]:
        if x["kind"]==0:put(b,x["index"],x["name"])
    a.update(b);need(5<=len(a)<=64)
    return set(a.values())

def ptr(x):return type(x) is dict and set(x)=={"m_FileID","m_PathID"} and all(type(x[k]) is int for k in x)

def matches_name(value,targets):
    if type(value) is not str:return ()
    # Exact match is stronger; leading underscore variants are separate clues.
    return tuple((n,"exact") if value==n else (n,"underscore_variant") for n in targets if value==n or (value.lstrip("_")==n.lstrip("_") and bool(value.lstrip("_"))))

def edges(body,targets):
    """Collect bounded candidate field/property PPtrs, no substring matching.
    Pointers under an exact keyed field or saved texture-pair are explicit
    serialized edges, but not necessarily shader-global assignments.
    """
    out=[];seen=set();stack=[(body,(),0)];nodes=0
    def add(n,kind,p):
        k=(n,kind,p["m_FileID"],p["m_PathID"])
        if k not in seen:seen.add(k);out.append((n,kind,p))
    def under(value):
        if ptr(value):return [value]
        if isinstance(value,dict):
            return [v for k,v in value.items() if k in ("m_Texture","texture","Texture","value","m_Value") and ptr(v)]
        return []
    while stack:
        value,ancestry,depth=stack.pop();nodes+=1
        if nodes>MAX_NODES or depth>20:return out,False
        if isinstance(value,dict):
            if ptr(value):continue
            for k,v in value.items():
                if k in ("image data","m_ImageData","m_VertexData","m_IndexBuffer","m_StreamData"):continue
                for n,how in matches_name(k,targets):
                    for p in under(v):add(n,"field_"+how,p)
                if k in ("name","propertyName","m_Name","m_PropertyName","shaderProperty","shaderPropertyName"):
                    for n,how in matches_name(v,targets):
                        for p in under(value):add(n,"named_record_"+how,p)
                if isinstance(v,(dict,list,tuple)):stack.append((v,(),depth+1))
        elif isinstance(value,(list,tuple)):
            if len(value)==2 and type(value[0]) is str:
                for n,how in matches_name(value[0],targets):
                    for p in under(value[1]):add(n,"pair_"+how,p)
            if len(value)>MAX_NODES:return out,False
            for v in value:
                if isinstance(v,(dict,list,tuple)):stack.append((v,(),depth+1))
    return out,True

def scan(ctx,targets):
    g,chosen,chains,owner,paths,file=ctx
    need(len(paths)<=128 and owner in paths)
    candidates=[];headers=Counter();states=Counter();by_name={n:dict(edges=[],names=[]) for n in targets}
    scene_ids={i for i,x in g.table.items() if x.type.name in SCAN}
    def priority(n,obj):
        typ=obj.type.name
        return (0 if n==owner and obj.path_id in scene_ids and typ=="MonoBehaviour" else 1 if n==owner and typ=="RenderSettings" else 2 if typ=="Material" else 3 if typ=="MonoBehaviour" else 4 if typ in TEXTURES else 5,n,obj.path_id)
    for n in sorted(paths):
        for obj in file(n).objects.values():
            typ=obj.type.name
            if typ in SCAN:headers[typ]+=1;candidates.append((n,obj))
    candidates.sort(key=lambda x:priority(*x))
    attempted=0;body_bytes=0;walk_unproved=0
    def target(n,p):
        try:k=resolve_pointer(n,[x.path for x in file(n).externals],p)
        except Exception:return "invalid_pointer",None
        if k is None:return "null",None
        if k[0] not in paths:return "owner_unavailable",None
        obj=file(k[0]).objects.get(k[1])
        if obj is None:return "object_unavailable",None
        return obj.type.name if obj.type.name in TEXTURES else "nontexture",k
    for n,obj in candidates:
        typ=obj.type.name;size=getattr(obj,"byte_size",None)
        if type(size) is not int or not 0<size<=closure.MAX_BODY:states[typ+":body_size_unadmitted"]+=1;continue
        if attempted>=MAX_BODIES or body_bytes+size>MAX_BYTES:states[typ+":budget_unadmitted"]+=1;continue
        attempted+=1;body_bytes+=size
        body,state=closure.safe_read(obj);states[typ+":"+state]+=1
        if body is None:continue
        if typ in TEXTURES:
            for name,how in matches_name(body.get("m_Name"),targets):by_name[name]["names"].append((how,typ,(n,obj.path_id)))
            continue
        rows,complete=edges(body,targets);walk_unproved+=not complete
        for name,how,p in rows:
            target_type,k=target(n,p)
            by_name[name]["edges"].append((typ,how,target_type,k,n==owner and obj.path_id in scene_ids))
    return by_name,dict(owner_count=len(paths),headers=dict(headers),body_states=dict(states),attempted_bodies=attempted,attempted_body_bytes=body_bytes,nested_walks_unproved=walk_unproved)

def summarize(found,images):
    need(set(images)<=set(found))
    groups={}
    for typ in ("texture2D","textureCube"):
        group=Counter();edges_count=Counter();names_count=Counter()
        expected="Texture2D" if typ=="texture2D" else "Cubemap"
        for n,t in images.items():
            if t!=typ:continue
            group["image_inputs"]+=1;r=found[n]
            edges_count.update((source+"|"+how+"|"+target) for source,how,target,k,scene in r["edges"])
            names_count.update(how+"|"+kind for how,kind,k in r["names"])
            exact_targets={k for src,how,target,k,scene in r["edges"] if how.endswith("_exact") and target==expected and k is not None}
            clue_targets={k for src,how,target,k,scene in r["edges"] if target==expected and k is not None}
            group["inputs_with_exact_typed_candidate_edge"]+=bool(exact_targets)
            group["inputs_with_unique_exact_typed_candidate"]+=len(exact_targets)==1
            group["inputs_with_multiple_exact_typed_candidates"]+=len(exact_targets)>1
            group["inputs_with_any_typed_candidate_edge"]+=bool(clue_targets)
            group["inputs_with_scene_exact_typed_candidate"]+=any(scene and how.endswith("_exact") and target==expected for src,how,target,k,scene in r["edges"])
            group["inputs_with_exact_asset_name_candidate"]+=any(how=="exact" and kind==expected for how,kind,k in r["names"])
            group["inputs_with_underscore_asset_name_candidate"]+=any(how=="underscore_variant" and kind==expected for how,kind,k in r["names"])
        groups[typ]=dict(counts=group,serialized_candidate_edge_categories=edges_count,asset_name_candidate_categories=names_count)
    return groups

def run(a,o):
    history();ctx={};observed={};original=base.illumination;route=pair.prior.route_census;combine=pair.compose.combined_pair
    def illumination(*args):
        q=original(*args);need(len(args)==6);ctx["args"]=args;return q
    def route_hook(tree):
        q=route(tree);need("args" in ctx)
        names=metadata_names(tree);o["phase"]="authenticated_owner_image_scan"
        observed["found"],o["scan"]=scan(ctx.pop("args"),names)
        o["declared_image_metadata_candidates"]=len(names)
        return q
    def combined(task,dirs,bound,root,**kw):
        q=combine(task,dirs,bound,root,**kw)
        if q["accepted"]:
            r=read_reflection(root/"pair-0000"/"frag.spv")
            images={x["name"]:x["type"] for x in r.get("separate_images",[])}
            need(len(images)==5 and Counter(images.values())=={"texture2D":3,"textureCube":2})
            observed["images"]=images
        return q
    base.illumination=illumination;pair.prior.route_census=route_hook;pair.compose.combined_pair=combined
    try:
        proof={};pair.run(a,proof)
    finally:
        base.illumination=original;pair.prior.route_census=route;pair.compose.combined_pair=combine
        ctx.clear()
    old=json.loads(Path("clients/WHITE_MESH/actual-47613308170.json").read_text())["observation"]
    need(all(proof[k]==old[k] for k in ("status","source_owners_rehashed","stage_census","pair_contract","offline_pair_census","saved_material_stage_profiles")))
    need(set(observed["images"])<=set(observed["found"]))
    o["phase"]="exact_used_image_filter"
    o["used_image_candidate_groups"]=summarize(observed["found"],observed["images"])
    o.update(status="OBSERVED_SKYBOX_IMAGE_OWNERSHIP_CANDIDATES",phase="complete",source_owners_rehashed=True,exact_original_pair_reproduced=True,used_images=5,
             actual_global_setter_verified=False,original_texture_ownership_verified=False,stream_payloads_acquired=False,black_sky_root_cause_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_IMAGE_OWNERSHIP "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_candidate_edges(self):
        p={"m_FileID":0,"m_PathID":7}
        d={"_Tex":p,"Tex":{"texture":p},"Not_Tex":p,"m_TexEnvs":[("_Tex",{"m_Texture":p})],"items":[{"propertyName":"_Tex","texture":p}]}
        rows,complete=edges(d,{"_Tex"})
        self.assertTrue(complete);self.assertEqual({how for n,how,x in rows},{"field_exact","field_underscore_variant","pair_exact","named_record_exact"})
        self.assertTrue(all(n=="_Tex" and x==p for n,how,x in rows))
    def test_name_and_typed_edge_not_equivalent(self):
        q=summarize({"_A":{"edges":[("Material","field_exact","Cubemap",("p",1),True)],"names":[("exact","Texture2D",("p",2))]}},{"_A":"texture2D"})
        c=q["texture2D"]["counts"];self.assertEqual(c["inputs_with_exact_typed_candidate_edge"],0);self.assertEqual(c["inputs_with_exact_asset_name_candidate"],1)
        self.assertNotIn("_A",json.dumps(q))
    def test_pointer_ambiguity(self):
        r={"edges":[("MonoBehaviour","field_exact","Texture2D",("a",1),True),("Material","pair_exact","Texture2D",("b",2),False)],"names":[]}
        c=summarize({"_A":r},{"_A":"texture2D"})["texture2D"]["counts"]
        self.assertEqual(c["inputs_with_multiple_exact_typed_candidates"],1);self.assertEqual(c["inputs_with_unique_exact_typed_candidate"],0)
if __name__=="__main__":raise SystemExit(main())

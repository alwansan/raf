"""Stage one exact authenticated original Mesh/Material/Shader pass for a
private actual draw. Reproduce the admitted bounded source-only candidate.
No game runtime state, original player route, or original scene transform
is claimed; the editor camera and authored geometry witness are diagnostic.
"""
import argparse,contextlib,copy,gc,hashlib,json,math,re,tempfile,unittest
from collections import defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import gt_verify_original_mesh_export as geo
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.b44_verify_material_colors import normalize_colors
from scripts.gt_original_921_keyword_routes import keyword_routes,shaderlab_layout
from scripts.w1_probe_original_shader_links import resolve_pointer
from tools.gt_full_b46_native_arrays import original_array_candidate_inputs as inputs
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import direct_array_varying_ab as ab
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import direct_array_projected_unity_stage as markers
from tools.gt_full_b46_native_arrays import shader_translation as tr
from tools.gt_full_b46_native_arrays import original_array_draw_input_census as census
from tools.gt_full_b46_native_arrays import stage as native
need=direct.need
BASE=inputs.BASE
def sha(x):return hashlib.sha256(x).hexdigest()
def write(p,name,b):
    need(re.fullmatch(r"[A-Za-z0-9_.-]+",name) is not None and not (p/name).exists(),"private_output")
    (p/name).write_bytes(b)
    return sha(b)
def selected_route(parsed,rows,pairs,packet,k):
    routes=candidate.exact_route_pairs(parsed,rows,pairs,packet)
    matches=[]
    for row in packet:
        scope=(row["subshader"],row["pass"]);enabled=k&{x["name"] for x in row["keyword_universe"]}
        for j,route in enumerate(row["routes"]):
            if set(route["enabled"])==enabled:matches.append((scope,j,routes[scope][j]))
    need(len(matches)==1,"exact_saved_diagnostic_route")
    return matches[0]
PASS_KINDS=frozenset(("ForwardBase","ForwardAdd","Deferred","ShadowCaster","DepthOnly","DepthNormals","Always","Meta","Vertex","VertexLM","VertexLMRGBM","MotionVectors","PrepassBase","PrepassFinal"))
def pass_kind(state):
    tags=state.get("m_Tags",{}).get("tags",[])
    need(type(tags) is list and all(type(x) in (tuple,list) and len(x)==2 for x in tags),"pass_tag_schema")
    light=[v for k,v in tags if k=="LightMode"]
    need(len(light)<=1,"pass_lightmode_unique")
    return "untagged" if not light else light[0] if light[0] in PASS_KINDS else "other"
def pass_census(passes,packet,scope):
    from collections import Counter
    types=Counter();routes=Counter();directions=Counter();minimum={}
    selected=None
    for p,row in zip(passes,packet,strict=True):
        key=(p["subshader"],p["pass"]);need(key==(row["subshader"],row["pass"]),"pass_identity")
        kind=pass_kind(p["original_state"]);types[kind]+=1
        routes[kind]+=len(row["routes"])
        directions[kind]+=sum("DIRECTIONAL" in r["enabled"] for r in row["routes"])
        m=min(len(r["enabled"]) for r in row["routes"])
        minimum[kind]=min(minimum.get(kind,m),m)
        if key==scope:selected=kind
    need(selected is not None,"selected_pass_identity")
    return dict(selected_pass_kind=selected,pass_kind_counts=dict(types),paired_route_counts_by_kind=dict(routes),directional_paired_route_counts_by_kind=dict(directions),minimum_enabled_keyword_count_by_kind=minimum)
def texture_config(t,r,index):
    q=native.sampler(t);fmt=r["format"];w,h=t["m_Width"],t["m_Height"]
    if r["kind"]=="Texture2DArray":need(fmt in (100,101),"array_format");srgb=fmt==100
    else:
        need(fmt in (10,12) and type(t.get("m_ColorSpace")) is int and t["m_ColorSpace"] in (0,1),"2d_color_space");srgb=t["m_ColorSpace"]==1
    q.pop("name")
    return dict(index=index,width=w,height=h,depth=r["layers"],mips=r["mips"],format=fmt,srgb=srgb,isArray=r["kind"]=="Texture2DArray",rawBytes=r["bytes"],**q)
def material_config(t,parsed,owner,ext,ids):
    props={x["m_Name"]:x["m_Type"] for x in parsed["m_PropInfo"]["m_Props"]}
    p=t["m_SavedProperties"];slots=[];floats=[];colors=[];skipped=0
    for name,((fid,pid),uv) in sorted(normalize_texenvs(p["m_TexEnvs"]).items()):
        need(props.get(name)==4 and uv is not None and len(uv)==4,"saved_texture_property")
        target=resolve_pointer(owner,ext,{"m_FileID":fid,"m_PathID":pid})
        need(target is None or target in ids,"saved_texture_identity")
        slots.append(dict(name=name,textureIndex=-1 if target is None else ids[target],uv=list(uv)))
    for name,v in sorted(census.numeric_map(p["m_Floats"]).items()):
        if props.get(name) in (2,3):floats.append(dict(name=name,value=v))
        else:skipped+=1
    for name,v in sorted(normalize_colors(p["m_Colors"]).items()):
        if props.get(name) in (0,1):colors.append(dict(name=name,value=list(v),isColor=props[name]==0))
        else:skipped+=1
    skipped+=len(census.numeric_map(p.get("m_Ints",[]),True))
    queue=t.get("m_CustomRenderQueue",-1);need(type(queue) is int and -1<=queue<=5000,"render_queue")
    return dict(slots=slots,floats=floats,colors=colors,skippedSavedRows=skipped,renderQueue=queue)
def stage(a,out):
    old=json.loads((BASE/"original-array-candidate-inputs-actual-47414231068.json").read_text());o=old["observed"]
    need(old["actual_run"]==47414231068 and old["conclusion"]=="success" and o["selected_complete_payload_groups"]==1 and o["verified_payload_counts"]["mesh_vertices"]==33,"prior")
    prior=json.loads((BASE/"original-array-single-pass-actual-47417898160.json").read_text())
    need(prior["actual_run"]==47417898160 and prior["conclusion"]=="success" and prior["observed"]["exact_runtime_input_bindings"] and prior["observed"]["source_color_contribution_observed"],"prior_draw")
    p=a.private.resolve();project=a.project.resolve();root=p/"source-owners";proot=p/"source-providers";known=zip2.manifest(a.zip2)
    plan=json.loads((p/"candidate-plan.json").read_text());need(plan["schema"]==1 and len(plan["selected"])==1 and len(plan["providers"])==1,"candidate_scope")
    c=plan["selected"][0];mesh=tuple(c["mesh"]);mat=tuple(c["material"]);targets=[tuple(k) for k in c["targets"]]
    need(len(targets)==4 and c["exact_routes"]==1,"candidate_scope")
    rows={tuple(r["key"]):{k:v for k,v in r.items() if k!="key"} for r in plan["records"]}
    need(set(rows)=={mesh,*targets} and len(rows)==5 and sum(r["bytes"]+r.get("indexBytes",0) for r in rows.values())==6293376,"candidate_bytes")
    out["phase"]="source_cohort";cohort,codes=abi.load_cohort(root,known)
    skey=sorted(cohort)[c["shader"]];parsed,table,srows,pairs,consumers,npass,nsub=cohort[skey]
    pl,orphans,passes=abi.layout_records(parsed,srows,pairs);packet,_=keyword_routes(parsed,pl,orphans,passes)
    idx=defaultdict(dict)
    idx[mat[0]][mat[1]]="Material"
    for k,r in rows.items():idx[k[0]][k[1]]="Mesh" if r["kind"]=="mesh" else r["kind"]
    ids={k:i for i,k in enumerate(targets)};configs=[];mp=None;mc=None;scope=None;vf=None
    out["phase"]="private_source_payloads"
    for k,t,ext in inputs.objects(root,known,set(idx_key for idx_key in [mat,mesh,*targets]),idx):
        if k==mat:
            need(resolve_pointer(k[0],ext,t["m_Shader"])==skey,"original_shader_identity")
            state,keys,invalid=census.material_keywords(t);need(state=="serialized_valid" and keys==frozenset(),"original_saved_keyword_scope")
            scope,j,vf=selected_route(parsed,srows,pairs,packet,keys);mc=material_config(t,parsed,k[0],ext,ids);continue
        r=rows[k];kind=r["kind"]
        now=inputs.mesh_record(t,known) if kind=="mesh" else inputs.texture_record(t,kind,known)
        need(json.loads(json.dumps(now))==r,"descriptor_rejoin")
        inline=geo.source_byte_array(t["m_VertexData"]["m_DataSize"] if kind=="mesh" else (t.get("m_ImageData",t.get("image data")) or b""))
        if r["provider"]:
            rec=known[r["provider"]];raw=pixels.verified_range(proot/"Raft"/r["provider"],(rec[1],rec[2]),r["offset"],r["bytes"]);need(not inline or kind=="mesh" and raw==inline,"stream_conflict")
        else:raw=inline;need(sha(raw)==r["inlineSha"],"inline_pin")
        need(len(raw)==r["bytes"],"payload_extent")
        if k==mesh:
            ix=geo.source_byte_array(t["m_IndexBuffer"]);need(sha(ix)==r["indexSha"] and r["vertices"]==33 and len(raw)==1584 and len(ix)==216,"mesh_identity")
            first,count,top,bv,fv,vc=r["submesh"];need(count==108,"triangle_scope")
            mp=dict(vertices=r["vertices"],stride=r["stride"],channels=[dict(attribute=i,stream=x[0],offset=x[1],format=x[2],dimension=x[3]) for i,x in enumerate(r["channels"]) if x[3]],firstByte=first,indexCount=count,baseVertex=bv,firstVertex=fv,subVertexCount=vc,indexFormat=r["indexFormat"],vertexBytes=len(raw),indexBytes=len(ix),vertexSha=write(p,"mesh-v.bin",raw),indexSha=write(p,"mesh-i.bin",ix))
        else:
            q=texture_config(t,r,ids[k]);q["rawSha"]=write(p,"texture-%02d.raw"%ids[k],raw);configs.append(q)
    need(mp is not None and mc is not None and vf is not None and len(configs)==4 and sum(q["mips"]*q["depth"] for q in configs)==55,"draw_input_scope")
    out["phase"]="exact_original_program_pair"
    v,f=vf
    with tempfile.TemporaryDirectory(prefix="gt-single-original-pair-",dir=p) as tmp:
        root2=Path(tmp);dirs={}
        for i,ident in enumerate(sorted({srows[v][2],srows[f][2]})):
            folder=root2/str(i);folder.mkdir();dirs[ident]=folder
            result=abi.translate(codes[ident],ident[0],folder);need(tr.state_of(result,ident,codes[ident])==tr.STATES[0],"program_translation")
        _,text,original=ab.pair_sources(parsed,table,srows,v,f,dirs,codes,{})
        spans,_=pin.combined_pin_spans(text,original);need(len(spans)==sum(map(len,original)),"original_source_pins")
        text=markers.marked(text,0,0)
        _,vs,_=pin.compile_one(text,1,root2,"expected-vs");_,fs,_=pin.compile_one(text,0,root2,"expected-fs")
        need(set(vs)==original[0] and set(fs)==original[1] and all(vs.get(k)==val for k,val in fs.items()),"original_interface")
    # Only the chosen serialized pass is emitted, preserving its state and
    # the complete original property table. No other pass is impersonated.
    need(scope[0]==0 and nsub==1,"original_pass_scope")
    pp=copy.deepcopy(parsed);pp["m_SubShaders"][0]["m_Passes"]=[pp["m_SubShaders"][0]["m_Passes"][scope[1]]]
    passrow=copy.deepcopy(next(x for x in passes if (x["subshader"],x["pass"])==scope));passrow["pass"]=0
    layout,_=shaderlab_layout(pp,[passrow],expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    wrapper=candidate.wrap(layout,[[text]]).encode("utf8");path=project/"Assets"/"OriginalPrivateDraw.shader";need(not path.exists(),"shader_destination");path.write_bytes(wrapper)
    # The original pass label is kept private. A source color mask may be
    # zero; lack of color is not automatically a failed shader.
    out.update(pass_census(passes,packet,scope))
    mask=passrow["original_state"].get("rtBlend0",{}).get("colMask")
    value=mask.get("val") if isinstance(mask,dict) else None
    out["selected_pass_color_mask"]=value if type(value) is int and 0<=value<=15 and not mask.get("name") else "unproved"
    cfg=dict(schema=1,shaderSha=sha(wrapper),mesh=mp,material=mc,textures=sorted(configs,key=lambda q:q["index"]))
    write(p,"original-draw-plan.json",json.dumps(cfg,separators=(",",":"),allow_nan=False).encode())
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    for rel in plan["providers"]:need(zip2.fingerprint(proot/"Raft"/rel)==(known[rel][1],known[rel][2]),"provider_rehash")
    out.update(status="STAGED_PRIVATE_ORIGINAL_ARRAY_SINGLE_PASS_DRAW",phase="complete",source_unchanged=True,mesh_vertices=33,mesh_vertex_bytes=1584,mesh_index_bytes=216,texture_payloads=4,texture_bytes=6291576,mip_extents=55,exact_source_pair=True,source_interface_locations=len(spans),saved_texture_rows=len(mc["slots"]),saved_float_rows=len(mc["floats"]),saved_color_vector_rows=len(mc["colors"]),skipped_saved_rows=mc["skippedSavedRows"],original_pass_only=True,original_engine_route_verified=False)
class Controls(unittest.TestCase):
    def test_pass_kind(self):
        self.assertEqual(pass_kind({'m_Tags':{'tags':[['LightMode','ForwardBase']]}}),'ForwardBase')
        self.assertEqual(pass_kind({'m_Tags':{'tags':[['LightMode','private_tag']]}}),'other')
        self.assertEqual(pass_kind({'m_Tags':{'tags':[]}}),'untagged')
    def test_private_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(write(Path(tmp),"a.bin",b"test"),sha(b"test"))
            with self.assertRaises(ValueError):write(Path(tmp),"a.bin",b"other")
    def test_material_unresolved(self):
        t={"m_SavedProperties":{"m_TexEnvs":[("_Tex",{"m_Texture":{"m_FileID":0,"m_PathID":9},"m_Scale":{"x":1,"y":1},"m_Offset":{"x":0,"y":0}})],"m_Colors":[],"m_Floats":[]}}
        with self.assertRaises(ValueError):material_config(t,{"m_PropInfo":{"m_Props":[{"m_Name":"_Tex","m_Type":4}]}},"a",[],{})
def main():
    p=argparse.ArgumentParser()
    for k in ("zip2","private","project","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE_PRIVATE_ORIGINAL_ARRAY_SINGLE_PASS_DRAW",phase="start",original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"draw-stage-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):stage(a,out)
    except Exception:out["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_ORIGINAL_ARRAY_SINGLE_PASS_STAGE "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

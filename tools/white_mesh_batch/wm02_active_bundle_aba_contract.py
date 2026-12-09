"""WM02 private serialized scene A/B/A proof contract.

Use the immutable active packet and independently decoded Android scene bundles.
Only the shader binding may change within the checked scope. Compiled module-pair identity is validated
against the full 31-route reference; no original engine-selection claim.
Source-free controls are not an actual bundle or runtime result.
"""
import argparse,json,re,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_source_import as active
from tools.white_mesh_batch import wm02_route_capture_contract as routes
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from tools.white_mesh_batch.d_android_native_bundle import numeric_values
from tools.gt_top_original_renderer import probe as graph

need=active.need;load=active.load;sha=active.sha;hier=active.hier;geo=active.geo;stage=active.stage
NAMES=("A","B","A_rollback");MAX_BUNDLE=256*1024**2
HASH=re.compile(r"[0-9a-f]{64}")

def history():
    active.signed_zero_history();routes.history()
    r=load(Path("clients/WHITE_MESH/actual-48318967741.json"));q=r["observation"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["successful_steps"],r["authored_controls"])==
         (48318967741,148355946155,"8e8fd22bd842d0793dbfe8f6e80aabc7e999e097","success",7,6))
    need(r["cleanup_success"] and q["status"]=="AUTHORED_WM02_ROUTE_CAPTURE_CONTROLS" and q["controls"]==6 and q["errors"]==q["failures"]==0)
    need(not q["actual_catalog_decoded"] and not q["actual_draw_capture_observed"])

def checked_path(root,rel):
    need(type(rel) is str and rel.startswith("Assets/") and "\\" not in rel and all(x not in ("",".","..") for x in rel.split("/")))
    p=root/rel
    need(p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)) and 0<p.stat().st_size<=128*1024**2)
    return p

def packet_oracle(root,input_digest):
    need(type(input_digest) is str and HASH.fullmatch(input_digest))
    pth=root/"input.json";need(pth.is_file() and 0<pth.stat().st_size<=1024**2 and sha(pth.read_bytes())==input_digest)
    p=load(pth);payload=root/"payload"
    need(p["schema"]==1 and 1<=p["depth"]<=256 and p["retained_documents"]==2*p["depth"]+2)
    files=p["files"];need(8<=len(files)<=128 and len({f["path"].casefold() for f in files})==len(files))
    observed={};total=0
    for f in files:
        path=checked_path(payload,f["path"]);total+=path.stat().st_size;need(total<=MAX_BUNDLE and sha(path.read_bytes())==f["sha256"])
        observed[f["path"]]=path
    need({x.relative_to(payload).as_posix() for x in payload.rglob("*") if x.is_file()}==set(observed))
    for k in ("scene","mesh","material","shader"):need(p[k] in observed and p[k]+".meta" in observed)
    d=hier.SceneDocs(observed[p["scene"]].read_bytes())
    ids=lambda k:[i for i,row in d.rows.items() if row[0]==k]
    rr=ids(23);ff=ids(33);need(len(rr)==len(ff)==1 and len(d.rows)==p["retained_documents"])
    c,strip,lo,hi=d.rows[rr[0]];need(not strip)
    body=active.strict_mapping(d.text[lo:hi]);need(set(body)=={"MeshRenderer"})
    go=hier.local_id(body["MeshRenderer"]["m_GameObject"])
    exp=d.ancestry(go,rr[0],ff[0]);need(exp["layer"]==p["layer"] and len(exp["chain"])==p["depth"] and all(a for a,_ in exp["chain"]))
    chain=[z for _,z in exp["chain"]];world=hier.draw.world([(True,"",z) for z in chain]);need(world==p["world"])
    mesh=geo.export_geometry(observed[p["mesh"]],p["mesh_id"])
    need(mesh["vertex_count"]==p["vertex_count"] and len(mesh["submesh_ranges"])==1 and mesh["submesh_ranges"][0][1]==p["index_count"])
    fid,mat=active.tx.selective.material_body(observed[p["material"]].read_bytes());need(fid==p["material_id"])
    need(stage.slot_packet(mat,p["material_guid"])==p["slots"])
    shader=active.joint.resources.prior.exported_shader_identity(observed[p["shader"]].read_text(encoding="utf-8-sig"))
    return dict(packet=p,mesh=mesh,chain=chain,numeric=numeric_values(mat,exported=True),keywords=graph.keywords(mat),shader_name=shader)

def local_object(owner,p,classes,*,nullable=False):
    f,i=binary.signed_pptr(p);need(f==0)
    if i==0:need(nullable);return None
    o=owner.assets_file.objects.get(i);need(o is not None and o.type.name in classes);return o

def hierarchy(res,mr,mf,objects,oracle):
    rd=mr.read_typetree();fd=mf.read_typetree()
    go=local_object(mr,rd["m_GameObject"],{"GameObject"})
    need(binary.objkey(go)==binary.objkey(local_object(mf,fd["m_GameObject"],{"GameObject"})) and rd["m_Enabled"] in (True,1))
    layer=go.read_typetree()["m_Layer"];chain=[];seen=set();seen_go=set();child=None
    while go is not None:
        g=go.read_typetree();key=binary.objkey(go);need(key not in seen_go and g["m_IsActive"] in (True,1));seen_go.add(key)
        cs=[local_object(go,p["component"],{"Transform","RectTransform","MeshRenderer","MeshFilter"}) for p in g["m_Component"]]
        ts=[o for o in cs if o.type.name in ("Transform","RectTransform")]
        need(len(ts)==1 and len({binary.objkey(x) for x in cs})==len(cs))
        if not chain:need(len(cs)==3 and {binary.objkey(x) for x in cs if x not in ts}=={binary.objkey(mr),binary.objkey(mf)})
        else:need(len(cs)==1)
        t=ts[0];k=binary.objkey(t);need(k not in seen and len(chain)<256);seen.add(k);d=t.read_typetree()
        need(binary.objkey(local_object(t,d["m_GameObject"],{"GameObject"}))==key)
        kids=[binary.objkey(local_object(t,x,{"Transform","RectTransform"})) for x in d["m_Children"]]
        need(kids==([] if child is None else [child]))
        chain.append(hier.local_trs(d));child=k
        father=local_object(t,d["m_Father"],{"Transform","RectTransform"},nullable=True)
        go=None if father is None else local_object(father,father.read_typetree()["m_GameObject"],{"GameObject"})
    need(len(chain)==oracle["packet"]["depth"] and layer==oracle["packet"]["layer"] and chain==oracle["chain"])
    need({binary.objkey(x) for x in objects if x.type.name=="GameObject"}==seen_go)
    need({binary.objkey(x) for x in objects if x.type.name in ("Transform","RectTransform")}==seen)
    need(hier.draw.world([(True,"",v) for v in chain])==oracle["packet"]["world"])
    return chain

def textures(res,mat,tree,want):
    slots=binary.bundle_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
    expected={v["name"]:v for v in want};need(len(expected)==len(want) and set(slots)==set(expected))
    sig={};target_by_source={};source_by_target={};partition={}
    for name,(pp,uv) in slots.items():
        e=expected[name];need(binary.uv_bits(uv)==binary.uv_bits(e["scale"]+e["offset"]))
        tex=res.ptr(mat,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
        if not e["file_id"]:need(tex is None);partition[name]=None;continue
        need(tex is not None)
        sk=(e["guid"],e["file_id"]);tk=binary.objkey(tex)
        need(target_by_source.get(sk,tk)==tk and source_by_target.get(tk,sk)==sk)
        target_by_source[sk]=tk;source_by_target[tk]=sk;partition[name]=sk
        if sk not in sig:
            t=tex.read_typetree(check_read=False)
            settings={k:t[k] for k in ("m_TextureSettings","m_ColorSpace","m_LightmapFormat","m_IsReadable","m_StreamingMipmaps","m_StreamingMipmapsPriority") if k in t}
            sig[sk]=(binary.texture_sig(tex),json.dumps(settings,sort_keys=True,separators=(",",":")))
    need(1<=len(sig)<=41 and len(sig)==len(target_by_source)==len(source_by_target))
    return sig,partition

def state_signature(tree,fields):
    # Preserve missing-vs-present fields, including separate valid/invalid
    # keyword lists, not just their union. No object IDs enter this signature.
    return json.dumps({k:tree[k] for k in fields if k in tree},sort_keys=True,separators=(",",":"),allow_nan=False)

MATERIAL_STATE=("m_ValidKeywords","m_InvalidKeywords","m_ShaderKeywords","m_LightmapFlags","m_EnableInstancingVariants",
    "m_DoubleSidedGI","m_CustomRenderQueue","stringTagMap","disabledShaderPasses","m_BuildTextureStacks")
RENDERER_STATE=("m_Enabled","m_CastShadows","m_ReceiveShadows","m_DynamicOccludee","m_StaticShadowCaster","m_MotionVectors",
    "m_LightProbeUsage","m_ReflectionProbeUsage","m_RayTracingMode","m_RayTraceProcedural","m_RenderingLayerMask",
    "m_RendererPriority","m_LightmapIndex","m_LightmapIndexDynamic","m_LightmapTilingOffset","m_LightmapTilingOffsetDynamic",
    "m_StaticBatchInfo","m_SortingLayerID","m_SortingLayer","m_SortingOrder","m_AdditionalVertexStreams","m_EnlightenVertexStream")
def candidate_layout(expected,actual):
    # Editor-selected pass count is not target topology. Independently verify
    # the actual target's exact envelope and states except the established
    # compiler-assigned gpuProgramID field.
    packed=routes.router.layout.packed
    need(len(expected["properties"])==len(actual["properties"])==16 and packed(expected["properties"])==packed(actual["properties"]))
    need(set(expected)==set(actual) and packed({k:v for k,v in expected.items() if k not in ("properties","subshaders")})==
        packed({k:v for k,v in actual.items() if k not in ("properties","subshaders")}))
    es,ac=expected["subshaders"],actual["subshaders"];need(len(es)==len(ac)==1)
    x,y=es[0],ac[0];need(packed({k:v for k,v in x.items() if k!="passes"})==packed({k:v for k,v in y.items() if k!="passes"}))
    need(len(x["passes"])==len(y["passes"])==4)
    for a,b in zip(x["passes"],y["passes"],strict=True):
        need(a["type"]==b["type"] and packed({k:v for k,v in a["state"].items() if k!="gpuProgramID"})==
            packed({k:v for k,v in b["state"].items() if k!="gpuProgramID"}))
    return True

def inspect_arm(path,digest,oracle,name,*,route_packet=None,reference_catalog=None,decoder=None,progress=None):
    progress={} if progress is None else progress
    progress['check']='bundle_digest_and_scene_container'
    import UnityPy
    need(name in NAMES and type(digest) is str and HASH.fullmatch(digest) and path.is_file() and not path.is_symlink())
    raw=path.read_bytes();need(0<len(raw)<=MAX_BUNDLE and sha(raw)==digest)
    objects=list(UnityPy.load(raw).objects);need(0<len(objects)<=5000)
    res=binary.Resolver(objects);p=oracle["packet"]
    containers=[row[0] if isinstance(row,(tuple,list)) else row.get("first",row.get("m_First")) for x in objects if x.type.name=="AssetBundle" for row in x.read_typetree().get("m_Container",[])]
    need(any(type(x) is str and x.casefold()==p["scene"].casefold() for x in containers))
    rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"]
    need(len(rr)==len(ff)==1)
    progress["check"]="binary_hierarchy"
    mr,mf=rr[0],ff[0];chain=hierarchy(res,mr,mf,objects,oracle)
    rd=mr.read_typetree();fd=mf.read_typetree()
    progress["check"]="binary_mesh_geometry"
    mesh=res.ptr(mf,fd["m_Mesh"],"Mesh");actual=binary.mesh_geometry(mesh);diff,zeros=geo.compare_geometry(oracle["mesh"],actual)
    progress.update(geometry_differing_fields=sorted(diff),bind_pose_signed_zero_components=zeros)
    need(not diff and zeros==0 and actual==oracle["mesh"])
    progress["check"]="binary_material_values"
    need(len(rd["m_Materials"])==1);mat=res.ptr(mr,rd["m_Materials"][0],"Material");t=mat.read_typetree()
    numeric=numeric_values(t,exported=False);keywords=graph.keywords(t)
    need(numeric==oracle["numeric"] and keywords==oracle["keywords"])
    progress["check"]="binary_texture_slots_and_payload"
    sig,partition=textures(res,mat,t,p["slots"])
    progress["check"]="binary_shader_catalog"
    s=res.ptr(mat,t["m_Shader"],"Shader");tree=s.read_typetree();parsed=tree["m_ParsedForm"];sn=parsed["m_Name"]
    need(list(tree["platforms"])==[18])
    count=sum(len(x["m_Passes"]) for x in parsed["m_SubShaders"])
    if name=="B":
        need(route_packet is not None and reference_catalog is not None and decoder is not None and sn==route_packet["name"] and count==4)
        progress["check"]="binary_candidate_target_layout"
        need(candidate_layout(route_packet["expected"],routes.router.layout.layout_snapshot(parsed)))
        progress["candidate_pass_states_exact_except_program_id"]=4
        progress["check"]="binary_shader_catalog"
        (platform,segment),=list(routes.router.decoded_platforms(tree));need(platform==18)
        catalog=routes.actual_catalog(route_packet,parsed,routes.router.records(segment),decoder)
        routes.compare_catalogs(route_packet,reference_catalog,catalog)
    else:
        need(sn==oracle["shader_name"] and count==1)
    progress["check"]="complete"
    return dict(name=name,mesh=actual,chain=chain,numeric=numeric,keywords=keywords,texture_signatures=sig,texture_partition=partition,
        material_render_state=state_signature(t,MATERIAL_STATE),renderer_state=state_signature(rd,RENDERER_STATE),
        shader=(sn,count,sha(s.get_raw_data())),candidate_catalog_exact=name=="B",geometry_exact=True,all_packet_checks_exact=True)

def compare_arms(arms):
    need(type(arms) is list and tuple(x["name"] for x in arms)==NAMES)
    a,b,c=arms;fields=("mesh","chain","numeric","keywords","texture_signatures","texture_partition","material_render_state","renderer_state")
    need(all(x["geometry_exact"] is True and x["all_packet_checks_exact"] is True for x in arms))
    need(a["candidate_catalog_exact"] is False and b["candidate_catalog_exact"] is True and c["candidate_catalog_exact"] is False)
    need(a["shader"]==c["shader"] and a["shader"]!=b["shader"] and a["shader"][1]==1 and b["shader"][1]==4)
    need(all(a[k]==b[k]==c[k] for k in fields))
    return dict(rollback_serialized_shader_exact=True,mesh_geometry_exact_across_arms=True,hierarchy_exact_across_arms=True,
        numeric_material_and_saved_keywords_exact_across_arms=True,texture_payload_sampler_and_slot_partition_exact_across_arms=True,
        candidate_catalog_exact=True,checked_renderer_and_material_state_exact=True,shader_binding_changed_only_in_checked_scope=True,full_scene_equivalence_verified=False,actual_guest_draw=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_target_layout_independent_of_program_id(self):
        import copy
        a=dict(name="candidate",properties=list(range(16)),fallback="",custom_editor="",subshaders=[dict(lod=0,tags={},passes=[dict(type=0,state=dict(m_LOD=0,gpuProgramID=i,other=i)) for i in range(4)])])
        b=copy.deepcopy(a);b["subshaders"][0]["passes"][0]["state"]["gpuProgramID"]=99
        self.assertTrue(candidate_layout(a,b))
        b["subshaders"][0]["passes"][0]["state"]["other"]=99
        with self.assertRaises(ValueError):candidate_layout(a,b)
        b=copy.deepcopy(a);b["subshaders"][0]["passes"]*=2
        with self.assertRaises(ValueError):candidate_layout(a,b)
    def fixture(self):
        base=dict(mesh=("mesh",),chain=("chain",),numeric={"float":1},keywords=frozenset(),texture_signatures={("g",1):("hash","settings")},texture_partition={"_MainTex":("g",1)},material_render_state="same-mat",renderer_state="same-renderer",geometry_exact=True,all_packet_checks_exact=True)
        return [dict(base,name=n,shader=("candidate",4,"b") if n=="B" else ("dummy",1,"a"),candidate_catalog_exact=n=="B") for n in NAMES]
    def test_aba_exact(self):self.assertTrue(compare_arms(self.fixture())["shader_binding_changed_only_in_checked_scope"])
    def test_all_nonshader_invariants_required(self):
        for k in ("mesh","chain","numeric","keywords","texture_signatures","texture_partition","material_render_state","renderer_state"):
            a=self.fixture();a[1][k]=None
            with self.assertRaises(ValueError):compare_arms(a)
    def test_rollback_and_catalog_required(self):
        a=self.fixture();a[2]["shader"]=("dummy",1,"changed")
        with self.assertRaises(ValueError):compare_arms(a)
        a=self.fixture();a[1]["candidate_catalog_exact"]=False
        with self.assertRaises(ValueError):compare_arms(a)
    def test_no_geometry_relaxation(self):
        a=self.fixture();a[1]["geometry_exact"]=False
        with self.assertRaises(ValueError):compare_arms(a)
    def test_separate_keyword_classes(self):
        a={"m_ValidKeywords":["K"],"m_InvalidKeywords":[]};b={"m_ValidKeywords":[],"m_InvalidKeywords":["K"]}
        self.assertEqual(graph.keywords(a),graph.keywords(b))
        self.assertNotEqual(state_signature(a,MATERIAL_STATE),state_signature(b,MATERIAL_STATE))
    def test_private_path(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets").mkdir();(p/"Assets/file").write_bytes(b"x")
            self.assertEqual(checked_path(p,"Assets/file"),p/"Assets/file")
            for s in ("Assets/../file","Assets//file","Assets/./file","Assets\\file","/Assets/file"):
                with self.assertRaises(ValueError):checked_path(p,s)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=dict(status="AUTHORED_WM02_ACTIVE_BUNDLE_ABA_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",
        controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_packet_decoded=False,actual_bundle_decoded=False,
        actual_guest_draw=False,original_payload_exported=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_ACTIVE_BUNDLE_ABA_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2

if __name__=="__main__":raise SystemExit(main())

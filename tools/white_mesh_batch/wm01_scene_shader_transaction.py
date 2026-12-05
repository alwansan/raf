"""Same-run recovered source shader, then private scene material-pointer A/B/A.
The candidate was separately compiled/verified for Android Vulkan. A persistent
YAML pointer in a disposable export is not a Unity import or game draw proof.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_scene_export_join as join
from tools.white_mesh_batch import wm01_integrated_original_routes as ir
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import additive_native as inventory
from tools.white_mesh_batch import array_flipbook_repair as replacement
from tools.gt_top_resource_closure import probe as resources
from tools.gt_top_original_renderer import probe as graph
from tools.gt_shader_fanout import audit as fanout
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS,meta_identity
import yaml

P=ir.P
def need(x):
    if not x:raise ValueError("scene_shader_transaction_contract")
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text())
def history():
    join.history();join.redirect_history();join.closure_history()
    a=load(Path("clients/WHITE_MESH/actual-47520863696.json"));q=a["observation"]
    need(a["run_id"]==47520863696 and a["job_id"]==145676701061 and a["head_sha"]=="50b57b2650c628415b10bfca8914d2846686697d" and a["conclusion"]=="failure")
    need(q["status"]=="PARTIAL_SOURCE_EXPORT_IDENTITY_JOIN" and q["texture_export_closure_verified"] is True and q["final_export_input_rehashed"] is True and q["final_export_input_files"]==20 and q["source_owners_rehashed"] is True and q["mesh_geometry_exact"] is True and q["ordered_material_edges_exact"]==3)
    h=q["exported_hierarchy_observation"];need(h["depth_exact"] is True and h["layer_exact"] is True and h["world_matrix_within_tolerance"] is True and h["local_trs_vectors_exact"]==12 and h["local_trs_vectors_expected"]==15 and h["exported_world_transform_verified"] is False)
    need(q["full_physical_identity_gate"] is False and q["shader_trace_classifications"][1]["classification"]=="engine_redirect")

def config(manifest,out,run,**extra):
    return SimpleNamespace(manifest=manifest,out=out,run_id=run,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False,**extra)

def shader_identity(paths,rows,materials,shader):
    import UnityPy
    from scripts.w1_probe_original_shader_links import resolve_pointer
    row=closure.select_multi(rows,materials);refs=[tuple(k) for k in row["material_refs"]]
    need(len(refs)==3)
    cache={}
    def f(n):
        if n not in cache:cache[n]=UnityPy.load(str(paths[n])).file
        return cache[n]
    keys=[]
    for n,i in refs:
        obj=f(n).objects[i];need(obj.type.name=="Material")
        keys.append(resolve_pointer(n,[x.path for x in f(n).externals],obj.read_typetree()["m_Shader"]))
    need(keys[0]==shader and keys[1]==keys[2]!=shader)
    n,i=keys[1];obj=f(n).objects[i];need(obj.type.name=="Shader")
    return dict(owner=n,path_id=i,raw_sha256=sha(obj.get_raw_data()))

def stage(manifest,out,run):
    history();ir.history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) and not ir.base.PROJECT.exists())
    a=config(manifest,out,run)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            def capture(a,root,paths,records,rows,materials,shader,private):
                ident=shader_identity(paths,rows,materials,shader)
                domain.observe(a,root,paths,records,rows,materials,shader,private,program_hook=ir.hook)
                raw=(P/"candidate.shader").read_bytes()
                (P/"source-binding-private.json").write_text(json.dumps(dict(run_id=run,source=ident,candidate_sha256=sha(raw)),sort_keys=True)+"\n")
            domain.direct.run(a,o,multi_geometry_hook=capture)
            need(o["source_owners_rehashed"] is True and o["integrated_domain_ready"] is True)
            packet=P/"input.json";d=load(packet);d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            need(load(P/"source-binding-private.json")["candidate_sha256"]==d["sha256"])
            o.update(status="PREPARED_INTEGRATED_ORIGINAL_ROUTES",private_source_binding_prepared=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_INTEGRATED_ORIGINAL_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_INTEGRATED_ORIGINAL_ROUTES" else 2

def candidate_gate(root,verify,run,source):
    q=load(verify);p=load(root/"input.json");r=load(root/"build.json");b=load(root/"source-binding-private.json")
    raw=(root/"candidate.shader").read_bytes()
    need(q["status"]=="OBSERVED_INTEGRATED_ORIGINAL_ROUTES" and q["decoded_pairs"]==q["source_named_graph_exact_pairs"]==q["source_compatible_pairs"]==524 and q["source_exact_io_pairs"]==484 and q["properties_exact"] is True and q["bundle_built"] is True)
    need(r["run_id"]==p["run_id"]==b["run_id"]==run and r["input_sha256"]==sha((root/"input.json").read_bytes()) and (root/"editor-output-private").read_text().strip()==run and (root/"editor-exit-code").read_text().strip()=="0")
    need(b["source"]==source and 0<len(raw)<=128*1024**2 and sha(raw)==p["sha256"]==b["candidate_sha256"] and exported_shader_identity(raw.decode("utf8"))==p["name"]=="Hidden/WM01/IntegratedOriginalRoutes")
    return raw

def material_doc(raw,fid):
    t=raw.decode("utf-8-sig").replace("\r\n","\n")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",t))
    need(len(heads)==1)
    h=fanout.HEAD.fullmatch(heads[0].group());need(h is not None and int(h[1])==21 and fanout.integer(h[2])==fid and not h[3])
    d=yaml.load(t[heads[0].end():],Loader=fanout.UniqueLoader)
    need(type(d) is dict and set(d)=={"Material"} and type(d["Material"]) is dict)
    return d["Material"]

def patch(raw,fid,old,guid,owner):
    before=material_doc(raw,fid)
    need(join.compare_pointer(before["m_Shader"],owner,old)=="exact_engine_reference")
    # A single real serialized top-level m_Shader field; retain every other byte.
    matches=list(re.finditer(rb"(?m)^  m_Shader:[ \t]*\{[^\r\n]*\}[ \t]*(?=\r?$)",raw))
    need(len(matches)==1)
    m=matches[0]
    line=("  m_Shader: {fileID: 4800000, guid: "+guid+", type: 3}").encode()
    after=raw[:m.start()]+line+raw[m.end():]
    d=material_doc(after,fid)
    need(join.compare_pointer(d["m_Shader"],owner,(4800000,guid,"3"))=="exact_physical_reference")
    need({k:v for k,v in before.items() if k!="m_Shader"}=={k:v for k,v in d.items() if k!="m_Shader"})
    need(after[:m.start()]==raw[:m.start()] and after[m.start()+len(line):]==raw[m.end():])
    return after

def meta(guid):
    return ("fileFormatVersion: 2\nguid: "+guid+"\nShaderImporter:\n  externalObjects: {}\n  defaultTextures: []\n  nonModifiableTextures: []\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()

def asset_delta(before,after,changed,added):
    f,d=before;g,e=after
    need(d==e and set(g)==set(f)|set(added) and not set(added)&set(f) and set(changed)<=set(f))
    need({k for k in f if f[k]!=g[k]}==set(changed))

def apply(project,root,raw,source,materials_export,ix,traced,shaders,out):
    need(len(materials_export)==3 and all(k is not None for k in materials_export) and len(set(materials_export))==3 and shaders[1]==shaders[2]!=shaders[0])
    old=traced((48,*shaders[1]));need(old is not None and old[2]=="0")
    guid=sha(("wm01-scene-candidate-v1:"+source["raw_sha256"]+":"+sha(raw)).encode())[:32]
    need(guid not in RESERVED_META_GUIDS and not resources.file_index(project,{guid}))
    before=inventory.inventory(project)
    changes={};saved={};paths={}
    for slot in (1,2):
        g,fid=materials_export[slot];p=ix[g][0];need(p.suffix.lower()==".mat" and p.is_file() and not p.is_symlink() and p.stat().st_size<=4*1024**2)
        rel=p.relative_to(project).as_posix();need(rel not in changes and ix[g][1] and meta_identity(ix[g][1])==(g,False))
        saved[rel]=p.read_bytes();changes[rel]=patch(saved[rel],fid,old,guid,g);paths[rel]=p
    need(len(changes)==2)
    shader=project/"Assets/Wm01RecoveredSceneCandidate.shader";mp=shader.with_name(shader.name+".meta")
    additions={p.relative_to(project).as_posix():data for p,data in ((shader,raw),(mp,meta(guid)))}
    occupied={x.casefold() for x in (*before[0],*before[1])};need(all(k.casefold() not in occupied for k in additions))
    backup=root/"scene-transaction-backup";backup.mkdir(mode=0o700)
    for i,k in enumerate(changes):
        (backup/f"a{i}").write_bytes(saved[k]);(backup/f"b{i}").write_bytes(changes[k])
    changed=[];created=[]
    try:
        for rel,data in additions.items():
            p=project/rel
            with p.open("xb") as f:created.append(rel);f.write(data)
            need(p.read_bytes()==data)
        for i,rel in enumerate(changes):
            p=paths[rel];need(p.read_bytes()==saved[rel]);replacement.replace_exact(p,backup/f"b{i}");changed.append((i,rel));need(p.read_bytes()==changes[rel])
        after=inventory.inventory(project);asset_delta(before,after,changes,additions)
        q=resources.file_index(project,{guid});need(set(q)=={guid} and q[guid][0]==shader and shader.read_bytes()==raw and meta_identity(q[guid][1])==(guid,False) and "ShaderImporter:" in q[guid][1])
        for slot in (1,2):
            g,fid=materials_export[slot];p=ix[g][0];d=material_doc(p.read_bytes(),fid)
            need(join.compare_pointer(d["m_Shader"],g,(4800000,guid,"3"))=="exact_physical_reference")
        out.update(candidate_source_identity_exact=True,candidate_android_compile_verified=True,persistent_material_pointer_changes=2,added_shader_asset_and_meta=2,protected_existing_asset_files=len(before[0])-2,unrelated_asset_inventory_exact=True,material_nonshader_bytes_exact=True,slot0_material_unchanged=True,candidate_target_metadata_exact=True)
    finally:
        for i,rel in reversed(changed):
            p=paths[rel];need(p.read_bytes()==changes[rel]);replacement.replace_exact(p,backup/f"a{i}")
        for rel in reversed(created):
            p=project/rel;need(p.read_bytes()==additions[rel]);p.unlink()
        need(inventory.inventory(project)==before)
        out["complete_asset_rollback_exact"]=True
    need(out.get("persistent_material_pointer_changes")==2 and out["complete_asset_rollback_exact"])

def execute(a):
    history()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_payload_exported=False,original_scene_identity_verified=False,production_modified=False,XAPK=False,unity_scene_import_verified=False)
    try:
        cfg=config(a.manifest,a.out,a.run_id,tool=a.tool)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            private={}
            def capture(*args):
                def hook(project,root,paths,rows,materials,shader,materials_export,ix,traced,shaders,report):
                    need(report["texture_export_closure_verified"] is True and report["mesh_geometry_exact"] is True and report["ordered_material_edges_exact"]==3 and report["full_physical_identity_gate"] is False)
                    need([x["actual_shader_reference"] for x in report["material_shader_reference_results"]]==["exact_physical_reference","exact_engine_reference","exact_engine_reference"] and all(x["source_shader_trace_exact"] and x["material_shader_trace_pointer_exact"] for x in report["material_shader_reference_results"]))
                    source=shader_identity(paths,rows,materials,shader)
                    raw=candidate_gate(a.candidate,a.verify,a.run_id,source)
                    apply(project,root,raw,source,materials_export,ix,traced,shaders,report)
                join.capture(*args[:-1],o,transaction_hook=hook)
            domain.direct.run(cfg,private,multi_geometry_hook=capture)
            need(private["source_owners_rehashed"] is True and o["final_export_input_rehashed"] is True and o["complete_asset_rollback_exact"] is True and o["persistent_material_pointer_changes"]==2)
        o.update(status="OBSERVED_PRIVATE_SCENE_SHADER_POINTER_ABA",phase="complete",source_owners_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="scene_shader_transaction_contract" if str(e)=="scene_shader_transaction_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCENE_SHADER_TRANSACTION "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_PRIVATE_SCENE_SHADER_POINTER_ABA" else 2

class Controls(unittest.TestCase):
    def fixture(self):
        old=(48,"0000000000000000f000000000000000","0")
        raw=("%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_Name: fixture\n  m_Shader: {fileID: 48, guid: "+old[1]+", type: 0}\n  m_SavedProperties: {m_Floats: []}\n").encode()
        return raw,old
    def test_patch(self):
        raw,old=self.fixture();q=patch(raw,2100000,old,"1"*32,"2"*32)
        self.assertEqual(material_doc(q,2100000)["m_Shader"],dict(fileID="4800000",guid="1"*32,type="3"))
    def test_wrong_pointer(self):
        raw,old=self.fixture()
        with self.assertRaises(ValueError):patch(raw,2100000,(49,old[1],"0"),"1"*32,"2"*32)
    def test_wrong_document(self):
        raw,old=self.fixture()
        with self.assertRaises(ValueError):patch(raw,2100001,old,"1"*32,"2"*32)
    def test_inventory(self):
        a=({"a":1,"b":2},{"Assets"});b=({"a":3,"b":2,"c":4},{"Assets"})
        asset_delta(a,b,{"a"},{"c"})
        with self.assertRaises(ValueError):asset_delta(a,({"a":3,"b":9,"c":4},{"Assets"}),{"a"},{"c"})
    def test_history(self):history()
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","transaction"));p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True)
    for n in ("tool","candidate","verify"):p.add_argument("--"+n,type=Path)
    a=p.parse_args();return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else execute(a)
if __name__=="__main__":raise SystemExit(main())

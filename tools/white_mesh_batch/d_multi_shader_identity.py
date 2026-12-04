"""Resolve the two unrelated D Material->Shader edges including non-exportable
engine redirects. Never treat a built-in reference as a loose asset or use a
name-only shader substitution. Authenticate original canonical resource bytes
only in a disposable source directory, outside the actual export.
"""
import argparse,contextlib,json,subprocess,tempfile
from pathlib import Path
from collections import Counter,defaultdict
from tools.white_mesh_batch import d_multi_dependency as prior
from scripts.w1_stage_zip2_owners import PINS
from scripts.w1_audit_export_material_shaders import ENGINE
from scripts.verify_export_lineage import identity,pointer
from scripts.w1_verify_engine_export import exact_table
d=prior.d;old=d.old;graph=d.graph;probe=d.probe;need=d.need
HISTORY=Path("clients/WHITE_MESH/actual-47246888882.json")
STATUS="OBSERVED_WM01_D_MULTI_SHADER_IDENTITY"
CANONICAL={Path(k).name:(k,v) for k,v in PINS.items() if "/Resources/" in k}
GUID_BY_KIND={v:k for k,v in ENGINE.items()}
KIND={"unity default resources":"default","unity_builtin_extra":"extra"}
SAFE=set(prior.SAFE)|{"multi_engine_redirect_history","multi_engine_table_identity","multi_engine_table_population","multi_shader_history","multi_shader_population","multi_shader_same_instance","multi_shader_source_inventory","multi_shader_canonical_pin","multi_shader_sparse_stage","multi_shader_source_shape","multi_shader_trace_shape","multi_shader_actual_shape"}

def history():
    prior.history();h=old.load(HISTORY);r=h["multi"];rows=r["unrelated_material_observations"]
    need(h["run"]==47246888882 and h["job"]==144752313174 and h["head"]=="78b48ccf2b7453366209e30d4de4ad2dfbe8454e"
         and h["conclusion"]=="success" and r["status"]==prior.STATUS and r["exact_original_ordered_material_edges"]==3 and r["ordered_slot_submesh_contract"]=="ADMITTED"
         and r["source_submesh_count"]==3 and r["missing_dependency_files"]==0 and r["source_dependency_census"]=={"source_stream_staged":5}
         and len(rows)==2 and all(x["shader_observation"]=="source_shader_trace_missing_or_ambiguous" and x["numeric_values_exact"] and x["saved_keywords_exact"] for x in rows),"multi_shader_history")

def engine_history():
    h=old.load(Path("clients/WHITE_MESH/actual-47250855676.json"));r=h["shader"]
    need(h["run"]==47250855676 and h["job"]==144765892814 and h["head"]=="b76a05441c1e02291c15e8e4d4f9f9cb5553e206" and h["conclusion"]=="success"
         and r["status"]==STATUS and r["exact_source_material_shader_trace_count"]==2 and r["canonical_source_bytes"]==936628
         and r["shader_identity_status_counts"]=={"canonical_shader_object_unproved":2} and all(x["source_object_authenticated"] and x["trace_observation"]=="exact_engine_redirect_trace" and x["source_owner_kind"]=="serialized_game_owner" for x in r["unrelated_shader_observations"]),"multi_engine_redirect_history")

def table_match(key,actual,table):
    if actual[1] not in ENGINE or actual[2]!="0":return "engine_pointer_invalid"
    choices=table.get(key,[])
    if not choices:return "engine_parsed_key_missing"
    if len(choices)!=1:return "engine_parsed_key_ambiguous"
    return "exact_engine_database_key_and_pointer" if choices[0]==(ENGINE[actual[1]],actual[0]) else "engine_parsed_key_pointer_drift"

def actual_pointer(p):
    need(type(p) is dict and set(p)=={"fileID","guid","type"},"multi_shader_actual_shape")
    fid=d.fanout.integer(p["fileID"]);kind=d.fanout.integer(p["type"]);g=p["guid"]
    need(type(g) is str and d.fanout.GUID.fullmatch(g) and fid!=0,"multi_shader_actual_shape")
    return fid,g.lower(),str(kind)

def trace_edge(w,k,mk,source,actual):
    mats=[r for r in w["objects"] if r["class_id"]==21 and r["exportable"] and identity(r["source"])==k]
    if len(mats)!=1:return "material_trace_ambiguous",None
    m=mats[0];p=pointer(m["export"])
    if (p[1],p[0])!=mk or identity(m["shader_source"])!=source:return "material_source_shader_trace_drift",None
    if pointer(m["shader_export"])!=actual:return "material_shader_export_trace_drift",None
    rows=[r for r in w["objects"] if r["class_id"]==48 and identity(r["source"])==source]
    if len(rows)!=1:return "shader_trace_missing" if not rows else "shader_trace_ambiguous",None
    r=rows[0]
    if pointer(r["export"])!=actual:return "shader_export_trace_drift",None
    if actual[1] in ENGINE:
        if actual[2]!="0" or r["exportable"] is not False:return "engine_redirect_schema_drift",None
        return "exact_engine_redirect_trace",r
    if actual[2] not in ("2","3") or r["exportable"] is not True:return "nonengine_trace_schema_drift",None
    return "exact_loose_shader_trace",r

def canonical_paths(a,root,names):
    if not names:return {}
    rels=sorted(CANONICAL[n][0] for n in names)
    records=d.zip2.manifest(a.manifest.parent)
    need(all(tuple(records[x][1:])==PINS[x] for x in rels),"multi_shader_canonical_pin")
    patterns=["/Raft/"+r+("/*" if records[r][0]=="split" else "") for r in rels]
    try:
        cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv",*patterns],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
        need(cp.returncode==0,"multi_shader_sparse_stage")
        r=d.zip2.stage(a.manifest.parent,root,rels,byte_budget=8*1024**2)
        need(r["files_selected"]==len(rels) and r["file_sha256_and_size_verified"] and not r["git_lfs_used"],"multi_shader_canonical_pin")
    finally:
        cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
        need(cp.returncode==0,"multi_shader_sparse_stage")
    return {n:root/"Raft"/CANONICAL[n][0] for n in names}

def parsed_key(obj):
    need(obj is not None and obj.type.name=="Shader","multi_shader_source_shape")
    t=obj.read_typetree();p=t.get("m_ParsedForm")
    need(type(p) is dict and type(p.get("m_Name")) is str and p["m_Name"] and type(p["m_PropInfo"]["m_Props"]) is list,"multi_shader_source_shape")
    props=tuple(x["m_Name"] for x in p["m_PropInfo"]["m_Props"])
    need(all(type(x) is str and x for x in props) and len(props)==len(set(props)),"multi_shader_source_shape")
    return p["m_Name"],props

def observe(a,src,source,actual,trace,canonical,table):
    row=dict(trace_observation=trace,source_owner_kind="canonical_engine" if source[0] in CANONICAL else "serialized_game_owner",
             export_pointer_kind="engine" if actual[1] in ENGINE else "loose_or_other",
             source_object_authenticated=False,canonical_object_authenticated=False,canonical_pointer_exact=False,parsed_identity_exact=False,
             original_program_equivalence_verified=False,android_engine_program_verified=False)
    try:
        if source[0] in CANONICAL:
            obj=canonical[source[0]].objects.get(source[1]);key=parsed_key(obj)
        else:
            obj=src.obj(source,"Shader");key=parsed_key(obj)
        row["source_object_authenticated"]=True
    except Exception:
        row["source_object_status"]="source_shader_object_unproved";return row
    if trace=="exact_engine_redirect_trace":
        row["engine_database_identity"]=table_match(key,actual,table)
        try:
            names=[n for n,k in KIND.items() if k==ENGINE[actual[1]]]
            need(len(names)==1,"multi_shader_source_shape")
            name=names[0];obj=canonical[name].objects.get(actual[0])
            ref=parsed_key(obj);row["canonical_object_authenticated"]=True
            row["canonical_pointer_exact"]=source==(name,actual[0])
            row["parsed_identity_exact"]=key==ref
            row["identity_status"]="canonical_exact_source_pointer" if row["canonical_pointer_exact"] and row["parsed_identity_exact"] else "engine_redirect_source_parsed_key_match" if row["parsed_identity_exact"] else "engine_redirect_source_parsed_key_mismatch"
        except Exception:row["identity_status"]="canonical_shader_object_unproved"
    elif trace=="exact_loose_shader_trace":
        try:
            idx=probe.file_index(a.project,{actual[1]});p,meta=idx[actual[1]]
            from scripts.restore_builtin_shaders import exported_shader_identity
            raw=p.read_text(encoding="utf-8-sig")
            need(p.suffix==".shader" and actual[0]==4800000 and exported_shader_identity(raw)==key[0],"multi_shader_source_shape")
            row["identity_status"]="exact_source_loose_dummy" if "DummyShaderTextExporter" in raw else "exact_source_loose_non_dummy_unproved"
        except Exception:row["identity_status"]="loose_shader_target_unproved"
    else:row["identity_status"]="trace_unproved"
    return row

def run(a,out):
    history();engine_history();out["phase"]="engine_database_authentication"
    table=exact_table(old.load(a.engine_db),old.load(a.engine_reader))
    need(sum(map(len,table.values()))==196,"multi_engine_table_population")
    out["engine_database_exact_records"]=196;out["engine_database_pins_verified"]=True
    p=old.load(a.private/"d-plan.json");c=old.load(a.bundle_private/"wm01-stage.json")
    src=d.candidate.Frozen(a);before=d.large.stage_inventory(a,src);assets=d.batch.inventory.inventory(a.project)
    need(p["run_id"]==c["run_id"]==a.run_id and p["candidate_sha"]==c["shader_sha"]==d.imp.digest(a.bundle_private/"candidate.shader") and before==dict(p["before"],**p["additions"]),"multi_shader_source_inventory")
    q,refs,slot=prior.partition(p["selected"],{tuple(k) for k in p["materials"]})
    need(d.source_graph(src,q)==refs,"multi_shader_population")
    w,_,_,_=d.large.indexes(a);t=old.load(a.renderer_trace)
    need(t["schema_version"]==1 and t["export_instance"]==w["export_instance"]!=p["c_instance"],"multi_shader_same_instance")
    mat=[k for i,k in enumerate(refs) if i!=slot]
    mt=d.selected_trace(w,{(21,*k) for k in mat},w1=True,out=out,label="unrelated_material_trace")
    wanted=defaultdict(set)
    for g,f in mt.values():wanted[g].add(f)
    docs=graph.actual_docs(a.project,wanted)
    pending=[];names=set()
    for k in mat:
        mk=mt[(21,*k)];need(mk in docs and docs[mk][0]==21,"multi_shader_population")
        original=src.obj(k,"Material").read_typetree();source=src.resolve(k[0],original["m_Shader"]);need(source is not None,"multi_shader_source_shape")
        actual=actual_pointer(docs[mk][1]["m_Shader"])
        trace,_=trace_edge(w,k,mk,source,actual)
        if source[0] in CANONICAL:names.add(source[0])
        if actual[1] in ENGINE:names.update(n for n,k in KIND.items() if k==ENGINE[actual[1]])
        pending.append((source,actual,trace))
    with tempfile.TemporaryDirectory(prefix="wm01-engine-original-",dir=a.out.parent) as td:
        import UnityPy
        paths=canonical_paths(a,Path(td),names)
        canonical={n:UnityPy.load(str(path)).file for n,path in paths.items()}
        rows=[observe(a,src,s,x,tr,canonical,table) for s,x,tr in pending]
        canonical.clear()
    out.update(engine_database_identity_counts=dict(Counter(x.get("engine_database_identity","not_observed") for x in rows)),
               exact_engine_database_key_and_pointer_count=sum(x.get("engine_database_identity")=="exact_engine_database_key_and_pointer" for x in rows),
               unrelated_shader_observations=rows,canonical_source_providers=len(names),canonical_source_bytes=sum(CANONICAL[n][1][0] for n in names),
               exact_source_material_shader_trace_count=sum(x["trace_observation"] in ("exact_engine_redirect_trace","exact_loose_shader_trace") for x in rows),
               shader_identity_status_counts=dict(Counter(x.get("identity_status","unproved") for x in rows)),
               original_shader_program_equivalence_verified=False,unrelated_shader_executable_verified=False,unrelated_dependency_closure_verified=False)
    need(d.batch.inventory.inventory(a.project)==assets and d.large.stage_inventory(a,src)==before,"multi_shader_source_inventory")
    out.update(original_source_export_inventory_exact=True)
    need(out["exact_engine_database_key_and_pointer_count"]==2,"multi_engine_table_identity")
    out.update(status="OBSERVED_WM01_D_MULTI_ENGINE_DATABASE_IDENTITY",phase="complete")

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","renderer-trace","private","bundle-private","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--engine-db",type=Path,required=True);p.add_argument("--engine-reader",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.out.parent/"wm01-D-multi-shader-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_D_MULTI_SHADER "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="OBSERVED_WM01_D_MULTI_ENGINE_DATABASE_IDENTITY" else 2
if __name__=="__main__":raise SystemExit(main())

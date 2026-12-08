"""Recover the proven shader from the same full export after target admission.

Private source identities were measured in the bounded export and rehashed
before it was discarded. Recheck all five exact original materials and the
raw source shader in the authenticated full source, not a guessed shader name.
Do not replay any reduced-scene render or Unity bundle experiment.
"""
import argparse,json,os
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

def need(ok,code):
    if not ok:raise ValueError(code)
def read(p):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=65536,"private_plan_bound")
    return json.loads(p.read_text())

def run(a,o):
    import UnityPy
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from tools.white_mesh_batch import wm01_preserved_consumer_full_unity as full
    from tools.white_mesh_batch import wm01_fifth_route_evidence as evidence
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    need(all(p.resolve().is_relative_to(root) and not p.is_symlink() for p in (a.source,a.locator,a.join,a.destination,a.out)) and not a.destination.exists(),"private_runner_only")
    p=read(a.locator);j=read(a.join)
    need(p["run_id"]==j["run_id"]==a.run_id and j["status"]=="OBSERVED_CASE0_FULL_PROJECT_JOIN" and
         j["source_shader_sha"]==p["shader_sha"] and j["source_target_identity_exact"] is True,"joined_source_admission")
    rows=p["candidate_materials"];need(len(rows)==5 and len({tuple(x["key"]) for x in rows})==5 and rows[4]["key"]==p["material"],"five_material_identities")
    full.history();evidence.history()
    files={}
    def obj(key,kind):
        n,i=key;need(type(n) is str and Path(n).name==n and type(i) is int and i!=0,"source_identity")
        if n not in files:
            path=a.source/n;need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=1024**3,"source_owner_bound")
            files[n]=UnityPy.load(str(path)).file
        x=files[n].objects[i];need(x.type.name==kind,"source_kind");return x
    shader=tuple(p["shader"])
    sh=obj(shader,"Shader")
    need(sha256(sh.get_raw_data()).hexdigest()==p["shader_sha"],"source_shader_sha")
    measured=[]
    o["phase"]="five_material_source_rehash"
    for row in rows:
        k=tuple(row["key"]);m=obj(k,"Material")
        need(sha256(m.get_raw_data()).hexdigest()==row["sha256"] and tuple(row["shader"])==shader,"source_material_sha")
        d=m.read_typetree(check_read=False)
        need(resolve_pointer(k[0],[x.path for x in files[k[0]].externals],d["m_Shader"])==shader,"material_shader_binding")
        kw=tuple(sorted(full.routes.bridge.graph.keywords(d)))
        need(kw==tuple(row["keywords"]),"material_keywords")
        measured.append((k,shader,kw,True))
    o.update(source_shader_raw_exact=True,source_materials_raw_exact=5)
    o["phase"]="recover_joined_source_shader"
    private={};old=full.P
    def capture(*args):full.prepare(*args,private)
    try:
        full.P=a.destination
        q=full.routes.route_measure(SimpleNamespace(obj=obj),measured,program_hook=capture)
    finally:full.P=old
    need(q["source_pair_count"]==524 and q["source_saved_keyword_counts"]==[2,2,2,2,3] and
         q["source_export_saved_keyword_equality"]==[True]*5 and private.get("full_candidate_keys")==564,"candidate_domain")
    packet=a.destination/"input.json";data=json.loads(packet.read_text());raw=(a.destination/"candidate.shader").read_bytes()
    need(data["name"]=="Hidden/WM01/FifthFullDiagnostic" and sha256(raw).hexdigest()==data["sha256"],"candidate_digest")
    need(len(evidence.route_specs(data))==564,"candidate_route_specs")
    data.update(run_id=a.run_id,source_shader_sha=p["shader_sha"],source_rehash_gate_passed=True)
    packet.write_text(json.dumps(data,sort_keys=True)+"\n");packet.chmod(0o600)
    o.update(status="RECOVERED_JOINED_PRIVATE_CANDIDATE",phase="complete",candidate_keys=564,original_keys=524,added_keys=40,
             candidate_android_compiled=False,game_runtime=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("source","locator","join","destination","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="admission",run_id=a.run_id,game_runtime=False,original_payload_exported=False,production_modified=False,APK=False,XAPK=False)
    try:run(a,o)
    except Exception as e:
        allowed={"private_plan_bound","private_runner_only","joined_source_admission","five_material_identities","source_identity","source_owner_bound","source_kind","source_shader_sha","source_material_sha","material_shader_binding","material_keywords","candidate_domain","candidate_digest","candidate_route_specs"}
        o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in allowed else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("IN_GAME_JOINED_CANDIDATE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="RECOVERED_JOINED_PRIVATE_CANDIDATE" else 2

if __name__=="__main__":raise SystemExit(main())

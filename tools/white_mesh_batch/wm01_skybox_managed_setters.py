"""Exact skybox image setter census over manifest-authenticated managed IL.
No original managed code is executed or published. Static argument provenance
is bounded to direct strings, direct PropertyToID, and single readonly .cctor
field assignments; no claim about reachability, texture argument or execution.
"""
import argparse,contextlib,json,re,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_image_ownership as prev
from scripts import gt_zip2_payloads as zip2
from scripts.t3_spirv_interface_name_drift import read_reflection

need=prev.need
KINDS=("global_texture","global_numeric_or_other","material_texture","material_numeric_or_other","block_texture","block_numeric_or_other","command_texture","command_numeric_or_other")
MODES=("literal","direct_property_id","single_cctor_field")
BASE=("assemblies","methods_with_body","inputs_with_exact_literal","inputs_with_exact_property_id","inputs_with_exact_static_setter_argument","inputs_with_same_method_setter_literal_clue","candidate_static_id_fields","single_initializer_static_id_fields","exact_literal_sites","exact_property_id_sites","complete")
ALLOWED=set(BASE)|{p+k for k in KINDS for p in ("setter_sites_","same_method_literal_candidate_")}|{"exact_static_argument_"+k+"_"+m for k in KINDS for m in MODES}
def history():
    prev.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47627340616.json").read_text());q=r["observation"]
    need(r["run_id"]==47627340616 and r["job_id"]==146011705353 and r["head_sha"]=="6963fc049d104319987263fc26df64bad5b681a3" and r["conclusion"]=="success")
    need(q["all_scanned_owner_lanes_complete"] is q["source_owners_rehashed"] is True and q["used_images"]==5)
    need(q["scan"]["material_linked_behaviour_count"]==0 and all(x["counts"]["inputs_with_any_typed_candidate_edge"]==0 for x in q["used_image_candidate_groups"].values()))
    return q

def parse(s):
    out={}
    for line in s.splitlines():
        k,sep,v=line.partition("=");need(sep=="=" and k in ALLOWED and k not in out and re.fullmatch("[0-9]{1,9}",v) is not None);out[k]=int(v)
    need(out.get("complete")==1 and all(k in out for k in BASE[:8]))
    need(all(0<=out[k]<=5 for k in BASE[2:6]))
    return out

def invoke(exe,names,assemblies):
    p=subprocess.run(["mono",str(exe),str(names),*map(str,assemblies)],capture_output=True,text=True,timeout=300)
    need(p.returncode==0);return parse(p.stdout)

def select(records):
    # All original managed DLLs, including engine/system assemblies;
    # report total coverage, do not assume Assembly-CSharp is the only caller.
    rels=sorted(k for k in records if re.fullmatch(r"Raft_Data/Managed/[^/]+\.dll",k))
    need("Raft_Data/Managed/Assembly-CSharp.dll" in rels and 0<len(rels)<=160)
    need(all(records[k][0]=="plain" for k in rels) and sum(records[k][1] for k in rels)<=128*1024**2)
    return rels

def acquire(manifest,root):
    records=zip2.manifest(manifest.parent);rels=select(records)
    patterns=["/Raft/"+x for x in rels]
    def sparse(patterns):
        p=subprocess.run(["git","-C",str(manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv",*patterns],capture_output=True,timeout=300)
        need(p.returncode==0)
    try:
        sparse(patterns);q=zip2.stage(manifest.parent,root,rels,byte_budget=128*1024**2)
    finally:sparse([])
    need(q["files_selected"]==len(rels) and q["file_sha256_and_size_verified"] is True and q["git_lfs_used"] is False)
    paths=[root/"Raft"/k for k in rels]
    need(all(zip2.fingerprint(p)==tuple(records[k][1:]) for p,k in zip(paths,rels,strict=True)))
    return paths,q

def run(a,o):
    history();pair=prev.pair;combined=pair.compose.combined_pair;used={}
    def hook(task,dirs,bound,root,**kw):
        q=combined(task,dirs,bound,root,**kw)
        if q["accepted"]:
            r=read_reflection(root/"pair-0000"/"frag.spv")
            images={x["name"]:x["type"] for x in r.get("separate_images",[])}
            need(len(images)==5 and sorted(images.values())==["texture2D"]*3+["textureCube"]*2);used.update(images)
        return q
    pair.compose.combined_pair=hook
    try:proof={};pair.run(a,proof)
    finally:pair.compose.combined_pair=combined
    old=json.loads(Path("clients/WHITE_MESH/actual-47613308170.json").read_text())["observation"]
    need(len(used)==5 and all(proof[k]==old[k] for k in ("status","stage_census","pair_contract","offline_pair_census","source_owners_rehashed")))
    o["phase"]="managed_authentication"
    with tempfile.TemporaryDirectory(prefix="wm01-managed-private-",dir=a.out.parent) as d:
        root=Path(d);paths,q=acquire(a.manifest,root/"managed")
        names=root/"names.txt";names.write_text("\n".join(sorted(used))+"\n")
        o["phase"]="managed_il_census";result=invoke(a.exe,names,paths)
        need(result["assemblies"]==len(paths))
        records=zip2.manifest(a.manifest.parent)
        need(all(zip2.fingerprint(p)==tuple(records[str(p.relative_to(root/"managed"/"Raft"))][1:]) for p in paths))
        o.update(managed_files_authenticated=len(paths),managed_bytes_authenticated=q["original_bytes_verified"],managed_files_rehashed=True,il=result)
    o.update(status="OBSERVED_SKYBOX_MANAGED_STATIC_SETTERS",phase="complete",source_owners_rehashed=True,exact_original_pair_reproduced=True,
        original_managed_code_executed=False,original_texture_argument_verified=False,actual_global_setter_verified=False,black_sky_root_cause_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_MANAGED_SETTERS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_selection(self):
        p="Raft_Data/Managed/Assembly-CSharp.dll";self.assertEqual(select({p:("plain",100,"x")}),[p])
        with self.assertRaises(ValueError):select({p:("split",100,"x")})
    def test_reject_unbounded_output(self):
        with self.assertRaises(ValueError):parse("private_name=1\n")
        with self.assertRaises(ValueError):parse("complete=1\ncomplete=1\n")
if __name__=="__main__":raise SystemExit(main())

"""Source-derived numeric shader input census with exact managed setter argument
provenance. Keep names, type and method identities runner-private. No managed
execution, dynamic argument reconstruction or numeric-value claims.
"""
import argparse,base64,contextlib,json,re,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_managed_setters as managed
from tools.white_mesh_batch import wm01_skybox_black_inputs as black
from tools.white_mesh_batch import wm01_skybox_prefix_payload as payload
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts import gt_zip2_payloads as zip2

need=managed.need
VALUES={"unresolved","numeric_literal","instance_field","static_field","argument","local","constructed","method_result","null","other","unsupported_signature"}

def history():
    payload.history();black.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47635223036.json").read_text());q=r["observation"]
    need(r["run_id"]==47635223036 and r["conclusion"]=="success" and q["prefix_candidate_payloads_authenticated"] is True)
    return q
def b64(s):
    n=base64.b64decode(s,validate=True).decode("utf-8")
    need(0<len(n)<=4096 and not any(ord(c)<32 for c in n));return n
def parse(raw,targets):
    need(type(raw) is str and 0<len(raw)<=16*1024**2)
    events=[]
    for line in raw.splitlines():
        p=line.split("\t");need(len(p) in (2,7))
        name=b64(p[0]);kind=p[1];need(name in targets)
        if kind in ("literal","property_id"):
            need(len(p)==2);events.append((name,kind,None,None,None,None,None))
        else:
            need(kind=="setter" and len(p)==7 and p[2] in managed.KINDS and p[3] in managed.MODES and p[4] in VALUES)
            events.append((name,kind,p[2],p[3],p[4],b64(p[5]),b64(p[6])))
    need(len(events)<=50000)
    return events
def summarize(names,events,images):
    tex=[r for r in events if r[0] in images and r[1]=="setter" and r[2]=="global_texture" and r[3]=="single_cctor_field"]
    need(len(tex)==5 and {r[0] for r in tex}==set(images))
    types={r[5] for r in tex};methods={r[6] for r in tex};need(len(types)==1)
    groups={}
    for key,members in sorted(names.items()):
        c=Counter();c["unique_numeric_inputs"]=len(members)
        for n in members:
            rows=[x for x in events if x[0]==n]
            setters=[x for x in rows if x[1]=="setter"]
            c["inputs_with_exact_literal"]+=any(x[1]=="literal" for x in rows)
            c["inputs_with_exact_property_id"]+=any(x[1]=="property_id" for x in rows)
            c["inputs_with_exact_setter"]+=bool(setters)
            c["inputs_with_global_numeric_setter"]+=any(x[2]=="global_numeric_or_other" for x in setters)
            c["inputs_with_same_texture_caller_type_setter"]+=any(x[5] in types for x in setters)
            c["inputs_with_same_texture_caller_method_setter"]+=any(x[6] in methods for x in setters)
            for x in setters:
                c["setter_sites_"+x[2]]+=1;c["value_producer_"+x[4]]+=1;c["property_id_mode_"+x[3]]+=1
        groups[key]=dict(c)
    return groups
def run(a,o):
    history();pair=managed.prev.pair;combine=pair.compose.combined_pair;material=pair.prior.material
    private={};groups={}
    def material_hook(mat,parsed):
        q=material(mat,parsed);props=mat["m_SavedProperties"]
        private["saved"]={n for k in ("m_Floats","m_Colors","m_Ints") for n in pair.prior.propmap(props[k])}
        need(len(private["saved"])==26);return q
    def combined(task,dirs,bound,root,**kw):
        q=combine(task,dirs,bound,root,**kw)
        if q["accepted"]:
            for side,suf in (("vertex","vert"),("fragment","frag")):
                ref=read_reflection(root/"pair-0000"/(suf+".spv"))
                members,nested=black.member_inventory(ref);counts=Counter()
                for n,rows in members.items():
                    cls=black.classification(n,private["saved"]);counts[cls]+=len(rows)
                    if cls!="generated_padding":groups.setdefault(side+"_"+cls,set()).add(n)
                o.setdefault("source_numeric_rows",{})[side]=dict(counts)
                if side=="fragment":private["images"]={x["name"] for x in ref.get("separate_images",[])}
        return q
    pair.prior.material=material_hook;pair.compose.combined_pair=combined
    try:proof={};pair.run(a,proof)
    finally:pair.prior.material=material;pair.compose.combined_pair=combine
    old=json.loads(Path("clients/WHITE_MESH/actual-47613308170.json").read_text())["observation"]
    need(all(proof[k]==old[k] for k in ("status","stage_census","pair_contract","offline_pair_census","source_owners_rehashed")))
    need(o["source_numeric_rows"]=={"vertex":{"generated_padding":135,"known_engine_symbol":4,"unresolved_owner":11},"fragment":{"generated_padding":9,"saved_material":2,"unresolved_owner":28}})
    images=private["images"];need(len(images)==5)
    targets=set().union(images,*groups.values());need(5<len(targets)<=128 and all(not any(ord(c)<32 for c in n) for n in targets))
    o["phase"]="managed_authentication"
    with tempfile.TemporaryDirectory(prefix="wm01-numeric-private-",dir=a.out.parent) as td:
        root=Path(td);paths,q=managed.acquire(a.manifest,root/"managed")
        need(len(paths)==152 and q["original_bytes_verified"]==33511392)
        names=root/"names.txt";names.write_text("\n".join(sorted(targets))+"\n")
        plan=root/"events.tsv";plan.touch(mode=0o600)
        o["phase"]="managed_numeric_setters"
        p=subprocess.run(["mono",str(a.exe),str(names),str(plan),*map(str,paths)],capture_output=True,text=True,timeout=360)
        need(p.returncode==0);il={}
        for line in p.stdout.splitlines():
            k,sep,v=line.partition("=");need(sep=="=" and k in managed.ALLOWED and k not in il and re.fullmatch("[0-9]{1,9}",v));il[k]=int(v)
        need(il["complete"]==1 and il["assemblies"]==152 and il["methods_with_body"]==185632)
        events=parse(plan.read_text(),targets)
        need(sum(x[1]=="literal" for x in events)==il.get("exact_literal_sites",0) and sum(x[1]=="property_id" for x in events)==il.get("exact_property_id_sites",0))
        need(sum(x[1]=="setter" for x in events)==sum(v for k,v in il.items() if k.startswith("exact_static_argument_")))
        o["numeric_groups"]=summarize(groups,events,images)
        records=zip2.manifest(a.manifest.parent)
        need(all(zip2.fingerprint(p)==tuple(records[str(p.relative_to(root/"managed"/"Raft"))][1:]) for p in paths))
    o.update(status="OBSERVED_SKYBOX_NUMERIC_STATIC_SETTERS",phase="complete",source_owners_rehashed=True,managed_files_rehashed=True,managed_files_authenticated=152,managed_methods_scanned=185632,exact_texture_setter_control=5,unique_target_names=len(targets),actual_numeric_values_verified=False,original_managed_execution_verified=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_NUMERIC_SETTERS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_census(self):
        images={"img"+str(i) for i in range(5)}
        rows=[(n,"setter","global_texture","single_cctor_field","instance_field","T","M") for n in images]
        rows.extend([("n","literal",None,None,None,None,None),("n","setter","global_numeric_or_other","literal","numeric_literal","T","M"),("z","setter","material_numeric_or_other","literal","argument","U","N")])
        q=summarize({"fragment_unresolved_owner":{"n","z","missing"}},rows,images)["fragment_unresolved_owner"]
        self.assertEqual(q["unique_numeric_inputs"],3);self.assertEqual(q["inputs_with_exact_setter"],2)
        self.assertEqual(q["inputs_with_same_texture_caller_type_setter"],1);self.assertEqual(q["inputs_with_same_texture_caller_method_setter"],1)
    def test_reject_unknown_events(self):
        with self.assertRaises(ValueError):parse("eA==\tunknown",{"x"})
if __name__=="__main__":raise SystemExit(main())

"""Private same-run source-derived CPU/Unity API exact layout candidate census.
Capture the already authenticated paired source-derived stage compiler input
from the existing stage routine, not a guessed ordinal or separate translation.
Only publish fixed counts; structural candidates do not imply semantic identity.
"""
import argparse,contextlib,hashlib,json,re,unittest
from pathlib import Path
from unittest.mock import patch
from tools.gt_full_b46_native_arrays import priority_public_engine_route_probe as base
from tools.gt_full_b46_native_arrays import priority_unity_api_sh_load_audit as audit
from tools.gt_full_b46_native_arrays import priority_native_sh_compiled_loads as loads
from tools.gt_full_b46_native_arrays import direct_array_projected_unity_audit as binary
from tools.gt_full_b46_native_arrays import unity_variant_api_audit as api
from scripts.t3_spirv_interface_name_drift import read_reflection
# This adapter is invoked by path with PYTHONPATH set to repository root.
import priority_sh_structural_layout_compiler_canary as strict
import priority_sh_structural_layout_controls as layout
import tempfile

need=loads.need
BASE=audit.BASE
MASKS=(3,19)
LABELS={1:"vertex",0:"fragment"}

def digest(raw):return hashlib.sha256(raw).hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf8"))
def pinfile(p,limit=16*1024*1024):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"private_file")
    raw=p.read_bytes();need(len(raw)<=limit,"private_file")
    return raw
def priors():
    cpu=audit.priors()
    a=read(BASE/"priority-sh-structural-layout-compiler-canary-actual-47571571113.json")
    need(a["run"]==47571571113 and a["conclusion"]=="success" and a["fixture_controls_passed"]==13 and a["annotation_controls_passed"]==7 and a["real_compiler_controls_passed"]==6 and a["validated_modules"]==12 and a["source_free"] is True,"layout_canary")
    u=read(BASE/"priority-unity-api-sh-load-actual-47567881306.json")
    need(u["run"]==47567881306 and u["conclusion"]=="success" and u["observed"]["incomplete_member_name_stages"]==8 and u["observed"]["full_prior_interface_routes_reproduced"]==16,"layout_unity_prior")
    rows={(x["arm"],x["mask"],x["stage"]):x for x in u["observed"]["compiled_stage_reports"]}
    need(len(rows)==8,"layout_prior_population")
    return cpu,rows

def marker_index(source):
    hits=base.markers.MARKER.findall(source)
    need(len(hits)==1,"capture_marker_population")
    m=re.fullmatch(r"gt_array_diag_marker_p0_v([0-9]+)",hits[0])
    need(m is not None and 0<=int(m[1])<16,"capture_marker")
    return int(m[1])

def authenticated_wrapper_body(raw,source,ordinal):
    # Exact marker-bearing source bytes must be a single complete branch body
    # in each independently authenticated wrapper. No substring name guesses.
    need(marker_index(source)==ordinal,"capture_ordinal")
    body=source.encode("utf8")
    marker=rb"\bgt_array_diag_marker_p0_v"+str(ordinal).encode("ascii")+rb"\b"
    # Count body and marker independently: newline-delimited matches can
    # overlap at a shared boundary and bytes.count would miss the second.
    return raw.count(body)==1 and len(re.findall(marker,raw))==1 and raw.count(b"\n"+body+b"\n")==1

def stage(a,out):
    priors()
    root=a.editor_private/"sh-layout-cpu-private"
    need(not root.exists(),"capture_destination");root.mkdir(mode=0o700)
    original=base.pin.compile_one;captured={}
    def capture(source,stage,folder,tag):
        res=original(source,stage,folder,tag)
        if tag not in ("expected-vs","expected-fs"):return res
        need((stage,tag) in ((1,"expected-vs"),(0,"expected-fs")),"capture_stage")
        j=marker_index(source);key=(j,stage)
        need(key not in captured,"capture_duplicate")
        raw=pinfile(folder/(tag+".spv"));norm=pinfile(folder/(tag+"-normalized.spv"))
        need(norm==res[0],"capture_normalized_identity")
        p=root/("%02d-%d.spv"%key);p.write_bytes(raw);p.chmod(0o600)
        captured[key]=(source,digest(raw),res[1],res[2])
        return res
    # The existing authenticated stage routine makes these calls synchronously.
    # Keep the exact validated named .spv before its temporary directory closes.
    with patch.object(base.pin,"compile_one",capture):base.run(a,out)
    need(out["status"]=="STAGED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE" and out["source_unchanged"] is True and set(captured)=={(j,s) for j in range(16) for s in (1,0)},"capture_full_population")
    p=a.editor_private/"compile-plan.json";plan_bytes=pinfile(p);plan=json.loads(plan_bytes)
    items=plan["shaders"]
    need(len(items)==2 and items[0]["masks"]==items[1]["masks"] and items[0]["expected_interfaces"]==items[1]["expected_interfaces"],"capture_plan")
    wraps=[]
    for i,item in enumerate(items):
        need(item["asset"]=="Assets/GTPrivateArray/%02d.shader"%i and item["engineRouted"] is bool(i),"capture_wrapper")
        raw=pinfile(a.project/item["asset"],128*1024*1024);need(digest(raw)==item["sha256"],"capture_wrapper_digest")
        wraps.append(raw)
    reports=[];selected=set()
    for mask in MASKS:
        j=items[0]["masks"].index(mask);need(j<8,"capture_paired")
        for s,label in LABELS.items():
            source,sha,iface,entry=captured[j,s]
            need(all(authenticated_wrapper_body(w,source,j) for w in wraps),"capture_exact_wrapper_body")
            expected=items[0]["expected_interfaces"][j]["vertex_outputs" if s==1 else "fragment_inputs"]
            # JSON turns integer interface keys into strings.
            need(json.loads(json.dumps(iface))==expected and entry==("gt_vs_main" if s==1 else "gt_fs_main"),"capture_interface")
            file="%02d-%d.spv"%(j,s)
            need(digest(pinfile(root/file))==sha,"capture_file_digest")
            selected.add(file);reports.append(dict(mask=mask,ordinal=j,stage=label,file=file,sha256=sha,body_sha256=digest(source.encode("utf8"))))
    need(len(reports)==4 and all(reports[i]["body_sha256"]==reports[i+1]["body_sha256"] for i in (0,2)),"capture_source_body")
    for p in root.glob("*.spv"):
        if p.name not in selected:p.unlink()
    manifest=root/"manifest.json"
    manifest.write_text(json.dumps(dict(schema=1,compile_plan_sha256=digest(plan_bytes),rows=reports)),encoding="utf8");manifest.chmod(0o600)
    out.update(cpu_named_stage_pairs_pinned=4,same_exact_body_in_both_wrappers=True)

def disassemble(p):
    return loads.run(["spirv-dis","--raw-id",str(p)]).decode("utf8")

def compare_pair(named,anonymous):
    # Unknown layout/type/annotation forms are nonadmission, not an absence.
    try:
        q=strict.strict_candidates(named,anonymous,same_scope=True)
    except ValueError:
        return dict(layout_state="unsupported_or_incomplete_layout",candidate_counts=None)
    return dict(layout_state="full_layout_candidate_census",candidate_counts=q)

def actual(a,out):
    cpu_prior,unity_prior=priors()
    proof={};base.audit(a,proof)
    need(proof["all_engine_routes_compiler_and_interface_verified"] is True and proof["common_exact_interface_routes"]==16 and proof["source_unchanged"] is True,"layout_replay")
    plan_bytes=pinfile(a.editor_private/"compile-plan.json");plan=json.loads(plan_bytes)
    gpu=read(a.editor_private/"gpu-result.json")
    stage_receipt=read(a.receipt)
    need(stage_receipt["cpu_named_stage_pairs_pinned"]==4 and stage_receipt["same_exact_body_in_both_wrappers"] is True,"layout_stage_receipt")
    root=a.editor_private/"sh-layout-cpu-private";manifest=read(root/"manifest.json")
    need(manifest["schema"]==1 and manifest["compile_plan_sha256"]==digest(plan_bytes) and len(manifest["rows"])==4,"layout_capture_manifest")
    bykey={(r["mask"],r["stage"]):r for r in manifest["rows"]}
    need(set(bykey)=={(m,s) for m in MASKS for s in LABELS.values()},"layout_capture_population")
    cpu_text={};cpu_counts={}
    for (m,label),r in bykey.items():
        j=plan["shaders"][0]["masks"].index(m);s=1 if label=="vertex" else 0
        need(j<8 and r["ordinal"]==j and r["file"]=="%02d-%d.spv"%(j,s),"layout_capture_route")
        p=root/r["file"];need(digest(pinfile(p))==r["sha256"],"layout_capture_digest")
        loads.run(["spirv-val","--target-env","vulkan1.1",str(p)])
        txt=disassemble(p);q=loads.census(txt)
        need(q["named_sh_loads"]==cpu_prior[(m,label)] and q["unresolved_uniform_loads"]==q["unsupported_uniform_pointer_uses"]==0,"layout_cpu_prior_drift")
        cpu_text[m,label]=txt;cpu_counts[m,label]=q["named_sh_loads"]
    reports=[]
    with tempfile.TemporaryDirectory(prefix="sh-layout-private-",dir=a.editor_private) as tmp:
        work=Path(tmp)
        for i,(item,g) in enumerate(zip(plan["shaders"],gpu["rows"],strict=True)):
            arm="engine_pragma" if i else "explicit_selector"
            for mask in MASKS:
                j=item["masks"].index(mask);need(j<8,"layout_paired_route")
                q=g["routes"][j];need(q["mask"]==mask and base.combined_gate(q),"layout_route")
                p=a.editor_private/("combined-%02d-00-%04d.bin"%(i,j))
                raw=pinfile(p);need(len(raw)==q["bytes"] and digest(raw)==q["sha256"],"layout_unity_pin")
                kind,mods=api.extract(raw);need(kind=="bare_snippet_table" and len(mods)==2,"layout_combined")
                interfaces={};rows={}
                for k,m in enumerate(mods):
                    model=api.decode(m,a.decoder,work,k)
                    need(model in (0,4) and model not in interfaces,"layout_stage")
                    spv=work/("module-%d.spv"%k)
                    interfaces[model]=binary.candidate.interface(read_reflection(spv),"outputs" if model==0 else "inputs")
                    text=disassemble(spv);label="vertex" if model==0 else "fragment"
                    old=unity_prior[arm,mask,label]
                    c=loads.census(text);shape=audit.resource_shape(text)
                    need(c==old["unity_direct_load_census"] and shape==old["unity_resource_shape"],"layout_unity_prior_drift")
                    r=compare_pair(cpu_text[mask,label],text)
                    rows[model]=dict(arm=arm,mask=mask,stage=label,partition="paired",cpu_named_sh_loads=cpu_counts[mask,label],unity_named_resource_members=shape["named_resource_struct_members"],**r)
                need(set(interfaces)=={0,4},"layout_stage")
                state,_=binary.compare(interfaces[0],interfaces[4],item["expected_interfaces"][j]);need(state=="unity_pair_exact_source_interface","layout_interface")
                reports.extend(rows[k] for k in (0,4))
    need(len(reports)==8 and len({(r["arm"],r["mask"],r["stage"]) for r in reports})==8,"layout_report_population")
    for r in manifest["rows"]:need(digest(pinfile(root/r["file"]))==r["sha256"],"layout_capture_post_digest")
    out.update(status="OBSERVED_AUTHENTICATED_PAIRED_SH_LAYOUT_CANDIDATE_CENSUS",phase="complete",source_unchanged=True,same_exact_body_in_both_wrappers=True,cpu_named_stage_pairs_pinned=4,full_prior_interface_routes_reproduced=16,stage_reports=reports,admitted_layout_stages=sum(r["candidate_counts"] is not None for r in reports),unsupported_layout_stages=sum(r["candidate_counts"] is None for r in reports),negative_absence_proven=False)

class Controls(unittest.TestCase):
    def test_exact_marker(self):
        body="float gt_array_diag_marker_p0_v3() { return 0.0; }\nfloat x;"
        self.assertTrue(authenticated_wrapper_body(("head\n"+body+"\ntail").encode(),body,3))
        self.assertFalse(authenticated_wrapper_body(("head\n"+body+"\n"+body+"\ntail").encode(),body,3))
        self.assertFalse(authenticated_wrapper_body(("head\n"+body.replace("float x","float y")+"\ntail").encode(),body,3))
        self.assertFalse(authenticated_wrapper_body(("head\n"+body+"\n"+body.replace("float x","float y")+"\ntail").encode(),body,3))
        self.assertTrue(authenticated_wrapper_body(("head\n"+body+"\n"+body.replace("_v3","_v13")+"\ntail").encode(),body,3))
        with self.assertRaises(ValueError):authenticated_wrapper_body(body.encode(),body,4)
    def test_unknown_is_not_absence(self):
        q=compare_pair(layout.FIX+"OpDecorate %10 CPacked\n",layout.stripped(layout.FIX))
        self.assertEqual(q,dict(layout_state="unsupported_or_incomplete_layout",candidate_counts=None))
    def test_candidate_only(self):
        q=compare_pair(layout.FIX,layout.stripped(layout.FIX))
        self.assertEqual(q["candidate_counts"]["unique_layout_candidates"],1)
        self.assertFalse(q["candidate_counts"]["semantic_identity_verified"])
        self.assertFalse(q["candidate_counts"]["runtime_binding_verified"])
    def test_prior(self):self.assertEqual(len(priors()[1]),8)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","audit","selftest"))
    for k in ("zip2","private","editor-private","project","decoder","receipt","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls)).wasSuccessful() else 2
    out=dict(status="INCONCLUSIVE_SH_LAYOUT_CANDIDATE_CENSUS",phase="start",original_identifiers_exported=False,original_payload_exported=False,semantic_identity_verified=False,actual_runtime_module_identity_verified=False,actual_runtime_descriptor_values_verified=False,direct_original_sh_consumption_verified=False,production=False,device=False,XAPK=False)
    try:
        with (a.editor_private/("sh-layout-"+a.mode+".private.log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            (stage if a.mode=="stage" else actual)(a,out)
    except Exception:
        out["rejection"]="private_contract_unproved"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_SH_LAYOUT_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["phase"]=="complete" and "rejection" not in out else 2
if __name__=="__main__":raise SystemExit(main())

"""Strict retained EyeHistogram installer, not yet wired to native build.
Only safe aggregates leave the runner. No Player or runtime equivalence claim.
"""
import argparse,contextlib,hashlib,io,json
from pathlib import Path
from scripts.gt_install_exact_postfx_histogram import install_candidate,need
from scripts.gt_compute_typed_program_census import OWNERS,PINS,entries
from scripts.gt_zip2_payloads import safe,manifest,fingerprint
from scripts.restore_postfx_shaders import sources,download,PREFIX

TARGET="EyeHistogram"
PINS_RECEIPTS={
    "identity_receipt":"49ba51a82796992515d66201405e8287d3075f5f",
    "controls_receipt":"76ba4ad1129e92efa9ffe3ef96fa27010ddae925",
    "numeric_receipt":"182e388a687de63ed286e02ef39a13447c47936d",
}
GATHER="9397bc6af24e1681335a5d76f4fce520a2fb964744c33be0930e76dccb85b9d7"
def git_blob(b):
    return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()

def read_receipt(p,pin=None):
    safe(p)
    need(p.is_file() and 0<p.stat().st_size<=65536,"receipt_bound")
    b=p.read_bytes()
    need(pin is None or git_blob(b)==pin,"receipt_pin")
    return json.loads(b)

def admit(i,c,n,r):
    for x in (i,c,n):
        need(x.get("actual_observed") is True and x.get("conclusion")=="success" and x.get("independent_aggregate_pass") is True and x.get("guards_pass") is True,"actual_receipt")
        need(all(x.get(k) is False for k in ("production","device","XAPK")),"receipt_scope")
    p=i["projection"];q=i["observed"]
    need(i["run"]==48248878424 and i["private_cleanup_pass"] is True and p["original_objects_authenticated"]==9 and p["original_owners"]==3 and p["exact_source_trace_meta_target"]==1 and p["source_and_trace_rehashed"] is True and p["full_export_mutated"] is False,"original_projection")
    need(q["original_export_guid_verified"] is True and q["originalExportIdentityBefore"] is True and q["originalExportIdentityAfter"] is True and q["imported_original_export_local_file_id"]==7200000 and q["resourceBefore"] is True and q["resourceAfter"] is True,"original_identity")
    need(q["kernelsBefore"]==q["kernelsAfter"]==q["serialized_kernels"]==1 and q["preErrors"]==q["postErrors"]==q["log_error_lines"]==q["editor_child_exit"]==0 and q["gather_module_exact"] is True and q["vulkan_module"]["sha256"]==GATHER and q["vulkan_module"]["bytes"]==6100 and q["vulkan_module"]["group"]==[16,16,1] and q["vulkan_module"]["validator_exit"]==0,"gather_identity")
    need(c["run"]==48250035188 and c["controls_passed"]==[9,14] and c["public_program_exact"] is True,"retained_controls")
    need(n["run"]==48245809045 and n["private_cleanup_pass"] is True and n["observed"]["original_vendor_exact_cases"]==4 and n["observed"]["original_roundtrip_exact_cases"]==4 and n["public_preflight"]["public_exact_authored_cases"]==4,"numeric_receipt")
    need(r["status"]=="INSTALLED_ORIGINAL_POSTFX_EXACT_EXPORT_VENDOR_PROGRAMS" and r["installation_retained"] is True and r["target_counts"]==[0,0,0,0,0,0,14] and r["no_generated_fallbacks"] is True and r["source_and_trace_rehashed"] is True and r["full_project_snapshot_exact_except_planned"] is True and r["exact_editor_guid_admitted"] is True and r["exact_editor_run"]==48227913908,"shader_retained")

def source_target(root,zip2):
    import UnityPy
    records=manifest(zip2);seen=set();hits=[]
    for owner,pin in OWNERS.items():
        p=root/owner;safe(p)
        need(records.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(p)==pin,"source_owner")
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for o in env.file.objects.values():
                if o.type.name!="ComputeShader":continue
                k=(owner,int(o.path_id));need(k in PINS and k not in seen,"source_population");seen.add(k)
                digest,n=PINS[k];need(hashlib.sha256(o.get_raw_data()).hexdigest()==digest,"source_object")
                t=o.read_typetree();ks=entries(t,n)
                if t.get("m_Name")==TARGET:
                    names=[x["name"] for x in ks]
                    need(n==1 and names==["KEyeHistogram"] and ks[0]["variantMap"][0][1].get("threadGroupSize")==[16,16,1],"source_kernels")
                    hits.append((k,names))
            del env
        need(fingerprint(p)==pin,"source_rehash")
    need(seen==set(PINS) and len(hits)==1,"source_target")
    return hits[0]

def install(a):
    for p in vars(a).values():
        safe(p);need(p.is_absolute(),"absolute_path")
    need(a.project.is_dir() and a.source.is_dir() and a.zip2.is_dir(),"input_scope")
    for p in (a.backup,a.output):
        need(not p.exists() and all(not p.is_relative_to(x) for x in (a.project,a.source,a.zip2)),"output_scope")
    need(a.output.parent.is_dir() and not a.output.is_relative_to(a.backup),"output_scope")
    i,c,n=[read_receipt(getattr(a,k),v) for k,v in PINS_RECEIPTS.items()]
    r=read_receipt(a.retained)
    admit(i,c,n,r)
    vp=fingerprint(a.vendor_manifest)
    need(vp[0]>0 and vp[0]<=65536 and git_blob(a.vendor_manifest.read_bytes())=="b5fbb035c537c94e6ddd80d17e1960587a5ebedc","vendor_manifest_pin")
    tp=fingerprint(a.trace)
    need(0<tp[0]<=256*1024*1024,"trace_bound")
    trace=json.loads(a.trace.read_text())
    key,names=source_target(a.source,a.zip2)
    _,includes,_=sources(json.loads(a.vendor_manifest.read_text()),download)
    need(len(includes)==14,"vendor_population")
    raw=download(PREFIX+"EyeHistogram.compute")
    retained_pin=fingerprint(a.retained)
    def confirm():
        need(fingerprint(a.trace)==tp and fingerprint(a.vendor_manifest)==vp and fingerprint(a.retained)==retained_pin and all(fingerprint(a.source/owner)==pin for owner,pin in OWNERS.items()),"source_trace_rehash")
        for k,v in PINS_RECEIPTS.items():
            read_receipt(getattr(a,k),v)
    confirm()
    # Reserve the receipt before any mutation. A failed write cannot advertise
    # a completed installation: the caller must discard its disposable export.
    with a.output.open("x",encoding="utf-8") as out:
        q=install_candidate(a.project,a.backup,trace,key,raw,includes,names,revalidate=confirm)
        q.update(status="RETAINED_ONE_KERNEL_HISTOGRAM_EXACT_EXPORT",source_and_trace_rehashed=True,original_owners=3,original_objects_authenticated=9,original_identity_run=48248878424,numeric_run=48245809045,original_identity_receipt_admitted=True,shader_install_retained=True,actual_original_install=True,unity=False)
        json.dump(q,out,sort_keys=True)
    return q

def main():
    p=argparse.ArgumentParser()
    for k in ("source","zip2","project","trace","identity-receipt","controls-receipt","numeric-receipt","retained","vendor-manifest","backup","output"):
        p.add_argument("--"+k,type=Path,required=True)
    try:
        q=install(p.parse_args());print("GT_HISTOGRAM_RETAINED_CLI "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        print("GT_HISTOGRAM_RETAINED_CLI_INCONCLUSIVE="+type(e).__name__);return 2
if __name__=="__main__":raise SystemExit(main())

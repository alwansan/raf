"""Retain an exact original PostFX export transaction only after prior GUID proof.
Wired into the native export restoration stage; never requests a Player.
No Player, runtime/semantic parity, or device acceptance is implied.
"""
import argparse,json
from pathlib import Path
from scripts import gt_original_postfx_same_export_transaction as tx
from scripts.gt_zip2_payloads import safe
RUN=48227913908
JOB=148044149999
HEAD="62756007589268e679bcfb3dc95a3a030c11ae07"
def admit_receipt(r):
    tx.need(type(r) is dict and r.get("run")==RUN and r.get("job")==JOB and r.get("head")==HEAD and r.get("conclusion")=="success","exact_editor_receipt_identity")
    tx.need(type(r.get("artifact")) is int and r["artifact"]>0 and r.get("independent_aggregate_pass") is True and r.get("private_cleanup_pass") is True and r.get("actual_observed") is True,"exact_editor_receipt_provenance")
    s=r.get("stage",{});q=r.get("observed",{})
    tx.need(s.get("status")=="STAGED_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE" and s.get("source_export_targets")==s.get("original_meta_pairs")==14 and s.get("payload_files")==43 and s.get("source_shader_objects")==165 and s.get("source_passes")==69 and s.get("source_subshaders")==16 and s.get("full_export_byte_exact_rollback") is True and s.get("source_and_trace_rehashed") is True and s.get("exact_transaction_bytes_copied") is True,"exact_editor_stage")
    tx.need(q.get("status")=="OBSERVED_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE" and q.get("editor_phase")=="complete" and q.get("editor_child_exit")==q.get("log_error_lines")==q.get("preErrors")==q.get("postErrors")==0,"exact_editor_compile")
    tx.need(q.get("imported")==q.get("exactGuidsBefore")==q.get("exactGuidsAfter")==14 and q.get("original_export_guid_localfileid_import_verified") is True and q.get("original_export_meta_bytes_unchanged") is True and q.get("payload_files_unchanged")==43,"exact_editor_guid")
    tx.need(q.get("target_counts")==[0,0,0,14] and q.get("topology_counts")==[0,0,14] and q.get("serialized_passes_counted")==69 and type(q.get("bundle_bytes")) is int and q["bundle_bytes"]>0,"exact_editor_serialized")
    tx.need(all(q.get(k) is False for k in ("original_program_equivalence","all_variants_verified","game_runtime_verified","production","device","XAPK")),"exact_editor_scope")
def install(a):
    for p in (a.source,a.zip2,a.project,a.trace,a.prior,a.vendor_manifest,a.backup,a.exact_editor_receipt,a.output):safe(p)
    tx.need(a.project.is_absolute() and a.backup.is_absolute() and not a.backup.exists() and not a.backup.is_relative_to(a.project),"install_scope")
    tx.need(a.output.is_absolute() and not a.output.exists() and a.output.parent.is_dir() and not a.output.is_relative_to(a.project) and not a.output.is_relative_to(a.source) and not a.output.is_relative_to(a.backup),"install_output")
    tx.need(a.exact_editor_receipt.is_file() and 0<a.exact_editor_receipt.stat().st_size<=65536,"exact_editor_receipt_bound")
    r=json.loads(a.exact_editor_receipt.read_text(encoding="utf-8"));admit_receipt(r)
    # Reserve a private output before touching the export. Failure keeps a
    # failed/empty receipt rather than falsely advertising success.
    with a.output.open("x",encoding="utf-8") as out:
        q=tx.run(a,retain_installed=True)
        tx.need(q["installation_retained"] and q["source_and_trace_rehashed"] and q["no_generated_fallbacks"] and q["full_project_snapshot_exact_except_planned"] and not q["full_project_byte_exact_rollback"],"retained_install_result")
        q.update(exact_editor_run=RUN,exact_editor_guid_admitted=True,production_install_stage=True,unity=False,production=False,device=False,XAPK=False)
        json.dump(q,out,sort_keys=True)
    return q
def main():
    p=argparse.ArgumentParser()
    for k in ("source","zip2","project","trace","prior","vendor-manifest","backup","exact-editor-receipt","output"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    try:
        q=install(a);print("GT_POSTFX_RETAINED_INSTALL "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        # Do not expose original paths or source. A failed output publication
        # is not success: caller must discard the disposable export.
        print("GT_POSTFX_RETAINED_INSTALL_INCONCLUSIVE="+type(e).__name__);return 2
if __name__=="__main__":raise SystemExit(main())

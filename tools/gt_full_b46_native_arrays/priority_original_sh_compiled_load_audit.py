"""Fresh authenticated two paired Pass0 masks, source-only compiled load census.
No Unity runtime binding, source shader semantic liveness, or payload publication.
"""
import argparse,contextlib,gc,hashlib,json,tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_original_translated_route_marker_audit as audit
from tools.gt_full_b46_native_arrays.priority_original_translated_route_marker_audit import ambient,marker,ab,pin,abi,direct,tr,zip2,need
from tools.gt_full_b46_native_arrays import priority_native_sh_compiled_loads as loads
BASE=audit.BASE
def priors():
    r=audit.load("priority-native-sh-pass0-scope-actual-47562137962.json")
    c=audit.load("priority-native-sh-compiled-load-controls-actual-47564922142.json")
    j=audit.load("priority-native-translated-marker-ambient-route-join.json")
    need(r["run"]==47562137962 and r["conclusion"]=="success" and r["accepted_pairs"]==r["full_rgba_and_effect_equal_pairs"]==12 and r["valid_frames"]==72,"compiled_sh_prior")
    need(c["run"]==47564922142 and c["conclusion"]=="success" and c["new_controls_passed"]==8 and c["source_free"] is True and c["code_blob"]=="58546b7edf54bad9565006d1b1744aff553f611e","compiled_sh_controls")
    old=j["matched_paired_source_stage_reports"]
    need(len(old)==4 and {(x["mask"],x["stage"],x["partition"]) for x in old}=={(m,s,"paired") for m in (3,19) for s in ("vertex","fragment")},"compiled_sh_join")
    need(all(("sh_coefficients" in x["static_register_reference"])==(x["mask"]==3) for x in old),"compiled_sh_static_scope")
    return {(x["mask"],x["stage"]):x for x in old}

def actual(a,out):
    import UnityPy
    parts=audit.prior();known=zip2.manifest(a.zip2)
    with tempfile.TemporaryDirectory(prefix="gt-original-sh-compiled-load-private-",dir=a.out.parent) as tmp:
        root=Path(tmp)/"source"
        out["phase"]="authenticate_original_owners"
        acq=zip2.stage(a.zip2,root,["Raft_Data/"+n for n in direct.OWNERS],byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355 and acq["file_sha256_and_size_verified"] is True,"marker_audit_source_acquisition")
        out["phase"]="source_renderer_material_shader_join"
        mats,slots,shaders,counts=ambient.source_graph(root,known)
        options=ambient.select_candidates(mats,slots,shaders)
        out.update(source_owners=82,source_materials=len(mats),source_slot_counts=dict(counts),weight_partition_candidates=len(options))
        matches=[]
        for sk,oa,ob in options:
            env=UnityPy.load(str(root/"Raft"/"Raft_Data"/sk[0]))
            obj=env.file.objects.get(sk[1])
            need(obj is not None and obj.type.name=="Shader","marker_audit_typed_shader")
            t=obj.read_typetree()
            try:
                sub,n,rows,codes,pairs=direct.program_inventory(t)
                if n==4 and len(rows)==74 and len(codes)==58 and len(pairs)==33 and sum(map(len,codes.values()))==249164:
                    tables=[abi.records(parts_) for platform,parts_ in abi.decoded_platforms(t) if platform==4]
                    need(len(tables)==1,"marker_audit_parameter_table")
                    matches.append((t["m_ParsedForm"],tables[0],rows,codes,pairs))
            except (ValueError,KeyError,TypeError,IndexError):pass
            del t,env;gc.collect()
        out["exact_program_population_candidates"]=len(matches)
        need(len(matches)==1,"marker_audit_source_cohort")
        parsed,table,rows,codes,pairs=matches[0]
        routes=audit.route_pairs(parsed,rows,pairs,codes,parts)
        out["phase"]="regenerate_exact_original_programs"
        work=Path(tmp)/"programs";work.mkdir(mode=0o700)
        dirs={k:work/("program-%03d"%i) for i,k in enumerate(sorted(codes))}
        def one(k):
            d=dirs[k];d.mkdir(mode=0o700)
            need(hashlib.sha256(codes[k]).hexdigest()==k[1],"marker_audit_program_hash")
            return tr.state_of(abi.translate(codes[k],k[0],d),k,codes[k])
        with ThreadPoolExecutor(max_workers=2) as pool:states=Counter(pool.map(one,sorted(codes)))
        out["program_states"]=dict(states)
        need(states=={tr.STATES[0]:58},"marker_audit_translation")
        expected=priors()
        out["phase"]="compiled_paired_sh_uniform_member_loads"
        cache={};reports=[]
        for mask in (3,19):
            v,f,partition=routes[mask]
            need(partition=="paired","compiled_sh_paired")
            _,body,original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
            with tempfile.TemporaryDirectory(prefix="pair-",dir=tmp) as folder:
                p=Path(folder)
                witness=audit.check_pair(body,original,mask,p)
                need(witness["original_interface_exact"] and witness["marker_extension_exact"],"compiled_sh_interface")
                for stage,entry,label in (("vert","gt_vs_main","vertex"),("frag","gt_fs_main","fragment")):
                    census=loads.compile_hlsl(body,stage,entry,p)
                    old=expected[(mask,label)]
                    reports.append(dict(mask=mask,stage=label,partition="paired",
                        original_static_sh_reference="sh_coefficients" in old["static_register_reference"],
                        compiled_named_sh_load_observed=census["named_sh_loads"]>0,
                        compiled_load_census=census))
        need(len(reports)==4 and {(r["mask"],r["stage"]) for r in reports}==set(expected),"compiled_sh_population")
        need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"compiled_sh_source_rehash")
        out.update(status="OBSERVED_AUTHENTICATED_COMPILED_SH_MEMBER_LOAD_CENSUS",phase="complete",source_unchanged=True,source_shader_weight=5883,source_materials_selected=3,source_scene_owners_selected=2,paired_stage_reports=reports,
            paired_stage_count=4,compiled_named_sh_load_stages=sum(r["compiled_named_sh_load_observed"] for r in reports),
            stages_with_unresolved_uniform_pointer_uses=sum(bool(r["compiled_load_census"]["unresolved_uniform_loads"] or r["compiled_load_census"]["unsupported_uniform_pointer_uses"]) for r in reports),
            negative_absence_proven=False,semantic_liveness_proven=False,original_unity_binary_identity_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_AUTHENTICATED_COMPILED_SH_MEMBER_LOAD_CENSUS",phase="start",original_identifiers_exported=False,original_payload_exported=False,original_runtime_keyword_route_verified=False,direct_original_sh_consumption_verified=False,original_sh_inputs_verified=False,original_scene_lighting_verified=False,production=False,device=False,XAPK=False)
    try:
        priors()
        with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):actual(a,out)
    except Exception:
        out["rejection"]="private_contract_unproved"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_COMPILED_PAIRED_SH_LOAD_CENSUS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="OBSERVED_AUTHENTICATED_COMPILED_SH_MEMBER_LOAD_CENSUS" else 2

if __name__=="__main__":raise SystemExit(main())

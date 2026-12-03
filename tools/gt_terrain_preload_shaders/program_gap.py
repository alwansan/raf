"""Measure original shader stage linkage and actual emitted ShaderLab gaps.

Only the ten previously authenticated native targets and their same-instance
export files are inspected. No original or exported shader text, names,
bytecode, identifiers, hashes or exception messages leave the runner.
"""
import argparse,contextlib,hashlib,json,os,re
from collections import Counter
from pathlib import Path
from tools.gt_terrain_preload_shaders import cache_decline as decline
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants,linked_program

r,seq,a,c,need=decline.r,decline.seq,decline.a,decline.c,decline.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-cache-decline-actual-47037132203.json"
RECEIPT_SHA="ca52132ec993d6701356ec88975f7d41b74207eb"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_PROGRAM_GAP"
STAGES=(("progVertex",1),("progFragment",0),("progGeometry",2),("progHull",3),("progDomain",4))
MAX_STAGE_SLOTS=16384
MAX_COMPRESSED=128*1024*1024
MAX_DECOMPRESSED=256*1024*1024
MAX_TEXT=8*1024*1024

def retained():
    plan=decline.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47037132203 and h["job"]==144016036414 and h["conclusion"]=="success"
         and h["new_controls_passed"]==10 and q["status"]==decline.PASS
         and q["scoped_export_pointer_recovery_observed"] is True
         and q["strict_row_outcomes"]=={"engine_same_path_candidate":33,"exact_new_shader_trace_tuple":330}
         and q["distinct_exportable_shader48_targets"]==10
         and q["shader_provider_states"]=={"shader_file_meta_present_imported_id_unproven":10}
         and q["source_unchanged"] is q["protected_export_rehash"] is True
         and q["shader_program_parity_proven"] is q["imported_shader_subasset_identity_proven"] is False)
    return plan

def source_slots(tree):
    parsed=tree.get("m_ParsedForm");need(type(parsed) is dict)
    subs=parsed.get("m_SubShaders");need(type(subs) is list and 0<len(subs)<=128)
    slots=[];counts=[];stage_counts=Counter()
    for sub in subs:
        need(type(sub) is dict)
        passes=sub.get("m_Passes");need(type(passes) is list)
        counts.append(len(passes));need(sum(counts)<=1024)
        for p in passes:
            need(type(p) is dict)
            for field,stage in STAGES:
                program=p.get(field)
                if program is None:
                    need(field not in ("progVertex","progFragment"))
                    continue
                need(type(program) is dict)
                legacy=program.get("m_SubPrograms",[]);player=program.get("m_PlayerSubPrograms",[])
                need(type(legacy) is list and type(player) is list and len(player)<=128
                     and all(type(x) is list for x in player)
                     and len(legacy)+sum(len(x) for x in player)<=MAX_STAGE_SLOTS)
                for _,_,meta in stage_variants(program):
                    need(type(meta) is dict)
                    slots.append((stage,meta));stage_counts[field]+=1
                    need(len(slots)<=MAX_STAGE_SLOTS)
    return counts,slots,dict(stage_counts)

def platform_budget(tree):
    blob=tree.get("compressedBlob");need(type(blob) in (bytes,bytearray,list) and len(blob)<=MAX_COMPRESSED)
    p=tree.get("platforms");need(type(p) is list and len(p)<=64 and all(type(x) is int for x in p))
    a=[tree.get(x) for x in ("offsets","compressedLengths","decompressedLengths")]
    need(all(type(x) is list and len(x)==len(p) for x in a))
    total=0
    for starts,sizes,lengths in zip(*a):
        if type(starts) is int:starts,sizes,lengths=[starts],[sizes],[lengths]
        need(all(type(x) is list for x in (starts,sizes,lengths)) and len(starts)==len(sizes)==len(lengths)<=128)
        for st,size,length in zip(starts,sizes,lengths,strict=True):
            need(all(type(x) is int for x in (st,size,length)) and st>=0 and size>=0 and length>0 and st+size<=len(blob))
            total+=length;need(total<=MAX_DECOMPRESSED)
    return p

def linked_slots(slots,tables):
    outcomes=Counter();unique=set()
    for st,meta in slots:
        if len(tables)!=1:outcomes["d3d11_table_unavailable_or_ambiguous"]+=1;continue
        try:
            code,_=linked_program(meta,tables[0],st)
            need(type(code) is bytes and len(code)>0)
            unique.add((st,hashlib.sha256(code).digest()))
            outcomes["linked_exact_stage_dxbc"]+=1
        except Exception:outcomes["stage_record_unproven"]+=1
    need(sum(outcomes.values())==len(slots))
    return dict(outcomes),unique

def observe_source(tree):
    passes,slots,stages=source_slots(tree)
    q=dict(source_schema="observed",subshaders=len(passes),passes=sum(passes),stage_slots=len(slots),
           stage_slot_counts=stages)
    if not slots:return {**q,"table_state":"not_required_no_slots","link_states":{}},set()
    try:
        p=platform_budget(tree)
        if p.count(4)!=1:
            return {**q,"table_state":"d3d11_absent_or_ambiguous",
                    "link_states":{"d3d11_table_unavailable_or_ambiguous":len(slots)}},set()
        tables=[records(segments) for platform,segments in decoded_platforms(tree) if platform==4]
        need(len(tables)==1)
    except Exception:
        return {**q,"table_state":"d3d11_decode_unproven",
                "link_states":{"d3d11_table_unavailable_or_ambiguous":len(slots)}},set()
    state,unique=linked_slots(slots,tables)
    return {**q,"table_state":"d3d11_table_observed","link_states":state},unique

def observe_export(text,source):
    need(type(text) is str and 0<len(text)<=MAX_TEXT)
    shape=pass_coverage(text)
    dummy="//DummyShaderTextExporter" in text
    no_program="// No subprograms found" in text
    if dummy:
        state="dummy_with_linked_source_program" if source["link_states"].get("linked_exact_stage_dxbc",0)>0 else "dummy_source_link_unproven"
    elif no_program:state="explicit_missing_subprogram_marker"
    elif not shape["all_subshaders_programmed"]:state="non_dummy_incomplete_program_structure"
    else:state="non_dummy_program_structure_only"
    return dict(state=state,dummy=dummy,no_subprogram_marker=no_program,
                unknown_exporter_marker="ShaderUnknownExporter" in text,
                passes=shape["pass_count"],programmed_passes=shape["passes_with_complete_program"],
                subshaders=len(shape["subshader_pass_counts"]),balanced=shape["pass_braces_balanced"])

def summarize(source,export,unique):
    need(set(source)==set(export) and len(source)==10)
    tables=Counter();stage=Counter();links=Counter();shapes=Counter();joint=Counter()
    source_pass=export_pass=programmed=source_sub=export_sub=slots=0
    marker=Counter();pass_relation=Counter()
    for key,s in source.items():
        e=export[key]
        need(sum(s["link_states"].values())==s["stage_slots"]==sum(s["stage_slot_counts"].values()))
        tables[s["table_state"]]+=1;stage.update(s["stage_slot_counts"]);links.update(s["link_states"])
        shapes[e["state"]]+=1;joint[(s["table_state"],e["state"])]+=1
        source_pass+=s["passes"];export_pass+=e["passes"];programmed+=e["programmed_passes"]
        source_sub+=s["subshaders"];export_sub+=e["subshaders"];slots+=s["stage_slots"]
        marker["dummy"]+=int(e["dummy"]);marker["no_subprogram"]+=int(e["no_subprogram_marker"])
        marker["unknown_exporter"]+=int(e["unknown_exporter_marker"])
        marker["balanced_braces"]+=int(e["balanced"])
        pass_relation["same_count" if s["passes"]==e["passes"] else "different_count"]+=1
    need(sum(links.values())==slots and sum(shapes.values())==10 and len(unique)<=links["linked_exact_stage_dxbc"])
    return dict(source_shader_documents=10,export_shader_documents=10,
        source_subshaders=source_sub,source_passes=source_pass,source_stage_slots=slots,
        source_stage_slot_counts=dict(stage),source_program_table_states=dict(tables),
        source_stage_link_states=dict(links),distinct_linked_stage_dxbc=len(unique),
        export_subshaders=export_sub,export_passes=export_pass,export_complete_program_passes=programmed,
        export_shader_states=dict(shapes),export_marker_counts=dict(marker),source_export_pass_count_relations=dict(pass_relation),
        joint_states=[dict(source_table=x,export_state=y,documents=n) for (x,y),n in sorted(joint.items())],
        shader_program_parity_proven=False,source_export_program_equivalence_proven=False)

def compare(args,q):
    import UnityPy
    counts,rows,catalog,prior=retained()
    a.ex.verify_original(args.source,rows);a.ex.verify_staged(args.destination,rows)
    protected={}
    try:
        q["phase"]="private_target_and_trace"
        targets=r.read_targets(c.bounded(args.targets.parent,args.targets,1024).decode("ascii"))
        events,n=decline.events(c.bounded(args.log.parent,args.log,r.MAX_LOG).decode("utf-8",errors="replace"),targets)
        need(set(events)==targets and n==10)
        tr,w1,b02=[a.ex.yaml_audit.read_trace(x) for x in (args.trace,args.w1,args.b02)]
        a.ex.yaml_audit.same_instance(tr,w1,b02)
        selected=decline.trace_targets(w1,targets)
        metas=c.index_meta(args.project,{p[0] for p in selected.values()},protected)
        q["phase"]="original_program_tables"
        source={};unique=set()
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            env=UnityPy.load(str(args.destination/"Raft_Data"/seq.PROVIDER))
            anchor=r.local_anchor(seq.observe(env,seq.PROVIDER,catalog,counts[seq.PROVIDER]))
            need(set(anchor)==targets)
            for ident in sorted(targets):
                obj=env.file.objects.get(ident)
                need(obj is not None and seq.d.prior.native_id(obj,ident,seq.a.TARGET))
                tree=obj.read_typetree(check_read=True);need(type(tree) is dict)
                s,programs=observe_source(tree);source[ident]=s;unique.update(programs)
                del tree
            del env
        q["phase"]="actual_export_shaderlab"
        export={}
        for ident,(g,fid,typ) in selected.items():
            need(typ==3 and fid==4800000 and len(metas[g])==1)
            m=metas[g][0];raw=c.protected_read(args.project,m,protected,c.MAX_META)
            actual,_=c.meta_fields(raw);need(actual==g and re.search(rb"(?m)^ShaderImporter:[ \t]*\r?$",raw) is not None)
            path=Path(str(m)[:-5]);need(path.suffix==".shader")
            text=c.protected_read(args.project,path,protected,MAX_TEXT).decode("utf-8-sig")
            export[ident]=observe_export(text,source[ident])
        q.update(summarize(source,export,unique))
        q["phase"]="export_rehash"
        for rel,(h,n) in protected.items():
            raw=c.bounded(args.project,args.project/rel);need(len(raw)==n and c.sha(raw)==h)
        q.update(protected_export_files=len(protected),protected_export_rehash=True,
                 same_instance_shader_trace_rejoined=True)
    finally:
        a.ex.verify_staged(args.destination,rows);a.ex.verify_original(args.source,rows)
        q.update(source_unchanged=True,verified_source_owners=32)
    q.update(status=PASS,phase="complete",diagnostic_complete=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("source","destination","targets","project","trace","w1","b02","log","report"):
        p.add_argument("--"+k,type=Path,required=True)
    args=p.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_PROGRAM_GAP",phase="retained",diagnostic_complete=False,
        strict_acceptance_changed=False,original_terrain_links_loaded=False,shader_program_parity_proven=False,
        full_dependency_closure_proven=False,production_integration=False,device=False,unity=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="shader_source_program_or_export_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_PROGRAM_GAP "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())

"""Priority exact-source pair Unity binary diagnostic (private only).

Select exact complete pass cohorts by original renderer-slot weight, not names
or export GUID across runs. Already-proved baseline Shader48 excluded. If no
whole pass fits, choose original pairs without inventing a missing stage.
Translation/ABI are isolated host proof, never an actual game shader claim.
"""
import argparse,contextlib,json,tempfile,unittest,hashlib,os,re
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_shader_audit as shader
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as closure
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_array_varying_ab as ab
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import shader_translation as tr
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts import gt_zip2_payloads as zip2
from scripts.gt_original_921_keyword_routes import keyword_routes,shaderlab_layout
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import direct_array_projected_unity_stage as markers
from tools.gt_full_b46_native_arrays import direct_array_projected_unity_audit as binary

MAX_PROGRAMS=256
MAX_ROWS=512
MAX_CODE_BYTES=96*1024**2
MAX_PASSES=4
# The prior selector caps are frozen for deterministic receipt replay.
# The residual selection is a single, separately bounded full inventory.
MAX_REMAINING_PROGRAMS=512
MAX_REMAINING_ROWS=512
MAX_REMAINING_PASSES=29
MAX_COMBINED=256
def need(ok,code):gate.need(ok,code)

def selection(cohort,weights):
    # cohort maps shader -> (rows,codes,pairs). Select at most four entire
    # source pass populations, including unpaired stages. No stage is inferred.
    selected={};allcodes={};seen_passes=0;rows_count=0;byte_count=0
    for key in sorted(cohort,key=lambda k:(-weights[k],k)):
        rows,codes,pairs=cohort[key]
        scopes=sorted({r[:2] for r in rows})
        for scope in scopes:
            local={r for r in rows if r[:2]==scope}
            if not any(v in local and f in local for v,f in pairs):continue
            ids={rows[r][2] for r in local}
            new={x:codes[x] for x in ids if x not in allcodes}
            need(all(x not in allcodes or allcodes[x]==codes[x] for x in ids),"priority_program_identity")
            n=sum(map(len,new.values()))
            if seen_passes==MAX_PASSES or rows_count+len(local)>MAX_ROWS or len(allcodes)+len(new)>MAX_PROGRAMS or byte_count+n>MAX_CODE_BYTES:continue
            selected.setdefault(key,set()).update(local);allcodes.update(new);seen_passes+=1;rows_count+=len(local);byte_count+=n
    mode="whole_source_passes"
    if not selected:
        mode="bounded_exact_pairs"
        for key in sorted(cohort,key=lambda k:(-weights[k],k)):
            rows,codes,pairs=cohort[key]
            for v,f in sorted(pairs,key=lambda z:tuple(str(x) for k in z for x in k)):
                local={v,f};ids={rows[r][2] for r in local}
                new={x:codes[x] for x in ids if x not in allcodes}
                n=sum(map(len,new.values()))
                if rows_count+2>MAX_ROWS or len(allcodes)+len(new)>MAX_PROGRAMS or byte_count+n>MAX_CODE_BYTES:continue
                need(not (local&selected.get(key,set())),"priority_pair_alias")
                selected.setdefault(key,set()).update(local);allcodes.update(new);rows_count+=2;byte_count+=n
            if selected:break
    need(selected and 0<len(allcodes)<=MAX_PROGRAMS and rows_count<=MAX_ROWS and byte_count<=MAX_CODE_BYTES,"priority_selection")
    need({cohort[k][0][r][2] for k,rs in selected.items() for r in rs}==set(allcodes),"priority_code_partition")
    return selected,allcodes,mode,seen_passes

def remaining_cohort(cohort,chosen):
    # Remove all rows belonging to prior selected source pass scopes.
    # Keep stage/program identities private, and count shared program bytes separately.
    result={}
    for k,(rows,codes,pairs) in cohort.items():
        excluded={r[:2] for r in chosen.get(k,set())}
        remaining={r:v for r,v in rows.items() if r[:2] not in excluded}
        if not remaining:continue
        ids={v[2] for v in remaining.values()}
        result[k]=(remaining,{i:codes[i] for i in ids},[(v,f) for v,f in pairs if v in remaining and f in remaining])
    return result

def translated(codes,root):
    root.mkdir(mode=0o700)
    dirs={k:root/("program-%03d"%i) for i,k in enumerate(sorted(codes))}
    def one(k):
        try:
            dirs[k].mkdir(mode=0o700);need(hashlib.sha256(codes[k]).hexdigest()==k[1],"priority_program_hash")
            return k,tr.state_of(abi.translate(codes[k],k[0],dirs[k]),k,codes[k])
        except Exception:return k,tr.STATES[4]
    with ThreadPoolExecutor(max_workers=2) as workers:results=dict(workers.map(one,sorted(codes)))
    need(set(results)==set(codes),"priority_translation_partition")
    return dirs,results

def run(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["prior_selected_630_graph_exact"] is True,"priority_prior")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"]
    need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"priority_instance")
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    need(len(mats)==203 and len(keys)==11,"priority_scope")
    bindings={}
    for k,t,ext in payload.source_trees(root,known,mats):
        need(t is not None,"priority_material_tree")
        s=resolve_pointer(k[1],ext,t["m_Shader"]);bindings[k]=(48,*s) if s else None
    _,weights,unresolved=shader.consumer_weights(plan["origin_edges"],mats,bindings,keys)
    maps,bad,aliases=link.target_maps(((mt,{48}),),keys);kinds=shader.trace_kind(mt,keys,maps)
    paths=probe.file_index(project,{v[0] for k,v in maps.items() if k not in aliases})
    previous={(48,*row["shader"]) for row in old["rows"]}
    need(len(previous)==1,"priority_baseline_scope")
    cohort={};trees={};stats=Counter();dummy_weight=0
    out["phase"]="exact_dummy_identity"
    for k,t,_ in payload.source_trees(root,known,keys):
        need(t is not None,"priority_shader_tree")
        if k not in maps or k in aliases:stats["non_native_trace"]+=1;continue
        g,fid=maps[k];path,meta=paths[g]
        need(shader.importer_state(path,meta,fid,kinds[k]),"priority_shader_importer")
        q=closure.inspect_text(t["m_ParsedForm"],native.snapshot(path,32*1024**2).decode("utf-8-sig"))
        if q["shader_export_classification"]!="DUMMY_SHADERLAB_EXPORT":stats["not_dummy"]+=1;continue
        dummy_weight+=weights[k];stats["dummy"]+=1
        if k in previous:stats["prior_baseline_shader_excluded"]+=1;continue
        sub,n,rows,codes,pairs=direct.program_inventory(t)
        tables=[abi.records(parts) for platform,parts in abi.decoded_platforms(t) if platform==4]
        need(len(tables)==1,"priority_program_table")
        cohort[k]=(rows,codes,pairs);trees[k]=(t["m_ParsedForm"],tables[0])
    need(stats["dummy"]==8 and dummy_weight==9090 and cohort,"priority_dummy_scope")
    previous_actual=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-expanded-shader-priority-recovery-actual-47488588727.json").read_text())
    o=previous_actual["observed"]
    need(previous_actual["actual_run"]==47488588727 and o["source_unchanged"] is True and o["complete_selected_pass_abi_count"]==4 and o["stage_abi_states"]=={"complete":74} and o["combined_pair_counts"]=={"attempted":8,"exact_pair_cpu_vulkan_interface":8},"next_prior_receipt")
    prior_chosen,prior_codes,prior_mode,prior_passes=selection(cohort,weights)
    need(prior_mode=="whole_source_passes" and prior_passes==o["selected_whole_source_passes"]==4 and sum(map(len,prior_chosen.values()))==o["selected_stage_rows"]==74 and len(prior_codes)==o["selected_programs"]==58 and sum(map(len,prior_codes.values()))==o["selected_program_bytes"]==249164 and len(prior_chosen)==o["selected_shaders"]==1 and sum(weights[k] for k in prior_chosen)==o["source_shader_renderer_weight"]==5883,"next_prior_selection_drift")
    r=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-expanded-shader-remaining-cohorts-actual-47496018504.json").read_text())
    need(r["actual_run"]==47496018504 and r["observed"]["all_dummy_source_stage_abi_exact_across_three_receipts"] is True and r["observed"]["all_dummy_source_stage_rows"]==488 and r["observed"]["all_dummy_distinct_programs"]==363,"unity_prior_residual")
    key=next(iter(prior_chosen));rows,codes,pairs=cohort[key];parsed,table=trees[key]
    need(set(rows)==prior_chosen[key] and len(pairs)==33 and len(rows)-2*len(pairs)==8 and len(parsed["m_SubShaders"])==1 and len(parsed["m_SubShaders"][0]["m_Passes"])==4 and all(x["m_Type"]==0 for x in parsed["m_SubShaders"][0]["m_Passes"]),"unity_exact_source_scope")
    pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
    packet,_=keyword_routes(parsed,pairlist,orphans,passes);routes=candidate.exact_route_pairs(parsed,rows,pairs,packet)
    need(list(routes)==[(0,i) for i in range(4)] and sum(map(len,routes.values()))==33 and len(orphans)==8,"unity_pair_scope")
    assets=a.project/"Assets"/"GTPrivateArray";need(a.project.is_dir() and a.editor_private.is_dir() and not assets.exists() and not (a.editor_private/"compile-plan.json").exists(),"unity_private_destination")
    assets.mkdir(mode=0o700);out["phase"]="source_layout"
    try:
        layout,_=shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    except ValueError as ex:
        # Only a bounded token-shaped rejection category may reach public logs.
        reason=ex.args[0] if len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"original_[a-z0-9_]{1,80}",ex.args[0]) else "source_layout_unproved"
        out["layout_rejection"]=reason
        raise ValueError("unity_source_layout")
    counts=Counter();pass_codes=[];expected=[]
    with tempfile.TemporaryDirectory(prefix="priority-unity-private-",dir=p) as tmp:
        work=Path(tmp);out["phase"]="translate_required_programs"
        dirs,results=translated(prior_codes,work/"programs")
        need(all(v==tr.STATES[0] for v in results.values()),"unity_translation")
        out["phase"]="compose_exact_pairs";cache={}
        for scope,group in routes.items():
            texts=[];exp=[]
            for j,(v,f) in enumerate(group):
                _,text,original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
                spans,_=pin.combined_pin_spans(text,original)
                need(len(spans)==sum(map(len,original)),"unity_source_pins")
                text=markers.marked(text,scope[1],j)
                with tempfile.TemporaryDirectory(prefix="pair-",dir=work) as d:
                    _,vs,_=pin.compile_one(text,1,Path(d),"expected-vs")
                    _,fs,_=pin.compile_one(text,0,Path(d),"expected-fs")
                need(set(vs)==original[0] and set(fs)==original[1] and all(vs.get(k)==t for k,t in fs.items()),"unity_source_interface")
                exp.append(dict(vertex_outputs=vs,fragment_inputs=fs));texts.append(text)
                counts["paired_routes"]+=1;counts["expected_locations"]+=len(vs)+len(fs)
            pass_codes.append(texts);expected.append(exp)
        out["phase"]="wrapper"
        wrapper=candidate.wrap(layout,pass_codes);raw=wrapper.encode("utf8")
        need(len(markers.MARKER.findall(wrapper))==len(set(markers.MARKER.findall(wrapper)))==33 and counts["paired_routes"]==33,"unity_marker_scope")
        (assets/"00.shader").write_bytes(raw)
        item=dict(asset="Assets/GTPrivateArray/00.shader",sha256=hashlib.sha256(raw).hexdigest(),routes=[len(x) for x in pass_codes],consumers=5883,expected_interfaces=expected)
        (a.editor_private/"compile-plan.json").write_text(json.dumps(dict(schema=1,shaders=[item])),encoding="utf8")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"priority_source_hash")
    out.update(status="STAGED_PRIORITY_EXACT_PAIR_UNITY_WRAPPER",phase="complete",source_unchanged=True,shader_count=1,source_passes=4,source_stage_rows=74,exact_source_pair_routes=33,unpaired_source_stage_rows_not_projected=8,source_renderer_weight=5883,expected_interface_locations=counts["expected_locations"],private_diagnostic_selectors_only=True)

def audit(a,out):
    s=json.loads(a.receipt.read_text())
    need(s["status"]=="STAGED_PRIORITY_EXACT_PAIR_UNITY_WRAPPER" and s["source_unchanged"] is True and s["exact_source_pair_routes"]==33 and s["unpaired_source_stage_rows_not_projected"]==8,"unity_stage_receipt")
    p=json.loads((a.editor_private/"compile-plan.json").read_text());r=json.loads((a.editor_private/"gpu-result.json").read_text())
    need(p["schema"]==1 and len(p["shaders"])==len(r["rows"])==1 and r["runId"]==os.environ["GT_MIP_RUN_ID"] and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True,"unity_report_guard")
    need(r["phase"]=="complete" and all(r[k] is True for k in ("vulkan","cleanup","planScope")) and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles")) and r["projectColorSpace"]==r["activeColorSpace"]==1,"unity_environment")
    item=p["shaders"][0];row=r["rows"][0];asset="Assets/GTPrivateArray/00.shader"
    need(item["asset"]==asset and item["consumers"]==5883 and row["shaderIndex"]==0 and hashlib.sha256((a.project/asset).read_bytes()).hexdigest()==item["sha256"],"unity_wrapper_identity")
    routes=item["routes"];ex=item["expected_interfaces"]
    need(len(routes)==len(ex)==4 and sum(routes)==33 and all(type(n) is int and n>0 and len(e)==n for n,e in zip(routes,ex,strict=True)),"unity_route_scope")
    keys=[(j,k) for j,n in enumerate(routes) for k in range(n)];expected=sum(len(binary.expected_map(e["vertex_outputs"]))+len(binary.expected_map(e["fragment_inputs"])) for group in ex for e in group)
    need(expected==s["expected_interface_locations"],"unity_expected_locations")
    observed=row["routes"];need(len(observed)==row["visitedRoutes"]<=33,"unity_route_population")
    counts=Counter();states=Counter();seen=set();total=0
    with tempfile.TemporaryDirectory(prefix="priority-unity-module-",dir=a.editor_private) as d:
        for (j,k),q in zip(keys,observed):
            need((q["pass"],q["ordinal"])==(j,k) and all(type(q[z]) is bool for z in ("preprocessSuccess","markerExact","compileSuccess","errors","exception")) and type(q["bytes"]) is int and 0<=q["bytes"]<=16*1024*1024,"unity_route_identity")
            if not(q["preprocessSuccess"] and q["markerExact"] and q["compileSuccess"] and not q["errors"] and not q["exception"] and q["bytes"]):
                states["route_compile_or_marker_unproven"]+=1;continue
            f=a.editor_private/("combined-00-%02d-%04d.bin"%(j,k))
            need(f.is_file() and not f.is_symlink() and f.stat().st_size==q["bytes"] and f.name not in seen,"unity_binary_identity")
            raw=f.read_bytes();need(hashlib.sha256(raw).hexdigest()==q["sha256"],"unity_binary_digest")
            seen.add(f.name);total+=len(raw);need(total<=512*1024*1024,"unity_binary_budget")
            state,c=binary.inspect(raw,a.decoder,Path(d),ex[j][k]);states[state]+=1;counts.update(c)
    if len(observed)<33:states["route_not_visited"]+=33-len(observed)
    need(sum(states.values())==33 and seen=={x.name for x in a.editor_private.glob("combined-*.bin")},"unity_binary_partition")
    row_ok=all(row[k] is True for k in ("identity","imported","serializedScope","complete")) and row["importHasError"] is False and row["actualPasses"]==4
    out.update(status="OBSERVED_PRIORITY_SHADER_UNITY_ANDROID_VULKAN_MODULES",phase="complete",source_unchanged=True,shader_imported=row["imported"],shader_import_has_error=row["importHasError"],serialized_passes=row["actualPasses"],expected_exact_pair_routes=33,visited_routes=len(observed),route_module_states=dict(states),interface_counts=dict(counts),private_binary_results_read=len(seen),all_33_exact_source_pair_unity_interfaces_verified=row_ok and states["unity_pair_exact_source_interface"]==33,unpaired_source_stage_rows_not_projected=8,source_renderer_weight=5883,private_diagnostic_selectors_only=True,actual_unity_import_verified=row_ok,whole_program_equivalence_verified=False,original_runtime_keyword_route_verified=False)

class Controls(unittest.TestCase):
    def test_compare_interface(self):
        e={"vertex_outputs":{"0":"vec4","3":"vec4"},"fragment_inputs":{"3":"vec4"}}
        self.assertEqual(binary.compare({0:"vec4",3:"vec4"},{3:"vec4"},e)[0],"unity_pair_exact_source_interface")
        self.assertEqual(binary.compare({0:"vec4",1:"vec4"},{1:"vec4"},e)[0],"unity_pair_compatible_source_interface_drift")
    def test_marker_unchanged_entry(self):
        text="void gt_vs_main(){}"
        out=markers.marked(text,0,1);self.assertTrue(out.endswith(text));self.assertEqual(markers.MARKER.findall(out),["gt_array_diag_marker_p0_v1"])

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out","project","editor-private"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--zip2",type=Path);ap.add_argument("--decoder",type=Path)
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_PRIORITY_SHADER_UNITY_ANDROID_VULKAN_MODULES",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        logdir=a.private if a.mode=="stage" else a.editor_private
        with (logdir/("priority-unity-"+a.mode+"-private.log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"stage":run,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("priority_prior","priority_instance","priority_scope","priority_material_tree","priority_baseline_scope","priority_shader_tree","priority_shader_importer","priority_program_table","priority_dummy_scope","priority_selection","priority_code_partition","priority_program_identity","priority_translation_partition","priority_source_hash","next_prior_receipt","next_prior_selection_drift","unity_prior_residual","unity_exact_source_scope","unity_pair_scope","unity_private_destination","unity_source_layout","unity_translation","unity_source_pins","unity_source_interface","unity_marker_scope","unity_stage_receipt","unity_report_guard","unity_environment","unity_wrapper_identity","unity_route_scope","unity_expected_locations","unity_route_population","unity_route_identity","unity_binary_identity","unity_binary_digest","unity_binary_budget","unity_binary_partition"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_PRIORITY_SHADER_UNITY_MODULES "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

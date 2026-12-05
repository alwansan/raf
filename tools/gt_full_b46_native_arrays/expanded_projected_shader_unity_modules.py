"""Remaining seven exact-source pair Unity binary diagnostic (private only).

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

from tools.gt_full_b46_native_arrays import direct_array_orphan_candidate as orphan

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
    u=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-priority-shader-unity-modules-actual-47497802312.json").read_text())
    need(u["actual_run"]==47497802312 and u["observed"]["all_33_exact_source_pair_unity_interfaces_verified"] is True and u["observed"]["source_renderer_weight"]==5883,"unity_prior_compiler")
    excluded=next(iter(prior_chosen))
    need(set(cohort[excluded][0])==prior_chosen[excluded] and len(cohort[excluded][2])==33,"unity_prior_scope")
    rem=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-remaining-shader-unity-modules-actual-47499501767.json").read_text())
    o=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/expanded-shader-orphan-candidate-census-actual-47503816473.json").read_text())
    need(rem["actual_run"]==47499501767 and rem["observed"]["all_185_exact_source_pair_unity_interfaces_verified"] is True and o["actual_run"]==47503816473 and o["observed"]["projected_candidate_states"]=={"exact_binary_location_pair_verified":52} and o["observed"]["projected_candidate_counts"]["source_location_operands_verified"]==694 and o["observed"]["original_fragment_identity_proven"] is False,"projection_prior_actual")
    residual=cohort
    need(len(residual)==8 and sum(len(x[0]) for x in residual.values())==488 and sum(len(x[2]) for x in residual.values())==218 and sum(weights[k] for k in residual)==9090,"unity_residual_scope")
    need(sum(len(sub["m_Passes"]) for k in residual for sub in trees[k][0]["m_SubShaders"])==29,"unity_residual_pass_scope")
    assets=a.project/"Assets"/"GTPrivateArray";need(a.project.is_dir() and a.editor_private.is_dir() and not assets.exists() and not (a.editor_private/"compile-plan.json").exists(),"unity_private_destination")
    assets.mkdir(mode=0o700);items=[];states=Counter();expected=Counter();blocked=Counter()
    with tempfile.TemporaryDirectory(prefix="expanded-projected-unity-private-",dir=p) as tmp:
        work=Path(tmp)
        for i,(key,(rows,codes,pairs)) in enumerate(sorted(residual.items(),key=lambda kv:(-weights[kv[0]],kv[0]))):
            parsed,table=trees[key];subcounts=[len(x["m_Passes"]) for x in parsed["m_SubShaders"]]
            expected.update(shaders=1,passes=sum(subcounts),routes=len(rows)-len(pairs),paired_routes=len(pairs),projected_routes=len(rows)-2*len(pairs),renderer_weight=weights[key])
            phase="source_layout"
            try:
                need(all(n>0 for n in subcounts) and all(x["m_Type"]==0 for sub in parsed["m_SubShaders"] for x in sub["m_Passes"]),"unity_normal_pass_scope")
                pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
                packet,_=keyword_routes(parsed,pairlist,orphans,passes);routes=candidate.exact_route_pairs(parsed,rows,pairs,packet)
                scopes=[(s,j) for s,n in enumerate(subcounts) for j in range(n)]
                need(list(routes)==scopes and all(routes[x] for x in scopes) and sum(map(len,routes.values()))==len(pairs) and len(orphans)==len(rows)-2*len(pairs),"unity_pair_scope")
                layout,_=shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
                phase="projection_candidates"
                used={x for pair in pairs for x in pair};missing=[o for o in rows if o not in used]
                need(len(missing)==len(orphans) and all(o[2]==1 for o in missing),"projection_orphan_scope")
                meta=lambda k:json.loads(rows[k][0])
                projected={s:[] for s in scopes}
                for o in missing:
                    state,v,f,bit=orphan.project(o,routes[o[:2]],meta,parsed["m_KeywordNames"])
                    need(state=="vertexlight_projection_candidate" and bit=="VERTEXLIGHT_ON" and orphan.verify_varyings(codes[rows[o][2]],codes[rows[f][2]])>=0,"projection_identity")
                    projected[o[:2]].append((o,f))
                need(sum(map(len,projected.values()))==len(orphans),"projection_partition")
                phase="translate"
                used={rows[x][2] for x in rows};pc={k:codes[k] for k in used}
                dirs,results=translated(pc,work/("programs-%02d"%i))
                need(all(v==tr.STATES[0] for v in results.values()),"unity_translation")
                phase="compose_pairs";pass_codes=[];ex=[];locs=0;proj_locs=0;starts=[];cache={}
                for flat,scope in enumerate(scopes):
                    texts=[];interfaces=[]
                    starts.append(len(routes[scope]))
                    for ordinal,(v,f) in enumerate(list(routes[scope])+projected[scope]):
                        _,text,original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
                        spans,_=pin.combined_pin_spans(text,original);need(len(spans)==sum(map(len,original)),"unity_source_pins")
                        text=markers.marked(text,flat,ordinal)
                        with tempfile.TemporaryDirectory(prefix="pair-",dir=work) as d:
                            _,vs,_=pin.compile_one(text,1,Path(d),"expected-vs")
                            _,fs,_=pin.compile_one(text,0,Path(d),"expected-fs")
                        need(set(vs)==original[0] and set(fs)==original[1] and all(vs.get(k)==t for k,t in fs.items()),"unity_source_interface")
                        interfaces.append(dict(vertex_outputs=vs,fragment_inputs=fs));texts.append(text);locs+=len(vs)+len(fs)
                        if ordinal>=starts[-1]:proj_locs+=len(vs)+len(fs)
                    pass_codes.append(texts);ex.append(interfaces)
                phase="wrapper"
                wrapper=wrap(layout,pass_codes,subcounts)
                need(len(markers.MARKER.findall(wrapper))==len(set(markers.MARKER.findall(wrapper)))==len(pairs)+len(orphans),"unity_marker_scope")
                raw=wrapper.encode("utf8");n=len(items);asset="Assets/GTPrivateArray/%02d.shader"%n
                (a.project/asset).write_bytes(raw)
                items.append(dict(asset=asset,sha256=hashlib.sha256(raw).hexdigest(),routes=[len(x) for x in pass_codes],subPassCounts=subcounts,consumers=weights[key],expected_interfaces=ex,projected_starts=starts))
                states.update(staged_shaders=1,staged_passes=sum(subcounts),staged_routes=len(pairs)+len(orphans),staged_paired=len(pairs),staged_projected=len(orphans),staged_projected_locations=proj_locs,staged_expected_locations=locs,staged_renderer_weight=weights[key])
            except Exception:
                blocked[phase]+=1;states.update(blocked_shaders=1,blocked_passes=sum(subcounts),blocked_routes=len(rows)-len(pairs),blocked_paired=len(pairs),blocked_projected=len(rows)-2*len(pairs),blocked_renderer_weight=weights[key])
    need(expected=={"shaders":8,"passes":29,"routes":270,"paired_routes":218,"projected_routes":52,"renderer_weight":9090},"unity_residual_scope")
    need(states["staged_shaders"]+states["blocked_shaders"]==8 and states["staged_passes"]+states["blocked_passes"]==29 and states["staged_routes"]+states["blocked_routes"]==270 and states["staged_paired"]+states["blocked_paired"]==218 and states["staged_projected"]+states["blocked_projected"]==52 and states["staged_renderer_weight"]+states["blocked_renderer_weight"]==9090,"unity_stage_partition")
    if states["staged_shaders"]==8:need(states["staged_expected_locations"]==3150 and states["staged_projected_locations"]==694,"projection_expected_location_scope")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"priority_source_hash")
    (a.editor_private/"compile-plan.json").write_text(json.dumps(dict(schema=1,shaders=items)),encoding="utf8")
    out.update(status="STAGED_EXPANDED_PAIRED_PROJECTED_UNITY_WRAPPERS",phase="complete",source_unchanged=True,source_scope=dict(expected),stage_counts=dict(states),blocked_stage_categories=dict(blocked),private_diagnostic_selectors_only=True,original_fragment_identity_proven=False)
    if not items:out.update(status="INCONCLUSIVE_NO_EXPANDED_WRAPPER_ADMITTED",phase="blocked",rejection="unity_no_admitted_wrapper")

def wrap(layout,codes,subcounts):
    blocks=layout.split(candidate.ANCHOR)
    need(len(blocks)==len(codes)+1 and sum(subcounts)==len(codes),"unity_wrapper_scope")
    text=blocks[0]
    for i,group in enumerate(codes):text+=candidate.selector_block(i,group)+blocks[i+1]
    need(len(text.encode("utf8"))<=candidate.MAX_WRAPPER_BYTES,"unity_wrapper_budget")
    q=candidate.pass_coverage(text)
    need(q["subshader_pass_counts"]==subcounts and q["all_passes_programmed"] and q["passes_with_complete_program"]==len(codes),"unity_wrapper_scope")
    return text

def audit(a,out):
    s=json.loads(a.receipt.read_text());need(s["status"]=="STAGED_EXPANDED_PAIRED_PROJECTED_UNITY_WRAPPERS" and s["source_unchanged"] is True and s["source_scope"]=={"shaders":8,"passes":29,"routes":270,"paired_routes":218,"projected_routes":52,"renderer_weight":9090},"unity_stage_receipt")
    sc=s["stage_counts"];p=json.loads((a.editor_private/"compile-plan.json").read_text());r=json.loads((a.editor_private/"gpu-result.json").read_text())
    need(p["schema"]==1 and len(p["shaders"])==len(r["rows"])==sc["staged_shaders"] and r["runId"]==os.environ["GT_MIP_RUN_ID"] and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True,"unity_report_guard")
    need(r["phase"]=="complete" and all(r[k] is True for k in ("vulkan","cleanup","planScope")) and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles")) and r["projectColorSpace"]==r["activeColorSpace"]==1,"unity_environment")
    counts=Counter();states=Counter();shaders=Counter();seen=set();total=0;scope=Counter();parts={"paired":Counter(),"projected":Counter()};part_counts={"paired":Counter(),"projected":Counter()}
    with tempfile.TemporaryDirectory(prefix="expanded-projected-unity-module-",dir=a.editor_private) as d:
        for i,(item,row) in enumerate(zip(p["shaders"],r["rows"],strict=True)):
            asset="Assets/GTPrivateArray/%02d.shader"%i
            need(item["asset"]==asset and row["shaderIndex"]==i and hashlib.sha256((a.project/asset).read_bytes()).hexdigest()==item["sha256"],"unity_wrapper_identity")
            routes=item["routes"];ex=item["expected_interfaces"];subs=item["subPassCounts"]
            need(len(routes)==len(ex)==sum(subs) and all(type(n) is int and n>0 and len(e)==n for n,e in zip(routes,ex,strict=True)) and all(type(n) is int and n>0 for n in subs),"unity_route_scope")
            keys=[(j,k) for j,n in enumerate(routes) for k in range(n)]
            partition=binary.partition(routes,item["projected_starts"])
            need(set(partition)==set(keys),"projection_partition")
            scope.update(shaders=1,passes=len(routes),routes=len(keys),renderer_weight=item["consumers"],expected_locations=sum(len(binary.expected_map(e["vertex_outputs"]))+len(binary.expected_map(e["fragment_inputs"])) for group in ex for e in group))
            observed=row["routes"];need(len(observed)==row["visitedRoutes"]<=len(keys),"unity_route_population")
            local=Counter()
            for (j,k),q in zip(keys,observed):
                need((q["pass"],q["ordinal"])==(j,k) and all(type(q[z]) is bool for z in ("preprocessSuccess","markerExact","compileSuccess","errors","exception")) and type(q["bytes"]) is int and 0<=q["bytes"]<=16*1024*1024,"unity_route_identity")
                if not(q["preprocessSuccess"] and q["markerExact"] and q["compileSuccess"] and not q["errors"] and not q["exception"] and q["bytes"]):
                    local["route_compile_or_marker_unproven"]+=1;parts[partition[j,k]]["route_compile_or_marker_unproven"]+=1;continue
                f=a.editor_private/("combined-%02d-%02d-%04d.bin"%(i,j,k))
                need(f.is_file() and not f.is_symlink() and f.stat().st_size==q["bytes"] and f.name not in seen,"unity_binary_identity")
                raw=f.read_bytes();need(hashlib.sha256(raw).hexdigest()==q["sha256"],"unity_binary_digest")
                seen.add(f.name);total+=len(raw);need(total<=512*1024*1024,"unity_binary_budget")
                state,c=binary.inspect(raw,a.decoder,Path(d),ex[j][k]);local[state]+=1;counts.update(c);parts[partition[j,k]][state]+=1;part_counts[partition[j,k]].update(c)
            if len(observed)<len(keys):
                local["route_not_visited"]+=len(keys)-len(observed)
                for key in keys[len(observed):]:parts[partition[key]]["route_not_visited"]+=1
            need(sum(local.values())==len(keys),"unity_binary_partition")
            row_ok=all(row[k] is True for k in ("identity","imported","serializedScope","complete")) and row["importHasError"] is False and row["actualPasses"]==len(routes)
            shaders["all_exact" if row_ok and local["unity_pair_exact_source_interface"]==len(keys) else "unproved"]+=1
            states.update(local)
    need(scope=={"shaders":sc["staged_shaders"],"passes":sc["staged_passes"],"routes":sc["staged_routes"],"renderer_weight":sc["staged_renderer_weight"],"expected_locations":sc["staged_expected_locations"]},"unity_staged_scope")
    states["source_wrapper_not_admitted"]+=sc.get("blocked_routes",0)
    parts["paired"]["source_wrapper_not_admitted"]+=sc.get("blocked_paired",0)
    parts["projected"]["source_wrapper_not_admitted"]+=sc.get("blocked_projected",0)
    need(sum(states.values())==270 and sum(parts["paired"].values())==218 and sum(parts["projected"].values())==52 and seen=={x.name for x in a.editor_private.glob("combined-*.bin")},"unity_binary_partition")
    out.update(status="OBSERVED_EXPANDED_PROJECTED_SHADER_UNITY_ANDROID_VULKAN_MODULES",phase="complete",source_unchanged=True,source_scope=s["source_scope"],stage_counts=sc,blocked_stage_categories=s["blocked_stage_categories"],route_module_states=dict(states),shader_interface_states=dict(shaders),interface_counts=dict(counts),private_binary_results_read=len(seen),paired_route_module_states=dict(parts["paired"]),projected_route_module_states=dict(parts["projected"]),paired_interface_counts=dict(part_counts["paired"]),projected_interface_counts=dict(part_counts["projected"]),all_218_exact_source_pair_unity_interfaces_verified=parts["paired"]["unity_pair_exact_source_interface"]==218,all_52_projected_candidate_unity_interfaces_verified=parts["projected"]["unity_pair_exact_source_interface"]==52,all_eight_complete_candidate_wrappers_verified=states["unity_pair_exact_source_interface"]==270 and shaders["all_exact"]==8,original_fragment_identity_proven=False,private_diagnostic_selectors_only=True,whole_program_equivalence_verified=False,original_runtime_keyword_route_verified=False)

class Controls(unittest.TestCase):
    def test_multi_subshader_layout(self):
        a=candidate.ANCHOR
        layout='Shader "Authored" { SubShader { Pass {\n'+a+'\n} } SubShader { Pass {\n'+a+'\n} } }'
        text=wrap(layout,[["float x;"],["float y;"]],[1,1])
        self.assertEqual(candidate.pass_coverage(text)["subshader_pass_counts"],[1,1])
        with self.assertRaises(ValueError):wrap(layout,[["float x;"],["float y;"]],[2])
    def test_compiler_interface(self):
        self.assertEqual(binary.compare({3:"vec4"},{3:"vec4"},{"vertex_outputs":{"3":"vec4"},"fragment_inputs":{"3":"vec4"}})[0],"unity_pair_exact_source_interface")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out","project","editor-private"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--zip2",type=Path);ap.add_argument("--decoder",type=Path)
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_EXPANDED_PROJECTED_SHADER_UNITY_ANDROID_VULKAN_MODULES",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        logdir=a.private if a.mode=="stage" else a.editor_private
        with (logdir/("expanded-projected-unity-"+a.mode+"-private.log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"stage":run,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("priority_prior","priority_instance","priority_scope","priority_material_tree","priority_baseline_scope","priority_shader_tree","priority_shader_importer","priority_program_table","priority_dummy_scope","priority_selection","priority_code_partition","priority_program_identity","priority_translation_partition","priority_source_hash","next_prior_receipt","next_prior_selection_drift","unity_prior_residual","unity_exact_source_scope","unity_pair_scope","unity_private_destination","unity_source_layout","unity_translation","unity_source_pins","unity_source_interface","unity_marker_scope","unity_stage_receipt","unity_report_guard","unity_environment","unity_wrapper_identity","unity_route_scope","unity_expected_locations","unity_route_population","unity_route_identity","unity_binary_identity","unity_binary_digest","unity_binary_budget","unity_binary_partition","unity_prior_compiler","unity_prior_scope","unity_residual_scope","unity_residual_pass_scope","unity_stage_partition","unity_no_admitted_wrapper","unity_staged_scope","projection_prior_actual","projection_orphan_scope","projection_identity","projection_partition","projection_expected_location_scope"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_EXPANDED_PROJECTED_SHADER_UNITY_MODULES "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

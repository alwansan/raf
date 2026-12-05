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
from scripts.gt_original_921_keyword_routes import keyword_routes,shaderlab_layout,routed_stage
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

FIVE=("DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON")

def public_mask(parsed,meta):
    active=orphan.structure.indices(meta)
    names={parsed["m_KeywordNames"][i] for i in active}
    need(names<=set(FIVE),"pass0_private_keyword")
    return sum(1<<i for i,n in enumerate(FIVE) if n in names)

def engine_block(codes,masks):
    need(len(codes)==len(masks)==16 and set(masks)==set(range(1,32,2)),"pass0_public_mask_population")
    clauses=[dict(enabled=[n for i,n in enumerate(FIVE) if m&(1<<i)],program=j) for j,m in enumerate(masks)]
    body=routed_stage(clauses,FIVE,dict(enumerate(codes)))
    # Unmapped full public mask must fail, never draw a substitute branch.
    return "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma only_renderers vulkan","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan","#pragma multi_compile_fwdbase","#pragma multi_compile_instancing",body,"ENDHLSL"])

def wrapper(layout,codes,subcounts,masks=None):
    blocks=layout.split(candidate.ANCHOR)
    need(len(blocks)==5 and len(codes)==4 and sum(subcounts)==4,"pass0_layout")
    text=blocks[0]
    for i,group in enumerate(codes):
        text+=(engine_block(group,masks) if i==0 and masks is not None else candidate.selector_block(i,group))+blocks[i+1]
    # Distinct hidden diagnostic names avoid ambiguous Shader.Find/import.
    name="Hidden/GT/PriorityPass0Engine" if masks is not None else "Hidden/GT/PriorityPass0Explicit"
    header=re.compile(r'(?m)^Shader "(?:[^"\\\r\n]|\\["\\])*" \{')
    # Match only the generated layout header, before any stage body is attached.
    need(len(header.findall(blocks[0]))==1,"pass0_shader_header")
    text,n=header.subn(lambda _: "Shader "+json.dumps(name)+" {",text,count=1)
    need(n==1,"pass0_shader_header")
    need(len(text.encode("utf8"))<=candidate.MAX_WRAPPER_BYTES,"pass0_wrapper_budget")
    q=candidate.pass_coverage(text)
    need(q["subshader_pass_counts"]==subcounts and q["all_passes_programmed"] and q["passes_with_complete_program"]==4,"pass0_layout")
    return text

def run(a,out):
    verify_api_calibration()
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
    latest=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/priority-keyword-mask-relation-actual-47512191867.json").read_text())
    z=latest["observed"]
    need(latest["actual_run"]==47512191867 and z["source_unchanged"] is True and z["pass_reports"][0]["five_bit_keyword_count"]==5 and z["pass_reports"][0]["private_or_unclassified_keyword_count"]==0 and z["pass_reports"][0]["other_public_engine_keyword_count"]==0 and z["pass_reports"][0]["paired_routes"]==8 and z["pass_reports"][0]["projected_candidates"]==8 and z["pass_reports"][0]["mask_counts"]["singleton_masks"]==16,"pass0_prior_mask")
    earlier=z["pass_reports"][0]["public_mask_groups"]
    need({x["mask"] for x in earlier}==set(range(1,32,2)) and all(x["paired"]+x["projected_candidate"]==1 for x in earlier),"pass0_prior_mask")
    key=excluded
    parsed,table=trees[key];rows,codes,pairs=cohort[key]
    subcounts=[len(x["m_Passes"]) for x in parsed["m_SubShaders"]]
    need(sum(subcounts)==4 and len(pairs)==33 and len(rows)==74 and weights[key]==5883,"pass0_source_scope")
    need(all(p["m_Type"]==0 for s in parsed["m_SubShaders"] for p in s["m_Passes"]),"pass0_source_scope")
    pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
    packet,_=keyword_routes(parsed,pairlist,orphans,passes)
    routes=candidate.exact_route_pairs(parsed,rows,pairs,packet)
    scopes=[(s,j) for s,n in enumerate(subcounts) for j in range(n)]
    need(list(routes)==scopes and len(routes[scopes[0]])==8 and sum(map(len,routes.values()))==33 and len(orphans)==8,"pass0_source_scope")
    layout,_=shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    meta=lambda k:json.loads(rows[k][0])
    used={x for pair in pairs for x in pair};missing=[o for o in rows if o not in used]
    need(len(missing)==8 and all(o[2]==1 and o[:2]==scopes[0] for o in missing),"pass0_projection_scope")
    projected=[]
    for o in missing:
        state,v,f,bit=orphan.project(o,routes[o[:2]],meta,parsed["m_KeywordNames"])
        need(state=="vertexlight_projection_candidate" and bit=="VERTEXLIGHT_ON" and orphan.verify_varyings(codes[rows[o][2]],codes[rows[f][2]])>=0,"pass0_projection_identity")
        projected.append((o,f))
    masks=[public_mask(parsed,meta(v)) for v,f in list(routes[scopes[0]])+projected]
    need(set(masks)==set(range(1,32,2)) and len(masks)==16 and all(m&8==0 for m in masks[:8]) and all(m&8 for m in masks[8:]),"pass0_mask_partition")
    need({(m,int(i<8),int(i>=8)) for i,m in enumerate(masks)}=={(x["mask"],x["paired"],x["projected_candidate"]) for x in earlier},"pass0_mask_drift")
    assets=a.project/"Assets"/"GTPrivateArray"
    need(a.project.is_dir() and a.editor_private.is_dir() and not assets.exists() and not (a.editor_private/"compile-plan.json").exists(),"pass0_destination")
    assets.mkdir(mode=0o700)
    out["phase"]="translate_priority"
    pass_codes=[];expected=[];cache={}
    with tempfile.TemporaryDirectory(prefix="priority-engine-route-private-",dir=p) as tmp:
        work=Path(tmp);dirs,results=translated(codes,work/"programs")
        need(all(v==tr.STATES[0] for v in results.values()),"pass0_translation")
        for flat,coord in enumerate(scopes):
            group=list(routes[coord])+(projected if flat==0 else [])
            texts=[];interfaces=[]
            for ordinal,(v,f) in enumerate(group):
                _,body,original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
                spans,_=pin.combined_pin_spans(body,original)
                need(len(spans)==sum(map(len,original)),"pass0_pins")
                body=markers.marked(body,flat,ordinal);texts.append(body)
                if flat==0:
                    with tempfile.TemporaryDirectory(prefix="pair-",dir=work) as d:
                        _,vs,_=pin.compile_one(body,1,Path(d),"expected-vs")
                        _,fs,_=pin.compile_one(body,0,Path(d),"expected-fs")
                    need(set(vs)==original[0] and set(fs)==original[1] and all(vs.get(k)==t for k,t in fs.items()),"pass0_interface")
                    interfaces.append(dict(vertex_outputs=vs,fragment_inputs=fs))
            pass_codes.append(texts)
            if flat==0:expected=interfaces
    need(len(expected)==16 and sum(map(len,pass_codes))==41,"pass0_expected")
    out["phase"]="wrap_priority"
    items=[]
    for i,engine in enumerate((False,True)):
        text=wrapper(layout,pass_codes,subcounts,masks if engine else None)
        need(len(markers.MARKER.findall(text))==len(set(markers.MARKER.findall(text)))==41,"pass0_marker_scope")
        raw=text.encode("utf8");asset="Assets/GTPrivateArray/%02d.shader"%i
        (a.project/asset).write_bytes(raw)
        items.append(dict(asset=asset,sha256=hashlib.sha256(raw).hexdigest(),routes=[len(x) for x in pass_codes],subPassCounts=subcounts,consumers=5883,masks=masks,engineRouted=engine,expected_interfaces=expected))
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"priority_source_hash")
    (a.editor_private/"compile-plan.json").write_text(json.dumps(dict(schema=1,shaders=items)),encoding="utf8")
    out.update(status="STAGED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE",phase="complete",source_unchanged=True,source_scope=dict(shaders=1,passes=4,paired_routes=8,projected_candidates=8,renderer_weight=5883),diagnostic_wrappers=2,requested_masks=sorted(masks),expected_interface_locations=sum(len(e["vertex_outputs"])+len(e["fragment_inputs"]) for e in expected),other_passes_preserved_as_explicit_controls=3)

def verify_api_calibration():
    r=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/unity-variant-api-actual-47380685020.json").read_text());q=r["observed"]
    need(r["actual_run"]==47380685020 and q["source_free"] is True and len(q["rows"])==16,"pass0_api_calibration")
    rows=[x for x in q["rows"] if x["target"]==0 and x["external"]==0]
    need({(x["route"],x["stage"]) for x in rows}=={(0,0),(0,1),(1,0),(1,1)} and len(rows)==4,"pass0_api_calibration")
    for x in rows:
        need(x["preprocessSuccess"] and x["compileSuccess"] and not x["exception"] and x["errors"]==0,"pass0_api_calibration")
        if x["stage"]==0:
            need(x["markerExact"] and x["format"]=="bare_snippet_table" and x["module_count"]==2 and x["validated_vertex_modules"]==x["validated_fragment_modules"]==1,"pass0_api_calibration")
        else:
            need(x["preprocessLength"]==x["byteCount"]==x["markerCount"]==0 and not x["markerExact"] and x["format"]=="empty","pass0_api_calibration")

def fragment_api_state(q):
    if q["fragmentPreprocessException"]:return "fragment_api_exception"
    if not q["fragmentPreprocessSuccess"] or q["fragmentPreprocessErrors"]:return "fragment_api_error"
    if q["fragmentPreprocessLength"]==0:return "calibrated_empty_fragment_preprocess"
    return "fragment_marker_exact" if q["fragmentMarkerExact"] else "nonempty_fragment_marker_unproved"

def combined_gate(q):
    return q["preprocessSuccess"] and q["markerExact"] and q["compileSuccess"] and not q["errors"] and not q["exception"] and q["compilerByteCount"]>0 and q["bytes"]==q["compilerByteCount"]

def audit(a,out):
    verify_api_calibration()
    s=json.loads(a.receipt.read_text())
    need(s["status"]=="STAGED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE" and s["source_unchanged"] is True,"pass0_stage_receipt")
    plan=json.loads((a.editor_private/"compile-plan.json").read_text())
    r=json.loads((a.editor_private/"gpu-result.json").read_text())
    need(plan["schema"]==1 and len(plan["shaders"])==len(r["rows"])==2 and r["runId"]==os.environ["GT_MIP_RUN_ID"] and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True,"pass0_editor_guard")
    need(r["phase"]=="complete" and all(r[k] is True for k in ("vulkan","cleanup","planScope")) and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles")) and r["projectColorSpace"]==r["activeColorSpace"]==1,"pass0_editor_environment")
    items=plan["shaders"];masks=items[0]["masks"];expected=items[0]["expected_interfaces"]
    need(len(masks)==len(expected)==16 and set(masks)==set(range(1,32,2)) and items[1]["masks"]==masks and items[1]["expected_interfaces"]==expected,"pass0_plan_identity")
    seen=set();reports=[];observed=[{},{}];counts=[Counter(),Counter()];parts=[Counter(),Counter()]
    with tempfile.TemporaryDirectory(prefix="priority-public-engine-audit-",dir=a.editor_private) as d:
        for i,(item,row) in enumerate(zip(items,r["rows"],strict=True)):
            asset="Assets/GTPrivateArray/%02d.shader"%i
            need(item["asset"]==asset and row["shaderIndex"]==i and item["engineRouted"] is bool(i) and hashlib.sha256((a.project/asset).read_bytes()).hexdigest()==item["sha256"],"pass0_wrapper_identity")
            rr=row["routes"];need(len(rr)==row["visitedRoutes"]<=16,"pass0_route_population")
            states=Counter();api_counts=Counter();route_rows=[]
            for j,q in enumerate(rr):
                need((q["pass"],q["ordinal"],q["mask"])==(0,j,masks[j]) and all(type(q[k]) is bool for k in ("preprocessSuccess","markerExact","fragmentPreprocessSuccess","fragmentMarkerExact","fragmentPreprocessErrors","fragmentPreprocessException","compileSuccess","errors","exception")) and type(q["bytes"]) is int and 0<=q["bytes"]<=16*1024*1024,"pass0_route_identity")
                need(all(type(q[k]) is int and 0<=q[k]<=64*1024*1024 for k in ("vertexPreprocessLength","fragmentPreprocessLength","vertexMarkerCount","fragmentMarkerCount")) and type(q["compilerByteCount"]) is int and 0<=q["compilerByteCount"]<=16*1024*1024 and (q["bytes"]==0 or q["bytes"]==q["compilerByteCount"]),"pass0_route_counts")
                frag_state=fragment_api_state(q);api_counts[frag_state]+=1
                if not combined_gate(q):
                    state="route_compiler_or_combined_marker_unproved"
                else:
                    file=a.editor_private/("combined-%02d-00-%04d.bin"%(i,j))
                    need(file.is_file() and not file.is_symlink() and file.name not in seen and file.stat().st_size==q["bytes"],"pass0_binary_identity")
                    raw=file.read_bytes();need(hashlib.sha256(raw).hexdigest()==q["sha256"],"pass0_binary_digest")
                    seen.add(file.name)
                    state,c=binary.inspect(raw,a.decoder,Path(d),expected[j]);counts[i].update(c)
                    if state=="unity_pair_exact_source_interface":observed[i][j]=q["sha256"]
                route_rows.append(dict(mask=masks[j],partition="paired" if j<8 else "projected_candidate",combined_preprocess=q["preprocessSuccess"],combined_marker_exact=q["markerExact"],combined_compile=q["compileSuccess"],combined_nonempty=q["compilerByteCount"]>0,combined_error=q["errors"],combined_exception=q["exception"],fragment_api_state=frag_state,combined_module_state=state))
                states[state]+=1
                parts[i][("paired_" if j<8 else "projected_")+state]+=1
            for j in range(len(rr),16):
                states["route_not_visited"]+=1;parts[i][("paired_" if j<8 else "projected_")+"route_not_visited"]+=1
            need(sum(states.values())==16,"pass0_route_partition")
            reports.append(dict(arm="engine_pragma" if i else "explicit_selector",shader_imported=row["imported"],import_has_error=row["importHasError"],serialized_scope=row["serializedScope"],actual_passes=row["actualPasses"],observed_routes=len(rr),states=dict(states),partition=dict(parts[i]),interface_counts=dict(counts[i]),fragment_api_states=dict(api_counts),route_observations=route_rows))
    need(seen=={x.name for x in a.editor_private.glob("combined-*.bin")},"pass0_binary_partition")
    common=set(observed[0])&set(observed[1]);matches=sum(observed[0][j]==observed[1][j] for j in common)
    out.update(status="OBSERVED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE",phase="complete",source_unchanged=True,source_scope=s["source_scope"],arms=reports,common_exact_interface_routes=len(common),common_exact_paired_routes=sum(j<8 for j in common),common_exact_projected_candidates=sum(j>=8 for j in common),whole_combined_container_byte_equal=matches,whole_combined_container_byte_different=len(common)-matches,calibrated_combined_api_run=47380685020,fragment_preprocess_is_separate_observation=True,all_engine_routes_compiler_and_interface_verified=len(common)==16 and all(q["shader_imported"] and not q["import_has_error"] and q["serialized_scope"] and q["actual_passes"]==4 for q in reports),original_fragment_identity_proven=False,original_runtime_keyword_route_verified=False,whole_program_equivalence_verified=False)

class Controls(unittest.TestCase):
    def test_combined_and_empty_fragment(self):
        q=dict(preprocessSuccess=True,markerExact=True,compileSuccess=True,errors=False,exception=False,compilerByteCount=12,bytes=12,fragmentPreprocessException=False,fragmentPreprocessSuccess=True,fragmentPreprocessErrors=False,fragmentPreprocessLength=0,fragmentMarkerExact=False)
        self.assertTrue(combined_gate(q))
        self.assertEqual(fragment_api_state(q),"calibrated_empty_fragment_preprocess")
        q["markerExact"]=False;self.assertFalse(combined_gate(q))
    def test_combined_binary_required(self):
        q=dict(preprocessSuccess=True,markerExact=True,compileSuccess=True,errors=False,exception=False,compilerByteCount=12,bytes=0)
        self.assertFalse(combined_gate(q))
        q["bytes"]=12;q["errors"]=True;self.assertFalse(combined_gate(q))
    def test_fragment_api_not_inferred(self):
        q=dict(fragmentPreprocessException=False,fragmentPreprocessSuccess=True,fragmentPreprocessErrors=False,fragmentPreprocessLength=32,fragmentMarkerExact=False)
        self.assertEqual(fragment_api_state(q),"nonempty_fragment_marker_unproved")
        q["fragmentMarkerExact"]=True;self.assertEqual(fragment_api_state(q),"fragment_marker_exact")
        q["fragmentPreprocessException"]=True;self.assertEqual(fragment_api_state(q),"fragment_api_exception")
    def test_masks(self):
        parsed={"m_KeywordNames":list(FIVE)}
        self.assertEqual(public_mask(parsed,{"m_KeywordIndices":[0,2]}),5)
    def test_private_keyword(self):
        with self.assertRaisesRegex(ValueError,"pass0_private_keyword"):
            public_mask({"m_KeywordNames":["PRIVATE"]},{"m_KeywordIndices":[0]})
    def test_engine_router(self):
        t=engine_block(["float marker%d;"%i for i in range(16)],list(range(1,32,2)))
        self.assertIn("#pragma multi_compile_fwdbase",t)
        self.assertIn("#pragma multi_compile_instancing",t)
        self.assertEqual(t.count("#error Unmapped_original_keyword_set"),1)
        self.assertEqual(t.count("float marker"),16)
    def test_reject_duplicate_mask(self):
        with self.assertRaisesRegex(ValueError,"pass0_public_mask_population"):
            engine_block(["float x;"]*16,[1]*16)
    def test_wrapper_names(self):
        a=candidate.ANCHOR
        layout='Shader "Authored" { SubShader { '+('Pass {\n'+a+'\n} ')*4+'} }'
        codes=[["float x;"]*16]+[["float x;"]]*3
        x=wrapper(layout,codes,[4]);y=wrapper(layout,codes,[4],list(range(1,32,2)))
        self.assertIn("Hidden/GT/PriorityPass0Explicit",x)
        self.assertIn("Hidden/GT/PriorityPass0Engine",y)
    def test_wrapper_original_shape_lowercase_n_and_escaped_name(self):
        a=candidate.ANCHOR
        from scripts.w1_depth_shaderlab import quoted
        for original in ('Authored/engine_name','Authored/normal\\name"quoted','Authored/normal'):
            header="Shader "+quoted(original)+" {"
            layout="// Private layout fragment.\n"+header+"\nSubShader { "+("Pass {\n"+a+"\n} ")*4+"} }"
            text=wrapper(layout,[["float x;"]*16]+[["float x;"]]*3,[4],list(range(1,32,2)))
            self.assertNotIn(header,text)
            self.assertIn('Shader "Hidden/GT/PriorityPass0Engine" {',text)
    def test_wrapper_missing_header_rejected(self):
        a=candidate.ANCHOR
        layout='NotShader "Authored" { SubShader { '+('Pass {\n'+a+'\n} ')*4+'} }'
        with self.assertRaisesRegex(ValueError,"pass0_shader_header"):
            wrapper(layout,[["float x;"]*16]+[["float x;"]]*3,[4])

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out","project","editor-private"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--zip2",type=Path);ap.add_argument("--decoder",type=Path)
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE",phase="start",original_identifiers_exported=False,original_payload_exported=False,original_fragment_identity_proven=False,original_runtime_keyword_route_verified=False,production=False,device=False,XAPK=False)
    try:
        logdir=a.private if a.mode=="stage" else a.editor_private
        with (logdir/("priority-public-engine-"+a.mode+"-private.log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"stage":run,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"(?:pass0|priority|next|unity|projection)_[a-z_]{1,80}",ex.args[0]):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_PRIORITY_PUBLIC_ENGINE_ROUTE "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())

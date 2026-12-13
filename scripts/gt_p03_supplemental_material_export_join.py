#!/usr/bin/env python3
"""P03/P05: join supplemental original Material PPtrs to same-export actual shader assignments.
No alias is promoted to an authenticated native-engine binding. Only safe aggregates.
"""
import argparse,contextlib,gc,hashlib,json,re
from collections import Counter
from pathlib import Path
from scripts import gt_p03_shader_dependency_graph as dep
from scripts import gt_p03_full_native_export_audit as full
from scripts import gt_zip2_payloads as zip2
from scripts import verify_export_lineage as lineage
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.w1_audit_export_material_shaders import ENGINE

PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-expanded-shader-pointer-closure-actual-49067826587.json")
POLICY=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-production-shaped-array-policy-bundle-actual-49064482259.json")
def need(ok,code):
    if not ok:raise ValueError(code)
def canon(q):
    return "sha256:"+hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def admission():
    g=json.loads(PROOF.read_text());p=json.loads(POLICY.read_text())
    need(g["run"]==49067826587 and g["conclusion"]=="success" and g["artifact_digest_locally_verified"] and g["artifact_crc_verified"] and canon(g["observed"])==g["canonical_observed_json_digest"],"graph_receipt")
    e=g["observed"]["expanded_shader_graph"]
    need(e["known_shader_objects"]==225 and e["expanded_pointer_closure_shaders"]==12 and e["material_alias_metadata_rows"]=={"nonzero_guid_without_exact_path_cohort_match":14},"graph_scope")
    need(p["run"]==49064482259 and p["conclusion"]=="success" and p["artifact_digest_locally_verified"] and p["artifact_crc_verified"],"policy_receipt")
    for k,h in p["canonical_digests"].items():need(canon(p[k])==h,"policy_digest")
    return g,p
def traces(doc):
    need(type(doc) is dict and doc.get("schema_version")==1 and isinstance(doc.get("export_instance"),str) and re.fullmatch("[0-9a-f]{32}",doc["export_instance"]) is not None and isinstance(doc.get("objects"),list) and 0<len(doc["objects"])<=250000,"trace_schema")
    mats={};shaders={}
    for r in doc["objects"]:
        if r.get("class_id") not in (21,48):continue
        k=lineage.identity(r["source"]);target=lineage.pointer(r["export"])
        if r["class_id"]==48:
            need(k not in shaders,"duplicate_shader_trace");shaders[k]=target
        else:
            need(k not in mats,"duplicate_material_trace");mats[k]=r
    return mats,shaders
def compare(selected,mats,shaders,actual,fonts,source_fonts):
    # Candidate PathID/class was verified privately from pinned original provider.
    # Actual export lineage is an independent observation, not a native alias proof.
    out={}
    for scope,rows in selected.items():
        source=Counter();assignment=Counter();target_kind=Counter();seen=set()
        for key,expected in rows.items():
            r=mats.get(key)
            if r is None:source["material_trace_missing"]+=1;assignment["not_admitted"]+=1;continue
            ss=r.get("shader_source")
            if ss is None:source["shader_source_null"]+=1;assignment["not_admitted"]+=1;continue
            got=lineage.identity(ss)
            if got!=expected:source["different_traced_source"]+=1;assignment["not_admitted"]+=1;continue
            source["candidate_source_identity_matches_trace"]+=1
            shader=lineage.pointer(r["shader_export"])
            if got not in shaders:assignment["shader_trace_missing"]+=1;continue
            if shaders[got]!=shader:assignment["shader_trace_pointer_mismatch"]+=1;continue
            target=lineage.pointer(r["export"])
            if shader[1] in ENGINE and shader[2]=="0":
                target_kind["engine_pointer"]+=1
            elif shader[2]=="3" and shader[0]==4800000:target_kind["custom_shader_pointer"]+=1
            else:target_kind["other_pointer"]+=1
            if target[1] in ENGINE and target[2]=="0" and r.get("exportable") is False:
                assignment["engine_material_redirect_no_yaml"]+=1;continue
            if r.get("collection_type")=="AssetRipper.Export.UnityProjects.Miscellaneous.FontAssetExportCollection":
                fp=lineage.pointer(r["font_export"]);fk=lineage.identity(r["font_source"]);sha=r["font_data_sha256"]
                if fp==(12800000,target[1],"3") and target[0]==2100000 and target[2]=="3" and target[:2] not in actual and re.fullmatch("[0-9a-f]{64}",sha) and fonts.get(fp)==sha and source_fonts.get(fk)==sha:
                    assignment["exact_font_bytes_importer_no_yaml_shader"]+=1
                else:assignment["font_importer_mismatch"]+=1
                continue
            if target[2] not in ("2","3"):assignment["unsupported_material_pointer"]+=1;continue
            mk=target[:2]
            need(mk not in seen,"duplicate_selected_material_target");seen.add(mk)
            if mk not in actual:assignment["actual_material_document_missing"]+=1
            elif actual[mk]!=shader:assignment["actual_material_shader_pointer_mismatch"]+=1
            else:assignment["exact_trace_and_actual_yaml_shader_pointer"]+=1
        need(sum(source.values())==sum(assignment.values())==len(rows),"join_partition")
        out[scope]=dict(selected=len(rows),source_trace_rows=dict(source),assignment_rows=dict(assignment),shader_target_kinds=dict(target_kind))
    return out
def selftest():
    admission()
    k=("level0",1);sh=("unity_builtin_extra",9);dst=(2100000,"a"*32,"2");sp=(9,"0000000000000000f000000000000000","0")
    def ident(k):return dict(owner=k[0],path_id=k[1])
    def ptr(k):return dict(file_id=k[0],guid=k[1],type=int(k[2]))
    r=dict(source=ident(k),shader_source=ident(sh),shader_export=ptr(sp),export=ptr(dst),exportable=True,class_id=21)
    doc=dict(schema_version=1,export_instance="b"*32,objects=[r,dict(source=ident(sh),export=ptr(sp),class_id=48)])
    m,s=traces(doc);sel={"alias":{k:sh}}
    def run(m=m,s=s,a={dst[:2]:sp}):return compare(sel,m,s,a,{}, {})["alias"]
    assert run()["assignment_rows"]=={"exact_trace_and_actual_yaml_shader_pointer":1}
    assert run(m={})["source_trace_rows"]=={"material_trace_missing":1}
    assert run(m={k:dict(r,shader_source=None)})["source_trace_rows"]=={"shader_source_null":1}
    assert run(m={k:dict(r,shader_source=ident(("other",9)))})["source_trace_rows"]=={"different_traced_source":1}
    assert run(s={})["assignment_rows"]=={"shader_trace_missing":1}
    assert run(s={sh:(10,sp[1],"0")})["assignment_rows"]=={"shader_trace_pointer_mismatch":1}
    assert run(a={})["assignment_rows"]=={"actual_material_document_missing":1}
    assert run(a={dst[:2]:(10,sp[1],"0")})["assignment_rows"]=={"actual_material_shader_pointer_mismatch":1}
    assert run(m={k:dict(r,export=ptr((1,sp[1],"0")),exportable=False)})["assignment_rows"]=={"engine_material_redirect_no_yaml":1}
    fk=("level0",2);sha="c"*64;fp=(12800000,dst[1],"3")
    fr=dict(r,export=ptr((2100000,dst[1],"3")),collection_type="AssetRipper.Export.UnityProjects.Miscellaneous.FontAssetExportCollection",font_export=ptr(fp),font_source=ident(fk),font_data_sha256=sha)
    assert compare(sel,{k:fr},s,{}, {fp:sha},{fk:sha})["alias"]["assignment_rows"]=={"exact_font_bytes_importer_no_yaml_shader":1}
    assert compare(sel,{k:fr},s,{}, {fp:sha},{fk:"d"*64})["alias"]["assignment_rows"]=={"font_importer_mismatch":1}
    try:traces(dict(doc,objects=[r,r]))
    except ValueError:pass
    else:raise AssertionError("duplicate admitted")
    print("GT_P03_SUPPLEMENTAL_EXPORT_JOIN_CONTROLS_PASS")
def actual(a):
    import UnityPy
    g,p=admission()
    need(json.loads(a.source_report.read_text())==p["source"] and json.loads(a.shape_report.read_text())==p["shape"],"exact_prior_full_input_shape")
    pins=zip2.manifest(a.checkout)
    paths={o:a.source/o for o in dep.OWNERS}
    paths.update({o:a.supplemental/o for o in dep.SUPPLEMENTAL})
    for o,f in paths.items():need(zip2.fingerprint(f)==pins["Raft_Data/"+o][1:],"source_pin")
    known=set();materials={};tables={};types={};source_fonts={}
    for o,f in sorted(paths.items()):
        env=UnityPy.load(str(f));tables[o]=[x.path for x in env.file.externals]
        if o in dep.SUPPLEMENTAL:types[o]={pid:ob.type.name for pid,ob in env.file.objects.items()}
        for pid,ob in env.file.objects.items():
            k=(o,pid)
            if ob.type.name=="Shader":known.add(k)
            elif ob.type.name=="Material" and o in dep.OWNERS:materials[k]=dep.typed_pointer(ob.read_typetree(check_read=False)["m_Shader"])
            elif ob.type.name=="Font":source_fonts[(Path(o).name,pid)]=hashlib.sha256(bytes(ob.read_typetree()["m_FontData"])).hexdigest()
        del env;gc.collect()
    need(len(known)==225 and len(materials)==1556,"source_population")
    selected={"exact_path":{},"name_only_alias":{}};counts=Counter()
    for k,ptr in materials.items():
        target,how=dep.resolve(k[0],ptr,tables)
        if target in known:counts["prior_owner_exact"]+=1;continue
        code=dep.supplemental_pointer(k[0],ptr,tables,types)
        counts[code]+=1
        if code not in ("exact_path_shader_object","name_only_candidate_shader_object"):continue
        raw=tables[k[0]][ptr[0]-1].replace("\\","/")
        matches=[o for o in dep.SUPPLEMENTAL if raw in (o,"Raft_Data/"+o)] if code=="exact_path_shader_object" else [o for o in dep.SUPPLEMENTAL if raw.rsplit("/",1)[-1].casefold()==o.rsplit("/",1)[-1].casefold()]
        need(len(matches)==1 and (matches[0],ptr[1]) in known,"source_candidate")
        scope="exact_path" if code=="exact_path_shader_object" else "name_only_alias"
        selected[scope][(Path(k[0]).name,k[1])]=(Path(matches[0]).name,ptr[1])
    need(counts=={"prior_owner_exact":1540,"exact_path_shader_object":2,"name_only_candidate_shader_object":14},"source_partition")
    trace=json.loads(pixels.bounded_snapshot(a.trace,64*1024**2));m,s=traces(trace)
    before=full.inventory(a.project)
    graph=lineage.actual_graph(a.project);actual={}
    for k,v in graph.items():
        need(k[:2] not in actual,"actual_material_duplicate");actual[k[:2]]=v
    need(len(actual)==1536,"actual_material_population")
    fonts=lineage.font_importers(a.project)
    result=compare(selected,m,s,actual,fonts,source_fonts)
    need(full.inventory(a.project)==before,"project_mutation")
    need(all(zip2.fingerprint(f)==pins["Raft_Data/"+o][1:] for o,f in paths.items()),"source_mutation")
    return dict(status="OBSERVED_P03_SUPPLEMENTAL_MATERIAL_SAME_EXPORT_JOIN",exact_prior_full_input_shape=True,
        source_owner_files=len(paths),source_shader_objects=len(known),source_materials=len(materials),actual_export_material_documents=len(actual),
        source_pointer_rows=dict(counts),cohorts=result,source_and_project_unchanged=True,same_export_trace_observed=True,
        source_alias_promoted_to_native_identity=False,shader_program_or_runtime_binding_verified=False,original_identifiers_published=False,original_payloads_published=False,
        production_workflow_executed=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.project),"unsafe_paths")
        for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out):zip2.safe(x)
        with (a.out.parent/"gt-p03-supplemental-export-join-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P03_SUPPLEMENTAL_EXPORT_JOIN_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        safe={"graph_receipt","graph_scope","policy_receipt","policy_digest","trace_schema","duplicate_shader_trace","duplicate_material_trace","duplicate_selected_material_target","join_partition","exact_prior_full_input_shape","source_pin","source_population","source_candidate","source_partition","actual_material_duplicate","actual_material_population","project_mutation","source_mutation","unsafe_paths"}
        print("GT_P03_SUPPLEMENTAL_EXPORT_JOIN_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

#!/usr/bin/env python3
"""P05 exact selected source/export material values and texture lineage.
Classify observed mismatches separately from unproven targets. No asset writes,
no runtime binding or texture pixel claim, no private identifiers in output.
"""
import argparse,contextlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_same_export_material as same
from scripts import gt_p05_weighted_same_export_shader_priority as raw
from scripts import b05_verify_material_texenv_bindings as tex
from scripts import b22_verify_material_scalars as scalars
from scripts import b44_verify_material_colors as colors
from scripts import gt_external_original_texture_links as external
from scripts import verify_export_lineage as lineage
need=raw.need
RAW=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-raw-install-actual-49092055701.json")
PROPS=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-property-join-actual-49093056883.json")
SAME=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-same-export-material-actual-49084754602.json")

def admission():
    r=json.loads(RAW.read_text());p=json.loads(PROPS.read_text());s=json.loads(SAME.read_text())
    need(r["run"]==49092055701 and r["head"]=="8251daa992fe575acd610119d584543e85af5a8e" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["observed"]["original_guid_preserved"] and r["observed"]["rollback_entire_asset_inventory_exact"],"raw_receipt")
    need(p["run"]==49093056883 and p["head"]=="dafd233255c4fbf3ab1bf843912604929a371066" and p["conclusion"]=="success" and p["independent_aggregate_pass"] and p["cleanup_pass"] and p["observed"]["material_declared_partition"]["matched"]==27,"property_receipt")
    need(s["run"]==49084754602 and s["conclusion"]=="success" and s["observed"]["exact_same_raw_export_shader48_guid_verified"],"same_receipt")
    return s["observed"],p["observed"]

def map_delta(a,b,equal):
    common=a.keys()&b.keys()
    return dict(source=len(a),export=len(b),compared=len(common),missing=len(a.keys()-b.keys()),extra=len(b.keys()-a.keys()),mismatches=sum(not equal(a[k],b[k]) for k in common))

def rgba_equal(a,b):
    return all(math.isclose(x,y,rel_tol=2e-6,abs_tol=2e-5) for x,y in zip(a,b,strict=True))

def uv_equal(a,b):
    return a is not None and b is not None and all(math.isclose(x,y,rel_tol=1e-6,abs_tol=1e-6) for x,y in zip(a,b,strict=True))

def classify_pointer(source,actual,material_guid,expected,local_class,target_class,meta_exists):
    # Source pathID 0 is not a default texture evaluation.
    if source[1]==0:return "null_exact" if actual[0]==0 else "null_to_bound"
    if actual[0]==0:return "bound_to_null"
    if expected is None or expected[2] not in (2,3) or expected[1] in {tex.ZERO_GUID,*tex.ENGINE}:return "unproven_trace"
    if actual[2]==0:
        if actual[1]!=tex.ZERO_GUID or (actual[0],material_guid)!=expected[:2]:return "wrong_pointer"
        return "exact_local_document" if local_class==target_class and meta_exists else "unproven_document"
    if actual!=expected:return "wrong_pointer"
    return "exact_external_trace_meta" if meta_exists else "unproven_meta"

def selftest():
    admission()
    need(map_delta({"a":1,"b":2},{"a":2,"c":3},lambda a,b:a==b)==dict(source=2,export=2,compared=1,missing=1,extra=1,mismatches=1),"map_control")
    g="1"*32;e=(28,g,3)
    need(classify_pointer((0,1),e,g,e,None,28,True)=="exact_external_trace_meta","pointer_control")
    need(classify_pointer((0,1),(28,tex.ZERO_GUID,0),g,e,28,28,True)=="exact_local_document","local_control")
    need(classify_pointer((0,1),(28,tex.ZERO_GUID,0),g,e,21,28,True)=="unproven_document","class_control")
    need(classify_pointer((0,1),e,g,None,None,28,True)=="unproven_trace","trace_control")
    need(classify_pointer((0,1),(29,g,3),g,e,None,28,True)=="wrong_pointer","wrong_control")
    need(classify_pointer((0,0),(0,tex.ZERO_GUID,0),g,None,None,None,False)=="null_exact","null_control")
    need(not uv_equal((1,1,0,0),(1,1,0,1)) and uv_equal((1,1,0,0),(1,1,0,0)),"uv_control")
    print("GT_P05_MATERIAL_VALUES_CONTROLS_PASS")

def private_docs(project,selected):
    import yaml
    class Strict(yaml.SafeLoader):
        def construct_mapping(self,node,deep=False):
            result={}
            for k,v in node.value:
                key=self.construct_object(k,deep=deep)
                need(key not in result,"duplicate_yaml_key")
                result[key]=self.construct_object(v,deep=deep)
            return result
    metas=defaultdict(list)
    entries=sorted((project/"Assets").rglob("*"))
    need(len(entries)<=raw.quality.MAX_INVENTORY and all(not x.is_symlink() for x in entries),"asset_tree")
    for x in entries:
        if x.is_file() and x.suffix==".meta":
            need(x.stat().st_size<=8*1024*1024,"meta_budget")
            ids=colors.GUID.findall(x.read_text(encoding="utf-8-sig"))
            if len(ids)==1:metas[ids[0].lower()].append(x)
    materials={};local={}
    for guid in sorted({k[1] for k in selected}):
        need(len(metas[guid])==1,"material_meta")
        file=metas[guid][0].with_suffix("")
        need(file.is_file() and file.stat().st_size<=256*1024*1024,"material_container")
        text=file.read_text(encoding="utf-8-sig");headers=list(colors.ALL_HEADER.finditer(text))
        seen=set()
        for i,h in enumerate(headers):
            m=tex.DOCUMENT_HEADER.fullmatch(h.group());need(m is not None,"document_header")
            cls,anchor,stripped=int(m[1]),int(m[2]),m[3];need(anchor not in seen,"duplicate_anchor");seen.add(anchor)
            key=(anchor,guid);body=text[h.end():headers[i+1].start() if i+1<len(headers) else len(text)]
            if cls in tex.TEXTURE_TYPES and not stripped and body.lstrip().startswith(tex.TEXTURE_ROOTS[cls]+":"):local[key]=cls
            if key in selected:
                need(cls==21 and not stripped,"material_document")
                mat=yaml.load(body,Loader=Strict)
                need(type(mat) is dict and type(mat.get("Material")) is dict,"material_yaml")
                materials[key]=mat["Material"]
    need(set(materials)==selected,"selected_yaml_population")
    return materials,local,metas

def selected_values(a,cap,prior_raw,groups):
    import UnityPy
    target=same.top.select_target(same.top.previous()["anonymous_priority"][0],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
    chosen={k:cap["joins"][k][1] for k,v in cap["shader_of"].items() if v==target}
    need(len(chosen)==3 and len(set(chosen.values()))==3 and all(k is not None for k in chosen.values()),"selected_join")
    mats,local,metas=private_docs(a.project,set(chosen.values()))
    pins=raw.dep.zip2.manifest(a.checkout)
    paths={o:a.source/o for o in raw.dep.OWNERS};paths.update({o:a.supplemental/o for o in raw.dep.SUPPLEMENTAL})
    trace=json.loads(raw.pixels.bounded_snapshot(a.trace,64*1024**2));trace_mats,texture_trace=external.trace_targets(trace)
    verified_types={}
    rows=[];totals=defaultdict(Counter);pointers=Counter()
    def source_texture(key):
        if key is None or key[0] not in paths:return None
        if key in verified_types:return verified_types[key]
        path=paths[key[0]];need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"texture_owner_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(key[1])
        cls=external.TYPES.get(obj.type.name) if obj is not None else None
        need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"texture_owner_changed")
        verified_types[key]=cls;return cls
    for key,dst in sorted(chosen.items()):
        need(trace_mats.get(raw.short(key),())[:2]==dst,"selected_material_trace")
        path=paths[key[0]];need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"material_owner_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(key[1]);need(obj is not None and obj.type.name=="Material","source_material_class")
        before=obj.read_typetree(check_read=False)["m_SavedProperties"];after=mats[dst]["m_SavedProperties"]
        tables={key[0]:[x.path for x in env.file.externals]}
        src_color=colors.normalize_colors(before["m_Colors"]);dst_color=colors.normalize_colors(after["m_Colors"],exported=True)
        numeric=scalars.normalize(before)
        numeric_after=scalars.normalize({k:list(after[k].items()) if isinstance(after[k],dict) else after[k] for k in ("m_Floats","m_Ints")},exported=True)
        src_tex=tex.normalize_texenvs(before["m_TexEnvs"]);dst_tex=tex.normalize_texenvs(after["m_TexEnvs"],exported=True)
        need((len(src_color),len(numeric["m_Floats"]),len(numeric["m_Ints"]),len(src_tex))==(4,29,0,3),"source_value_population")
        q={"color":map_delta(src_color,dst_color,rgba_equal),"float32":map_delta(numeric["m_Floats"],numeric_after["m_Floats"],lambda x,y:x==y),"int32":map_delta(numeric["m_Ints"],numeric_after["m_Ints"],lambda x,y:x==y),"texture_uv":map_delta(src_tex,dst_tex,lambda x,y:uv_equal(x[1],y[1]))}
        pc=Counter()
        for name,(ptr,uv) in src_tex.items():
            if name not in dst_tex:pc["missing_slot"]+=1;continue
            actual,_=dst_tex[name]
            target_key,_=raw.dep.resolve(key[0],ptr,tables)
            cls=source_texture(target_key) if ptr[1] else None
            rec=texture_trace.get(raw.short(target_key)) if target_key is not None else None
            if ptr[1] and (cls is None or rec is None or rec[0]!=cls):
                pc["unproven_source_class_or_trace"]+=1;continue
            expected=rec[1] if rec else None
            meta_exists=bool(expected and len(metas.get(expected[1],()))==1 and metas[expected[1]][0].with_suffix("").is_file())
            pc[classify_pointer(ptr,actual,dst[1],expected,local.get((actual[0],dst[1])),cls,meta_exists)]+=1
        pc["extra_slot"]=len(dst_tex.keys()-src_tex.keys())
        need(sum(v for k,v in pc.items() if k!="extra_slot")==len(src_tex),"texture_partition")
        for k,v in q.items():totals[k].update(v)
        pointers.update(pc)
        rows.append(dict(**q,texture_pointer_partition=dict(pc)))
        need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"material_owner_changed")
    return dict(status="OBSERVED_P05_SELECTED_MATERIAL_VALUE_AND_TEXTURE_TRACE",selected_source_materials=3,source_scene_slots=10721,source_all_owner_slots=10724,saved_value_totals={k:dict(v) for k,v in totals.items()},texture_pointer_partition=dict(pointers),anonymous_material_observations=sorted(rows,key=lambda x:json.dumps(x,sort_keys=True)),
        color_tolerance="rel2e-6_abs2e-5",uv_tolerance="rel1e-6_abs1e-6",float32_bits_compared=True,texture_pointer_trace_and_physical_meta_only=True,texture_payload_or_imported_object_identity_verified=False,source_default_texture_evaluated=False,original_runtime_keyword_mapping_verified=False,postrestorer_dummy_status_verified=False,raw_export_only=True,original_identifiers_published=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def actual(a):
    prior,prop=admission();results=[];orig=same.audit_target
    def capture(args,cap,prior_raw,groups):
        q=orig(args,cap,prior_raw,groups)
        results.append(selected_values(args,cap,prior_raw,groups))
        return q
    before=raw.full.inventory(a.project)
    with patch.object(same,"audit_target",side_effect=capture):q=same.actual(a)
    need(q==prior and len(results)==1 and raw.full.inventory(a.project)==before,"exact_same_export_replay")
    return dict(**results[0],exact_same_export_replay=True,entire_asset_inventory_unchanged=True,prior_raw_install_run=49092055701,prior_property_join_run=49093056883)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.project),"paths")
        with (a.out.parent/"gt-p05-material-values-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_MATERIAL_VALUES_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        codes={"selected_join","selected_material_trace","selected_yaml_population","source_value_population","material_meta","material_container","material_yaml","material_document","source_material_class","texture_owner_pin","texture_owner_changed","material_owner_pin","material_owner_changed","exact_same_export_replay","texture_partition","document_header","duplicate_anchor","duplicate_yaml_key","asset_tree","meta_budget","paths"}
        print("GT_P05_MATERIAL_VALUES_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in codes else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()

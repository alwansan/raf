"""Count-only skipped material saved-property classification.
An absent exact name in scoped original D3D11 metadata is not proof of runtime irrelevance.
"""
import argparse,contextlib,gc,json,os,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_material_draw_stage as stage
from tools.gt_full_b46_native_arrays import direct_array_explicit_sampler as sampler
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays.original_array_expanded_inputs import need,BASE,zip2,direct,objects,resolve_pointer,material_keywords,relation_counts,keyword_routes

def common_names(value,registry):
    result=set();unresolved=0
    def walk(x):
        nonlocal unresolved
        if isinstance(x,dict):
            for k,v in x.items():
                if k=="m_NameIndex":
                    if type(v) is int and v in registry:result.add(registry[v])
                    else:unresolved+=1
                else:walk(v)
        elif isinstance(x,(list,tuple)):
            for v in x:walk(v)
    walk(value)
    return result,unresolved

def variant_names(layout):
    numeric=set();resources=set();container=set()
    for group in layout["groups"]:
        if group["name"]:container.add(group["name"])
        numeric.update(x["name"] for x in group["members"])
        for struct in group["structs"]:
            container.add(struct["name"])
            numeric.update(x["name"] for x in struct["members"])
    resources.update(x["name"] for x in layout["resources"])
    return numeric,resources,container

def metadata_class(name,selected,all_meta,registry,complete):
    if name in selected:return "selected_pair_parameter_metadata"
    if name in all_meta:return "other_source_program_parameter_metadata"
    if not complete:return "metadata_absence_unproved"
    if name in registry:return "pass_registry_only"
    return "absent_scoped_parameter_and_registry_names"

def skipped_rows(t,parsed):
    props={p["m_Name"]:p["m_Type"] for p in parsed["m_PropInfo"]["m_Props"]}
    need(len(props)==len(parsed["m_PropInfo"]["m_Props"]),"property_identity")
    saved=t["m_SavedProperties"]
    for label,values,types in (("float",stage.draw.census.numeric_map(saved["m_Floats"]),{2,3}),("color_vector",stage.draw.normalize_colors(saved["m_Colors"]),{0,1}),("int",stage.draw.census.numeric_map(saved.get("m_Ints",[]),True),set())):
        for name in values:
            if props.get(name) in types:continue
            typ=props.get(name)
            need(typ is None or type(typ) is int and 0<=typ<=16,"declared_type_code")
            category=label+("_undeclared" if typ is None else "_declared_int_unprojected" if label=="int" else "_declared_type_unproved")
            yield name,category,typ

def actual(a,out):
    prior=json.loads((BASE/"original-array-flagged-material-draw-actual-47439207743.json").read_text())
    q=prior["observed"]
    need(prior["actual_run"]==47439207743 and prior["conclusion"]=="success" and q["all_draws_complete"] and q["case_counts"]["chromatic_contribution"]==16 and q["totals"]["skippedSavedRows"]==388,"prior_draw")
    # Rejoin private deterministic material keys without acquiring any resource provider.
    inv={};stage.inventory(a,inv)
    need(inv["phase"]=="complete" and inv["budget_selected_materials"]==16 and inv["source_unchanged"],"prior_inventory_rejoin")
    p=a.private.resolve();root=p/"source-owners";known=zip2.manifest(a.zip2)
    plan=json.loads((p/"flagged-payload-plan.json").read_text())
    mats={tuple(c["material"]):c for c in plan["selected"]}
    ids={c["shader"] for c in plan["selected"]}
    need(plan["schema"]==1 and len(mats)==16 and len(ids)==1,"material_scope")
    out["phase"]="original_shader_metadata"
    cohort,codes=abi.load_cohort(root,known)
    skey=sorted(cohort)[next(iter(ids))]
    parsed,table,rows,pairs,consumers,npass,nsub=cohort[skey]
    pl,orphans,passes=abi.layout_records(parsed,rows,pairs);packet,_=keyword_routes(parsed,pl,orphans,passes)
    need(npass==4 and nsub==1,"source_shader_scope")
    del codes,cohort;gc.collect()
    scope,j,vf=stage.draw.selected_route(parsed,rows,pairs,packet,frozenset())
    need(len(vf)==2 and all(k in rows for k in vf),"selected_pair_identity")
    cache={};registry_names=set();all_meta=set();selected_meta=set();all_numeric=set();selected_numeric=set();all_resource=set();selected_resource=set();all_common=set();selected_common=set();unresolved=0
    per_stage=Counter()
    for key in sorted(rows):
        common,names,layout=sampler.inputs(parsed,table,key,cache)
        numeric,resource,container=variant_names(layout)
        common_set,bad=common_names(common,names);unresolved+=bad
        meta=numeric|resource|container|common_set
        registry_names.update(names.values());all_meta.update(meta);all_numeric.update(numeric);all_resource.update(resource);all_common.update(common_set)
        if key in vf:
            selected_meta.update(meta);selected_numeric.update(numeric);selected_resource.update(resource);selected_common.update(common_set)
        per_stage["vertex" if key[2]==1 else "fragment"]+=1
    need(sum(per_stage.values())==len(rows) and bool(selected_meta) and selected_meta<=all_meta,"metadata_coverage")
    out["phase"]="saved_property_partition"
    idx=defaultdict(dict)
    for k in mats:idx[k[0]][k[1]]="Material"
    categories=Counter();relations=Counter();by_category=defaultdict(Counter);declared_types=Counter()
    named=set();named_relation=defaultdict(set);selected_numeric_rows=0;selected_resource_rows=0;selected_common_rows=0;other_numeric_rows=0;other_resource_rows=0;other_common_rows=0;seen=set()
    for k,t,ext in objects(root,known,set(mats),idx):
        need(k not in seen and resolve_pointer(k[0],ext,t["m_Shader"])==skey,"material_shader_identity");seen.add(k)
        state,keys,invalid=material_keywords(t)
        need(state=="serialized_valid" and keys==frozenset() and relation_counts(keys,packet,set(parsed["m_KeywordNames"]))["exact_paired_keyword_set"]==mats[k]["exact_routes"]==1,"original_saved_route")
        need(stage.draw.selected_route(parsed,rows,pairs,packet,keys)==(scope,j,vf),"exact_pair_rejoin")
        for name,cat,typ in skipped_rows(t,parsed):
            relation=metadata_class(name,selected_meta,all_meta,registry_names,not unresolved)
            categories[cat]+=1;relations[relation]+=1;by_category[cat][relation]+=1
            named.add(name);named_relation[relation].add(name)
            if typ is not None:declared_types[str(typ)]+=1
            selected_numeric_rows+=int(name in selected_numeric);selected_resource_rows+=int(name in selected_resource);selected_common_rows+=int(name in selected_common)
            other_numeric_rows+=int(name in all_numeric and name not in selected_numeric)
            other_resource_rows+=int(name in all_resource and name not in selected_resource)
            other_common_rows+=int(name in all_common and name not in selected_common)
    need(seen==set(mats) and dict(categories)==q["skipped_saved_categories"] and sum(relations.values())==388 and sum(map(len,named_relation.values()))==len(named),"prior_skipped_partition")
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    out.update(status="OBSERVED_FLAGGED_SAVED_PROPERTY_METADATA_CLASSIFICATION",phase="complete",source_unchanged=True,materials=16,skipped_rows=388,distinct_saved_names=len(named),skipped_categories=dict(categories),metadata_row_classes=dict(relations),metadata_distinct_name_classes={k:len(v) for k,v in named_relation.items()},metadata_rows_by_category={k:dict(v) for k,v in by_category.items()},declared_unprojected_type_codes=dict(declared_types),source_passes=npass,source_program_occurrences=len(rows),stage_occurrences=dict(per_stage),selected_program_occurrences=2,authenticated_unique_parameter_blobs=len(cache),unresolved_common_name_indices=unresolved,complete_scoped_metadata_name_census=not unresolved,selected_numeric_rows=selected_numeric_rows,selected_resource_rows=selected_resource_rows,selected_common_rows=selected_common_rows,other_numeric_rows=other_numeric_rows,other_resource_rows=other_resource_rows,other_common_rows=other_common_rows,provider_acquired=False,runtime_unused_proven=False,complete_original_material_restored=False)

class Controls(unittest.TestCase):
    def test_common_resolution(self):
        self.assertEqual(common_names({"nested":[{"m_NameIndex":3},{"m_NameIndex":4},{"m_NameIndex":True}],"irrelevant":3},{3:"a"}),({"a"},2))
    def test_variant_name_lanes(self):
        layout=dict(groups=[dict(name="G",members=[dict(name="x")],structs=[dict(name="S",members=[dict(name="y")])])],resources=[dict(name="tex")])
        self.assertEqual(variant_names(layout),({"x","y"},{"tex"},{"G","S"}))
    def test_partition_no_false_absence(self):
        self.assertEqual(metadata_class("a",{"a"},{"a","b"},{"a","b","c"},False),"selected_pair_parameter_metadata")
        self.assertEqual(metadata_class("b",{"a"},{"a","b"},{"a","b","c"},True),"other_source_program_parameter_metadata")
        self.assertEqual(metadata_class("c",{"a"},{"a","b"},{"a","b","c"},True),"pass_registry_only")
        self.assertEqual(metadata_class("d",{"a"},{"a","b"},{"a","b","c"},True),"absent_scoped_parameter_and_registry_names")
        self.assertEqual(metadata_class("d",{"a"},{"a","b"},{"a","b","c"},False),"metadata_absence_unproved")
    def test_declared_type_partition(self):
        t=dict(m_SavedProperties=dict(m_Floats=[("a",1),("b",2),("x",3)],m_Colors=[],m_Ints=[("y",4)]))
        p=dict(m_PropInfo=dict(m_Props=[dict(m_Name="a",m_Type=2),dict(m_Name="b",m_Type=4),dict(m_Name="y",m_Type=5)]))
        self.assertEqual(list(skipped_rows(t,p)),[("b","float_declared_type_unproved",4),("x","float_undeclared",None),("y","int_declared_int_unprojected",5)])

def main():
    p=argparse.ArgumentParser()
    for k in ("zip2","private","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE_FLAGGED_SAVED_PROPERTY_METADATA",phase="start",original_payload_exported=False,original_material_values_exported=False,original_names_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"metadata-census.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):actual(a,out)
    except Exception:out["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_SAVED_PROPERTY_METADATA "+json.dumps(out,sort_keys=True));return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

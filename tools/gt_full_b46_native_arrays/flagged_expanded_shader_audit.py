"""Source and same-instance exporter shader coverage for expanded material cohort.

Separate source topology and linked original DXBC programs from actual
ShaderLab importer structure and built-in reference identity. No translation,
replacement, fabricated shader routes, original bytes, or identifiers published.
"""
import re,unittest
from collections import Counter,defaultdict
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_texture_builtin_run as builtin
from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as closure
from tools.gt_full_b46_native_arrays import shader_program_census as census
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts import gt_zip2_payloads as zip2

def need(ok,code):gate.need(ok,code)
MAX_STAGE_ROWS=65536
MAX_CODE_BYTES=512*1024**2
MAX_DISTINCT_PROGRAMS=8192

def consumer_weights(edges,materials,material_shaders,shader_keys):
    # Source material slot identity only, not material render visibility.
    weights=Counter();by_shader=Counter();unresolved=Counter()
    for r in edges:
        k=tuple(r["target"])
        if k[0]!=21:continue
        need(k in materials,"expanded_shader_material_edge")
        weights[k]+=1
    need(set(weights)==materials and sum(weights.values())==17268,"expanded_shader_material_scope")
    for m in materials:
        s=material_shaders.get(m)
        if s is None:unresolved["source_shader_unproved"]+=weights[m]
        elif s not in shader_keys:unresolved["source_shader_outside_typed_scope"]+=weights[m]
        else:by_shader[s]+=weights[m]
    need(sum(by_shader.values())+sum(unresolved.values())==17268,"expanded_shader_weight_partition")
    return weights,by_shader,unresolved

def importer_state(path,meta,fid,kind):
    return path.suffix.lower()==".shader" and fid==4800000 and kind==3 and len(re.findall(r"(?m)^ShaderImporter:[ \t]*$",meta))==1

def trace_kind(mt,keys,maps):
    kinds={}
    for row in mt["objects"]:
        if row.get("class_id")!=48:continue
        try:key=(48,*gate.trace_source(row["source"]))
        except (KeyError,ValueError,TypeError):continue
        if key in keys and key in maps:
            need(key not in kinds and gate.trace_target(row["export"])==maps[key],"expanded_shader_trace")
            kinds[key]=row["export"]["type"]
    need(set(kinds)==set(maps),"expanded_shader_trace")
    return kinds

def partition_profile(q,counts):
    for k in ("source_subshader_count","source_pass_count","source_normal_pass_count","source_authored_property_count","actual_shaderlab_subshader_count","actual_shaderlab_pass_count","actual_shaderlab_programmed_pass_count"):
        n=q.get(k,0);need(type(n) is int and n>=0,"expanded_shader_profile");counts[k]+=n
    for k in ("exported_shader_name_matches_source","actual_shaderlab_source_pass_topology_exact","actual_shaderlab_all_passes_programmed","authored_property_comparison_observed","authored_property_names_types_exact","authored_property_defaults_exact"):
        counts[k]+=int(q.get(k) is True)

def audit(root,known,plan,project,rt,mt,tt):
    instance=mt.get("export_instance")
    need(type(instance) is str and gate.GUID.fullmatch(instance) and instance!=gate.ZERO and instance==rt.get("export_instance")==tt.get("export_instance"),"expanded_shader_instance")
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    need(len(mats)==203 and len(keys)==11,"expanded_shader_scope")
    needed=set(plan["owners"])|set(plan["providers"])
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in needed),"expanded_shader_source_hash")
    bindings={};material_source=Counter();consumers=Counter()
    for k,t,ext in payload.source_trees(root,known,mats):
        try:
            need(t is not None,"expanded_shader_source_material")
            target=resolve_pointer(k[1],ext,t["m_Shader"])
            s=(48,*target) if target else None
            bindings[k]=s
            if s in keys:consumers[s]+=1;material_source["typed_source_shader"]+=1
            else:material_source["source_shader_outside_typed_scope"]+=1
        except (ValueError,KeyError,TypeError,OverflowError):material_source["source_material_unproved"]+=1
    need(sum(material_source.values())==203,"expanded_shader_material_partition")
    _,weighted,unresolved=consumer_weights(plan["origin_edges"],mats,bindings,keys)
    maps,bad,aliases=link.target_maps(((mt,{48}),),keys)
    built,builtin_states=builtin.builtin_maps(mt,bad)
    inv=defaultdict(set)
    for k,v in built.items():inv[v].add(k)
    kinds=trace_kind(mt,keys,maps)
    paths=probe.file_index(project,{maps[k][0] for k in maps if k not in aliases})
    source=Counter();profile=Counter();export_profile=Counter();states=Counter();weights=Counter();material_weights=Counter()
    stage_counts=Counter();stage_link=Counter();route_counts=Counter();table_states=Counter()
    unique=set();inventory_states=Counter();strict_codes={};strict_stage_rows=0;strict_code_bytes=0;budget_exceeded=False
    for k,t,_ in payload.source_trees(root,known,keys):
        if t is None:source["source_tree_unproved"]+=1;state="source_tree_unproved"
        else:
            source["source_typed_tree"]+=1
            try:q,_=closure.source_profile(t["m_ParsedForm"]);partition_profile(q,profile)
            except (ValueError,KeyError,TypeError,OverflowError):source["source_profile_unproved"]+=1
            try:
                q,u=census.observe(t)
                stage_counts.update(q["stage_counts"]);stage_link.update(q["link_states"]);route_counts.update(q["route_states"]);table_states[q["table_state"]]+=1
                unique.update(u);source["source_stage_census_observed"]+=1
            except (ValueError,KeyError,TypeError,OverflowError,RuntimeError,NotImplementedError):source["source_stage_census_unproved"]+=1
            # Exact strict pair inventory is distinct from partial per-stage census.
            try:
                sub,n,rows,codes,pairs=direct.program_inventory(t)
                need(len(rows)>0 and len(pairs)*2<=len(rows),"expanded_shader_program_inventory")
                inventory_states["strict_linked_inventory"]+=1
                strict_stage_rows+=len(rows)
                new={ident:data for ident,data in codes.items() if ident not in strict_codes}
                need(all(ident not in strict_codes or strict_codes[ident]==data for ident,data in codes.items()),"expanded_shader_program_identity")
                if strict_stage_rows>MAX_STAGE_ROWS or len(strict_codes)+len(new)>MAX_DISTINCT_PROGRAMS or strict_code_bytes+sum(map(len,new.values()))>MAX_CODE_BYTES:
                    budget_exceeded=True
                if not budget_exceeded:
                    strict_codes.update(new);strict_code_bytes+=sum(map(len,new.values()))
                profile["strict_paired_routes"]+=len(pairs)
            except (ValueError,KeyError,TypeError,OverflowError,RuntimeError,NotImplementedError):inventory_states["strict_inventory_unproved"]+=1
            if k in aliases:state="trace_alias"
            elif k in bad:
                p=built.get(k)
                state="builtin_trace_identity_only" if p is not None and len(inv[p])==1 else "builtin_trace_unproved_or_alias"
            elif k not in maps:state="trace_missing"
            else:
                g,fid=maps[k]
                try:
                    path,meta=paths[g]
                    need(importer_state(path,meta,fid,kinds[k]),"expanded_shader_importer")
                    text=native.snapshot(path,32*1024**2).decode("utf-8-sig")
                    q=closure.inspect_text(t["m_ParsedForm"],text)
                    partition_profile(q,export_profile);state=q["shader_export_classification"]
                except (KeyError,ValueError,TypeError,OverflowError,OSError,RuntimeError,UnicodeError):state="shaderlab_comparison_unproved"
        states[state]+=1;weights[state]+=weighted[k];material_weights[state]+=consumers[k]
    need(sum(states.values())==11 and sum(weights.values())==sum(weighted.values()) and sum(material_weights.values())==sum(consumers.values()),"expanded_shader_result_partition")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in needed),"expanded_shader_source_hash")
    return dict(status="OBSERVED_EXPANDED_SHADER_SOURCE_EXPORT_CENSUS",source_material_states=dict(material_source),source_shader_states=dict(source),source_profile=dict(profile),export_profile=dict(export_profile),source_stage_counts=dict(stage_counts),source_stage_link_states=dict(stage_link),source_route_states=dict(route_counts),source_d3d11_table_states=dict(table_states),distinct_linked_stage_programs=len(unique),strict_inventory_states=dict(inventory_states),strict_linked_stage_rows=strict_stage_rows,strict_program_collection_budget_exceeded=budget_exceeded,strict_collected_programs=len(strict_codes),strict_collected_program_bytes=strict_code_bytes,export_shader_states=dict(states),material_weighted_shader_states=dict(material_weights),renderer_weighted_shader_states=dict(weights),unresolved_renderer_material_shader_weights=dict(unresolved),source_unchanged=True,original_shader_program_equivalence_verified=False,actual_engine_keyword_route_verified=False,actual_unity_import_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_material_weight_exact_scope(self):
        m=(21,"a",1);n=(21,"b",2);s=(48,"a",3)
        rows=[{"target":list(m)}]*17267+[{"target":list(n)}]
        w,by,unknown=consumer_weights(rows,{m,n},{m:s,n:(48,"x",3)},{s})
        self.assertEqual(by,{s:17267})
        self.assertEqual(unknown,{"source_shader_outside_typed_scope":1})
        with self.assertRaises(ValueError):consumer_weights(rows[:-1],{m,n},{m:s},{s})
    def test_shader_importer_requires_exact_identity(self):
        from pathlib import Path
        self.assertTrue(importer_state(Path("a.shader"),"ShaderImporter:\n",4800000,3))
        self.assertFalse(importer_state(Path("a.shader"),"ShaderImporter:\n",48,3))
        self.assertFalse(importer_state(Path("a.shader"),"ShaderImporter:\n",4800000,0))
    def test_counts_no_private_values(self):
        c=Counter();partition_profile({"source_pass_count":4,"actual_shaderlab_source_pass_topology_exact":True,"private_name":"not emitted"},c)
        self.assertEqual(c["source_pass_count"],4)
        self.assertEqual(c["actual_shaderlab_source_pass_topology_exact"],1)
        self.assertNotIn("private_name",c)

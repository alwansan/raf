"""WM02: private exact comparison with the nine retained GT source selectors
and original D3D11 pass/stage/key inventory. No translation or shader build.
No inference of whole-GT coverage from this explicitly bounded comparison.
"""
import argparse,json,hashlib,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_original_921_all_variants as selectors
from scripts import t3_original_renderer_shader_impact as original
from scripts.gt_zip2_payloads import fingerprint
from scripts.b21_scene_lightmap_links import PIN as SCENE_PINS
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
from tools.white_mesh_batch import wm02_two_provider_resource_contrast as resource
prior=resource.prior;tx=prior.tx;need=prior.need;load=prior.load
STATUS="OBSERVED_WM02_GT_NINE_SELECTOR_AND_ORIGINAL_ROUTE_CENSUS"
SELECTOR_BLOB="3ab23da40c1cfd8e77af5721e4bdd3d72fe749a9"
def history():
    resource.history()
    p=load(Path("clients/WHITE_MESH/actual-48287151820.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48287151820,148244775155,"2cddff5865f4aa16bb71410feecffa880ea041d9","success",7,16))
    need(p["cleanup_success"] and q["status"]==resource.STATUS and q["source_rehash_gate_passed"] and q["wm02_full_texture_closure_verified"]
         and q["wm02_augmented_input_rehashed"] and q["wm02_both_export_inventories_unchanged"] and q["wm02_dummy_shader_profile_unchanged"])
    need((q["wm02_restored_png_textures"],q["wm02_augmented_material_closed"],q["wm02_augmented_closed_source_slots"],q["wm02_augmented_material_nonnull_exact"],
          q["wm02_augmented_material_null_exact"],q["wm02_pixel_sample_textures"],q["wm02_pixel_exact_materials"])==(41,16,16718,51,29,9,4))
    raw=Path(selectors.__file__).read_bytes()
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==SELECTOR_BLOB and len(selectors.SOURCE_PROFILES)==9)
    return q

def rank_match(source_key,selected):
    need(len(selected)==9 and len(set(selected))==9)
    hits=[i+1 for i,k in enumerate(selected) if k==source_key]
    need(len(hits)<=1)
    return hits[0] if hits else 0

def measure_routes(passes,table,*,variants=stage_variants,keyer=variant_key,linker=linked_program):
    need(len(passes)==4 and len(table)>0)
    rows=[];unique=set();used=set()
    for i,p in enumerate(passes):
        need(p["m_Type"]==0)
        stages={}
        for name,stage in (("progVertex",1),("progFragment",0)):
            v=variants(p[name]);need(0<len(v)<=256)
            d={}
            for bucket,ordinal,m in v:
                k=(bucket,keyer(m));need(k not in d)
                code,link=linker(m,table,stage)
                need(type(code) is bytes and bool(code) and type(link["blob_index"]) is int and 0<=link["blob_index"]<len(table))
                ident=(stage,hashlib.sha256(code).hexdigest());d[k]=ident;unique.add(ident);used.add(link["blob_index"])
            stages[stage]=d
        vs,fs=stages[1],stages[0];paired=set(vs)&set(fs)
        rows.append(dict(pass_ordinal=i,vertex_variants=len(vs),fragment_variants=len(fs),paired_keys=len(paired),
                         vertex_only_keys=len(set(vs)-set(fs)),fragment_only_keys=len(set(fs)-set(vs))))
    need(all(r["vertex_variants"]==r["paired_keys"]+r["vertex_only_keys"] and r["fragment_variants"]==r["paired_keys"]+r["fragment_only_keys"] for r in rows))
    return dict(pass_rows=rows,distinct_vertex_programs=sum(k[0]==1 for k in unique),distinct_fragment_programs=sum(k[0]==0 for k in unique),
                referenced_table_records=len(used),unreferenced_table_records=len(table)-len(used),table_records=len(table),
                paired_keys=sum(r["paired_keys"] for r in rows),vertex_only_keys=sum(r["vertex_only_keys"] for r in rows),fragment_only_keys=sum(r["fragment_only_keys"] for r in rows))

# Fixed safe error codes only. Never print a raw exception with an owner/path.
SAFE_GT_ERRORS={"unsafe_original_source_root","ambiguous_material_or_shader_original_manifest_owner",
                "original_Material_or_Shader_owner_SHA_mismatch","missing_or_linked_original_scene",
                "original_size_mismatch","original_sha256_mismatch","original_renderer_type_tree_missing_materials",
                "source_scene_material_owner_outside_three_pinned","unexpected_original_scene_material_pointer_kind",
                "original_B03_six_scene_source_counts_changed","original_renderer_Material_target_not_class21",
                "incomplete_original_material_source_dependency","original_Material_Shader_target_not_class48",
                "missing_original_shader_parsed_form","unexpected_original_Shader_subshader_pass_schema",
                "incomplete_typed_original_Shader48_sources","original_source_graph_unverified",
                "original_source_identity_ambiguous","original_921_Shader_owner_SHA_mismatch",
                "original_921_Shader48_object_identity_mismatch","unsafe_or_oversize_original_manifest",
                "unexpected_original_manifest_columns","malformed_original_manifest_entry","unsafe_original_manifest_owner_path",
                "invalid_original_manifest_digest","gt_parent_scope_shape","gt_full_scope_pin","gt_selected_owner_pin"}

def safe_error(e):
    return str(e) if isinstance(e,ValueError) and str(e) in SAFE_GT_ERRORS else "unclassified_"+type(e).__name__

def source_scope_root(root):
    # The inherited capture creates <temporary>/new-sample-input from the
    # already authenticated <temporary>/Raft/Raft_Data (82 serialized owners).
    # Never use the reduced 16-owner export input for a six-scene GT selector.
    if root.name!="new-sample-input" or root.is_symlink() or not (root/"Raft_Data").is_dir():
        raise ValueError("gt_parent_scope_shape")
    full=root.parent/"Raft"
    if not (full/"Raft_Data").is_dir() or any(p.is_symlink() for p in (full,full/"Raft_Data",*full.parents)):
        raise ValueError("gt_parent_scope_shape")
    return full

def compare_gt(a,source,key,o):
    root=source.a.original
    pins=dict(SCENE_PINS);pins.update({n:SHADER_OWNERS[n] for n in original.SHADER_OWNERS_SELECTED})
    o["wm02_gt_required_serialized_owners"]=len(pins)
    o["wm02_gt_reduced_scope_present_owners"]=sum((root/"Raft_Data"/n).is_file() for n in pins)
    o["wm02_gt_reduced_scope_missing_owners"]=len(pins)-o["wm02_gt_reduced_scope_present_owners"]
    o["wm02_gt_selector_phase"]="authenticate_full_serialized_scope"
    full=source_scope_root(root)
    for n,pin in pins.items():
        p=full/"Raft_Data"/n
        if not p.is_file() or p.is_symlink() or fingerprint(p)!=pin or tuple(source.records["Raft_Data/"+n][1:])!=pin:
            raise ValueError("gt_full_scope_pin")
    kp=full/"Raft_Data"/key[0];sp=root/"Raft_Data"/key[0];pin=tuple(source.records["Raft_Data/"+key[0]][1:])
    if kp.is_symlink() or sp.is_symlink() or not kp.is_file() or not sp.is_file() or fingerprint(kp)!=pin or fingerprint(sp)!=pin:
        raise ValueError("gt_selected_owner_pin")
    o["wm02_gt_full_scope_auth_owners"]=len(pins)
    o["wm02_gt_selected_owner_exact_across_scopes"]=True
    counts={};o["wm02_gt_selector_phase"]="six_scene_original_graph"
    report=original.load_original(full,a.manifest,private_slot_counts=counts)
    need(report["status"]==original.STATUS and report["six_original_scenes_sha_verified"])
    o["wm02_gt_six_scene_source_slots"]=counts.get(key,0)
    reader=selectors.authenticated_shader_reader(full)
    selected=[];rows=[];o["wm02_gt_selector_phase"]="individual_original_selectors"
    for i,name in enumerate(selectors.SOURCE_PROFILES,1):
        try:
            k=selectors.select_scene_shader(counts,report,name,get_tree=reader)
            need(k not in selected)
            if k==key:need(reader(k)==source.obj(key,"Shader").read_typetree())
            selected.append(k);rows.append(dict(ordinal=i,status="exact",matches_wm02=k==key))
        except Exception as e:
            rows.append(dict(ordinal=i,status=safe_error(e),matches_wm02=None))
    hit=[r["ordinal"] for r in rows if r["matches_wm02"] is True]
    need(len(hit)<=1 and len(rows)==9 and len(selected)==sum(r["status"]=="exact" for r in rows))
    complete=len(selected)==9
    if complete:need(rank_match(key,selected)==(hit[0] if hit else 0))
    o.update(wm02_gt_nine_source_selectors_reauthenticated=len(selected),wm02_gt_nine_selector_scope_complete=complete,
             wm02_gt_nine_selector_exact_identity_match=True if hit else False if complete else None,
             wm02_gt_matching_selector_ordinal=hit[0] if hit else 0 if complete else None,
             wm02_gt_selector_rows=rows,wm02_gt_selector_phase="complete" if complete else "partially_unproved")
    # Verify both scopes again; outer inherited source gate also rehashes all
    # 82 owners after the hook. No extra downloads or provider copies.
    need(all(fingerprint(full/"Raft_Data"/n)==pin for n,pin in pins.items()) and fingerprint(kp)==fingerprint(sp))
    o["wm02_gt_full_scope_rehashed"]=True

def observe(a,source,project,w,b,t,key,rows,refs,weights,physical,states,trace,baseline,o):
    h=history()
    need(all(baseline[f]==h[f] for f in ("wm02_selected_materials","wm02_source_mesh_renderer_slots","wm02_distinct_texture2d_identities",
                                          "original_shader_raw_bytes","original_pass_count","exported_pass_count","exported_dummy_marker")))
    # The original stage inventory is independent of the historical selector
    # join. Establish it first; preserve evidence even if the GT scope fails.
    o["phase"]="wm02_original_d3d11_exact_pass_route_inventory"
    obj=source.obj(key,"Shader");tree=obj.read_typetree(check_read=False)
    need(len(obj.get_raw_data())==45556 and tree["platforms"]==[4])
    parsed=tree["m_ParsedForm"];sub=parsed["m_SubShaders"]
    need(len(sub)==1 and len(sub[0]["m_Passes"])==4)
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4];need(len(tables)==1)
    o.update(measure_routes(sub[0]["m_Passes"],tables[0]))
    o.update(wm02_exact_source_shader_route_inventory=True,wm02_translated_programs=0,
             wm02_candidate_rebuilt=False,wm02_original_shader_restored=False,wm02_new_provider_acquired=False,
             wm02_gt_all_other_candidate_scopes_crosschecked=False,wm02_gt_candidate_runtime_parity_verified=False,
             wm02_gt_nine_selector_scope_complete=False)
    o["phase"]="wm02_gt_exact_six_scene_source_selectors"
    try:compare_gt(a,source,key,o)
    except Exception as e:
        # Do not present a failed/partial crosscheck as a negative match.
        o.update(wm02_gt_nine_selector_scope_complete=False,wm02_gt_nine_selector_exact_identity_match=None,
                 wm02_gt_matching_selector_ordinal=None,wm02_gt_selector_failure=safe_error(e))

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};extra={};base_extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return prior.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:observe(a,*xs,extra))
        captured.update(prior.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_exact_source_shader_route_inventory"])
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_GT_SELECTOR_ROUTE_CENSUS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_safe_failure_classification(self):
        self.assertEqual(safe_error(ValueError("missing_or_linked_original_scene")),"missing_or_linked_original_scene")
        self.assertEqual(safe_error(ValueError("/private/source/name")),"unclassified_ValueError")
    def test_scope_must_be_authenticated_parent(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);r=p/"new-sample-input";(r/"Raft_Data").mkdir(parents=True)
            with self.assertRaises(ValueError):source_scope_root(r)
            (p/"Raft"/"Raft_Data").mkdir(parents=True)
            self.assertEqual(source_scope_root(r),p/"Raft")
            with self.assertRaises(ValueError):source_scope_root(p/"Raft")
    def test_exact_selector_identity(self):
        keys=[("owner",i) for i in range(9)]
        self.assertEqual(rank_match(("owner",3),keys),4)
        self.assertEqual(rank_match(("other",3),keys),0)
        with self.assertRaises(ValueError):rank_match(keys[0],keys[:8]+[keys[0]])
    def test_paired_buckets_and_orphans(self):
        v=[(0,0,{"k":0,"i":0}),(1,0,{"k":0,"i":1})];f=[(0,0,{"k":0,"i":2}),(0,1,{"k":1,"i":3})]
        p={"m_Type":0,"progVertex":v,"progFragment":f}
        result=measure_routes([p]*4,[0,1,2,3],variants=lambda x:x,keyer=lambda x:x["k"],linker=lambda x,t,s:(bytes([s,x["i"]]),{"blob_index":x["i"]}))
        self.assertEqual((result["paired_keys"],result["vertex_only_keys"],result["fragment_only_keys"],result["distinct_vertex_programs"],result["distinct_fragment_programs"]),(4,4,4,2,2))
        p=dict(p,progVertex=v+[v[0]])
        with self.assertRaises(ValueError):measure_routes([p]*4,[0,1,2,3],variants=lambda x:x,keyer=lambda x:x["k"],linker=lambda x,t,s:(bytes([s,x["i"]]),{"blob_index":x["i"]}))

if __name__=="__main__":raise SystemExit(main())

"""Direct-source ABI recovery for the previously observed original array cohort.

Fresh authenticated source only; preserve every serialized occurrence and
separate parameter decoding, exact resource rename, named CB validation,
mesh input and paired varying evidence. Private regenerated HLSL only
exists inside one temporary job. No relaxed gates or runtime install.
"""
import argparse,contextlib,gc,hashlib,json,tempfile,unittest
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.gt_resource_register_contract import texture_sampler_bindings
from scripts.gt_original_921_resource_rebind import verify_rebound_resources
from scripts.gt_original_921_cb_layout import bind_constant_buffers,constant_buffer_lanes
from scripts.gt_original_921_cb_hlsl import verify_named_constant_buffers
from scripts.gt_original_921_semantics import verify_vertex_inputs,verify_varyings,verify_vulkan_varying_pair
from scripts.gt_original_921_keyword_routes import keyword_routes,shaderlab_layout
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import shader_translation as tr
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
need=gate.need
RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/direct-source-array-recovery-actual-47360221991.json")
PASS="OBSERVED_DIRECT_SOURCE_ARRAY_PARAMETER_ABI"
STEPS=("parameter_blob_decoded","common_name_registry_verified","texture_sampler_names_mapped",
       "resource_rebound_spirv_equal","constant_buffer_layout_mapped","named_cb_offsets_verified","mesh_inputs_verified")

def parameter_index(program,bucket,ordinal,table):
    rows=program.get("m_ParameterBlobIndices")
    need(type(rows) is list and type(bucket) is int and 0<=bucket<len(rows),"parameter_bucket")
    row=rows[bucket]
    need(type(row) is list and type(ordinal) is int and 0<=ordinal<len(row),"parameter_ordinal")
    idx=row[ordinal]
    need(type(idx) is int and 0<=idx<len(table),"parameter_blob_index")
    return idx

def load_cohort(root,known):
    import UnityPy
    index,materials,objects,arrays=direct.scan_owners(root,known)
    counts,edges=direct.partition(index,materials);groups,shader_states=direct.shader_scope(index,edges)
    need(objects==1209137 and len(materials)==1556 and sum(counts.values())==10246 and arrays==9
         and len(edges)==28 and len(groups)==5 and not shader_states and len({e[0] for e in edges})==24
         and len({e[2] for e in edges})==9,"direct_source_scope_drift")
    cohort={};all_codes={}
    for owner in sorted({k[0] for k in groups}):
        f=UnityPy.load(str(root/"Raft/Raft_Data"/owner)).file
        for key in sorted(k for k in groups if k[0]==owner):
            obj=f.objects.get(key[1])
            need(obj is not None and obj.type.name=="Shader","typed_shader")
            tree=obj.read_typetree();parsed=tree["m_ParsedForm"]
            need(all(direct.property_state(parsed,n)=="exact_2darray" for _,n,_ in groups[key]),"array_property")
            sub,n,rows,codes,pairs=direct.program_inventory(tree)
            tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
            need(len(tables)==1,"source_table")
            need(all(k not in all_codes or all_codes[k]==v for k,v in codes.items()),"code_identity")
            all_codes.update(codes)
            cohort[key]=(parsed,tables[0],rows,pairs,len(groups[key]),n,sub)
            del tree
        del f;gc.collect()
    need(len(all_codes)==450 and sum(len(c[2]) for c in cohort.values())==874
         and sum(len(c[3]) for c in cohort.values())==401 and sum(c[5] for c in cohort.values())==20
         and sum(c[6] for c in cohort.values())==5,"direct_program_scope_drift")
    return cohort,all_codes

def regenerate(codes,root):
    root.mkdir(mode=0o700)
    dirs={ident:root/("program-%03d"%i) for i,ident in enumerate(sorted(codes))}
    def one(ident):
        folder=dirs[ident];folder.mkdir(mode=0o700)
        result=translate(codes[ident],ident[0],folder)
        return tr.state_of(result,ident,codes[ident])
    with ThreadPoolExecutor(max_workers=2) as workers:
        states=Counter(workers.map(one,sorted(codes)))
    need(states=={tr.STATES[0]:450},"retained_translation_not_reproduced")
    return dirs

def source_record(key,rows):
    si,pi,stage,bucket,ordinal=key
    meta,origin,ident=rows[key]
    return dict(program_ref=ident,player_bucket=bucket,bucket_ordinal=ordinal,
                original_variant_metadata=json.loads(meta),original_D3D11_link=json.loads(origin))

def layout_records(parsed,rows,pairs):
    passes=[];pairlist=[];orphans=[];used=set()
    for v,f in sorted(pairs):
        need(v[:2]==f[:2] and v[2]==1 and f[2]==0 and not ({v,f}&used),"source_pair_identity")
        used.update((v,f));pairlist.append(dict(subshader=v[0],**{"pass":v[1]},vs=source_record(v,rows),fs=source_record(f,rows)))
    for key in rows:
        if key in used:continue
        need(key[2]==1,"fragment_orphan")
        orphans.append(dict(subshader=key[0],**{"pass":key[1]},stage=key[2],variant=source_record(key,rows)))
    for si,s in enumerate(parsed["m_SubShaders"]):
        for pi,p in enumerate(s["m_Passes"]):
            passes.append(dict(subshader=si,**{"pass":pi},original_state=p.get("m_State"),original_name_indices=p.get("m_NameIndices"),
                               original_vertex_program=p.get("progVertex"),original_fragment_program=p.get("progFragment"),
                               matched_pairs=sum(x["subshader"]==si and x["pass"]==pi for x in pairlist),
                               unmatched_vertex=sum(x["subshader"]==si and x["pass"]==pi for x in orphans),unmatched_fragment=0))
    return pairlist,orphans,passes

def occurrence(parsed,table,rows,key,programs,folder,cache):
    si,pi,stage,bucket,ordinal=key
    _,_,ident=rows[key];source=programs[ident];counts=Counter();phase="parameter_blob_decode"
    try:
        item=parsed["m_SubShaders"][si]["m_Passes"][pi]
        p=item["progVertex" if stage==1 else "progFragment"]
        idx=parameter_index(p,bucket,ordinal,table)
        if idx not in cache:
            raw=table[idx][1];layout={};receipt=parse_parameter_blob(raw,private_layout=layout)
            need(receipt["complete_original_parameter_schema"] is True and receipt["bytes_consumed"]==len(raw)
                 and receipt["record_sha256"]==hashlib.sha256(raw).hexdigest(),"parameter_blob_integrity")
            cache[idx]=(layout,receipt)
        layout,receipt=cache[idx];counts[STEPS[0]]+=1
        phase="common_name_registry"
        common=p["m_CommonParameters"];names=original_name_registry(item["m_NameIndices"]);counts[STEPS[1]]+=1
        hlsl=(source/"private.hlsl").read_text(encoding="utf8")
        phase="texture_sampler_names"
        bindings=texture_sampler_bindings(hlsl,common,names,layout["resources"]);counts[STEPS[2]]+=1
        counts["mapped_texture_declarations"]+=sum(x["kind"]=="t" for x in bindings)
        counts["mapped_sampler_declarations"]+=sum(x["kind"]=="s" for x in bindings)
        phase="resource_rebound_spirv"
        verify_rebound_resources(source,stage,bindings,folder);counts[STEPS[3]]+=1
        phase="constant_buffer_layout"
        buffers=bind_constant_buffers(hlsl,common,names,layout)
        for b in buffers:b["original_named_lanes"]=constant_buffer_lanes(b)
        counts[STEPS[4]]+=1;counts["mapped_constant_buffers"]+=len(buffers)
        phase="named_cb_offsets"
        counts["verified_reflected_offsets"]+=verify_named_constant_buffers(folder,stage,buffers)
        counts[STEPS[5]]+=1
        if stage==1:
            phase="mesh_inputs"
            counts["verified_vertex_input_semantics"]+=verify_vertex_inputs(folder,source);counts[STEPS[6]]+=1
        return "complete",counts
    except Exception:
        return phase+"_unproven",counts

def combine(state_counts,step_counts,expected,vertex):
    need(sum(state_counts.values())==expected,"stage_partition")
    need(all(type(step_counts[k]) is int and 0<=step_counts[k]<=expected for k in STEPS),"stage_steps")
    need(all(step_counts[a]>=step_counts[b] for a,b in zip(STEPS,STEPS[1:])),"stage_step_order")
    need(step_counts[STEPS[-1]]<=vertex,"vertex_partition")
    return dict(stage_terminal_states=dict(state_counts),stage_step_pass_counts={k:step_counts[k] for k in STEPS},
        all_stage_abi_checks_passed=state_counts["complete"]==expected)

def actual(a,out):
    q=json.loads(RECEIPT.read_text())
    need(q["actual_run"]==47360221991 and q["conclusion"]=="success"
         and q["observed"]["unique_program_states"]=={"roundtrip_vulkan11_valid":450}
         and q["observed"]["weighted_stage_states"]=={"roundtrip_vulkan11_valid":874}
         and q["observed"]["staged_source_rehash_exact"] is True,"prior_direct_receipt")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="stage_original_owners"
    with tempfile.TemporaryDirectory(prefix="gt-direct-array-abi-private-",dir=a.out.parent) as tmp:
        root=Path(tmp);source=root/"source"
        acq=zip2.stage(a.zip2,source,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"retained_owner_scope")
        out["phase"]="exact_direct_source_cohort"
        cohort,codes=load_cohort(source,known)
        out.update(source_owners=82,source_owner_bytes=819595355,source_shaders=5,source_array_slots=28,
                   source_stage_slots=874,source_paired_variants=401,source_unpaired_vertex_variants=72)
        out["phase"]="regenerate_private_program_prerequisite"
        programs=regenerate(codes,root/"programs")
        out["private_stage_roundtrip_regenerated"]=450
        out["phase"]="original_parameter_resource_cb_and_interface_checks"
        states=Counter();steps=Counter();shader_states=Counter();consumer_states=Counter()
        routes=Counter();layouts=Counter();pair_states=Counter();dxbc_states=Counter();blobs=0
        for i,(_,c) in enumerate(sorted(cohort.items())):
            parsed,table,rows,pairs,consumers,_,_=c
            pairlist,orphans,passes=layout_records(parsed,rows,pairs)
            try:
                _,rq=keyword_routes(parsed,pairlist,orphans,passes);routes["exact_keyword_routes_serializable"]+=1
            except Exception:routes["keyword_routes_unproven"]+=1
            try:
                _,lq=shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]))
                layouts["strict_shaderlab_layout_serializable"]+=1
            except Exception:layouts["strict_shaderlab_layout_unproven"]+=1
            cache={};locations={};local={}
            shader_dir=root/("shader-%02d"%i);shader_dir.mkdir(mode=0o700)
            for j,key in enumerate(sorted(rows,key=lambda k:(k[0],k[1],k[2],-1 if k[3] is None else k[3],k[4]))):
                folder=shader_dir/("occurrence-%04d"%j);locations[key]=folder
                state,counts=occurrence(parsed,table,rows,key,programs,folder,cache)
                states[state]+=1;steps.update(counts);local[key]=state
            blobs+=len(cache)
            all_pairs=True
            for v,f in pairs:
                try:
                    dxbc=verify_varyings(codes[rows[v][2]],codes[rows[f][2]])
                    dxbc_states["original_dxbc_varying_match"]+=1;steps["original_varying_semantics"]+=dxbc
                except Exception:
                    dxbc_states["original_dxbc_varying_unproven"]+=1
                if local[v]!="complete" or local[f]!="complete":
                    pair_states["stage_abi_prerequisite_unproven"]+=1;all_pairs=False;continue
                try:
                    steps["verified_vulkan_varying_locations"]+=verify_vulkan_varying_pair(locations[v],locations[f])
                    pair_states["vulkan_varying_locations_verified"]+=1
                except Exception:
                    pair_states["vulkan_varying_locations_unproven"]+=1;all_pairs=False
            label="all_occurrences_and_vulkan_pairs_verified" if all_pairs and all(v=="complete" for v in local.values()) else "abi_or_interface_unproven"
            shader_states[label]+=1;consumer_states[label]+=consumers
        need(sum(pair_states.values())==sum(dxbc_states.values())==401 and sum(shader_states.values())==5
             and sum(consumer_states.values())==28 and sum(routes.values())==sum(layouts.values())==5,"abi_partition")
        out.update(combine(states,steps,874,473),distinct_shader_local_parameter_blobs_decoded=blobs,
            shader_abi_states=dict(shader_states),weighted_array_consumer_abi_states=dict(consumer_states),
            source_keyword_route_states=dict(routes),source_layout_states=dict(layouts),
            original_dxbc_pair_states=dict(dxbc_states),vulkan_pair_states=dict(pair_states),
            aggregate_semantic_counts={k:v for k,v in steps.items() if k not in STEPS})
        out["phase"]="rehash_source"
        need(direct.verify_staged(source,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True)

class Controls(unittest.TestCase):
    def test_exact_blob_index(self):
        self.assertEqual(parameter_index({"m_ParameterBlobIndices":[[0,1]]},0,1,[(0,b"a"),(0,b"b")]),1)
    def test_reject_legacy_unproven(self):
        with self.assertRaisesRegex(ValueError,"parameter_bucket"):parameter_index({"m_ParameterBlobIndices":[[0]]},None,0,[(0,b"a")])
    def test_reject_bad_ordinal(self):
        with self.assertRaisesRegex(ValueError,"parameter_ordinal"):parameter_index({"m_ParameterBlobIndices":[[0]]},0,1,[(0,b"a")])
    def test_reject_bad_index(self):
        with self.assertRaisesRegex(ValueError,"parameter_blob_index"):parameter_index({"m_ParameterBlobIndices":[[1]]},0,0,[(0,b"a")])
    def test_stage_partition(self):
        q=combine(Counter({"complete":2}),Counter({k:1 if k==STEPS[-1] else 2 for k in STEPS}),2,1)
        self.assertTrue(q["all_stage_abi_checks_passed"])
    def test_stage_failure(self):
        q=combine(Counter({"complete":1,"named_cb_offsets_unproven":1}),Counter({k:2 if i<5 else 1 for i,k in enumerate(STEPS)}),2,1)
        self.assertFalse(q["all_stage_abi_checks_passed"])
    def test_stage_order(self):
        with self.assertRaisesRegex(ValueError,"stage_step_order"):combine(Counter({"complete":2}),Counter({STEPS[1]:2}),2,1)
    def test_vertex_partition(self):
        with self.assertRaisesRegex(ValueError,"vertex_partition"):combine(Counter({"complete":2}),Counter({k:2 for k in STEPS}),2,1)

def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_DIRECT_SOURCE_ARRAY_PARAMETER_ABI",phase="start",
        assetripper_used=False,nuget_used=False,same_export_rejoin=False,prior_same_export_target_identity_verified=False,
        shaderlab_installed=False,unity=False,production=False,device=False,XAPK=False,original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-direct-array-abi-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            actual(a,out)
    except Exception:out["rejection"]="private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_SOURCE_ARRAY_ABI "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())

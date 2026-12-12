"""Private original Pass12 names -> exact linked raster sampled edge indices.

This joins two previously independently verified static/numeric boundaries.
Only anonymous indices and aggregate metrics leave the private working area.
The host-mediated synthetic gather is not an original runtime binding.
"""
import argparse,contextlib,hashlib,io,json,re,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from tools.gt_volumetric_unity import compiled_linked_raster_ab as raster
from tools.gt_volumetric_unity import compiled_shared_pass3_pass12_host_chain as chain
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read
from scripts.gt_original_volumetric_extra_pass import select
from scripts.gt_original_postfx_vendor_topology import SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,manifest,fingerprint,safe

ROOT=Path("clients/GT/sessions")
ROLE=ROOT/"20261212-volumetric-managed-shared-texture-slot-join-actual-49005277436.json"
CHAIN=ROOT/"20261212-volumetric-compiled-shared-pass3-pass12-host-chain-actual-49002112712.json"
LINKED=ROOT/"20261212-volumetric-compiled-linked-raster-ab-actual-48974551101.json"
FLAGS=dict(original_slot_mapping_static_only=True,native_maintex_binding_verified=False,
           runtime_texture_binding_verified=False,runtime_pass_order_verified=False,
           original_resource_contents_verified=False,original_spatial_layout_verified=False,
           gpu_resident_chain_executed=False,original_pass_chain_executed=False,
           private_names_coordinates_or_payload_exported=False,
           production=False,game=False,device=False,XAPK=False)

def canonical(q):
    return "sha256:"+hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def receipt(path,run):
    q=json.loads(read(path,256*1024))
    need(q["run"]==run and q["conclusion"]=="success" and q["artifact_digest_locally_verified"]
         and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"slotedge_prior_receipt")
    return q

def roles():
    r=receipt(ROLE,49005277436);q=r["observed"]
    need(canonical(q)==r["canonical_json_digests"]["shared-slot-roles.json"],"slotedge_role_digest")
    need(q["slot_order"]=="lexicographic_original_serialized_fragment_name"
         and q["conditional_shared_field_setter_slots"]==[0]
         and q["documented_source_key_sampled_slots"]==[]
         and q["documented_source_key_declared_property"]
         and q["distinct_sampled_names"]==2 and not q["compiled_edge_slot_verified"],"slotedge_role_scope")
    return q

def capture(a):
    import UnityPy
    q=roles();m=manifest(a.zip2);pins={};matches=[];count=0
    for owner,pin in SHADER_OWNERS.items():
        p=a.source/owner;safe(p)
        need(m.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(p)==pin,"slotedge_owner_pin")
        pins[p]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for obj in env.file.objects.values():
                if obj.type.name!="Shader":continue
                count+=1;need(count<=ORIGINAL_SHADER_OBJECTS,"slotedge_owner_population")
                tree=obj.read_typetree(check_read=True)
                if tree["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur":matches.append(tree)
            del env
        need(fingerprint(p)==pin,"slotedge_owner_rehash")
    need(count==165 and len(pins)==14 and len(matches)==1,"slotedge_original_identity")
    tree=matches[0];p=select(tree)
    names=raster.fragment.name_table(p["m_NameIndices"])
    prog=p["progFragment"]
    _,tex=raster.fragment.common_rows(prog,names)
    props=[r["m_Name"] for r in tree["m_ParsedForm"]["m_PropInfo"]["m_Props"]]
    need(len(tex)==2 and all(len(v)==1 for v in tex.values())
         and len(props)==1 and "_MainTex" in props and "_MainTex" not in tex,"slotedge_original_names")
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"slotedge_final_rehash")
    data=dict(run=a.run,role_digest=canonical(q),names=sorted(tex),
              original_owners_rehashed=len(pins),original_shader_objects=count,
              original_owner_bytes=sum(pin[0] for pin in pins.values()))
    with a.private_names.open("x") as fp:json.dump(data,fp,sort_keys=True)
    print("GT_SHARED_SLOT_EDGE_ORIGINAL_CAPTURED",flush=True)

def map_order(names,ri,tex,ref_edges,act_edges,ordered_ref,ordered_act,decode):
    need(type(names) is list and len(names)==2 and names==sorted(set(names)),"slotedge_lexical_names")
    need(set(names)==set(ri) and all(len(v)==1 for v in ri.values()),"slotedge_reference_names")
    need(all(n in tex and len(tex[n])==1 for n in names),"slotedge_serialized_names")
    need(len(ref_edges)==len(act_edges)==len(ordered_ref)==len(ordered_act)==2
         and set(ordered_ref)==set(ref_edges) and set(ordered_act)==set(act_edges),"slotedge_plan_population")
    expected_ref=[];expected_act=[]
    for n in names:
        r,=ri[n]
        need(r[2]=="texture2D" and not r[3],"slotedge_reference_type")
        c=tuple(r[:2])
        hits=[e for e in ref_edges if e[0]==c]
        need(len(hits)==1,"slotedge_reference_edge")
        expected_ref.append(hits[0])
        iw,sw,dim=tex[n][0]
        x=decode(iw,4,"image");y=decode(sw,4,"sampler")
        need(x is not None and y is not None and x[1] and y[1] and dim==2,"slotedge_word_domain")
        edge=(x[0],y[0]);need(edge in act_edges,"slotedge_candidate_edge")
        expected_act.append(edge)
    need(len(set(expected_ref))==len(set(expected_act))==2,"slotedge_edge_bijection")
    need(len({e[0] for e in expected_ref})==len({e[1] for e in expected_ref})==2
         and len({e[0] for e in expected_act})==len({e[1] for e in expected_act})==2,"slotedge_coordinate_bijection")
    rr=[ordered_ref.index(e) for e in expected_ref];aa=[ordered_act.index(e) for e in expected_act]
    need(rr==aa,"slotedge_plan_order_disagreement")
    return dict(reference_plan_indices=rr,candidate_plan_indices=aa,
                exact_lexical_plan_order=rr==aa==[0,1],
                original_unique_texture_names=2,reference_unique_image_names=2,
                candidate_serialized_name_matches=2,
                candidate_other_serialized_names=len(set(tex)-set(names)),
                unique_typed_image_sampler_edges=2)

def calibrate():
    names=["a","z"];ri={"z":[(0,8,"texture2D",[])],"a":[(0,5,"texture2D",[])]}
    tex={"z":[(18,19,2)],"a":[(14,15,2)]}
    r=[((0,5),(0,6)),((0,8),(0,9))]
    a=[((1,14),(1,15)),((1,18),(1,19))]
    def decode(w,model,kind):return ((1,w),True)
    def go(n=names,i=ri,t=tex,re=r,ac=a,ro=r,ao=a):
        return map_order(n,i,t,set(re),set(ac),ro,ao,decode)
    need(go()["exact_lexical_plan_order"],"slotedge_fixture_identity")
    need(go(ro=list(reversed(r)),ao=list(reversed(a)))["reference_plan_indices"]==[1,0],"slotedge_fixture_reversed")
    for fn in (lambda:go(n=["z","a"]),lambda:go(i={"a":ri["a"]}),
               lambda:go(t={"a":tex["a"],"z":tex["z"]*2}),
               lambda:go(t={"a":tex["z"],"z":tex["z"]}),
               lambda:go(ao=list(reversed(a))),
               lambda:go(t={"a":[(14,19,2)],"z":tex["z"]}),
               lambda:go(t={"a":[(14,15,3)],"z":tex["z"]})):
        try:fn()
        except ValueError:pass
        else:raise ValueError("slotedge_fixture_rejection")
    print("GT_SHARED_SLOT_EDGE_CONTROLS_PASS=9",flush=True)

def actual(a):
    role=roles();old=receipt(CHAIN,49002112712)
    prior=receipt(LINKED,48974551101)
    packet=json.loads(read(a.private_names,8192))
    need(packet["run"]==a.run and packet["role_digest"]==canonical(role)
         and (packet["original_owners_rehashed"],packet["original_shader_objects"],packet["original_owner_bytes"])==(14,165,488439356),"slotedge_packet")
    actual_chain=json.loads(read(a.chain_report,256*1024))
    need(canonical(actual_chain)==old["canonical_chain_json_digest"],"slotedge_chain_exact_replay")
    need(json.loads(read(a.baseline,256*1024))==prior["observed"],"slotedge_raster_exact_replay")
    results=[]
    def checked_plan(ref,act,serial,tex):
        plans=raster.fill.plan(ref,act,serial,tex)
        ri=raster.fragment.refl.resources(ref["q"],"separate_images")
        joined=raster.fragment.binding.resource_join_bounded(ref["q"],act["q"],tex,4,ref["edges"],act["edges"])
        need(joined["complete_named_coordinate_candidate"] and joined["named_edge_unique_matches"]==2
             and joined["image_coordinate_type_exact"]==joined["sampler_coordinate_type_exact"]==2
             and joined["image_coordinate_collisions"]==joined["sampler_identity_collisions"]==0,"slotedge_typed_join")
        q=map_order(packet["names"],ri,tex,ref["edges"],act["edges"],plans[0][3],plans[1][3],raster.fragment.binding.decode)
        results.append(q)
        return plans
    with tempfile.TemporaryDirectory(prefix="gt-slot-edge-",dir=a.private) as td:
        d=Path(td);out=d/"linked-stage-abi.json"
        chain.stage_fragment_abi(a.baseline.parent/"fragment-execution-abi.json",d/"fragment-execution-abi.json")
        ns=SimpleNamespace(private=a.private,decoder=a.decoder,output=out,run=a.run,linked_calibration=a.linked_calibration)
        clone(raster.linked.actual,{"fill":SimpleNamespace(**{**vars(raster.fill),"plan":checked_plan})})(ns)
        need(json.loads(read(out,256*1024))==raster.relocate.prior(),"slotedge_linked_exact_replay")
    need(len(results)==1,"slotedge_plan_once")
    q=results[0];slot=q["reference_plan_indices"][role["conditional_shared_field_setter_slots"][0]]
    c=actual_chain["consumer"]
    metrics={}
    for key,field in (("cross","comparison_rows"),("storage","storage_control_rows"),("perturbation","perturbation_control_rows")):
        rows=[r["metric"] for r in c[field] if r["slot"]==slot]
        need(len(rows)==4 and all(m["compared_components"]==11172 and m["nonfinite_pairs"]==m["write_coverage_mismatch_pixels"]==0 for m in rows),"slotedge_metric_scope")
        exact=sum(m["finite_exact_components"] for m in rows);n=sum(m["compared_components"] for m in rows)
        need(exact==n if key!="perturbation" else exact<n and all(m["max_finite_abs_difference"]>0 for m in rows),"slotedge_metric_control")
        metrics[key]=dict(rows=len(rows),exact=exact,compared=n,max_difference=max(m["max_finite_abs_difference"] for m in rows))
    q.update(status="OBSERVED_SHARED_TEXTURE_STATIC_SLOT_EDGE_JOIN",prior_role_run=49005277436,
             prior_host_chain_run=49002112712,prior_linked_raster_run=48974551101,
             original_owners_rehashed=14,original_shader_objects=165,original_pass_ordinal=12,
             managed_shared_serialized_slot=0,matched_host_chain_slot=slot,
             actual_unity_compiled_candidate=True,exact_prior_host_chain_replay=True,
             exact_prior_linked_raster_replay=True,exact_linked_stage_abi_replay=True,
             independently_joined_typed_edges=True,authored_controls=9,
             selected_host_chain_metrics=metrics,**FLAGS)
    with a.output.open("x") as fp:json.dump(q,fp,sort_keys=True,indent=2)
    print("GT_SHARED_SLOT_EDGE_JOIN_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true");p.add_argument("--capture",action="store_true")
    for k in ("source","zip2","private-names","private","decoder","linked-calibration","chain-report","baseline","output"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.selftest:calibrate()
        elif a.capture:capture(a)
        else:actual(a)
    except Exception as e:
        if a.selftest:raise
        label=str(e)
        safe_label=label if isinstance(e,ValueError) and re.fullmatch(r"slotedge_[a-z0-9_]{1,100}",label) else type(e).__name__
        print("GT_SHARED_SLOT_EDGE_JOIN_INCONCLUSIVE "+safe_label,file=sys.stderr,flush=True)
        raise SystemExit(2) from None

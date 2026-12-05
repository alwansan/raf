"""Authenticate original builtin PPtrs and compare actual Unity builtin resource metadata.
Only aggregate counts leave the private runner. Program equivalence is not inferred.
"""
import argparse,contextlib,json,math,re,unittest
from collections import Counter
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.gt_material_route_values import normalize
from scripts.b22_verify_material_scalars import _float_bits
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from tools.gt_full_b46_native_arrays.flagged_export_empty_keyword_repair import keyword_state
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_expanded_texture_builtin_run as builtin
from tools.gt_full_b46_native_arrays import flagged_expanded_shader_audit as shader
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as closure
from tools.gt_full_b46_native_arrays import shader_program_census as census
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
need=gate.need
def identity(v):
    return dict(guid=v[0],fileId=v[1])
def source_pass_descriptors(p):
    result=[]
    for sub in p["m_SubShaders"]:
        rows=[]
        for x in sub["m_Passes"]:
            need(x["m_Type"]==0,"builtin_pass_descriptor_type")
            state=x["m_State"]
            names=[v for k,v in state["m_Tags"].get("tags",[]) if k.casefold()=="lightmode"]
            name=state["m_Name"]
            need(type(name) is str and len(name)<=1024 and len(names)<=1 and all(type(v) is str and len(v)<=1024 for v in names),"builtin_pass_descriptor_schema")
            rows.append(dict(name=name,hasLightMode=bool(names),lightMode=names[0] if names else ""))
        result.append(dict(rows=rows))
    return result

def descriptor(row,fold=False):
    need(type(row) is dict and type(row["name"]) is str and len(row["name"])<=1024 and type(row["hasLightMode"]) is bool and type(row["lightMode"]) is str and len(row["lightMode"])<=1024 and (row["hasLightMode"] or row["lightMode"]==""),"builtin_pass_descriptor_schema")
    return (row["name"].casefold() if fold else row["name"],row["hasLightMode"],row["lightMode"].casefold() if fold else row["lightMode"])

def mode_bucket(row):
    if not row["hasLightMode"]:return "absent"
    value=row["lightMode"].casefold()
    return value if value in ("forwardbase","forwardadd","shadowcaster","deferred","meta","motionvectors","depthonly","depthnormals","always","vertex","vertexlm","vertexlmrgbm","prepassbase","prepassfinal") else "other"

def residual_alignment(source,actual):
    # Only the already observed one-extra-pass case. Do not select an
    # arbitrary alignment when minimum mismatch scores are tied.
    a=[descriptor(x) for x in source];b=[descriptor(x) for x in actual]
    if len(b)!=len(a)+1:return dict(state="not_one_extra")
    candidates=[]
    for i in range(len(b)):
        pairs=list(zip(a,b[:i]+b[i+1:]))
        names=sum(x[0]!=y[0] and x[1:]==y[1:] for x,y in pairs)
        modes=sum(x[0]==y[0] and x[1:]!=y[1:] for x,y in pairs)
        both=sum(x[0]!=y[0] and x[1:]!=y[1:] for x,y in pairs)
        candidates.append((names+modes+both,i,names,modes,both))
    score=min(x[0] for x in candidates);best=[x for x in candidates if x[0]==score]
    q=dict(state="unique_minimum" if len(best)==1 else "ambiguous_minimum",minimum_descriptor_mismatches=score,minimum_candidates=len(best))
    if len(best)==1:
        _,i,n,m,k=best[0]
        q.update(candidate_extra_ordinal=i,candidate_extra_light_mode_class=mode_bucket(actual[i]),name_only_mismatches=n,mode_only_mismatches=m,both_mismatches=k)
    return q

def effective_partition(q,expected,extra=False):
    need(type(q) is dict and type(q["observed"]) is bool,"builtin_effective_partition")
    keys=("nullPointer","nonnullPointer","unreadable") if extra else ("identityUnproved","propertyAbsent","typeMismatch","exact","drift","unreadable")
    need(type(q["expected"]) is int and 0<=q["expected"]<=4096 and all(type(q[k]) is int and 0<=q[k]<=4096 for k in keys),"builtin_effective_partition")
    if expected is not None:need(q["expected"]==expected,"builtin_effective_partition")
    if extra:
        need(all(type(q[k]) is int and 0<=q[k]<=4096 for k in ("neutralUv","nonneutralUv","uvUnreadable")),"builtin_effective_partition")
    else:
        need(all(type(q[k]) is int and 0<=q[k]<=4096 for k in ("defaultExact","defaultDrift","defaultUnreadable")),"builtin_effective_partition")
    if q["observed"]:
        need(sum(q[k] for k in keys)==q["expected"],"builtin_effective_partition")
        if extra:need(q["neutralUv"]+q["nonneutralUv"]+q["uvUnreadable"]==q["expected"],"builtin_effective_partition")
        else:need(q["defaultExact"]+q["defaultDrift"]+q["defaultUnreadable"]==q["exact"]+q["drift"],"builtin_effective_partition")
    return q

def align_passes(source,actual):
    a=[descriptor(x) for x in source];b=[descriptor(x) for x in actual]
    af=[descriptor(x,True) for x in source];bf=[descriptor(x,True) for x in actual]
    q=dict(source_count=len(a),actual_count=len(b),exact_candidates=0,casefold_candidates=0,state="count_difference_not_one")
    if len(a)==len(b):
        q["state"]="ordered_exact_descriptors" if a==b else "ordered_casefold_only_descriptors" if af==bf else "ordered_descriptor_difference"
        return q
    if len(b)!=len(a)+1:return q
    exact=[i for i in range(len(b)) if b[:i]+b[i+1:]==a]
    folded=[i for i in range(len(b)) if bf[:i]+bf[i+1:]==af]
    q.update(exact_candidates=len(exact),casefold_candidates=len(folded))
    if len(exact)==1:
        i=exact[0];q.update(state="unique_exact_single_insertion",extra_ordinal=i,extra_light_mode_class=mode_bucket(actual[i]),extra_name_empty=actual[i]["name"]=="")
    elif len(exact)>1:q["state"]="ambiguous_exact_single_insertion"
    elif len(folded)==1:
        i=folded[0];q.update(state="unique_casefold_only_single_insertion",extra_ordinal=i,extra_light_mode_class=mode_bucket(actual[i]),extra_name_empty=actual[i]["name"]=="")
    elif len(folded)>1:q["state"]="ambiguous_casefold_single_insertion"
    else:q["state"]="no_single_insertion_alignment"
    if q["state"]=="no_single_insertion_alignment":
        q["residual_diagnostic"]=residual_alignment(source,actual)
    return q

def shader_contract(t):
    p=t["m_ParsedForm"]
    q,passes=closure.source_profile(p)
    rows=[]
    for x in p["m_PropInfo"]["m_Props"]:
        name=x["m_Name"];typ=x["m_Type"];flags=x["m_Flags"];tex=x["m_DefTexture"]
        need(type(name) is str and bool(name) and len(name)<=1024 and type(typ) is int and type(flags) is int,"builtin_property_schema")
        rows.append(dict(name=name,kind=typ,flags=flags,defaults=[_float_bits(x["m_DefValue[%d]"%i]) for i in range(4)],textureDimension=tex["m_TexDim"],textureDefault=tex["m_DefaultName"]))
    need(len({x["name"] for x in rows})==len(rows) and len(rows)==q["source_authored_property_count"],"builtin_property_schema")
    normal=[sum(x["m_Type"]==0 for x in sub["m_Passes"]) for sub in p["m_SubShaders"]]
    types=Counter(str(x["m_Type"]) for sub in p["m_SubShaders"] for x in sub["m_Passes"])
    need(sum(types.values())==sum(passes) and sum(normal)==q["source_normal_pass_count"],"builtin_source_topology")
    # Read source code inventories independently of the editor's serialized topology.
    # Inventory errors never imply that source bytes are absent.
    program=dict(census_observed=False,strict_inventory_observed=False)
    try:
        obs,unique=census.observe(t)
        program.update(census_observed=True,stage_counts=obs["stage_counts"],link_states=obs["link_states"],route_states=obs["route_states"],table_state=obs["table_state"],distinct_linked_programs=len(unique))
    except (ValueError,KeyError,TypeError,OverflowError,RuntimeError,NotImplementedError):pass
    try:
        _,n,stage_rows,codes,pairs=direct.program_inventory(t)
        need(n==sum(passes) and 2*len(pairs)<=len(stage_rows),"builtin_program_scope")
        program.update(strict_inventory_observed=True,strict_stage_rows=len(stage_rows),strict_exact_pairs=len(pairs),strict_unpaired_rows=len(stage_rows)-2*len(pairs),strict_distinct_programs=len(codes))
    except (ValueError,KeyError,TypeError,OverflowError,RuntimeError,NotImplementedError):pass
    descriptors=source_pass_descriptors(p)
    need([len(x["rows"]) for x in descriptors]==passes,"builtin_pass_descriptor_scope")
    return dict(name=p["m_Name"],passCounts=passes,normalPassCounts=normal,sourcePassTypeCounts=dict(types),sourceProgramCensus=program,passDescriptors=descriptors,properties=rows)
def material_contract(t,owner,ext,maps,built):
    n=normalize(t);_,_,valid,invalid=keyword_state(t)
    def vals(field):
        return [dict(name=k,values=list(v) if isinstance(v,tuple) else [v]) for k,v in sorted(n[field].items())]
    slots=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
    need(all(ptr==(0,0) and uv is not None for ptr,uv in slots.values()),"builtin_material_texture_scope")
    target=resolve_pointer(owner,ext,t["m_Shader"]);sk=(48,*target) if target else None
    actual=built.get(sk) or maps.get(sk)
    return dict(name=t["m_Name"],queue=t["m_CustomRenderQueue"],shaderKnown=actual is not None,shaderGuid=actual[0] if actual else "",shaderFileId=actual[1] if actual else 0,colors=vals("m_Colors"),floats=vals("m_Floats"),ints=vals("m_Ints"),valid=sorted(valid),invalid=sorted(invalid),slots=[dict(name=k,uv=[_float_bits(x) for x in uv]) for k,(_,uv) in sorted(slots.items())])

def stage(a,out):
    actual=json.loads((BASE/"original-builtin-resource-admission-actual-47519334627.json").read_text())
    need(actual["actual_run"]==47519334627 and actual["identity_gate_pass"] is True and actual["full_gate_pass"] is False and actual["observed"]["all_five_exact_builtin_resource_identities"] is True and actual["observed"]["all_five_builtin_metadata_exact"] is False,"builtin_prior_actual")
    diff=json.loads((BASE/"original-builtin-metadata-difference-actual-47521027149.json").read_text())
    dr=diff["observed"]["rows"]["shaders"]
    need(diff["actual_run"]==47521027149 and diff["observed"]["all_five_exact_builtin_resource_identities"] is True and [x["source_pass_counts"] for x in dr]==[[4,3],[4,4],[7,7]] and [x["actual_serialized_pass_counts"] for x in dr]==[[5,4],[5,5],[8,8]] and all(x["topology_read"] and not x["topology_exception"] for x in dr),"builtin_prior_topology")
    aligned=json.loads((BASE/"original-builtin-pass-ordinal-alignment-actual-47526332894.json").read_text())
    ar=aligned["observed"]["rows"]["shaders"]
    need(aligned["actual_run"]==47526332894 and aligned["observed"]["actual_observed"] is True and aligned["observed"]["all_five_exact_builtin_resource_identities"] is True and len(ar)==3 and all(x["pass_descriptor_read"] for x in ar),"builtin_prior_alignment")
    need(all(v["state"]=="unique_exact_single_insertion" and v["extra_light_mode_class"]=="meta" and v["extra_ordinal"]==v["source_count"] for x in ar[:2] for v in x["pass_descriptor_alignment"]) and all(v["state"]=="no_single_insertion_alignment" for v in ar[2]["pass_descriptor_alignment"]),"builtin_prior_alignment")
    old=json.loads((BASE/"flagged-expanded-texture-builtin-audit-actual-47485128417.json").read_text())
    need(old["actual_run"]==47485128417 and old["builtin_material_trace_exact"]==2 and old["builtin_shader_trace_exact"]==3 and old["builtin_renderer_links_exact"]==4 and old["builtin_shader_links_exact"]==148 and old["builtin_payload_equivalence"] is False,"builtin_prior")
    p,known,plan,_,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["prior_selected_630_graph_exact"] is True,"builtin_source_links")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"];need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"builtin_instance")
    out["phase"]="source_builtin_identity"
    proof=builtin.run_builtin(root,known,plan,project,rt,mt)
    need(proof["renderer_link_states"]=={"same_export_builtin_pointer_exact":4} and proof["material_shader_pointer_states"].get("same_export_builtin_shader_pointer_exact")==148 and proof["counts"].get("bad_material_source_texenv_rows")==10 and proof["counts"].get("bad_material_source_nonnull_texenv_rows",0)==0,"builtin_links")
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    skeys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    need(len(mats)==203 and len(skeys)==11,"builtin_scope")
    maps,bad,aliases=link.target_maps(((mt,{21,48}),),mats|skeys)
    built,_=builtin.builtin_maps(mt,bad&(mats|skeys));need(len(built)==5 and len(set(built.values()))==5 and Counter(k[0] for k in built)=={21:2,48:3},"builtin_exact_trace")
    weights=Counter(tuple(e["target"]) for e in plan["origin_edges"] if e["target"][0]==21)
    bindings={}
    for k,t,ext in payload.source_trees(root,known,mats):
        need(t is not None,"builtin_material_tree")
        target=resolve_pointer(k[1],ext,t["m_Shader"]);bindings[k]=(48,*target) if target else None
    _,shader_weights,unresolved=shader.consumer_weights(plan["origin_edges"],mats,bindings,skeys)
    out["phase"]="source_builtin_contracts"
    records={}
    for k,t,ext in payload.source_trees(root,known,set(built)):
        need(t is not None,"builtin_source_tree")
        r=identity(built[k]);r["weight"]=weights[k] if k[0]==21 else shader_weights[k]
        r["materialConsumers"]=sum(v==k for v in bindings.values()) if k[0]==48 else 0
        r.update(material_contract(t,k[1],ext,maps,built) if k[0]==21 else shader_contract(t))
        records[k]=r
    need(set(records)==set(built),"builtin_source_tree")
    materials=[records[k] for k in sorted(records) if k[0]==21];shaders=[records[k] for k in sorted(records) if k[0]==48]
    need(sum(r["weight"] for r in materials)==4 and sum(len(r["slots"]) for r in materials)==10 and sum(r["weight"] for r in shaders)==8177 and sum(sum(r["passCounts"]) for r in shaders)==29,"builtin_material_scope")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"builtin_source_hash")
    dest=a.private/"builtin-resource-private";need(not dest.exists(),"builtin_destination");dest.mkdir(mode=0o700)
    (dest/"builtin-plan.json").write_text(json.dumps(dict(schema=1,materials=materials,shaders=shaders),allow_nan=False,separators=(",",":")),encoding="utf8")
    out.update(status="STAGED_ORIGINAL_BUILTIN_RESOURCE_ADMISSION",phase="complete",source_unchanged=True,material_count=2,shader_count=3,material_renderer_slots=4,shader_native_material_links=148,shader_renderer_slot_weight=sum(r["weight"] for r in shaders),source_material_slots=10,source_shader_properties=sum(len(r["properties"]) for r in shaders),source_shader_passes=sum(sum(r["passCounts"]) for r in shaders),source_material_shader_known=sum(r["shaderKnown"] for r in materials),source_program_census=[dict(ordinal=i,renderer_slot_weight=x["weight"],source_pass_counts=x["passCounts"],source_normal_pass_counts=x["normalPassCounts"],source_pass_type_counts=x["sourcePassTypeCounts"],program=x["sourceProgramCensus"]) for i,x in enumerate(shaders)],actual_unity=False)
def checked_diff(d,expected,texture=False):
    fields=("source","actual","exact","missing","extra","drift","unreadable")
    need(type(d) is dict and type(d["readable"]) is bool and all(type(d[k]) is int and 0<=d[k]<=4096 for k in fields) and d["source"]==expected,"builtin_field_partition")
    if d["readable"]:
        need(d["source"]==d["missing"]+d["exact"]+d["drift"]+d["unreadable"] and d["actual"]==d["extra"]+d["exact"]+d["drift"]+d["unreadable"],"builtin_field_partition")
        if texture:
            need(all(type(d[k]) is int and 0<=d[k]<=d["drift"] for k in ("nonnull","uvDrift")),"builtin_field_partition")
    return d["readable"] and d["exact"]==expected==d["actual"]

def pass_diagnosis(q,p):
    need(type(q["topologyRead"]) is bool and type(q["topologyException"]) is bool and type(q["activePassCount"]) is int and -1<=q["activePassCount"]<=4096,"builtin_topology_count")
    counts=q["actualPassCounts"];need(type(counts) is list and len(counts)<=128 and all(type(x) is int and 0<=x<=4096 for x in counts),"builtin_topology_count")
    if not q["topologyRead"]:return "serialized_topology_api_unproved"
    if counts==p["passCounts"]:return "serialized_topology_exact"
    if counts==p["normalPassCounts"]:return "normal_only_count_match_not_equivalence"
    if not counts:return "serialized_topology_empty"
    if len(counts)!=len(p["passCounts"]):return "serialized_subshader_count_difference"
    return "serialized_pass_count_difference"

def audit(a,out):
    st=json.loads(a.receipt.read_text());need(st["status"]=="STAGED_ORIGINAL_BUILTIN_RESOURCE_ADMISSION" and st["source_unchanged"] is True,"builtin_stage")
    p=a.private/"builtin-resource-private";plan=json.loads((p/"builtin-plan.json").read_text());r=json.loads((a.private/"builtin-resource-result.json").read_text())
    need(r["runId"]==a.run_id and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["vulkan"] is True and r["planSha"]==zip2.fingerprint(p/"builtin-plan.json")[1],"builtin_editor_guard")
    need(len(plan["materials"])==2 and len(plan["shaders"])==3 and len(r["materials"])<=2 and len(r["shaders"])<=3,"builtin_editor_scope")
    fields={"materials":("resolved","identity","nameExact","shaderKnown","shaderIdentity","queueExact","savedColorsExact","savedFloatsExact","savedIntsExact","savedTexenvExact","savedKeywordsExact","exception"),"shaders":("resolved","identity","nameExact","supported","noErrors","topologyExact","propertyNamesTypesExact","propertyFlagsExact","propertyDefaultsExact","exception")}
    counts={};rows={}
    for k in fields:
        c=Counter();rows[k]=[]
        for i,q in enumerate(r[k]):
            need(q["index"]==i and all(type(q[f]) is bool for f in fields[k]),"builtin_editor_row")
            c.update(f for f in fields[k] if q[f])
            row={f:q[f] for f in fields[k]};row["ordinal"]=i
            row["renderer_slot_weight"]=plan[k][i]["weight"]
            if k=="materials":
                expected=plan[k][i]
                details={}
                for field,source,flag in (("colorDiff","colors","savedColorsExact"),("floatDiff","floats","savedFloatsExact"),("intDiff","ints","savedIntsExact"),("textureDiff","slots","savedTexenvExact")):
                    d=q[field];need(checked_diff(d,len(expected[source]),source=="slots")==q[flag],"builtin_field_gate")
                    details[field]=d
                row["field_differences"]=details
                row["missing_float_effective"]=effective_partition(q["missingFloatEffective"],details["floatDiff"]["missing"] if details["floatDiff"]["readable"] else None)
                row["extra_texenv_observations"]=effective_partition(q["extraTexenv"],details["textureDiff"]["extra"] if details["textureDiff"]["readable"] else None,True)
            else:
                expected=plan[k][i];label=pass_diagnosis(q,expected)
                need(q["topologyExact"]==(label=="serialized_topology_exact"),"builtin_topology_gate")
                row.update(topology_state=label,source_pass_counts=expected["passCounts"],source_normal_pass_counts=expected["normalPassCounts"],actual_serialized_pass_counts=q["actualPassCounts"],active_pass_count=q["activePassCount"],topology_read=q["topologyRead"],topology_exception=q["topologyException"],source_program_census=expected["sourceProgramCensus"])
                need(type(q["passDescriptorRead"]) is bool and type(q["passDescriptorException"]) is bool,"builtin_pass_descriptor_flags")
                actual=q["actualPassDescriptors"]
                row.update(pass_descriptor_read=q["passDescriptorRead"],pass_descriptor_exception=q["passDescriptorException"],pass_descriptor_alignment=[])
                if q["passDescriptorRead"]:
                    need(q["topologyRead"] and not q["passDescriptorException"] and [len(x["rows"]) for x in actual]==q["actualPassCounts"],"builtin_pass_descriptor_scope")
                    if len(actual)==len(expected["passDescriptors"]):
                        row["pass_descriptor_alignment"]=[align_passes(a["rows"],b["rows"]) for a,b in zip(expected["passDescriptors"],actual)]
                    else:row["pass_descriptor_subshader_count_difference"]=True
                else:need(not actual,"builtin_pass_descriptor_scope")
            row["metadata_exact"]=all(q[f] for f in fields[k] if f!="exception") and not q["exception"]
            c["metadata_exact"]+=int(row["metadata_exact"]);rows[k].append(row)
        counts[k]=dict(c)
    complete=r["phase"]=="complete" and r["referenceAssetReopened"] is True and r["serializedPointersExact"] is True and r["settingsRestored"] is True and len(r["materials"])==2 and len(r["shaders"])==3
    out.update(status="OBSERVED_ORIGINAL_BUILTIN_RESOURCE_ADMISSION",phase="complete",actual_observed=complete,source_unchanged=True,reference_asset_reopened=r["referenceAssetReopened"],serialized_pointers_exact=r["serializedPointersExact"],settings_restored=r["settingsRestored"],counts=counts,rows=rows,all_five_exact_builtin_resource_identities=complete and counts["materials"].get("identity")==2 and counts["shaders"].get("identity")==3,all_five_builtin_metadata_exact=complete and counts["materials"].get("metadata_exact")==2 and counts["shaders"].get("metadata_exact")==3,builtin_shader_program_equivalence_verified=False,original_runtime_rendering_verified=False)
class Controls(unittest.TestCase):
    def test_residual_unique(self):
        a=[self.pass_row("A","ForwardBase"),self.pass_row("B","ShadowCaster"),self.pass_row("C","Deferred")]
        b=[a[0],self.pass_row("B","Always"),a[2],self.pass_row("Extra","Meta")]
        q=residual_alignment(a,b)
        self.assertEqual((q["state"],q["minimum_descriptor_mismatches"],q["mode_only_mismatches"],q["candidate_extra_ordinal"]),("unique_minimum",1,1,3))
    def test_residual_tie(self):
        a=[self.pass_row("A","ForwardBase")]
        q=residual_alignment(a,[self.pass_row("B","Meta"),self.pass_row("C","Always")])
        self.assertEqual(q["state"],"ambiguous_minimum");self.assertNotIn("candidate_extra_ordinal",q)
    def test_effective_partition(self):
        q=dict(observed=True,expected=2,identityUnproved=0,propertyAbsent=1,typeMismatch=0,exact=1,drift=0,unreadable=0,defaultExact=1,defaultDrift=0,defaultUnreadable=0)
        self.assertEqual(effective_partition(q,2)["exact"],1)
        q["defaultDrift"]=1
        with self.assertRaises(ValueError):effective_partition(q,2)
    def test_extra_texenv_partition(self):
        q=dict(observed=True,expected=2,nullPointer=1,nonnullPointer=1,unreadable=0,neutralUv=1,nonneutralUv=0,uvUnreadable=1)
        self.assertEqual(effective_partition(q,2,True)["nonnullPointer"],1)
        q["expected"]=3
        with self.assertRaises(ValueError):effective_partition(q,3,True)
    @staticmethod
    def pass_row(name,mode=None):
        return dict(name=name,hasLightMode=mode is not None,lightMode=mode or "")
    def test_single_insertion_alignment(self):
        a=[self.pass_row("A","ForwardBase"),self.pass_row("B","ShadowCaster")]
        q=align_passes(a,[a[0],self.pass_row("X","Meta"),a[1]])
        self.assertEqual((q["state"],q["extra_ordinal"],q["extra_light_mode_class"]),("unique_exact_single_insertion",1,"meta"))
        self.assertNotIn("X",json.dumps(q))
    def test_ambiguous_and_drift(self):
        a=self.pass_row("A","ForwardBase");b=self.pass_row("B","Meta")
        self.assertEqual(align_passes([a],[a,a])["state"],"ambiguous_exact_single_insertion")
        self.assertEqual(align_passes([a],[b,b])["state"],"no_single_insertion_alignment")
        self.assertEqual(align_passes([a],[b])["state"],"ordered_descriptor_difference")
    def test_casefold_not_exact_and_unknown_mode(self):
        a=self.pass_row("A","ForwardBase");b=self.pass_row("a","FORWARDBASE")
        q=align_passes([a],[b,self.pass_row("X","PrivateOther")])
        self.assertEqual((q["state"],q["extra_light_mode_class"]),("unique_casefold_only_single_insertion","other"))
        self.assertNotIn("PrivateOther",json.dumps(q))
    def test_absent_mode_distinct_and_invalid(self):
        self.assertNotEqual(descriptor(self.pass_row("A")),descriptor(self.pass_row("A","")))
        with self.assertRaises(ValueError):descriptor(dict(name="A",hasLightMode=False,lightMode="Meta"))
    def test_field_difference_partition(self):
        d=dict(readable=True,source=3,actual=4,exact=1,missing=1,extra=2,drift=1,unreadable=0)
        self.assertFalse(checked_diff(d,3));d["extra"]=1
        with self.assertRaises(ValueError):checked_diff(d,3)
    def test_topology_not_inferred(self):
        p=dict(passCounts=[4,3],normalPassCounts=[3,2]);q=dict(topologyRead=False,topologyException=True,activePassCount=3,actualPassCounts=[])
        self.assertEqual(pass_diagnosis(q,p),"serialized_topology_api_unproved")
        q.update(topologyRead=True,topologyException=False,actualPassCounts=[3,2])
        self.assertEqual(pass_diagnosis(q,p),"normal_only_count_match_not_equivalence")
        q["actualPassCounts"]=[4,3];self.assertEqual(pass_diagnosis(q,p),"serialized_topology_exact")
    def test_identity(self):
        self.assertEqual(identity(("a"*32,7,0)),dict(guid="a"*32,fileId=7))
    def test_numeric_bits(self):
        self.assertEqual(_float_bits(1.0),1065353216)
        self.assertNotEqual(_float_bits(-0.0),_float_bits(0.0))
def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--zip2",type=Path);ap.add_argument("--run-id");a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_ORIGINAL_BUILTIN_RESOURCE_ADMISSION",phase="start",original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/("builtin-resource-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["status"]="INCONCLUSIVE_ORIGINAL_BUILTIN_RESOURCE_ADMISSION";out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"builtin_[a-z_]{1,80}",ex.args[0]):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print("GT_ORIGINAL_BUILTIN_RESOURCE "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

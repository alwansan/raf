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

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
need=gate.need
def identity(v):
    return dict(guid=v[0],fileId=v[1])
def shader_contract(t):
    p=t["m_ParsedForm"]
    q,passes=closure.source_profile(p)
    rows=[]
    for x in p["m_PropInfo"]["m_Props"]:
        name=x["m_Name"];typ=x["m_Type"];flags=x["m_Flags"];tex=x["m_DefTexture"]
        need(type(name) is str and bool(name) and len(name)<=1024 and type(typ) is int and type(flags) is int,"builtin_property_schema")
        rows.append(dict(name=name,kind=typ,flags=flags,defaults=[_float_bits(x["m_DefValue[%d]"%i]) for i in range(4)],textureDimension=tex["m_TexDim"],textureDefault=tex["m_DefaultName"]))
    need(len({x["name"] for x in rows})==len(rows) and len(rows)==q["source_authored_property_count"],"builtin_property_schema")
    return dict(name=p["m_Name"],passCounts=passes,properties=rows)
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
    need(sum(r["weight"] for r in materials)==4 and sum(len(r["slots"]) for r in materials)==10,"builtin_material_scope")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"builtin_source_hash")
    dest=a.private/"builtin-resource-private";need(not dest.exists(),"builtin_destination");dest.mkdir(mode=0o700)
    (dest/"builtin-plan.json").write_text(json.dumps(dict(schema=1,materials=materials,shaders=shaders),allow_nan=False,separators=(",",":")),encoding="utf8")
    out.update(status="STAGED_ORIGINAL_BUILTIN_RESOURCE_ADMISSION",phase="complete",source_unchanged=True,material_count=2,shader_count=3,material_renderer_slots=4,shader_native_material_links=148,shader_renderer_slot_weight=sum(r["weight"] for r in shaders),source_material_slots=10,source_shader_properties=sum(len(r["properties"]) for r in shaders),source_shader_passes=sum(sum(r["passCounts"]) for r in shaders),source_material_shader_known=sum(r["shaderKnown"] for r in materials),actual_unity=False)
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
            if k=="materials":row["metadata_exact"]=all(q[f] for f in fields[k] if f!="exception") and not q["exception"]
            else:row["metadata_exact"]=all(q[f] for f in fields[k] if f!="exception") and not q["exception"]
            c["metadata_exact"]+=int(row["metadata_exact"]);rows[k].append(row)
        counts[k]=dict(c)
    complete=r["phase"]=="complete" and r["referenceAssetReopened"] is True and r["serializedPointersExact"] is True and r["settingsRestored"] is True and len(r["materials"])==2 and len(r["shaders"])==3
    out.update(status="OBSERVED_ORIGINAL_BUILTIN_RESOURCE_ADMISSION",phase="complete",actual_observed=complete,source_unchanged=True,reference_asset_reopened=r["referenceAssetReopened"],serialized_pointers_exact=r["serializedPointersExact"],settings_restored=r["settingsRestored"],counts=counts,rows=rows,all_five_exact_builtin_resource_identities=complete and counts["materials"].get("identity")==2 and counts["shaders"].get("identity")==3,all_five_builtin_metadata_exact=complete and counts["materials"].get("metadata_exact")==2 and counts["shaders"].get("metadata_exact")==3,builtin_shader_program_equivalence_verified=False,original_runtime_rendering_verified=False)
class Controls(unittest.TestCase):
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

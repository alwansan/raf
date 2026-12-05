"""Separate exact exporter builtin link proof from native payload and shader semantics."""
import argparse,contextlib,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_texture_audit as texture
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_scene_admission_boundary as boundary
from tools.gt_full_b46_native_arrays import flagged_missing_scene_resource_expansion as exp
from tools.gt_top_resource_closure import probe
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts import gt_zip2_payloads as zip2

def need(ok,code):gate.need(ok,code)

def builtin_trace(p):
    if type(p) is not dict or set(p)!={"file_id","guid","type"}:return None
    f,g,t=p["file_id"],p["guid"],p["type"]
    if type(f) is not int or not -(1<<63)<=f<(1<<63) or not f or type(g) is not str or g.lower() not in boundary.BUILTINS or type(t) is not int or t!=0:return None
    return g.lower(),f,t

def builtin_yaml(p):
    if type(p) is not dict or set(p)!={"fileID","guid","type"}:return None
    try:
        f,t=p["fileID"],p["type"]
        if type(f) is str:f=gate.yaml_integer(f)
        if type(t) is str:t=gate.yaml_integer(t)
        return builtin_trace(dict(file_id=f,guid=p["guid"],type=t))
    except (TypeError,ValueError):return None

def builtin_maps(mt,keys):
    result={};states=Counter();seen=set()
    for row in mt["objects"]:
        cls=row.get("class_id")
        if cls not in (21,48):continue
        try:k=(cls,*gate.trace_source(row["source"]))
        except (KeyError,ValueError,TypeError):continue
        if k not in keys:continue
        need(k not in seen,"builtin_duplicate_trace");seen.add(k)
        p=builtin_trace(row.get("export"))
        if p is not None:result[k]=p;states[str(cls)+"_canonical_builtin_trace"]+=1
        else:states[str(cls)+"_not_canonical_builtin"]+=1
    states["trace_rows_missing"]=len(keys-seen)
    return result,states

def absent_owner_state(target,known):
    if target is None:return "source_null"
    owner,pid=target
    if "Raft_Data/"+owner in known:return "source_owner_in_manifest"
    # These exact well-known Unity special resource names are labels only.
    # Name recognition is not proof that the requested object is installed.
    if owner.lower() in ("unity default resources","unity_builtin_extra","unity editor resources"):
        return "recognized_builtin_owner_name_unproved"
    return "source_owner_absent_manifest_other"

def run_builtin(root,known,plan,project,rt,mt):
    matkeys={tuple(k) for k in plan["targets"] if k[0]==21}
    skeys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    edges=plan["origin_edges"]
    origins={tuple(r["origin"]) for r in edges}
    maps,bad,aliases=link.target_maps(((rt,{23,33}),(mt,{21,48})),origins|matkeys|skeys)
    badkeys=bad&(matkeys|skeys)
    builtin,states=builtin_maps(mt,badkeys)
    inverse=defaultdict(set)
    for key,p in builtin.items():inverse[p].add(key)
    counts=Counter();links=Counter();shaders=Counter();source_special=Counter()
    counts["builtin_trace_alias_targets"]=sum(len(keys)>1 for keys in inverse.values())
    affected=[r for r in edges if tuple(r["target"]) in badkeys]
    from tools.gt_top_original_renderer.probe import actual_docs
    wanted=defaultdict(set)
    for r in affected:
        k=tuple(r["origin"])
        if k in maps and k not in aliases:wanted[maps[k][0]].add(maps[k][1])
    docs=actual_docs(project,wanted)
    for r in affected:
        k=tuple(r["origin"]);target=tuple(r["target"])
        if k not in maps or maps[k] not in docs:links["origin_unproved"]+=1;continue
        try:
            cls,b=docs[maps[k]];need(cls==k[0]==23,"builtin_renderer_class")
            v=b["m_Materials"];need(type(v) is list and len(v)==r["cardinality"],"builtin_cardinality")
            actual=builtin_yaml(v[r["ordinal"]]);expect=builtin.get(target)
            if expect is None:links["builtin_trace_unproved"]+=1
            elif len(inverse[expect])!=1:links["builtin_trace_alias"]+=1
            elif actual==expect:links["same_export_builtin_pointer_exact"]+=1
            else:links["builtin_pointer_drift"]+=1
        except (KeyError,ValueError,TypeError,IndexError):links["pointer_unproved"]+=1
    paths=probe.file_index(project,{maps[k][0] for k in matkeys if k in maps and k not in aliases})
    for k,source,ext in payload.source_trees(root,known,matkeys):
        if source is None:shaders["source_material_unproved"]+=1;continue
        try:
            target=resolve_pointer(k[1],ext,source["m_Shader"])
            source_special[absent_owner_state(target,known)]+=1
            sk=(48,*target) if target is not None else None
            if k in badkeys:
                counts["builtin_or_bad_material_source_tree"]+=1
                slots=normalize_texenvs(source["m_SavedProperties"]["m_TexEnvs"])
                counts["bad_material_source_texenv_rows"]+=len(slots)
                counts["bad_material_source_nonnull_texenv_rows"]+=sum(pathid!=0 for (fileid,pathid),uv in slots.values())
                shaders["source_material_has_no_native_export_identity"]+=1
                continue
            if k not in maps or k in aliases:shaders["material_trace_unproved"]+=1;continue
            g,fid=maps[k]
            tree=strict_mapping(probe.document(paths[g][0],fid,21));actual=tree["Material"]["m_Shader"]
            expect=builtin.get(sk)
            if expect is not None:
                if len(inverse[expect])!=1:shaders["builtin_shader_trace_alias"]+=1
                elif builtin_yaml(actual)==expect:shaders["same_export_builtin_shader_pointer_exact"]+=1
                else:shaders["builtin_shader_pointer_drift"]+=1
            elif sk in badkeys:shaders["shader_builtin_trace_unproved"]+=1
            elif sk in maps and sk not in aliases:
                norm={n:str(v) if n in ("fileID","type") and type(v) is int else v for n,v in actual.items()}
                shaders["native_shader_pointer_exact" if gate.doc_pointer(norm,g)==maps[sk] else "native_shader_pointer_drift"]+=1
            else:shaders["source_shader_untraced"]+=1
        except (KeyError,ValueError,TypeError,AttributeError,OverflowError,OSError):shaders["source_or_export_pointer_unproved"]+=1
    need(sum(links.values())==len(affected) and sum(shaders.values())==203,"builtin_partition")
    return dict(builtin_trace_states=dict(states),counts=dict(counts),affected_renderer_links=len(affected),renderer_link_states=dict(links),material_shader_pointer_states=dict(shaders),source_shader_owner_states=dict(source_special),builtin_original_payload_equivalence_verified=False,builtin_shader_program_equivalence_verified=False,actual_unity_builtin_resolution_verified=False)

def run(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["source_targets"]==839 and prior["prior_selected_630_graph_exact"] is True,"texture_builtin_prior")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"]
    need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"texture_builtin_instance")
    out["phase"]="builtin";out["builtin"]=run_builtin(root,known,plan,project,rt,mt)
    out["phase"]="texture";out["texture"]=texture.audit(root,known,plan,project,tt,rt,mt,p)
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"texture_source_hash")
    out.update(status="OBSERVED_EXPANDED_TEXTURE_BUILTIN_AUDIT",phase="complete",source_unchanged=True,original_full_scene_dependency_closure_verified=False,original_scene_import_verified=False)

class Controls(unittest.TestCase):
    def test_builtin_exact_type(self):
        g=sorted(boundary.BUILTINS)[0]
        p=dict(file_id=21,guid=g,type=0)
        self.assertEqual(builtin_trace(p),(g,21,0))
        self.assertEqual(builtin_yaml(dict(fileID="21",guid=g,type="0")),(g,21,0))
        self.assertIsNone(builtin_trace(dict(p,type=2)))
        self.assertIsNone(builtin_trace(dict(p,guid="a"*32)))
        self.assertIsNone(builtin_yaml(dict(fileID=0,guid=g,type=0)))
    def test_builtin_owner_not_proof(self):
        self.assertEqual(absent_owner_state(("unity_builtin_extra",1),{}),"recognized_builtin_owner_name_unproved")
        self.assertEqual(absent_owner_state(("x",1),{}),"source_owner_absent_manifest_other")
        self.assertEqual(absent_owner_state(("x",1),{"Raft_Data/x":None}),"source_owner_in_manifest")

def main():
    ap=argparse.ArgumentParser()
    for k in ("private","zip2","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_EXPANDED_TEXTURE_BUILTIN_AUDIT",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/"expanded-texture-builtin-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("texture_builtin_prior","texture_builtin_instance","builtin_duplicate_trace","builtin_partition","texture_instance","texture_scope","texture_source_hash","texture_source_partition","texture_spool_budget","texture_spool_hash","texture_result_partition","texture_trace_type"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_EXPANDED_TEXTURE_BUILTIN "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())

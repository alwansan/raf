"""Version-2 empty stream admission for the exact observed 66-alpha cohort.

The rejected v1 audit and its diagnostic remain byte-identical. Reuse all
source, payload, metadata, pointer, file and editor proof gates. A version-2
document is not rewritten; only exact zero offset/size and empty path are
admitted. No other stream representation is accepted in this retry.
"""
import argparse,json,re,struct
from pathlib import Path
from tools.gt_terrain_alpha_native_import import audit as old
s,p,binding,ex,counted=old.s,old.p,old.binding,old.ex,old.counted
need,sha,read,write=old.need,old.sha,old.read,old.write
meta,stage_sources,protect,verify_protected=old.meta,old.stage_sources,old.protect,old.verify_protected
null_pointers,extra_equal=old.null_pointers,old.extra_equal
MAX,FIELDS,STAGE,PASS=old.MAX,old.FIELDS,old.STAGE,old.PASS
PRIOR=old.ROOT/"terrain-alpha-native-stage-diagnostic-actual-47019129567.json"
BLOB="70d0d4fdd3b926e78e3b76b705ea44e76cda9796"
def receipt_ok(r):
    q=r["observed"]
    need(r["run"]==47019129567 and r["job"]==143956091225 and r["conclusion"]=="success"
         and r["code_and_receipt_pins"]==98 and r["public_reference_pins"]==10
         and r["retained_controls_passed"]==63 and r["new_controls_passed"]==12
         and q["status"]=="OBSERVED_NATIVE_ALPHA_STAGE_DIAGNOSTIC" and q["phase"]=="complete"
         and q["diagnostic_complete"] is True and q["all_target_predicates_admitted"] is False
         and q["source_state_counts"]=={"admitted":66} and q["export_state_counts"]=={"stream_shape":66}
         and q["first_target_state_counts"]=={"export_stream_shape":66}
         and q["stream_shape_counts"]=={"version2_empty":66}
         and q["source_extra_states"]==q["export_extra_states"]=={k:{"admitted":66} for k in old.EXTRA}
         and binding.qualified(q["prior_binding_recheck"])
         and q["prior_binding_recheck"]["alpha_link_states"]=={"same_file_local_equal":66}
         and q["distinct_protected_export_files"]==66 and q["strict_protected_population_equal"] is True
         and q["observed_export_files_rehashed"] is True and q["source_unchanged"] is True
         and q["serialized_export_inputs_verified_unchanged"]==32 and q["private_texture_staging_written"] is False
         and q["editor_started"] is False and q["unity"] is False and q["production_integration"] is False
         and q["device"] is False and q["XAPK"] is False)
    return True
def history():
    plan=old.history();receipt_ok(s.c.pinned_json(PRIOR,BLOB));return plan
def require_version2_empty(fields):
    need("m_StreamData" in fields)
    stream=p.node_mapping(fields["m_StreamData"])
    need(set(stream)=={"serializedVersion","offset","size","path"}
         and p.scalar(stream["serializedVersion"])=="2"
         and p.scalar(stream["offset"])=="0" and p.scalar(stream["size"])=="0"
         and p.scalar(stream["path"])=="")
def isolate(raw,fid):
    import yaml
    need(type(fid) is int and fid!=0 and -(2**63)<=fid<2**63 and 0<len(raw)<=MAX)
    text=raw.decode("utf-8");need(text.startswith("%YAML 1.1"))
    hs=list(ex.yaml_audit.DOC.finditer(text));need(0<len(hs)<=65536)
    ids=[int(h[2]) for h in hs];need(len(ids)==len(set(ids)) and all(ex.yaml_audit.pid(i) for i in ids))
    head=text[:hs[0].start()]
    need(head in ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n","%YAML 1.1\r\n%TAG !u! tag:unity3d.com,2011:\r\n"))
    found=[(i,h) for i,h in enumerate(hs) if int(h[2])==fid]
    need(len(found)==1 and int(found[0][1][1])==28 and "stripped" not in found[0][1].group(0))
    i,h=found[0];end=hs[i+1].start() if i+1<len(hs) else len(text);body=text[h.end():end]
    need(not any(isinstance(e,yaml.AliasEvent) for e in yaml.parse(body,Loader=yaml.BaseLoader)))
    root=yaml.compose(body,Loader=yaml.BaseLoader);fields=p.node_mapping(root);need(set(fields)=={"Texture2D"})
    null_pointers(fields["Texture2D"]);f=p.node_mapping(fields["Texture2D"])
    require_version2_empty(f)
    return (head+text[h.start():end]).encode("utf-8"),f
def stage_inner(args,plan,progress):
    counts,rows,catalog,prior_rows=plan
    progress["phase"]="private_path"
    need(not args.private.exists() and not args.seal.exists() and re.fullmatch(r"[0-9]+-[0-9]+-[0-9a-f]{40}",args.run_id))
    progress["phase"]="source_model"
    model=binding.source_model(args.destination,counts,rows,catalog,prior_rows)
    progress["phase"]="same_instance_binding"
    tr,w1,b02=[ex.yaml_audit.read_trace(x) for x in (args.trace,args.w1,args.b02)]
    b=binding.compare_fields(model,tr,w1,b02,args.project)
    need(binding.qualified(b) and b["alpha_link_states"]=={"same_file_local_equal":66})
    _,textures=binding.mappings(model,tr,w1,b02)
    progress["phase"]="source_snapshot"
    source=stage_sources(args.destination,model,rows)
    need(set(source)==set(textures))
    args.private.mkdir(mode=0o700);files={};items=[];used=set();total=0
    for i,key in enumerate(sorted(source)):
        progress["phase"]="typed_export_lookup"
        src=source[key];ptr=textures[key];path=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".asset"})
        progress["phase"]="isolate_version2_empty"
        isolated,f=isolate(read(path),ptr[1])
        progress["version2_empty_admitted"]+=1
        progress["phase"]="payload"
        payload_state,payload=counted.counted_bytes(f)
        need(payload_state=="counted_hex_length_verified" and len(payload)==src["raw_bytes"] and sha(payload)==src["raw_sha256"])
        progress["phase"]="integer_metadata"
        expected=(src["raw_bytes"],bytes.fromhex(src["raw_sha256"]),src["integers"])
        need(all(p.compare_int(expected,f,k)=="integer_equal" for k in FIELDS))
        progress["phase"]="sampler"
        values={k:("admitted",struct.pack("<i",v) if k=="m_MipBias" else v) for k,v in src["sampler"].items()}
        need(all(v=="equal" for v in s.compare_values(values,s.export_values(f)).values()))
        progress["phase"]="extra_metadata"
        extra_equal(src["extra"],f)
        progress["phase"]="diagnostic_guid_meta"
        g=sha(("GT_STANDALONE_ALPHA:"+args.run_id+":"+str(i)).encode())[:32]
        need(g not in used and g not in {v[0] for v in textures.values()});used.add(g)
        m=meta(g,ptr[1]);label=f"a{i:02d}";total+=len(isolated)
        need(total<=512*1024**2)
        progress["phase"]="write_private_pair"
        write(args.private/(label+".asset.bytes"),isolated);write(args.private/(label+".meta.bytes"),m)
        progress["phase"]="protect_export_files"
        protect(args.project,path,files);protect(args.project,path.with_name(path.name+".meta"),files)
        items.append(dict(index=i,guid=g,file_id=ptr[1],asset_bytes=len(isolated),asset_sha256=sha(isolated),
                          meta_sha256=sha(m),**src))
        progress["fully_admitted"]+=1
    progress["phase"]="population"
    need(len(items)==66 and len(files)==66 and progress["fully_admitted"]==66 and progress["version2_empty_admitted"]==66)
    cfg=dict(run_id=args.run_id,items=items)
    raw=(json.dumps(cfg,separators=(",",":"))+"\n").encode();need(len(raw)<=256*1024)
    write(args.private/"input.json",raw);write(args.seal,(json.dumps(dict(input_sha256=sha(raw),protected=files))+"\n").encode())
    progress["phase"]="export_rehash"
    verify_protected(args.project,files)
    return dict(status=STAGE,version2_empty_streams_admitted=66,native_alpha_inputs=66,protected_export_files=66,raw_payload_admitted=66,
                sampler_fields_admitted=396,integer_fields_admitted=396,extra_fields_admitted=198,
                original_assets_withheld_until_private_guard=True,terrain_documents_staged=0,
                source_unchanged=True,production_integration=False,device=False,XAPK=False)

def stage(args):
    progress=dict(phase="retained_scope",fully_admitted=0,version2_empty_admitted=0)
    plan=None;authenticated=False
    try:
        plan=history();rows=plan[1];progress["phase"]="source_authentication"
        ex.verify_original(args.source,rows);ex.verify_staged(args.destination,rows);authenticated=True
        q=stage_inner(args,plan,progress)
    except Exception:
        q=dict(status="INCONCLUSIVE_NATIVE_ALPHA_STANDALONE",**progress,
               production_integration=False,device=False,XAPK=False)
    if authenticated:
        try:
            ex.verify_staged(args.destination,rows);ex.verify_original(args.source,rows)
            q["source_unchanged"]=True;q["serialized_export_inputs_verified_unchanged"]=32
        except Exception:
            q=dict(status="INCONCLUSIVE_NATIVE_ALPHA_STANDALONE",phase="source_rehash",production_integration=False,device=False,XAPK=False)
    return q
def verify(args):
    history()
    return old.verify(args)
def main():
    z=argparse.ArgumentParser();z.add_argument("mode",choices=("stage","verify"))
    for k in ("source","destination","project","trace","w1","b02","private","seal","report"):z.add_argument("--"+k,type=Path)
    z.add_argument("--run-id");z.add_argument("--exit-code");args=z.parse_args()
    try:q=stage(args) if args.mode=="stage" else verify(args)
    except Exception:q=dict(status="INCONCLUSIVE_NATIVE_ALPHA_STANDALONE",phase=args.mode,production_integration=False,device=False,XAPK=False)
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_ALPHA_NATIVE_V2_"+args.mode.upper()+" "+json.dumps(q,sort_keys=True))
    return 0 if q["status"] in (PASS,STAGE) else 2
if __name__=="__main__":raise SystemExit(main())

"""CPU-only observation of strict standalone alpha admission, no staging writes.
Unchanged audit.snapshot and audit.isolate remain the acceptance predicates.
Only fixed enum/count observations leave the disposable runner.
"""
import argparse,contextlib,json,os,re,struct
from collections import Counter
from pathlib import Path
from tools.gt_terrain_alpha_native_import import audit as a
s,p,ex=a.s,a.p,a.ex
PRIOR=a.ROOT/"terrain-alpha-native-import-actual-47017863596.json"
BLOB="3e589de8cb2605d344caea7dbcc282977cb4d867"
PASS="OBSERVED_NATIVE_ALPHA_STAGE_DIAGNOSTIC"
EXTRAS={"m_ColorSpace":"color_space","m_TextureDimension":"dimension","m_IsReadable":"readable"}
SOURCE=("admitted","typed_read","payload","integer_shape","integer_population","dimensions","mips","format","image_count","image_size","sampler",
        *(v+"_"+k for v in EXTRAS.values() for k in ("missing","shape","value")),"strict_snapshot_unknown")
EXPORT=("admitted","lookup","bounded_read","utf8","preamble","headers","anchor","yaml","root","pointer","stream_shape","stream_nonempty",
        "strict_isolate_unknown","payload_representation","payload_length","payload_digest","integers","sampler","extra_missing","extra_shape",
        "extra_drift","source_unadmitted","metadata","protected_file","unknown")
def need(ok):
    if not ok:raise ValueError("alpha_stage_diagnostic_contract")
def history():
    plan=a.history();r=s.c.pinned_json(PRIOR,BLOB)
    need(r["run"]==47017863596 and r["job"]==143951813613 and r["conclusion"]=="failure"
         and r["failed_phase"]=="private_texture_staging" and r["code_and_receipt_pins"]==97
         and r["retained_controls_passed"]==53 and r["new_controls_passed"]==10
         and r["stage"]["verified_serialized_bytes"]==233248736 and r["export"]["exit_code"]==0
         and r["export"]["private_trace_files_present"]==3 and r["observed"]["phase"]=="stage"
         and r["observed"]["status"]=="INCONCLUSIVE_NATIVE_ALPHA_STANDALONE"
         and r["editor_started"] is False and r["saved_snapshots_verified"]==0)
    return plan
def extra_source(tree,k):
    prefix=EXTRAS[k]
    if k not in tree:return prefix+"_missing"
    v=tree[k]
    if k=="m_IsReadable":
        if type(v) not in (bool,int):return prefix+"_shape"
        if v not in (0,1):return prefix+"_value"
    elif type(v) is not int:return prefix+"_shape"
    elif (k=="m_ColorSpace" and v not in (0,1)) or (k=="m_TextureDimension" and v!=2):return prefix+"_value"
    return "admitted"
def source_reason(tree):
    try:p.source_bytes(tree)
    except Exception:return "payload"
    try:v=p.snapshot(tree)[2]
    except Exception:return "integer_shape"
    if set(v)!=set(a.FIELDS):return "integer_population"
    if not (0<v["m_Width"]<=8192 and 0<v["m_Height"]<=8192):return "dimensions"
    if not 1<=v["m_MipCount"]<=16:return "mips"
    if not 0<v["m_TextureFormat"]<=255:return "format"
    if v["m_ImageCount"]!=1:return "image_count"
    if not 0<v["m_CompleteImageSize"]<=p.MAX_BYTES:return "image_size"
    try:
        if not all(st=="admitted" for st,x in s.source_values(tree).values()):return "sampler"
    except Exception:return "sampler"
    for k in a.EXTRA:
        st=extra_source(tree,k)
        if st!="admitted":return st
    return "admitted"
def source_classify(tree):
    st=source_reason(tree)
    try:src=a.snapshot(tree)
    except Exception:return ("strict_snapshot_unknown" if st=="admitted" else st),None
    need(st=="admitted");return "admitted",src
def stream_shape(fields):
    if "m_StreamData" not in fields:return "absent"
    try:
        m=p.node_mapping(fields["m_StreamData"])
        if set(m) not in ({"offset","size","path"},{"serializedVersion","offset","size","path"}):return "other_shape"
        if any(p.scalar(m[k])!="0" for k in ("offset","size")) or p.scalar(m["path"])!="":return "nonempty_or_unproven"
        if "serializedVersion" not in m:return "unversioned_empty"
        return {"1":"version1_empty","2":"version2_empty"}.get(p.scalar(m["serializedVersion"]),"other_version_empty")
    except Exception:return "other_shape"
def isolate_reason(raw,fid):
    import yaml
    try:text=raw.decode("utf-8")
    except Exception:return "utf8","unobserved",None
    if not text.startswith("%YAML 1.1"):return "preamble","unobserved",None
    hs=list(ex.yaml_audit.DOC.finditer(text));ids=[int(h[2]) for h in hs]
    if not 0<len(hs)<=65536 or len(ids)!=len(set(ids)) or not all(ex.yaml_audit.pid(i) for i in ids):return "headers","unobserved",None
    if text[:hs[0].start()] not in ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n","%YAML 1.1\r\n%TAG !u! tag:unity3d.com,2011:\r\n"):return "preamble","unobserved",None
    found=[(i,h) for i,h in enumerate(hs) if int(h[2])==fid]
    if len(found)!=1 or int(found[0][1][1])!=28 or "stripped" in found[0][1].group(0):return "anchor","unobserved",None
    i,h=found[0];end=hs[i+1].start() if i+1<len(hs) else len(text);body=text[h.end():end]
    try:
        if any(isinstance(e,yaml.AliasEvent) for e in yaml.parse(body,Loader=yaml.BaseLoader)):return "yaml","unobserved",None
        root=p.node_mapping(yaml.compose(body,Loader=yaml.BaseLoader))
    except Exception:return "yaml","unobserved",None
    if set(root)!={"Texture2D"}:return "root","unobserved",None
    try:f=p.node_mapping(root["Texture2D"])
    except Exception:return "root","unobserved",None
    st=stream_shape(f)
    try:a.null_pointers(root["Texture2D"])
    except Exception:return "pointer",st,f
    if st=="nonempty_or_unproven":return "stream_nonempty",st,f
    if st not in ("absent","unversioned_empty"):return "stream_shape",st,f
    return "admitted",st,f
def isolate_classify(raw,fid):
    reason,stream,fields=isolate_reason(raw,fid)
    try:isolated,original=a.isolate(raw,fid)
    except Exception:return ("strict_isolate_unknown" if reason=="admitted" else reason),stream,fields,None
    need(reason=="admitted");return "admitted",stream,original,isolated
def extra_export(src,f,k):
    if k not in f:return "extra_missing"
    try:raw=p.scalar(f[k])
    except Exception:return "extra_shape"
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)",raw) or len(raw)>10:return "extra_shape"
    return "admitted" if int(raw)==src[k] else "extra_drift"
def compare(src,f):
    st,raw=a.counted.counted_bytes(f)
    if st!="counted_hex_length_verified" or raw is None:return "payload_representation"
    if len(raw)!=src["raw_bytes"]:return "payload_length"
    if a.sha(raw)!=src["raw_sha256"]:return "payload_digest"
    expect=(src["raw_bytes"],bytes.fromhex(src["raw_sha256"]),src["integers"])
    if not all(p.compare_int(expect,f,k)=="integer_equal" for k in a.FIELDS):return "integers"
    values={k:("admitted",struct.pack("<i",v) if k=="m_MipBias" else v) for k,v in src["sampler"].items()}
    if not all(v=="equal" for v in s.compare_values(values,s.export_values(f)).values()):return "sampler"
    for k in a.EXTRA:
        st=extra_export(src["extra"],f,k)
        if st!="admitted":return st
    a.extra_equal(src["extra"],f);return "admitted"
def sources(dest,model,rows):
    import UnityPy
    wanted={x for z in model.values() for x in z};need(len(wanted)==66);out={};counts={k:Counter() for k in a.EXTRA}
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/owner));need(env.file.unity_version==s.dep.shapes.EXPECTED_VERSION)
            for key in sorted(wanted):
                if key[0]!=owner:continue
                need(key not in out)
                try:
                    obj=env.file.objects.get(key[1]);need(obj is not None and s.prior.native_id(obj,key[1],s.alpha.TARGET))
                    tree=obj.read_typetree(check_read=True);need(type(tree) is dict)
                except Exception:
                    out[key]=("typed_read",None)
                    for k in a.EXTRA:counts[k]["unobserved"]+=1
                    continue
                for k in a.EXTRA:counts[k][extra_source(tree,k)]+=1
                out[key]=source_classify(tree)
            del env
    need(set(out)==wanted and all(sum(v.values())==66 for v in counts.values()))
    return out,{k:dict(v) for k,v in counts.items()}
def partition(vals,allowed):
    c=Counter(vals);need(set(c)<=set(allowed) and sum(c.values())==66);return dict(c)
def first(src,exp):return "source_"+src if src!="admitted" else "export_"+exp if exp!="admitted" else "admitted"
def diagnose(args,q):
    q["phase"]="retained";counts,rows,catalog,prior_rows=history()
    q["phase"]="authenticate";ex.verify_original(args.source,rows);ex.verify_staged(args.destination,rows)
    try:
        q["phase"]="source_model";model=a.binding.source_model(args.destination,counts,rows,catalog,prior_rows)
        q["phase"]="binding";tr,w1,b02=[ex.yaml_audit.read_trace(x) for x in (args.trace,args.w1,args.b02)]
        binding=a.binding.compare_fields(model,tr,w1,b02,args.project)
        need(a.binding.qualified(binding) and binding["alpha_link_states"]=={"same_file_local_equal":66})
        _,tex=a.binding.mappings(model,tr,w1,b02)
        q["phase"]="source_snapshot";src,shapes=sources(args.destination,model,rows);need(set(src)==set(tex))
        q["phase"]="export_admission";files={};states={};streams=Counter();extras={k:Counter() for k in a.EXTRA};total=0;used=set()
        for i,key in enumerate(sorted(src)):
            ss,snap=src[key];ptr=tex[key];f=None;stream="unobserved";isolated=None
            try:path=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".asset"})
            except Exception:es="lookup"
            else:
                try:raw=a.read(path)
                except Exception:es="bounded_read"
                else:es,stream,f,isolated=isolate_classify(raw,ptr[1])
                try:a.protect(args.project,path,files);a.protect(args.project,path.with_name(path.name+".meta"),files)
                except Exception:
                    if es=="admitted":es="protected_file"
            streams[stream]+=1
            for k in a.EXTRA:extras[k][extra_export(snap["extra"],f,k) if snap is not None and f is not None else "unobserved"]+=1
            if es=="admitted":
                if snap is None:es="source_unadmitted"
                else:
                    try:es=compare(snap,f)
                    except Exception:es="unknown"
            if es=="admitted":
                try:
                    g=a.sha(("GT_STANDALONE_ALPHA:"+args.run_id+":"+str(i)).encode())[:32]
                    need(g not in used and g not in {v[0] for v in tex.values()});used.add(g)
                    need(len(a.meta(g,ptr[1]))>0);total+=len(isolated)
                except Exception:es="metadata"
            states[key]=es
        need(set(states)==set(src) and sum(streams.values())==66 and all(sum(v.values())==66 for v in extras.values()))
        sc=partition([v[0] for v in src.values()],SOURCE);ec=partition(list(states.values()),EXPORT)
        fc=Counter(first(src[k][0],states[k]) for k in src);need(sum(fc.values())==66)
        q["phase"]="export_rehash"
        for rel,digest in files.items():
            path=args.project/rel
            need(path.resolve().is_relative_to(args.project.resolve()) and a.sha(a.read(path))==digest)
        q.update(source_state_counts=sc,source_extra_states=shapes,export_state_counts=ec,first_target_state_counts=dict(fc),
                 stream_shape_counts=dict(streams),export_extra_states={k:dict(v) for k,v in extras.items()},
                 distinct_protected_export_files=len(files),strict_protected_population_equal=len(files)==66,
                 aggregate_isolated_budget_pass=total<=512*1024**2,all_target_predicates_admitted=fc["admitted"]==66,
                 prior_binding_recheck=binding,observed_export_files_rehashed=True)
    finally:
        ex.verify_staged(args.destination,rows);ex.verify_original(args.source,rows)
        q.update(source_unchanged=True,serialized_export_inputs_verified_unchanged=32)
    q.update(status=PASS,phase="complete",diagnostic_complete=True)
def main():
    z=argparse.ArgumentParser()
    for k in ("source","destination","project","trace","w1","b02","report"):z.add_argument("--"+k,type=Path,required=True)
    z.add_argument("--run-id",required=True);args=z.parse_args()
    q=dict(status="INCONCLUSIVE_NATIVE_ALPHA_STAGE_DIAGNOSTIC",phase="retained",diagnostic_complete=False,
           private_texture_staging_written=False,editor_started=False,unity=False,production_integration=False,device=False,XAPK=False)
    try:need(re.fullmatch(r"[0-9]+-[0-9]+-[0-9a-f]{40}",args.run_id));diagnose(args,q)
    except Exception:q["failure_category"]="diagnostic_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_ALPHA_NATIVE_STAGE_DIAGNOSTIC "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())

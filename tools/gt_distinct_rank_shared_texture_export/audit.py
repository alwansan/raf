"""One immutable staged source -> actual same-instance export of shared textures.
No original shader or texture replacement; no Unity editor, draw or player.
All identities, paths, payloads and hashes remain on disposable runner.
"""
import argparse,contextlib,hashlib,json,re,shutil,struct,uuid
from collections import Counter,defaultdict
from pathlib import Path
import yaml
from tools.gt_distinct_rank_provider_closure import audit as census
from tools.gt_distinct_rank_provider_twelve import audit as twelve
from tools.gt_distinct_rank_provider_twentyfour import audit as last
from tools.gt_distinct_rank_integration_scope import audit as scope
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_top_resource_closure import probe as resources,prestage,texture_observation as semantics
from tools.gt_top_original_renderer import probe as graph
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_shader_fanout import audit as fanout
from scripts import gt_particle108_source_pixel_parity as pixels,b15_texture_sampler_parity as sampler
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs

HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46595107197.json")
CAP=3*1024**3
SCAN_CAP=12*1024**3
FILE_CAP=512*1024**2
PRE="OBSERVED_SHARED_TEXTURE_EXPORT_INPUT_SCOPE"
STATUS="OBSERVED_SHARED_TEXTURE_SAME_EXPORT_CLOSURE_AUDIT"
need=scope.need

def history():
    last.history()
    h=json.loads(HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46595107197 and h["job"]==142462147027 and
         h["head"]=="f5320a129026f02cd83731a8698496a6e00815c3" and
         h["conclusion"]==h["compact_plan_guard_conclusion"]==h["runner_guard_conclusion"]=="success" and
         r["status"]==last.STATUS and r["provider_sha_verified"] is True and
         r["selected_targets"]==r["authenticated_payloads"]==r["bc3_chains_exact"]==24 and
         r["cumulative_new_source_payload_observations"]==39 and r["remaining_unproved_targets"]==0 and
         r["same_export_membership_reverified"] is False and r["integration_install_performed"] is False,
         "source_closure_receipt")
    return r

def population(a,*,acquire):
    src,sh,mat,tree,rows,groups,pins,old=exp.census(a)
    more=exp.selected_providers(src,groups,pins)
    for name,rec in more:
        if acquire:src.acquire(name)
        else:src.file(name)
    root=a.original/"Raft_Data"
    owners=set(pins)|{"globalgamemanagers"}|{name for name,_ in more}
    docs,targets,slots,nulls,bad,bad_slots=census.material_targets(src,sh,mat,owners)
    known=set(closure.texture_targets(src,mat,tree))
    need(census.matching_population(docs,targets,slots,nulls,bad,bad_slots,known),"source_population_drift")
    plans=defaultdict(list);new_groups=defaultdict(list)
    for k in sorted(targets):
        obj=src.obj(k,"Texture2D");t=obj.read_typetree(check_read=False)
        tex,name=closure.source_adapter(t,obj)
        need(name is not None,"unexpected_inline")
        rec=src.records.get(prestage.exact_rel(name))
        need(rec is not None,"provider_manifest")
        off,n,layout=twelve.descriptor(t,obj,name,(rec[1],rec[2]))
        plans[name].append((k,off,n))
        if k not in known:new_groups[name].append(k)
    # The same exact immutable partition, not a new size-only substitution.
    last.select(new_groups,src.records,467520)
    # Only descriptor closure of the established geometry stream is needed by
    # this export. No geometry payload comparison, draws or rerun of BC mips.
    mesh_streams={}
    for k in sorted({v[3] for v in rows}):
        t=src.obj(k[1:],"Mesh").read_typetree()
        name,off,n=exp.geo.source_stream_descriptor(t["m_StreamData"])
        if n:
            rec=src.records.get(prestage.exact_rel(name))
            need(rec is not None and off+n<=rec[1],"mesh_stream_extent")
            mesh_streams[name]=rec
    need(len(mesh_streams)==1 and sum(r[1] for r in mesh_streams.values())==96576,"mesh_stream_drift")
    all_streams=set(plans)|set(mesh_streams)
    total=467520+sum(src.records[prestage.exact_rel(n)][1] for n in all_streams)
    need(total<=CAP and all(len(v)<=42 for v in plans.values()),"source_stage_budget")
    packet=dict(shader=list(sh),material=list(mat),
        material_keys=[list(k) for k in sorted(docs)],known=[list(k) for k in sorted(known)],
        streams=[dict(name=n,size=src.records[prestage.exact_rel(n)][1],
            sha=src.records[prestage.exact_rel(n)][2],requests=[[list(k),off,size] for k,off,size in plans.get(n,[])])
            for n in sorted(all_streams)],additional_bytes=total)
    if acquire:
        for name in sorted(all_streams,key=lambda n:src.records[prestage.exact_rel(n)][1]):
            src.acquire(name)
        need(src.total==total and shutil.disk_usage(root).free>=6*1024**3,"source_stage_or_export_disk_budget")
    return src,sh,mat,tree,rows,docs,targets,known,plans,packet

def prepare(a,out):
    history();need(not a.plan.exists() and not a.plan.is_symlink(),"fresh_private_plan")
    out["phase"]="stage_exact_source_export_dependencies"
    src,sh,mat,tree,rows,docs,targets,known,plans,packet=population(a,acquire=True)
    with a.plan.open("x") as f:json.dump(packet,f,sort_keys=True)
    out.update(status=PRE,phase="complete",source_materials=14,source_targets=42,new_targets=39,
        additional_source_bytes=packet["additional_bytes"],texture_stream_providers=len(plans),
        mesh_streams_staged_for_export=1,geometry_payload_comparison_replayed=False)

def identities(docs,src,sh,mt,tx,known,source_docs,targets):
    inv=scope.reverse_trace(mt);approved=Counter();linked={};mats=[]
    material_keys=set();ptr_errors=0
    for i,(k,(p,ex)) in enumerate(sorted(docs.items())):
        row=dict(material_index=i,source_trace_exact=False,source_shader_exact=False,
            scalar_values_exact=False,saved_keywords_exact=False,texenv_slots=0,texenv_exact=0)
        mats.append(row)
        try:
            need(len(inv[k])==1,"source_material_alias")
            sk=inv[k][0];need(sk in source_docs and sk not in material_keys,"source_material_membership")
            material_keys.add(sk);row["source_trace_exact"]=True
            t=src.obj(sk,"Material").read_typetree()
            need(src.resolve(sk[0],t["m_Shader"])==sh,"source_material_shader")
            row["source_shader_exact"]=True
            row["scalar_values_exact"]=all(v["status"]=="MATCH" for v in candidate.value_observations(t,ex).values())
            row["saved_keywords_exact"]=graph.keywords(t)==graph.keywords(ex)
            before=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
            after=normalize_texenvs(ex["m_SavedProperties"]["m_TexEnvs"],exported=True)
            row["texenv_slots"]=len(before);need(set(before)==set(after),"texenv_property_drift")
            for name in sorted(before):
                try:
                    q=resources.check_texture_slot(before[name],after[name],sk[0],k[0],src.resolve,tx)
                    if q is not None:
                        target,ptr,kind=q
                        need(target in targets and target not in linked,"texture_identity_alias")
                        need(kind==3 and ptr[1]==2800000,"texture_storage_not_png_importer")
                        linked[target]=ptr
                        approved[p,ptr[0]]+=1
                    row["texenv_exact"]+=1
                except Exception:ptr_errors+=1
        except Exception as e:row["failure_type"]=type(e).__name__
    exact=(material_keys==set(source_docs) and set(linked)==set(targets)
        and len(set(linked.values()))==42 and len({v[0] for v in linked.values()})==42 and
        all(row["source_trace_exact"] and row["source_shader_exact"] and row["scalar_values_exact"]
            and row["saved_keywords_exact"] and row["texenv_slots"]==row["texenv_exact"]==4 for row in mats))
    return linked,approved,mats,exact,ptr_errors

def importer_observation(t,path,meta):
    row={}
    try:
        g,after=sampler.read_importer(path.with_name(path.name+".meta"))
        before=sampler.original_sampler(t)
        fields=[]
        for i,(x,(_,name)) in enumerate(zip(after,sampler.FIELDS)):
            fields.append("unset" if (x==-100.0 if name=="mipBias" else x==-1) else
                "exact" if (abs(before[i]-x)<=1e-6 if name=="mipBias" else before[i]==x) else "different")
        row["sampler_field_states"]=dict(zip((k for _,k in sampler.FIELDS),fields))
        im=yaml.load(meta,Loader=fanout.UniqueLoader)["TextureImporter"]
        def enum(name):
            v=im.get(name)
            return int(v) if type(v) is str and re.fullmatch(r"-?[0-9]+",v) else None
        space=t.get("m_ColorSpace");usage=t.get("m_LightmapFormat")
        row.update(source_color_space=space if space in (0,1) else None,
            source_usage=usage if type(usage) is int and 0<=usage<=11 else None,
            importer_srgb=enum("sRGBTexture"),importer_texture_type=enum("textureType"))
        # DXT5nm is admitted only by source-declared normal semantics; do
        # not pretend an unset importer value or raw PNG proves GPU sampling.
        row["normal_importer_matches_declared_usage"]=(enum("textureType")==1) if usage==3 else None
    except Exception:row["importer_fields_unproved"]=True
    return row

def guid_tokens(g):
    raw=bytes.fromhex(g)
    return {raw,uuid.UUID(hex=g).bytes_le,b"".join(raw[i:i+4][::-1] for i in range(0,16,4))}

def walk_pptrs(node,guids):
    counts=Counter()
    stack=[node]
    while stack:
        v=stack.pop()
        if type(v) is list:stack.extend(v)
        elif type(v) is dict:
            g=v.get("guid")
            if type(g) is str and g.lower() in guids:
                try:
                    kind,key=fanout.pointer(v,"0"*32)
                    if kind=="importer" and key==(g.lower(),2800000):counts[g.lower()]+=1
                except Exception:pass
            stack.extend(v.values())
    return counts

def typed_yaml(raw,guids,ascii_re,is_meta):
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    if is_meta:return walk_pptrs(yaml.load(text,Loader=fanout.UniqueLoader),guids)
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text));counts=Counter()
    for i,h in enumerate(heads):
        body=text[h.end():heads[i+1].start() if i+1<len(heads) else len(text)]
        if not ascii_re.search(body.encode("utf8")):continue
        need(fanout.HEAD.fullmatch(h.group()) is not None,"yaml_header")
        counts.update(walk_pptrs(yaml.load(body,Loader=fanout.UniqueLoader),guids))
    return counts

def serialized_header(raw):
    if len(raw)<20:return False
    meta,size,version,offset=struct.unpack_from(">4I",raw)
    if not 9<=version<=22:return False
    if version==22:
        if len(raw)<48:return False
        meta,size,offset=struct.unpack_from(">IQQ",raw,20)
    return size==len(raw) and 0<meta<=offset<size

def binary_typed(raw,token_to_guid):
    """Best-effort typed scan for recognized standalone Unity serialized files.
    External GUID bytes alone are never counted as typed PPtrs."""
    import UnityPy
    env=UnityPy.load(raw)
    fs=list(env.files.values())
    need(len(fs)==1 and type(fs[0]).__name__=="SerializedFile","binary_serialized_parse")
    f=fs[0];ext={}
    for i,e in enumerate(f.externals,1):
        token=getattr(e,"guid",None)
        if type(token) is str:
            try:token=bytes.fromhex(token.replace("-",""))
            except ValueError:continue
        if isinstance(token,(bytes,bytearray)) and bytes(token) in token_to_guid:ext[i]=token_to_guid[bytes(token)]
    counts=Counter();unreadable=0
    if ext:
        for o in f.objects.values():
            try:
                stack=[o.read_typetree(check_read=False)]
                while stack:
                    v=stack.pop()
                    if type(v) is list:stack.extend(v)
                    elif type(v) is dict:
                        i=v.get("m_FileID");pid=v.get("m_PathID")
                        if type(i) is int and i in ext and type(pid) is int and pid!=0:
                            counts["exact_target_pptrs" if pid==2800000 else "other_pathid_pptrs"]+=1
                        stack.extend(v.values())
            except Exception:unreadable+=1
    return len(ext),counts,unreadable

def scan(project,files,paths,approved):
    guids=set(paths);need(len(guids)==42,"texture_guid_population")
    ascii_re=re.compile(b"|".join(g.encode() for g in sorted(guids)),re.I)
    tokens={}
    for g in guids:
        for token in guid_tokens(g):
            need(token not in tokens or tokens[token]==g,"binary_guid_alias")
            tokens[token]=g
    binary_re=re.compile(b"|".join(re.escape(t) for t in sorted(tokens)))
    refs={g:Counter() for g in guids};sizes=0;binary=Counter();snapshot={}
    for p in sorted(files):
        raw=fanout.snapshot(p,FILE_CAP);sizes+=len(raw);need(sizes<=SCAN_CAP,"reference_scan_budget")
        snapshot[p]=hashlib.sha256(raw).digest()
        hits=Counter(m.group().decode("ascii").lower() for m in ascii_re.finditer(raw))
        is_yaml=raw.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML")
        is_meta=p.suffix==".meta"
        typed=Counter()
        if hits and (is_yaml or is_meta):
            try:typed=typed_yaml(raw,guids,ascii_re,is_meta)
            except Exception:binary["typed_yaml_parse_failures"]+=1
        for g in hits:
            row=refs[g];n=hits[g]
            if p==paths[g].with_name(paths[g].name+".meta"):
                decl=len(re.findall(rb"(?m)^guid:\s*"+g.encode()+rb"[ \t]*\r?$",raw))
                need(decl==1,"texture_meta_declaration")
                row["own_meta_declarations"]+=1;n-=1
            row["ascii_reference_occurrences"]+=n
            row["typed_importer_pptrs"]+=typed[g]
            expected=approved.get((p,g),0)
            if n==typed[g]==expected:row["source_proved_texenv_occurrences"]+=expected
            else:
                row["unadmitted_ascii_occurrences"]+=max(0,n-expected)
                row["unadmitted_files"]+=1
                row["other_typed_pptrs"]+=max(0,typed[g]-expected)
        # Binary candidate byte encodings are not a proof of PPtr identity.
        # Parse recognized standalone serialized files, report all other
        # opaque candidate files as unresolved (including bundles).
        if not is_yaml and not is_meta:
            cand={tokens[m.group()] for m in binary_re.finditer(raw)}
            if cand:
                binary["binary_guid_candidate_files"]+=1
                binary["binary_guid_candidate_target_file_pairs"]+=len(cand)
            if serialized_header(raw):
                binary["standalone_serialized_files"]+=1
                try:
                    n,c,u=binary_typed(raw,tokens)
                    binary["standalone_serialized_files_parsed"]+=1
                    binary["matching_external_guid_entries"]+=n
                    binary["typed_binary_target_pptrs"]+=c["exact_target_pptrs"]
                    binary["typed_binary_other_pathid_pptrs"]+=c["other_pathid_pptrs"]
                    binary["unreadable_binary_typetrees"]+=u
                except Exception:binary["standalone_serialized_parse_failures"]+=1
            elif cand:binary["opaque_binary_candidate_files"]+=1
            if raw.startswith((b"UnityFS",b"UnityRaw",b"UnityWeb")):binary["opaque_bundle_files"]+=1
    for g,row in refs.items():
        expected=sum(n for (p,k),n in approved.items() if k==g)
        row["expected_texenv_occurrences"]=expected
        row["all_ascii_classified"]=row["own_meta_declarations"]==1 and row["source_proved_texenv_occurrences"]==expected and row["unadmitted_files"]==0
    return refs,binary,sizes,snapshot

def verify(a,out):
    history();pre=json.loads(a.pre_receipt.read_text());packet=json.loads(a.plan.read_text())
    need(pre["status"]==PRE and pre["source_targets"]==42,"prestage_receipt")
    src,sh,mat,tree,rows,source_docs,targets,known,plans,recomputed=population(a,acquire=False)
    need(packet==recomputed,"source_stage_identity")
    out["phase"]="same_export_material_texture_join"
    w,b,rt=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    exp.trace_contract.check(w,b,rt);mt=graph.trace_map(w,{21,48});tx=graph.trace_map(b,{28})
    sf,sg,kind=mt[(48,*sh)];need(sf==4800000 and kind=="3","shader_identity")
    mapped,mk,sg2,_,_=exp.check_trace(a,sh,mat,rows,tree,out)
    need(sg==sg2,"shader_identity")
    files,_=fanout.registry.physical_entries(a.project/"Assets")
    docs=scope.shader_materials(a.project,files,sg)
    need(len(docs)==14 and mk in docs,"material_census")
    linked,approved,mats,exact,errors=identities(docs,src,sh,mt,tx,known,source_docs,targets)
    out.update(material_observations=mats,material_documents=len(docs),exact_texenv_slots=sum(x["texenv_exact"] for x in mats),
        exact_material_traces=sum(x["source_trace_exact"] for x in mats),distinct_joined_targets=len(linked),
        source_export_membership_exact=exact,texture_pointer_errors=errors)
    need(exact,"same_export_identity_join")
    idx=resources.file_index(a.project,{v[0] for v in linked.values()})
    need(len(idx)==42 and all(p.suffix.lower()==".png" for p,meta in idx.values()),"export_texture_storage")
    # Capture all target ranges from immutable provider bytes once per group.
    out["phase"]="same_export_source_top_mip_parity"
    obs=[];kindex={k:i for i,k in enumerate(sorted(targets))}
    root=a.original/"Raft_Data"
    for name,req in sorted(plans.items()):
        rec=src.records[prestage.exact_rel(name)]
        buffers=mip.capture(root/name,(rec[1],rec[2]),[(kindex[k],off,n) for k,off,n in req])
        for k,off,n in req:
            i=kindex[k];row=dict(target_index=i,previously_proven=k in known,source_payload_authenticated=True)
            obs.append(row)
            try:
                obj=src.obj(k,"Texture2D");t=obj.read_typetree(check_read=False);tex,_=closure.source_adapter(t,obj)
                path,meta=idx[linked[k][0]]
                need(len(re.findall(r"(?m)^TextureImporter:[ \t]*$",meta))==1,"texture_importer_identity")
                before=pixels.decode_payload(tex,bytes(buffers.pop(i)));after=pixels.read_export_png(path)
                raw=pixels.compare_pixels(before,after);sem=semantics.semantic_observation(t,before,after,raw)
                row.update(status="RAW_MATCH" if raw["rgba8_samples_equal"] else "DECLARED_TRANSFORM_MATCH" if sem["source_declared_transform_match"] else "MISMATCH",
                    pixels_compared=raw["pixel_coordinates_compared"],dimensions_match=raw["dimensions_match"],
                    rgb_mismatch_pixels=raw["rgb_mismatch_pixels"],alpha_mismatch_pixels=raw["alpha_mismatch_pixels"])
                row.update(importer_observation(t,path,meta))
            except Exception as e:row.update(status="UNPROVEN",failure_type=type(e).__name__)
    out.update(texture_observations=obs,source_ranges_authenticated=len(obs),
        new_top_mips_exact=sum(not x["previously_proven"] and x["status"] in ("RAW_MATCH","DECLARED_TRANSFORM_MATCH") for x in obs),
        all_top_mips_exact=sum(x["status"] in ("RAW_MATCH","DECLARED_TRANSFORM_MATCH") for x in obs),
        sampler_field_states=dict(Counter(s for x in obs for s in x.get("sampler_field_states",{}).values())))
    out["phase"]="typed_and_binary_incoming_reference_audit"
    refs,binary,n,snapshot=scan(a.project,files,{g:p for g,(p,_) in idx.items()},approved)
    files2,_=fanout.registry.physical_entries(a.project/"Assets")
    unchanged=files2==files and all(hashlib.sha256(fanout.snapshot(p,FILE_CAP)).digest()==snapshot[p] for p in files)
    need(unchanged,"audit_assets_changed")
    out.update(status=STATUS,phase="complete",physical_files_scanned=len(files),physical_bytes_scanned=n,
        incoming_reference_observations=[dict(texture_index=i,**dict(refs[g])) for i,g in enumerate(sorted(refs))],
        all_ascii_target_occurrences_classified=all(x["all_ascii_classified"] for x in refs.values()),
        binary_reference_observations=dict(binary),export_assets_unchanged_during_reference_audit=unchanged,
        source_material_texture_same_export_verified=True,
        same_export_all_42_top_mips_verified=out["all_top_mips_exact"]==42,
        native_reference_plan_admitted=False,binary_or_runtime_reference_closure_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","out"):
        p.add_argument("--"+k,type=Path,required=k=="out")
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",geometry_payload_comparison_replayed=False,
        unity_executed=False,original_payload_exported=False,original_identifiers_exported=False,
        binary_or_runtime_reference_closure_verified=False,integration_install_performed=False,
        native_reference_plan_admitted=False,white_mesh_repair_verified=False,android_device=False,production=False,XAPK=False)
    safe={"source_closure_receipt","source_population_drift","unexpected_inline","provider_manifest","mesh_stream_extent","mesh_stream_drift",
        "source_stage_budget","source_stage_or_export_disk_budget","fresh_private_plan","prestage_receipt","source_stage_identity",
        "shader_identity","material_census","same_export_identity_join","export_texture_storage","texture_guid_population",
        "binary_guid_alias","reference_scan_budget","texture_meta_declaration","audit_assets_changed"}
    try:
        with (a.out.parent/("gt-shared-texture-"+a.mode+"-private.log")).open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"prepare":prepare,"verify":verify}[a.mode](a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in safe else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_DISTINCT_RANK_SHARED_TEXTURE_EXPORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (PRE,STATUS) else 2
if __name__=="__main__":raise SystemExit(main())

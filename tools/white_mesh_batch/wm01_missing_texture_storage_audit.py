"""Read-only cause census for previously missing physical Texture2D targets.

One authenticated bounded export; exact W1/B02 and source/export material
edges. No new resource acquisition, image decoding, asset writes, Unity or
Android work. Trace pointer existence is not exporter write confirmation.
Only bounded counts and fixed classifications are published.
"""
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_cohort_material_texture_preflight as pre
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from scripts.gt_zip2_payloads import fingerprint

tx=pre.tx;need=pre.need;load=pre.load
MAX_PAYLOAD=32*1024**2
MAX_PIXELS=16*1024**2
MAX_PROVIDER=direct.MAX_STREAM_TOTAL
READY={"inline_bounded","stream_export_input_verified"}
STATUS="OBSERVED_WM01_MISSING_TEXTURE_STORAGE_AUDIT"

def history():
    pre.history()
    p=load(Path("clients/WHITE_MESH/actual-48185829108.json"));s=p["stage"];q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48185829108,147900484633,"6f1e57cada7ffb3f09512592ed82ffbbf996c117","success",124))
    need(s["status"]=="PREPARED_WM01_TWO_DISTINCT_MATERIALS" and s["source_rehash_gate_passed"] and s["inventory_unchanged"])
    need((s["screen_new_materials"],s["screen_distinct_texture_targets"],s["screen_unique_texture_physical_texture_meta_missing"],s["screen_material_texture_memberships_physical_texture_meta_missing"],s["screen_unique_texture_staged_png_trace_and_source_ready"])==(356,1027,886,955,141))
    need(q["verified_distinct_materials"]==q["strict_original_geometry_materials"]==2 and q["conservative_white_to_chromatic_positions"]==62 and q["game_runtime"] is False)

def stream_name(path):
    if type(path) is not str:return None
    parts=path.replace(chr(92),"/").split("/")
    if not parts or any(x in ("",".","..") for x in parts):return None
    if len(parts)>1 and parts[0]!="archive:":return None
    name=parts[-1]
    if re.fullmatch(r"[A-Za-z0-9_.-]+\.(?:resS|resource)",name) is None:return None
    return name

def provider_state(folder,name,pin):
    p=folder/name
    if p.is_symlink() or any(x.is_symlink() for x in (folder,*folder.parents)):return "invalid"
    if not p.exists():return "absent"
    if not p.is_file():return "invalid"
    try:return "verified" if fingerprint(p)==tuple(pin[1:]) else "invalid"
    except (OSError,ValueError):return "invalid"

def payload_state(tex,records,provider):
    # read() supplies serialized inline bytes; never call get_image_data or
    # Source.stream, both of which could resolve external resource data.
    w,h=getattr(tex,"m_Width",None),getattr(tex,"m_Height",None)
    if type(w) is not int or type(h) is not int or w<=0 or h<=0:return "invalid_dimensions",None,0
    if w*h>MAX_PIXELS:return "pixel_bound",None,0
    raw=getattr(tex,"image_data",None)
    if not isinstance(raw,(bytes,bytearray,memoryview)):return "inline_representation_unproved",None,0
    stream=getattr(tex,"m_StreamData",None)
    path,off,n=(getattr(stream,"path",None),getattr(stream,"offset",None),getattr(stream,"size",None)) if stream is not None else ("",0,0)
    if type(off) is not int or type(n) is not int or off<0 or n<0:return "invalid_descriptor",None,0
    if not path and off==0 and n==0:
        if len(raw)==0:return "empty_inline",None,0
        if len(raw)>MAX_PAYLOAD:return "payload_bound",None,0
        return "inline_bounded",None,len(raw)
    if len(raw) or not n:return "ambiguous_storage",None,0
    name=stream_name(path)
    if name is None:return "invalid_stream_path",None,0
    pin=records.get("Raft_Data/"+name)
    if pin is None:return "provider_unpinned",None,0
    if type(pin) not in (tuple,list) or len(pin)!=3 or type(pin[1]) is not int or pin[1]<=0 or type(pin[2]) is not str or re.fullmatch("[0-9a-f]{64}",pin[2]) is None:return "invalid_provider_pin",None,0
    if off+n>pin[1]:return "extent_outside_pin",None,0
    if n>MAX_PAYLOAD:return "payload_bound",None,0
    state=provider(name,pin)
    need(state in ("verified","absent","invalid"))
    if state=="invalid":return "provider_present_unverified",None,0
    if state=="verified":return "stream_export_input_verified",name,n
    if pin[1]>MAX_PROVIDER:return "provider_bound",None,0
    return "stream_not_in_export_input",name,n

def physical_state(g,ptr,idx,ix,reg):
    # The full namespace index rejects duplicate/orphan/malformed metas.
    # Absence here means no registered GUID, not a proven deleted image.
    if g not in idx:
        need(g not in ix);return "no_registered_guid"
    if idx[g][1]:
        need(g not in ix);return "folder_guid"
    need(g in ix)
    p,meta=ix[g];fid,_,kind=ptr
    if fid!=2800000 or kind not in ("2","3"):return "unsupported_pointer"
    if not reg.is_texture(p,meta,fid):return "unverified_target_type"
    if p.suffix.lower()==".png" and kind=="3":return "png_importer"
    return "other_typed_storage"

def summarize_closures(materials,states,physical,slots,records,*,selection_hook=None):
    # Descriptor-level planning only. No codec/mip/sampler/pixel admission.
    groups=defaultdict(list);local=[];blocked=0
    for mk,refs in materials.items():
        missing={k for k in refs if physical[k] in ("no_registered_guid","ambiguous_missing_target")}
        if not missing:continue
        if any(physical[k] not in ("no_registered_guid","png_importer") or states[k][0] not in READY|{"stream_not_in_export_input"} for k in refs):
            blocked+=1;continue
        providers={states[k][1] for k in missing if states[k][0]=="stream_not_in_export_input"}
        # A previously present PNG may also have an unavailable source stream.
        providers.update(states[k][1] for k in refs if states[k][0]=="stream_not_in_export_input")
        if not providers:local.append(mk)
        elif len(providers)==1:groups[next(iter(providers))].append(mk)
        else:blocked+=1
    def metrics(rows):
        missing=set().union(*(materials[k] for k in rows)) if rows else set()
        missing={k for k in missing if physical[k]=="no_registered_guid"}
        return len(rows),sum(slots[k] for k in rows),len(missing),sum(states[k][2] for k in missing)
    lc,ls,lt,lb=metrics(local)
    result=dict(audit_local_descriptor_materials=lc,audit_local_descriptor_source_slots=ls,audit_local_descriptor_missing_targets=lt,audit_local_descriptor_payload_bytes=lb,audit_single_provider_groups=len(groups),audit_multisource_or_unproved_materials=blocked)
    if groups:
        # Rank by renderer-slot reach, then smaller authenticated provider,
        # then stable private name. Never publish the selected identity.
        best=min(groups,key=lambda p:(-metrics(groups[p])[1],records["Raft_Data/"+p][1],p))
        c,s,t,b=metrics(groups[best])
        result.update(audit_best_provider_pinned_bytes=records["Raft_Data/"+best][1],audit_best_provider_descriptor_materials=c,audit_best_provider_source_slots=s,audit_best_provider_missing_targets=t,audit_best_provider_payload_bytes=b)
        if selection_hook is not None:selection_hook(best,tuple(groups[best]))
    return result

def inspect(project,w,t,key,matches,hits,stats,details,progress,*,contrast_hook=None):
    history();source=details["source"];known=details["known_ordered"];exact=details["exact"]
    sets={tuple(r[2]) for r in known};need(len(sets)==2)
    known_keys={r[0] for r in known}
    slots=Counter(k for _,row in hits.values() for _,k in row)
    same={k for k in exact if matches[k] in sets};need(len(same)==361 and sum(slots[k] for k in same)==32338)
    new=same-known_keys;need(len(new)==356)
    staged={p.name for p in (source.a.original/"Raft_Data").iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    b=load(tx.ROOT/"b02.json");need(w["export_instance"]==b["export_instance"]==t["export_instance"])
    by_ptr,by_guid,_=tx.traces.trace_indexes(w,b)
    progress["phase"]="missing_texture_exact_source_edges"
    mats={};refs={}
    for mk in sorted(new):
        tree=source.obj(mk,"Material").read_typetree(check_read=False)
        env=pre.scope.normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
        keys={source.resolve(mk[0],dict(m_FileID=f,m_PathID=p)) for (f,p),_ in env.values() if p}
        need(None not in keys and 0<len(keys)<=24)
        mats[mk]=tree;refs[mk]=keys
    keys=set().union(*refs.values());need(len(keys)==1027)
    targets=pre.inspect_texture_targets(w,keys)
    rev=defaultdict(set)
    for r in w["objects"]:
        if r["class_id"]==28 and r["exportable"]:
            p=tx.traces.row_pointer(r);rev[(p[1],p[0])].add(tx.traces.row_source(r))
    trace={}
    for k in sorted(keys):
        state,p=pre.texture_trace_state(k,targets,rev,by_ptr,staged)
        need(state=="trace_exact" and p is not None)
        trace[(28,*k)]=p
    snap=tx.transfer.inventory(project);idx=tx.transfer.meta_index(project,*snap)
    guids={p[1] for p in trace.values()}
    ix=tx.resources.file_index(project,{exact[k][1] for k in mats}|guids)
    reg=tx.transfer.reg
    out=Counter();physical={};source_states={};provider_cache={}
    progress["phase"]="missing_texture_physical_namespace"
    for k in sorted(keys):
        p=trace[(28,*k)];g=p[1]
        physical[k]=physical_state(g,p,idx,ix,reg)
        out["audit_physical_"+physical[k]]+=1
        if physical[k]=="no_registered_guid":
            # Same GUID on another trace class is not automatically writable.
            other=[r for r in by_guid[g] if r["class_id"]!=28 or tx.traces.row_source(r)!=k]
            out["audit_missing_trace_guid_shared"]+=bool(other)
    need(out["audit_physical_no_registered_guid"]==886)
    missing={k for k,v in physical.items() if v=="no_registered_guid"}
    need(sum(len(r&missing) for r in refs.values())==955)
    out["audit_distinct_trace_guids"]=len(guids)
    progress.update(phase="missing_texture_material_pointer_reconciliation",audit_missing_guid_count=886)
    for mk,tree in mats.items():
        fid,g,_=exact[mk];need(g in ix)
        body=tx.resources.document(ix[g][0],fid,21)
        exp=pre.scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
        m=tx.join.material_measure(tree,exp,typed,mk[0],g,source.resolve,trace,ix);cc=m["slot_counts"]
        env=pre.scope.normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
        need(m["saved_keywords_exact"] and all(x=="MATCH" for x in m["numeric_container_status"].values()))
        need(cc.get("missing_slots",0)==cc.get("extra_slots",0)==0 and cc.get("uv_exact",0)==len(env) and sum(cc.get(x,0) for x in ("null_exact","nonnull_pointer_uv_physical_exact","nonnull_pointer_uv_target_missing"))==len(env))
        for x in ("null_exact","nonnull_pointer_uv_physical_exact","nonnull_pointer_uv_target_missing","uv_exact"):
            out["audit_slots_"+x]+=cc.get(x,0)
    need((out["audit_slots_nonnull_pointer_uv_target_missing"],out["audit_slots_nonnull_pointer_uv_physical_exact"],out["audit_slots_null_exact"],out["audit_slots_uv_exact"])==(955,141,2108,3204))
    progress["phase"]="missing_texture_source_descriptor_and_provider_census"
    folder=source.a.original/"Raft_Data"
    def provider(name,pin):
        if name not in provider_cache:provider_cache[name]=provider_state(folder,name,pin)
        return provider_cache[name]
    for i,k in enumerate(sorted(keys)):
        if i%64==0:progress["audit_descriptors_completed"]=i
        try:state=payload_state(source.obj(k,"Texture2D").read(),source.records,provider)
        except Exception:state=("source_object_unproved",None,0)
        source_states[k]=state;label=state[0]
        out["audit_all_source_"+label]+=1
        if physical[k]=="no_registered_guid":
            out["audit_missing_source_"+label]+=1
            out["audit_missing_source_bytes_"+label]+=state[2]
    need(sum(v for k,v in out.items() if k.startswith("audit_missing_source_") and not k.startswith("audit_missing_source_bytes_"))==886)
    progress["phase"]="missing_texture_provider_state_recheck"
    for name,state in provider_cache.items():
        need(provider_state(folder,name,source.records["Raft_Data/"+name])==state)
        out["audit_distinct_providers_"+state]+=1
        out["audit_distinct_provider_pinned_bytes_"+state]+=source.records["Raft_Data/"+name][1]
    # Only exact PNG or missing GUID physical states are planning eligible.
    # Exclude shared-GUID trace identities and unsupported pointer kinds.
    eligible=dict(physical)
    for k in keys:
        p=trace[(28,*k)]
        if physical[k]=="no_registered_guid" and (p[0]!=2800000 or p[2]!="3" or any(r["class_id"]!=28 or tx.traces.row_source(r)!=k for r in by_guid[p[1]])):
            eligible[k]="ambiguous_missing_target"
    progress["phase"]="missing_texture_descriptor_closure_partition"
    selected=[]
    out.update(summarize_closures(refs,source_states,eligible,slots,source.records,selection_hook=lambda name,rows:selected.append((name,rows))))
    if contrast_hook is not None:
        progress["phase"]="missing_texture_contrast_hook_entry"
        need(len(selected)==1)
        contrast_hook(source,project,w,b,t,key,mats,refs,slots,trace,physical,source_states,eligible,selected[0],dict(out),progress)
    progress["phase"]="missing_texture_final_inventory_recheck"
    need(tx.transfer.inventory(project)==snap)
    return dict(out,audit_materials=356,audit_texture_targets=1027,audit_all_guid_traces_reconciled=True,audit_namespace_valid=True,audit_provider_states_rechecked=True,audit_trace_precedes_actual_file_write=True,audit_exporter_skip_cause_confirmed=False,audit_source_payload_decoded=False,audit_repair_admitted=False,audit_new_providers_acquired=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,production_modified=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);captured.update(pre.census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["audit_namespace_valid"] and captured["audit_provider_states_rechecked"])
        o.update(captured,status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MISSING_TEXTURE_STORAGE_AUDIT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_inline_and_ambiguous(self):
        t=SimpleNamespace(m_Width=8,m_Height=8,image_data=b"abc",m_StreamData=None)
        self.assertEqual(payload_state(t,{},lambda *_:self.fail()),("inline_bounded",None,3))
        t.m_StreamData=SimpleNamespace(path="a.resS",offset=0,size=2)
        self.assertEqual(payload_state(t,{},lambda *_:self.fail())[0],"ambiguous_storage")
        t.image_data=b"";t.m_StreamData=None
        self.assertEqual(payload_state(t,{},lambda *_:self.fail())[0],"empty_inline")
    def test_stream_manifest_extent_and_availability(self):
        t=SimpleNamespace(m_Width=8,m_Height=8,image_data=b"",m_StreamData=SimpleNamespace(path="archive:/CAB-123/a.resS",offset=2,size=8))
        rec={"Raft_Data/a.resS":("single",10,"a"*64)}
        for state,label in (("verified","stream_export_input_verified"),("absent","stream_not_in_export_input"),("invalid","provider_present_unverified")):
            self.assertEqual(payload_state(t,rec,lambda *_:state)[0],label)
        t.m_StreamData.offset=3
        self.assertEqual(payload_state(t,rec,lambda *_:self.fail())[0],"extent_outside_pin")
        t.m_StreamData.offset=0
        self.assertEqual(payload_state(t,{},lambda *_:self.fail())[0],"provider_unpinned")
        for p in ("/a.resS","../a.resS","a/b.resS","archive:/../a.resS","a.resS/"):
            t.m_StreamData.path=p
            self.assertEqual(payload_state(t,rec,lambda *_:self.fail())[0],"invalid_stream_path")
    def test_provider_presence_not_authentication(self):
        import tempfile,hashlib
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);pin=("single",3,hashlib.sha256(b"abc").hexdigest())
            self.assertEqual(provider_state(root,"a.resS",pin),"absent")
            (root/"a.resS").write_bytes(b"abd");self.assertEqual(provider_state(root,"a.resS",pin),"invalid")
            (root/"a.resS").write_bytes(b"abc");self.assertEqual(provider_state(root,"a.resS",pin),"verified")
    def test_physical_guid_not_file_guess(self):
        g="a"*32;p=(2800000,g,"3");reg=SimpleNamespace(is_texture=lambda *_:True)
        self.assertEqual(physical_state(g,p,{}, {},reg),"no_registered_guid")
        self.assertEqual(physical_state(g,p,{g:("Assets/f",True)}, {},reg),"folder_guid")
        self.assertEqual(physical_state(g,p,{g:("Assets/a.png",False)},{g:(Path("Assets/a.png"),"")},reg),"png_importer")
        with self.assertRaises(ValueError):physical_state(g,p,{}, {g:(Path("Assets/a.png"),"")},reg)
    def test_ambiguous_missing_only_material_is_blocked(self):
        o=summarize_closures({0:{"a"}},{"a":("inline_bounded",None,2)},{"a":"ambiguous_missing_target"},{0:100},{})
        self.assertEqual(o["audit_multisource_or_unproved_materials"],1)
        self.assertEqual(o["audit_local_descriptor_materials"],0)
    def test_provider_ranking_and_complete_closure(self):
        refs={0:{"a"},1:{"b","c"},2:{"b"},3:{"b","d"},4:{"e"}}
        states={"a":("inline_bounded",None,2),"b":("stream_not_in_export_input","p.resS",3),"c":("inline_bounded",None,4),"d":("stream_not_in_export_input","q.resS",5),"e":("source_object_unproved",None,0)}
        phy={k:"no_registered_guid" for k in states}
        out=summarize_closures(refs,states,phy,{0:10,1:50,2:40,3:100,4:1000},{"Raft_Data/p.resS":("single",20),"Raft_Data/q.resS":("single",10)})
        self.assertEqual((out["audit_local_descriptor_materials"],out["audit_best_provider_descriptor_materials"],out["audit_best_provider_source_slots"],out["audit_best_provider_missing_targets"],out["audit_multisource_or_unproved_materials"]),(1,2,90,2,2))

if __name__=="__main__":raise SystemExit(main())

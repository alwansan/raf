"""Exact B46 missing-set descriptor rejection census and one bounded source recovery.
Original admission and 32 MiB payload / 256 MiB provider limits are unchanged.
Only a previously absent, manifest-selected provider within the existing cap may be acquired.
"""
import argparse,contextlib,json,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_zip2_payloads as zip2
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_top_resource_closure import prestage

CATEGORIES=("owner_or_typetree","descriptor_adapter","payload_extent","shape_or_stripped",
    "unsupported_codec","invalid_mip_layout","mip_size_mismatch","inline_extent",
    "provider_not_pinned","stream_extent","provider_over_cap","unsafe_staged_provider",
    "eligible_staged","eligible_missing")
ELIGIBLE={"eligible_staged","eligible_missing"}
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46669567547.json")
SCOPE=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-provider-scope-46669567547.json")
need=old.need

def descriptor(tree,tex,stream,records,root):
    n=tree.get("m_CompleteImageSize")
    if type(n) is not int or not 0<n<=old.MAX_PAYLOAD:return "payload_extent",None
    if tex.m_TextureDimension!=2 or tex.m_ImageCount!=1 or tree.get("m_MipsStripped",0) not in (0,None):
        return "shape_or_stripped",None
    if tex.m_TextureFormat not in old.mip.FORMATS:return "unsupported_codec",None
    try: layout=old.mip.layout(tex.m_Width,tex.m_Height,tex.m_MipCount,tex.m_TextureFormat)
    except Exception:return "invalid_mip_layout",None
    if sum(x[3] for x in layout)!=n:return "mip_size_mismatch",None
    if not stream:
        return ("eligible_staged",(0,n,None)) if len(tex.image_data)==n else ("inline_extent",None)
    rel=prestage.exact_rel(stream)
    rec=records.get(rel)
    if rec is None:return "provider_not_pinned",None
    s=tex.m_StreamData
    if (tex.image_data or type(s.offset) is not int or type(s.size) is not int or
            s.offset<0 or s.size!=n or s.offset+n>rec[1]):
        return "stream_extent",None
    if rec[1]>old.MAX_PROVIDER:return "provider_over_cap",None
    p=root/rel
    try:
        zip2.safe(p)
        if p.exists():
            if not p.is_file() or p.stat().st_size!=rec[1]:return "unsafe_staged_provider",None
            return "eligible_staged",(rec[1],n,stream)
    except Exception:return "unsafe_staged_provider",None
    return "eligible_missing",(rec[1],n,stream)

def inspect(a,src,candidates):
    targets=Counter({k:0 for k in CATEGORIES});slots=Counter({k:0 for k in CATEGORIES})
    choices=[]
    for label,key,count in candidates:
        try:
            obj=src.obj(key,"Texture2D")
            tree=obj.read_typetree(check_read=False)
        except Exception:reason="owner_or_typetree";data=None
        else:
            try:tex,stream=old.closure.source_adapter(tree,obj)
            except Exception:reason="descriptor_adapter";data=None
            else:reason,data=descriptor(tree,tex,stream,src.records,a.original)
        need(reason in CATEGORIES,"descriptor_category")
        targets[reason]+=1;slots[reason]+=count
        if data is not None:
            need(reason in ELIGIBLE,"candidate_admission")
            provider_bytes,n,stream=data
            choices.append((reason,provider_bytes,n,key,label,count,stream))
    need(sum(targets.values())==len(candidates) and sum(slots.values())==sum(x[2] for x in candidates),"descriptor_partition")
    return targets,slots,choices

def choose(choices):
    if not choices:return None
    # Prefer already staged admissible bytes, then the smallest exact provider.
    return min(choices,key=lambda r:(r[0]!="eligible_staged",r[1],r[2],r[3],r[4]))

def run(a,out):
    old.history()
    prior=old.load(HISTORY);scope=old.load(SCOPE)
    need(prior["run"]==46669567547 and prior["conclusion"]=="success","prior_receipt")
    h=prior["actual_report"]
    need(h["exact_source_linked_texture2d_candidates"]==283 and h["unavailable_or_unsupported_candidates"]==283 and h["eligible_bounded_source_payload_candidates"]==0,"prior_receipt")
    need(scope["analysis"]["staged_texture_providers_over_cap"]==2 and scope["analysis"]["exact_rejection_reasons_observed"] is False,"prior_scope")
    records=zip2.manifest(a.manifest.parent)
    need(subprocess.check_output(["git","-C",str(a.manifest.parent),"rev-parse","HEAD"],text=True).strip()==old.ZIP2_SHA,"zip2_head")
    out["phase"]="baseline"
    missing=old.census.census(a.project,set())
    s=old.census.summary(missing,set())
    need((s["missing_distinct_guids"],s["missing_distinct_typed_targets"],s["missing_slots"],s["missing_material_files"])==old.BASELINE,"baseline_population")
    try:old.reg.audit(a.project)
    except old.reg.GuardError as e:need(str(e)=="missing_texture_guid","guard_failure_changed")
    else:raise ValueError("unexpected_guard_success")
    out["baseline"]=s
    out["phase"]="source_join"
    ptr,guid,mats=old.trace_indexes(old.load(a.w1),old.load(a.b02))
    src=old.probe.Source(a)
    need(src.records==records,"manifest_drift")
    joined,candidates=old.classify(missing,ptr,guid,mats,a.project,src)
    need(joined["target_classes"]==h["target_classes"] and joined["slot_classes"]==h["slot_classes"] and
        joined["source_slot_exact_by_class"]==h["source_slot_exact_by_class"] and
        joined["exact_source_linked_texture2d_candidates"]==283 and sum(x[2] for x in candidates)==559,"prior_source_join_drift")
    out["same_export_trace_verified"]=True
    out["phase"]="descriptor_partition"
    target_counts,slot_counts,choices=inspect(a,src,candidates)
    out.update(target_categories=dict(target_counts),slot_categories=dict(slot_counts),
        legacy_eligible_candidates=target_counts["eligible_staged"],new_missing_provider_candidates=target_counts["eligible_missing"],
        exact_source_linked_candidates=len(candidates))
    # New result may be zero. Never select an unsupported format or oversized provider.
    selected=choose(choices)
    out["phase"]="bounded_recovery"
    if selected:
        reason,size,n,key,label,count,stream=selected
        out["candidate_selected"]=True
        if reason=="eligible_missing":
            need(stream is not None and 0<size<=old.MAX_PROVIDER,"provider_budget")
            p=a.original/prestage.exact_rel(stream)
            need(not p.exists(),"missing_provider_changed")
            acquire=prestage.Source(a)
            try:
                acquire.acquire(stream)
                need(acquire.total==size and len(acquire.staged)==1,"one_provider_budget")
                out.update(additional_provider_authenticated=True,additional_provider_bytes=size)
            except Exception:
                out["candidate_recovery_inconclusive"]=True
        if not out["candidate_recovery_inconclusive"]:
            try:
                tree,tex,raw,kind=old.closure.payload(a,src,key,acquire=False)
                need(len(raw)==n and old.closure.source_mip_observation(tree,raw)["status"]=="OBSERVED_BC_CHAIN","candidate_bc")
                out.update(authenticated_candidate_payloads=1,candidate_payload_bytes=n,
                    candidate_consumer_slots=count,candidate_storage=kind,candidate_bc_chain_verified=True)
            except Exception:out["candidate_recovery_inconclusive"]=True
        if stream and (a.original/prestage.exact_rel(stream)).is_file():
            rec=records[prestage.exact_rel(stream)]
            need(zip2.fingerprint(a.original/prestage.exact_rel(stream))==(rec[1],rec[2]),"selected_provider_drift")
    out["phase"]="source_rehash"
    for owner in src.cache:
        rec=records["Raft_Data/"+owner]
        need(zip2.fingerprint(a.original/"Raft_Data"/owner)==(rec[1],rec[2]),"owner_drift")
    need(zip2.manifest(a.manifest.parent)==records,"manifest_drift")
    need(old.census.census(a.project,set())==missing,"export_missing_set_drift")
    out.update(status="OBSERVED_B46_DESCRIPTOR_AND_BOUNDED_RECOVERY",phase="complete",
        source_owners_rehashed=len(src.cache),source_unchanged=True,missing_multiset_unchanged=True)

class Controls(unittest.TestCase):
    def texture(self,**kw):
        values=dict(m_TextureDimension=2,m_ImageCount=1,m_TextureFormat=10,m_Width=4,m_Height=4,m_MipCount=1,
            image_data=b"",m_StreamData=SimpleNamespace(offset=0,size=8))
        values.update(kw)
        return SimpleNamespace(**values)
    def test_inline(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(descriptor({"m_CompleteImageSize":8},self.texture(image_data=b"x"*8),None,{},Path(td))[0],"eligible_staged")
    def test_missing_vs_oversized(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);name="a.resS"
            for size,expected in ((8,"eligible_missing"),(old.MAX_PROVIDER+1,"provider_over_cap")):
                self.assertEqual(descriptor({"m_CompleteImageSize":8},self.texture(),name,{"Raft_Data/"+name:("plain",size,"a"*64)},p)[0],expected)
    def test_existing(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/"Raft_Data").mkdir();(p/"Raft_Data/a.resS").write_bytes(b"x"*8)
            rec={"Raft_Data/a.resS":("plain",8,"a"*64)}
            self.assertEqual(descriptor({"m_CompleteImageSize":8},self.texture(),"a.resS",rec,p)[0],"eligible_staged")
            (p/"Raft_Data/a.resS").write_bytes(b"x")
            self.assertEqual(descriptor({"m_CompleteImageSize":8},self.texture(),"a.resS",rec,p)[0],"unsafe_staged_provider")
    def test_unpinned(self):
        self.assertEqual(descriptor({"m_CompleteImageSize":8},self.texture(),"a.resS",{},Path("."))[0],"provider_not_pinned")
    def test_format(self):
        self.assertEqual(descriptor({"m_CompleteImageSize":8},self.texture(m_TextureFormat=999),None,{},Path("."))[0],"unsupported_codec")
    def test_shape(self):
        self.assertEqual(descriptor({"m_CompleteImageSize":8},self.texture(m_ImageCount=2),None,{},Path("."))[0],"shape_or_stripped")
    def test_layout(self):
        self.assertEqual(descriptor({"m_CompleteImageSize":7},self.texture(),None,{},Path("."))[0],"mip_size_mismatch")
    def test_range(self):
        rec={"Raft_Data/a.resS":("plain",8,"a"*64)}
        self.assertEqual(descriptor({"m_CompleteImageSize":8},self.texture(m_StreamData=SimpleNamespace(offset=1,size=8)),"a.resS",rec,Path("."))[0],"stream_extent")
    def test_selection(self):
        missing=("eligible_missing",8,8,("a",1),"exportable_texture2d",2,"a.resS")
        staged=("eligible_staged",64,8,("b",2),"exportable_texture2d",1,"b.resS")
        self.assertEqual(choose([missing,staged]),staged)
        self.assertIsNone(choose([]))

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE_B46_DESCRIPTOR_RECOVERY",phase="start",candidate_selected=False,
        additional_provider_authenticated=False,additional_provider_bytes=0,authenticated_candidate_payloads=0,
        candidate_recovery_inconclusive=False,candidate_bc_chain_verified=False,full_export_b46_pass=False,
        guard_relaxed=False,asset_install_performed=False,original_identifiers_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.out.parent/"gt-b46-recovery-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception:
        pass
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_DESCRIPTOR_RECOVERY "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"]=="OBSERVED_B46_DESCRIPTOR_AND_BOUNDED_RECOVERY" else 2
if __name__=="__main__":raise SystemExit(main())

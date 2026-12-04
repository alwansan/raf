"""Private A/B/A transfer. All other texture target rules remain unchanged."""
import argparse,contextlib,hashlib,json,os,tempfile,types,unittest
from collections import defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import verify_exported_material_texture_links as reg
from tools.gt_full_b46_native_arrays import stage,consumers,transfer_plan as plan,pointer_rewrite as rewrite
need=plan.need
full=stage.full
complete=stage.complete
old=stage.old
N=stage.N

def digest(raw):
    return [len(raw),hashlib.sha256(raw).hexdigest()]

def disk(root,rel):
    p=root/plan.path(rel)
    need(not p.is_symlink() and not any(q.is_symlink() for q in p.parents),"unsafe_path")
    return p

def exact_read(p,want,limit):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==want[0] and want[0]<=limit,"read_extent")
    raw=p.read_bytes()
    need(digest(raw)==list(want),"read_pin")
    return raw

def transaction(project,before,dirs,after,removals,additions,observe):
    need(full.inventory(project)==(before,dirs),"before_inventory")
    removed=set(before)-set(after)
    added=set(after)-set(before)
    changed={p for p in set(before)&set(after) if before[p]!=after[p]}
    need(set(removals)==removed|changed and set(additions)==added|changed,"mutation_scope")
    need(all(digest(data)==after[k] for k,data in additions.items()),"addition_pin")
    for rel in removals:
        need(list(zip2.fingerprint(disk(project,rel)))==before[rel],"preimage")
    for rel in added:
        p=disk(project,rel)
        need(not p.exists() and p.parent.is_dir(),"destination")
    moved=[];created=[]
    with tempfile.TemporaryDirectory(prefix="gt-private-array-rollback-",dir=project.parent) as temp:
        try:
            for i,rel in enumerate(sorted(removals)):
                p=disk(project,rel);dst=Path(temp)/str(i)
                os.replace(p,dst);moved.append((p,dst))
            for rel,data in sorted(additions.items()):
                p=disk(project,rel)
                with p.open("xb") as stream:
                    created.append(p);stream.write(data)
            need(full.inventory(project)==(after,dirs),"installed_inventory")
            return observe()
        finally:
            for p in reversed(created):p.unlink()
            for p,src in reversed(moved):os.replace(src,p)
            need(full.inventory(project)==(before,dirs),"rollback_inventory")

def scoped_resolver(project,entries):
    # Only the exact nine admitted native asset paths may use the binary reader.
    # All other targets continue through the original generic guard.
    seen=set()
    def resolver(path,metadata,fid):
        rel=path.relative_to(project).as_posix()
        if rel not in entries:return reg.is_texture(path,metadata,fid)
        row,ap,mpin,raw=entries[rel]
        mp=path.with_name(path.name+".meta")
        need(fid==plan.FID and reg.meta_identity(metadata)==(row["guid"],False),"native_target")
        need(list(zip2.fingerprint(path))==ap and list(zip2.fingerprint(mp))==mpin
             and reg.read(mp)==metadata,"native_pin")
        m,n=stage.saved_native(path,mp,row,raw)
        need(m==row["depth"]*row["mips"] and n==row["rawBytes"],"native_payload")
        seen.add(rel)
        return True
    return resolver,seen

def adapted_audits(project,resolver):
    # Local function namespaces: no process-wide monkeypatch or generic guard edit.
    ns=dict(reg.__dict__);ns["is_texture"]=resolver
    audit=types.FunctionType(reg.audit.__code__,ns,"scoped_audit",reg.audit.__defaults__)
    scan=types.FunctionType(complete.scan.__code__,dict(complete.scan.__globals__,reg=types.SimpleNamespace(**ns)),"scoped_scan",complete.scan.__defaults__)
    return audit(project),scan(project)

def graph_after(refs,guids):
    result=defaultdict(list)
    for (fid,g,kind),rows in refs.items():
        if g in guids:
            need(fid==plan.FID and kind in (2,3),"pointer_type")
            kind=2
        result[(fid,g,kind)].extend(rows)
    return {k:sorted(v) for k,v in result.items()}

def history():
    root=Path("clients/GT/sessions/20261129-top-material-engine-context")
    n=old.load(root/"full-b46-native-linear-persistence-actual-47336551524.json")
    b=old.load(root/"full-array-material-binding-actual-47341221665.json")
    c=old.load(root/"full-array-pointer-rewrite-controls-actual-47341221479.json")
    need(n["actual_run"]==47336551524 and n["conclusion"]=="success" and n["independent"]["native_persistent_asset_verified"] is True
         and n["independent"]["saved_arrays"]==N and n["independent"]["saved_mip_extents"]==stage.MIPS
         and n["independent"]["saved_bytes"]==stage.TOTAL and n["private_cleanup_success"] is True,"prior_native")
    need(b["actual_run"]==47341221665 and b["conclusion"]=="success" and b["canonical_pointer_kind"]==2
         and b["type2_exact"]==b["type3_null"]==b["wrong_guid_null"]==b["wrong_file_id_null"]==2
         and b["editor_cleanup"] is True and b["runner_cleanup"] is True,"prior_binding")
    need(c["actual_run"]==47341221479 and c["conclusion"]=="success" and c["controls_passed"]==72,"prior_controls")

def run(a,out):
    history()
    out["phase"]="same_run_admission"
    native=old.load(a.native_report);census=old.load(a.consumer_report)
    need(native["status"]=="OBSERVED_FULL_B46_NATIVE_ARRAYS" and native["native_persistent_asset_verified"] is True
         and native["independent_saved_arrays"]==N and native["independent_saved_bytes"]==stage.TOTAL
         and native["independent_saved_mip_extents"]==stage.MIPS and native["private_inputs_unchanged"] is True,"current_native")
    need(census["status"]=="OBSERVED_FULL_ARRAY_CONSUMER_CENSUS" and census["ascii_categories"]=={"root_meta_identity":N,"material_texenv":plan.SLOTS}
         and census["exact_root_owners_verified"]==census["exact_per_guid_material_counts_verified"]==N
         and census["binary_candidate_mentions"]==0 and census["all_ascii_mentions_classified"] is True,"current_census")
    state=stage.retained(a);private=old.load(a.state)
    need(private["run"]==a.run and stage.pin(a.scope)==private["scope_pin"]
         and all(stage.pin(a.private/n)==p for n,p in private["pins"].items()),"private_pins")
    need((a.private/"editor-output-private").read_text().strip()==a.run,"editor_guard")
    cfg=old.load(a.private/"input.json");rows=cfg["arrays"]
    need(cfg["runId"]==a.run and len(rows)==N and [r["index"] for r in rows]==list(range(N)),"config")
    by_guid={r["guid"]:r for r in rows}
    w=old.load(a.w1);old.trace_indexes(w,old.load(a.b02))
    _,refs,bad,_,counts=complete.scan(a.project)
    need(not bad and len(by_guid)==N and set(by_guid)=={p[1] for p in stage.selected_scope(a,w,refs)},"scope")
    owners,slot_counts=consumers.expected_consumers(a.project,by_guid)
    before,dirs=state["assets"],state["dirs"]
    out["phase"]="exact_path_and_material_plan"
    paths=plan.plan_paths(owners,before,dirs)
    slots,kinds=plan.selected_slots(refs,list(by_guid))
    materials={p:exact_read(disk(a.project,p),before[p],reg.TEXT_LIMIT) for p in {r[0] for r in slots}}
    changed,edits=rewrite.rewrite_materials(materials,slots,list(by_guid))
    out.update(original_type2_slots=kinds.get(2,0),original_type3_slots=kinds.get(3,0),planned_kind_edits=edits,
        selected_material_files=len(materials),changed_material_files=sum(changed[p]!=materials[p] for p in materials))
    need(edits==kinds.get(3,0),"edit_count")
    out["phase"]="independent_saved_binary_admission"
    pins={};entries={};additions={};removals=set()
    saved=a.private/"saved"
    need(saved.is_dir() and not saved.is_symlink() and {p.name for p in saved.iterdir()}==
         {f"a{i}.asset{suffix}" for i in range(N) for suffix in ("",".meta")},"saved_population")
    for row in paths:
        g=row["guid"];r=by_guid[g];i=r["index"]
        src=saved/f"a{i}.asset";mp=src.with_name(src.name+".meta")
        raw=(a.private/f"a{i}.bc3").read_bytes()
        need(len(raw)==r["rawBytes"],"raw_extent")
        m,n=stage.saved_native(src,mp,r,raw)
        need(m==r["depth"]*r["mips"] and n==len(raw),"saved_exact")
        ap=list(zip2.fingerprint(src));bp=list(zip2.fingerprint(mp))
        additions[row["new_asset"]]=exact_read(src,ap,128*1024*1024)
        additions[row["new_meta"]]=exact_read(mp,bp,1024*1024)
        pins[g]={"asset":ap,"meta":bp}
        entries[row["new_asset"]]=(r,ap,bp,raw)
        removals.update((row["old_asset"],row["old_meta"]))
    after=plan.expected_inventory(before,dirs,paths,pins)
    for p,data in changed.items():
        if data!=materials[p]:
            removals.add(p);additions[p]=data;after[p]=digest(data)
    need(len(before)==len(after)==41158 and len(set(before)-set(after))==len(set(after)-set(before))==18,"delta")
    out["phase"]="private_install_and_observe"
    def observe():
        resolver,seen=scoped_resolver(a.project,entries)
        audit,(meta,newrefs,newbad,_,newcounts)=adapted_audits(a.project,resolver)
        need(not newbad and newcounts==counts and audit==state["result"],"scoped_B46")
        need({k:sorted(v) for k,v in newrefs.items()}==graph_after(refs,set(by_guid)),"material_graph")
        need(seen==set(entries),"native_target_population")
        newowners={r["guid"]:r["new_meta"] for r in paths}
        need(all(not meta[g][2] and meta[g][0].relative_to(a.project).as_posix()==newowners[g][:-5] for g in by_guid),"owner_graph")
        observed=consumers.scan(a.project,after,list(by_guid),newowners,slot_counts)
        need(observed["ascii_categories"]=={"root_meta_identity":N,"material_texenv":plan.SLOTS}
             and observed["all_ascii_mentions_classified"] is True and observed["binary_candidate_mentions"]==0,"post_census")
        need(full.inventory(a.project)==(after,dirs),"installed_drift")
        out.update(scoped_binary_B46_pass=True,unmodified_generic_B46_binary_pass_claimed=False,
            independently_verified_installed_arrays=len(seen),exact_native_material_slots=plan.SLOTS,
            installed_material_graph_exact=True,installed_files=len(after),post_consumer_census=observed)
        return True
    need(transaction(a.project,before,dirs,after,removals,additions,observe),"observation")
    out["phase"]="rollback_and_source_recheck"
    need(stage.retained(a)==state,"rollback_source")
    need(all(stage.pin(a.private/n)==p for n,p in private["pins"].items()),"private_input_drift")
    out.update(status="PASS_FULL_PRIVATE_ORIGINAL_ARRAY_TRANSFER_ABA",phase="complete",original_export_rollback_exact=True,
        source_unchanged=True,private_inputs_unchanged=True,private_transfer_observed=True,
        removed_original_png_meta_files=18,added_native_asset_meta_files=18,retained_install=False)

class Controls(unittest.TestCase):
    def test_digest(self):
        self.assertEqual(digest(b"a"),[1,hashlib.sha256(b"a").hexdigest()])
    def test_graph_merges_pointer_kinds(self):
        g="a"*32;other="b"*32
        refs={(plan.FID,g,2):[("Assets/a.mat",0,0)],(plan.FID,g,3):[("Assets/a.mat",0,1)],(2800000,other,3):[("Assets/a.mat",0,2)]}
        self.assertEqual(graph_after(refs,{g}),{(plan.FID,g,2):[("Assets/a.mat",0,0),("Assets/a.mat",0,1)],(2800000,other,3):[("Assets/a.mat",0,2)]})
    def test_graph_wrong_selected_id(self):
        with self.assertRaisesRegex(ValueError,"pointer_type"):graph_after({(2800000,"a"*32,3):[]},{"a"*32})
    def fixture(self,root):
        p=root/"Export";(p/"Assets").mkdir(parents=True)
        for k,v in {"a.png":b"old","a.mat":b"3","keep":b"keep"}.items():(p/"Assets"/k).write_bytes(v)
        before,dirs=full.inventory(p)
        after=dict(before);after.pop("Assets/a.png")
        after.update({"Assets/a.asset":digest(b"new"),"Assets/a.mat":digest(b"2")})
        return p,before,dirs,after
    def call(self,p,b,d,a,observe):
        return transaction(p,b,d,a,{"Assets/a.png","Assets/a.mat"},{"Assets/a.asset":b"new","Assets/a.mat":b"2"},observe)
    def test_transaction_rolls_back(self):
        with tempfile.TemporaryDirectory() as t:
            p,b,d,a=self.fixture(Path(t))
            def check():
                self.assertEqual(full.inventory(p),(a,d));return 42
            self.assertEqual(self.call(p,b,d,a,check),42)
            self.assertEqual(full.inventory(p),(b,d))
    def test_transaction_rolls_back_on_observer_failure(self):
        with tempfile.TemporaryDirectory() as t:
            p,b,d,a=self.fixture(Path(t))
            def fail():raise ValueError("synthetic")
            with self.assertRaisesRegex(ValueError,"synthetic"):self.call(p,b,d,a,fail)
            self.assertEqual(full.inventory(p),(b,d))
    def test_unexpected_mutation_scope(self):
        with tempfile.TemporaryDirectory() as t:
            p,b,d,a=self.fixture(Path(t))
            with self.assertRaisesRegex(ValueError,"mutation_scope"):
                transaction(p,b,d,a,{"Assets/a.png","Assets/a.mat","Assets/keep"},{"Assets/a.asset":b"new","Assets/a.mat":b"2"},lambda:True)
    def test_wrong_addition_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            p,b,d,a=self.fixture(Path(t))
            with self.assertRaisesRegex(ValueError,"addition_pin"):
                transaction(p,b,d,a,{"Assets/a.png","Assets/a.mat"},{"Assets/a.asset":b"bad","Assets/a.mat":b"2"},lambda:True)
    def test_resolver_wrong_id(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);f=p/"Assets/a.asset";f.parent.mkdir();f.write_bytes(b"authored")
            r,seen=scoped_resolver(p,{"Assets/a.asset":({"guid":"a"*32},[],[],b"")})
            with self.assertRaisesRegex(ValueError,"native_target"):r(f,"guid: "+"a"*32+"\n",2800000)
            self.assertFalse(seen)

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","project","w1","b02","handoff","scope","private","editor","script","state","native-report","consumer-report","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);p.add_argument("--source-run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_FULL_PRIVATE_ORIGINAL_ARRAY_TRANSFER",phase="start",production=False,device=False,XAPK=False,
        original_identifiers_exported=False,original_payload_exported=False,material_runtime_binding_verified=False,
        gpu_pixel_parity_verified=False,binary_semantic_references_verified=False,runtime_string_paths_verified=False)
    try:
        with (a.out.parent/"gt-full-array-transfer-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception as e:
        out["rejection"]=str(e) if type(e) is ValueError and str(e) in SAFE else "private_failure"
    stage.write(a.out,(json.dumps(out,sort_keys=True,indent=2)+"\n").encode())
    print("GT_FULL_ARRAY_PRIVATE_TRANSFER "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"]=="PASS_FULL_PRIVATE_ORIGINAL_ARRAY_TRANSFER_ABA" else 2

SAFE=set("unsafe_path read_extent read_pin before_inventory mutation_scope addition_pin preimage destination installed_inventory rollback_inventory native_target native_pin native_payload pointer_type prior_native prior_binding prior_controls current_native current_census private_pins editor_guard config scope edit_count saved_population raw_extent saved_exact delta scoped_B46 material_graph native_target_population owner_graph post_census installed_drift observation rollback_source private_input_drift".split())
if __name__=="__main__":raise SystemExit(main())

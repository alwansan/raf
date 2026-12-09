"""PostFX official-source transaction on exact original Shader48 export tuples.
No persistent original asset mutation, no Unity compile, no binary equivalence.
"""
import argparse,contextlib,hashlib,io,json,shutil,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts.gt_original_postfx_vendor_pass_states import compare_states,topology
from scripts.gt_original_postfx_vendor_topology import need,SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,sources,download
from scripts.gt_zip2_payloads import manifest,fingerprint,safe
from scripts.gt_install_original_compute_resources import snapshot
from scripts.gt_full_nonfft_scene_script_lineage import lineage_index
from scripts.gt_compute_same_export_identity import metas
from scripts.verify_export_lineage import identity,pointer
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.restore_tmp_shaders import DECL,restore,rewrite_includes
from scripts.restore_postfx_shaders import INCLUDES
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.t3_audit_exported_material_programs import _material_refs

CATS=("source_trace_absent","source_trace_ambiguous","nonexportable_or_invalid_tuple",
      "ambiguous_tuple","missing_or_ambiguous_meta","wrong_asset_or_shader_identity","exact_target")

def source_index(trace,keys):
    ix=lineage_index(trace);by=defaultdict(list)
    for r in trace["objects"]:
        if r.get("class_id")!=48:continue
        try:k=identity(r["source"])
        except (ValueError,KeyError):continue
        if k in keys:by[k].append(r)
    preliminary={};targets={}
    for k in keys:
        hits=by[k]
        if len(hits)!=1:preliminary[k]=0 if not hits else 1;continue
        r=hits[0]
        try:f,g,t=pointer(r["export"])
        except (ValueError,KeyError):preliminary[k]=2;continue
        if r.get("exportable") is not True or (f,t)!=(4800000,"3") or int(g,16)==0:
            preliminary[k]=2;continue
        if len(ix.get((g,f,3),[]))!=1:preliminary[k]=3;continue
        targets[k]=g
    need(len(preliminary)+len(targets)==len(keys),"trace_partition")
    return preliminary,targets

def select(project,trace,keys):
    preliminary,targets=source_index(trace,keys);counts=Counter(preliminary.values());paths={};gids={}
    md=metas(project/"Assets",set(targets.values()))
    for k,g in targets.items():
        candidates=md.get(g,[])
        if len(candidates)!=1:counts[4]+=1;continue
        m=candidates[0];p=m.with_suffix("");safe(p);safe(m)
        if p.suffix!=".shader" or not p.is_file() or not 0<p.stat().st_size<=8*1024*1024:
            counts[5]+=1;continue
        text=p.read_text(encoding="utf-8-sig")
        if exported_shader_identity(text)!=keys[k] or "ShaderImporter:" not in m.read_text(encoding="utf-8-sig"):
            counts[5]+=1;continue
        need(keys[k] not in paths and g not in gids,"target_collision")
        paths[keys[k]]=p;gids[g]=p;counts[6]+=1
    need(sum(counts.values())==len(keys),"target_partition")
    return [counts[i] for i in range(len(CATS))],paths,gids

def sha(b):return len(b),hashlib.sha256(b).hexdigest()
def restore_candidates(project):
    result=defaultdict(list);helper=defaultdict(list)
    for p in (project/"Assets").rglob("*.shader"):
        safe(p);need(0<p.stat().st_size<=8*1024*1024,"shader_bound")
        t=p.read_text(encoding="utf-8-sig");n=exported_shader_identity(t);m=DECL.search(t)
        if n is not None and n.startswith("Hidden/Post FX/"):result[n].append(p)
        if m is not None and m[1].startswith("Hidden/Post FX/"):helper[m[1]].append(p)
    return dict(result),dict(helper)

def transaction(project,backup,paths,vendor,includes,license,observer=None,retain_installed=False):
    need(type(retain_installed) is bool and (not retain_installed or callable(observer)),"retained_commit_guard")
    need(project.is_absolute() and backup.is_absolute() and not backup.exists() and not backup.is_relative_to(project),"transaction_scope")
    need(set(paths)==set(vendor) and all(p.is_relative_to(project/"Assets") for p in paths.values()),"transaction_population")
    selected={k:[p] for k,p in paths.items()};actual,helper=restore_candidates(project)
    need(actual==helper==selected,"restore_selection")
    root=project/INCLUDES
    need(not root.exists() and not Path(str(root)+".meta").exists(),"include_conflict")
    before=snapshot(project);files,dirs=before;expected=dict(files)
    originals={p:p.read_bytes() for p in paths.values()};meta={p:Path(str(p)+".meta").read_bytes() for p in paths.values()}
    changed={p:rewrite_includes(vendor[k],includes,INCLUDES).encode("utf-8") for k,p in paths.items()}
    additions={root/k:rewrite_includes(v,includes,INCLUDES).encode("utf-8") for k,v in includes.items()}
    additions[root/"LICENSE.md"]=license
    newdirs=set()
    for p,v in changed.items():
        need(fingerprint(p)==files[p.relative_to(project).as_posix()],"target_pin")
        expected[p.relative_to(project).as_posix()]=sha(v)
    for p,v in additions.items():
        rel=p.relative_to(project).as_posix();need(rel not in files and not p.exists(),"addition_conflict")
        expected[rel]=sha(v)
        for parent in p.parents:
            if parent==project:break
            r=parent.relative_to(project).as_posix()
            if r not in dirs:newdirs.add(r)
    success=False;backup_count=0
    try:
        # Exact same proven production helper. No fallback can be generated
        # because the selected original-name population is complete.
        n=restore(project,backup,vendor,includes,license,shader_prefix="Hidden/Post FX/",
                  include_root=INCLUDES,label="POSTFX_V1",vendor_version="v1@933df236")
        need(n==len(paths),"restore_population")
        for p,b in originals.items():
            r=p.relative_to(project/"Assets");saved=backup/r
            need(saved.read_bytes()==b and Path(str(saved)+".meta").read_bytes()==meta[p],"backup_exact")
            need(Path(str(p)+".meta").read_bytes()==meta[p],"meta_exact")
            backup_count+=1
        need(snapshot(project)==(expected,dirs|newdirs),"transaction_snapshot")
        for p,v in changed.items():
            t=p.read_text(encoding="utf-8")
            need(p.read_bytes()==v and "//DummyShaderTextExporter" not in t and pass_coverage(t)["all_subshaders_programmed"],"candidate_program")
        # Observer may copy verified installed bytes to an external private staging area.
        # The original finally still enforces byte-exact rollback of the whole export.
        if observer is not None:
            observer(project,paths,changed,meta,additions)
            need(snapshot(project)==(expected,dirs|newdirs),"observer_mutated_export")
        success=True
    finally:
        if not (success and retain_installed):
            # Restore only bytes known to be ours or the exact original. Never
            # erase an unrecognized conflict; preserve external backup on failure.
            for p,b in originals.items():
                safe(p);current=p.read_bytes()
                need(current in (b,changed[p]),"rollback_conflict")
                if current!=b:p.write_bytes(b)
                need(p.read_bytes()==b and Path(str(p)+".meta").read_bytes()==meta[p],"rollback_meta")
            for p,v in additions.items():
                safe(p)
                if p.exists():
                    need(p.is_file() and p.read_bytes()==v,"rollback_addition_conflict");p.unlink()
            for r in sorted(newdirs,key=lambda x:(x.count("/"),x),reverse=True):
                p=project/r;safe(p)
                if p.exists():p.rmdir()
            need(snapshot(project)==before,"rollback_snapshot")
    need(success,"transaction_incomplete")
    return dict(transaction_executed=True,original_shader_replacements=len(paths),exact_backup_pairs=backup_count,
                original_meta_pairs_unchanged=len(meta),vendor_includes_added=len(includes),vendor_notices_added=1,
                no_generated_fallbacks=True,full_project_snapshot_exact_except_planned=True,
                full_project_byte_exact_rollback=not retain_installed,original_shader_program_bytes_verified=False)

def run(a,observer=None,retain_installed=False):
    need(type(retain_installed) is bool,"retained_commit_guard")
    import UnityPy
    records=manifest(a.zip2);pins={};original=defaultdict(list);keys={};n=0
    vendors,includes,license=sources(json.loads(a.vendor_manifest.read_text(encoding="utf-8")),download)
    for name,pin in SHADER_OWNERS.items():
        key="Raft_Data/"+name;p=a.source/name;safe(p)
        need(key in records and records[key][1:]==pin and fingerprint(p)==pin,"source_pin")
        pins[p]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for obj in env.file.objects.values():
                if obj.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"source_count")
                t=obj.read_typetree(check_read=True);label=t["m_ParsedForm"]["m_Name"]
                need(type(label) is str and 0<len(label)<=1024 and not any(x in label for x in "\0\r\n"),"source_name")
                original[label].append(t)
                if label in vendors:
                    k=(name,obj.path_id);need(k not in keys and type(obj.path_id) is int and obj.path_id!=0,"source_identity");keys[k]=label
            del env
        need(fingerprint(p)==pin,"source_rehash")
    need(n==165 and len(keys)==14 and len(vendors)==len(includes)==14 and len(set(keys.values()))==14,"source_count")
    prior=json.loads(a.prior.read_text(encoding="utf-8"))
    need(prior["run"]==48219032551 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] is True and prior["private_cleanup_pass"] is True,"prior")
    top=topology(vendors,original);prev=prior["observed"]["prior_topology"]
    need(all(prev[k]==v for k,v in top.items()),"prior_topology")
    st=compare_states(vendors,original);need(st==prior["observed"]["pass_states"],"prior_states")
    safe(a.trace);trace_pin=fingerprint(a.trace);need(0<trace_pin[0]<=256*1024*1024,"trace_bound")
    trace=json.loads(a.trace.read_text(encoding="utf-8"))
    counts,paths,gids=select(a.project,trace,keys)
    refs=Counter(_material_refs(list((a.project/"Assets").rglob("*"))))
    ref_count=sum(refs[(4800000,g,"3")] for g in gids)
    # No material data or unrelated file is edited. Entire-project hash
    # comparison before/during/after includes every Material and scene.
    q=dict(status="OBSERVED_ORIGINAL_POSTFX_SAME_EXPORT_TRANSACTION",
           target_columns=list(CATS),target_counts=counts,original_shader_objects=n,
           original_owners_rehashed=len(pins),prior_states_replayed=True,
           exact_source_export_shader_targets=counts[6],exact_target_material_references=ref_count,
           actual_export=True,transaction_executed=False,original_shader_replacements=0,
           exact_backup_pairs=0,original_meta_pairs_unchanged=0,vendor_includes_added=0,vendor_notices_added=0,
           no_generated_fallbacks=False,full_project_snapshot_exact_except_planned=False,full_project_byte_exact_rollback=False,
           original_shader_program_bytes_verified=False,unity=False,production=False,device=False,XAPK=False)
    actual,helper=restore_candidates(a.project)
    q["vendor_restore_selection_exact"]=actual==helper=={k:[p] for k,p in paths.items()} and set(paths)==set(vendors)
    def source_rehash():
        need(all(fingerprint(p)==pin for p,pin in pins.items()) and fingerprint(a.trace)==trace_pin,"source_rehash")
    if retain_installed:
        # A retained install is possible only after all original Shader48
        # targets are admitted. Rehash the immutable sources INSIDE the
        # rollback-capable transaction, before allowing it to commit.
        need(counts==[0,0,0,0,0,0,14] and q["vendor_restore_selection_exact"],"retained_target_admission")
        def confirm(*args):
            if observer is not None:observer(*args)
            source_rehash()
        q.update(transaction(a.project,a.backup,paths,vendors,includes,license,observer=confirm,retain_installed=True))
        q.update(status="INSTALLED_ORIGINAL_POSTFX_EXACT_EXPORT_VENDOR_PROGRAMS",installation_retained=True)
    else:
        if counts[6]==14 and q["vendor_restore_selection_exact"]:
            q.update(transaction(a.project,a.backup,paths,vendors,includes,license,observer=observer))
        source_rehash()
    q["source_and_trace_rehashed"]=True;return q

class Controls(unittest.TestCase):
    def setUp(self):
        self.key=("owner.assets",7);self.keys={self.key:"Hidden/Post FX/Fixture"};self.g="a"*32
        self.row=dict(class_id=48,exportable=True,source={"owner":"owner.assets","path_id":7},export={"file_id":4800000,"guid":self.g,"type":3})
    def trace(self,rows):return dict(schema_version=1,export_instance="b"*32,objects=rows)
    def test_exact(self):self.assertEqual(source_index(self.trace([self.row]),self.keys),({}, {self.key:self.g}))
    def test_absent(self):self.assertEqual(source_index(self.trace([dict(self.row,class_id=21)]),self.keys)[0],{self.key:0})
    def test_ambiguous(self):self.assertEqual(source_index(self.trace([self.row,self.row]),self.keys)[0],{self.key:1})
    def test_nonexportable(self):self.assertEqual(source_index(self.trace([dict(self.row,exportable=False)]),self.keys)[0],{self.key:2})
    def test_wrong_tuple(self):self.assertEqual(source_index(self.trace([dict(self.row,export=dict(self.row["export"],type=2))]),self.keys)[0],{self.key:2})
    def test_foreign_tuple_collision(self):self.assertEqual(source_index(self.trace([self.row,dict(self.row,source={"owner":"other.assets","path_id":8})]),self.keys)[0],{self.key:3})
    def fixture(self,root):
        project=root/"project";assets=project/"Assets";assets.mkdir(parents=True);p=assets/"fixture.shader"
        p.write_text('Shader "Hidden/Post FX/Fixture" { SubShader { Pass {} } }\n')
        Path(str(p)+".meta").write_text("fileFormatVersion: 2\nguid: "+self.g+"\nShaderImporter:\n")
        (assets/"unchanged.mat").write_bytes(b"opaque fixture")
        v='Shader "Hidden/Post FX/Fixture" { SubShader { Pass { CGPROGRAM\n#pragma vertex vert\nENDCG } } }'
        return project,p,{self.keys[self.key]:v}
    def test_transaction(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p,shader,v=self.fixture(root);old=snapshot(p)
            q=transaction(p,root/"backup",{self.keys[self.key]:shader},v,{"Test.cginc":"// test"},b"fixture")
            self.assertTrue(q["full_project_byte_exact_rollback"]);self.assertEqual(snapshot(p),old)
    def test_unknown_shader_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p,s,v=self.fixture(root);(p/"Assets"/"other.shader").write_text('Shader "Hidden/Post FX/Unknown" { SubShader {} }')
            old=snapshot(p)
            with self.assertRaisesRegex(ValueError,"restore_selection"):transaction(p,root/"backup",{self.keys[self.key]:s},v,{},b"fixture")
            self.assertEqual(snapshot(p),old)
    def test_include_conflict_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p,s,v=self.fixture(root);(p/INCLUDES).mkdir(parents=True)
            old=snapshot(p)
            with self.assertRaisesRegex(ValueError,"include_conflict"):transaction(p,root/"backup",{self.keys[self.key]:s},v,{},b"fixture")
            self.assertEqual(snapshot(p),old)
    def test_exact_meta_join(self):
        with tempfile.TemporaryDirectory() as t:
            p,s,v=self.fixture(Path(t))
            counts,paths,gids=select(p,self.trace([self.row]),self.keys)
            self.assertEqual(counts,[0,0,0,0,0,0,1]);self.assertEqual(paths,{self.keys[self.key]:s})
    def test_wrong_shader_name(self):
        with tempfile.TemporaryDirectory() as t:
            p,s,v=self.fixture(Path(t));s.write_text('Shader "Other" {}')
            self.assertEqual(select(p,self.trace([self.row]),self.keys)[0],[0,0,0,0,0,1,0])
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","project","trace","prior","vendor-manifest","backup","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_POSTFX_SAME_EXPORT_TRANSACTION_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        for x in (a.source,a.zip2,a.project,a.trace,a.prior,a.vendor_manifest,a.backup,a.output):safe(x)
        need(not a.output.exists() and not a.output.is_relative_to(a.project) and not a.output.is_relative_to(a.source),"output_scope")
        q=run(a)
        with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
        print("GT_POSTFX_SAME_EXPORT_TRANSACTION "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        allowed={"source_pin","source_count","source_name","source_identity","source_rehash","prior","prior_topology","prior_states","trace_bound","trace_partition","target_collision","target_partition","transaction_scope","transaction_population","restore_selection","include_conflict","shader_bound","target_pin","addition_conflict","restore_population","backup_exact","meta_exact","transaction_snapshot","candidate_program","rollback_conflict","rollback_meta","rollback_addition_conflict","rollback_snapshot","transaction_incomplete","output_scope","observer_mutated_export"}
        k=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allowed else type(e).__name__
        print("GT_POSTFX_SAME_EXPORT_TRANSACTION_INCONCLUSIVE="+k);return 2
if __name__=="__main__":raise SystemExit(main())

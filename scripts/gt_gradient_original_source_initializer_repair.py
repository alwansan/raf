"""Reproduce the known original IL repair at authenticated current compiler sites only."""
import argparse,contextlib,io,json,os,re,shutil,subprocess,unittest
from pathlib import Path
from scripts import gt_gradient_original_source_projection as old
from scripts import gt_gradient_original_editor_import as original
from scripts.gt_zip2_payloads import safe,fingerprint
need=old.need
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-source-projection-actual-48011673223.json")
FORWARD=Path("clients/GT/sessions/20261203-nonfft-compute-translation/original-script-base-forward-actual-47563844589.json")
PARITY=Path("clients/GT/sessions/20261203-nonfft-compute-translation/original-script-full-initializer-forwarding-actual-47589069017.json")
NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SITE=re.compile(r"""(Assets/[^\r\n(]{1,1024}\.cs)\((\d+),(\d+)\):\s*error\s+CS0246:\s*The type or namespace name ['\u2018]([A-Za-z_][A-Za-z0-9_]{0,255})['\u2019] could not be found\b""")
read=old.read
def site_group(log):
    lines=[l for l in log.splitlines() if re.search(r"\berror\s+CS0246\b",l)]
    need(2<=len(lines)<=8,"compiler_line_population")
    sites=set()
    for l in lines:
        m=SITE.search(l);need(m is not None,"unparsed_compiler_site")
        path,line,col,token=m.groups();need(".." not in Path(path).parts and path.startswith(old.ROOT+"/"),"compiler_path")
        sites.add((path,int(line),int(col),token))
    need(len(sites)==2 and len({(r[0],r[3]) for r in sites})==1,"two_current_sites")
    path,_,_,token=min(sites)
    return path,token,sorted((line,col) for _,line,col,_ in sites)
def token_matches(line,col,token):
    try:
        raw=line.encode("utf-16-le");off=(col-1)*2
        if not 0<=off<len(raw):return False
        left=raw[:off].decode("utf-16-le");right=raw[off:].decode("utf-16-le")
        return not(left and (left[-1].isalnum() or left[-1]=="_")) and re.match(r"@?"+re.escape(token)+r"(?![\w])",right) is not None
    except UnicodeError:return False
def family(dll,path):
    import dnfile
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        pe=dnfile.dnPE(str(dll))
        try:
            t=pe.net.mdtables
            need(t.Assembly is not None and len(t.Assembly.rows)==1 and str(t.Assembly.rows[0].Name)=="Assembly-CSharp","owner_assembly")
            types=t.TypeDef.rows;need(0<len(types)<=50000,"owner_count")
            ids={id(r):i+1 for i,r in enumerate(types)}
            parents={}
            for r in t.NestedClass.rows if t.NestedClass else []:
                child,parent=id(r.NestedClass.row),id(r.EnclosingClass.row)
                need(child in ids and parent in ids and child!=parent and child not in parents,"nested_metadata")
                parents[child]=parent
            roots=[]
            for r in types:
                n,ns=str(r.TypeName),str(r.TypeNamespace or "")
                if id(r) in parents or not NAME.fullmatch(n) or (ns and not all(NAME.fullmatch(x) for x in ns.split("."))):continue
                rel="/".join([old.ROOT]+(ns.split(".") if ns else [])+[n+".cs"])
                if rel==path:roots.append(id(r))
            need(len(roots)==1,"exact_original_owner")
            result=[]
            for i in ids:
                j=i;seen=set()
                while j in parents:
                    need(j not in seen and len(seen)<128,"nested_cycle");seen.add(j);j=parents[j]
                if j==roots[0]:result.append(ids[i])
            need(0<len(result)<=512,"owner_family");return sorted(result)
        finally:pe.close()
def ordered(rows):return sorted(rows,key=lambda x:json.dumps(x,sort_keys=True))
def validate_forward(raw,expected):
    need(set(raw)=={"cast","generic_rows","forward_rows","semantic_binding_verified","exact_instruction_mapping_verified","stack_provenance_verified"},"forward_schema")
    need(all(raw[k] is False for k in ("semantic_binding_verified","exact_instruction_mapping_verified","stack_provenance_verified")),"forward_scope")
    cr=raw["cast"]["rows"];gr=raw["generic_rows"];fr=raw["forward_rows"]
    need(len(cr)==len(gr)==len(fr)==2 and ordered([dict(cast=c,generic=g,forward=f) for c,g,f in zip(cr,gr,fr)])==ordered(expected["rows"]) and expected["admitted_forwarding_sites"]==2,"exact_historical_forward")
def call(tool,args,req):
    p=subprocess.run(["dotnet",str(tool),*map(str,args)],input=json.dumps(req),text=True,capture_output=True,timeout=90)
    need(p.returncode==0 and 0<len(p.stdout)<=32768,"private_il_tool")
    return json.loads(p.stdout)
def prepare(a):
    prior=read(PRIOR);need(prior["run"]==48011673223 and prior["conclusion"]=="success" and prior["cleanup_pass"] and read(a.baseline)==prior["observed"],"baseline_exact")
    f=read(FORWARD);p=read(PARITY);need(f["run"]==47563844589 and f["conclusion"]=="success" and p["run"]==47589069017 and p["conclusion"]=="success" and p["observed"]["exact_prefix_and_base_call_sites"]==2,"historical_il")
    s=read(a.private/"stage-state.json");q=read(a.private/"query.json");project=Path(s["export_root"])
    need(s["run"]==q["runId"]==a.run and len(s["managed_pins"])==21,"run")
    log="\n".join((a.private/n).read_text(errors="replace") for n in ("editor.log","editor-stdout.log") if (a.private/n).is_file() and (a.private/n).stat().st_size<=64*1024*1024)
    path,token,positions=site_group(log);need(path!=s["source_target"] and path in s["source_cohort"] and path+".meta" in s["source_cohort"],"repair_not_query_source")
    src=project/path;pin=tuple(s["source_cohort"][path]);meta=tuple(s["source_cohort"][path+".meta"])
    need(fingerprint(src)==fingerprint(a.stage/path)==pin and fingerprint(project/(path+".meta"))==fingerprint(a.stage/(path+".meta"))==meta,"current_source_meta")
    lines=src.read_text(encoding="utf-8-sig").splitlines()
    need(all(0<i<=len(lines) and token_matches(lines[i-1],j,token) for i,j in positions),"current_utf16_token")
    dll=a.managed/"Assembly-CSharp.dll";dp=tuple(s["managed_pins"]["Assembly-CSharp"]);need(fingerprint(dll)==dp,"original_dll")
    req=dict(token=token,source_sha256=pin[1],assembly_sha256=dp[1],assembly="Assembly-CSharp",type_rids=family(dll,path),positions=positions)
    need(not a.backup.exists(),"backup_fresh");a.backup.mkdir(mode=0o700)
    candidate=a.backup/"candidate.cs";replay=a.backup/"replay.cs"
    validate_forward(call(a.tool,[src,dll,candidate],req),f["actual"]["observed"])
    validate_forward(call(a.tool,[src,dll,replay],req),f["actual"]["observed"])
    cp=fingerprint(candidate);need(cp!=pin and cp==fingerprint(replay) and fingerprint(src)==pin and fingerprint(dll)==dp,"deterministic_candidate")
    replay.unlink()
    for n,v in s["inputs"].items():need(fingerprint(a.stage/n)==tuple(v),"baseline_input")
    shutil.move(str(a.private),str(a.backup/"private"));shutil.move(str(a.stage),str(a.backup/"stage"))
    a.stage.mkdir(mode=0o700);a.private.mkdir(mode=0o700)
    for n,v in s["inputs"].items():original.copy(a.backup/"stage"/n,a.stage/n,v)
    (a.stage/"Packages").mkdir(exist_ok=True)
    original.write(a.stage/"Packages/manifest.json",{"dependencies":{**{("com.unity.modules."+n):"1.0.0" for n in original.MODULES},**original.VERSIONS}})
    (a.stage/"ProjectSettings").mkdir(exist_ok=True);(a.stage/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    target=a.stage/path
    def install():
        need(fingerprint(src)==pin and fingerprint(candidate)==cp and fingerprint(a.stage/(path+".meta"))==meta,"install_pins")
        current=fingerprint(target);need(current in (pin,cp),"install_drift")
        if current==cp:return "already_applied"
        tmp=target.with_suffix(".gt-tmp");original.copy(candidate,tmp,cp);os.replace(tmp,target)
        need(fingerprint(target)==cp,"install_verify");return "applied"
    need(install()=="applied" and install()=="already_applied","idempotence")
    for n,v in s["private_pins"].items():original.copy(a.backup/"private"/n,a.private/n,v)
    s["inputs"][path]=list(cp)
    probe="Assets/Editor/GradientOriginalImportValidation.cs"
    dst=a.stage/probe;need(fingerprint(dst)==tuple(s["inputs"][probe]),"probe_pin")
    dst.unlink();original.copy(a.probe,dst,fingerprint(a.probe));s["inputs"][probe]=list(fingerprint(dst))
    original.write(a.private/"stage-state.json",s)
    original.write(a.private/"repair-state.json",dict(path=path,original_pin=list(pin),candidate_pin=list(cp),meta_pin=list(meta),request=req,run=a.run))
    need(all(fingerprint(a.stage/n)==tuple(v) for n,v in s["inputs"].items()) and fingerprint(src)==pin and fingerprint(dll)==dp,"repair_stage")
    shutil.rmtree(a.backup/"stage")
    print("GT_GRADIENT_SOURCE_INITIALIZER_REPAIR_STAGED=2")
def verify(a):
    s=read(a.private/"stage-state.json");t=read(a.private/"repair-state.json")
    need(t["run"]==s["run"]==a.run,"trial_run")
    src=Path(s["export_root"])/t["path"];dll=a.managed/"Assembly-CSharp.dll"
    need(fingerprint(src)==tuple(t["original_pin"]) and fingerprint(a.stage/t["path"])==tuple(t["candidate_pin"]) and fingerprint(a.stage/(t["path"]+".meta"))==tuple(t["meta_pin"]),"trial_pins")
    report=a.report;a.report=a.report.with_suffix(".inner.json")
    with contextlib.redirect_stdout(io.StringIO()):old.verify(a)
    inner=read(a.report);a.report.unlink();a.report=report
    exact=False
    if inner["source_script_registration_verified"]:
        compiled=a.stage/"Library/ScriptAssemblies/Assembly-CSharp.dll";pin=fingerprint(compiled)
        marker=a.private/"loaded-assembly.sha";need(marker.is_file() and marker.read_text()==pin[1],"loaded_assembly_pin")
        req=dict(t["request"],rebuilt_sha256=pin[1]);raw=call(a.tool,["--compare",src,dll,compiled],req)
        hist=read(PARITY)["observed"]
        need(all(ordered(raw[k])==ordered(hist[k]) for k in ("rows","diagnostics","slots")) and raw["whole_method_equivalence_verified"] is False and fingerprint(compiled)==pin,"compiled_prefix_replay")
        exact=True
    q=dict(scope="authenticated_original_two_span_initializer_repair_and_gradient_registration",
        historical_two_site_forwarding_exact=True,deterministic_candidate_replay=True,edited_files=1,edited_spans=2,source_meta_and_original_inputs_preserved=True,
        original_source_cohort_unmodified=True,staged_cohort_contains_reviewed_edit=True,
        rebuilt_constructor_prefix_parity_verified=exact,source_script_registration_verified=inner["source_script_registration_verified"] and exact,
        observed_editor_state=inner["state"],editor_outcome=inner["editor_outcome"],compiler_codes=inner["compiler_codes"],compiler_error_lines=inner["compiler_error_lines"],
        exact_gradient_array_fields=inner["exact_gradient_array_fields"],source_files=inner["source_files"],source_metas=inner["source_metas"],flags=inner["flags"],
        original_serialized_asset_import_verified=False,whole_method_equivalence_verified=False,runtime_reachability_verified=False,production=False,device=False,XAPK=False)
    original.write(a.report,q);print("GT_GRADIENT_SOURCE_INITIALIZER_REPAIR_CENSUS "+json.dumps(q,sort_keys=True))
class Controls(unittest.TestCase):
    def line(self,i):return f"Assets/Scripts/Assembly-CSharp/A.cs({i},3): error CS0246: The type or namespace name 'Missing' could not be found (test)"
    def test_sites(self):self.assertEqual(site_group("\n".join([self.line(1),self.line(2)]*2))[2],[(1,3),(2,3)])
    def test_one(self):
        with self.assertRaises(ValueError):site_group(self.line(1)+"\n"+self.line(1))
    def test_three(self):
        with self.assertRaises(ValueError):site_group("\n".join(self.line(i) for i in (1,2,3)))
    def test_token(self):self.assertTrue(token_matches("  Missing x",3,"Missing"))
    def test_wrong_column(self):self.assertFalse(token_matches("  Missing x",4,"Missing"))
    def test_prefix(self):self.assertFalse(token_matches("xxMissing",3,"Missing"))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","prepare","verify"))
    for k in ("stage","private","managed","baseline","backup","tool","report","probe"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_SOURCE_INITIALIZER_REPAIR_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:{"prepare":prepare,"verify":verify}[a.mode](a)
    except Exception as e:
        m=str(e);print("GT_GRADIENT_SOURCE_INITIALIZER_REPAIR_INCONCLUSIVE="+(m if re.fullmatch(r"[a-z0-9_]{1,80}",m) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()

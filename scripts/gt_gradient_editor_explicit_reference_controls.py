"""Source-free contract for isolated Editor asmdef + compiler-response census.

Authored fixtures only. No original DLL acquisition, compiler execution, class
registration, symbol binding, serialized asset import or runtime claim.
The response census describes only inspected compiler response files.
"""
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}")
PROBE="GTGradientExplicitReference"
PROBE_DIR="Assets/GTGradientExplicitReference/Editor"
PLUGIN_DIR="Assets/Plugins/GTOriginal"
ASMDEF=PROBE_DIR+"/"+PROBE+".asmdef"
SOURCE=PROBE_DIR+"/GTExplicitReferenceMarker.cs"
MARKER=b"namespace GTGradientExplicitReference { internal static class GTExplicitReferenceMarker {} }\n"
ARG=re.compile(r"^[-/](out|r|reference):(.*)$",re.IGNORECASE)
MAX_RSP=8*1024*1024
MAX_TOTAL=256*1024*1024
MAX_FILES=30000

def need(x,reason):
    if not x:raise ValueError(reason)

def candidate_file(assembly):
    need(type(assembly) is str and NAME.fullmatch(assembly) is not None
         and ".." not in assembly and not assembly.endswith(".")
         and assembly.casefold() not in {PROBE.casefold(),"unity.inputsystem"},"assembly_name")
    return assembly+".dll"

def asmdef(assembly):
    return {"name":PROBE,"rootNamespace":"","references":[],
            "includePlatforms":["Editor"],"excludePlatforms":[],
            "allowUnsafeCode":False,"overrideReferences":True,
            "precompiledReferences":[candidate_file(assembly)],
            "autoReferenced":False,"defineConstraints":[],"versionDefines":[],
            "noEngineReferences":False}

def no_duplicates(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate_json_key")
        d[k]=v
    return d

def asmdef_bytes(assembly):
    return (json.dumps(asmdef(assembly),indent=2,sort_keys=True)+"\n").encode("ascii")

def validate_asmdef(raw,assembly):
    need(type(raw) is bytes and 0<len(raw)<=16384,"asmdef_bound")
    q=json.loads(raw.decode("utf8"),object_pairs_hook=no_duplicates)
    # JSON equality alone admits bool/int substitution; enforce exact canonical
    # serialization as well as the expected key set and values.
    need(type(q) is dict and json.dumps(q,sort_keys=True)==json.dumps(asmdef(assembly),sort_keys=True),"asmdef_contract")
    return True

def safe_project(project):
    p=Path(project)
    need(p.is_absolute() and p.is_dir() and p.resolve()==p,"project_path")
    return p

def checked_child(project,relative):
    p=project/relative
    need(p.is_relative_to(project) and p.resolve()==p,"child_path")
    return p

def stage_probe(project,assembly):
    p=safe_project(project);root=checked_child(p,PROBE_DIR)
    need(not (p/"Assets/GTGradientExplicitReference").exists(),"probe_not_fresh")
    need((p/"Assets").is_dir(),"missing_assets")
    target=checked_child(p,PLUGIN_DIR+"/"+candidate_file(assembly))
    need(target.is_file(),"missing_plugin")
    root.mkdir(parents=True)
    checked_child(p,ASMDEF).write_bytes(asmdef_bytes(assembly))
    checked_child(p,SOURCE).write_bytes(MARKER)
    verify_probe(p,assembly)

def verify_probe(project,assembly):
    p=safe_project(project)
    root=checked_child(p,PROBE_DIR)
    files={x.name for x in root.iterdir()}
    need({PROBE+".asmdef","GTExplicitReferenceMarker.cs"}<=files and
         files<={PROBE+".asmdef",PROBE+".asmdef.meta","GTExplicitReferenceMarker.cs","GTExplicitReferenceMarker.cs.meta"},"probe_population")
    for f in root.iterdir():need(f.is_file() and not f.is_symlink(),"probe_file")
    validate_asmdef(checked_child(p,ASMDEF).read_bytes(),assembly)
    need(checked_child(p,SOURCE).read_bytes()==MARKER,"probe_source")

def argument(raw):
    need(raw and len(raw)<=4096,"argument_bound")
    if raw.startswith('"'):
        need(len(raw)>=3 and raw.endswith('"') and raw.count('"')==2,"quoted_argument")
        raw=raw[1:-1]
    else:
        need('"' not in raw and not any(c.isspace() for c in raw),"unquoted_argument")
    need(raw and not any(ord(c)<32 or c in ",;=@*" for c in raw),"unsupported_argument")
    # Linux editor: normalize slash spelling, not Windows drive paths.
    raw=raw.replace(chr(92),"/")
    need(":" not in raw and not raw.startswith("//"),"unsupported_path")
    return raw

def resolved(project,token):
    path=Path(token)
    p=path if path.is_absolute() else project/path
    return p.resolve(strict=False)

def parse_response(raw,project,assembly):
    need(type(raw) is bytes and 0<len(raw)<=MAX_RSP,"response_bound")
    s=raw.decode("utf-8-sig",errors="strict")
    need(chr(0) not in s and len(s.splitlines())<=100000,"response_lines")
    output=[];refs=[]
    target=(project/PLUGIN_DIR/candidate_file(assembly)).resolve(strict=False)
    candidate=candidate_file(assembly).casefold()
    for line in s.splitlines():
        line=line.strip()
        if not line or line.startswith("#"):continue
        need(not line.startswith("@"),"nested_response")
        m=ARG.fullmatch(line)
        if m is None:
            # Refuse malformed output/reference switches rather than silently
            # ignoring them; other compiler options are outside this census.
            need(not re.match(r"^[-/](out|r|reference)(?:[\s=]|$)",line,re.I),"malformed_switch")
            continue
        mode,val=m.groups();v=argument(val);p=resolved(project,v)
        if mode.lower()=="out":
            need(p.is_relative_to(project) and p.suffix==".dll" and
                 p.is_relative_to(project/"Library/Bee"),"compiler_output_path")
            output.append(p)
        else:
            lexical=Path(v)
            # Reject alternate basename/path aliases of the exact candidate.
            if lexical.name.casefold()==candidate or p.name.casefold()==candidate or p==target:
                need(p==target and lexical.name==candidate_file(assembly) and
                     ".." not in lexical.parts and
                     (lexical if lexical.is_absolute() else project/lexical)==target,
                     "candidate_path_alias")
            refs.append(p)
    if not output:
        need(not refs,"unidentified_reference_response")
        return None
    need(len(output)==1 and len(set(refs))==len(refs),"ambiguous_response")
    return output[0],frozenset(refs),target

def census(project,assembly,responses):
    """Accept iterable of private bytes, emit only count-only population data."""
    p=safe_project(project)
    outputs={};seen=0;total=0;ignored=0;duplicates=0
    for raw in responses:
        seen+=1;total+=len(raw)
        need(seen<=MAX_FILES and total<=MAX_TOTAL,"response_population_bound")
        row=parse_response(raw,p,assembly)
        if row is None:
            ignored+=1;continue
        out,refs,target=row
        if out in outputs:
            need(outputs[out]==refs,"conflicting_response_identity")
            duplicates+=1
        else:outputs[out]=refs
    target=p/PLUGIN_DIR/candidate_file(assembly)
    # Require unique compiler output identities for the authored assembly and
    # package assembly, even if the candidate is not present in either.
    probe=[o for o in outputs if o.name.casefold()==(PROBE+".dll").casefold()]
    package=[o for o in outputs if o.name.casefold()=="unity.inputsystem.dll"]
    need(len(probe)<=1 and len(package)<=1,"ambiguous_assembly_identity")
    need(all(o.name==PROBE+".dll" for o in probe) and all(o.name=="Unity.InputSystem.dll" for o in package),"assembly_case")
    other=[o for o in outputs if o not in probe and o not in package]
    pr=sum(target in outputs[o] for o in probe)
    pa=sum(target in outputs[o] for o in package)
    ot=sum(target in outputs[o] for o in other)
    return {"response_files":seen,"noncompiler_responses":ignored,"duplicate_output_responses":duplicates,
            "unique_compiler_outputs":len(outputs),"probe_outputs":len(probe),"package_outputs":len(package),
            "other_outputs":len(other),"probe_candidate_references":pr,"package_candidate_references":pa,
            "other_candidate_references":ot,
            "candidate_isolated_in_observed_responses":bool(len(probe)==len(package)==pr==1 and pa==ot==0),
            "compiler_symbol_resolution_verified":False,"monoscript_registration_verified":False,
            "actual_original_import_verified":False,"production":False,"device":False,"XAPK":False}

def scan(project,assembly):
    p=safe_project(project)
    def responses():
        for relative in ("Library/Bee","Temp"):
            root=checked_child(p,relative)
            if not root.is_dir():continue
            for d,dirs,files in os.walk(root,followlinks=False):
                need(all(not (Path(d)/n).is_symlink() for n in dirs),"response_symlink_directory")
                for n in sorted(files):
                    if not n.endswith(".rsp"):continue
                    f=Path(d)/n
                    need(f.is_file() and not f.is_symlink() and 0<f.stat().st_size<=MAX_RSP,"response_file")
                    yield f.read_bytes()
    return census(p,assembly,responses())

def rsp(output,*refs):
    return ('-out:"Library/Bee/artifacts/test/'+output+'"\n'+
            ''.join('-r:"'+r+'"\n' for r in refs)).encode()

class Controls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.project=Path(self.temp.name).resolve()
        (self.project/"Assets/Plugins/GTOriginal").mkdir(parents=True)
        self.assembly="Synthetic.Provider"
        self.plugin=PLUGIN_DIR+"/Synthetic.Provider.dll"
        (self.project/self.plugin).write_bytes(b"authored fixture, not a DLL")
        self.probe=rsp(PROBE+".dll",self.plugin)
        self.package=rsp("Unity.InputSystem.dll","Library/Bee/artifacts/test/Other.dll")
    def tearDown(self):self.temp.cleanup()
    def check(self,*rows):return census(self.project,self.assembly,rows)
    def test_asmdef(self):
        q=asmdef(self.assembly)
        self.assertEqual(q["includePlatforms"],["Editor"])
        self.assertEqual(q["precompiledReferences"],["Synthetic.Provider.dll"])
        self.assertTrue(q["overrideReferences"] and not q["autoReferenced"])
        self.assertTrue(validate_asmdef(asmdef_bytes(self.assembly),self.assembly))
    def test_stage_fresh(self):
        stage_probe(self.project,self.assembly);verify_probe(self.project,self.assembly)
        with self.assertRaises(ValueError):stage_probe(self.project,self.assembly)
    def test_probe_source_drift(self):
        stage_probe(self.project,self.assembly)
        (self.project/SOURCE).write_bytes(b"drift")
        with self.assertRaises(ValueError):verify_probe(self.project,self.assembly)
    def test_no_player(self):
        q=asmdef(self.assembly);q["includePlatforms"]=[]
        with self.assertRaises(ValueError):validate_asmdef(json.dumps(q).encode(),self.assembly)
    def test_no_auto_ref(self):
        q=asmdef(self.assembly);q["autoReferenced"]=True
        with self.assertRaises(ValueError):validate_asmdef(json.dumps(q).encode(),self.assembly)
    def test_override_required(self):
        q=asmdef(self.assembly);q["overrideReferences"]=False
        with self.assertRaises(ValueError):validate_asmdef(json.dumps(q).encode(),self.assembly)
    def test_no_extra_reference(self):
        q=asmdef(self.assembly);q["precompiledReferences"].append("Other.dll")
        with self.assertRaises(ValueError):validate_asmdef(json.dumps(q).encode(),self.assembly)
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):validate_asmdef(b'{"name":"A","name":"B"}',self.assembly)
    def test_name_injection(self):
        for n in ("../A","A/B","A,B","Unity.InputSystem",PROBE,"A..B"):
            with self.subTest(n=n),self.assertRaises(ValueError):asmdef(n)
    def test_isolated(self):
        q=self.check(self.probe,self.package,rsp("Assembly-CSharp.dll"))
        self.assertEqual((q["probe_candidate_references"],q["package_candidate_references"],q["other_candidate_references"]),(1,0,0))
        self.assertTrue(q["candidate_isolated_in_observed_responses"])
        self.assertFalse(q["compiler_symbol_resolution_verified"] or q["monoscript_registration_verified"])
    def test_package_leak(self):
        q=self.check(self.probe,rsp("Unity.InputSystem.dll",self.plugin))
        self.assertFalse(q["candidate_isolated_in_observed_responses"])
        self.assertEqual(q["package_candidate_references"],1)
    def test_other_leak(self):
        q=self.check(self.probe,self.package,rsp("Assembly-CSharp.dll",self.plugin))
        self.assertFalse(q["candidate_isolated_in_observed_responses"])
        self.assertEqual(q["other_candidate_references"],1)
    def test_missing_probe(self):self.assertFalse(self.check(self.package)["candidate_isolated_in_observed_responses"])
    def test_missing_package(self):self.assertFalse(self.check(self.probe)["candidate_isolated_in_observed_responses"])
    def test_probe_reference_absent(self):
        self.assertFalse(self.check(rsp(PROBE+".dll"),self.package)["candidate_isolated_in_observed_responses"])
    def test_absolute(self):
        self.assertTrue(self.check(rsp(PROBE+".dll",str(self.project/self.plugin)),self.package)["candidate_isolated_in_observed_responses"])
    def test_duplicate_response(self):
        q=self.check(self.probe,self.probe,self.package)
        self.assertEqual((q["duplicate_output_responses"],q["unique_compiler_outputs"]),(1,2))
    def test_conflicting_response(self):
        with self.assertRaises(ValueError):self.check(self.probe,rsp(PROBE+".dll"),self.package)
    def test_duplicate_assembly_output(self):
        with self.assertRaises(ValueError):self.check(self.probe,self.probe.replace(b"/test/",b"/other/"),self.package)
    def test_duplicate_reference(self):
        with self.assertRaises(ValueError):self.check(rsp(PROBE+".dll",self.plugin,self.plugin),self.package)
    def test_same_basename_other_path(self):
        with self.assertRaises(ValueError):self.check(rsp(PROBE+".dll","Assets/Other/Synthetic.Provider.dll"),self.package)
    def test_dotdot_alias(self):
        with self.assertRaises(ValueError):self.check(rsp(PROBE+".dll","Assets/Plugins/GTOriginal/../GTOriginal/Synthetic.Provider.dll"),self.package)
    def test_symlink_alias(self):
        (self.project/"Assets/Alias.dll").symlink_to(self.project/self.plugin)
        with self.assertRaises(ValueError):self.check(rsp(PROBE+".dll","Assets/Alias.dll"),self.package)
    def test_case_alias(self):
        with self.assertRaises(ValueError):self.check(rsp(PROBE+".dll",self.plugin.lower()),self.package)
    def test_nested(self):
        with self.assertRaises(ValueError):self.check(self.probe+b"@hidden.rsp\n",self.package)
    def test_unidentified_refs(self):
        with self.assertRaises(ValueError):self.check(b'-r:"'+self.plugin.encode()+b'"\n',self.package)
    def test_alias_argument(self):
        with self.assertRaises(ValueError):self.check(self.probe.replace(b'-r:"',b'-r:alias="'),self.package)
    def test_multireference_argument(self):
        with self.assertRaises(ValueError):self.check(self.probe.replace(b'.dll"\n',b'.dll,Other.dll"\n'),self.package)
    def test_multiple_outputs(self):
        with self.assertRaises(ValueError):self.check(self.probe+self.package)
    def test_ignored_response(self):
        q=self.check(self.probe,self.package,b"-define:TEST\n")
        self.assertEqual(q["noncompiler_responses"],1)
    def test_malformed_switch(self):
        with self.assertRaises(ValueError):self.check(self.probe+b"-reference=bad\n",self.package)
    def test_scan(self):
        root=self.project/"Library/Bee/artifacts/test";root.mkdir(parents=True)
        (root/"one.rsp").write_bytes(self.probe)
        (root/"two.rsp").write_bytes(self.package)
        self.assertTrue(scan(self.project,self.assembly)["candidate_isolated_in_observed_responses"])

if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_GRADIENT_EXPLICIT_REFERENCE_FIXTURE_PASS="+str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)

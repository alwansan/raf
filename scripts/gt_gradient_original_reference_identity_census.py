"""Read-only original direct reference snapshot; only count aggregates leave CI."""
import argparse,hashlib,json,re,unittest
from collections import Counter
from pathlib import Path
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-original-registration-metadata-actual-47983727905.json")
HEX=re.compile(r"[0-9a-f]{64}")
VERSION=re.compile(r"\d+\.\d+\.\d+\.\d+")
NAME=re.compile(r"[A-Za-z0-9_.-]{1,256}")
def need(x,m):
    if not x:raise ValueError(m)
def read(p):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=64*1024*1024,"json_bound")
    return json.loads(p.read_bytes())
def digest(p):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=256*1024*1024,"dll_bound")
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def cat(n):
    if n in ("mscorlib","netstandard"):return 0
    if n=="System" or n.startswith("System."):return 1
    if n in ("UnityEngine","UnityEngine.CoreModule"):return 2
    if n.startswith("UnityEngine."):return 3
    if n=="UnityEditor" or n.startswith("UnityEditor."):return 4
    if n.startswith("Unity."):return 5
    return 6
def static_refs(p):
    import dnfile
    pe=dnfile.dnPE(str(p))
    try:
        md=pe.net.mdtables
        need(md.Assembly is not None and len(md.Assembly.rows)==1 and md.AssemblyRef is not None,"static_tables")
        rows=md.AssemblyRef.rows;need(len(rows)==36,"static_count")
        return Counter((str(r.Name),".".join(str(getattr(r,k)) for k in ("MajorVersion","MinorVersion","BuildNumber","RevisionNumber"))) for r in rows)
    finally:pe.close()
def classify(rows,static,catalog,closure,expected):
    need(type(rows) is list and len(rows)==36,"reference_count")
    need(len(catalog)==151 and len(closure)==21 and set(closure)<=set(catalog),"provider_count")
    keys=Counter();identities=set();cats=[0]*7;states=[0]*4;scopes=[0]*3
    matrix=[[0]*4 for _ in range(3)];bycat=[[0]*4 for _ in range(7)]
    readable=original=staged=collisions=0
    for r in rows:
        need(type(r) is dict and set(r)=={"name","identity","version","candidates"},"row")
        n,i,v=r["name"],r["identity"],r["version"]
        need(type(n) is str and NAME.fullmatch(n) and type(v) is str and VERSION.fullmatch(v) and type(i) is str and len(i)<=2048 and i.startswith(n+", Version="+v+",") and i not in identities,"identity")
        identities.add(i);keys[(n,v)]+=1
        cs=r["candidates"];need(type(cs) is list and len(cs)<=64,"candidates")
        for c in cs:
            need(type(c) is dict and set(c)=={"identity","sha"} and type(c["identity"]) is str and len(c["identity"])<=2048 and c["identity"].startswith(n+", Version=") and type(c["sha"]) is str and (not c["sha"] or HEX.fullmatch(c["sha"])),"candidate")
        matches=[c for c in cs if c["identity"]==i]
        j=0 if len(matches)==1 else 1 if len(matches)>1 else 2 if cs else 3
        k=0 if n in closure else 1 if n in catalog else 2
        cats[cat(n)]+=1;states[j]+=1;scopes[k]+=1;matrix[k][j]+=1;bycat[cat(n)][j]+=1
        collisions+=int(len(cs)>1)
        if j==0:
            sha=matches[0]["sha"];readable+=int(bool(sha))
            if sha and n in catalog and sha==catalog[n]:original+=1;staged+=int(n in closure)
    need(keys==static and cats==expected and sum(states)==sum(scopes)==36,"static_replay")
    return dict(reference_count=36,reference_category_counts=cats,loaded_identity_states=["unique_exact","multiple_exact","name_only","not_loaded"],loaded_identity_counts=states,provider_scopes=["staged_21_filename","catalog_only_filename","not_in_catalog_filename"],provider_scope_counts=scopes,scope_by_identity_matrix=matrix,category_by_identity_matrix=bycat,same_name_candidate_collision_rows=collisions,unique_exact_readable_file_rows=readable,unique_exact_original_catalog_sha_rows=original,unique_exact_staged_sha_rows=staged,static_reference_name_version_replay=True,loaded_full_identity_snapshot=True,actual_reference_resolution_verified=False)
def audit(a):
    prior=read(PRIOR)
    need(prior["run"]==47983727905 and prior["conclusion"]=="success" and prior["cleanup_pass"] and prior["independent_aggregate_pass"],"prior")
    hist=prior["observed"];need(read(a.base)==hist,"historical_replay")
    q=read(a.private/"lookup-query.json");raw=read(a.private/"reference-identity-private.json")
    need(set(raw)=={"run","loadedCount","refs","nonconcreteFlags"} and raw["run"]==q["run"]==a.run,"run_pin")
    need(type(raw["loadedCount"]) is int and 1<=raw["loadedCount"]<=4096,"loaded")
    flags=raw["nonconcreteFlags"];need(type(flags) is list and len(flags)==8 and all(type(v) is int and 0<=v<=87 for v in flags) and flags[0]==85 and sum(flags)==87,"flags")
    files=sorted(a.managed.glob("*.dll"));paths={p.stem:p for p in files};need(len(files)==len(paths)==151,"catalog")
    need(q["assembly"] in paths and digest(paths[q["assembly"]])==q["sha"],"target_pin")
    closure=q["closure"];need(type(closure) is list and len(closure)==len(set(closure))==21 and set(closure)<=set(paths),"closure")
    catalog={n:digest(p) for n,p in paths.items()}
    target=a.project/"Assets/Plugins/GTOriginal"
    need({p.stem for p in target.glob("*.dll")}==set(closure) and all(digest(target/(n+".dll"))==catalog[n] for n in closure),"project_bytes")
    result=classify(raw["refs"],static_refs(paths[q["assembly"]]),catalog,closure,hist["metadata"]["referenceCategories"])
    result.update(scope="original_target_direct_reference_identity_snapshot",historical_metadata_and_lookup_exact_replay=True,original_151_provider_catalog_authenticated=True,original_21_dlls_exact=True,nonconcrete_flag_mask_counts=flags,nonconcrete_flags_meaning=["abstract","contains_generic_parameters","not_class"],loaded_assembly_snapshot_population=raw["loadedCount"],original_method_invoked=False,attribute_instantiated=False,explicit_assembly_load_performed=False,actual_original_import_verified=False,causal_original_registration_verified=False,production=False,device=False,XAPK=False)
    return result
class Controls(unittest.TestCase):
    def fixture(self):
        names=["Fixture%03d"%i for i in range(151)];rows=[]
        for n in names[:36]:
            ident=n+", Version=1.0.0.0, Culture=neutral, PublicKeyToken=null"
            rows.append(dict(name=n,identity=ident,version="1.0.0.0",candidates=[dict(identity=ident,sha="a"*64)]))
        return rows,Counter((r["name"],r["version"]) for r in rows),dict.fromkeys(names,"a"*64),names[:21],[0,0,0,0,0,0,36]
    def test_exact(self):
        q=classify(*self.fixture());self.assertEqual(q["loaded_identity_counts"],[36,0,0,0]);self.assertEqual(q["unique_exact_staged_sha_rows"],21)
    def test_wrong_version(self):
        a=self.fixture();a[0][0]["candidates"][0]["identity"]=a[0][0]["identity"].replace("1.0.0.0","2.0.0.0");self.assertEqual(classify(*a)["loaded_identity_counts"],[35,0,1,0])
    def test_absent(self):
        a=self.fixture();a[0][0]["candidates"]=[];self.assertEqual(classify(*a)["loaded_identity_counts"],[35,0,0,1])
    def test_duplicate(self):
        a=self.fixture();a[0][0]["candidates"]*=2;self.assertEqual(classify(*a)["loaded_identity_counts"],[35,1,0,0])
    def test_wrong_bytes(self):
        a=self.fixture();a[0][0]["candidates"][0]["sha"]="b"*64;self.assertEqual(classify(*a)["unique_exact_staged_sha_rows"],20)
    def test_static_drift(self):
        a=self.fixture();a[1].clear()
        with self.assertRaises(ValueError):classify(*a)
    def test_schema(self):
        a=self.fixture();a[0][0]["path"]="private"
        with self.assertRaises(ValueError):classify(*a)
    def test_scope(self):
        a=self.fixture();a[2].pop("Fixture035");a[2]["Unrelated"]="a"*64
        self.assertEqual(classify(*a)["provider_scope_counts"],[21,14,1])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","audit"))
    for k in ("base","private","managed","project","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_REFERENCE_IDENTITY_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_GRADIENT_REFERENCE_IDENTITY_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception:
        print("GT_GRADIENT_REFERENCE_IDENTITY_INCONCLUSIVE");raise SystemExit(2) from None
if __name__=="__main__":main()

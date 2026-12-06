"""Correlate source shader fragment method-result inputs with exact managed
callsite arguments, declared method bodies and bounded return roots.
Original identities, operand values and instructions stay private.
A complete bounded stack graph is not a resolved runtime value or call path.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_vertex_field_providers as prior
from tools.white_mesh_batch import wm01_skybox_scalar_value_provenance as base
from tools.white_mesh_batch import wm01_skybox_numeric_dependencies as deps
from tools.white_mesh_batch import wm01_skybox_numeric_operands as operands
from tools.white_mesh_batch import wm01_skybox_numeric_setters as numeric

need=base.need
METHODS=(0,1,4,5,13,18,31,33)
ROOTS={"unresolved","call","constructor","numeric_literal","instance_field","static_field","argument","local","constructed","method_result","null","other"}
decode=prior.decode;flag=prior.flag;counts=prior.counts
def history():
    old=prior.history()
    rows=[x for x in old["anonymous_rows"] if x["group"]=="fragment_only" and set(x["operand_kinds"])=={"method_result"}]
    need(tuple(x["ordinal"] for x in rows)==METHODS and sum(x["setter_sites"] for x in rows)==10)
    r=json.loads(Path("clients/WHITE_MESH/actual-47664155054.json").read_text());q=r["observation"]
    need(r["run_id"]==47664155054 and r["job_id"]==146128244283 and r["head_sha"]=="0f5a47177e08b472fb8b9868fe7eaa36c72a7479"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_FRAGMENT_PROVIDER_PARTITION_ANDROID" and q["conditional_fragment_provider_contrasts_admitted"])
    need(q["perturbation"]["rows"]["add_methods"]["finite_nonblack"]==192)
    return old

def num(s,limit=1000000):
    need(re.fullmatch("[0-9]{1,9}",s) and int(s)<=limit);return int(s)
def bits(s):
    need(not s or re.fullmatch("[0-9a-f]{8}",s));return s or None
def root(s):
    need(s in ROOTS);return s
def parse(raw):
    need(type(raw) is str and 0<len(raw)<=16*1024**2)
    sites={};args=defaultdict(dict);bodies=defaultdict(lambda:dict(definitions=[],returns=[],fields=[],calls=[],unresolved_calls=0,conditional_branches=0))
    for l in raw.splitlines():
        p=l.split("\t");k=p[0]
        if k=="site":
            need(len(p)==9 and p[5] in ("direct","virtual"))
            prop,method,caller=map(decode,p[1:4]);off=num(p[4]);key=(prop,caller,off)
            need(prop and method and caller and key not in sites)
            sites[key]=dict(method=method,virtual=p[5]=="virtual",has_this=flag(p[6]),params=num(p[7],32),return_type=decode(p[8]))
        elif k=="argument":
            need(len(p)==9);key=(decode(p[1]),decode(p[2]),num(p[3]));j=num(p[4],31)
            need(j not in args[key]);args[key][j]=dict(root=root(p[5]),trace=counts(p[6]),field=decode(p[7]),literal=bits(p[8]))
        elif k=="definition":
            need(len(p)==8);bodies[decode(p[1])]["definitions"].append(dict(count=num(p[2]),has_body=flag(p[3]),virtual=flag(p[4]),final=flag(p[5]),internal=flag(p[6]),static=flag(p[7])))
        elif k=="return":
            need(len(p)==6);bodies[decode(p[1])]["returns"].append(dict(root=root(p[2]),trace=counts(p[3]),field=decode(p[4]),literal=bits(p[5])))
        elif k=="field_read":
            need(len(p)==4 and p[3] in ("value","address"));bodies[decode(p[1])]["fields"].append((decode(p[2]),p[3]))
        elif k=="call":
            need(len(p)==8 and p[3] in deps.API and p[4] in ("virtual","direct","constructor"))
            bodies[decode(p[1])]["calls"].append(dict(method=decode(p[2]),api=p[3],kind=p[4],exact=flag(p[5]),body=flag(p[6]),internal=flag(p[7])))
        elif k=="unresolved_call":
            need(len(p)==2);bodies[decode(p[1])]["unresolved_calls"]+=1
        elif k=="conditional":
            need(len(p)==2);bodies[decode(p[1])]["conditional_branches"]+=1
        else:raise ValueError("unsupported")
    need(set(args)<=set(sites) and len(sites)<=128 and len(bodies)<=128)
    for key,x in sites.items():
        n=x["params"]+x["has_this"];need(set(args[key])==set(range(n)) and x["method"] in bodies)
    for x in bodies.values():
        need(len(x["definitions"])==1)
    return sites,args,bodies

def exprs(rows):
    trace=Counter();roots=Counter();fields=set()
    for x in rows:
        trace.update(x["trace"]);roots[x["root"]]+=1
        if x["field"]:fields.add(x["field"])
    return dict(expressions=len(rows),roots=dict(roots),trace_counts=dict(trace),distinct_direct_field_roots=len(fields),
        finite_f32_literal_roots=sum(prior.finite_literal(x["literal"]) for x in rows))

def body_summary(b):
    d,=b["definitions"];need(d["count"]==1 and d["has_body"])
    c=b["calls"];f=b["fields"]
    return dict(unique_declared_body=True,declared_virtual=d["virtual"],declared_final=d["final"],declared_static=d["static"],
        return_roots=exprs(b["returns"]),conditional_branches=b["conditional_branches"],
        body_field_read_sites=len(f),distinct_body_read_fields=len({k for k,_ in f}),
        body_field_address_sites=sum(t=="address" for _,t in f),body_call_sites=len(c),unresolved_call_sites=b["unresolved_calls"],
        distinct_declared_call_targets=len({x["method"] for x in c}),body_call_api_counts=dict(Counter(x["api"] for x in c)),
        body_call_kind_counts=dict(Counter(x["kind"] for x in c)),body_call_exact_definitions=sum(x["exact"] for x in c),
        body_call_declared_managed_bodies=sum(x["body"] for x in c),body_call_internal_declarations=sum(x["internal"] for x in c))

def summarize(pop,details,parsed,old):
    sites,args,bodies=parsed;chosen=[]
    for n,x in sorted(pop.items(),key=lambda r:r[1]["ordinal"]):
        if x["ordinal"] not in METHODS:continue
        ds=[d for d in details if d["prop"]==n and d["setter_kind"]=="global_numeric_or_other"]
        ss=[(k,v) for k,v in sites.items() if k[0]==n]
        need(ds and len(ds)==len(ss) and all(d["kind"]=="method_result" for d in ds))
        # Preserve exact caller identity and callee signature (including assembly scope in sidecar).
        expected=Counter((d["method"],d["operand_name"].split("|",1)[1],d["operand_type"]) for d in ds)
        got=Counter((k[1],v["method"].split("|",1)[1],v["return_type"]) for k,v in ss)
        need(expected==got and len({v["method"] for _,v in ss})==1)
        chosen.append((x["ordinal"],ss[0][1]["method"],ss))
    need(tuple(i for i,_,_ in chosen)==METHODS and sum(len(s) for _,_,s in chosen)==10)
    ids={m:min(i for i,k,_ in chosen if k==m) for _,m,_ in chosen};need(len(ids)==3)
    rows=[]
    for i,m,ss in chosen:
        arg_rows=[a for key,_ in ss for j,a in sorted(args[key].items())]
        rows.append(dict(ordinal=i,provider_group=ids[m],setter_sites=len(ss),virtual_call_sites=sum(v["virtual"] for _,v in ss),
            receiver_argument_sites=sum(v["has_this"] for _,v in ss),explicit_argument_sites=sum(v["params"] for _,v in ss),
            return_type=base.VALUE_TYPES.get(ss[0][1]["return_type"],"other"),argument_provenance=exprs(arg_rows)))
    methods=[dict(provider_group=ids[m],ordinals=[i for i,k,_ in chosen if k==m],**body_summary(bodies[m])) for m in sorted(ids,key=ids.get)]
    return dict(rows=rows,providers=methods,distinct_exact_provider_declarations=len(ids),exact_setter_sites=10,
        method_result_names=8,body_census_not_output_dependency_proof=True)

def verify(a,o):
    old=history();private={};old_pop=base.population;old_acquire=numeric.managed.acquire;old_parse=operands.parse_details
    def population():
        p=old_pop();private["population"]=p;return p
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);private["sidecar"]=root.parent/"events.tsv.method-providers.tsv";return p,q
    def parse_hook(raw,targets):
        events,ds=old_parse(raw,targets);private["details"]=ds
        private["parsed"]=parse(private["sidecar"].read_text())
        return events,ds
    base.population=population;numeric.managed.acquire=acquire;operands.parse_details=parse_hook
    try:q={};base.verify(a,q)
    finally:base.population=old_pop;numeric.managed.acquire=old_acquire;operands.parse_details=old_parse
    need(q["status"]=="OBSERVED_SCALAR_VALUE_PROVENANCE" and q["provenance"]==old)
    o["phase"]="exact_fragment_method_provider"
    r=summarize(private["population"],private["details"],private["parsed"],old)
    o.update(status="OBSERVED_FRAGMENT_METHOD_PROVIDERS",phase="complete",measurement_complete=True,
        method_provenance=r,actual_numeric_values_verified=False,original_managed_execution_verified=False,
        actual_runtime_dispatch_verified=False,original_runtime_reachability_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FRAGMENT_METHOD_PROVIDERS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_FRAGMENT_METHOD_PROVIDERS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_private_census(self):
        q=exprs([dict(root="numeric_literal",trace={"roots":1,"numeric_literal":1},field=None,literal="3f800000"),
                 dict(root="instance_field",trace={"roots":1,"instance_field":1},field="privateName",literal=None)])
        self.assertEqual(q["finite_f32_literal_roots"],1);self.assertEqual(q["distinct_direct_field_roots"],1)
        self.assertNotIn("privateName",json.dumps(q));self.assertNotIn("3f800000",json.dumps(q))
    def test_parse(self):
        import base64
        b=lambda s:base64.b64encode(s.encode()).decode()
        x=[["site",b("prop"),b("assembly|method"),b("caller"),"10","direct","0","1",b("System.Single")],
           ["argument",b("prop"),b("caller"),"10","0","numeric_literal","roots=1,numeric_literal=1","","3f800000"],
           ["definition",b("assembly|method"),"1","1","0","0","0","1"],
           ["return",b("assembly|method"),"argument","roots=1,argument=1","",""]]
        s,a,m=parse("\n".join("\t".join(r) for r in x))
        self.assertEqual(len(s),1);self.assertEqual(len(a),1);self.assertEqual(len(m),1)
        with self.assertRaises(Exception):parse("\n".join("\t".join(r) for r in (x[:1]+x[2:])))
    def test_exact_body_gate(self):
        with self.assertRaises(Exception):body_summary({"definitions":[{"count":2,"has_body":True}]})

if __name__=="__main__":raise SystemExit(main())

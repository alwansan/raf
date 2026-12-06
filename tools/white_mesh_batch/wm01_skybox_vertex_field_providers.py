"""Exact field-provider recovery for the four causal vertex candidates.

Join the previously proven anonymous ordinal population to private IL field
references and observed direct writer sites. Constant constructor values are
candidates only; no original code execution, runtime value or scene proof.
"""
import argparse,contextlib,json,math,re,struct,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_scalar_value_provenance as base
from tools.white_mesh_batch import wm01_skybox_numeric_dependencies as deps
from tools.white_mesh_batch import wm01_skybox_numeric_call_paths as paths
from tools.white_mesh_batch import wm01_skybox_numeric_operands as operands
from tools.white_mesh_batch import wm01_skybox_numeric_setters as numeric

need=base.need
ORDINALS=(2,6,7,37)
TRACE=deps.EXPR|{k.removeprefix("setter_expr_") for k in paths.EXTENSIONS if k.startswith("setter_expr_")}
RECEIVERS={"unresolved","this","static"}|numeric.VALUES

def history():
    base.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47658145618.json").read_text());q=r["observation"]
    need(r["run_id"]==47658145618 and r["job_id"]==146109298817 and r["head_sha"]=="c05ee809c2a425a6b36ba3140da5d7cfdd55cdda"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_SCALAR_VALUE_PROVENANCE")
    rows=[x for x in q["provenance"]["anonymous_rows"] if x["group"]=="vertex_only"]
    need(tuple(x["ordinal"] for x in rows)==ORDINALS and all(x["dimension"]==1 for x in rows))
    return q["provenance"]

def counts(s):
    d={}
    for row in s.split(","):
        k,sep,v=row.partition("=");need(sep=="=" and k in TRACE and k not in d and re.fullmatch("[0-9]{1,6}",v))
        d[k]=int(v)
    need(d.get("roots")==1 and d.get("bounded_stack_graph_complete",0)<=1)
    return d

def decode(s):return numeric.b64(s) if s else None
def flag(s):need(s in ("0","1"));return s=="1"
def parse(s):
    need(type(s) is str and len(s)<=16*1024**2)
    setters=defaultdict(list);fields=defaultdict(lambda:dict(definitions=[],stores=[],addresses=[]))
    for line in s.splitlines():
        p=line.split("\t");need(len(p)>=2);k=p[0]
        if k=="setter":
            need(len(p)==6 and p[4] in RECEIVERS)
            setters[decode(p[1])].append(dict(field=decode(p[2]),receiver_field=decode(p[3]),receiver=p[4],trace=counts(p[5])))
        elif k=="definition":
            need(len(p)==8)
            fields[decode(p[1])]["definitions"].append(dict(field_type=decode(p[2]),static=flag(p[3]),readonly=flag(p[4]),
                not_serialized=flag(p[5]),public=flag(p[6]),serialize_field=flag(p[7])))
        elif k=="address":
            need(len(p)==3);fields[decode(p[1])]["addresses"].append(decode(p[2]))
        elif k=="store":
            need(len(p)==9 and p[5] in RECEIVERS and (not p[6] or re.fullmatch("[0-9a-f]{8}",p[6])))
            fields[decode(p[1])]["stores"].append(dict(method=decode(p[2]),constructor=flag(p[3]),lifecycle=flag(p[4]),receiver=p[5],
                literal=p[6] or None,trace=counts(p[7]),root_field=decode(p[8])))
        else:raise ValueError("unsupported")
    need(len(setters)<=128 and len(fields)<=256)
    return setters,fields

def finite_literal(s):
    return s is not None and math.isfinite(struct.unpack(">f",bytes.fromhex(s))[0])

def field_summary(field,fields):
    if field is None:return None
    f=fields.get(field,dict(definitions=[],stores=[],addresses=[]));d=f["definitions"];s=f["stores"];a=f["addresses"]
    q=dict(definition_count=len(d),store_sites=len(s),address_sites=len(a),
        distinct_writer_methods=len({x["method"] for x in s}),constructor_stores=sum(x["constructor"] for x in s),
        named_lifecycle_stores=sum(x["lifecycle"] for x in s),this_receiver_stores=sum(x["receiver"]=="this" for x in s),
        finite_literal_stores=sum(finite_literal(x["literal"]) for x in s),
        distinct_finite_literal_values=len({x["literal"] for x in s if finite_literal(x["literal"])}),
        field_root_store_sites=sum(x["root_field"] is not None for x in s))
    if len(d)==1:
        x=d[0];q.update(field_type=base.VALUE_TYPES.get(x["field_type"],"other"),
            static=x["static"],readonly=x["readonly"],not_serialized=x["not_serialized"],public=x["public"],serialize_field=x["serialize_field"],
            metadata_serialization_candidate=not(x["static"] or x["readonly"] or x["not_serialized"]) and (x["public"] or x["serialize_field"]))
    t=Counter()
    for x in s:t.update(x["trace"])
    q["writer_expression_counts"]=dict(t)
    q["sole_observed_constructor_literal_candidate"]=len(d)==len(s)==1 and not a and s[0]["constructor"] and finite_literal(s[0]["literal"])
    q["all_direct_stores_same_finite_literal_candidate"]=bool(s and all(finite_literal(x["literal"]) for x in s) and q["distinct_finite_literal_values"]==1 and not a)
    return q

def summarize(pop,details,parsed,old):
    setters,fields=parsed;rows=[]
    for n,x in sorted(pop.items(),key=lambda a:a[1]["ordinal"]):
        if x["group"]!="vertex_only":continue
        d=[r for r in details if r["prop"]==n and r["setter_kind"]=="global_numeric_or_other"]
        s=setters.get(n,[]);need(len(d)==len(s)==1)
        d=d[0];s=s[0];need(d["value_type"]=="System.Single" and d["kind"] in ("direct_this_field","other_field_receiver"))
        f=field_summary(s["field"],fields);need(f and f["definition_count"]==1 and f["field_type"]=="float")
        if d["kind"]=="direct_this_field":
            need(s["receiver"]=="this" and s["receiver_field"] is None and f["store_sites"]==d["writes"])
        rows.append(dict(ordinal=x["ordinal"],operand_kind=d["kind"],receiver_kind=s["receiver"],
            exact_field=f,receiver_field=field_summary(s["receiver_field"],fields),
            setter_expression_counts=s["trace"]))
    need(tuple(x["ordinal"] for x in rows)==ORDINALS)
    return rows

def verify(a,o):
    old=history();private={};old_pop=base.population;old_acquire=numeric.managed.acquire;old_parse=operands.parse_details
    def population():
        p=old_pop();private["population"]=p;return p
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);private["sidecar"]=root.parent/"events.tsv.providers.tsv";return p,q
    def parse_hook(raw,targets):
        events,ds=old_parse(raw,targets);private["details"]=ds
        private["parsed"]=parse(private["sidecar"].read_text())
        return events,ds
    base.population=population;numeric.managed.acquire=acquire;operands.parse_details=parse_hook
    try:q={};base.verify(a,q)
    finally:base.population=old_pop;numeric.managed.acquire=old_acquire;operands.parse_details=old_parse
    need(q["status"]=="OBSERVED_SCALAR_VALUE_PROVENANCE" and q["provenance"]==old)
    o["phase"]="exact_vertex_field_provider"
    rows=summarize(private["population"],private["details"],private["parsed"],old)
    o.update(status="OBSERVED_VERTEX_FIELD_PROVIDERS",phase="complete",measurement_complete=True,
        vertex_provider_rows=rows,exact_field_definitions=4,
        actual_numeric_values_verified=False,original_managed_execution_verified=False,
        runtime_field_write_order_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_VERTEX_FIELD_PROVIDERS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_VERTEX_FIELD_PROVIDERS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_literal_candidate(self):
        f=dict(definitions=[dict(field_type="System.Single",static=False,readonly=False,not_serialized=False,public=True,serialize_field=False)],
            stores=[dict(method="private",constructor=True,lifecycle=False,receiver="this",literal="3f800000",trace={"roots":1,"numeric_literal":1},root_field=None)],addresses=[])
        q=field_summary("secret",{"secret":f})
        self.assertTrue(q["sole_observed_constructor_literal_candidate"])
        self.assertTrue(q["metadata_serialization_candidate"])
        self.assertNotIn("private",json.dumps(q));self.assertNotIn("3f800000",json.dumps(q))
        f["addresses"].append("private");self.assertFalse(field_summary("secret",{"secret":f})["sole_observed_constructor_literal_candidate"])
    def test_trace_reject(self):
        with self.assertRaises(Exception):counts("roots=1,private_name=1")
    def test_literal_nonfinite(self):
        self.assertFalse(finite_literal("7f800000"))

if __name__=="__main__":raise SystemExit(main())

"""Exact managed skybox texture operand paths and serialized candidate edges.
No original assemblies executed, no private names/paths/values emitted.
Only same-method this-rooted field chains with admitted local alias provenance
can be linked to exact MonoScript class/namespace/assembly identities.
"""
import argparse,base64,contextlib,json,re,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_managed_setters as managed
from tools.white_mesh_batch import wm01_skybox_image_ownership as ownership
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts import gt_zip2_payloads as zip2

need=managed.need
OPERANDS={"unsupported_signature","unresolved_stack","null_literal","static_field","method_result","constructed","unresolved_field","other_operand","unresolved_field_receiver","unresolved_field_declaring_type","this_field_chain"}
TEX={"Texture2D","Cubemap","Texture2DArray","Texture3D","RenderTexture"}

def history():
    managed.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47628140690.json").read_text());q=r["observation"];i=q["il"]
    need(r["run_id"]==47628140690 and r["job_id"]==146014240786 and r["head_sha"]=="3dc391cfad7ad6b86b4ade26b7395a54dc41755a" and r["conclusion"]=="success")
    need(q["managed_files_authenticated"]==152 and q["managed_bytes_authenticated"]==33511392 and q["managed_files_rehashed"] is True)
    need(i["methods_with_body"]==185632 and i["inputs_with_exact_static_setter_argument"]==i["exact_static_argument_global_texture_single_cctor_field"]==i["single_initializer_static_id_fields"]==5)
    return q

def parse_plan(raw,names):
    need(type(raw) is str and 0<len(raw)<=65536)
    out=[]
    for line in raw.splitlines():
        parts=[base64.b64decode(x,validate=True).decode("utf-8") for x in line.split("\t")]
        need(5<=len(parts)<=21 and all(len(x)<=512 and not any(ord(c)<32 for c in x) for x in parts))
        prop,assembly,namespace,cls,kind,*fields=parts
        need(prop in names and assembly and cls and kind in OPERANDS and len(fields)%2==0)
        need((kind=="this_field_chain" and 2<=len(fields)<=16) or (kind!="this_field_chain" and not fields))
        need(all(x for x in fields))
        out.append(dict(prop=prop,assembly=assembly,namespace=namespace,cls=cls,kind=kind,fields=list(zip(fields[::2],fields[1::2],strict=True))))
    need(len(out)==5 and {x["prop"] for x in out}==set(names))
    return out

def exact_script_identity(tree):
    if not isinstance(tree,dict):return None
    a,n,c=(tree.get(k) for k in ("m_AssemblyName","m_Namespace","m_ClassName"))
    if not all(type(x) is str for x in (a,n,c)) or not a or not c:return None
    if a.endswith(".dll"):a=a[:-4]
    return a,n,c

def field_candidate(body,fields,resolve,lookup,source_owner,script_identity):
    """Resolve only explicit serialized fields; never guess name variants.
    Intermediate pointer traversal is admitted only for a MonoBehaviour whose
    exact MonoScript full type matches the IL field type (not a derived guess).
    """
    d=body;owner=source_owner
    for i,(field,field_type) in enumerate(fields):
        if not isinstance(d,dict) or field not in d:return "field_absent",None
        v=d[field];last=i+1==len(fields)
        if not ownership.ptr(v):
            if last:return "terminal_not_pointer",None
            if not isinstance(v,dict):return "intermediate_not_object",None
            d=v;continue
        try:k=resolve(owner,v)
        except Exception:return "invalid_pointer",None
        if k is None:return "null_pointer",None
        obj,status=lookup(k)
        if obj is None:return status,None
        if last:
            typ=obj.type.name
            if typ not in TEX:return "terminal_nontexture",None
            allowed=field_type=="UnityEngine.Texture" or field_type=="UnityEngine."+typ
            return ("typed_"+typ,k) if allowed else ("terminal_type_mismatch",None)
        if obj.type.name!="MonoBehaviour":return "intermediate_type_unproved",None
        d,state=ownership.closure.safe_read(obj)
        if d is None:return "intermediate_"+state,None
        identity=script_identity(k[0],d)
        if identity is None or field_type!=((identity[1]+".") if identity[1] else "")+identity[2]:return "intermediate_script_type_unproved",None
        owner=k[0]
    return "unresolved",None

def scan(ctx,plan):
    g,chosen,chains,owner,paths,file=ctx;need(len(paths)==82 and owner in paths)
    externals={n:[x.path for x in file(n).externals] for n in sorted(paths)}
    def resolve(n,p):return resolve_pointer(n,externals[n],p)
    def lookup(k):
        if k[0] not in paths:return None,"owner_unavailable"
        obj=file(k[0]).objects.get(k[1])
        return (obj,"typed") if obj is not None else (None,"object_unavailable")
    cache={}
    def script_identity(n,d):
        p=d.get("m_Script")
        if not ownership.ptr(p):return None
        try:k=resolve(n,p)
        except Exception:return None
        if k is None:return None
        if k in cache:return cache[k]
        obj,state=lookup(k)
        if obj is None or obj.type.name!="MonoScript":cache[k]=None;return None
        data,state=ownership.closure.safe_read(obj)
        cache[k]=exact_script_identity(data)
        return cache[k]
    rows=[x for x in plan if x["kind"]=="this_field_chain"]
    by_type={}
    for row in rows:by_type.setdefault((row["assembly"],row["namespace"],row["cls"]),[]).append(row)
    all_components=0;decoded=0;script_admitted=0;matches=Counter();candidate={x["prop"]:[] for x in plan};scene_ids=set(g.table);scene_matches=0
    attempted=0
    for n in sorted(paths):
        for obj in file(n).objects.values():
            if obj.type.name!="MonoBehaviour":continue
            all_components+=1;need(all_components<=90000)
            size=getattr(obj,"byte_size",None)
            if type(size) is not int or not 0<size<=ownership.closure.MAX_BODY:continue
            attempted+=size;need(attempted<=192*1024**2)
            d,state=ownership.closure.safe_read(obj)
            if d is None:continue
            decoded+=1;identity=script_identity(n,d);script_admitted+=identity is not None
            if identity not in by_type:continue
            scene=n==owner and obj.path_id in scene_ids
            matches[identity]+=1;scene_matches+=scene
            for row in by_type[identity]:
                status,k=field_candidate(d,row["fields"],resolve,lookup,n,script_identity)
                candidate[row["prop"]].append((status,k,scene))
    need(all_components==76161 and decoded==76161)
    return candidate,dict(owner_count=len(paths),behaviour_headers=all_components,decoded_behaviours=decoded,script_identity_admitted=script_admitted,
        distinct_setter_caller_types=len(by_type),caller_types_with_serialized_instances=len(matches),
        caller_type_instances=sum(matches.values()),selected_scene_caller_type_instances=scene_matches,
        all_behaviour_headers_decoded=True,attempted_body_bytes=attempted)

def aggregate(plan,candidates,images):
    result={}
    for dimension in ("texture2D","textureCube"):
        expected="typed_Texture2D" if dimension=="texture2D" else "typed_Cubemap"
        group=Counter();states=Counter();operands=Counter()
        for p in plan:
            name=p["prop"]
            if images[name]!=dimension:continue
            group["image_inputs"]+=1;operands[p["kind"]]+=1
            rows=candidates[name];states.update(s for s,_,_ in rows)
            ids={k for s,k,_ in rows if s==expected and k is not None}
            group["inputs_with_matching_dimension_serialized_candidate"]+=bool(ids)
            group["inputs_with_unique_matching_dimension_candidate"]+=len(ids)==1
            group["inputs_with_multiple_matching_dimension_candidates"]+=len(ids)>1
            group["inputs_with_selected_scene_matching_candidate"]+=any(s==expected and scene for s,k,scene in rows)
        result[dimension]=dict(counts=group,operand_classes=operands,serialized_edge_states=states)
    return result

def invoke(a,names,paths,root):
    n=root/"names.txt";n.write_text("\n".join(sorted(names))+"\n")
    p=root/"operand-plan.tsv";p.touch(mode=0o600)
    r=subprocess.run(["mono",str(a.exe),str(n),str(p),*map(str,paths)],capture_output=True,text=True,timeout=300)
    need(r.returncode==0)
    core=[];operands={}
    for l in r.stdout.splitlines():
        if l.startswith("operand_"):
            k,sep,v=l.partition("=");need(sep=="=" and k[8:] in OPERANDS and k[8:] not in operands and re.fullmatch("[0-9]{1,3}",v));operands[k[8:]]=int(v)
        else:core.append(l)
    q=managed.parse("\n".join(core));plan=parse_plan(p.read_text(),names)
    need(sum(operands.values())==len(plan)==5 and operands==dict(Counter(x["kind"] for x in plan)))
    return q,plan,operands

def run(a,o):
    old=history();pair=ownership.pair;base=pair.prior.base;captured={};ctx={}
    original=base.illumination;route=pair.prior.route_census;combined=pair.compose.combined_pair
    with tempfile.TemporaryDirectory(prefix="wm01-operand-private-",dir=a.out.parent) as td:
        root=Path(td);o["phase"]="managed_authentication";paths,q=managed.acquire(a.manifest,root/"managed")
        need(len(paths)==old["managed_files_authenticated"] and q["original_bytes_verified"]==old["managed_bytes_authenticated"])
        def illumination(*args):
            r=original(*args);need(len(args)==6);ctx["args"]=args;return r
        def route_hook(tree):
            r=route(tree);need("args" in ctx)
            names=ownership.metadata_names(tree);need(len(names)==5)
            o["phase"]="managed_texture_operands"
            il,plan,operands=invoke(a,names,paths,root)
            need(il==old["il"])
            captured.update(plan=plan,names=names)
            o["operand_classes"]=operands
            o["phase"]="exact_serialized_caller_fields"
            captured["candidates"],o["scan"]=scan(ctx.pop("args"),plan)
            return r
        def combine(task,dirs,bound,root2,**kw):
            r=combined(task,dirs,bound,root2,**kw)
            if r["accepted"]:
                ref=read_reflection(root2/"pair-0000"/"frag.spv")
                images={x["name"]:x["type"] for x in ref.get("separate_images",[])}
                need(set(images)==captured["names"] and Counter(images.values())=={"texture2D":3,"textureCube":2})
                captured["images"]=images
            return r
        base.illumination=illumination;pair.prior.route_census=route_hook;pair.compose.combined_pair=combine
        try:proof={};pair.run(a,proof)
        finally:base.illumination=original;pair.prior.route_census=route;pair.compose.combined_pair=combined;ctx.clear()
        h=json.loads(Path("clients/WHITE_MESH/actual-47613308170.json").read_text())["observation"]
        need(all(proof[k]==h[k] for k in ("status","stage_census","pair_contract","offline_pair_census","source_owners_rehashed")))
        records=zip2.manifest(a.manifest.parent)
        need(all(zip2.fingerprint(p)==tuple(records[str(p.relative_to(root/"managed"/"Raft"))][1:]) for p in paths))
        o["candidate_groups"]=aggregate(captured["plan"],captured["candidates"],captured["images"])
    o.update(status="OBSERVED_SKYBOX_TEXTURE_OPERANDS",phase="complete",managed_files_rehashed=True,source_owners_rehashed=True,exact_original_pair_reproduced=True,
        actual_global_setter_verified=False,original_texture_argument_verified=False,original_texture_payload_verified=False,black_sky_root_cause_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_TEXTURE_OPERANDS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_script_identity(self):
        self.assertEqual(exact_script_identity(dict(m_AssemblyName="Test.dll",m_Namespace="A",m_ClassName="B")),("Test","A","B"))
        self.assertIsNone(exact_script_identity(dict(m_ClassName="B")))
    def test_exact_field_candidate(self):
        from types import SimpleNamespace as S
        d={"sky":{"m_FileID":0,"m_PathID":3}}
        resolve=lambda n,p:(n,p["m_PathID"])
        lookup=lambda k:(S(type=S(name="Cubemap")),"typed")
        self.assertEqual(field_candidate(d,[("sky","UnityEngine.Cubemap")],resolve,lookup,"a",None),("typed_Cubemap",("a",3)))
        self.assertEqual(field_candidate(d,[("Sky","UnityEngine.Cubemap")],resolve,lookup,"a",None),("field_absent",None))
        self.assertEqual(field_candidate(d,[("sky","UnityEngine.Texture2D")],resolve,lookup,"a",None),("terminal_type_mismatch",None))
    def test_parse_private_plan(self):
        names={"_A","_B","_C","_D","_E"}
        rows=["\t".join(base64.b64encode(x.encode()).decode() for x in (n,"Test","N","Class","this_field_chain","tex","UnityEngine.Texture2D")) for n in sorted(names)]
        self.assertEqual(len(parse_plan("\n".join(rows),names)),5)
        with self.assertRaises(ValueError):parse_plan(rows[0],names)
if __name__=="__main__":raise SystemExit(main())

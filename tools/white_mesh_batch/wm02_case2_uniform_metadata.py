"""Case2 selected constant-buffer metadata discriminator.

Count names and raw serialized index/reflect offset agreement without
guessing an alias, register encoding, effective override, or uploaded value.
All shader names, buffer/member names, values, offsets and private bytes
stay in the runner. Source-free tests are not actual shader evidence.
"""
import argparse,json,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm02_case2_binding_inventory as inventory
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from tools.white_mesh_batch.wm02_metadata_structure import compare_selected,blob_digest_census
from tools.white_mesh_batch.wm02_ubo_coordinate_candidates import coordinate_candidates

need=inventory.need;load=inventory.load;router=inventory.router
MAX=4096
STATUS="OBSERVED_WM02_CASE2_SELECTED_SERIALIZED_UNIFORM_METADATA"
PHASES=("inventory_history","inventory_exact_census","base_inventory","property_registry","saved_material_numeric","vertex_reflection_census","fragment_reflection_census","vertex_selected_tables","fragment_selected_tables","vertex_table_census","fragment_table_census","vertex_table_structure","fragment_table_structure")
class UniformAuditError(ValueError):
    def __init__(self,phase):
        if phase not in PHASES:raise ValueError("invalid_safe_phase")
        self.phase=phase
        super().__init__(phase)
def checked(phase,fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except UniformAuditError:raise
    except Exception:raise UniformAuditError(phase) from None

def history():
    inventory.actual_history()
    p=load(Path("clients/WHITE_MESH/actual-48378625191.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
        (48378625191,148578831206,"b5e69c23fc4ca3359ab8bd2ebeabe5bb32530b62","success",33,44))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16326986160 and p["artifact"]["sha256"]=="342d5dcad7321e5779e59e2ca04f2c448b94b6b526bdcdc5e3fabe5bc093f75e")
    need(q["case_index"]==2 and q["actual_selected_route_audited"] and q["exact_frames"]==48 and q["layer_off_on_frames_exact"] and q["baseline_white_positions"]==q["candidate_black_positions"]==440)
    z=q["selected_route_audit"];need(z["selected_pair_authenticated"] and z["fragment_exact_static_name_mapping"] and z["vertex_exact_static_name_mapping"])
    v,f=z["stages"];need([v["stage"],f["stage"]]==["Vertex","Fragment"])
    need(f["images"]["image_descriptors"]==7 and f["images"]["saved_slot_nonnull"]==f["images"]["saved_slot_null"]==2 and f["images"]["no_exact_saved_slot_name"]==3)
    need(v["uniforms"]["uniform_buffer_count"]==f["uniforms"]["uniform_buffer_count"]==7)
    need(v["uniforms"]["top_level_members"]==155 and f["uniforms"]["top_level_members"]==247)
    need(all(not z[k] for k in ("actual_gpu_descriptor_values_verified","actual_uniform_values_verified","black_root_cause_verified","original_runtime_parity_verified")))
    return z

def actual_history():
    old=history()
    p=load(Path("clients/WHITE_MESH/actual-48388819326.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
        (48388819326,148606608174,"9b058a696912113df0820541d6411c31f7e42d86","success",7,7))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16328336092)
    need(p["artifact"]["sha256"]=="ef47aac06f3b107ae9e4aa7ba1b1a5fbdb748f7af38893deba7ad081e5b6f269")
    need(q["status"]=="AUTHORED_WM02_CASE2_UNIFORM_METADATA_CONTROLS" and q["controls"]==7 and q["errors"]==q["failures"]==0)
    need(all(q[k] is False for k in ("actual_selected_metadata_audited","actual_uniform_values_verified","black_root_cause_verified","game_runtime","XAPK")))
    return old

def revised_history():
    old=actual_history()
    p=load(Path("clients/WHITE_MESH/actual-48390610826.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"],p["failed_step"])==
        (48390610826,148625349890,"c14279a38a922e1124bd04f451217ddd2971a73d","failure",31,51,25))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16332361809 and p["artifact"]["sha256"]=="10753f72bbbd752e62fa8e421e018309307bdb160c3f34c3e3f2ab57a2298fcd")
    need(q["status"]=="INCONCLUSIVE" and q["phase"]=="selected_route_private_audit" and q["failure_type"]=="ValueError")
    need(q["actual_guest_draw"] and q["actual_candidate_pair_observed"] and q["candidate_catalog_pair_matched"] and q["candidate_route"]["unique_projected_key"])
    need(q["historical_count_level_raster_exact"] and q["layer_off_on_frames_exact"] and q["exact_frames"]==48 and q["baseline_white_positions"]==q["candidate_black_positions"]==440)
    need(not q["actual_route_capture"] and not q["game_runtime"] and not q["white_mesh_repair_verified"])
    p=load(Path("clients/WHITE_MESH/actual-48398858310.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
        (48398858310,148642676964,"0bc14412929293d9b5f31ccfc5b612eb5bcd359e","success",7,9))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16332327177 and p["artifact"]["sha256"]=="845e7e313c233c9579ace466b9e085f6a6657bab287a2b6bc801a3deaffbfc43")
    need(q["status"]=="AUTHORED_WM02_CASE2_UNIFORM_METADATA_CONTROLS" and q["controls"]==9 and q["errors"]==q["failures"]==0)
    need(all(q[k] is False for k in ("actual_selected_metadata_audited","actual_uniform_values_verified","black_root_cause_verified","game_runtime","XAPK")))
    return old

def gate_inventory(current):
    old=checked("inventory_history",actual_history)
    checked("inventory_exact_census",need,current==old)
    return old

def audit(*args,**kwargs):
    checked("inventory_history",actual_history)
    return checked("base_inventory",inventory.audit,*args,**kwargs,uniform_audit=audit_selected)

def name(n):
    need(type(n) is str and 0<len(n)<=512 and not any(c in n for c in ("\0","\r","\n")))
    return n

def index(i):
    need(type(i) is int and 0<=i<=2*1024**2)
    return i

def raw_binding_index(i):
    # Serialized resource indices are not byte offsets. Preserve bounded
    # integer identity, including tagged encodings; no decode claim.
    need(type(i) is int and 0<=i<=0x7fffffff)
    return i

def array(x):
    need(type(x) is list and len(x)<=MAX)
    return x

def member(n,i,kind):
    need(kind in ("vector","matrix","struct"))
    return (name(n),index(i),kind)

def common_groups(common,registry):
    def resolve(r):
        i=r["m_NameIndex"];need(type(i) is int and i in registry);return name(registry[i])
    groups=[]
    for buf in array(common.get("m_ConstantBuffers",[])):
        members=[];nested=0
        for key,kind in (("m_VectorParams","vector"),("m_MatrixParams","matrix"),("m_StructParams","struct")):
            for row in array(buf.get(key,[])):
                members.append(member(resolve(row),row["m_Index"],kind))
                if kind=="struct":
                    nested+=sum(len(array(row.get(k,[]))) for k in ("m_VectorParams","m_MatrixParams"))
        groups.append(dict(name=resolve(buf),size=index(buf["m_Size"]),members=members,nested=nested,partial=buf.get("m_IsPartialCB") is True))
    # No inference of Vk binding coordinates from Unity's serialized raw index.
    bindings=[]
    for row in array(common.get("m_ConstantBufferBindings",[])):
        bindings.append((resolve(row),raw_binding_index(row["m_Index"])))
    return groups,bindings

def blob_groups(layout):
    groups=[]
    for g in array(layout["groups"]):
        # Empty group name is the serialized loose/global parameter group,
        # not an unnamed UBO that may be matched by position.
        n=g["name"];need(n=="" or name(n)==n)
        members=[member(x["name"],x["index"],"matrix" if x["matrix"] else "vector") for x in array(g["members"])]
        nested=0
        for x in array(g["structs"]):
            members.append(member(x["name"],x["index"],"struct"));nested+=len(array(x["members"]))
        groups.append(dict(name=n,size=index(g["used_size"]),members=members,nested=nested,partial=False))
    binds=[(name(r["name"]),raw_binding_index(r["index"])) for r in array(layout["resources"]) if r["kind"]==1]
    return groups,binds

def selected_tables(pas,lane,projected_key,names,entries,stage,*,blob_digests=None):
    need(stage in ("Vertex","Fragment"))
    need(blob_digests is None or (type(blob_digests) is list and not blob_digests))
    # Combined player tables may contain both modules. Keep their provenance
    # explicit rather than counting the same rows as independent stage tables.
    prog=pas["progVertex" if stage=="Vertex" else "progFragment"]
    rows=router.stage_variants(prog);fallback=not bool(rows)
    if fallback:
        prog=pas["progFragment" if stage=="Vertex" else "progVertex"]
        rows=router.stage_variants(prog)
    need(0<len(rows)<=240)
    registry=router.original_name_registry(pas["m_NameIndices"])
    common,bindings=common_groups(prog["m_CommonParameters"],registry)
    selected=[];indices=prog.get("m_ParameterBlobIndices",[])
    for bucket,ordinal,row in rows:
        raw_key=next(iter(router.base.lookup([(bucket,ordinal,row)],names,entries)))
        if router.strip.projected(lane,raw_key)!=frozenset(projected_key):continue
        extra=[];extra_binds=[];blob=False;digest=None
        if bucket is not None and indices:
            ix=indices[bucket][ordinal];need(type(ix) is int and 0<=ix<len(entries))
            private={};parsed_blob=parse_parameter_blob(entries[ix][1],private_layout=private)
            extra,extra_binds=blob_groups(private);blob=True;digest=parsed_blob["record_sha256"]
        elif row.get("m_Parameters"):
            raise ValueError("inline_parameter_schema")
        selected.append(dict(common=common,variant=extra,common_bindings=bindings,variant_bindings=extra_binds,blob_parsed=blob))
        if blob_digests is not None:blob_digests.append(digest)
    need(0<len(selected)<=240)
    return selected,fallback

def provenance(n,saved,declared,slots):
    if n in saved:return "saved_numeric_name"
    if n.endswith("_ST") and n[:-3] in slots:return "saved_texture_st_name"
    if n in declared:return "declared_property_not_saved_numeric"
    return "other_or_unresolved_name"

def census(ref,table,numeric,slots,declared):
    need(set(numeric)=={"float","int","color"})
    saved=set().union(*(set(v) for v in numeric.values()))
    slots={x["name"] for x in slots};need(all(name(n)==n for n in saved|slots|declared))
    groups=table["common"]+table["variant"];need(len(groups)<=2*MAX)
    def metadata(rows):
        c=Counter(provenance(n,saved,declared,slots) for g in rows for n,_,_ in g["members"])
        return dict(groups=len(rows),partial_groups=sum(g["partial"] for g in rows),
            top_level_records=sum(c.values()),nested_records=sum(g["nested"] for g in rows),
            member_name_classes=dict(c))
    types=ref.get("types",{});need(type(types) is dict and len(types)<=MAX)
    rows=array(ref.get("ubos",[]));need(len(rows)<=256)
    counts=Counter();coords=set()
    for b in rows:
        coord=(b["set"],b["binding"]);need(all(type(x) is int and x>=0 for x in coord) and coord not in coords);coords.add(coord)
        size=index(b["block_size"]);t=types[b["type"]]
        bn={x for x in (b.get("name"),t.get("name")) if type(x) is str and x}
        matches=[g for g in groups if g["name"] and g["name"] in bn]
        # A common row and variant row may overlap; dedup exact records only,
        # never silently select an effective override or equate by order.
        sizes={g["size"] for g in matches}
        if not matches:counts["buffer_name_unresolved"]+=1
        elif len(sizes)!=1:counts["buffer_size_ambiguous"]+=1
        elif sizes!={size}:counts["buffer_size_differs"]+=1
        else:counts["buffer_exact_name_size"]+=1
        for x in array(t["members"]):
            n=name(x["name"]);off=index(x["offset"])
            all_named={(g["name"],g["size"],i,k) for g in groups for m,i,k in g["members"] if n==m}
            local={(g["name"],g["size"],i,k) for g in matches for m,i,k in g["members"] if n==m}
            if not all_named:counts["member_name_absent_from_metadata"]+=1
            elif not local:counts["member_name_only_outside_matching_buffer"]+=1
            elif len(local)!=1 or len(sizes)!=1:counts["member_metadata_ambiguous"]+=1
            else:
                _,sz,raw,_=next(iter(local))
                if sz==size and raw==off:counts["member_name_buffer_size_raw_index_exact"]+=1
                else:counts["member_name_raw_index_or_size_differs"]+=1
    need(sum(v for k,v in counts.items() if k.startswith("buffer_"))==len(rows))
    need(sum(v for k,v in counts.items() if k.startswith("member_"))==sum(len(types[b["type"]]["members"]) for b in rows))
    return dict(common_metadata=metadata(table["common"]),variant_metadata=metadata(table["variant"]),
        common_raw_binding_records=len(table["common_bindings"]),variant_raw_binding_records=len(table["variant_bindings"]),
        variant_parameter_blob_parsed=table["blob_parsed"],reflection_counts=dict(counts),
        common_binding_index_above_offset_bound=sum(i>2*1024**2 for _,i in table["common_bindings"]),
        variant_binding_index_above_offset_bound=sum(i>2*1024**2 for _,i in table["variant_bindings"]),
        raw_index_equals_offset_not_calibrated_mapping=True,descriptor_coordinates_calibrated=False,effective_override_resolved=False)

def audit_selected(refs,packet,rp,parsed,entries,material,i,k,*,retained_structure=False):
    need(type(retained_structure) is bool)
    old=checked("inventory_history",history);need(packet["case_index"]==2 and len(refs)==2)
    def properties():
        props=array(parsed["m_PropInfo"]["m_Props"]);need(len(props)==16)
        declared={name(x["m_Name"]) for x in props};need(len(declared)==16)
        return declared
    declared=checked("property_registry",properties)
    lane=rp["lanes"][i];pas=parsed["m_SubShaders"][0]["m_Passes"][i]
    slots=packet["arms"][1]["materials"][0]["slots"];numeric=checked("saved_material_numeric",inventory.contract.numeric_values,material,exported=False)
    results=[]
    for j,stage in enumerate(("Vertex","Fragment")):
        ref=refs[j];prior=old["stages"][j]["uniforms"]
        checked(stage.lower()+"_reflection_census",lambda:need(inventory.uniform_census(ref,numeric,slots)==prior))
        blob_digests=[] if retained_structure else None
        tables,fallback=checked(stage.lower()+"_selected_tables",selected_tables,pas,lane,k,parsed["m_KeywordNames"],entries,stage,blob_digests=blob_digests)
        rows=[checked(stage.lower()+"_table_census",census,ref,t,numeric,slots,declared) for t in tables]
        row=dict(stage=stage,selected_metadata_tables=len(tables),opposite_stage_table_fallback=fallback,
            all_table_censuses_exact=all(x==rows[0] for x in rows),table_censuses=rows)
        if retained_structure:
            row["retained_structure"]=checked(stage.lower()+"_table_structure",compare_selected,tables)
            row["retained_structure"]["variant_blob_digest_census"]=checked(stage.lower()+"_table_structure",blob_digest_census,blob_digests)
            row["retained_structure"]["ubo_coordinate_hypothesis_censuses"]=[checked(stage.lower()+"_table_structure",coordinate_candidates,stage,ref,t) for t in tables]
        results.append(row)
    return dict(status=STATUS,selected_pair_authenticated=True,declared_property_rows=16,stages=results,
        original_source_numeric_metadata_compared=False,actual_gpu_descriptor_values_verified=False,
        actual_uniform_values_verified=False,black_root_cause_verified=False,game_runtime=False)

def audit_selected_with_structure(*args,**kwargs):
    return audit_selected(*args,**kwargs,retained_structure=True)

def audit_with_structure(*args,**kwargs):
    """Explicit opt-in; leave the historical default audit schema unchanged."""
    checked("inventory_history",actual_history)
    return checked("base_inventory",inventory.audit,*args,**kwargs,uniform_audit=audit_selected_with_structure)

class Controls(unittest.TestCase):
    def test_raw_binding_indices_not_byte_offsets(self):
        self.assertEqual(raw_binding_index(0x08000007),0x08000007)
        with self.assertRaises(ValueError):index(0x08000007)
        with self.assertRaises(ValueError):raw_binding_index(-1)
        with self.assertRaises(ValueError):raw_binding_index(0x80000000)
    def test_safe_failure_phase_only(self):
        def fail():raise ValueError("private source value")
        with self.assertRaises(UniformAuditError) as c:checked("vertex_selected_tables",fail)
        self.assertEqual(str(c.exception),"vertex_selected_tables")
        self.assertEqual(c.exception.phase,"vertex_selected_tables")
        with self.assertRaises(ValueError):UniformAuditError("private source value")
    def test_history(self):history()
    def fixture(self):
        common=dict(m_ConstantBuffers=[dict(m_NameIndex=0,m_Size=32,m_IsPartialCB=True,m_VectorParams=[dict(m_NameIndex=1,m_Index=16)],m_MatrixParams=[],m_StructParams=[])],
            m_ConstantBufferBindings=[dict(m_NameIndex=0,m_Index=7)])
        groups,binds=common_groups(common,{0:"Buf",1:"X"})
        table=dict(common=groups,variant=[],common_bindings=binds,variant_bindings=[],blob_parsed=False)
        ref=dict(ubos=[dict(set=0,binding=1,name="Buf",type="T",block_size=32)],types={"T":{"name":"Buf","members":[dict(name="X",offset=16),dict(name="Anonymous",offset=0)]}})
        return ref,table
    def test_exact_name_and_raw_index_not_gpu_values(self):
        r,t=self.fixture();q=census(r,t,dict(float={"X":1},int={},color={}),[],{"X"})
        self.assertEqual(q["reflection_counts"],{"buffer_exact_name_size":1,"member_name_buffer_size_raw_index_exact":1,"member_name_absent_from_metadata":1})
        self.assertEqual(q["common_metadata"]["member_name_classes"],{"saved_numeric_name":1})
        self.assertFalse(q["descriptor_coordinates_calibrated"]);self.assertFalse(q["effective_override_resolved"])
    def test_no_positional_alias(self):
        r,t=self.fixture();r["ubos"][0]["name"]="Other";r["types"]["T"]["name"]="Other"
        q=census(r,t,dict(float={},int={},color={}),[],{"X"})
        self.assertEqual(q["reflection_counts"]["buffer_name_unresolved"],1)
        self.assertEqual(q["reflection_counts"]["member_name_only_outside_matching_buffer"],1)
        self.assertEqual(q["common_metadata"]["member_name_classes"],{"declared_property_not_saved_numeric":1})
    def test_variant_conflict_not_override(self):
        r,t=self.fixture();t["variant"]=[dict(name="Buf",size=32,members=[("X",0,"vector")],nested=0,partial=False)]
        q=census(r,t,dict(float={},int={},color={}),[],set())
        self.assertEqual(q["reflection_counts"]["member_metadata_ambiguous"],1)
    def test_blob_and_struct_members_not_flattened(self):
        groups,binds=blob_groups(dict(groups=[dict(name="",used_size=0,members=[],structs=[]),dict(name="Buf",used_size=32,members=[dict(name="X",index=16,matrix=False)],structs=[dict(name="S",index=0,members=[{}])])],resources=[dict(name="Buf",index=2,kind=1)]))
        self.assertEqual(groups[1]["nested"],1);self.assertEqual(groups[1]["members"],[("X",16,"vector"),("S",0,"struct")]);self.assertEqual(binds,[("Buf",2)])
    def test_duplicate_reflection_coordinates_fail(self):
        r,t=self.fixture();r["ubos"].append(dict(r["ubos"][0]))
        with self.assertRaises(ValueError):census(r,t,dict(float={},int={},color={}),[],set())
    def test_invalid_name_registry_rejected(self):
        with self.assertRaises(ValueError):common_groups(dict(m_ConstantBuffers=[dict(m_NameIndex=42,m_Size=16)]),{0:"Buf"})

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=dict(status="AUTHORED_WM02_CASE2_UNIFORM_METADATA_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",
        controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_selected_metadata_audited=False,
        actual_uniform_values_verified=False,black_root_cause_verified=False,game_runtime=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_CASE2_UNIFORM_METADATA_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())

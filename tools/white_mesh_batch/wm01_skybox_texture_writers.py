"""Identify actual static stores to the five original skybox texture fields.
No original game code is executed. Producer and render-operation categories
are bounded diagnostics, not proof of runtime texture generation or contents.
"""
import argparse,contextlib,json,re,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_managed_setters as managed
from tools.white_mesh_batch import wm01_skybox_texture_operands as operands
need=managed.need
PRODUCERS={"unresolved","null","instance_field","static_field","argument","new_texture2d","new_cubemap","new_rendertexture","new_other_texture","other_constructor","temporary_rendertexture","resources_load","assetbundle_load","external_texture2d","material_gettexture","global_gettexture","method_result","cast","other"}
FLAGS={"excluded_flag","public_or_serialize_attribute","nonpublic_without_serialize_attribute"}
OPS={"blit","copy_texture","compute_dispatch","render_to_cubemap","texture_apply","cube_apply","rendertexture_create"}
EXACT={"distinct_leaf_fields","distinct_prefix_fields","leaf_definitions_found","prefix_definitions_found","leaf_address_load","prefix_address_load","leaf_store","prefix_store","leaf_same_this_receiver","leaf_other_or_unresolved_receiver","leaf_fields_with_store","prefix_fields_with_store","distinct_leaf_writer_methods","leaf_fields_with_multiple_producer_classes","inputs_with_leaf_store","measurement_complete"}
ALLOWED={"writer_"+k for k in EXACT}|{"writer_chain_depth_"+str(i) for i in range(1,9)}|{"writer_"+p+"_producer_"+k for p in ("leaf","prefix","inputs_with") for k in PRODUCERS}|{"writer_"+p+"_serialization_"+k for p in ("leaf","prefix") for k in FLAGS}|{"writer_method_cooccurrence_"+k for k in OPS}
# Inputs use a single underscore between "with" and "producer".
ALLOWED|={"writer_inputs_with_producer_"+k for k in PRODUCERS}
def history():
    q=operands.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47629096001.json").read_text());o=r["observation"]
    need(r["run_id"]==47629096001 and r["job_id"]==146017238442 and r["head_sha"]=="55a94eb9562de45ac7eb2c27ab5b9b1a8304965b" and r["conclusion"]=="success")
    need(o["operand_classes"]=={"this_field_chain":5} and o["scan"]["distinct_setter_caller_types"]==1 and o["scan"]["caller_type_instances"]==2)
    need(o["candidate_groups"]["texture2D"]["serialized_edge_states"]=={"field_absent":6} and o["candidate_groups"]["textureCube"]["serialized_edge_states"]=={"field_absent":4})
    need(o["source_owners_rehashed"] is True and o["managed_files_rehashed"] is True)
    return q,o
def parse(raw):
    core=[];rows={}
    for line in raw.splitlines():
        if not line.startswith(("writer_","operand_")):core.append(line);continue
        if line.startswith("operand_"):
            need(line=="operand_this_field_chain=5");continue
        k,s,v=line.partition("=");need(s=="=" and k in ALLOWED and k not in rows and re.fullmatch("[0-9]{1,9}",v));rows[k]=int(v)
    il=managed.parse("\n".join(core))
    need(rows.get("writer_measurement_complete")==1)
    need(sum(rows.get("writer_chain_depth_"+str(i),0) for i in range(1,9))==5)
    leaf=rows["writer_distinct_leaf_fields"];prefix=rows["writer_distinct_prefix_fields"]
    need(1<=leaf<=5 and 0<=prefix<=35)
    for kind,total in (("leaf",leaf),("prefix",prefix)):
        need(rows["writer_"+kind+"_definitions_found"]<=total)
        need(sum(rows.get("writer_"+kind+"_serialization_"+k,0) for k in FLAGS)==rows["writer_"+kind+"_definitions_found"])
        need(sum(rows.get("writer_"+kind+"_producer_"+k,0) for k in PRODUCERS)==rows.get("writer_"+kind+"_store",0))
        need(rows["writer_"+kind+"_fields_with_store"]<=total)
    need(rows.get("writer_leaf_same_this_receiver",0)+rows.get("writer_leaf_other_or_unresolved_receiver",0)==rows.get("writer_leaf_store",0))
    return il,rows
def run(a,o):
    old,prior=history();capture={};original=managed.invoke
    def invoke(exe,names,assemblies):
        p=names.parent/"private-plan.tsv";p.touch(mode=0o600)
        proc=subprocess.run(["mono",str(exe),str(names),str(p),*map(str,assemblies)],capture_output=True,text=True,timeout=360)
        need(proc.returncode==0)
        il,rows=parse(proc.stdout)
        plan=operands.parse_plan(p.read_text(),set(names.read_text().splitlines()))
        need(len(plan)==5 and all(x["kind"]=="this_field_chain" for x in plan))
        need(il==old["il"])
        capture.update(rows);return il
    managed.invoke=invoke
    try:managed.run(a,o)
    finally:managed.invoke=original
    need(o["status"]=="OBSERVED_SKYBOX_MANAGED_STATIC_SETTERS" and o["managed_files_authenticated"]==old["managed_files_authenticated"] and o["managed_bytes_authenticated"]==old["managed_bytes_authenticated"])
    need(capture.get("writer_measurement_complete")==1)
    o.update(status="OBSERVED_SKYBOX_TEXTURE_FIELD_WRITERS",writer_census=capture,actual_texture_contents_verified=False,actual_writer_execution_verified=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_TEXTURE_WRITERS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_TEXTURE_FIELD_WRITERS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_aggregate_whitelist(self):
        self.assertIn("writer_leaf_producer_new_rendertexture",ALLOWED)
        self.assertIn("writer_inputs_with_producer_method_result",ALLOWED)
        self.assertNotIn("writer_private_field_name",ALLOWED)
        with self.assertRaises(ValueError):parse("writer_private_field_name=1")
if __name__=="__main__":raise SystemExit(main())

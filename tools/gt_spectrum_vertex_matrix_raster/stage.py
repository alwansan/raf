"""Private exact source CB name/slot/extent join and authored matrix-only raster candidate."""
import argparse,hashlib,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.b09_stage_original_spectrum import _selected_original, _variant_key
from scripts.b09_translate_original_spectrum import validate_packet
from scripts.verify_targeted_lfs_compute_sources import EXPECTED,verify_sources
from scripts.b09_spectrum_topology_contract import OWNER
from scripts.w1_recover_depth_passes import stage_variants
from scripts.b25_foam_cb_namebridge import original_name_registry
from tools.gt_spectrum_vertex_clip_probe.stage import parse
from tools.gt_spectrum_raster_isolation.stage import generate
PASSES=(2,5)
BUILTIN_MATRICES={"unity_ObjectToWorld","unity_WorldToObject","unity_MatrixVP","unity_MatrixV",
    "unity_MatrixP","unity_MatrixInvV","unity_MatrixInvP","unity_MatrixInvVP",
    "glstate_matrix_projection","glstate_matrix_modelview0","glstate_matrix_mvp",
    "unity_MatrixMVP","unity_MatrixMV","unity_MatrixITMV","unity_MatrixTMV",
    "unity_CameraProjection","unity_CameraInvProjection","unity_WorldToCamera","unity_CameraToWorld"}
def req(ok,why):
    if not ok:raise ValueError(why)
def bind(common,registry,banks):
    buffers=common["m_ConstantBuffers"];bindings=common["m_ConstantBufferBindings"]
    req(isinstance(buffers,list) and isinstance(bindings,list) and 0<len(buffers)<=16 and len(buffers)==len(bindings),"source_buffers")
    byname={x["m_NameIndex"]:x for x in buffers}
    slots={x["m_Index"]:x["m_NameIndex"] for x in bindings}
    req(len(byname)==len(buffers)==len(slots) and set(byname)==set(slots.values()),"ambiguous_slot")
    result=[];seen=set()
    for b in banks:
        # SPIRV-Cross array identifier carries the source slot, not the remapped register annotation.
        source_slots=set()
        for m in b["members"]:
            match=re.fullmatch(r"(?:GT_PRIVATE_VS_)?cb(\d+)_0_m0",m["name"])
            req(match is not None,"unsupported_array_slot")
            source_slots.add(int(match.group(1)))
        req(len(source_slots)==1,"ambiguous_array_slot")
        slot=source_slots.pop();req(slot in slots and slot not in seen,"missing_source_slot");seen.add(slot)
        idx=slots[slot];req(idx in registry,"source_cb_name")
        source=byname[idx];size=source["m_Size"]
        req(type(size) is int and size>=b["count"]*16 and size<=65536,"source_extent")
        members=[];occupied=set()
        for kind,key,dim_key in (("matrix","m_MatrixParams","m_RowCount"),("vector","m_VectorParams","m_Dim")):
            for m in source[key]:
                name=registry[m["m_NameIndex"]];off=m["m_Index"];dim=m[dim_key];arr=m["m_ArraySize"];typ=m["m_Type"]
                req(type(off) is int and off>=0 and off%4==0 and type(dim) is int and 1<=dim<=4
                    and type(arr) is int and arr>=0 and type(typ) is int,"source_member_geometry")
                # Source numeric index is interpreted as byte offset only for this diagnostic.
                # Unsupported arrays/types are not assigned, and never become a guessed matrix.
                full=kind=="matrix" and dim==4 and arr==0 and typ==0 and off%16==0
                if full:
                    req(off+64<=size,"matrix_outside_source")
                    lane=set(range(off//16,off//16+4));req(not occupied&lane,"matrix_overlap");occupied|=lane
                if full and off+64<=b["count"]*16:
                    covered=any(mb["offset"]<=off//16 and off//16+4<=mb["offset"]+mb["count"] for mb in b["members"])
                    req(covered,"matrix_outside_translated_member")
                    members.append({"offset":off//16,"builtin":name in BUILTIN_MATRICES})
        result.append({"name":b["name"],"count":b["count"],"source_slot":slot,"source_size":size,"matrices":members,
            "source_member_count":len(source["m_VectorParams"])+len(source["m_MatrixParams"])})
    req(result and sum(len(b["matrices"]) for b in result)>0,"no_eligible_matrix")
    return result
def main():
    a=argparse.ArgumentParser()
    for n in ("project","states","source","packet","manifest","out"):a.add_argument("--"+n,type=Path,required=True)
    a.add_argument("--variant",type=int,choices=(0,1),required=True);a=a.parse_args()
    verify_sources(a.source,expected={OWNER:EXPECTED[OWNER]})
    _,_,tree,attest=_selected_original(a.source)
    req(attest["authenticated_variant_stage_programs"]==28,"source_auth")
    manifest=json.loads(a.manifest.read_text());validate_packet(a.packet,manifest)
    parsed=tree["m_ParsedForm"];passes=parsed["m_SubShaders"][0]["m_Passes"]
    src=a.project/"Assets/GTPrivateSpectrum.shader";raw=src.read_text()
    from scripts.gt_spectrum_private_stage_buffer_isolation import STAGE_BRANCH
    branches=list(STAGE_BRANCH.finditer(raw));req(len(branches)==7,"seven_passes")
    states={p:(a.states/f"source-pass-{p:02d}.state.txt").read_text() for p in PASSES}
    shaders=generate(raw,states)
    result=[];safe=[]
    for p in PASSES:
        prog=passes[p]["progVertex"];pair=manifest["stages"][p]["variant_pairs"][a.variant]["stages"]["1"]
        variants=[m for bucket,i,m in stage_variants(prog) if bucket==pair["bucket"] and i==pair["variant_index"]]
        req(len(variants)==1 and variants[0]["m_BlobIndex"]==pair["original_blob_index"],"exact_stage_variant")
        packet=a.packet/f"s00-p{p:02d}"/f"pair{a.variant:03d}-stage1.dxbc"
        req(hashlib.sha256(packet.read_bytes()).hexdigest()==pair["sha256"],"exact_dxbc")
        _,_,_,banks=parse(branches[p].group(2))
        rows=bind(prog["m_CommonParameters"],original_name_registry(passes[p]["m_NameIndices"]),banks)
        # Preserve the exact private source VS and exact render state. The earlier
        # source_source arm uses only a constant authored fragment.
        for arm in ("source_source","authored_source"):
            dest=a.project/"Assets"/f"Matrix-{p}-{arm}.shader"
            with dest.open("x") as f:f.write(shaders[p,arm])
        result.append({"pass":p,"banks":rows})
        safe.append({"pass":p,"bank_counts":[b["count"] for b in rows],"source_allocation_bytes":[b["source_size"] for b in rows],
            "eligible_matrix_counts":[len(b["matrices"]) for b in rows],
            "public_builtin_matrix_counts":[sum(m["builtin"] for m in b["matrices"]) for b in rows],
            "named_source_member_counts":[b["source_member_count"] for b in rows]})
    (a.project/"GTMatrixPrivate.json").write_text(json.dumps({"passes":result}))
    data={"status":"PRIVATE_SOURCE_MATRIX_LAYOUT_STAGED","variant":a.variant,"passes":safe,
        "source_dxbc_packet_authenticated":True,"source_slot_name_registry_joined":True,
        "source_matrix_offsets_diagnostic_interpretation_only":True,"authored_identity_values_only":True,
        "original_runtime_cb_binding_proven":False,"original_game_runtime_verified":False}
    a.out.write_text(json.dumps(data,sort_keys=True)+"\n");print("GT_MATRIX_STAGE_SAFE",json.dumps(data,sort_keys=True))
if __name__=="__main__":main()

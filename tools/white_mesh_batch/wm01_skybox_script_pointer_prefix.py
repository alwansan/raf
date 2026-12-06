"""Cross-check the exact metadata-derived prefix through all five skybox PPtrs.
Prefix evidence is deliberately separate from full script layout admission.
Never search raw bytes for PPtr-like values, execute managed code, or publish
private identities, values, source bytes or offsets of individual fields.
"""
import argparse,contextlib,json,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_script_binary_walk as walk
from tools.white_mesh_batch import wm01_skybox_script_typetree as prior
from tools.white_mesh_batch import wm01_skybox_texture_operands as operand

need=prior.need
def history():
    walk.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47633380178.json").read_text());q=r["observation"]
    need(r["run_id"]==47633380178 and r["job_id"]==146030844000 and r["head_sha"]=="c9257809a695a26b189d0084993feeb690b2f75f" and r["conclusion"]=="success")
    s=q["script_layout"];need(s["both_strict_full_body_roundtrip_exact"] is False and len(s["instances"])==2)
    need(sorted((x["bytes"],x["independent_walk"]["completed_children"],x["independent_walk"]["completed_target_fields"]) for x in s["instances"])==[(6552,35,5),(6604,103,5)])
    need(all(x["independent_walk"]["failure_reason"]=="count_budget" for x in s["instances"]))
    return q

def prefix_node(node,fields):
    from UnityPy.helpers.TypeTreeNode import TypeTreeNode
    children=list(node.m_Children);names=[x.m_Name for x in children]
    need(len(names)==len(set(names)) and set(fields)<=set(names))
    end=max(names.index(k) for k in fields)+1
    # Prefix ends at the last actual target field, not a guessed offset.
    need(end<len(children))
    return TypeTreeNode(node.m_Level,node.m_Type,node.m_Name,-1,node.m_Version,children[:end],m_MetaFlag=0)

def compare(raw,endian,node,fields,head,assetsfile=None):
    from UnityPy.helpers import TypeTreeHelper as T
    from UnityPy.streams import EndianBinaryReader,EndianBinaryWriter
    p=prefix_node(node,fields);w=walk.Walker(raw,endian)
    q=dict(prefix_children=len(p.m_Children),complete_body_bytes=len(raw),admission="prefix_unproved")
    try:
        d={n.m_Name:w.read(n,1) for n in p.m_Children}
    except walk.Stop as e:
        q.update(failure_reason=e.reason,failure_category=e.kind,consumed_bytes=w.pos);return None,q
    q.update(prefix_bytes=w.pos,remaining_bytes=len(raw)-w.pos,nonzero_alignment_bytes=w.nonzero_padding)
    if not 0<w.pos<len(raw):return None,q
    prefix=raw[:w.pos]
    try:
        strict=T.read_typetree(p,EndianBinaryReader(prefix,endian=endian),as_dict=True,byte_size=len(prefix),check_read=True,assetsfile=assetsfile)
        a=EndianBinaryWriter(endian=endian);T.write_typetree(d,p,a,assetsfile)
        b=EndianBinaryWriter(endian=endian);T.write_typetree(strict,p,b,assetsfile)
    except Exception as e:q.update(error=prior.safe_error(e));return None,q
    q.update(both_prefix_raw_roundtrips_exact=a.bytes==b.bytes==prefix,
        header_exact=all(k in head and d.get(k)==head[k]==strict.get(k) for k in head),
        target_pointer_values_agree=all(operand.ownership.ptr(d.get(k)) and d[k]==strict.get(k) for k in fields))
    if not all(q[k] for k in ("both_prefix_raw_roundtrips_exact","header_exact","target_pointer_values_agree")):return None,q
    q["admission"]="metadata_prefix_two_readers_roundtrip_exact"
    return d,q

def decode(obj,head,identity,fields,paths,generators):
    full,q=walk.decode(obj,head,identity,fields,paths,generators)
    # Prior gate remains independent; this lane expects its original failure.
    need(full is None and q["admission"]=="layout_unproved")
    a,n,c=identity;key=(obj.assets_file.unity_version,a);gen,load=generators[key]
    if gen is None:return None,q
    node=prior.graft(obj._get_typetree_node(),gen.get_nodes_up(a,n+"."+c if n else c),fields)
    partial,p=compare(obj.get_raw_data(),obj.reader.endian,node,fields,head,obj.assets_file)
    q["prefix"]=p
    # The scan's field_candidate validates types; aggregation below deliberately
    # does NOT promote these prefix-only candidates to the full-layout gate.
    return partial,q

def prefix_groups(plan,candidates,images):
    groups=operand.aggregate(plan,candidates,images)
    for dim in groups:
        typ="typed_Texture2D" if dim=="texture2D" else "typed_Cubemap"
        q=groups[dim]["counts"];q["inputs_with_two_agreeing_typed_prefix_candidates"]=0
        q["inputs_with_two_disagreeing_typed_prefix_candidates"]=0
        q["inputs_with_both_typed_prefix_candidates"]=0
        for p in plan:
            if images[p["prop"]]!=dim:continue
            rows=candidates[p["prop"]]
            need(len(rows)==2)
            if all(s==typ and k is not None for s,k,_ in rows):
                q["inputs_with_both_typed_prefix_candidates"]+=1
                q["inputs_with_two_agreeing_typed_prefix_candidates"]+=rows[0][1]==rows[1][1]
                q["inputs_with_two_disagreeing_typed_prefix_candidates"]+=rows[0][1]!=rows[1][1]
    return groups

def metadata(ctx,candidates):
    g,chosen,chains,owner,owners,file=ctx
    keys={k for rows in candidates.values() for s,k,_ in rows if k is not None and s in ("typed_Texture2D","typed_Cubemap")}
    need(len(keys)<=10)
    states=Counter();formats=Counter();dimensions=Counter();mips=Counter();stream=Counter()
    for n,pid in keys:
        if n not in owners:states["owner_unavailable"]+=1;continue
        obj=file(n).objects.get(pid)
        if obj is None or obj.type.name not in ("Texture2D","Cubemap"):states["type_unproved"]+=1;continue
        try:d=obj.read_typetree(check_read=True)
        except Exception:states["strict_read_failed"]+=1;continue
        w,h,fmt,mip=(d.get(k) for k in ("m_Width","m_Height","m_TextureFormat","m_MipCount"))
        if not all(type(v) is int for v in (w,h,fmt,mip)) or not (0<w<=32768 and 0<h<=32768 and 0<=fmt<=255 and 0<mip<=32):
            states["metadata_unproved"]+=1;continue
        states["strict_metadata_read"]+=1
        formats[str(fmt)]+=1;dimensions[str(w)+"x"+str(h)]+=1;mips[str(mip)]+=1
        sd=d.get("m_StreamData")
        if isinstance(sd,dict) and type(sd.get("size")) is int:stream["external" if sd["size"]>0 else "inline_or_empty"]+=1
        else:stream["unproved"]+=1
    return dict(distinct_prefix_candidate_assets=len(keys),states=dict(states),texture_format_enum_counts=dict(formats),
        dimension_counts=dict(dimensions),mip_count_counts=dict(mips),stream_descriptor_counts=dict(stream),
        payload_authenticated=False)

def run(a,o):
    history()
    old_decode=prior.decode;old_scan=prior.scan;old_aggregate=operand.aggregate
    def scan_hook(ctx,plan,paths,report):
        candidates,scan=old_scan(ctx,plan,paths,report)
        o["prefix_asset_metadata"]=metadata(ctx,candidates)
        return candidates,scan
    def aggregate_hook(plan,candidates,images):
        # Avoid recursive hook invocation and never pass prefix-only candidates
        # to the existing full-body candidate gate.
        operand.aggregate=old_aggregate
        try:o["prefix_candidate_groups"]=prefix_groups(plan,candidates,images)
        finally:operand.aggregate=aggregate_hook
        blocked={k:[("full_script_layout_unproved",None,scene) for _,_,scene in rows] for k,rows in candidates.items()}
        return old_aggregate(plan,blocked,images)
    prior.decode=decode;prior.scan=scan_hook;operand.aggregate=aggregate_hook
    try:prior.run(a,o)
    finally:prior.decode=old_decode;prior.scan=old_scan;operand.aggregate=old_aggregate
    need(o["status"]=="OBSERVED_SKYBOX_SCRIPT_LAYOUT" and not o["script_layout"]["both_strict_full_body_roundtrip_exact"])
    need("prefix_candidate_groups" in o and "prefix_asset_metadata" in o)
    o.update(status="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX",full_script_layout_verified=False,prefix_only_diagnostic=True,original_texture_ownership_verified=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_SCRIPT_POINTER_PREFIX "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_prefix_ignores_unproved_suffix(self):
        node=walk.Controls().fixture();raw=struct.pack("<B3xi4siqiff",1,4,b"Test",2,42,2,1.5,2.5)
        d,q=compare(raw,"<",node,{"tex"},{"enabled":True,"name":"Test"})
        self.assertEqual(q["admission"],"metadata_prefix_two_readers_roundtrip_exact")
        self.assertEqual(q["remaining_bytes"],12);self.assertEqual(d["tex"],{"m_FileID":2,"m_PathID":42});self.assertNotIn("values",d)
        d,q=compare(raw,"<",node,{"tex"},{"enabled":False,"name":"Test"})
        self.assertIsNone(d);self.assertFalse(q["header_exact"])
    def test_nonzero_padding_rejected(self):
        node=walk.Controls().fixture();raw=struct.pack("<B3si4siqiff",1,b"abc",4,b"Test",2,42,2,1.5,2.5)
        d,q=compare(raw,"<",node,{"tex"},{"enabled":True,"name":"Test"})
        self.assertIsNone(d);self.assertFalse(q["both_prefix_raw_roundtrips_exact"])
    def test_two_instance_identity_agreement(self):
        p=[dict(prop="a",kind="this_field_chain"),dict(prop="b",kind="this_field_chain")]
        k=("owner",3);l=("owner",4)
        c={"a":[("typed_Texture2D",k,False),("typed_Texture2D",k,False)],"b":[("typed_Cubemap",k,False),("typed_Cubemap",l,False)]}
        q=prefix_groups(p,c,{"a":"texture2D","b":"textureCube"})
        self.assertEqual(q["texture2D"]["counts"]["inputs_with_two_agreeing_typed_prefix_candidates"],1)
        self.assertEqual(q["textureCube"]["counts"]["inputs_with_two_disagreeing_typed_prefix_candidates"],1)
if __name__=="__main__":raise SystemExit(main())

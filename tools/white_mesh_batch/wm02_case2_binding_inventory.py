"""Static material/resource inventory for the actual case2 selected Vulkan pair.
No material values, names, coordinates, shader bytes, or private digests are
published. Exact static name/metadata closure does not prove GPU upload.
"""
import argparse,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm02_case2_black_route as black
from tools.white_mesh_batch import wm02_guest_route_transport as route
from tools.white_mesh_batch import wm02_active_bundle_aba_contract as contract
from tools.white_mesh_batch import wm02_route_capture_contract as routes
from scripts.t3_spirv_interface_name_drift import read_reflection

need=black.need;load=black.load;sha=route.sha
router=route.aba.router;cal=router.cal;tagged=router.tagged

def history():
    black.actual_history()
    p=load(Path("clients/WHITE_MESH/actual-48359109523.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48359109523,148500408284,"f5ddd273b535fc28df847920c3af7bd3d27369e0","success",33,39))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and q["status"]==route.STATUS)
    need(q["case_index"]==2 and q["marked_view"]==1 and q["actual_route_capture"] and q["actual_candidate_pair_observed"])
    need(q["candidate_catalog_pair_matched"] and q["candidate_route"]["unique_projected_key"])
    need(q["historical_count_level_raster_exact"] and q["historical_white_to_black_reproduced"] and q["baseline_white_positions"]==q["candidate_black_positions"]==440)
    need(q["layer_off_on_frames_exact"] and q["exact_frames"]==48 and not q["original_engine_selection_verified"] and not q["game_runtime"])
    return q

def actual_history():
    q=history()
    p=load(Path("clients/WHITE_MESH/actual-48366816643.json"));v=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48366816643,148527902145,"98eff5ec4f31138523c8fe75199fdc9aca146605","success",7,5))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16314168818)
    need(p["artifact"]["sha256"]=="9d51c0f80acfd189002c0c29070004f8c5def647fb84f2a4aded1ebf543bdb90")
    need(v["status"]=="AUTHORED_WM02_CASE2_BINDING_INVENTORY_CONTROLS" and v["controls"]==5 and v["errors"]==v["failures"]==0)
    need(all(v[k] is False for k in ("actual_selected_route_audited","actual_gpu_descriptor_values_verified","actual_uniform_values_verified","black_root_cause_verified","game_runtime","white_mesh_repair_verified","XAPK")))
    return q

def unique_route(rp,actual,pair):
    specs,rev=routes.reverse_index(rp,actual);keys=rev.get(tuple(pair),[])
    need(len(keys)==1)
    i,k=keys[0];lane=rp["lanes"][i];v=[v for v in lane["variants"] if tuple(sorted(v["keywords"]))==k]
    need(len(v)==1)
    return i,k,v[0]["modules"]

def fragment_names(tables,module,expected):
    """Join via the calibrated tagged metadata coordinate, never raw order."""
    need(type(tables) is list and 1<=len(tables)<=240)
    actual=cal.descriptors(module,"separate_images");original=cal.descriptors(expected,"separate_images")
    by_name={v["name"]:v for v in original.values()}
    need(len(by_name)==len(original) and all(type(n) is str and n for n in by_name))
    mappings=[]
    for table in tables:
        m={}
        for idx,(name,_) in table.items():
            coord=tagged.decode(idx)
            need(coord is not None and coord not in m and type(name) is str and name in by_name)
            m[coord]=name
        need(set(m)==set(actual) and set(m.values())==set(by_name) and len(set(m.values()))==len(m))
        for coord,name in m.items():
            a,b=actual[coord],by_name[name]
            need((a["type"],a["array"])==(b["type"],b["array"]))
        mappings.append(m)
    need(all(m==mappings[0] for m in mappings))
    return mappings[0]

def vertex_names(module,expected):
    a=cal.descriptors(module,"separate_images");b=cal.descriptors(expected,"separate_images")
    def sig(rows):
        out={v["name"]:(v["type"],tuple(v["array"])) for v in rows.values()}
        need(len(out)==len(rows) and all(type(k) is str and k for k in out));return out
    need(sig(a)==sig(b))
    return {k:v["name"] for k,v in a.items()}

def image_census(mapping,slots):
    need(len(slots)==5 and len({x["name"] for x in slots})==5)
    by_name={x["name"]:x["texture"] for x in slots}
    need(all(type(x) is int and -1<=x<5 for x in by_name.values()))
    names=set(mapping.values());need(len(names)==len(mapping))
    bound={n for n in names if n in by_name and by_name[n]>=0}
    null={n for n in names if n in by_name and by_name[n]==-1}
    unknown=names-set(by_name)
    return dict(image_descriptors=len(mapping),saved_slot_nonnull=len(bound),saved_slot_null=len(null),
        no_exact_saved_slot_name=len(unknown),all_saved_nonnull_slots_referenced=len(bound)==sum(x>=0 for x in by_name.values()),
        statically_required_null_slots=bool(null),actual_bound_descriptors_verified=False)

def access_census(sig,mapping,slots):
    by_name={x["name"]:x["texture"] for x in slots}
    def label(c):
        k=tuple(c);need(k in mapping)
        n=mapping[k];return "saved_nonnull" if n in by_name and by_name[n]>=0 else "saved_null" if n in by_name else "not_saved_exact_name"
    s=sig["sampled_pairs"];d=sig["image_accesses"]
    need(s["total"]==len(s["pairs"])+s["unknown"] and d["total"]==len(d["rows"])+d["unknown"])
    return dict(sampled_image_edges=dict(Counter(label(x[0]) for x in s["pairs"])),
        direct_image_ops=dict(Counter(label(x[1]) for x in d["rows"])),unknown_sampled_edges=s["unknown"],unknown_direct_ops=d["unknown"],
        static_edges_not_executed_path_proof=True)

def uniform_census(reflection,numeric,slots):
    need(set(numeric)=={"float","int","color"})
    names=set().union(*(set(x) for x in numeric.values()))
    need(all(type(n) is str and n for n in names))
    tex={s["name"] for s in slots};types=reflection.get("types",{});rows=reflection.get("ubos",[])
    need(type(types) is dict and type(rows) is list and len(rows)<=256)
    counts=Counter();coords=set()
    for b in rows:
        c=(b["set"],b["binding"]);need(all(type(x) is int and x>=0 for x in c) and c not in coords);coords.add(c)
        need(type(b.get("block_size")) is int and 0<=b["block_size"]<=2*1024**2)
        typ=types[b["type"]];m=typ["members"];need(type(m) is list and len(m)<=4096)
        for x in m:
            n=x.get("name");need(type(n) is str and n)
            if n in names:counts["exact_saved_numeric_name"]+=1
            elif n.endswith("_ST") and n[:-3] in tex:counts["texture_st_conventional_name"]+=1
            else:counts["other_or_unresolved_name"]+=1
    return dict(uniform_buffer_count=len(rows),top_level_members=sum(counts.values()),member_name_classes=dict(counts),
        nested_member_mapping_verified=False,shader_property_default_values_verified=False,actual_uploaded_numeric_values_verified=False)

def audit(packet,rp,actual,rows,files,parsed,entries,material,*,uniform_audit=None,texture_default_audit=None):
    need(texture_default_audit is None or (callable(texture_default_audit) and uniform_audit is not None))
    history();need(packet["case_index"]==2)
    need([len(rows[m]) for m in ("a0","b0","a1")]==[1,1,1])
    pair=rows["b0"][0];i,k,original=unique_route(rp,actual,pair)
    matches=[]
    for filename,raw in files.items():
        if not filename.startswith("b0-") or not filename.endswith(".json"):continue
        q=json.loads(raw);stem=filename[:-5]
        if q["kind"]=="draw_indexed" and q["count"]==packet["index_count"] and q["instances"]==1:
            v,f=files[stem+".vert.spv"],files[stem+".frag.spv"]
            need((sha(v),sha(f))==tuple(pair));matches.append((v,f))
    need(len(matches)==1)
    with tempfile.TemporaryDirectory(prefix="wm02-case2-private-reflect-") as d:
        sig=[];ref=[]
        for j,raw in enumerate(matches[0]):
            p=Path(d)/f"stage-{j}.spv";p.write_bytes(raw);ref.append(read_reflection(p));sig.append(router.isolated.signature(p))
    lane=rp["lanes"][i];pas=parsed["m_SubShaders"][0]["m_Passes"][i]
    tables=router.tables_by_key(pas,parsed["m_KeywordNames"],entries)
    selected=[t for key,ts in tables.items() if router.strip.projected(lane,key)==frozenset(k) for t in ts]
    need(bool(selected))
    vm=vertex_names(sig[0],original["0"]);fm=fragment_names(selected,sig[1],original["4"])
    slots=packet["arms"][1]["materials"][0]["slots"];need(sum(x["texture"]>=0 for x in slots)==2)
    numeric=contract.numeric_values(material,exported=False)
    stages=[]
    for j,m in enumerate((vm,fm)):
        stages.append(dict(stage="Vertex" if j==0 else "Fragment",images=image_census(m,slots),
            operations=access_census(sig[j],m,slots),uniforms=uniform_census(ref[j],numeric,slots)))
    result=dict(status="OBSERVED_WM02_CASE2_STATIC_SELECTED_BINDING_INVENTORY",selected_pair_authenticated=True,
        fragment_metadata_tables=len(selected),fragment_exact_static_name_mapping=True,vertex_exact_static_name_mapping=True,
        saved_slots=5,saved_nonnull_slots=2,saved_null_slots=3,stages=stages,actual_gpu_descriptor_values_verified=False,
        actual_uniform_values_verified=False,black_root_cause_verified=False,original_runtime_parity_verified=False)
    if uniform_audit is not None:
        from tools.white_mesh_batch import wm02_case2_uniform_metadata as metadata
        metadata.gate_inventory(result)
        q=uniform_audit(ref,packet,rp,parsed,entries,material,i,k)
        need(q["status"]==metadata.STATUS and q["selected_pair_authenticated"])
        need(q["declared_property_rows"]==16 and [x["stage"] for x in q["stages"]]==["Vertex","Fragment"])
        need(all(q[k] is False for k in ("actual_gpu_descriptor_values_verified","actual_uniform_values_verified","black_root_cause_verified","game_runtime","original_source_numeric_metadata_compared")))
        if texture_default_audit is not None:
            try:
                t=texture_default_audit(packet,rp,parsed,fm,sig[1],slots)
                need(t["property_rows_exact"] is True and t["declared_texture_rows"]==5)
                need(all(t[k] is False for k in ("actual_default_texture_values_verified","actual_gpu_descriptor_values_verified","black_root_cause_verified","game_runtime")))
                q["texture_default_audit"]=dict(t,measurement_complete=True)
            except (ValueError,KeyError,TypeError,IndexError,OverflowError):
                q["texture_default_audit"]=dict(measurement_complete=False,actual_default_texture_values_verified=False,actual_gpu_descriptor_values_verified=False,black_root_cause_verified=False,game_runtime=False)
            from tools.white_mesh_batch import wm02_case2_sample_consumption as sample_consumption
            q["sample_consumption_audit"]=sample_consumption.optional_census(matches[0][1],fm,slots,sig[1]["sampled_pairs"])
        result["uniform_metadata_audit"]=q
    return result

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        def desc(n,b):return dict(kind="separate_images",name=n,type="texture2D",array=[],set=0,binding=b)
        original=dict(descriptors=[desc("A",4),desc("B",7)])
        actual=dict(descriptors=[desc("compiled_0",1),desc("compiled_1",2)])
        table={0x08000001:("B",-1),0x08000002:("A",-1)}
        slots=[dict(name=n,texture=i) for n,i in (("A",0),("B",-1),("C",1),("D",-1),("E",-1))]
        return original,actual,table,slots
    def test_metadata_join_not_order(self):
        o,a,t,s=self.fixture();m=fragment_names([t,dict(reversed(list(t.items())))],a,o)
        self.assertEqual(m,{(0,1):"B",(0,2):"A"})
        q=image_census(m,s);self.assertEqual((q["saved_slot_nonnull"],q["saved_slot_null"]),(1,1))
        self.assertFalse(q["actual_bound_descriptors_verified"]);self.assertTrue(q["statically_required_null_slots"])
    def test_duplicate_and_missing_metadata(self):
        o,a,t,s=self.fixture()
        with self.assertRaises(ValueError):fragment_names([{0x08000001:("B",-1)}],a,o)
        with self.assertRaises(ValueError):fragment_names([t,{0x08000001:("A",-1),0x08000002:("B",-1)}],a,o)
    def test_static_access_not_runtime(self):
        o,a,t,s=self.fixture();m=fragment_names([t],a,o)
        v=dict(sampled_pairs=dict(total=2,unknown=0,pairs=[[[0,1],[0,5]],[[0,2],[0,5]]]),image_accesses=dict(total=1,unknown=0,rows=[["fetch",[0,1]]]))
        q=access_census(v,m,s);self.assertEqual(q["sampled_image_edges"],{"saved_null":1,"saved_nonnull":1})
        self.assertTrue(q["static_edges_not_executed_path_proof"])
    def test_uniform_name_classes_only(self):
        _,_,_,s=self.fixture();r=dict(ubos=[dict(set=0,binding=4,type="T",block_size=48)],types={"T":{"members":[{"name":"F"},{"name":"A_ST"},{"name":"Other"}]}})
        q=uniform_census(r,dict(float={"F":1},int={},color={}),s)
        self.assertEqual(q["member_name_classes"],{"exact_saved_numeric_name":1,"texture_st_conventional_name":1,"other_or_unresolved_name":1})
        self.assertFalse(q["actual_uploaded_numeric_values_verified"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=dict(status="AUTHORED_WM02_CASE2_BINDING_INVENTORY_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",
        controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_selected_route_audited=False,actual_gpu_descriptor_values_verified=False,
        actual_uniform_values_verified=False,black_root_cause_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_CASE2_BINDING_INVENTORY_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())

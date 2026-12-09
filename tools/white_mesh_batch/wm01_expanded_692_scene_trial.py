"""Expanded 692-key diagnostic trial for all three verified chromatic sample scenes.
Private, original-derived reduced scenes only; no installation in production.
"""
import argparse,json,unittest
from pathlib import Path
from collections import defaultdict
from tools.white_mesh_batch import wm01_new_saved_set_chromatic_scene_readiness as chromatic
from tools.white_mesh_batch import wm01_expanded_692_unity as full
from tools.white_mesh_batch import wm01_new_material_shader_transaction as aba
from tools.white_mesh_batch import wm01_two_material_breadth as breadth
from tools.white_mesh_batch import wm01_new_material_normal_layout_gate as normal

tx=aba.tx;need=aba.need;load=aba.load;sha=aba.sha;ROOT=aba.ROOT;P=full.P
STATUS="OBSERVED_WM01_EXPANDED_692_SCENE_ABA"
SOURCE="PREPARED_WM01_EXPANDED_692_CHROMATIC_SCENES"

def history():
    chromatic.history();full.history();breadth.history()
    p=load(Path("clients/WHITE_MESH/actual-48229062342.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48229062342,148047968537,"36f8214f1ad7c141c6c10838704b8246c2af0663","success",80,21))
    need(q["status"]=="OBSERVED_WM01_EXPANDED_692_UNITY_IMPORT" and q["candidate_bundle_verified"] and q["decoded_pairs"]==q["source_named_graph_exact_pairs"]==q["source_compatible_pairs"]==692 and q["diagnostic_exact_io_pairs"]==168 and q["original_exact_io_pairs"]==484)
    p=load(Path("clients/WHITE_MESH/actual-48230276635.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48230276635,148052076252,"db1f86532c9017ab90b103f0ae70b8b4f3765790","success",74,16))
    need(q["status"]==chromatic.STATUS and q["source_rehash_gate_passed"] and q["untested_both_exports_unchanged"])
    need((q["new_set_chromatic_ready_materials"],q["new_set_chromatic_ready_candidates"],q["new_set_chromatic_ready_source_slots"])==(1,3,163))
    need([r["strict_ready_candidates"] for r in q["new_set_color_ranked_samples"]]==[0,0,0,3])
    need(q["new_set_color_ranked_samples"][3]["color_screen"]["chromatic_per_mille"]==592)

def capture(source,project,w,key,ordered,rows,selected,private):
    scope=chromatic.high.ready.scope;ready=chromatic.high.ready;baseline=aba.baseline
    need(len(ordered)==4 and len(rows)==4 and rows[3]["source_slots"]==163 and rows[3]["color_screen"]["chromatic_per_mille"]==592)
    need(len(selected)==3 and all(i==3 and mk==ordered[3] for i,mk,_ in selected))
    mk=ordered[3];run=load(tx.ROOT/"plan.json")["run_id"];snap=tx.transfer.inventory(project);idx=tx.transfer.meta_index(project,*snap);occupied=set(idx);fresh=set()
    need(not ROOT.exists());ROOT.mkdir(mode=0o700);payload=ROOT/"payload";payload.mkdir(mode=0o700)
    files={};scenes=[];textures={};m=None
    def add(rel,raw):
        dst=payload/rel;need(not dst.exists() and rel not in files);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw);files[rel]=sha(raw)
    for j,(_,_,packet) in enumerate(selected):
        q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr=packet
        need(ready.packet_ready(q,"signed_zero_only") and baseline.zero_only(ready.hierarchy.classify(orig,h,c)))
        need(len(matptr)==1 and mk in matptr)
        fid,g,_=matptr[mk];need(fid==2100000 and g in ix)
        if m is None:
            path=ix[g][0];rel=scope.scene.stage.copy_asset(project,payload,path,g,files)
            raw_mat=path.read_bytes();n,typed=tx.selective.material_body(raw_mat);need(n==fid)
            slots=scope.scene.stage.slot_packet(typed,g);need(len(slots)==9)
            nonnull=[x for x in slots if x["file_id"]];need(1<=len(nonnull)<=8 and len({x["guid"] for x in nonnull})==len(nonnull))
            shader=typed["m_Shader"];sp=(shader["fileID"],shader["guid"],str(shader["type"]))
            src=source.resolve(mk[0],source.obj(mk,"Material").read_typetree(check_read=False)["m_Shader"]);need(src==key)
            tr=tx.join.inspect_targets(w,{(48,*src)})[(48,*src)];need(tr[0]["classification"]=="engine_redirect" and tuple(tr[1])==sp)
            for x in nonnull:
                tg=x["guid"];need(x["file_id"]==2800000 and tg in idx and not idx[tg][1] and tg not in textures)
                pp=tx.transfer.path(project,idx[tg][0]);need(pp.suffix.lower()==".png")
                tp=scope.scene.stage.copy_asset(project,payload,pp,tg,files)
                textures[tg]=dict(path=tp,guid=tg,file_id=2800000,address=f"wm01_fifth_tex_{len(textures)}")
            kw=sorted(scope.graph.keywords(typed))
            m=dict(path=rel,guid=g,file_id=fid,address="wm01_fifth_material",sha256=sha(raw_mat),shader_file_id=sp[0],shader_guid=sp[1],shader_type=sp[2],source_shader=list(src),source_shader_sha256=sha(source.obj(src,"Shader").get_raw_data()),keywords=kw,slots=slots)
        else:need((m["file_id"],m["guid"])==(fid,g))
        mesh=scope.scene.stage.copy_asset(project,payload,ix[mm[0]][0],mm[0],files)
        geometry=aba.geo.export_geometry(payload/mesh,mm[1]);need(len(geometry)==10 and geometry["vertex_count"]==q["source_vertices"] and len(geometry["submesh_ranges"])==1)
        sg=sha(("wm01-expanded-692-scene:"+run+":"+str(j)+":"+rr[0]+":"+str(rr[1])).encode())[:32]
        need(sg not in occupied|fresh|set(baseline.RESERVED_META_GUIDS));fresh.add(sg)
        rel=f"Assets/Wm01ExpandedScene{j}.unity";need(rel not in snap[0] and rel+".meta" not in snap[0])
        add(rel,raw);add(rel+".meta",("fileFormatVersion: 2\nguid: "+sg+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())
        world=scope.hier.draw.world([(True,"",v) for v in orig["chain"]])
        scenes.append(dict(case_index=j,scene=rel,scene_guid=sg,renderer_id=rr[1],filter_id=ff[1],go_id=ego[1],layer=orig["layer"],chain=baseline.prior.chain_spec([(True,v) for v in orig["chain"]]),world=world,mesh=dict(path=mesh,guid=mm[0],file_id=mm[1]),vertex_count=geometry["vertex_count"],index_count=geometry["submesh_ranges"][0][1],retained_documents=q["reduced_document_count"]))
    need(len(scenes)==len(fresh)==3 and m is not None and len(files)<=64 and sum((payload/x).stat().st_size for x in files)<=512*1024**2)
    data=dict(run_id=run,export_instance=w["export_instance"],expanded_692_trial=True,files=[dict(path=k,sha256=v) for k,v in sorted(files.items())],material=m,textures=list(textures.values()),scenes=scenes)
    (ROOT/"input.json").write_text(json.dumps(data,sort_keys=True)+"\n")
    need(tx.transfer.inventory(project)==snap)
    private.update(mk=mk,key=key,occupied=occupied|fresh|set(baseline.RESERVED_META_GUIDS),paths={k.casefold() for k in (*snap[0],*snap[1])},data=data)

def stage():
    history();private={};built={}
    def ready(*args):chromatic.observe(*args,ready_hook=lambda *p:capture(*p,private))
    def programs(parsed,table,distinct,matches,hits,details,names,flags,passes,rows,projection,progress):
        need(private and private["mk"] in matches and tuple(private["data"]["material"]["keywords"])==matches[private["mk"]])
        m=private["data"]["material"];src=details["source"];key=private["key"]
        need(sha(src.obj(key,"Shader").get_raw_data())==m["source_shader_sha256"])
        plan=defaultdict(set);members=[]
        def collect(pi,mk,vk,fk):plan[pi].add((vk,fk));members.append((pi,mk,vk,fk))
        q=full.expansion.prior.gaps.inspect(matches,hits,details,names,flags,passes,rows,projection,progress,witness_hook=collect)
        need(len(members)==len(set(members))==160 and [len(plan.get(i,())) for i in range(7)]==full.EXTRA)
        known=details["known_ordered"];need(len(known)==5 and all(r[1]==key for r in known))
        saved=[frozenset(i for i,n in enumerate(names) if n in known[j][2]) for j in (0,4)]
        progress["phase"]="prepare_same_source_expanded_692_candidate"
        full.prepare(parsed,table,distinct,rows,saved,built,plan)
        candidate=load(P/"input.json");candidate["run_id"]=private["data"]["run_id"];(P/"input.json").write_text(json.dumps(candidate,sort_keys=True)+"\n")
        raw=(P/"candidate.shader").read_bytes();need(sha(raw)==candidate["sha256"])
        aba.route.route_specs(candidate,full.COUNTS,full.ADDED)
        guid=sha(("wm01-expanded-692-aba:"+m["source_shader_sha256"]+":"+sha(raw)).encode())[:32];rel="Assets/Wm01ExpandedRecovered.shader"
        need(guid not in private["occupied"] and rel.casefold() not in private["paths"] and (rel+".meta").casefold() not in private["paths"])
        need(guid.encode() not in (ROOT/"payload"/m["path"]).read_bytes().lower())
        (ROOT/"candidate-binding-private.json").write_text(json.dumps(dict(run_id=candidate["run_id"],source=dict(owner=key[0],path_id=key[1],raw_sha256=m["source_shader_sha256"]),candidate_sha256=sha(raw),scene_input_sha256=sha((ROOT/"input.json").read_bytes()),guid=guid,path=rel,namespace_screened=True),sort_keys=True)+"\n")
    def finalize(a,o):
        d=private["data"];need(d["run_id"]==a.run_id and built["full_candidate_keys"]==692 and o["new_set_chromatic_ready_candidates"]==3)
        f=dict(built,status="PREPARED_WM01_EXPANDED_692_UNITY_IMPORT",phase="complete",run_id=a.run_id,source_rehash_gate_passed=True)
        a.out.with_name("full-stage.json").write_text(json.dumps(f,sort_keys=True)+"\n")
        s=dict(status="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_SOURCE",phase="complete",run_id=a.run_id,source_rehash_gate_passed=True,same_instance_source_shader_bound=True,candidate_keys=692,namespace_screened=True,scenes=3,textures=len(d["textures"]),private_files=len(d["files"]),expanded_692_trial=True)
        a.out.with_name("expanded-source.json").write_text(json.dumps(s,sort_keys=True)+"\n")
        o.update(expanded_scene_packet_materialized=True,expanded_scene_count=3,expanded_candidate_keys=692,expanded_scene_source_slots=163,expanded_scene_private_files=len(d["files"]),expanded_scene_textures=len(d["textures"]))
    return chromatic.prior.main(history_hook=history,status=SOURCE,readiness_hook=ready,program_hook=programs,finalize_hook=finalize)

def editor_source(s):
    s=normal.editor_source(s);a="new[]{96,156,32,96,48,120,16}";need(s.count(a)==1)
    return s.replace(a,"new[]{160,156,32,128,80,120,16}")

def gate(v,run,p,case=None):
    need(v["status"]==STATUS and v["phase"]=="complete" and v["run_id"]==p["run_id"]==run and p.get("expanded_692_trial") is True)
    need(v["candidate_keys"]==692 and len(p["scenes"])==3 and v["all_material_controls_exact"] and v["private_payload_unchanged"])
    need(all(v[k] is False for k in ("game_runtime","physical_phone","production_modified","XAPK","actual_engine_selected_route_verified")))
    ready=v["ready_case_indices"];need(bool(ready) and ready==sorted(set(ready)) and all(i in range(3) for i in ready))
    need(set(v["strict_case_indices"])<=set(ready) and v["candidate_scene_module_pairs_exact"]==692*len(ready))
    if case is not None:need(case in ready)
    return True

def verify(a,o):
    history();s=load(a.prepare);p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    need(s["status"]=="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_ABA" and s["candidate_keys"]==692 and s["byte_exact_inverse"] and s["scene_cases"]==3)
    need(s["run_id"]==p["run_id"]==r["run_id"]==a.run_id and p.get("expanded_692_trial") is True)
    need(r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["private_guard"] and r["vulkan_only"] and r["tracked_exact"] and r["rollback_bytes_exact"] and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text())==0)
    for f in p["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    packet,ref=aba.reference(a,expanded=True);need(p["candidate_lanes"]==packet["lanes"] and len(ref)==692)
    need([x["name"] for x in r["arms"]]==list(aba.NAMES))
    controls=[];o.update(control_checks=[],scene_checks=[],case_checks=[],phase="controls")
    for arm in r["arms"]:
        need(arm["tracked_exact"] and len(arm["scenes"])==3)
        oracle=aba.control(p,arm,packet,ref,a.decoder);controls.append(oracle);o["control_checks"].append(dict(arm=arm["name"],complete=True,texture_count=len(oracle[0])))
    need(controls[0]==controls[2] and controls[0][0]==controls[1][0] and controls[0][1]!=controls[1][1])
    admitted=[];strict=[]
    for i,q in enumerate(p["scenes"]):
        rows=[];projections=[];proofs=[]
        for arm,oracle in zip(r["arms"],controls,strict=True):
            o["phase"]="scene_"+arm["name"];z=arm["scenes"][i];pr=dict(arm=arm["name"],case_index=i,complete=False);o["scene_checks"].append(pr)
            try:
                row=aba.scene(p,q,z,arm,packet,ref,a.decoder,oracle,progress=pr)
                projection,proof=breadth.private_layout(p,q,z,arm);need(row["geometry_exact"] is proof["raw_descriptor_exact"])
                pr.update(layout_proof=proof,complete=True);rows.append(row);projections.append(projection);proofs.append(proof)
            except Exception as e:pr["failure_type"]=type(e).__name__
        ok=len(rows)==3 and aba.invariant_case(rows) and proofs[0]==proofs[1]==proofs[2] and projections[0]==projections[1]==projections[2]
        exact=ok and aba.exact_case(rows);o["case_checks"].append(dict(case_index=i,admitted=ok,strict_original_geometry=exact,complete_arms=len(rows)))
        if ok:admitted.append(i)
        if exact:strict.append(i)
    o.update(status=STATUS,phase="complete",candidate_keys=692,ready_case_indices=admitted,strict_case_indices=strict,all_material_controls_exact=True,private_payload_unchanged=True,candidate_scene_module_pairs_exact=692*len(admitted),candidate_control_module_pairs_exact=692,actual_engine_selected_route_verified=False)
    try:gate(o,a.run_id,p)
    except Exception:o.update(status="INCONCLUSIVE",phase="final_gate");raise

def main():
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="stage":
        del sys.argv[1];return stage()
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for k in ("source","candidate-verify","prepare","decoder","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,actual_engine_selected_route_verified=False)
    try:
        history()
        if a.mode=="prepare":aba.prepare(a,o,expanded=True)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_EXPANDED_SCENE_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_candidate_contract(self):
        name,counts,added=aba.candidate_contract(True);self.assertEqual((name,sum(counts),sum(added)),("Hidden/WM01/Expanded692Diagnostic",692,168))
        self.assertEqual(sum(aba.candidate_contract(False)[1]),564)
    def test_editor(self):
        s=editor_source(Path("tools/white_mesh_batch/Wm01FifthShaderTransaction.cs").read_text());self.assertIn("new[]{160,156,32,128,80,120,16}",s);self.assertIn("p.scenes.Length==3",s)
if __name__=="__main__":raise SystemExit(main())

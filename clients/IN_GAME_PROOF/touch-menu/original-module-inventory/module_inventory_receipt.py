#!/usr/bin/env python3
"""Bounded original editor inventory; a serialized candidate is not a live module."""
import argparse
import collections
import json
import re
from pathlib import Path

B=r"(true|false)"
N=r"(0|[1-9][0-9]{0,3})"
RUN=r"([0-9]+-[0-9]+)"
STATUS=r"(EXACT_VIRTUAL_SLOT|INVALID_TYPE|METHOD_UNAVAILABLE|SLOT_NOT_EXACT|AMBIGUOUS|UNAVAILABLE)"
LINEAGE=r"(UNKNOWN|EXACT_STANDALONE|DERIVED_STANDALONE|EXACT_TOUCH|DERIVED_TOUCH|DERIVED_POINTER|OTHER_BASE)"
ORIGIN=r"(UNKNOWN|UGUI|PLAYER_SCRIPT|OTHER_ASSEMBLY)"
DECL=r"(UNKNOWN|SELF|INHERITED)"
MAP=r"(UGUI|PLAYER_SOURCE_EXACT|SOURCE_AMBIGUOUS|PLUGIN_AMBIGUOUS|PLUGIN_NOT_ANDROID|PLUGIN_ANDROID_BYTES_EXACT|PLUGIN_ANDROID_IDENTITY_ONLY|NO_EXACT_MAPPING|UNAVAILABLE)"
ROW=re.compile(r"RAFT_ORIGINAL_MODULE_ROW run="+RUN+" scene="+N+" ordinal="+N+" menu="+B+" enabled="+B+" hierarchy="+B+" systems="+N+" active_systems="+N+" status="+STATUS+" lineage="+LINEAGE+" module="+ORIGIN+" process="+ORIGIN+" declaration="+DECL+" module_map="+MAP+" process_map="+MAP)
SCENE=re.compile(r"RAFT_ORIGINAL_MODULE_SCENE run="+RUN+" scene="+N+" menu="+B+" systems="+N+" active_systems="+N+" modules="+N+" enabled_active="+N+" associated_active="+N)
SUM=re.compile(r"RAFT_ORIGINAL_MODULE_SUMMARY run="+RUN+" scenes="+N+" menu_scenes="+N+" systems="+N+" modules="+N+r" editor_only=true live_current=false process_invoked=false")
EXACT_MAP={"UGUI","PLAYER_SOURCE_EXACT","PLUGIN_ANDROID_BYTES_EXACT"}

def audit(lines,run,editor_ok=False,prior_ok=False):
    rows=[];scenes=[];pending=[];sums=[];bad=wrong=0
    for raw in lines:
        line=raw.strip()
        if not line.startswith("RAFT_ORIGINAL_MODULE_"):continue
        r=ROW.fullmatch(line);s=SCENE.fullmatch(line);z=SUM.fullmatch(line)
        m=r or s or z
        if m is None:bad+=1;continue
        if m[1]!=run:wrong+=1;continue
        if sums:bad+=1;continue
        if r:
            index,ordinal=int(r[2]),int(r[3])
            local,active=int(r[7]),int(r[8])
            if index!=len(scenes) or index>=40 or ordinal!=len(pending)+1 or len(pending)>=256 or len(rows)>=1024 or not 0<=active<=local<=256:
                bad+=1;continue
            q=dict(scene=index,ordinal=ordinal,menu=r[4]=="true",enabled=r[5]=="true",hierarchy=r[6]=="true",systems=local,active_systems=active,status=r[9],lineage=r[10],module_origin=r[11],process_origin=r[12],declaration=r[13],module_map=r[14],process_map=r[15])
            if (q["status"]=="EXACT_VIRTUAL_SLOT" and ("UNKNOWN" in (q["lineage"],q["module_origin"],q["process_origin"],q["declaration"]) or q["process_map"]=="UNAVAILABLE")) or (q["status"]!="EXACT_VIRTUAL_SLOT" and q["process_map"]!="UNAVAILABLE"):
                bad+=1;continue
            pending.append(q);rows.append(q)
        elif s:
            index=int(s[2]);menu=s[3]=="true"
            systems,active,modules,enabled,associated=map(int,s.groups()[3:])
            counted=sum(x["enabled"] and x["hierarchy"] for x in pending)
            attached=sum(x["enabled"] and x["hierarchy"] and x["systems"]==x["active_systems"]==1 for x in pending)
            if index!=len(scenes) or index>=40 or not 0<=active<=systems<=256 or not 0<=associated<=enabled<=modules<=256 or modules!=len(pending) or enabled!=counted or associated!=attached or any(x["menu"]!=menu or x["systems"]>systems or x["active_systems"]>active for x in pending):
                bad+=1;continue
            scenes.append(dict(scene=index,menu=menu,systems=systems,active_systems=active,modules=modules,enabled_active=enabled,associated_active=associated))
            pending=[]
        else:
            sums.append(dict(zip(("scenes","menu_scenes","systems","modules"),map(int,z.groups()[1:]))))
    expected=dict(scenes=len(scenes),menu_scenes=sum(x["menu"] for x in scenes),systems=sum(x["systems"] for x in scenes),modules=len(rows))
    ok=bool(editor_ok and prior_ok and not(bad or wrong or pending) and len(scenes)==40 and expected["menu_scenes"]==1 and expected["systems"]<=1024 and sums==[expected])
    menu=[x for x in rows if x["menu"]]
    candidates=[x for x in menu if x["enabled"] and x["hierarchy"] and x["systems"]==x["active_systems"]==1]
    mapped=[x for x in candidates if x["status"]=="EXACT_VIRTUAL_SLOT" and x["module_map"] in EXACT_MAP and x["process_map"] in EXACT_MAP]
    def counts(key):return dict(sorted(collections.Counter(x[key] for x in rows).items())) if ok else {}
    # Keep safe classifications only. No names, paths, method tokens, or raw scene bytes.
    return dict(run_id=run,admitted=ok,editor_only=True,original_project=True,game_runtime=False,build_player=False,live_current_verified=False,process_execution_verified=False,white_mesh_repair_verified=False,malformed=bad,wrong_run=wrong,summary=expected if ok else None,scene_rows=scenes if ok else [],module_rows=rows if ok else [],menu_module_count=len(menu) if ok else None,menu_static_active_candidate_count=len(candidates) if ok else None,menu_static_exact_mapping_count=len(mapped) if ok else None,lineage_counts=counts("lineage"),module_map_counts=counts("module_map"),process_map_counts=counts("process_map"),status_counts=counts("status"))

def self_test():
    run="123-1"
    row="RAFT_ORIGINAL_MODULE_ROW run=123-1 scene=2 ordinal=1 menu=true enabled=true hierarchy=true systems=1 active_systems=1 status=EXACT_VIRTUAL_SLOT lineage=OTHER_BASE module=OTHER_ASSEMBLY process=OTHER_ASSEMBLY declaration=SELF module_map=PLUGIN_ANDROID_BYTES_EXACT process_map=PLUGIN_ANDROID_BYTES_EXACT"
    def fixture(with_module=True):
        out=[]
        for i in range(40):
            menu=str(i==2).lower();n=int(i==2 and with_module)
            if n:out.append(row)
            out.append(f"RAFT_ORIGINAL_MODULE_SCENE run=123-1 scene={i} menu={menu} systems={n} active_systems={n} modules={n} enabled_active={n} associated_active={n}")
        out.append(f"RAFT_ORIGINAL_MODULE_SUMMARY run=123-1 scenes=40 menu_scenes=1 systems={int(with_module)} modules={int(with_module)} editor_only=true live_current=false process_invoked=false")
        return out
    good=fixture()
    def a(x,editor=True,prior=True):return audit(x,run,editor,prior)
    q=a(good);assert q["admitted"] and q["menu_static_exact_mapping_count"]==1 and not q["live_current_verified"]
    q=a(fixture(False));assert q["admitted"] and q["menu_static_active_candidate_count"]==0
    q=a([x.replace("PLUGIN_ANDROID_BYTES_EXACT","PLUGIN_ANDROID_IDENTITY_ONLY") for x in good]);assert q["admitted"] and q["menu_static_exact_mapping_count"]==0
    for bad in (good[1:],good[:-1],good+[good[-1]],good+[row], [x.replace("ordinal=1","ordinal=2") for x in good],[x.replace("associated_active=1","associated_active=0") for x in good],[x.replace("active_systems=1","active_systems=2") for x in good],[x.replace("run=123-1","run=123-2") for x in good],[x.replace("module_map=PLUGIN_ANDROID_BYTES_EXACT","module_map=private/path") for x in good],[x.replace("status=EXACT_VIRTUAL_SLOT","status=SLOT_NOT_EXACT") for x in good]):
        assert not a(bad)["admitted"]
    assert not a(good,editor=False)["admitted"] and not a(good,prior=False)["admitted"]
    print("RAFT_ORIGINAL_MODULE_INVENTORY_SELF_TEST cases=15")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--log",type=Path);p.add_argument("--run");p.add_argument("--editor",type=Path)
    p.add_argument("--audit",type=Path);p.add_argument("--object",type=Path);p.add_argument("--out",type=Path)
    o=p.parse_args()
    if o.self_test:self_test();return
    from clients.IN_GAME_PROOF.editor_diagnostics import bounded_lines
    editor=json.loads(o.editor.read_text())
    prev=json.loads(o.audit.read_text());obj=json.loads(o.object.read_text())
    prior=bool(prev.get("run_id")==obj.get("run_id")==o.run and prev.get("admitted") and obj.get("admitted") and prev.get("summary",{}).get("matched")==1 and obj.get("object")==[dict(assignable=True,compatible=1,gate="EXACT_OBJECT_SIGNATURE",named=1,original_script=True,scope="SAME_SCENE",type="COMPONENT",unity_exact=True)])
    q=audit(bounded_lines(o.log) if o.log.is_file() else (),o.run,editor.get("exit_code")==0,prior)
    o.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_ORIGINAL_MODULE_INVENTORY "+json.dumps(q,sort_keys=True))
    if not q["admitted"]:raise SystemExit(1)

if __name__=="__main__":main()

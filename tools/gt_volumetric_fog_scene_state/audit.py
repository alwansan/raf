"""Original source-only fog profile census across all 40 pinned scene files.
Aggregate counts; no raw values, private object identity, or scene-value mapping.
"""
import argparse
import contextlib
import copy
import hashlib
import io
import json
import math
import struct
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from scripts.b21_scene_lightmap_links import PIN as EARLY
from tools.gt_remaining_scene_lighting import audit as scene

PRIOR=Path("clients/GT/sessions/20261212-volumetric-fog-managed-source-actual-48977356933.json")
PINS=Path("tools/gt_remaining_scene_lighting/pins.json")
PINS_BLOB="5113b42905333c70e7ba2c1aa2cdfc4b0f7f39c1"
OIDS=("2aec4377058baf72656a2ba0daea9aefc67fcb7e","1944f11673108f8db2084906ff5899003c97fc4a","a45e7c562ea249a08980198c8afca850f7b09778","f394bff39030688193ba62c11acc819ad459a821","03bcf6426b1152f0c4de0ecc16a90d4ae766cf1a","99582def7e1cdc101504d2dbd2c687c6b9c327eb")
FIELDS=("m_Fog","m_FogMode","m_FogColor","m_FogDensity","m_LinearFogStart","m_LinearFogEnd")
MODES=(1,2,3)
need=scene.need

def prior():
    r=json.loads(PRIOR.read_text());d=r["observed"]
    need(r["run"]==48977356933 and r["conclusion"]=="success" and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"],"fogscene_prior")
    need(d["providers_read"]==151 and d["private_names"]==4 and d["exact_literal_sites"]==0 and d["exact_declaring_type_call_sites"][:2]==[0,12] and not d["engine_global_sources_verified"],"fogscene_prior_scope")
    return d

def bits(x):
    need(type(x) in (int,float) and math.isfinite(x),"fogscene_nonfinite")
    # Unity serialized numbers must be representable as finite binary32.
    try:b=struct.pack("<f",x)
    except (OverflowError,struct.error):raise ValueError("fogscene_binary32") from None
    y=struct.unpack("<f",b)[0]
    need(math.isfinite(y),"fogscene_binary32")
    return struct.unpack("<I",b)[0]

def number(x):return struct.unpack("<f",struct.pack("<I",x))[0]

def profile(d):
    need(type(d) is dict and all(k in d for k in FIELDS),"fogscene_fields")
    flag=d["m_Fog"];mode=d["m_FogMode"]
    need(type(flag) in (bool,int) and flag in (0,1),"fogscene_enable")
    need(type(mode) is int and mode in MODES,"fogscene_mode")
    c=d["m_FogColor"]
    need(type(c) is dict and set(c)=={"r","g","b","a"},"fogscene_color_shape")
    lanes=tuple(bits(c[k]) for k in ("r","g","b","a"))+tuple(bits(d[k]) for k in FIELDS[3:])
    return bool(flag),mode,lanes

def active_key(x):
    enabled,mode,v=x
    # Disabled settings are recorded, not inferred to execute any fog formula.
    if not enabled:return ("disabled",)
    # Linear uses range, exponential modes density. This is a documented
    # serialized profile partition, NOT evidence of engine execution.
    return (mode,*v[:4],*(v[5:7] if mode==1 else v[4:5]))

def summarize(rows):
    need(rows and all(len(v)==7 for _,_,v in rows),"fogscene_population")
    on=[r for r in rows if r[0]];off=[r for r in rows if not r[0]]
    linear=[r for r in on if r[1]==1];exponential=[r for r in on if r[1] in (2,3)]
    def ordered(r):return number(r[2][5])<number(r[2][6])
    def nonnegative(r):return number(r[2][4])>=0
    def counts(a):return [sum(r[1]==m for r in a) for m in MODES]
    def cardinality(a):return len(set(a))
    return dict(scene_count=len(rows),enabled_scenes=len(on),disabled_scenes=len(off),mode_order=list(MODES),
        enabled_mode_counts=counts(on),disabled_mode_counts=counts(off),
        known_field_groups=len(rows)*len(FIELDS),known_numeric_lanes=len(rows)*7,
        distinct_full_serialized_profiles=cardinality(rows),
        distinct_enabled_full_profiles=cardinality(on),distinct_disabled_full_profiles=cardinality(off),
        distinct_effective_profile_candidates=cardinality([active_key(x) for x in rows]),
        distinct_enabled_effective_profile_candidates=cardinality([active_key(x) for x in on]),
        distinct_color_profiles=cardinality([r[2][:4] for r in rows]),
        distinct_density_values=cardinality([r[2][4] for r in rows]),
        distinct_range_pairs=cardinality([r[2][5:7] for r in rows]),
        distinct_per_numeric_lane=[cardinality([r[2][i] for r in rows]) for i in range(7)],
        enabled_linear_ordered_ranges=sum(ordered(x) for x in linear),
        enabled_linear_unordered_ranges=sum(not ordered(x) for x in linear),
        enabled_exponential_nonnegative_density=sum(nonnegative(x) for x in exponential),
        enabled_exponential_negative_density=sum(not nonnegative(x) for x in exponential),
        disabled_nonzero_numeric_profiles=sum(any(number(v)!=0 for v in x[2]) for x in off),
        disabled_profiles_retained=True,exact_binary32_profile_partition=True,
        original_runtime_fog_values_verified=False,engine_property_mapping_verified=False,
        actual_scene_export_reexecuted=False,private_values_ids_or_payload_exported=False,
        production=False,game=False,device=False,XAPK=False)

def calibrate():
    def f(flag=False,mode=1,density=.25,start=1,end=10):
        return dict(m_Fog=flag,m_FogMode=mode,m_FogColor={"r":.25,"g":.5,"b":.75,"a":1},m_FogDensity=density,m_LinearFogStart=start,m_LinearFogEnd=end)
    a=f();b=f(density=.5);c=f(True);d=f(True,density=.5);e=f(True,2);g=f(True,2,start=3,end=2);h=f(True,1,start=3,end=2);i=f(True,3,density=-.25)
    p=list(map(profile,(a,b,c,d,e,g,h,i)))
    q=summarize(p)
    need(q["scene_count"]==8 and q["enabled_scenes"]==6 and q["disabled_scenes"]==2,"fogscene_cal_partition")
    need(q["enabled_mode_counts"]==[3,2,1] and q["disabled_mode_counts"]==[2,0,0],"fogscene_cal_mode")
    need(q["distinct_full_serialized_profiles"]==8 and q["distinct_effective_profile_candidates"]==5,"fogscene_cal_effective")
    need(active_key(p[0])==active_key(p[1]) and p[0]!=p[1],"fogscene_cal_disabled")
    need(active_key(p[2])==active_key(p[3]) and p[2]!=p[3],"fogscene_cal_linear_density")
    need(active_key(p[4])==active_key(p[5]) and p[4]!=p[5],"fogscene_cal_exp_range")
    need(q["enabled_linear_ordered_ranges"]==2 and q["enabled_linear_unordered_ranges"]==1 and q["enabled_exponential_nonnegative_density"]==2 and q["enabled_exponential_negative_density"]==1,"fogscene_cal_ranges")
    for field,val in (("m_Fog",2),("m_FogMode",0),("m_FogColor",{"r":1}),("m_FogDensity",float("nan")),("m_LinearFogStart",float("inf")),("m_LinearFogEnd",1e100)):
        bad=copy.deepcopy(a);bad[field]=val;rejected=False
        try:profile(bad)
        except ValueError:rejected=True
        need(rejected,"fogscene_cal_invalid")
    missing=copy.deepcopy(a);del missing["m_FogColor"];rejected=False
    try:profile(missing)
    except ValueError:rejected=True
    need(rejected,"fogscene_cal_missing")
    need(bits(0.0)!=bits(-0.0),"fogscene_cal_signed_zero")
    print("GT_FOG_SCENE_AUTHORED_CONTROLS_PASS=15",flush=True)

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).rstrip("\n")

def tree_entry(root,rel,oid,typ):
    s=git(root,"ls-tree","HEAD","--",rel);head,sep,path=s.partition("\t")
    need(sep and path==rel and head.split()[1:]==[typ,oid],"fogscene_git_tree")

def run(root,out):
    import UnityPy
    prior()
    need(git(root,"rev-parse","HEAD")==scene.PIN,"fogscene_commit")
    raw=PINS.read_bytes();g=hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()
    need(g==PINS_BLOB,"fogscene_pins_blob")
    later=scene.load_pins(PINS,root)
    early=[dict(level=i,kind="plain",bytes=EARLY["level"+str(i)][0],sha256=EARLY["level"+str(i)][1],git_object=OIDS[i]) for i in range(6)]
    import csv
    with (root/"RAFT_FILE_MANIFEST.tsv").open(newline="") as f:
        table={row["relative_path_under_Raft"]:row for row in csv.DictReader(f,delimiter="\t")}
    for row in early:
        r=table["Raft_Data/level"+str(row["level"])]
        need((r["kind"],int(r["bytes"]),r["sha256"])==(row["kind"],row["bytes"],row["sha256"]),"fogscene_early_manifest")
    rows=early+later;total=sum(r["bytes"] for r in rows)
    need([r["level"] for r in rows]==list(range(40)) and total==233237972,"fogscene_population_budget")
    need({x.name for x in (root/"Raft/Raft_Data").iterdir()}=={"level"+str(i) for i in range(40)},"fogscene_checkout_population")
    profiles=[]
    with tempfile.TemporaryDirectory(prefix="gt-fog-scenes-") as td:
        for row in rows:
            rel="Raft/Raft_Data/level"+str(row["level"])
            tree_entry(root,rel,row["git_object"],"blob" if row["kind"]=="plain" else "tree")
            for part in row.get("parts",[]):tree_entry(root,rel+"/"+part["name"],part["blob"],"blob")
            with scene.verified_scene(root,row,Path(td)) as path:
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                    env=UnityPy.load(str(path));objs=env.file.objects
                    need(len(objs)<=scene.MAX_OBJECTS,"fogscene_object_budget")
                    hit=[o for o in objs.values() if scene.kind(o)[0]=="RenderSettings" or scene.kind(o)[1]==104]
                    need(len(hit)==1 and scene.kind(hit[0])==("RenderSettings",104) and objs.get(hit[0].path_id) is hit[0],"fogscene_native_identity")
                    d=hit[0].read_typetree(check_read=True)
                    profiles.append(profile(d))
                    del hit,objs,d,env
                need(scene.hash_file(path,row["bytes"])==row["sha256"],"fogscene_postread_sha")
    need(len(profiles)==40,"fogscene_complete")
    q=summarize(profiles);q.update(status="OBSERVED_ORIGINAL_FOG_SCENE_PROFILES",prior_managed_run=48977356933,
        authenticated_scenes=40,source_unchanged_scenes=40,original_render_settings104=40,
        verified_bytes=total,source_commit=scene.PIN,manifest_blob=scene.MANIFEST_BLOB,exact_scene_identity=True)
    out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_FOG_SCENE_PROFILES_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--source",type=Path);p.add_argument("--output",type=Path)
    a=p.parse_args()
    try:
        if a.selftest:calibrate()
        else:run(a.source,a.output)
    except Exception as e:
        if a.selftest:raise
        print("GT_FOG_SCENE_PROFILES_INCONCLUSIVE "+type(e).__name__,file=sys.stderr);raise SystemExit(2) from None

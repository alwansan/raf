"""Join captured Pass0 SPIR-V Uniform ABI to the authenticated named CPU translation.
All descriptor coordinates, member names/offsets, IDs, code and payload stay private.
A unique complete structural candidate is not proof of semantic or runtime binding.
"""
import argparse
import collections
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_sh_live_capture as old
from tools.gt_full_b46_native_arrays import sh_live_route_equivalence as route
from tools.gt_full_b46_native_arrays import sh_live_stage_pair_identity as pair
import priority_sh_paired_member_load_controls as load
import priority_sh_structural_layout_controls as layout

need=old.need
FALSE_FLAGS=("strict_layout_gate_changed","semantic_identity_verified","runtime_binding_verified",
             "actual_runtime_descriptor_values_verified","negative_absence_proven",
             "original_binary_module_identity_verified","original_runtime_keyword_route_verified",
             "production","device","XAPK")

def coords(text, roots):
    data={}
    for line in text.splitlines():
        a=line.split()
        if len(a)>=3 and a[0]=="OpDecorate" and a[1] in roots and a[2] in ("DescriptorSet","Binding"):
            need(len(a)==4 and re.fullmatch(r"[0-9]{1,10}",a[3]) is not None,"live_abi_annotation")
            v=int(a[3]);k=(a[1],a[2]);need(k not in data and v<2**32,"live_abi_annotation")
            data[k]=v
    need(len(data)==2*len(roots),"live_abi_missing_coordinate")
    return {r:(data[r,"DescriptorSet"],data[r,"Binding"]) for r in roots}

def compare(named, captured):
    a,b,pairs=load.paired_members(named,captured)
    ac,bc=coords(named,a),coords(captured,b)
    ap,bp=collections.Counter(ac.values()),collections.Counter(bc.values())
    names=collections.Counter(n for _,ns in a.values() for n in ns if n in layout.SH)
    live_names=collections.Counter(n for _,ns in b.values() for n in ns if n in layout.SH)
    lc=load.compare(named,captured)
    need(lc["candidate_members"]==lc["same_offset_member_pairs"]==len(pairs),"live_abi_member_replay")
    q=dict(cpu_uniform_roots=len(a),live_uniform_roots=len(b),
           cpu_collision_groups=sum(x>1 for x in ap.values()),live_collision_groups=sum(x>1 for x in bp.values()),
           cpu_named_sh_members=sum(names.values()),cpu_unique_sh_names=sum(x==1 for x in names.values()),
           live_named_sh_members=sum(live_names.values()),paired_members=len(pairs),
           unpaired_cpu_named_sh_members=sum(names.values())-len(pairs),
           same_coordinate_unique=0,different_coordinate_unique=0,coordinate_collision=0,
           retained_name=0,anonymous_name=0,duplicate_source_name=0,
           exact_vec4_offset_pairs=0,unsupported_member_pairs=lc["unsupported_member_pairs"],
           equal_nonzero_access_multisets=lc["equal_nonzero_access_multisets"],
           equal_zero_access_multisets=lc["equal_zero_access_multisets"],
           differing_access_multisets=lc["differing_access_multisets"],
           cpu_exact_access_loads=lc["cpu_exact_access_loads"],live_exact_access_loads=lc["unity_exact_access_loads"])
    for x,y,j,fp in pairs:
        src=a[x][1][j];dst=b[y][1][j]
        need(src in layout.SH and (not dst or dst==src),"live_abi_name")
        need(a[x][0][1][j]==b[y][0][1][j]==fp,"live_abi_offset_type")
        q["exact_vec4_offset_pairs"]+=int(fp[1]==load.SH_FP)
        q["duplicate_source_name"]+=int(names[src]!=1)
        q["retained_name" if dst else "anonymous_name"]+=1
        if ap[ac[x]]>1 or bp[bc[y]]>1:q["coordinate_collision"]+=1
        else:q["same_coordinate_unique" if ac[x]==bc[y] else "different_coordinate_unique"]+=1
    need(q["unpaired_cpu_named_sh_members"]>=0 and sum(q[k] for k in ("same_coordinate_unique","different_coordinate_unique","coordinate_collision"))==len(pairs),"live_abi_coordinate_partition")
    need(q["retained_name"]+q["anonymous_name"]==len(pairs),"live_abi_name_partition")
    return q

def disasm(path):
    old.validate(path)
    raw=old.read(path,old.LIMIT)
    p=subprocess.run(["spirv-dis","--raw-id",str(path)],capture_output=True,timeout=30)
    need(p.returncode==0 and 0<len(p.stdout)<=16*1024*1024,"live_abi_disassembly")
    need(old.read(path,old.LIMIT)==raw,"live_abi_input_drift")
    return p.stdout.decode("utf8")

def audit(a):
    prior=old.jread(a.prior,1048576);replay=old.jread(a.replay,1048576)
    need(prior["run"]==48035578379 and prior["conclusion"]=="success" and prior["cleanup_pass"] and prior["independent_aggregate_pass"] and prior["observed"]==replay,"live_abi_prior")
    need(replay["scoped_diagnostic_mask_class_verified"] and replay["expanded_static_candidates"]==32 and replay["admitted_draws"]==9,"live_abi_route")
    dp=a.private/"priority-native-draw-private"
    plan=old.jread(dp/"draw-geometry-plan.json",64*1024*1024);counts={}
    need(len(plan["meshes"])==3,"live_abi_mesh_population")
    for i,m in enumerate(plan["meshes"]):
        n=m["submeshes"][m["selectedSubmesh"]]["indexCount"]
        need(m["index"]==i and type(n) is int and 0<n<=1000000,"live_abi_geometry")
        for arm in (0,1):
            for k in ("clear","draw"):counts[f"w{i}-a{arm}-{k}"]=n
    rows=old.read_capture(a.private/"vktrace",counts)
    candidates,missing=route.static_pairs(dp,a.decoder)
    need(not missing and len(candidates)==32,"live_abi_static_population")
    part=route.partition(rows,counts,candidates)
    need(all(replay[k]==v for k,v in part.items()),"live_abi_partition_replay")
    result=[]
    with tempfile.TemporaryDirectory(prefix="gt-live-abi-",dir=a.private) as td:
        root=Path(td);cpu,unavailable=old.candidates(dp,root,a.decoder)
        need(unavailable==0 and len(cpu)==6,"live_abi_cpu_population")
        src={int(x["route"].split("-")[1]):x["stages"] for x in cpu if x["family"]=="cpu_translated"}
        need(set(src)=={3,19},"live_abi_cpu_routes")
        for arm,m in enumerate((3,19)):
            draws=[d for w in range(3) for d in rows[f"w{w}-a{arm}-draw"]]
            need(len(draws)==(6,3)[arm] and all(route.draw_pair(d)==candidates[m,0]==candidates[m,1] for d in draws),"live_abi_live_identity")
            for stage,model in zip(pair.STAGES,(0,4)):
                f,raw,entry=draws[0]["stages"][stage]
                need(old.read(f,old.LIMIT)==raw and old.entry(raw,model)==entry,"live_abi_capture_pin")
                for d in draws:
                    p,b,e=d["stages"][stage]
                    need(b==raw and e==entry and old.read(p,old.LIMIT)==b,"live_abi_stage_replay")
                    old.validate(p)
                cp=src[m][stage];p=root/cp["file"];cb=old.read(p,old.LIMIT)
                need(old.digest(cb)==cp["sha256"] and old.entry(cb,model)==cp["entry"],"live_abi_cpu_pin")
                named=disasm(p);captured=disasm(f)
                try:
                    metrics=compare(named,captured)
                    state="complete_structural_candidate_census"
                except ValueError:
                    # A rejected full fingerprint is not a negative absence.
                    metrics=None;state="unsupported_or_incomplete_layout"
                result.append(dict(arm=arm,mask=m,stage=stage,draw_occurrences=len(draws),layout_state=state,metrics=metrics))
    need(len(result)==4 and sum(r["draw_occurrences"] for r in result)==18,"live_abi_stage_population")
    q=dict(scope="original_derived_pass0_live_uniform_abi_and_named_source_candidate_join",
           prior_route_replayed=True,exact_captured_candidate_pair_replayed=True,
           cpu_source_provenance_verified=True,validated_stage_occurrences=18,distinct_arm_stage_rows=4,
           complete_layout_rows=sum(r["metrics"] is not None for r in result),
           unsupported_layout_rows=sum(r["metrics"] is None for r in result),
           rows=result,original_identifiers_exported=False,original_payload_exported=False)
    q.update({k:False for k in FALSE_FLAGS})
    return q

class Controls(unittest.TestCase):
    def fixture(self):
        return load.FIX+load.WHOLE
    def test_same(self):
        f=self.fixture();q=compare(f,f)
        self.assertEqual((q["paired_members"],q["same_coordinate_unique"],q["retained_name"],q["exact_vec4_offset_pairs"],q["equal_nonzero_access_multisets"]),(1,1,1,1,1))
    def test_different_coordinate(self):
        f=self.fixture();q=compare(f,f.replace("Binding 2","Binding 4"))
        self.assertEqual((q["same_coordinate_unique"],q["different_coordinate_unique"]),(0,1))
    def test_anonymous(self):
        f=self.fixture();self.assertEqual(compare(f,layout.stripped(f))["anonymous_name"],1)
    def test_conflicting_name(self):
        f=self.fixture();self.assertEqual(compare(f,f.replace("unity_SHAr","conflict"))["unpaired_cpu_named_sh_members"],1)
    def test_offset_change(self):
        f=self.fixture();self.assertEqual(compare(f,f.replace("Offset 16","Offset 32"))["paired_members"],0)
    def test_access_difference(self):
        f=self.fixture();self.assertEqual(compare(f,load.FIX+load.COMP)["differing_access_multisets"],1)
    def test_duplicate_coordinate_annotation(self):
        with self.assertRaises(ValueError):coords("OpDecorate %1 Binding 2\nOpDecorate %1 Binding 3\nOpDecorate %1 DescriptorSet 0",{"%1":None})
    def test_missing_coordinate(self):
        with self.assertRaises(ValueError):coords("OpDecorate %1 Binding 2",{"%1":None})
    def test_collision(self):
        f=self.fixture()
        # A different, uniquely fingerprinted block sharing the physical slot.
        extra="%40 = OpTypeStruct %1\nOpDecorate %40 Block\nOpMemberDecorate %40 0 Offset 0\n%41 = OpTypePointer Uniform %40\n%42 = OpVariable %41 Uniform\nOpDecorate %42 DescriptorSet 0\nOpDecorate %42 Binding 2\n"
        q=compare(f,f+extra)
        self.assertEqual((q["paired_members"],q["live_collision_groups"],q["coordinate_collision"]),(1,1,1))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","audit"))
    for k in ("private","decoder","prior","replay","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_LIVE_ABI_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_LIVE_ABI_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e);print("GT_SH_LIVE_ABI_INCONCLUSIVE="+(s if re.fullmatch(r"[a-z0-9_]{1,80}",s) else "other"))
        raise SystemExit(2) from None

if __name__=="__main__":main()

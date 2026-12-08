"""Bounded original-derived Pass0 draw-window capture and exact candidate pair join.

Use existing target-swap pixel proof, exact native wrapper, CPU translated branch
bodies, and same-run Unity compiler API. No claim of original game/device module
identity, complete submission coverage, or descriptor binding.
"""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_sh_pass0_target_swap as swap
from tools.gt_full_b46_native_arrays import priority_native_sh_pass0_scope as scope
from tools.gt_full_b46_native_arrays import priority_native_translated_marker_camera as marker
from tools.gt_full_b46_native_arrays import priority_public_engine_route_probe as engine
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import unity_variant_api_audit as api
from tools.gt_full_b46_native_arrays import sh_live_stage_pair_identity as pair
from tools.gt_full_b46_native_arrays.sh_unity_live_graphics_canary import verify as live

MASKS=(3,19)
WINDOWS={f"w{i}-a{j}-{k}" for i in range(3) for j in range(2) for k in ("clear","draw")}
LIMIT=pair.LIMIT
need=pair.need

def read(p,n):
    return live.read(p,n)
def jread(p,n=65536):
    return json.loads(read(p,n))
def digest(b):
    return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    need(s.count(a)==1,"patch_anchor")
    return s.replace(a,b,1)

def patch_layer(s):
    s=once(s,'    if(count!=3||instances_count!=1)return;\n','    if(count==0||instances_count==0)return;\n')
    return once(s,"    if(label.size()!=6||label.substr(0,5)!=\"case-\"||label[5]<'0'||label[5]>'9')return;",
        '''    if(label.size()<10||label[0]!='w'||label[1]<'0'||label[1]>'2'||label.substr(2,2)!="-a"||
       label[4]<'0'||label[4]>'1'||(label.substr(5)!="-draw"&&label.substr(5)!="-clear"))return;''')

def patch_editor(s):
    s=once(s,'            SHInterveneScope(cam,a,b,mat,native,marked,1,read,row.shPass0,clear,geometry,baseline,isolated);',
        '            SHInterveneScope(cam,a,b,mat,native,marked,1,read,row.shPass0,clear,geometry,baseline,isolated);\n            SHLiveCompile(native);')
    s=once(s,'SHAttachWrite(root,key,"empty",DualPixels(cam,a,b,null,read));',
        'SHAttachWrite(root,key,"empty",SHLiveDraw(cam,a,b,null,read,band,arm,step,true));')
    return once(s,'SHAttachWrite(root,key,"second",DualPixels(cam,a,b,native,read));',
        'SHAttachWrite(root,key,"second",SHLiveDraw(cam,a,b,native,read,band,arm,step,false));')

def sources(dp):
    plan=jread(dp/"engine-camera-plan.json")
    need(plan["schema"]==1 and [r["file"] for r in plan["arms"]]==["engine-explicit.shader","engine-automatic.shader"],"engine_plan")
    texts=[]
    for row in plan["arms"]:
        raw=read(dp/row["file"],64*1024*1024)
        need(digest(raw)==row["sha256"],"engine_pin")
        texts.append(raw.decode("utf8"))
    routes=plan["routes"];masks=[x["mask"] for x in routes]
    need(len(routes)==16 and set(masks)==set(range(1,32,2)) and all(x["ordinal"]==i for i,x in enumerate(routes)),"engine_routes")
    bodies=marker.extract_bodies(marker.first_block(texts[0])[0])
    need(engine.engine_block(bodies,masks)==marker.first_block(texts[1])[0],"engine_body")
    scoped=read(dp/"sh-pass0-native.shader",64*1024*1024)
    sp=jread(dp/"sh-pass0-scope-plan.json")
    need(sp["schema"]==1 and digest(scoped)==sp["nativeSha"] and scoped.decode("utf8")==scope.isolate(texts[1],"NativeSHScopePass0")[1],"scope_pin")
    return {m:(masks.index(m),bodies[masks.index(m)]) for m in MASKS if routes[masks.index(m)]["partition"]=="paired"},digest(scoped)

def validate(p):
    q=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(p)],capture_output=True,timeout=30)
    need(q.returncode==0,"spirv_validation")

def entry(raw,model):
    need(20<=len(raw)<=LIMIT and len(raw)%4==0,"entry_extent")
    w=struct.unpack("<%dI"%(len(raw)//4),raw);i=5;rows=[]
    while i<len(w):
        n,op=w[i]>>16,w[i]&65535
        need(n>0 and i+n<=len(w),"instruction_extent")
        if op==15:
            need(n>=4,"entry_extent")
            name,_=live.token(w[i+3:i+n]);rows.append((w[i+1],name))
        i+=n
    need(len(rows)==1 and rows[0][0]==model,"entry_model")
    live.inspect(raw,model,rows[0][1])
    return rows[0][1]

def stage_cpu(dp):
    src,shader=sources(dp);need(set(src)==set(MASKS),"paired_routes")
    root=dp/"sh-live-cpu";need(not root.exists(),"cpu_destination");root.mkdir(mode=0o700)
    rows=[]
    with tempfile.TemporaryDirectory(dir=root) as t:
        work=Path(t)
        for m in MASKS:
            ordinal,body=src[m];stages={}
            for stage,label,model in ((1,"vertex",0),(0,"fragment",4)):
                tag=f"cpu-{m}-{label}";_,_,e=pin.compile_one(body,stage,work,tag)
                raw=read(work/(tag+".spv"),LIMIT);need(entry(raw,model)==e,"cpu_entry")
                p=root/(tag+".spv");p.write_bytes(raw);validate(p)
                stages[label]=dict(file=p.name,entry=e,sha256=digest(raw))
            rows.append(dict(mask=m,ordinal=ordinal,body_sha256=digest(body.encode("utf8")),stages=stages))
    (root/"manifest.json").write_text(json.dumps(dict(shader_sha256=shader,rows=rows),sort_keys=True))
    print("GT_SH_ORIGINAL_LIVE_CPU_PAIRS_STAGED=2")

def install_pair(srcroot,row,root,prefix):
    stages={}
    for label,model in zip(pair.STAGES,(0,4)):
        info=row[label];raw=pair.read_file(srcroot,info["file"],LIMIT)
        need(digest(raw)==info["sha256"] and entry(raw,model)==info["entry"],"candidate_pin")
        name=prefix+"-"+label+".spv";p=root/name
        with p.open("xb") as f:f.write(raw)
        validate(p);stages[label]=dict(file=name,entry=info["entry"],sha256=info["sha256"])
    return stages

def candidates(dp,root,decoder):
    src,shader=sources(dp);cpu=dp/"sh-live-cpu";man=jread(cpu/"manifest.json")
    need(set(src)==set(MASKS) and man["shader_sha256"]==shader and len(man["rows"])==2,"cpu_manifest")
    result=[];names={"manifest.json"}
    for row,m in zip(man["rows"],MASKS,strict=True):
        ordinal,body=src[m]
        need(row["mask"]==m and row["ordinal"]==ordinal and row["body_sha256"]==digest(body.encode("utf8")),"cpu_body_pin")
        for z in row["stages"].values():names.add(z["file"])
        result.append(dict(family="cpu_translated",route=f"cpu-{m}",stages=install_pair(cpu,row["stages"],root,f"cpu-{m}")))
    need({p.name for p in cpu.iterdir()}==names,"cpu_population")
    static=dp/"sh-live-static";r=jread(static/"report.json")
    need(r["shaderExact"] and r["planExact"] and r["complete"] and r["shaderSha"]==shader and r["planSha"]==digest(read(dp/"engine-camera-plan.json",65536)),"static_source_pin")
    need(len(r["rows"])==4,"static_rows")
    expected=[(m,t) for m in MASKS for t in (0,1)];seen={"report.json"};unsupported=0
    for q,(m,t) in zip(r["rows"],expected,strict=True):
        need((q["mask"],q["target"])==(m,t) and q["ordinal"]==src[m][0],"static_route")
        flags=("preprocessed","markerExact","compiled","error","exception")
        need(all(type(q[k]) is bool for k in flags) and type(q["bytes"]) is int and 0<=q["bytes"]<=16*1024*1024,"static_schema")
        eligible=all(q[k] for k in flags[:3]) and not any(q[k] for k in flags[3:])
        if not q["bytes"]:
            unsupported+=1;continue
        need(eligible,"static_compiler_gate")
        name=f"candidate-{m}-{t}.bin";seen.add(name);raw=read(static/name,16*1024*1024)
        need(len(raw)==q["bytes"] and digest(raw)==q["sha256"],"static_binary_pin")
        try:
            kind,mods=api.extract(raw);need(kind=="bare_snippet_table" and len(mods)==2,"static_container")
            stages={}
            with tempfile.TemporaryDirectory(dir=root) as td:
                work=Path(td)
                for i,mod in enumerate(mods):
                    model=api.decode(mod,decoder,work,i);label={0:"vertex",4:"fragment"}[model]
                    need(label not in stages,"static_stage_population")
                    b=read(work/("module-%d.spv"%i),LIMIT);e=entry(b,model)
                    stages[label]=(b,e)
                need(set(stages)==set(pair.STAGES),"static_stage_population")
            row={}
            for label,(b,e) in stages.items():
                f=f"unity-{m}-{t}-{label}.spv";p=root/f
                with p.open("xb") as w:w.write(b)
                validate(p);row[label]=dict(file=f,entry=e,sha256=digest(b))
            result.append(dict(family="unity_static",route=f"unity-{m}-{t}",stages=row))
        except (ValueError,KeyError,TypeError,struct.error,subprocess.SubprocessError):
            unsupported+=1
    need({p.name for p in static.iterdir()}==seen and len(result)+unsupported==6,"static_population")
    return result,unsupported

def read_capture(root,counts):
    need(root.is_dir() and not root.is_symlink() and not any((root/x).exists() for x in ("capture-error","capture.marker","capture.marker.tmp")),"capture_boundary")
    need(set(counts)==WINDOWS,"window_population")
    wanted=set();rows={x:[] for x in WINDOWS};serials=set()
    for label,c in counts.items():
        name=label+".done";wanted.add(name)
        need(read(root/name,16).decode("ascii")==str(c),"window_mesh_count")
    meta=sorted(root.glob("*.meta"));need(len(meta)<=64,"capture_extent")
    for p in meta:
        m=re.fullmatch(r"(w[0-2]-a[01]-(?:clear|draw))-([0-9]{1,2})\.meta",p.name)
        need(m is not None,"capture_label");label,s=m[1],int(m[2])
        need(s<64 and s not in serials,"serial");serials.add(s)
        a=read(p,1024).decode("ascii").split()
        need(len(a)==6 and a[0]==label and a[1] in ("draw","draw_indexed") and all(re.fullmatch(r"[1-9][0-9]{0,9}",x) for x in a[2:4]),"draw_metadata")
        n,i=int(a[2]),int(a[3]);need(n<=2**32-1 and i<=2**32-1,"draw_extent")
        stage={}
        for model,suffix,field,e in ((0,"vert","vertex",a[4]),(4,"frag","fragment",a[5])):
            f=p.with_suffix("."+suffix+".spv");b=read(f,LIMIT);live.inspect(b,model,e)
            stage[field]=(f,b,e);wanted.add(f.name)
        wanted.add(p.name);rows[label].append(dict(kind=a[1],count=n,instances=i,stages=stage))
    need({p.name for p in root.iterdir()}==wanted,"capture_population")
    return rows

def admitted(clear,draw,count):
    # Compare only windows with two visible receiver submissions. One
    # instanced draw or two individual indexed draws are both legitimate.
    return not clear and 1<=len(draw)<=2 and all(
        r["kind"]=="draw_indexed" and r["count"]==count and r["instances"] in (1,2)
        for r in draw) and sum(r["instances"] for r in draw)==2

def classify_pairs(rows,counts,root,candidate_rows,check=validate):
    states={"admitted":0,"clear_draw_observed":0,"draw_shape_unproved":0}
    totals={f:{k:0 for k in ("unique_pair","ambiguous_pair","split_stage","no_pair","no_candidates")} for f in pair.FAMILIES}
    submitted=0;admitted_draws=0;slot0=0;all_pairs=set()
    for w in range(3):
        for a in range(2):
            prefix=f"w{w}-a{a}";cl=rows[prefix+"-clear"];dr=rows[prefix+"-draw"]
            for draw in cl+dr:
                for f,b,e in draw["stages"].values():check(f)
            submitted+=len(cl)+len(dr)
            if not admitted(cl,dr,counts[prefix+"-draw"]):
                states["clear_draw_observed" if cl else "draw_shape_unproved"]+=1;continue
            states["admitted"]+=1
            for j,d in enumerate(dr):
                admitted_draws+=1;stages={}
                for label,model in zip(pair.STAGES,(0,4)):
                    _,b,e=d["stages"][label];name=f"{prefix}-{j}-{label}.spv";p=root/name
                    with p.open("xb") as f:f.write(b)
                    if model==4:slot0+=int(0 in live.inspect(b,model,e))
                    stages[label]=dict(file=name,entry=e,sha256=digest(b))
                all_pairs.add(tuple((stages[k]["sha256"],stages[k]["entry"]) for k in pair.STAGES))
                c=pair.compare(root,dict(live=stages,candidates=candidate_rows))
                for family,q in c["families"].items():
                    key="no_candidates" if q["candidates"]==0 else "unique_pair" if q["unique_pair_byte_match"] else "ambiguous_pair" if q["ambiguous_pair"] else "split_stage" if q["split_stage_match_without_pair"] else "no_pair"
                    totals[family][key]+=1
    need(sum(states.values())==6 and all(sum(x.values())==admitted_draws for x in totals.values()),"pair_partition")
    return dict(window_states=states,captured_draw_commands=submitted,validated_captured_stages=2*submitted,
        admitted_indexed_draws=admitted_draws,admitted_fragment_location0_draws=slot0,distinct_admitted_live_pairs=len(all_pairs),candidate_match_counts=totals)

def audit(a):
    dp=a.private/"priority-native-draw-private"
    old=jread(a.prior,65536)
    q=jread(a.target,65536)
    need(old["run"]==47995353167 and old["conclusion"]=="success" and q==old["observed"],"target_swap_exact_replay")
    need(q["bit_exact_comparison_vectors"]==737280 and q["frames"]==36,"pixel_replay")
    scope.verify_scope(dp,a.project)
    plan=jread(dp/"draw-geometry-plan.json",64*1024*1024)
    need(len(plan["meshes"])==3,"geometry_population")
    counts={}
    for w,m in enumerate(plan["meshes"]):
        n=m["submeshes"][m["selectedSubmesh"]]["indexCount"]
        need(m["index"]==w and type(n) is int and 0<n<=1000000,"geometry_count")
        for arm in (0,1):
            for kind in ("clear","draw"):counts[f"w{w}-a{arm}-{kind}"]=n
    rows=read_capture(a.private/"vktrace",counts)
    with tempfile.TemporaryDirectory(prefix="sh-live-join-",dir=a.private) as t:
        root=Path(t);c,unsupported=candidates(dp,root,a.decoder)
        result=classify_pairs(rows,counts,root,c)
    result.update(scope="original_derived_pass0_scoped_direct_indexed_module_capture",
        exact_target_swap_pixel_replay=True,expected_draw_windows=6,expected_clear_windows=6,
        cpu_translated_candidate_pairs=2,unity_static_candidate_pairs=len(c)-2,unity_static_unavailable_pairs=unsupported,
        candidate_provenance_verified=True,limited_direct_indexed_window_capture=True,
        complete_gpu_submission_coverage_verified=False,original_binary_module_identity_verified=False,
        original_runtime_keyword_route_verified=False,actual_runtime_descriptor_values_verified=False,
        original_output_causality_verified=False,production=False,device=False,XAPK=False)
    return result

class Controls(unittest.TestCase):
    def test_layer(self):
        p=Path("tools/gt_full_b46_native_arrays/sh_unity_live_graphics_canary/layer.cpp")
        s=patch_layer(p.read_text());self.assertIn('label.substr(5)!="-draw"',s);self.assertNotIn("count!=3||instances_count!=1",s)
    def test_editor(self):
        p=Path("tools/gt_full_b46_native_arrays/PriorityNativeSHPass0Scope.cs")
        s=patch_editor(swap.patch(p.read_text()));self.assertEqual(s.count("SHLiveDraw("),2);self.assertEqual(s.count("SHLiveCompile("),1)
    def test_entry(self):self.assertEqual(entry(live.binary(0,[]),0),"main")
    def test_wrong_entry_model(self):
        with self.assertRaises(ValueError):entry(live.binary(0,[]),4)
    def row(self,n=6,i=1,k="draw_indexed"):return dict(count=n,instances=i,kind=k)
    def test_two_draws(self):self.assertTrue(admitted([],[self.row(),self.row()],6))
    def test_instanced(self):self.assertTrue(admitted([],[self.row(i=2)],6))
    def test_clear(self):self.assertFalse(admitted([self.row()],[self.row(i=2)],6))
    def test_wrong_count(self):self.assertFalse(admitted([],[self.row(n=3,i=2)],6))
    def test_direct(self):self.assertFalse(admitted([],[self.row(i=2,k="draw")],6))
    def test_missing_receiver(self):self.assertFalse(admitted([],[self.row()],6))
    def test_extra_receiver(self):self.assertFalse(admitted([],[self.row(i=2),self.row()],6))
    def test_window_population(self):
        with tempfile.TemporaryDirectory() as td:
            r=Path(td)
            with self.assertRaisesRegex(ValueError,"window_population"):read_capture(r,{})
    def test_clear_only_windows(self):
        with tempfile.TemporaryDirectory() as td:
            r=Path(td);counts={k:6 for k in WINDOWS}
            for k in WINDOWS:(r/(k+".done")).write_text("6")
            q=read_capture(r,counts);self.assertEqual(len(q),12);self.assertFalse(any(q.values()))
            self.assertEqual(classify_pairs(q,counts,r,[])["window_states"]["draw_shape_unproved"],6)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("selftest","stage","patch","audit"))
    for k in ("private","project","decoder","prior","target","out","layer","out-layer","editor"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_ORIGINAL_LIVE_CAPTURE_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="stage":stage_cpu(a.private/"priority-native-draw-private");return
        if a.mode=="patch":
            need(swap.blob(read(a.layer,1048576))=="c6979888efcfea9d4e9808c9345b7f879b7a79d1","layer_pin")
            with a.out_layer.open("x") as f:f.write(patch_layer(a.layer.read_text()))
            s=a.editor.read_text();a.editor.write_text(patch_editor(s))
            print("GT_SH_ORIGINAL_LIVE_CAPTURE_PATCH_PASS");return
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_ORIGINAL_LIVE_CAPTURE_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e);print("GT_SH_ORIGINAL_LIVE_CAPTURE_INCONCLUSIVE="+(s if re.fullmatch(r"[a-z0-9_]{1,80}",s) else "other"));raise SystemExit(2) from None

if __name__=="__main__":main()

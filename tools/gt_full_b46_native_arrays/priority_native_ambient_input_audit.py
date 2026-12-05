"""Source-only original ambient shader input census, no export or live engine.

Authenticate the source cohort by material-slot weights, scene-owner
partition, original program population and pinned previous safe receipts.
Map exact constant-buffer lanes and inspect regenerated translated HLSL
register reads. Static references are not runtime values or causal pixels.
"""
import argparse,contextlib,gc,hashlib,json,re,tempfile,unittest
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import shader_translation as tr
from scripts.gt_original_921_cb_layout import BLOCK
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts import gt_zip2_payloads as zip2

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
need=direct.need
SH=frozenset(("unity_SHAr","unity_SHAg","unity_SHAb","unity_SHBr","unity_SHBg","unity_SHBb","unity_SHC"))
AMBIENT=frozenset(("unity_AmbientSky","unity_AmbientEquator","unity_AmbientGround","glstate_lightmodel_ambient","UNITY_LIGHTMODEL_AMBIENT"))
POINT=frozenset(("unity_4LightPosX0","unity_4LightPosY0","unity_4LightPosZ0","unity_4LightAtten0","unity_LightColor"))
DIRECT=frozenset(("_WorldSpaceLightPos0","_LightColor0"))
PROBE=frozenset(("unity_ProbeVolumeParams","unity_ProbeVolumeWorldToObject","unity_ProbeVolumeSizeInv","unity_ProbeVolumeMin","unity_ProbesOcclusion"))
FAMILIES={"sh_coefficients":SH,"ambient_colors":AMBIENT,"vertex_point_lights":POINT,"primary_light":DIRECT,"probe_volume":PROBE}
def family(lane):
    if not isinstance(lane,dict):return None
    path=lane.get("path",[])
    for k,v in FAMILIES.items():
        if any(type(x) is str and x in v for x in path):return k
    return None

def prior():
    r=json.loads((BASE/"priority-native-point-range-actual-47537568269.json").read_text())
    q=r["observed"]
    need(r["actual_run"]==47537568269 and r["job_conclusion"]=="success" and q["source_point_serialized_bounds_range_counts"]=={"no_eligible_serialized_local_point":377,"serialized_world_aabb_outside_range":5506} and q["source_owner_count"]==2 and q["original_scene_lighting_verified"] is False,"ambient_prior_range")
    x=json.loads((BASE/"flagged-expanded-shader-priority-recovery-actual-47488588727.json").read_text())
    o=x["observed"]
    need(x["actual_run"]==47488588727 and o["source_unchanged"] is True and o["selected_stage_rows"]==74 and o["selected_programs"]==58 and o["selected_program_bytes"]==249164 and o["selected_whole_source_passes"]==4 and o["source_shader_renderer_weight"]==5883,"ambient_prior_shader")

def select_candidates(mats,slots,shaders):
    # Each candidate must have both exact source-owner populations and the
    # three-material union; never select a shader by name or exporter GUID.
    by=defaultdict(lambda:defaultdict(Counter))
    for owner,rows in slots.items():
        for m,n in rows.items():
            sk=mats.get(m)
            if sk in shaders:by[sk][owner][m]+=n
    result=[]
    for sk,owners in by.items():
        left=[k for k,v in owners.items() if sum(v.values())==5506]
        right=[k for k,v in owners.items() if sum(v.values())==377]
        for a,b in product(left,right):
            if a!=b and len(set(owners[a])|set(owners[b]))==3:result.append((sk,a,b))
    return result

def source_graph(root,known):
    import UnityPy
    mats={};slots=defaultdict(Counter);shaders=set();objects=0;counts=Counter()
    for owner in sorted(direct.OWNERS):
        rel="Raft_Data/"+owner;path=root/"Raft"/rel
        need(zip2.fingerprint(path)==(known[rel][1],known[rel][2]),"ambient_owner_hash")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
        for obj in f.objects.values():
            objects+=1
            need(objects<=direct.MAX_OBJECTS,"ambient_object_budget")
            cls=obj.type.name
            if cls=="Shader":shaders.add((owner,obj.path_id))
            elif cls=="Material":
                k=(owner,obj.path_id);need(k not in mats,"ambient_material_identity")
                mats[k]=resolve_pointer(owner,ext,obj.read_typetree()["m_Shader"])
            elif cls=="MeshRenderer":
                t=obj.read_typetree();ms=t.get("m_Materials")
                need(type(ms) is list and len(ms)<=4096,"ambient_renderer_material_schema")
                for m in ms:
                    counts["renderer_slots"]+=1
                    need(counts["renderer_slots"]<=1000000,"ambient_renderer_budget")
                    target=resolve_pointer(owner,ext,m)
                    if target is not None:slots[owner][target]+=1
                    else:counts["null_or_unresolved_slots"]+=1
        del f,env;gc.collect()
    need(objects==1209137 and len(mats)==1556,"ambient_source_inventory")
    return mats,slots,shaders,counts

def read_classes(source,buffers):
    # A declaration alone does not prove a read. Count static original lane
    # references in regenerated HLSL; a dynamic or unparsed index is possible,
    # not exact. Do not claim the original runtime uploaded these values.
    by_slot={b["source_slot"]:b for b in buffers}
    declared=set();static=set();possible=set();unparsed=set()
    for block in BLOCK.finditer(source):
        _,slot,registers=map(int,block.groups())
        need(slot in by_slot,"ambient_buffer_slot")
        b=by_slot.pop(slot);lanes=b["original_named_lanes"]
        fam={family(x) for x in lanes[:registers*4]}-{None}
        declared.update(fam)
        if not fam:continue
        arr=re.search(r"\b(cb\d+_0(?:_\d+)?_m0)\[",block[0])[1]
        tail=source[block.end():]
        pat=re.compile(r"\b"+re.escape(arr)+r"\[([^\[\]]+)\](?:\.([A-Za-z_]\w*))?")
        for m in pat.finditer(tail):
            idx=m[1].strip();sw=m[2] or "xyzw"
            if len(sw)>4 or not sw or any(c not in "xyzw" for c in sw):
                possible.update(fam);continue
            if not idx.isascii() or not idx.isdecimal():
                possible.update(fam);continue
            reg=int(idx)
            if reg>=registers:continue
            for c in sw:
                k=reg*4+"xyzw".index(c)
                if k<len(lanes):
                    f=family(lanes[k])
                    if f is not None:static.add(f)
        if re.search(r"\b"+re.escape(arr)+r"\b",pat.sub("",tail)):unparsed.update(fam)
    need(not by_slot,"ambient_unmapped_buffer")
    return declared,static,possible,unparsed

def actual(a,out):
    import UnityPy
    prior();known=zip2.manifest(a.zip2)
    with tempfile.TemporaryDirectory(prefix="gt-ambient-input-private-",dir=a.out.parent) as tmp:
        root=Path(tmp)/"source"
        out["phase"]="authenticate_original_owners"
        acq=zip2.stage(a.zip2,root,["Raft_Data/"+n for n in direct.OWNERS],byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355 and acq["file_sha256_and_size_verified"] is True,"ambient_source_acquisition")
        out["phase"]="source_renderer_material_shader_join"
        mats,slots,shaders,counts=source_graph(root,known)
        options=select_candidates(mats,slots,shaders)
        out.update(source_owners=82,source_materials=len(mats),source_slot_counts=dict(counts),weight_partition_candidates=len(options))
        # Source selection is stringent and independent of previous export.
        # If the globally scanned owner population differs from the earlier
        # expanded graph, record the blocker rather than choosing a lookalike.
        matches=[]
        for sk,oa,ob in options:
            env=UnityPy.load(str(root/"Raft"/"Raft_Data"/sk[0]))
            obj=env.file.objects.get(sk[1])
            need(obj is not None and obj.type.name=="Shader","ambient_typed_shader")
            t=obj.read_typetree()
            try:
                sub,n,rows,codes,pairs=direct.program_inventory(t)
                if n==4 and len(rows)==74 and len(codes)==58 and len(pairs)==33 and sum(map(len,codes.values()))==249164:
                    tables=[abi.records(parts) for platform,parts in abi.decoded_platforms(t) if platform==4]
                    need(len(tables)==1,"ambient_original_parameter_table")
                    matches.append((t["m_ParsedForm"],tables[0],rows,codes,pairs))
            except (ValueError,KeyError,TypeError,IndexError):pass
            del t,env;gc.collect()
        out["exact_program_population_candidates"]=len(matches)
        need(len(matches)==1,"ambient_source_cohort_not_unique")
        parsed,table,rows,codes,pairs=matches[0]
        out["phase"]="regenerate_exact_original_programs"
        work=Path(tmp)/"programs";work.mkdir(mode=0o700)
        dirs={k:work/("program-%03d"%i) for i,k in enumerate(sorted(codes))}
        def one(k):
            d=dirs[k];d.mkdir(mode=0o700);need(hashlib.sha256(codes[k]).hexdigest()==k[1],"ambient_program_hash")
            return tr.state_of(abi.translate(codes[k],k[0],d),k,codes[k])
        with ThreadPoolExecutor(max_workers=2) as pool:states=Counter(pool.map(one,sorted(codes)))
        out["program_states"]=dict(states)
        need(states=={tr.STATES[0]:58},"ambient_translation")
        out["phase"]="original_named_lane_read_census"
        groups=defaultdict(Counter);terminal=Counter();cache={}
        for k in sorted(rows):
            g=groups[(k[0],k[1],k[2])]
            g["rows"]+=1
            try:
                text,layout=candidate.stage_source(parsed,table,rows,k,dirs,cache)
                d,s,p,u=read_classes(text,layout["source_constant_buffer_layouts"])
                for label,values in (("declared",d),("static_register_reference",s),("dynamic_possible",p),("unparsed_possible",u)):
                    for v in values:g[label+"_"+v]+=1
                terminal["mapped"]+=1
            except (ValueError,KeyError,TypeError,IndexError,OverflowError):
                terminal["unproved"]+=1
        need(sum(terminal.values())==74,"ambient_stage_partition")
        need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"ambient_source_rehash")
        out.update(status="OBSERVED_PRIORITY_NATIVE_AMBIENT_INPUT_CENSUS",phase="complete",source_unchanged=True,source_shader_weight=5883,source_materials_selected=3,source_scene_owners_selected=2,stage_counts=dict(terminal),
            stage_scope_reports=[dict(pass_ordinal=i,stage="vertex" if key[2]==1 else "fragment",counts=dict(v)) for i,key in enumerate(sorted(groups)) for v in (groups[key],)],
            original_runtime_ambient_values_verified=False,original_scene_lighting_verified=False,original_runtime_keyword_route_verified=False,actual_ambient_pixel_effect_verified=False)

class Controls(unittest.TestCase):
    def test_prior(self):prior()
    def test_select(self):
        mats={("m",i):("s",1) for i in (1,2,3)}
        slots={"a":Counter({("m",1):5000,("m",2):506}),"b":Counter({("m",3):377})}
        self.assertEqual(select_candidates(mats,slots,{("s",1)}),[(("s",1),"a","b")])
        slots["b"][("m",3)]+=1
        self.assertEqual(select_candidates(mats,slots,{("s",1)}),[])
    def test_static_and_dynamic(self):
        src="cbuffer X : register(b0) { float4 cb0_0_m0[2] : packoffset(c0); }; float4 x=cb0_0_m0[0].xy; float y=cb0_0_m0[i].z;"
        lanes=[dict(path=["unity_SHAr"]),None,None,None,None,None,dict(path=["unity_AmbientSky"]),None]
        q=read_classes(src,[dict(source_slot=0,original_named_lanes=lanes)])
        self.assertEqual(q[0],{"sh_coefficients","ambient_colors"})
        self.assertEqual(q[1],{"sh_coefficients"})
        self.assertEqual(q[2],{"sh_coefficients","ambient_colors"})
        self.assertFalse(q[3])
    def test_declaration_only(self):
        src="cbuffer X : register(b0) { float4 cb0_0_m0[1] : packoffset(c0); };"
        d,s,p,u=read_classes(src,[dict(source_slot=0,original_named_lanes=[dict(path=["unity_SHC"])]*4)])
        self.assertEqual(d,{"sh_coefficients"});self.assertFalse(s or p or u)
    def test_unparsed(self):
        src="cbuffer X : register(b0) { float4 cb0_0_m0[1] : packoffset(c0); }; float x=cb0_0_m0[a[b]].x;"
        q=read_classes(src,[dict(source_slot=0,original_named_lanes=[dict(path=["unity_SHC"])]*4)])
        self.assertEqual(q[3],{"sh_coefficients"})

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--zip2",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_AMBIENT_INPUT_CENSUS",phase="start",original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):actual(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"ambient_[a-z_]{1,80}",ex.args[0]):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_PRIORITY_NATIVE_AMBIENT_INPUT "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" and out["stage_counts"]=={"mapped":74} else 2
if __name__=="__main__":raise SystemExit(main())

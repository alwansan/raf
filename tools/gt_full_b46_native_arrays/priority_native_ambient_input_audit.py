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
from tools.gt_full_b46_native_arrays import direct_array_keyword_structure as kw
from tools.gt_full_b46_native_arrays import priority_native_engine_camera_gate as camera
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

PUBLIC=("DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON")
def prior_ambient():
    r=json.loads((BASE/"priority-native-ambient-input-actual-47539618918.json").read_text())
    o=r["observed"]
    need(r["actual_run"]==47539618918 and r["job_conclusion"]=="success" and o["stage_counts"]=={"mapped":74} and o["program_states"]=={"roundtrip_vulkan11_valid":58} and o["weight_partition_candidates"]==1 and o["exact_program_population_candidates"]==1 and o["original_runtime_ambient_values_verified"] is False,"ambient_prior_actual")
    need(len(o["stage_scope_reports"])==8 and sum(x["counts"]["rows"] for x in o["stage_scope_reports"])==74,"ambient_prior_group_scope")
    return o

def literal_index(raw):
    # Interpret only bounded integer-literal syntax; never evaluate source
    # expressions or turn a variable, arithmetic, float or unknown into a number.
    x=raw.strip()
    if len(x)>64:return None,"expression"
    wrapper="";m=re.fullmatch(r"(uint|int)\s*\(\s*([^()]*)\s*\)",x)
    if m:wrapper=m[1];x=m[2].strip()
    elif x.startswith("(") and x.endswith(")") and "(" not in x[1:-1] and ")" not in x[1:-1]:
        wrapper="paren";x=x[1:-1].strip()
    m=re.fullmatch(r"(0|[1-9][0-9]{0,9}|0[xX][0-9a-fA-F]{1,8})([uU]?)",x)
    if not m:return None,"expression"
    rawnum=m[1];hexadecimal=rawnum.lower().startswith("0x")
    n=int(rawnum,16 if hexadecimal else 10)
    if n>0xffffffff or (wrapper=="int" and n>0x7fffffff):return None,"literal_out_of_domain"
    form=("hex" if hexadecimal else "decimal")+("_uint_suffix" if m[2] else "")
    if wrapper:form=wrapper+"_"+form
    return n,form

def public_route_rows(parsed,rows,pairs,partitions):
    first=min(k[:2] for k in rows)
    paired={x for v,f in pairs for x in (v,f)}
    result={};seen=set()
    for k in sorted(rows):
        if k[:2]!=first:continue
        ix=kw.indices(json.loads(rows[k][0]));names=parsed["m_KeywordNames"]
        need(all(i<len(names) for i in ix),"ambient_public_keyword_index")
        active={names[i] for i in ix};need(active<=set(PUBLIC),"ambient_public_keyword_scope")
        mask=sum(1<<i for i,n in enumerate(PUBLIC) if n in active)
        state="paired" if k in paired else "projected_candidate"
        need(mask in partitions and state==partitions[mask] and (k[2]==1 or state=="paired") and (k[2],mask) not in seen,"ambient_public_route_partition")
        seen.add((k[2],mask));result[k]=(mask,state)
    need(seen==({(1,m) for m in camera.MASKS}|{(0,m) for m in camera.PAIRED}),"ambient_public_route_population")
    for v,f in pairs:
        if v in result:need(f in result and result[v]==result[f],"ambient_public_pair_mask")
    return result

def read_classes(source,buffers,stats=None):
    stats=Counter() if stats is None else stats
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
            reg,form=literal_index(m[1]);stats["index_form_"+form]+=1;sw=m[2] or "xyzw"
            if len(sw)>4 or not sw or any(c not in "xyzw" for c in sw):
                stats["unproved_swizzle"]+=1;possible.update(fam);continue
            if reg is None:
                # Restrict possible reads to actually requested components, not all names in the block.
                possible.update({family(x) for i,x in enumerate(lanes[:registers*4]) if "xyzw"[i%4] in sw}-{None});continue
            if reg>=registers:stats["literal_outside_span"]+=1;continue
            stats["literal_in_span"]+=1
            for c in sw:
                k=reg*4+"xyzw".index(c)
                if k<len(lanes):
                    f=family(lanes[k])
                    if f is not None:static.add(f)
        if re.search(r"\b"+re.escape(arr)+r"\b",pat.sub("",tail)):unparsed.update(fam);stats["unparsed_buffer_reference"]+=1
    need(not by_slot,"ambient_unmapped_buffer")
    return declared,static,possible,unparsed

def actual(a,out):
    import UnityPy
    prior();old=prior_ambient();partitions=camera.route_partition(json.loads((BASE/"priority-public-engine-route-probe-actual-47516486589.json").read_text()));known=zip2.manifest(a.zip2)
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
        groups=defaultdict(Counter);terminal=Counter();cache={};forms=Counter();route_reports=[]
        route_rows=public_route_rows(parsed,rows,pairs,partitions)
        scopes=sorted({k[:2] for k in rows});need(len(scopes)==4,"ambient_pass_population")
        for k in sorted(rows):
            g=groups[(k[0],k[1],k[2])]
            g["rows"]+=1
            try:
                text,layout=candidate.stage_source(parsed,table,rows,k,dirs,cache)
                counts=Counter();d,s,p,u=read_classes(text,layout["source_constant_buffer_layouts"],counts);forms.update(counts)
                for label,values in (("declared",d),("static_register_reference",s),("dynamic_possible",p),("unparsed_possible",u)):
                    for v in values:g[label+"_"+v]+=1
                if k in route_rows:
                    mask,partition=route_rows[k]
                    route_reports.append(dict(mask=mask,partition=partition,stage="vertex" if k[2]==1 else "fragment",declared=sorted(d),static_register_reference=sorted(s),dynamic_possible=sorted(p),unparsed_possible=sorted(u),index_forms=dict(counts)))
                terminal["mapped"]+=1
            except (ValueError,KeyError,TypeError,IndexError,OverflowError):
                terminal["unproved"]+=1
        need(sum(terminal.values())==74 and len(groups)==8,"ambient_stage_partition")
        for i,key in enumerate(sorted(groups)):
            v=groups[key];oldrow=old["stage_scope_reports"][i]
            # Old pass_ordinal was a group index, not a physical pass. Preserve
            # the prior receipt and explicitly separate group/pass coordinates now.
            need(oldrow["pass_ordinal"]==i and oldrow["stage"]==("vertex" if key[2]==1 else "fragment") and {k:n for k,n in v.items() if k=="rows" or k.startswith("declared_")}=={k:n for k,n in oldrow["counts"].items() if k=="rows" or k.startswith("declared_")},"ambient_declaration_replay")
        need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"ambient_source_rehash")
        out.update(status="OBSERVED_PRIORITY_NATIVE_AMBIENT_LITERAL_ROUTE_CENSUS",phase="complete",source_unchanged=True,source_shader_weight=5883,source_materials_selected=3,source_scene_owners_selected=2,stage_counts=dict(terminal),
            stage_scope_reports=[dict(group_ordinal=i,subshader_ordinal=key[0],source_pass_ordinal=key[1],flat_pass_ordinal=scopes.index(key[:2]),stage="vertex" if key[2]==1 else "fragment",counts=dict(groups[key])) for i,key in enumerate(sorted(groups))],
            index_form_counts=dict(forms),pass0_original_stage_reports=route_reports,pass0_original_stage_reports_complete=len(route_reports)==24,prior_declarations_reproduced=True,projected_original_fragment_inferred=False,
            original_runtime_ambient_values_verified=False,original_scene_lighting_verified=False,original_runtime_keyword_route_verified=False,actual_ambient_pixel_effect_verified=False)

class Controls(unittest.TestCase):
    def test_prior(self):prior()
    def test_literal_domain(self):
        for text,n in (("0",0),("12u",12),("0x1FU",31),("uint(4)",4),("(5u)",5),("int(9)",9)):
            self.assertEqual(literal_index(text)[0],n)
        for text in ("x","1+2","-1","1.0","01","uint(x)","4294967296u","int(2147483648u)"):
            self.assertIsNone(literal_index(text)[0])
    def test_uint_literal_and_swizzle(self):
        src="cbuffer X : register(b0) { float4 cb0_0_m0[2] : packoffset(c0); }; float a=cb0_0_m0[0u].x; float b=cb0_0_m0[0x1U].z; float c=cb0_0_m0[i].w;"
        lanes=[dict(path=["unity_SHAr"]),None,None,None,None,None,dict(path=["unity_AmbientSky"]),None]
        stats=Counter();d,s,p,u=read_classes(src,[dict(source_slot=0,original_named_lanes=lanes)],stats)
        self.assertEqual(s,{"sh_coefficients","ambient_colors"});self.assertFalse(p or u)
        self.assertEqual(stats["index_form_decimal_uint_suffix"],1);self.assertEqual(stats["index_form_hex_uint_suffix"],1)
    def test_prior_actual_and_routes(self):
        prior_ambient()
        q=camera.route_partition(json.loads((BASE/"priority-public-engine-route-probe-actual-47516486589.json").read_text()))
        self.assertEqual(len(q),16)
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
        self.assertEqual(q[2],{"ambient_colors"})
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
    return 0 if out["phase"]=="complete" and out["stage_counts"]=={"mapped":74} and out["pass0_original_stage_reports_complete"] else 2
if __name__=="__main__":raise SystemExit(main())

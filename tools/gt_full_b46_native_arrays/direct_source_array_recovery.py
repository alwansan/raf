"""Independent authenticated original-only array consumer and program recovery.

No AssetRipper/NuGet/managed provider, export GUID, or inferred membership
in the previously admitted five-shader/nine-array same-export cohort.
Enumerate source-owned Material, Shader and Texture2DArray objects in all
82 pinned serialized owners. Only typed source PPtrs and declared exact
2DArray properties authorize recovery. Original programs remain private.
"""
import argparse,contextlib,gc,hashlib,json,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_stage_serialized_owners import OWNERS
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants,linked_program
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
from tools.gt_full_b46_native_arrays import shader_program_census as census
from tools.gt_full_b46_native_arrays import shader_translation as translation

MAX_OBJECTS=2000000
MAX_MATERIALS=20000
MAX_TEXTURE_SLOTS=200000
MAX_SHADERS=128
MAX_PROGRAMS=1024
MAX_PROGRAM_BYTES=512*1024*1024
MAX_STAGE_SLOTS=32768
PASS="OBSERVED_DIRECT_SOURCE_ARRAY_CONSUMER_RECOVERY"
need=gate.need

def classify_pointer(key,index):
    if key is None:return "null"
    owner,pid=key
    if owner not in index:return "external_owner_unstaged"
    kind=index[owner].get(pid)
    if kind is None:return "target_absent"
    if kind=="Texture2DArray":return "typed_array"
    return "other_original_class"

def partition(index,materials):
    counts=Counter();array_edges=[]
    for material,shader,slots in materials:
        for name,target in slots:
            label=classify_pointer(target,index);counts[label]+=1
            if label=="typed_array":
                array_edges.append((material,name,target,shader))
    need(sum(counts.values())==sum(len(m[2]) for m in materials),"texture_partition")
    return counts,array_edges

def property_state(parsed,name):
    props=parsed.get("m_PropInfo",{}).get("m_Props")
    need(type(props) is list and len(props)<=4096,"shader_property_table")
    names={}
    for p in props:
        need(type(p) is dict and type(p.get("m_Name")) is str and p["m_Name"] not in names,"shader_property_identity")
        names[p["m_Name"]]=p
    if name not in names:return "property_absent"
    p=names[name]
    if p.get("m_Type")!=4:return "not_texture_property"
    t=p.get("m_DefTexture")
    need(type(t) is dict and type(t.get("m_TexDim")) is int,"texture_dimension")
    return "exact_2darray" if t["m_TexDim"]==5 else "other_texture_dimension"

def shader_scope(index,edges):
    groups=defaultdict(list);states=Counter()
    for material,name,array,shader in edges:
        if shader is None:states["null_shader"]+=1
        elif shader[0] not in index:states["shader_owner_unstaged"]+=1
        elif index[shader[0]].get(shader[1])!="Shader":states["shader_target_unproven"]+=1
        else:groups[shader].append((material,name,array))
    need(sum(states.values())+sum(map(len,groups.values()))==len(edges),"shader_partition")
    return groups,states

def scan_owners(root,known):
    import UnityPy
    index={};materials=[];objects=0;slots_total=0;arrays=0
    for owner in sorted(OWNERS):
        rel="Raft_Data/"+owner;rec=known[rel];path=root/"Raft"/rel
        need(zip2.fingerprint(path)==(rec[1],rec[2]),"source_owner_authentication")
        env=UnityPy.load(str(path));f=env.file
        externals=[x.path for x in f.externals]
        ids={}
        for obj in f.objects.values():
            pid=obj.path_id;kind=obj.type.name
            need(type(pid) is int and pid!=0 and pid not in ids,"source_object_identity")
            ids[pid]=kind;objects+=1
            need(objects<=MAX_OBJECTS,"source_object_budget")
            if kind=="Texture2DArray":arrays+=1
            if kind!="Material":continue
            need(len(materials)<MAX_MATERIALS,"material_budget")
            tree=obj.read_typetree()
            saved=normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
            rows=[]
            for name,((fid,tid),uv) in saved.items():
                target=resolve_pointer(owner,externals,{"m_FileID":fid,"m_PathID":tid})
                rows.append((name,target));slots_total+=1
                need(slots_total<=MAX_TEXTURE_SLOTS,"texture_slot_budget")
            shader=resolve_pointer(owner,externals,tree["m_Shader"])
            materials.append(((owner,pid),shader,rows))
        index[owner]=ids
        del f,env
        gc.collect()
    need(len(index)==82 and objects>0 and materials,"source_owner_population")
    return index,materials,objects,arrays

def program_inventory(tree):
    parsed=tree.get("m_ParsedForm")
    sub,passes=census.pass_slots(tree)
    need(census.platform_budget(tree).count(4)==1,"source_d3d11_table")
    tables=[records(s) for platform,s in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_table_population")
    rows,codes=gate.source_inventory(parsed,tables[0],variants=stage_variants,linker=linked_program)
    need(all(k[0] in (0,1) for k in codes),"unsupported_stage")
    pairs=gate.source_pairs(rows)
    return sub,len(passes),rows,codes,pairs

def summarize_programs(codes,rows,pairs,results,consumers):
    need(set(codes)==set(results) and set(rows)==set(pairs)==set(consumers),"recovery_population")
    states=Counter(results.values());weighted=Counter();pair_states=Counter();orphans=Counter()
    shader_states=Counter();array_slots=Counter();used_codes=set()
    for shader,r in rows.items():
        used=set();full=True
        for v,f in pairs[shader]:
            need(v in r and f in r and v[2]==1 and f[2]==0 and not ({v,f}&used),"pair_population")
            used.update((v,f))
            label="both_roundtrip_valid" if results[r[v][2]]==results[r[f][2]]==translation.STATES[0] else "pair_incomplete"
            pair_states[label]+=1
        for key,(_,_,ident) in r.items():
            used_codes.add(ident);state=results[ident]
            weighted[state]+=1;full=full and state==translation.STATES[0]
            if key not in used:orphans["vertex" if key[2]==1 else "fragment"]+=1
        label="all_roundtrip_valid" if full else "translation_incomplete"
        shader_states[label]+=1;array_slots[label]+=consumers[shader]
    need(used_codes==set(codes) and sum(weighted.values())==2*sum(pair_states.values())+sum(orphans.values()),"recovery_partition")
    return dict(distinct_programs_attempted=len(codes),unique_program_states=dict(states),
        weighted_stage_states=dict(weighted),paired_variant_states=dict(pair_states),
        unpaired_stage_counts=dict(orphans),shader_translation_states=dict(shader_states),
        weighted_source_array_consumer_states=dict(array_slots))

def verify_staged(root,known):
    total=0
    for owner in OWNERS:
        rel="Raft_Data/"+owner;rec=known[rel]
        need(zip2.fingerprint(root/"Raft"/rel)==(rec[1],rec[2]),"staged_source_drift")
        total+=rec[1]
    return total

def actual(a,out):
    import UnityPy
    known=zip2.manifest(a.zip2)
    names=["Raft_Data/"+n for n in OWNERS]
    need(len(names)==82 and all(n in known for n in names),"owner_manifest_population")
    out["phase"]="stage_original_serialized_owners"
    with tempfile.TemporaryDirectory(prefix="gt-direct-array-private-",dir=a.out.parent) as tmp:
        root=Path(tmp)/"source"
        acquisition=zip2.stage(a.zip2,root,names,byte_budget=zip2.MAX_BYTES)
        need(acquisition["files_selected"]==82 and acquisition["file_sha256_and_size_verified"] is True,"source_acquisition")
        out.update(source_owners=82,source_owner_bytes=acquisition["original_bytes_verified"],streams_staged=0,managed_providers_staged=0)
        out["phase"]="source_owned_material_texture_census"
        index,materials,objects,arrays=scan_owners(root,known)
        counts,edges=partition(index,materials)
        groups,shader_states=shader_scope(index,edges)
        out.update(source_objects=objects,source_materials=len(materials),source_texture_slots=sum(counts.values()),
            texture_pointer_states=dict(counts),source_array_objects=arrays,direct_array_slots=len(edges),
            referenced_array_objects=len({e[2] for e in edges}),direct_array_materials=len({e[0] for e in edges}),
            direct_array_shader_targets=len(groups))
        need(len(groups)<=MAX_SHADERS,"source_shader_budget")
        out["phase"]="typed_shader_property_and_program_census"
        properties=Counter(shader_states);program_states=Counter();program_slot_states=Counter()
        rows={};pairs={};codes={};consumers={};nsub=npass=0;budget_exceeded=False;total_code_bytes=0;total_stage_slots=0
        owners=defaultdict(list)
        for key in groups:owners[key[0]].append(key)
        for owner,keys in sorted(owners.items()):
            f=UnityPy.load(str(root/"Raft"/"Raft_Data"/owner)).file
            for key in sorted(keys):
                obj=f.objects.get(key[1])
                need(obj is not None and obj.type.name=="Shader","source_shader_identity")
                tree=obj.read_typetree();parsed=tree.get("m_ParsedForm")
                exact=0
                for _,name,_ in groups[key]:
                    label=property_state(parsed,name);properties[label]+=1;exact+=int(label=="exact_2darray")
                if not exact:
                    program_states["no_exact_array_property"]+=1;continue
                try:
                    sub,n,local,programs,paired=program_inventory(tree)
                except Exception:
                    program_states["original_program_link_or_pair_unproven"]+=1
                    program_slot_states["original_program_link_or_pair_unproven"]+=exact
                    continue
                nsub+=sub;npass+=n
                program_states["exact_linked_stage_inventory"]+=1
                program_slot_states["exact_linked_stage_inventory"]+=exact
                total_stage_slots+=len(local)
                additions={k:v for k,v in programs.items() if k not in codes}
                need(all(k not in codes or codes[k]==v for k,v in programs.items()),"source_digest_collision")
                if len(codes)+len(additions)>MAX_PROGRAMS or total_code_bytes+sum(map(len,additions.values()))>MAX_PROGRAM_BYTES or total_stage_slots>MAX_STAGE_SLOTS:
                    budget_exceeded=True
                if not budget_exceeded:
                    codes.update(additions);total_code_bytes+=sum(map(len,additions.values()))
                    rows[key]=local;pairs[key]=paired;consumers[key]=exact
                del tree
            del f
            gc.collect()
        need(sum(properties.values())==len(edges) and sum(program_states.values())==len(groups),"property_program_partition")
        out.update(source_array_shader_property_states=dict(properties),shader_program_inventory_states=dict(program_states),
            weighted_exact_array_property_program_states=dict(program_slot_states),linked_source_subshaders=nsub,
            linked_source_passes=npass,linked_stage_occurrences=total_stage_slots,translation_budget_exceeded=budget_exceeded,
            prior_same_export_target_identity_verified=False,prior_450_program_scope_equivalence_verified=False)
        if budget_exceeded:
            out["translation_status"]="not_attempted_complete_cohort_exceeds_bound"
        elif codes:
            out["phase"]="translate_direct_source_programs"
            results=translation.run_programs(codes,tmp)
            out.update(summarize_programs(codes,rows,pairs,results,consumers))
            out["translation_status"]="observed"
        else:out["translation_status"]="no_admitted_linked_source_programs"
        out["phase"]="source_rehash"
        need(verify_staged(root,known)==acquisition["original_bytes_verified"] and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["staged_source_rehash_exact"]=True
    out.update(status=PASS,phase="complete",private_stage_cleanup=True)

class Controls(unittest.TestCase):
    def test_typed_array(self):
        index={"a":{1:"Texture2DArray",2:"Texture2D",3:"Shader"}}
        m=[(("a",4),("a",3),[("x",("a",1)),("y",("a",2)),("z",None),("u",("missing",1)),("q",("a",99))])]
        counts,edges=partition(index,m)
        self.assertEqual(counts,{"typed_array":1,"other_original_class":1,"null":1,"external_owner_unstaged":1,"target_absent":1})
        self.assertEqual(len(edges),1)
        groups,states=shader_scope(index,edges);self.assertEqual(len(groups),1);self.assertFalse(states)
    def test_wrong_shader_class(self):
        groups,states=shader_scope({"a":{1:"Texture2DArray"}},[(("a",2),"x",("a",1),("a",1))])
        self.assertFalse(groups);self.assertEqual(states,{"shader_target_unproven":1})
    def test_unknown_shader_owner(self):
        groups,states=shader_scope({"a":{}},[(("a",2),"x",("a",1),("other",1))])
        self.assertFalse(groups);self.assertEqual(states,{"shader_owner_unstaged":1})
    def test_exact_array_property(self):
        p={"m_PropInfo":{"m_Props":[{"m_Name":"x","m_Type":4,"m_DefTexture":{"m_TexDim":5}}]}}
        self.assertEqual(property_state(p,"x"),"exact_2darray")
        self.assertEqual(property_state(p,"other"),"property_absent")
        p["m_PropInfo"]["m_Props"][0]["m_DefTexture"]["m_TexDim"]=2
        self.assertEqual(property_state(p,"x"),"other_texture_dimension")
    def test_duplicate_property(self):
        p={"m_PropInfo":{"m_Props":[{"m_Name":"x"},{"m_Name":"x"}]}}
        with self.assertRaisesRegex(ValueError,"shader_property_identity"):property_state(p,"x")
    def test_weighted_recovery(self):
        v=(1,"v");f=(0,"f");vk=(0,0,1,None,0);fk=(0,0,0,None,0);orphan=(0,1,0,None,0)
        c={v:b"v",f:b"f"};r={1:{vk:(b"",b"",v),fk:(b"",b"",f),orphan:(b"",b"",f)}}
        q=summarize_programs(c,r,{1:{(vk,fk)}},{v:translation.STATES[0],f:translation.STATES[3]},{1:2})
        self.assertEqual(q["weighted_stage_states"],{translation.STATES[0]:1,translation.STATES[3]:2})
        self.assertEqual(q["paired_variant_states"],{"pair_incomplete":1})
        self.assertEqual(q["unpaired_stage_counts"],{"fragment":1})
        self.assertEqual(q["weighted_source_array_consumer_states"],{"translation_incomplete":2})
    def test_no_missing_result(self):
        with self.assertRaisesRegex(ValueError,"recovery_population"):summarize_programs({(1,"v"):b"v"},{},{},{},{})
    def test_reject_cross_stage_pair(self):
        v=(1,"v");vk=(0,0,1,None,0)
        with self.assertRaisesRegex(ValueError,"pair_population"):
            summarize_programs({v:b"v"},{1:{vk:(b"",b"",v)}},{1:{(vk,vk)}},{v:translation.STATES[0]},{1:1})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_DIRECT_SOURCE_ARRAY_CONSUMER_RECOVERY",phase="start",
        assetripper_used=False,nuget_used=False,same_export_rejoin=False,prior_same_export_target_identity_verified=False,
        prior_450_program_scope_equivalence_verified=False,shaderlab_installed=False,unity=False,production=False,device=False,
        XAPK=False,original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-direct-array-source-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            actual(a,out)
    except Exception:out["rejection"]="private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_SOURCE_ARRAY_RECOVERY "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())

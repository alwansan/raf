"""Original 23-material decal program pairs. Private source only, no scene writes."""
from pathlib import Path
from collections import defaultdict
import hashlib
import json
import sys
from scripts import gt_particle_source_pairs as particle
from scripts.gt_runtime_keyword_contract import exact_independent_toggle_plan
from tools.gt_water_single_routes import recover as batch

need=batch.need
w=batch.wrapper
SHA="b3903c6f19500b233ed2c0f3f2fe7c46dae5782ab5f9f4fcbfa663f986ae4b0d"
COUNTS=(512,4,128,512)
GROUPS=(50,3,24,50)


def plan(data):
    with (data/"resources.assets").open("rb") as stream:
        owner=batch.SerializedFile(batch.EndianBinaryReader(stream))
        obj=owner.objects[890]
        need(str(owner.unity_version)=="2021.3.45f2" and obj.type.name=="Shader" and
             hashlib.sha256(obj.get_raw_data()).hexdigest()==SHA,"decal_identity")
        tree=obj.read_typetree()
    parsed=tree["m_ParsedForm"]
    table,=[w.records(x) for platform,x in w.decoded_platforms(tree) if platform==4]
    pairs,orphans,passes,programs=w.enumerate_all(parsed,table,variants=w.stage_variants,
        permutation=w.variant_key,linker=w.linked_program,topology=(4,1156,0,134),per_stage_variant_cap=512)
    w.keyword_routes(parsed,pairs,orphans,passes)
    layout,_=w.shaderlab_layout(parsed,passes,expected_property_count=19,
        allow_next23b_texture_hdr_flags=True,allow_original_per_renderer_and_drawer=True)
    need(layout.count(w.MARKER)==4,"layout")
    groups=[]
    for index,ps in enumerate(parsed["m_SubShaders"][0]["m_Passes"]):
        need(not any(k.upper()=="LIGHTMODE" for k,v in ps["m_State"]["m_Tags"]["tags"]),"unexpected_lightmode")
        by_key=defaultdict(list)
        for pair in pairs:
            if pair["pass"]!=index: continue
            refs=[]
            for stage,field in (("vs","progVertex"),("fs","progFragment")):
                row=pair[stage]
                bucket=row["player_bucket"]
                ordinal=row["bucket_ordinal"]
                meta=row["original_variant_metadata"]
                need(meta==ps[field]["m_PlayerSubPrograms"][bucket][ordinal],"stage_identity")
                parameter=ps[field]["m_ParameterBlobIndices"][bucket][ordinal]
                need(0<=parameter<len(table),"parameter")
                refs.append((row["program_ref"],bucket,parameter))
            key=tuple(sorted(parsed["m_KeywordNames"][i] for i in pair["vs"]["original_variant_metadata"]["m_KeywordIndices"]))
            by_key[tuple(refs)].append((key,pair))
        masks=[key for group in by_key.values() for key,_ in group]
        exact_independent_toggle_plan(masks)
        need(len(masks)==COUNTS[index] and len(by_key)==GROUPS[index],"route_counts")
        groups.append(list(by_key.values()))
    return layout,groups,passes,programs,table,parsed["m_Name"]


def build(data,root):
    layout,groups,passes,programs,table,name=plan(data)
    print("DECAL_PLAN",COUNTS,GROUPS,len(programs),flush=True)
    blocks=layout.split(w.MARKER)
    output=blocks[0]
    all_keys=[]
    failures=defaultdict(int)
    for index,rows in enumerate(groups):
        keys=[]
        bodies=[]
        for ordinal,group in enumerate(rows):
            pair=group[0][1]
            selected={pair[k]["program_ref"]:programs[pair[k]["program_ref"]] for k in ("vs","fs")}
            folder=root/("%d-%03d"%(index,ordinal))
            folder.mkdir()
            report={"phase":"start"}
            try:
                align=False
                try:
                    batch.recover_pair([pair],[],passes,selected,table,folder,report)
                except ValueError as exc:
                    if str(exc)!="register_mismatch": raise
                    align=True
                report["phase"]="shared_layout"
                body=particle.paired_blocks(folder,selected[pair["vs"]["program_ref"]]["source_code"],align)
                bodies.append(body)
                keys.extend((key,ordinal) for key,_ in group)
            except Exception as exc:
                reason=report["phase"]+":"+batch.failure(exc)
                if not failures[reason]:
                    print("DECAL_BLOCKED",index,ordinal,reason,flush=True)
                failures[reason]+=1
        print("DECAL_PASS",index,"pairs",len(bodies),"masks",len(keys),flush=True)
        if len(bodies)!=GROUPS[index]: continue
        masks=[key for key,_ in keys]
        names,_=exact_independent_toggle_plan(masks)
        pragmas=["#pragma multi_compile __ "+n for n in names if n!="INSTANCING_ON"]
        if "INSTANCING_ON" in names: pragmas.append("#pragma multi_compile_instancing")
        # Every branch maps back to one complete source mask. Only coalesce
        # identical DXBC pairs and original parameter references in this pass.
        lines=[]
        for i,(mask,ordinal) in enumerate(keys):
            condition=" && ".join(("" if n in mask else "!")+"defined("+n+")" for n in names)
            lines.extend([("#if " if i==0 else "#elif ")+condition,"#define RAFT_DECAL_PAIR "+str(ordinal)])
        lines.extend(["#else","#error unmapped_decal_mask","#endif"])
        for ordinal,body in enumerate(bodies):
            lines.extend([("#if " if ordinal==0 else "#elif ")+"RAFT_DECAL_PAIR == "+str(ordinal),body])
        lines.extend(["#else","#error unmapped_decal_pair","#endif","#undef RAFT_DECAL_PAIR"])
        output+=batch.remove_dxc(w.attach(w.MARKER,"\n".join(pragmas+lines)).encode()).decode()+blocks[index+1]
        all_keys.append(masks)
    print("DECAL_FAILURES",json.dumps(failures),flush=True)
    need(not failures and tuple(map(len,all_keys))==COUNTS,"decal_incomplete")
    w.verify_entrypoints(output,root,routes=all_keys)
    print("DECAL_HOST_VERIFIED",hashlib.sha256(output.encode()).hexdigest(),len(output.encode()),flush=True)
    return output,name,all_keys


if __name__=="__main__":
    data,root=map(Path,sys.argv[1:])
    root.mkdir()
    build(data,root)

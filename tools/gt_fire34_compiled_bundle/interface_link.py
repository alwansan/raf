"""Private exact source-signature -> serialized stage-interface census.

Location is an observed coordinate, never an identity. Missing debug or
semantic identity remains unresolved. Distinguish shape/coordinate mismatch
from missing producer; report only aggregate counts. No editor pipeline claim.
"""
from tools.gt_fire34_alpha_numeric import audit as n
from tools.gt_fire34_compiled_bundle.numeric_compare import input_aliases
from tools.gt_fire34_interstage_repair import semantic
from tools.gt_fire34_live_input_replay import audit as live
from tools.gt_fire34_interstage import audit as link
from tools.gt_fire34_vertex_abi.audit import fields
need=n.need
SAFE={"serialized_link_reference","serialized_link_stage","serialized_link_population","serialized_link_shape",
      "serialized_link_duplicate_coordinate","serialized_link_identity_conflict","serialized_link_route",
      "serialized_link_aba","serialized_link_negative"}
INTERP={"Flat","NoPerspective","Centroid","Sample","Patch","Invariant"}

def source_reference(a,shader,ref,text):
    vs=semantic.vertex_bodies(text);fs=live.bodies(text)
    maps=semantic.source_plan(a,shader,ref,vs,fs)
    links={}
    for active,(vm,fm) in maps.items():
        vf=link.output_fields(vs[active]);ff=fields(fs[active]);rows=[]
        for f,source in fm.items():
            v,=[k for k,x in vm.items() if x==source]
            typ=vf[v][0]
            need(typ==ff[f][0] and typ in ("float","float2","float3","float4"),"serialized_link_reference")
            width=int(typ[-1]) if typ[-1].isdigit() else 1
            need(vf[v][1:]==ff[f][1:],"serialized_link_reference")
            rows.append(dict(producer=v,consumer=f,width=width,generated=vf[v][1]+str(vf[v][2]),
                             source=source[0]+str(source[1]),category=source[0],index=source[1]))
        need(len(rows)==(2 if active==ref["active"] else 3),"serialized_link_reference")
        links[str(int(active))]=rows
    return links,maps

def symbols(field,sem,side):
    if side=="Input":return input_aliases(field,sem)|{"input."+field,"input_"+field,"in.var."+field,"in_"+field}
    return {field,sem,"stage_output."+field,"stage_output_"+field,"output."+field,"output_"+field,
            "out.var."+sem,"out_"+sem,"vs_"+sem,"out."+sem,"stage_output."+sem,"out.var."+field,"out_"+field}

def variables(asm,side):
    defs,rows,names,locations,components,builtins=n.parse(asm)
    entries=[a for _,op,a in rows if op=="OpEntryPoint"]
    need(len(entries)==1 and entries[0][0]==("Vertex" if side=="Output" else "Fragment"),"serialized_link_stage")
    interface=set(entries[0][3:]);out=[];unlocated=0
    for ident,(op,a) in defs.items():
        if op!="OpVariable" or len(a)<2 or a[1]!=side:continue
        need(ident in interface,"serialized_link_population")
        if ident in builtins:continue
        if ident not in locations:
            # Unity may use a gl_PerVertex block with member BuiltIns.
            p,ptr=defs[a[0]];need(p=="OpTypePointer" and ptr[0]==side,"serialized_link_shape")
            typ,mem=defs[ptr[1]]
            if typ=="OpTypeStruct" and mem and all(any(o=="OpMemberDecorate" and x[:3]==(ptr[1],str(i),"BuiltIn") for _,o,x in rows) for i in range(len(mem))):continue
            unlocated+=1;continue
        p,ptr=defs[a[0]];need(p=="OpTypePointer" and ptr[0]==side,"serialized_link_shape")
        _,width,kind=n.type_info(defs,ptr[1]);c=components.get(ident,0);loc=locations[ident]
        need(kind=="float" and type(loc) is int and loc>=0 and type(c) is int and 0<=c<=3 and c+width<=4,"serialized_link_shape")
        sem=[x[2] for _,o,x in rows if o in ("OpDecorateString","OpDecorateStringGOOGLE") and len(x)==3
             and x[0]==ident and x[1] in ("UserSemantic","HlslSemanticGOOGLE")]
        need(len(sem)<=1,"serialized_link_identity_conflict")
        interp=tuple(sorted(x[1] for _,o,x in rows if o=="OpDecorate" and len(x)==2 and x[0]==ident and x[1] in INTERP))
        out.append(dict(name=names.get(ident),semantic=sem[0] if sem else None,location=loc,component=c,width=width,kind=kind,interp=interp))
    occupied=[(r["location"],i) for r in out for i in range(r["component"],r["component"]+r["width"])]
    need(len(set(occupied))==len(occupied),"serialized_link_duplicate_coordinate")
    return out,unlocated

def identify(rows,field,sem,side):
    matches=[]
    aliases=symbols(field,sem,side)
    for r in rows:
        if r["name"] not in aliases and r["semantic"]!=sem:continue
        need(r["semantic"] is None or r["semantic"]==sem,"serialized_link_identity_conflict")
        matches.append(r)
    need(len(matches)<=1,"serialized_link_identity_conflict")
    return matches[0] if matches else None

def coords(row):return (row["location"],row["component"],row["width"],row["kind"])
def examine(vs,fs,expected,corrected=False):
    vo,vu=variables(vs,"Output");fi,fu=variables(fs,"Input")
    profiles=[];private=[]
    for j in expected:
        sem=j["source" if corrected else "generated"]
        v=identify(vo,j["producer"],sem,"Output")
        f=identify(fi,j["consumer"],sem,"Input")
        both=v is not None and f is not None
        same=both and coords(v)==coords(f)
        width=both and v["width"]==f["width"]==j["width"]
        coordinate_matches=[r for r in vo if f is not None and coords(r)==coords(f)]
        profiles.append(dict(producer_joined=v is not None,consumer_joined=f is not None,
                             both_joined=both,coordinate_equal=bool(same),width_equal=bool(width),
                             interpolation_equal=bool(both and v["interp"]==f["interp"]),
                             coordinate_matches_other_producer=bool(both and not same and coordinate_matches),
                             fragment_coordinate_has_producer=bool(coordinate_matches)))
        private.append((v,f))
    q={key:sum(row[key] for row in profiles) for key in profiles[0]}
    q.update(expected_links=len(expected),vertex_user_variables=len(vo),fragment_user_variables=len(fi),
             vertex_unlocated_variables=vu,fragment_unlocated_variables=fu,
             vertex_named_variables=sum(r["name"] is not None for r in vo),
             fragment_named_variables=sum(r["name"] is not None for r in fi))
    return q,private

def compare_arms(results,ref,out):
    expected=ref["interstage_links"];need(set(expected)=={"0","1"},"serialized_link_reference")
    summaries={};private={}
    for name,programs in results.items():
        summaries[name]=[];private[name]={}
        for active in (False,True):
            q,rows=examine(programs[(active,0)]["asm"],programs[(active,4)]["asm"],
                           expected[str(int(active))],name=="fixed_interstage")
            q["saved_route"]=active==ref["active"];summaries[name].append(q);private[name][active]=rows
    out.update(serialized_interface_cases=summaries,serialized_interface_expected_links=sum(q["expected_links"] for rows in summaries.values() for q in rows),
               serialized_interface_joined_links=sum(q["both_joined"] for rows in summaries.values() for q in rows),
               serialized_interface_coordinate_mismatch_links=sum(q["both_joined"]-q["coordinate_equal"] for rows in summaries.values() for q in rows),
               serialized_interface_observation_only=True)
    a=private["fixed_corrected"];b=private["fixed_restored"]
    need(a==b,"serialized_link_aba")
    active=ref["active"];baseline=a[active];literal=private["fixed_source"][active]
    out.update(serialized_interface_aba=True,
               saved_dynamic_literal_joined_pairs=sum(all(x is not None for x in (*v,*w)) for v,w in zip(baseline,literal)),
               saved_dynamic_literal_producer_coordinate_changes=sum(v[0] is not None and w[0] is not None and coords(v[0])!=coords(w[0]) for v,w in zip(baseline,literal)),
               saved_dynamic_literal_consumer_coordinate_changes=sum(v[1] is not None and w[1] is not None and coords(v[1])!=coords(w[1]) for v,w in zip(baseline,literal)))

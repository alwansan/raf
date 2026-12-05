"""Exact private source keyword domain and stage identity factorization.
No orphan pairing, inferred scope semantics, fallback route or Unity runtime
selection. Factorization is a declaration-planning measurement only.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import wm01_direct_multi_programs as programs
from tools.white_mesh_batch import wm01_direct_multi_route_layout as route
from tools.white_mesh_batch import wm01_direct_multi_native_bundle as prior
def need(ok):direct.need(ok,"multi_keyword_domain_contract")
def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47464809425.json").read_text());s=a["stage"];q=a["observation"]
    need(a["run"]==47464809425 and a["job"]==145498878865 and a["head"]=="87ad0c194576258a490ebc1ae191b3e2ec460bb8" and a["conclusion"]=="success" and a["authored_controls"]==15 and a["artifact"]["id"]==15909675439)
    need(s["source_owners_rehashed"] is True and s["multi_native_providers_rehashed"]==4 and s["multi_native_mips"]==113 and s["multi_native_bytes"]==16777416 and s["multi_native_material_keywords"]==[0,2,1])
    need(q["status"]=="OBSERVED_ORIGINAL_MULTI_NATIVE_TEXTURE_BUNDLE" and q["texture_rows_exact"]==10 and q["mips_exact"]==113 and q["raw_bytes_exact"]==16777416 and q["original_material_binding_verified"] is False)
    from tools.white_mesh_batch.wm01_direct_multi_draw_inputs import history as compiler_history
    compiler_history()
def domain(keys,flags):
    """Partition observed variable axes by pairwise dependency, then require
    exact Cartesian cardinality. Higher-order correlations remain unresolved.
    No invented routes, no declaration emitted from an incomplete factorization.
    """
    keys=set(map(frozenset,keys));need(bool(keys) and len(keys)<=1024)
    used=set().union(*keys);fixed=set.intersection(*(set(k) for k in keys))
    need(all(type(i) is int and 0<=i<len(flags) for i in used))
    variable=sorted(used-fixed);parent={i:i for i in variable}
    def find(x):
        while parent[x]!=x:x=parent[x]
        return x
    def join(a,b):parent[find(a)]=find(b)
    for j,i in enumerate(variable):
        for k in variable[j+1:]:
            seen={(i in x,k in x) for x in keys}
            if len(seen)!=4:join(i,k)
    groups={}
    for i in variable:groups.setdefault(find(i),set()).add(i)
    product=1;shape=[]
    for g in sorted(groups.values(),key=lambda x:min(x)):
        projected={k&g for k in keys};product*=len(projected)
        shape.append(dict(axes=len(g),choices=len(projected),empty_choice=frozenset() in projected,
            one_hot=all(len(k)<=1 for k in projected),flag_population=dict(Counter(str(flags[i]) for i in g))))
    exact=product==len(keys)
    return dict(observed_sets=len(keys),used_axes=len(used),fixed_axes=len(fixed),fixed_flag_population=dict(Counter(str(flags[i]) for i in fixed)),
        variable_axes=len(variable),groups=shape,cartesian_cardinality=product,cartesian_exact=exact,
        one_hot_declaration_shape_possible=exact and all(x["one_hot"] and len(x["flag_population"])==1 for x in shape))
def stage_axes(mapping,flags):
    axes=sorted(set().union(*mapping));stats=Counter()
    for i in axes:
        off=[k for k in mapping if i not in k];same=changed=0
        for k in off:
            on=k|{i}
            if on in mapping:
                if mapping[k]==mapping[on]:same+=1
                else:changed+=1
        c="mixed" if same and changed else "identity_changed" if changed else "identity_unchanged" if same else "no_exact_toggle_witness"
        stats[f"flag_{flags[i]}_{c}"]+=1
    return dict(axis_count=len(axes),toggle_witness_classes=dict(sorted(stats.items())))
def projection(p,v,f,material_sets,flags):
    universe=set().union(*material_sets)
    result=[]
    for want in material_sets:
        entry={}
        for label,scope in (("saved_union",universe),("flag0_all",{i for i,b in enumerate(flags) if b==0}),("flag1_all",{i for i,b in enumerate(flags) if b==1}),("all_source_axes",set(range(len(flags))))):
            # The two flag byte values are raw classes, NOT assumed global/local.
            accept=lambda k:k&scope==want&scope
            entry[label]=dict(paired=sum(accept(k) for k in p),orphan_vs=sum(accept(k) for k in v-p),orphan_fs=sum(accept(k) for k in f-p))
        result.append(entry)
    return result
def observe(a,root,paths,records,rows,materials,shader,out,*,shadow_hook=None,program_hook=None):
    import UnityPy
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.w1_recover_graphics_programs import decoded_platforms,records as program_records
    from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
    from tools.gt_top_original_renderer import probe as graph
    from scripts.gt_original_921_shaderlab import PASS_MODES,ENGINE_FIXED_KEYWORDS
    need(out["multi_metadata_closure_complete"] is True)
    row=closure.select_multi(rows,materials);refs=[tuple(x) for x in row["material_refs"]];need(row["material_slot"]==0 and len(refs)==3)
    cache={}
    def file(n):
        if n not in cache:cache[n]=UnityPy.load(str(paths[n])).file
        return cache[n]
    def obj(k,typ):
        o,why=closure.typed_key(file,paths,k,typ);need(why=="typed");return o
    keys=[];saved=[]
    for k in refs[1:]:
        t=obj(k,"Material").read_typetree()
        keys.append(resolve_pointer(k[0],[e.path for e in file(k[0]).externals],t["m_Shader"]))
        saved.append(set(graph.keywords(t)))
    need(keys[0]==keys[1]!=shader and keys[0] is not None)
    tree=obj(keys[0],"Shader").read_typetree();parsed=tree["m_ParsedForm"];names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    need(len(names)==len(set(names))==len(flags)==37 and Counter(flags)=={0:27,1:10} and all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*",n) for n in names))
    need([len(x) for x in saved]==[2,1] and all(x<=set(names) for x in saved))
    wanted=[{names.index(n) for n in s} for s in saved]
    tables=[program_records(x) for platform,x in decoded_platforms(tree) if platform==4];need(len(tables)==1);table=tables[0]
    distinct,routes=programs.gather(parsed,table,out,variants=stage_variants,permutation=variant_key,linker=linked_program)
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==len(routes)==7)
    out["phase"]="multi_keyword_exact_domain"
    measurements=[];valid={n.casefold():n for n in (*PASS_MODES,"Always","Meta","MotionVectors","Vertex","VertexLM","VertexLMRGBM","PrepassBase","PrepassFinal","DepthOnly","DepthNormals")}
    for pi,((v,f,p,ov,of),pas) in enumerate(zip(routes,passes,strict=True)):
        def map_stage(data):
            d={}
            for k,r in data.items():
                key=frozenset(route.keyword_key(k,len(names)));need(key not in d)
                d[key]=(r["ident"],hashlib.sha256(table[r["parameter_index"]][1]).hexdigest())
            return d
        vv=map_stage(v);ff=map_stage(f);pairs={frozenset(route.keyword_key(k,len(names))) for k in p}
        need(set(vv)&set(ff)==pairs and len(pairs)==len(p) and len(set(vv)-pairs)==len(ov) and len(set(ff)-pairs)==len(of))
        entries=pas["m_State"]["m_Tags"]["tags"]
        modes=[value for tag,value in entries if tag.casefold()=="lightmode"]
        mode="Untagged" if not modes else valid.get(modes[0].casefold(),"Other") if len(modes)==1 else "Ambiguous"
        # Test the previously admitted four-pass engine-fixed rule only where
        # exact source LightMode supports it. No automatic scope interpretation.
        fixed={names.index(n) for n in ENGINE_FIXED_KEYWORDS[PASS_MODES.index(mode)] if n in names} if mode in PASS_MODES else set()
        active=fixed&set().union(*pairs)
        fixed_exact=all(active<=k for k in pairs)
        engine_count=len({k-active for k in pairs}) if fixed_exact else None
        measurements.append(dict(pass_ordinal=pi,light_mode=mode,paired_domain=domain(pairs,flags),vertex_domain=domain(vv,flags),fragment_domain=domain(ff,flags),
            vertex_toggle=stage_axes(vv,flags),fragment_toggle=stage_axes(ff,flags),material_projections=projection(pairs,set(vv),set(ff),wanted,flags),
            known_engine_fixed_axes=len(active),known_engine_fixed_rule_exact=fixed_exact and mode in PASS_MODES,known_engine_projection_count=engine_count))
    if shadow_hook is not None:shadow_hook(names,flags,wanted,routes,measurements,out)
    if program_hook is not None:program_hook(parsed,table,distinct,routes,root,measurements,out)
    counts=[[m["material_projections"][i]["saved_union"]["paired"] for i in range(2)] for m in measurements]
    need(counts==[[24,16],[39,26],[0,0],[24,16],[12,8],[30,20],[0,0]])
    out.update(multi_keyword_domains=measurements,multi_keyword_domain_measurement_complete=True,
        multi_keyword_saved_raw_flag_counts=[dict(Counter(str(flags[i]) for i in s)) for s in wanted],
        multi_keyword_projected_pair_counts=counts,multi_keyword_full_pairs=sum(m["paired_domain"]["observed_sets"] for m in measurements),
        multi_keyword_engine_route_selected=False,multi_keyword_orphans_paired=False,multi_keyword_scope_semantics_verified=False,multi_keyword_pragmas_admitted=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();history()
    a=SimpleNamespace(**vars(a),multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            direct.run(a,o,multi_geometry_hook=observe)
            need(o["source_owners_rehashed"] is True and o["multi_keyword_full_pairs"]==524)
            o["status"]="OBSERVED_ORIGINAL_MULTI_KEYWORD_DOMAINS"
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_KEYWORD_DOMAINS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ORIGINAL_MULTI_KEYWORD_DOMAINS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_one_hot(self):
        q=domain([(),(0,),(1,),(2,),(0,2),(1,2)],[0,0,1]);self.assertTrue(q["cartesian_exact"]);self.assertTrue(q["one_hot_declaration_shape_possible"]);self.assertEqual(q["cartesian_cardinality"],6)
    def test_higher_order_correlation(self):
        q=domain([(),(0,1),(0,2),(1,2)],[0,0,0]);self.assertFalse(q["cartesian_exact"]);self.assertFalse(q["one_hot_declaration_shape_possible"])
    def test_toggle_identity(self):
        q=stage_axes({frozenset():("a",0),frozenset({0}):("a",0),frozenset({1}):("a",1)},[0,1]);self.assertEqual(q["toggle_witness_classes"],{"flag_0_identity_unchanged":1,"flag_1_identity_changed":1})
    def test_orphan_projection(self):
        a=frozenset({0});b=frozenset({0,1})
        q=projection({a},{a,b},{a},[{0},{1}],[0,1])
        self.assertEqual(q[0]["saved_union"],dict(paired=1,orphan_vs=0,orphan_fs=0));self.assertEqual(q[0]["flag0_all"]["orphan_vs"],1)
if __name__=="__main__":raise SystemExit(main())

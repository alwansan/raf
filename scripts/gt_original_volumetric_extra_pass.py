"""Recover original BilateralBlur pass ordinal12 DXBC privately (not vendor synthesis).
Authenticates the entire 165 Shader48 name population in 14 immutable owners.
Translate every distinct linked VS/FS of this original pass. No private program,
path ID, name indices, shader code, bindings, or raw source payload is emitted.
"""
import argparse,contextlib,hashlib,io,json,tempfile,unittest
from pathlib import Path
from scripts.gt_original_postfx_vendor_topology import need,original_counts,manifest,fingerprint,safe,SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key,reflection,interfaces_match

TARGET="Hidden/BilateralBlur"
LIMIT=96
FLAGS=dict(original_extra_pass_candidate_equivalence_verified=False,original_runtime_keyword_selection_verified=False,
    original_parameter_semantics_verified=False,original_numeric_or_visual_equivalence_verified=False,
    original_export_verified=False,original_identifiers_exported=False,original_payload_exported=False,
    unity=False,production=False,device=False,XAPK=False)

def select(tree):
    need(tree.get("m_ParsedForm",{}).get("m_Name")==TARGET,"target_name")
    need(original_counts(tree)==[13],"original_pass_shape")
    return tree["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][12]

def routes(p,entries,link=linked_program):
    need(type(p) is dict and p.get("m_Type")==0 and type(p["m_Type"]) is int,"normal_pass")
    route={1:{},0:{}};programs={};param=[0,0];legacy=[0,0];kw=[0,0]
    for field,stage,slot in (("progVertex",1,0),("progFragment",0,1)):
        program=p.get(field);need(type(program) is dict,"stage_program")
        vv=stage_variants(program);need(0<len(vv)<=LIMIT,"stage_population")
        for bucket,ix,metadata in vv:
            need(type(metadata) is dict,"stage_metadata")
            key=(bucket,variant_key(metadata))
            need(key not in route[stage],"duplicate_route")
            dxbc,_=link(metadata,entries,stage)
            need(type(dxbc) is bytes and 0<len(dxbc)<=16*1024*1024,"program_size")
            digest=hashlib.sha256(dxbc).hexdigest()
            ref=(stage,digest)
            need(ref not in programs or programs[ref]==dxbc,"digest_collision")
            programs[ref]=dxbc;route[stage][key]=ref
            if any(metadata.get(k) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")):kw[slot]+=1
            if bucket is None:legacy[slot]+=1
            else:
                pi=program.get("m_ParameterBlobIndices");players=program.get("m_PlayerSubPrograms")
                need(type(pi) is list and len(pi)==len(players) and type(pi[bucket]) is list and len(pi[bucket])==len(players[bucket]),"parameter_index_shape")
                n=pi[bucket][ix]
                need(type(n) is int and 0<=n<len(entries),"parameter_index_bound")
                param[slot]+=1
    keys=set(route[1])&set(route[0])
    return route,programs,keys,dict(vertex_routes=len(route[1]),fragment_routes=len(route[0]),
        exact_paired_routes=len(keys),unmatched_vertex_routes=len(route[1])-len(keys),unmatched_fragment_routes=len(route[0])-len(keys),
        distinct_vertex_programs=sum(s==1 for s,_ in programs),distinct_fragment_programs=sum(s==0 for s,_ in programs),
        stage_columns=["vertex","fragment"],parameter_index_admitted=param,legacy_route_counts=legacy,keyword_route_counts=kw)

def recover(p,entries,private,link=linked_program,convert=translate,reflect=reflection):
    route,programs,keys,summary=routes(p,entries,link)
    outcomes={};counts=[[0]*5 for _ in range(2)]
    for i,(ref,code) in enumerate(programs.items()):
        stage=ref[0];slot=0 if stage==1 else 1;target=private/str(i);target.mkdir(mode=0o700)
        r=convert(code,stage,target)
        counts[slot][0]+=1
        counts[slot][1]+=int(r["vulkan11_valid"] is True)
        counts[slot][2]+=int(r["hlsl_recovered"] is True)
        counts[slot][3]+=int(r["roundtrip_vulkan11_valid"] is True)
        if not (r["vulkan11_valid"] is True and r["hlsl_recovered"] is True and r["roundtrip_vulkan11_valid"] is True):continue
        try:
            a,b=reflect(target/"original.spv"),reflect(target/"roundtrip.spv")
        except (ValueError,TypeError,KeyError,OSError):continue
        counts[slot][4]+=1;outcomes[ref]=(a,b)
    original_pair=roundtrip_pair=resource_equal=interface_equal=0
    for a,b in outcomes.values():
        resource_equal+=int(a["resource_slots"]==b["resource_slots"])
        interface_equal+=int(a["inputs"]==b["inputs"] and a["outputs"]==b["outputs"])
    both=0
    for k in keys:
        v,f=route[1][k],route[0][k]
        if v not in outcomes or f not in outcomes:continue
        both+=1
        original_pair+=int(interfaces_match(outcomes[v][0],outcomes[f][0]))
        roundtrip_pair+=int(interfaces_match(outcomes[v][1],outcomes[f][1]))
    summary.update(translation_columns=["distinct_attempted","vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid","both_reflections_admitted"],
        translation_counts=counts,paired_routes_both_reflected=both,original_pair_interface_matches=original_pair,
        roundtrip_pair_interface_matches=roundtrip_pair,distinct_resource_slot_equal=resource_equal,
        distinct_stage_interface_equal=interface_equal,all_stage_translations_valid=all(len(set(c[:4]))==1 and c[0]>0 for c in counts))
    return summary

def run(a):
    prior=json.loads(a.prior.read_text(encoding="utf-8"));o=prior["observed"]
    need(prior["run"]==48260227661 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] is True and prior["private_cleanup_pass"] is True,"prior_receipt")
    row=o["rows"][0]
    need(o["original_shader_objects"]==165 and o["original_owners_rehashed"]==14 and row["original_subshader_pass_counts"]==[13] and row["upstream_subshader_pass_counts"]==[12] and row["candidate_subshader_pass_counts"]==[13] and not o["original_extra_pass_program_verified"],"prior_shape")
    import UnityPy
    r=manifest(a.zip2);pins={};matches=[];n=0
    for owner,pin in SHADER_OWNERS.items():
        p=a.source/owner;safe(p);need(r.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(p)==pin,"original_pin")
        pins[p]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for obj in env.file.objects.values():
                if obj.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"source_population")
                tree=obj.read_typetree(check_read=True);name=tree.get("m_ParsedForm",{}).get("m_Name")
                need(type(name) is str and 0<len(name)<=1024 and not any(c in name for c in "\0\r\n"),"source_name")
                if name==TARGET:matches.append(tree)
            del env
        need(fingerprint(p)==pin,"original_rehash")
    need(n==ORIGINAL_SHADER_OBJECTS and len(matches)==1,"source_population")
    tree=matches[0];p=select(tree)
    tables=[records(segments) for platform,segments in decoded_platforms(tree) if platform==4]
    need(len(tables)==1 and bool(tables[0]),"d3d11_table")
    with tempfile.TemporaryDirectory(prefix="gt-volumetric-private-",dir=a.private) as temp:
        summary=recover(p,tables[0],Path(temp))
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"original_rehash")
    return dict(status="OBSERVED_ORIGINAL_VOLUMETRIC_EXTRA_PASS_PROGRAMS",original_shader_objects=n,
        original_owners_rehashed=len(pins),original_owner_bytes=sum(x[0] for x in pins.values()),
        original_pass_count=13,original_pass_ordinal=12,original_d3d11_table_count=1,
        prior_topology_admitted=True,source_rehashed=True,original_extra_pass_not_vendor_derived=True,**summary,**FLAGS)

class Controls(unittest.TestCase):
    def meta(self,i,k=()):
        return {"m_BlobIndex":i,"m_KeywordIndices":list(k)}
    def fixture(self):
        return {"m_Type":0,"progVertex":{"m_SubPrograms":[self.meta(0),self.meta(1,(2,))]},
                "progFragment":{"m_SubPrograms":[self.meta(2),self.meta(3,(2,))]}}
    def link(self,m,t,s):
        return bytes([s,m["m_BlobIndex"]]),{}
    def test_select(self):
        p=self.fixture();t={"m_ParsedForm":{"m_Name":TARGET,"m_SubShaders":[{"m_Passes":[p]*13}]}}
        self.assertIs(select(t),p)
        t["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"].pop()
        with self.assertRaisesRegex(ValueError,"original_pass_shape"):select(t)
    def test_routes(self):
        _,p,k,q=routes(self.fixture(),[0]*4,self.link)
        self.assertEqual(len(k),2);self.assertEqual(len(p),4);self.assertEqual(q["legacy_route_counts"],[2,2])
    def test_no_pair_by_ordinal(self):
        p=self.fixture();p["progFragment"]["m_SubPrograms"][1]=self.meta(3,(3,))
        _,_,_,q=routes(p,[0]*4,self.link)
        self.assertEqual((q["exact_paired_routes"],q["unmatched_vertex_routes"],q["unmatched_fragment_routes"]),(1,1,1))
    def test_duplicate_route(self):
        p=self.fixture();p["progVertex"]["m_SubPrograms"][1]=self.meta(1)
        with self.assertRaisesRegex(ValueError,"duplicate_route"):routes(p,[0]*4,self.link)
    def test_shared_distinct(self):
        p=self.fixture();p["progVertex"]["m_SubPrograms"][1]=self.meta(0,(2,))
        _,_,_,q=routes(p,[0]*4,self.link);self.assertEqual(q["distinct_vertex_programs"],1)
    def test_player_parameter(self):
        p=self.fixture();p["progVertex"]={"m_PlayerSubPrograms":[[self.meta(0)]],"m_ParameterBlobIndices":[[3]]}
        _,_,_,q=routes(p,[0]*4,self.link);self.assertEqual(q["parameter_index_admitted"],[1,0]);self.assertEqual(q["exact_paired_routes"],0)
    def test_bad_parameter(self):
        p=self.fixture();p["progVertex"]={"m_PlayerSubPrograms":[[self.meta(0)]],"m_ParameterBlobIndices":[[4]]}
        with self.assertRaisesRegex(ValueError,"parameter_index_bound"):routes(p,[0]*4,self.link)
    def test_invalid_stage(self):
        p=self.fixture();p["progVertex"]["m_SubPrograms"]=[]
        with self.assertRaisesRegex(ValueError,"stage_population"):routes(p,[0]*4,self.link)
    def test_non_normal(self):
        p=self.fixture();p["m_Type"]=2
        with self.assertRaisesRegex(ValueError,"normal_pass"):routes(p,[0]*4,self.link)
    def test_converter_partial(self):
        def conv(c,s,p):
            good=c[1]!=3
            return dict(vulkan11_valid=good,hlsl_recovered=good,roundtrip_vulkan11_valid=good)
        def refl(p):return {"inputs":[],"outputs":[],"resource_slots":{}}
        with tempfile.TemporaryDirectory() as t:
            q=recover(self.fixture(),[0]*4,Path(t),self.link,conv,refl)
        self.assertFalse(q["all_stage_translations_valid"]);self.assertEqual(q["translation_counts"],[[2,2,2,2,2],[2,1,1,1,1]]);self.assertEqual(q["paired_routes_both_reflected"],1)
    def test_converter_exact(self):
        def conv(c,s,p):return dict(vulkan11_valid=True,hlsl_recovered=True,roundtrip_vulkan11_valid=True)
        def refl(p):return {"inputs":[],"outputs":[],"resource_slots":{}}
        with tempfile.TemporaryDirectory() as t:
            q=recover(self.fixture(),[0]*4,Path(t),self.link,conv,refl)
        self.assertTrue(q["all_stage_translations_valid"]);self.assertEqual(q["original_pair_interface_matches"],2);self.assertEqual(q["distinct_resource_slot_equal"],4)
        self.assertNotIn("m_BlobIndex",json.dumps(q))
    def test_scope(self):
        self.assertTrue(all(x is False for x in FLAGS.values()))

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","prior","private","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_ORIGINAL_VOLUMETRIC_EXTRA_PASS_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        need(all(getattr(a,k) is not None for k in ("source","zip2","prior","private","output")),"args")
        for p in (a.source,a.zip2,a.prior,a.private,a.output):safe(p)
        need(a.private.is_dir() and not a.output.exists() and not a.output.is_relative_to(a.source) and not a.output.is_relative_to(a.zip2) and not a.output.is_relative_to(a.private),"scope")
        q=run(a)
        with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
        print("GT_ORIGINAL_VOLUMETRIC_EXTRA_PASS "+json.dumps(q,sort_keys=True))
        # An observed partial translation is diagnostic evidence, not success.
        return 0 if q["all_stage_translations_valid"] and q["exact_paired_routes"]>0 else 2
    except Exception as e:
        allowed={"args","scope","prior_receipt","prior_shape","original_pin","original_rehash","source_population","source_name","target_name","original_pass_shape","d3d11_table","normal_pass","stage_program","stage_population","stage_metadata","duplicate_route","program_size","digest_collision","parameter_index_shape","parameter_index_bound"}
        error=e.args[0] if isinstance(e,ValueError) and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allowed else type(e).__name__
        print("GT_ORIGINAL_VOLUMETRIC_EXTRA_PASS_INCONCLUSIVE="+error);return 2
if __name__=="__main__":raise SystemExit(main())

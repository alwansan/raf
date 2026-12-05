"""Private same-instance original material/texture-reference fidelity.
No names, paths, GUIDs, source values, payloads or shader source leave this gate.
The prior complete graph is replayed only to obtain identities for this new gate.
"""
import unittest
from collections import Counter,defaultdict
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays.flagged_export_empty_keyword_repair import keyword_state

def need(ok,code):gate.need(ok,code)

def classify_slot(src,exp,owner,export_guid,resolve,targets,uv_equal):
    sp,suv=src; ep,euv=exp
    if not uv_equal(suv,euv):return "uv_drift",None
    file_id,path_id=sp;fid,guid,kind=ep
    if path_id==0:
        return ("exact_null",None) if file_id==0 and ep==(0,gate.ZERO,0) else ("null_drift",None)
    key=resolve(owner,{"m_FileID":file_id,"m_PathID":path_id})
    if key is None or key not in targets:return "source_or_trace_unproved",None
    expected=targets[key]
    if kind==0:
        actual=(export_guid,fid) if guid==gate.ZERO and fid else None
    elif kind in (2,3) and guid!=gate.ZERO and fid:
        actual=(guid,fid)
    else:actual=None
    if actual!=expected:return "texture_pointer_drift",None
    return "exact_nonnull",key

def compare_material(src,actual,key,export_guid,resolve,targets,normalize,uv_equal,compare,keyword_state):
    counts=Counter();linked=set()
    try:
        before=normalize(src["m_SavedProperties"]["m_TexEnvs"])
        after=normalize(actual["m_SavedProperties"]["m_TexEnvs"],exported=True)
        counts["source_texenv_rows"]+=len(before);counts["export_texenv_rows"]+=len(after)
        counts["missing_texenv_rows"]+=len(before.keys()-after.keys())
        counts["extra_texenv_rows"]+=len(after.keys()-before.keys())
        for name in before.keys()&after.keys():
            state,target=classify_slot(before[name],after[name],key[0],export_guid,resolve,targets,uv_equal)
            counts[state]+=1
            if target is not None:linked.add(target)
        if set(before)==set(after) and counts["exact_null"]+counts["exact_nonnull"]==len(before):
            counts["materials_all_texenv_exact"]+=1
    except (KeyError,TypeError,ValueError,OverflowError):counts["texenv_schema_unproved"]+=1
    try:
        for field,n in compare(src,actual).items():
            need(field in ("color","float","int") and type(n) is int and n>=0,"material_count")
            counts["exact_saved_"+field+"_rows"]+=n
        counts["materials_all_numeric_exact"]+=1
    except (KeyError,TypeError,ValueError,OverflowError):counts["material_numeric_mismatch_or_unproved"]+=1
    try:
        _,_,sv,si=keyword_state(src);_,_,ev,ei=keyword_state(actual)
        counts["source_valid_keyword_occurrences"]+=len(sv);counts["source_invalid_keyword_occurrences"]+=len(si)
        counts["export_valid_keyword_occurrences"]+=len(ev);counts["export_invalid_keyword_occurrences"]+=len(ei)
        counts["source_empty_valid_keyword_materials"]+=int(not sv)
        counts["materials_valid_keywords_exact" if sv==ev else "material_valid_keyword_drift"]+=1
        counts["materials_invalid_keywords_exact" if si==ei else "material_invalid_keyword_drift"]+=1
        counts["materials_saved_keyword_partition_exact" if (sv,si)==(ev,ei) else "material_keyword_partition_drift"]+=1
    except (KeyError,TypeError,ValueError):counts["material_keyword_unproved"]+=1
    return counts,linked

def audit(root,plan,w1,b02,project,resolve):
    import UnityPy
    from tools.gt_top_resource_closure import probe
    from scripts.gt_particle108_local_texture_document import strict_mapping
    from scripts.gt_material_route_values import compare
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    matkeys={tuple(row["material"]) for row in plan["rows"]}
    texkeys={tuple(k) for k in plan["texture_targets"]}
    need(len(matkeys)==16 and len(texkeys)==49,"material_closure_scope")
    need(w1.get("export_instance")==b02.get("export_instance"),"material_closure_instance")
    grouped=defaultdict(set)
    for k in matkeys|texkeys:grouped[k[0]].add(k[1])
    materials={};tex_classes={};externals={}
    for owner,ids in sorted(grouped.items()):
        f=UnityPy.load(str(root/"Raft_Data"/owner)).file
        externals[owner]=[x.path for x in f.externals]
        for pid in sorted(ids):
            k=(owner,pid);o=f.objects.get(pid)
            if k in matkeys:
                need(o is not None and o.type.name=="Material","material_source_type")
                materials[k]=o.read_typetree(check_read=False)
            else:
                need(o is not None and o.type.name in ("Texture2D","Texture2DArray"),"texture_source_type")
                tex_classes[k]=28 if o.type.name=="Texture2D" else 187
        del f
    need(len(materials)==16 and len(tex_classes)==49,"material_source_population")
    requested_m={(21,*k) for k in matkeys};requested_t={(cls,*k) for k,cls in tex_classes.items()}
    mt,mb,mc=gate.trace_index(w1,{21},requested_m)
    tt,tb,tc=gate.trace_index(b02,{28,187},requested_t)
    target_keys={k[1:]:v for k,v in tt.items()}
    # Do not let distinct typed original objects alias one native target.
    need(not mb and not tb and len(mt)==16 and len(tt)==49 and len(set(mt.values())|set(tt.values()))==65,"material_texture_trace_identity")
    paths=probe.file_index(project,{v[0] for v in mt.values()}|{v[0] for v in tt.values()})
    counts=Counter();linked=set()
    for k,source in sorted(materials.items()):
        guid,fid=mt[(21,*k)]
        try:
            native=strict_mapping(probe.document(paths[guid][0],fid,21))
            need(set(native)=={"Material"} and type(native["Material"]) is dict,"material_native_document")
            c,l=compare_material(source,native["Material"],k,guid,lambda owner,ptr:resolve(owner,externals[owner],ptr),target_keys,normalize_texenvs,probe.uv_equal,compare,keyword_state)
            counts.update(c);linked.update(l);counts["typed_material_documents"]+=1
        except (KeyError,TypeError,ValueError,OverflowError,OSError):counts["material_native_document_unproved"]+=1
    counts["source_texture2d_targets"]=sum(c==28 for c in tex_classes.values())
    counts["source_texture_array_targets"]=sum(c==187 for c in tex_classes.values())
    counts["texture_targets_with_export_file_meta"]=sum(v[0] in paths for v in tt.values())
    counts["texture_targets_linked_exact"]=len(linked)
    exact=counts["typed_material_documents"]==counts["materials_all_texenv_exact"]==counts["materials_all_numeric_exact"]==counts["materials_saved_keyword_partition_exact"]==16 and len(linked)==49 and counts["texture_targets_with_export_file_meta"]==49
    return dict(material_closure_observed=True,material_texture_trace_count=65,material_closure_counts=dict(counts),all_serialized_material_values_and_texture_edges_exact=exact,actual_texture_payload_verified=False,actual_texture_native_document_class_verified=False)

class Controls(unittest.TestCase):
    def test_exact_and_wrong_targets(self):
        uv=(1,1,0,0);a=((0,3),uv);b=((5,"2"*32,2),uv);t={("a",3):("2"*32,5)}
        f=lambda owner,p: (owner,p["m_PathID"])
        eq=lambda x,y:x==y
        self.assertEqual(classify_slot(a,b,"a","1"*32,f,t,eq),("exact_nonnull",("a",3)))
        self.assertEqual(classify_slot(a,((6,"2"*32,2),uv),"a","1"*32,f,t,eq)[0],"texture_pointer_drift")
        self.assertEqual(classify_slot(a,b,"a","1"*32,f,{},eq)[0],"source_or_trace_unproved")
        self.assertEqual(classify_slot(a,((5,"2"*32,2),(0,0,0,0)),"a","1"*32,f,t,eq)[0],"uv_drift")
    def test_null_and_local(self):
        uv=(1,1,0,0);f=lambda owner,p:(owner,p["m_PathID"]);eq=lambda x,y:x==y
        self.assertEqual(classify_slot(((0,0),uv),((0,gate.ZERO,0),uv),"a","1"*32,f,{},eq)[0],"exact_null")
        self.assertEqual(classify_slot(((1,0),uv),((0,gate.ZERO,0),uv),"a","1"*32,f,{},eq)[0],"null_drift")
        self.assertEqual(classify_slot(((0,3),uv),((5,gate.ZERO,0),uv),"a","1"*32,f,{("a",3):("1"*32,5)},eq)[0],"exact_nonnull")
    def test_keyword_partitions(self):
        s={"m_SavedProperties":{"m_TexEnvs":{}},"m_ValidKeywords":[],"m_InvalidKeywords":["ORIGINAL"]}
        a={"m_SavedProperties":{"m_TexEnvs":{}},"m_ValidKeywords":[],"m_InvalidKeywords":["EXTRA"]}
        def result():return compare_material(s,a,("a",1),"1"*32,None,{},lambda v,**kw:v,lambda x,y:x==y,lambda x,y:{"color":0,"float":0,"int":0},keyword_state)[0]
        c=result();self.assertEqual(c["materials_valid_keywords_exact"],1);self.assertEqual(c["material_invalid_keyword_drift"],1);self.assertEqual(c["materials_saved_keyword_partition_exact"],0)
        a["m_InvalidKeywords"]=["ORIGINAL"];self.assertEqual(result()["materials_saved_keyword_partition_exact"],1)
    def test_missing_numeric_and_texenv_not_accepted(self):
        def fail(a,b):raise ValueError("private")
        s={"m_SavedProperties":{"m_TexEnvs":{"a":((0,0),(1,1,0,0))}}}
        a={"m_SavedProperties":{"m_TexEnvs":{}}}
        counts,_=compare_material(s,a,("a",1),"1"*32,None,{},lambda v,**kw:v,lambda x,y:x==y,fail,lambda v:({},Counter(),frozenset(),frozenset()))
        self.assertEqual(counts["missing_texenv_rows"],1)
        self.assertEqual(counts["materials_all_texenv_exact"],0)
        self.assertEqual(counts["material_numeric_mismatch_or_unproved"],1)

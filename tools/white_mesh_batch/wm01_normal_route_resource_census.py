"""Conservative private source-signature resource census for selected WM01 pairs.

OpSampledImage constructs a sampled-image operand; it does not establish that
a sample instruction ran, which channels were consumed, or runtime binding.
Use only with a same-run independently admitted source packet and scene
catalog, and privately captured exact module-pair identity.
"""
import collections
import unittest

TARGET="_BumpMap"
STAGES=("0","4")
STATES=("named_pair","named_direct_access","named_both","named_no_observed_access","not_named","unknown")

def need(ok):
    if not ok:raise ValueError("normal_source_resource_contract")

def coord(x):
    need(isinstance(x,(list,tuple)) and len(x)==2 and all(type(v) is int and 0<=v<65536 for v in x))
    return tuple(x)

def stage_summary(module):
    # These are the exact private signatures produced by adapt.signature.
    # Reject unsupported provenance rather than infer names from descriptor order.
    unknown=dict(state="unknown",pair_constructions=None,direct_accesses=None)
    try:
        rows=module["descriptors"];resources=module["resources"]
        need(type(rows) is list and len(rows)<=256 and type(resources) is list and len(resources)<=512)
        images={};samplers={}
        for r in rows:
            k=coord((r["set"],r["binding"]));name=r["name"]
            need(type(name) is str and bool(name) and r["array"]==[])
            group={"separate_images":images,"separate_samplers":samplers}.get(r["kind"])
            need(group is not None and k not in group);group[k]=name
        need(not (set(images)&set(samplers)) and len(set(images.values()))==len(images) and len(set(samplers.values()))==len(samplers))
        named_images=collections.Counter()
        named_samplers=collections.Counter()
        for row in resources:
            need(type(row) is list and len(row)==5)
            kind,name,typ,arr,n=row
            need(type(n) is int and 1<=n<=256)
            if kind in ("separate_images","separate_samplers"):
                need(arr==[] and type(name) is str)
                (named_images if kind=="separate_images" else named_samplers)[name]+=n
            # The signature descriptor list cannot resolve other image forms.
            elif kind in ("sampled_images","textures","storage_images","images","subpass_inputs"):
                return unknown
        need(named_images==collections.Counter(images.values()) and named_samplers==collections.Counter(samplers.values()))
        p=module["sampled_pairs"];d=module["image_accesses"]
        need(type(p["unknown"]) is int and type(d["unknown"]) is int and p["unknown"]==d["unknown"]==0)
        need(type(p["total"]) is int and type(d["total"]) is int and 0<=p["total"]==len(p["pairs"])<=4096 and 0<=d["total"]==len(d["rows"])<=4096)
        pairs=[]
        for i,s in p["pairs"]:
            i,s=coord(i),coord(s);need(i in images and s in samplers);pairs.append(i)
        accesses=[]
        for op,i in d["rows"]:
            i=coord(i);need(type(op) is str and op.startswith("OpImage") and i in images);accesses.append(i)
        target=[k for k,v in images.items() if v==TARGET];need(len(target)<=1)
        if not target:return dict(state="not_named",pair_constructions=0,direct_accesses=0)
        i=target[0];a=pairs.count(i);b=accesses.count(i)
        return dict(state="named_both" if a and b else "named_pair" if a else "named_direct_access" if b else "named_no_observed_access",pair_constructions=a,direct_accesses=b)
    except (ValueError,KeyError,TypeError,AttributeError):
        return unknown

def catalog_source(packet,pairs):
    """Join exact private key sets, never assume key ordinal or sorted lane names."""
    lanes=packet["lanes"];need(type(lanes) is list and len(lanes)==7)
    by_pair=collections.defaultdict(list);seen=set()
    for i,lane in enumerate(lanes):
        need(lane["ordinal"]==i and type(lane["variants"]) is list and bool(lane["variants"]))
        for v in lane["variants"]:
            keys=v["keywords"];need(type(keys) is list and all(type(k) is str for k in keys) and len(set(keys))==len(keys))
            k=(i,tuple(sorted(keys)));need(k not in seen and k in pairs);seen.add(k)
            pair=pairs[k];need(isinstance(pair,tuple) and len(pair)==2 and all(type(h) is str and len(h)==64 and all(c in "0123456789abcdef" for c in h) for h in pair))
            mods=v["modules"];need(set(mods)==set(STAGES));by_pair[pair].append({s:stage_summary(mods[s]) for s in STAGES})
    need(len(seen)==524 and seen==set(pairs))
    return by_pair

def summarize(candidates):
    need(type(candidates) is list and 1<=len(candidates)<=524)
    report={}
    for s in STAGES:
        rows=[r[s] for r in candidates];counts=collections.Counter(r["state"] for r in rows)
        need(set(counts)<=set(STATES))
        complete=counts.get("unknown",0)==0
        state=next(iter(counts)) if complete and len(counts)==1 else "ambiguous_or_unknown"
        out=dict(state=state,complete=complete,states={k:counts[k] for k in STATES})
        for field in ("pair_constructions","direct_accesses"):
            vals=[r[field] for r in rows]
            out[field+"_range"]=[min(vals),max(vals)] if complete else None
        report["vertex" if s=="0" else "fragment"]=out
    return dict(candidate_keys=len(candidates),stages=report,actual_sample_execution_verified=False,channel_consumption_verified=False,runtime_binding_verified=False)

def classify(packet,pairs,selected,*,channel_intervention=False):
    """Caller must first authenticate source packet and actual draw trace.
    selected is the eight unique private marker-to-module-pair rows, not a
    public receipt or user-supplied choice of route.
    """
    names=("etc","native_base","channel_inverted","native_rollback") if channel_intervention else ("etc","packed","unpacked","etc_rollback")
    expected={n+"_v"+str(v) for n in names for v in range(2)}
    need(set(selected)==expected)
    by_pair=catalog_source(packet,pairs);out=[]
    for m in sorted(expected):
        p=selected[m];need(p in by_pair)
        out.append(dict(marker=m,**summarize(by_pair[p])))
    return dict(status="STATIC_NAMED_RESOURCE_CENSUS",markers=out,exact_markers=len(out),static_only=True,actual_sample_execution_verified=False,channel_consumption_verified=False,runtime_binding_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)


# Core SPIR-V sample and gather instructions, separated from OpSampledImage
# (86), which only combines image and sampler operands. This is a static
# direct-SSA census: no inference from ID order, control flow or execution.
SAMPLE_OPS={87:"implicit_lod",88:"explicit_lod",89:"dref_implicit_lod",
    90:"dref_explicit_lod",91:"projected_implicit_lod",92:"projected_explicit_lod",
    93:"projected_dref_implicit_lod",94:"projected_dref_explicit_lod",
    96:"gather",97:"dref_gather"}
SPARSE_OPS=frozenset(range(305,316))|{320}

def static_sample_sites(raw, target_image):
    """Count direct, statically identifiable sample sites for a private coordinate.

    Only use with independently validated SPIR-V and authenticated descriptor
    mapping. Unsupported indirect or sparse provenance produces unknown.
    Counts are lexical instruction sites, not invocations, results or pixels.
    """
    import struct
    target=coord(target_image)
    need(isinstance(raw,bytes) and 20<=len(raw)<=2*1024*1024 and len(raw)%4==0)
    words=struct.unpack("<"+"I"*(len(raw)//4),raw)
    need(words[0]==0x07230203 and words[3]>0)
    decorations={};loads={};pairs={};sites=[];sparse=0
    i=5
    while i<len(words):
        n=words[i]>>16;op=words[i]&65535
        need(n>0 and i+n<=len(words))
        a=words[i+1:i+n]
        if op==71 and n>=3 and a[1] in (33,34):
            need(n==4)
            d=decorations.setdefault(a[0],{});need(a[1] not in d);d[a[1]]=a[2]
        elif op==61:
            need(n>=4 and a[1] not in loads);loads[a[1]]=a[2]
        elif op==86:
            need(n==5 and a[1] not in pairs);pairs[a[1]]=(a[2],a[3])
        elif op in SAMPLE_OPS:
            # All these forms have result type, result, sampled image, and
            # coordinate, plus Dref/component where applicable.
            need(n>=(6 if op in (89,90,93,94,96,97) else 5))
            sites.append((op,a[2]));need(len(sites)<=4096)
        elif op in SPARSE_OPS:
            sparse+=1;need(sparse<=4096)
        i+=n
    def location(operand):
        d=decorations.get(loads.get(operand),{})
        return (d[34],d[33]) if set(d)=={33,34} else None
    counts=collections.Counter();unknown=0
    for op,operand in sites:
        pair=pairs.get(operand)
        if pair is None:
            unknown+=1;continue
        image,sampler=map(location,pair)
        if image is None or sampler is None:
            unknown+=1;continue
        if image==target:counts[SAMPLE_OPS[op]]+=1
    complete=unknown==sparse==0
    return dict(complete=complete,static_core_sites=len(sites),unresolved_core_sites=unknown,
        unsupported_sparse_sites=sparse,target_static_sites=sum(counts.values()) if complete else None,
        target_site_kinds=dict(sorted(counts.items())) if complete else None,
        executed_samples_verified=False,channel_consumption_verified=False,runtime_binding_verified=False)



def exact_fragment_binding(table,module,expected,calibration,raw,check_table):
    """Private per-key/serialized-table admission using same-mode calibration.

    The callback is the existing independent shared-sampler graph verifier
    in production. Never use an authored callback to admit original assets.
    """
    q=check_table(table,module,expected,calibration)
    need(q["extended_metadata_map_exact"] is q["original_named_edges_exact"] is True)
    need(q["unsupported_image_rows"]==q["unsupported_sampler_rows"]==0)
    target=[]
    for index,row in table.items():
        need(type(index) is int and 0x08000000<=index<=0x080000ff)
        need(isinstance(row,(tuple,list)) and len(row)==2 and type(row[0]) is str)
        if row[0]==TARGET:target.append((0,index-0x08000000))
    need(len(target)<=1)
    original=stage_summary(expected)
    need(original["state"]!="unknown" and bool(target)==(original["state"]!="not_named"))
    if not target:return dict(binding="not_named",complete=True,target_static_sites=None,target_site_kinds=None)
    reflected=[r for r in module["descriptors"] if r["kind"]=="separate_images" and (r["set"],r["binding"])==target[0]]
    need(len(reflected)==1 and reflected[0]["array"]==[] and reflected[0]["type"]=="texture2D")
    q=static_sample_sites(raw,target[0])
    return dict(binding="exact_named_texture2D",complete=q["complete"],target_static_sites=q["target_static_sites"],target_site_kinds=q["target_site_kinds"])

def fragment_consensus(rows):
    need(type(rows) is list and 1<=len(rows)<=4096)
    states=collections.Counter(r["binding"] for r in rows)
    need(set(states)<={"exact_named_texture2D","not_named"})
    complete=all(r["complete"] is True for r in rows)
    equal=all(r==rows[0] for r in rows)
    out=dict(metadata_rows=len(rows),all_named_graphs_exact=True,
        state="ambiguous_or_unknown",complete=False,target_static_sites=None,target_site_kinds=None)
    if complete and equal:
        out.update(state=rows[0]["binding"],complete=True,
            target_static_sites=rows[0]["target_static_sites"],target_site_kinds=rows[0]["target_site_kinds"])
    return out

def selected_fragment_census(tree,packet,pairs,selected,fragments,integrated_verify,*,channel_intervention=False):
    """Follow an admitted actual draw to all exact keys and serialized rows.

    Call only after the same-run original source, scene catalog, paired guest
    byte equality, and all eight unique Vulkan draw targets have passed.
    selected maps marker to the actual pair of stage digests. fragments holds
    the private captured fragment module bytes for those same markers.
    No source names other than the already public target, coordinates, keyword
    lists, hashes or module payloads are returned.
    """
    import hashlib
    import tempfile
    from pathlib import Path
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_graphics_programs import command
    from tools.white_mesh_batch import wm01_integrated_original_routes as ir
    from tools.white_mesh_batch import wm01_android_layer_canary as layer
    static=classify(packet,pairs,selected,channel_intervention=channel_intervention)
    need(set(fragments)==set(selected))
    q=integrated_verify
    need(q["status"]=="OBSERVED_INTEGRATED_ORIGINAL_ROUTES" and q["source_named_graph_exact_pairs"]==q["decoded_pairs"]==524)
    controls=q["same_run_controls"]
    for compiler in ("dxc","default"):
        need(controls[compiler+"_calibration"]["image_candidates"]==controls[compiler+"_calibration"]["sampler_candidates"]==["tag08_set0_low8"])
        need(controls[compiler+"_shared"]["shared_sentinel_calibrated"] is True and controls[compiler+"_shared"]["shared_sentinel"]==-1)
    z=tree["m_ParsedForm"];need(list(tree["platforms"])==[18] and z["m_Name"]==packet["name"])
    (platform,segments),=list(decoded_platforms(tree));need(platform==18)
    entries=records(segments);names=z["m_KeywordNames"]
    by_pair=collections.defaultdict(list)
    for k,pair in pairs.items():by_pair[pair].append(k)
    metadata={};cache={};results=[]
    with tempfile.TemporaryDirectory(prefix="wm01-normal-fragment-private-") as d:
        root=Path(d)
        for marker in sorted(selected):
            pair=selected[marker];raw=fragments[marker]
            need(isinstance(raw,bytes) and 20<=len(raw)<=2*1024*1024 and hashlib.sha256(raw).hexdigest()==pair[1])
            if pair[1] not in cache:
                layer.validate(raw,4)
                path=root/(pair[1]+".spv");path.write_bytes(raw)
                need(command(["spirv-val","--target-env","vulkan1.1",str(path)]))
                cache[pair[1]]=ir.adapt.signature(path)
            module=cache[pair[1]];rows=[];keys=by_pair[pair]
            for lane,key in keys:
                x=packet["lanes"][lane]
                need(x["ordinal"]==lane and x["compiler"] in ("dxc","default"))
                p=z["m_SubShaders"][x["subshader"]]["m_Passes"][x["local_pass"]]
                if lane not in metadata:
                    source=ir.shadow.tables_by_key(p,names,entries) if lane in (0,2,4,6) else ir.remaining.tables_by_key(p,names,entries,ir.cover.COUNTS[lane])
                    projected=collections.defaultdict(list)
                    for k,tables in source.items():projected[tuple(sorted(ir.strip.projected(x,k)))].extend(tables)
                    expected={tuple(sorted(v["keywords"])):v["modules"]["4"] for v in x["variants"]}
                    need(set(projected)==set(expected))
                    metadata[lane]=(projected,expected)
                tables,expected=metadata[lane];need(key in tables and 1<=len(tables[key])<=6)
                for table in tables[key]:
                    rows.append(exact_fragment_binding(table,module,expected[key],controls[x["compiler"]+"_shared"],raw,ir.adapt.shared.check_table))
            result=fragment_consensus(rows)
            results.append(dict(marker=marker,candidate_keys=len(keys),**result))
    return dict(status="OBSERVED_STATIC_SELECTED_FRAGMENT_SAMPLE_SITES",markers=results,
        source_signature_census=static,exact_markers=len(results),static_only=True,
        executed_samples_verified=False,runtime_binding_verified=False,channel_consumption_verified=False,
        game_runtime=False,white_mesh_repair_verified=False,XAPK=False)


class Controls(unittest.TestCase):
    def fixture(self,name=TARGET,pairs=1,direct=0):
        return dict(descriptors=[dict(kind="separate_images",name=name,type="texture2D",array=[],set=0,binding=1),dict(kind="separate_samplers",name="private_sampler",type="sampler",array=[],set=0,binding=2)],resources=[["separate_images",name,"texture2D",[],1],["separate_samplers","private_sampler","sampler",[],1]],sampled_pairs=dict(total=pairs,unknown=0,pairs=[[[0,1],[0,2]]]*pairs),image_accesses=dict(total=direct,unknown=0,rows=[["OpImageFetch",[0,1]]]*direct))
    def test_named_pair(self):
        self.assertEqual(stage_summary(self.fixture(pairs=3))["pair_constructions"],3)
        self.assertEqual(stage_summary(self.fixture(pairs=0))["state"],"named_no_observed_access")
        self.assertEqual(stage_summary(self.fixture(pairs=0,direct=1))["state"],"named_direct_access")
        self.assertEqual(stage_summary(self.fixture(direct=1))["state"],"named_both")
    def test_not_named(self):
        self.assertEqual(stage_summary(self.fixture(name="_MainTex"))["state"],"not_named")
    def test_unresolved(self):
        m=self.fixture();m["sampled_pairs"]["unknown"]=1
        self.assertEqual(stage_summary(m)["state"],"unknown")
        m=self.fixture();m["sampled_pairs"]["pairs"]=[[[0,3],[0,2]]]
        self.assertEqual(stage_summary(m)["state"],"unknown")
        m=self.fixture();m["resources"].append(["sampled_images",TARGET,"sampler2D",[],1])
        self.assertEqual(stage_summary(m)["state"],"unknown")
    def test_descriptor_collision(self):
        m=self.fixture();m["descriptors"][1]["binding"]=1
        self.assertEqual(stage_summary(m)["state"],"unknown")
    def test_ambiguous_consensus(self):
        a=stage_summary(self.fixture());b=stage_summary(self.fixture(pairs=2));c=stage_summary(self.fixture(name="_Other"))
        r=summarize([{"0":c,"4":a},{"0":c,"4":b}]);self.assertEqual(r["stages"]["fragment"]["state"],"named_pair");self.assertEqual(r["stages"]["fragment"]["pair_constructions_range"],[1,2]);self.assertFalse(r["channel_consumption_verified"])
        r=summarize([{"0":c,"4":a},{"0":c,"4":c}]);self.assertEqual(r["stages"]["fragment"]["state"],"ambiguous_or_unknown")
    def test_catalog_exact(self):
        lanes=[];pairs={};p=("a"*64,"b"*64);other=("c"*64,"d"*64)
        for i in range(7):
            variants=[]
            for j in range(75 if i<6 else 74):
                k=(str(j),);variants.append(dict(keywords=list(k),modules={"0":self.fixture(name="_Other"),"4":self.fixture()}));pairs[(i,k)]=p if j==0 else other
            lanes.append(dict(ordinal=i,variants=variants))
        selected={n+"_v"+str(v):p for n in ("etc","packed","unpacked","etc_rollback") for v in range(2)}
        q=classify({"lanes":lanes},pairs,selected);self.assertEqual(q["exact_markers"],8);self.assertTrue(all(x["candidate_keys"]==7 for x in q["markers"]));self.assertFalse(q["actual_sample_execution_verified"])
        alternate={n+"_v"+str(v):p for n in ("etc","native_base","channel_inverted","native_rollback") for v in range(2)}
        self.assertEqual(classify({"lanes":lanes},pairs,alternate,channel_intervention=True)["exact_markers"],8)
        with self.assertRaises(ValueError):classify({"lanes":lanes},pairs,alternate)
        del pairs[(0,("0",))]
        with self.assertRaises(ValueError):classify({"lanes":lanes},pairs,selected)


    def test_sample_sites(self):
        import struct
        def ins(op,*args):return [(len(args)+1)<<16|op,*args]
        def binary(*instructions):
            w=[0x07230203,0x10000,0,100,0]
            for x in instructions:w.extend(x)
            return struct.pack("<"+"I"*len(w),*w)
        common=[ins(71,10,33,1),ins(71,10,34,0),ins(71,11,33,2),ins(71,11,34,0),
            ins(61,3,20,10),ins(61,4,21,11),ins(86,5,22,20,21)]
        q=static_sample_sites(binary(*common),(0,1))
        self.assertEqual(q["target_static_sites"],0)
        self.assertTrue(q["complete"])
        q=static_sample_sites(binary(*common,ins(87,6,30,22,40),ins(88,6,31,22,40,2,41)),(0,1))
        self.assertEqual(q["target_static_sites"],2)
        self.assertEqual(q["target_site_kinds"],{"implicit_lod":1,"explicit_lod":1})
        self.assertFalse(q["executed_samples_verified"])
        q=static_sample_sites(binary(*common,ins(87,6,30,22,40)),(0,9))
        self.assertEqual(q["target_static_sites"],0)
        q=static_sample_sites(binary(*common,ins(87,6,30,23,40)),(0,1))
        self.assertIsNone(q["target_static_sites"]);self.assertEqual(q["unresolved_core_sites"],1)
        q=static_sample_sites(binary(*common,ins(305,6,30,22,40)),(0,1))
        self.assertIsNone(q["target_static_sites"]);self.assertEqual(q["unsupported_sparse_sites"],1)
        with self.assertRaises(ValueError):static_sample_sites(binary(*common,[0]),(0,1))


    def test_actual_fragment_binding_and_consensus(self):
        import struct
        m=self.fixture();actual=self.fixture(name="stripped")
        def accepted(*args):return dict(extended_metadata_map_exact=True,original_named_edges_exact=True,unsupported_image_rows=0,unsupported_sampler_rows=0)
        def rejected(*args):return dict(extended_metadata_map_exact=False,original_named_edges_exact=True,unsupported_image_rows=0,unsupported_sampler_rows=0)
        def ins(op,*args):return [(len(args)+1)<<16|op,*args]
        words=[0x07230203,0x10000,0,100,0]
        for a in (ins(71,10,33,1),ins(71,10,34,0),ins(71,11,33,2),ins(71,11,34,0),ins(61,3,20,10),ins(61,4,21,11),ins(86,5,22,20,21),ins(87,6,30,22,40)):words.extend(a)
        raw=struct.pack("<"+"I"*len(words),*words);table={0x08000001:(TARGET,0x08000002)}
        x=exact_fragment_binding(table,actual,m,{},raw,accepted)
        self.assertEqual(x["target_static_sites"],1)
        self.assertEqual(fragment_consensus([x,x])["state"],"exact_named_texture2D")
        y=exact_fragment_binding({0x08000001:("_Other",0x08000002)},actual,self.fixture(name="_Other"),{},raw,accepted)
        self.assertEqual(y["binding"],"not_named")
        self.assertEqual(fragment_consensus([x,y])["state"],"ambiguous_or_unknown")
        with self.assertRaises(ValueError):exact_fragment_binding(table,actual,m,{},raw,rejected)
        with self.assertRaises(ValueError):exact_fragment_binding({1:(TARGET,2)},actual,m,{},raw,accepted)
        with self.assertRaises(ValueError):exact_fragment_binding(table,actual,self.fixture(name="_Other"),{},raw,accepted)

if __name__=="__main__":unittest.main()

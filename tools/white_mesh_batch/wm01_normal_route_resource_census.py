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

def classify(packet,pairs,selected):
    """Caller must first authenticate source packet and actual draw trace.
    selected is the eight unique private marker-to-module-pair rows, not a
    public receipt or user-supplied choice of route.
    """
    expected={n+"_v"+str(v) for n in ("etc","packed","unpacked","etc_rollback") for v in range(2)}
    need(set(selected)==expected)
    by_pair=catalog_source(packet,pairs);out=[]
    for m in sorted(expected):
        p=selected[m];need(p in by_pair)
        out.append(dict(marker=m,**summarize(by_pair[p])))
    return dict(status="STATIC_NAMED_RESOURCE_CENSUS",markers=out,exact_markers=len(out),static_only=True,actual_sample_execution_verified=False,channel_consumption_verified=False,runtime_binding_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)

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
        del pairs[(0,("0",))]
        with self.assertRaises(ValueError):classify({"lanes":lanes},pairs,selected)

if __name__=="__main__":unittest.main()

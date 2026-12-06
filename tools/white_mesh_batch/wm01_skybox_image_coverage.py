"""Complete bounded owner lanes for unresolved skybox image inputs.

A previous global body-count cap starved every texture asset. Give textures,
scene settings and MonoBehaviour independently bounded lanes, and identify
components referring to the exact source skybox Material PPtr. Co-occurrence
and normalized asset-name matches remain clues, not shader binding evidence.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_image_ownership as prev
from scripts.w1_probe_original_shader_links import resolve_pointer

need=prev.need
TEX=prev.TEXTURES
LANES={
    "textures":(TEX,8192,512*1024**2),
    "settings_materials":(prev.SCAN-TEX-{"MonoBehaviour"},4096,64*1024**2),
    "behaviours":({"MonoBehaviour"},90000,192*1024**2),
}
def history():
    prev.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47626402510.json").read_text());q=r["observation"]
    need(r["run_id"]==47626402510 and r["job_id"]==146008741474 and r["head_sha"]=="df1581390d56f73a09121fd7465c3bef29e8d084" and r["conclusion"]=="success")
    s=q["scan"];need(s["owner_count"]==82 and s["attempted_bodies"]==16000 and s["attempted_body_bytes"]==9965485)
    need(s["headers"]["MonoBehaviour"]==76161 and s["body_states"]["MonoBehaviour:budget_unadmitted"]==61718)
    need(all(s["body_states"][t+":budget_unadmitted"]==s["headers"][t] for t in ("Texture2D","Cubemap","Texture2DArray")))
    need(q["used_images"]==5 and q["source_owners_rehashed"] is True)
    return s

def normalize(n):
    if type(n) is not str or not n:return None
    v=re.sub(r"[^a-z0-9]","",n.casefold())
    return v if len(v)>=3 else None

def asset_matches(name,targets):
    if type(name) is not str:return ()
    out=[]
    for n in targets:
        if name==n:out.append((n,"exact"))
        elif name.lstrip("_")==n.lstrip("_"):out.append((n,"underscore_variant"))
        elif normalize(name) is not None and normalize(name)==normalize(n):out.append((n,"normalized_clue"))
    return out

def pointers(body):
    stack=[(body,0)];seen=set();out=[];nodes=0
    while stack:
        x,d=stack.pop();nodes+=1
        if nodes>prev.MAX_NODES or d>20:return out,False
        if prev.ptr(x):
            k=(x["m_FileID"],x["m_PathID"])
            if k not in seen:out.append(x);seen.add(k)
        elif isinstance(x,dict):
            for k,v in x.items():
                if k in ("image data","m_ImageData","m_VertexData","m_IndexBuffer","m_StreamData"):continue
                if isinstance(v,(dict,list,tuple)):stack.append((v,d+1))
        elif isinstance(x,(list,tuple)):
            if len(x)>prev.MAX_NODES:return out,False
            for v in x:
                if isinstance(v,(dict,list,tuple)):stack.append((v,d+1))
    return out,True

def linked_texture_candidates(owner,body,sky_key,resolve,lookup):
    pp,complete=pointers(body)
    if not complete:return None,False
    keys=set()
    for p in pp:
        try:k=resolve(owner,p)
        except Exception:continue
        if k is not None:keys.add(k)
    if sky_key not in keys:return None,True
    return {k:lookup(k) for k in keys if k!=sky_key and lookup(k) in TEX},True

def scan(ctx,targets):
    g,chosen,chains,owner,paths,file=ctx
    previous=history();need(len(paths)==previous["owner_count"] and owner in paths)
    rs=[i for i,x in g.table.items() if x.type.name=="RenderSettings"];need(len(rs)==1)
    externals={n:[x.path for x in file(n).externals] for n in sorted(paths)}
    def resolve(n,p):return resolve_pointer(n,externals[n],p)
    def lookup(k):
        if k is None:return "null"
        if k[0] not in paths:return "owner_unavailable"
        x=file(k[0]).objects.get(k[1])
        if x is None:return "object_unavailable"
        return x.type.name if x.type.name in TEX|{"Material","MonoScript"} else "nontexture"
    sky_key=resolve(owner,g.body(rs[0])["m_SkyboxMaterial"]);need(lookup(sky_key)=="Material")
    by_name={n:dict(edges=[],names=[]) for n in targets}
    headers=Counter();lanes={k:[] for k in LANES};scene_ids=set(g.table)
    for n in sorted(paths):
        for obj in file(n).objects.values():
            typ=obj.type.name
            if typ not in prev.SCAN:continue
            headers[typ]+=1
            candidates=[k for k,(types,_,_) in LANES.items() if typ in types];need(len(candidates)==1)
            lanes[candidates[0]].append((n,obj))
    need(dict(headers)==previous["headers"])
    aggregate={};linked=[];linked_scene=0;linked_texture_keys=set();link_states=Counter()
    for label,(types,limit,byte_limit) in LANES.items():
        attempted=0;used=0;unproved=0;states=Counter()
        entries=lanes[label]
        entries.sort(key=lambda x:(0 if x[0]==owner and x[1].path_id in scene_ids else 1,x[0],x[1].path_id))
        for n,obj in entries:
            typ=obj.type.name;size=getattr(obj,"byte_size",None)
            if type(size) is not int or not 0<size<=prev.closure.MAX_BODY:
                states[typ+":body_size_unadmitted"]+=1;continue
            if attempted>=limit or used+size>byte_limit:
                states[typ+":budget_unadmitted"]+=1;continue
            attempted+=1;used+=size
            body,state=prev.closure.safe_read(obj);states[typ+":"+state]+=1
            if body is None:continue
            if typ in TEX:
                for name,how in asset_matches(body.get("m_Name"),targets):by_name[name]["names"].append((how,typ,(n,obj.path_id)))
                continue
            rows,complete=prev.edges(body,targets);unproved+=not complete
            for name,how,p in rows:
                try:k=resolve(n,p);target=lookup(k)
                except Exception:k=None;target="invalid_pointer"
                by_name[name]["edges"].append((typ,how,target if target in TEX or target in ("null","owner_unavailable","object_unavailable","invalid_pointer") else "nontexture",k,n==owner and obj.path_id in scene_ids))
            if typ=="MonoBehaviour":
                tex,complete=linked_texture_candidates(n,body,sky_key,resolve,lookup)
                link_states["pointer_walk_complete" if complete else "pointer_walk_unproved"]+=1
                if tex is not None:
                    linked.append(Counter(tex.values()));linked_texture_keys.update(tex)
                    linked_scene+=n==owner and obj.path_id in scene_ids
        decoded=sum(v for k,v in states.items() if k.endswith(":decoded"))
        aggregate[label]=dict(headers=len(entries),attempted_bodies=attempted,attempted_body_bytes=used,body_states=dict(states),
            nested_walks_unproved=unproved,all_headers_decoded=decoded==len(entries),decoded_bodies=decoded)
    # Output only aggregate co-occurrences, never exact object identities.
    group=Counter()
    for x in linked:group.update(x)
    linked_names=Counter()
    for n,row in by_name.items():
        for how,typ,k in row["names"]:
            if k in linked_texture_keys:linked_names[how+"|"+typ]+=1
    result=dict(owner_count=len(paths),headers=dict(headers),lanes=aggregate,material_linked_behaviour_count=len(linked),
        material_linked_scene_behaviour_count=linked_scene,material_linked_behaviours_with_textures=sum(bool(x) for x in linked),
        material_linked_texture_reference_counts=dict(group),distinct_material_linked_texture_candidates=len(linked_texture_keys),
        material_linked_texture_name_clues=dict(linked_names),behaviour_pointer_walk_states=dict(link_states),
        actual_shader_binding_verified=False)
    return by_name,result

def run(a,o):
    history();oldscan=prev.scan
    prev.scan=scan
    try:prev.run(a,o)
    finally:prev.scan=oldscan
    need(o["status"]=="OBSERVED_SKYBOX_IMAGE_OWNERSHIP_CANDIDATES" and o["used_images"]==5 and o["source_owners_rehashed"] is True)
    o["status"]="OBSERVED_SKYBOX_IMAGE_OWNERSHIP_COVERAGE"
    o["all_scanned_owner_lanes_complete"]=all(x["all_headers_decoded"] and x["nested_walks_unproved"]==0 for x in o["scan"]["lanes"].values()) and o["scan"]["behaviour_pointer_walk_states"].get("pointer_walk_unproved",0)==0

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_IMAGE_COVERAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" and o["status"]=="OBSERVED_SKYBOX_IMAGE_OWNERSHIP_COVERAGE" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_lane_partition(self):
        self.assertEqual(set().union(*(v[0] for v in LANES.values())),prev.SCAN)
        self.assertEqual(sum(len(v[0]) for v in LANES.values()),len(prev.SCAN))
        self.assertGreater(LANES["behaviours"][1],76161)
    def test_name_clues(self):
        self.assertEqual(asset_matches("Sky_Map",{"_SkyMap"}),[("_SkyMap","normalized_clue")])
        self.assertEqual(asset_matches("_SkyMap",{"_SkyMap"}),[("_SkyMap","exact")])
        self.assertEqual(asset_matches("SkyMap",{"_SkyMap"}),[("_SkyMap","underscore_variant")])
        self.assertEqual(asset_matches("SkyMapOther",{"_SkyMap"}),[])
    def test_material_pointer_requires_exact_identity(self):
        def p(i):return {"m_FileID":0,"m_PathID":i}
        resolve=lambda n,q:(n,q["m_PathID"])
        lookup=lambda k:"Texture2D" if k[1]==2 else "Cubemap" if k[1]==3 else "nontexture"
        d={"material":p(1),"other":[p(2),p(2),p(3)],"m_ImageData":[p(4)]}
        self.assertEqual(linked_texture_candidates("a",d,("a",1),resolve,lookup),({("a",2):"Texture2D",("a",3):"Cubemap"},True))
        self.assertEqual(linked_texture_candidates("a",d,("b",1),resolve,lookup),(None,True))
if __name__=="__main__":raise SystemExit(main())

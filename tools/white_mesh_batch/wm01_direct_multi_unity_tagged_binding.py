"""Scope the measured authored set-zero 0x08000000 texture/sampler tag.
Do not infer other stage flags, descriptor sets or an engine runtime ABI.
Validate exact full metadata words and independent actual sampled-image
edges, then compare original named sampler-sharing groups without guessing
stripped actual debug names or ordinal identity.
"""
import json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_authored_descriptor_census as prior
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as cal

MODE="tag08_set0_low8"

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47448617704.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47448617704 and a["job"]==145444365295 and a["head"]=="d2f80100e967cf4c1fcd7670a7b163706d8d7489" and a["conclusion"]=="success" and a["authored_controls"]==148 and a["artifact"]["id"]==15900917438
        and s["status"]==prior.STAGED and s["authored_only"] is True and s["original_source_acquired"] is False and s["lanes"]==4
        and q["status"]==prior.OBSERVED and q["authored_measurement_complete"] is True and q["editor_exit_zero"] is True and q["authored_only"] is True and q["original_source_acquired"] is False
        and all(q[k] is False for k in ("game_runtime","XAPK","production_authorized","runtime_binding_verified")),"multi_unity_tagged_binding_history")
    direct.need(len(q["lanes"])==4,"multi_unity_tagged_binding_history")
    for (i,m,c),lane in zip(prior.CASES,q["lanes"],strict=True):
        r=lane["authored_rows"]
        direct.need(lane["ordinal"]==i and lane["mode"]==m and lane["case"]==c and lane["measurement_complete"] is True and lane["bundle_built"] is True and lane["compiler_errors"]==0 and len(r)==9,"multi_unity_tagged_binding_history")
        direct.need({(x["variant"],x["authored_property"]) for x in r}=={(v,n) for v in range(3) for n in cal.AUTHORED},"multi_unity_tagged_binding_history")
        for x in r:
            direct.need(x["texture_type"]==cal.AUTHORED[x["authored_property"]] and x["image_set"]==x["sampler_set"]==0 and 0<=x["image_binding"]<=5 and 0<=x["sampler_binding"]<=5
                and x["image_index"]==0x08000000+x["image_binding"] and x["sampler_index"]==0x08000000+x["sampler_binding"],"multi_unity_tagged_binding_history")

def decode(index):
    if type(index) is not int or not 0x08000000<=index<=0x080000ff:return None
    return (0,index-0x08000000)

def pair_groups(edges,image_names):
    groups={}
    for image,sampler in edges:
        if image not in image_names:return None
        groups.setdefault(sampler,set()).add(image_names[image])
    return Counter(tuple(sorted(v)) for v in groups.values())

def check_tagged_table(table,module,expected):
    q=dict(tagged_metadata_map_exact=False,tagged_index_population_exact=False,actual_sampled_edges_exact=False,
        original_named_sampler_edge_groups_exact=False,original_sample_instruction_multiplicities_exact=False,
        unsupported_index_rows=0,original_sampled_edge_count=0,actual_sampled_edge_count=0,runtime_binding_verified=False)
    # Reject other tags, bits or descriptor sets, and check every metadata row.
    for ix,(_,si) in table.items():
        if decode(ix) is None or decode(si) is None:q["unsupported_index_rows"]+=1
    if q["unsupported_index_rows"]:return q
    images=cal.descriptors(module,"separate_images");samplers=cal.descriptors(module,"separate_samplers")
    orig_images=cal.descriptors(expected,"separate_images");orig_samplers=cal.descriptors(expected,"separate_samplers")
    if any(s!=0 or not 0<=b<256 for s,b in [*images,*samplers]):return q
    im={decode(ix):name for ix,(name,si) in table.items()}
    sm={decode(ix):decode(si) for ix,(name,si) in table.items()}
    names={r["name"]:r for r in orig_images.values()}
    if len(names)!=len(orig_images) or None in names or len(set(im.values()))!=len(im):return q
    q["tagged_index_population_exact"]=set(im)==set(images) and set(sm.values())==set(samplers)
    if not q["tagged_index_population_exact"] or set(im.values())!=set(names):return q
    if not all((images[k]["type"],tuple(images[k]["array"]))==(names[n]["type"],tuple(names[n]["array"])) for k,n in im.items()):return q
    a=module["sampled_pairs"];e=expected["sampled_pairs"]
    q["original_sampled_edge_count"]=e["total"];q["actual_sampled_edge_count"]=a["total"]
    if a["unknown"]!=0 or e["unknown"]!=0:return q
    ae=[(tuple(i),tuple(s)) for i,s in a["pairs"]];ee=[(tuple(i),tuple(s)) for i,s in e["pairs"]]
    q["actual_sampled_edges_exact"]=set(ae)==set(sm.items())
    q["tagged_metadata_map_exact"]=q["actual_sampled_edges_exact"]
    if not q["tagged_metadata_map_exact"]:return q
    if {i for i,s in ee}!=set(orig_images) or {s for i,s in ee}!=set(orig_samplers):return q
    if len({r["name"] for r in orig_samplers.values()})!=len(orig_samplers) or any(r["name"] is None for r in orig_samplers.values()):return q
    old_names={k:r["name"] for k,r in orig_images.items()}
    ag=pair_groups(ae,im);eg=pair_groups(ee,old_names)
    # Match sampler groups by the original texture names sampled together,
    # not by anonymous actual descriptor indices or debug-name spelling.
    q["original_named_sampler_edge_groups_exact"]=ag is not None and ag==eg and len(samplers)==len(orig_samplers)
    q["original_sample_instruction_multiplicities_exact"]=Counter(im[i] for i,s in ae)==Counter(old_names[i] for i,s in ee)
    return q

def source_tagged_census(p,entries,expected,actual,calibration):
    out=dict(measurement_complete=False,comparisons=[],production_authorized=False,runtime_binding_verified=False)
    if not calibration["measurement_complete"] or MODE not in calibration["image_candidates"] or MODE not in calibration["sampler_candidates"]:return out
    try:
        tables=cal.metadata_tables(p,entries)
        for table in tables:
            for module in actual["4"]:out["comparisons"].append(check_tagged_table(table,module,expected["4"]))
        out["measurement_complete"]=bool(out["comparisons"])
    except Exception as e:out["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError"} else "other"
    return out

"""Recover the exact selected fog property names from authenticated original owners.
Private names only enter a disposable scanner input, never CI artifacts.
"""
import argparse,contextlib,io,json,sys
from collections import Counter
from pathlib import Path
from scripts.gt_original_volumetric_extra_pass import select
from scripts.gt_original_postfx_vendor_topology import SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,manifest,fingerprint,safe,need
from scripts.w1_depth_shaderlab import property_name

PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-pass-state-property-provenance-actual-48976447374.json")
def extract(p):
    s=p["m_State"];c=s["fogColor"]
    names=[property_name(c)]+[property_name(s[k]) for k in ("fogDensity","fogStart","fogEnd")]
    need(all(type(n) is str and 0<len(n)<=256 for n in names) and len(set(names))==4,"fog_names")
    # Require no extra named channel records here; previous aggregate admitted
    # exactly 4 dynamic occurrences and no state fields outside known scope.
    need(all(property_name(c[k]) is None for k in ("x","y","z","w")),"fog_color_channels")
    return names

def main(a):
    import UnityPy
    r=json.loads(PRIOR.read_text());q=r["observed"]
    need(r["run"]==48976447374 and r["conclusion"]=="success" and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"],"fog_prior")
    need(q["occurrence_groups"]=={"fog_color":1,"fog_ranges":3} and q["distinct_dynamic_names"]==q["exact_reference_occurrences"]==4 and q["names_without_original_declaration_or_program_match"]==4,"fog_prior_scope")
    rows=manifest(a.zip2);counts=Counter(Path(n).name for n in rows);n=0;matches=[]
    for owner,pin in SHADER_OWNERS.items():
        path=a.source/owner;safe(path)
        need(counts[owner]==1 and rows["Raft_Data/"+owner][1:]==pin and fingerprint(path)==pin,"fog_owner")
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(path))
            for o in env.file.objects.values():
                if o.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"fog_population")
                t=o.read_typetree(check_read=True)
                if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur":
                    p=select(t);names=extract(p)
                    props=t["m_ParsedForm"]["m_PropInfo"]["m_Props"]
                    need(len(props)==1 and not set(names)&{x["m_Name"] for x in props},"fog_declarations")
                    matches.append(names)
        need(fingerprint(path)==pin,"fog_rehash")
    need(n==165 and len(matches)==1 and len(SHADER_OWNERS)==14,"fog_source_identity")
    with a.output.open("x") as f:json.dump(matches[0],f)
    print("GT_FOG_STATE_PRIVATE_NAMES_AUTHENTICATED=4",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","zip2","output"):p.add_argument("--"+k,type=Path,required=True)
    try:main(p.parse_args())
    except Exception as e:
        print("GT_FOG_STATE_NAME_CAPTURE_INCONCLUSIVE "+type(e).__name__,file=sys.stderr)
        raise SystemExit(2) from None

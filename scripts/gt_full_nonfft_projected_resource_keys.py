"""Projected ResourceManager joins for seven admitted nonFFT ComputeShaders.

Private rows only; no runtime or editor result is inferred. Reuse the original
case-insensitive full-export index and exact source table keys. Do not invent
source keys for the two candidates outside the unique ResourceManager subset.
"""
from collections import Counter
from pathlib import PurePosixPath
from scripts.gt_install_original_compute_resources import layout_index
from scripts.gt_compute_resource_layout import portable, resource_keys

def need(ok, code):
    if not ok:
        raise ValueError(code)

def projected_keys(candidates, paths, groups, before):
    files, dirs = before
    need(set(paths) == set(groups) and Counter(groups.values()) == Counter({0:7,1:1,2:1}),
         "population")
    need(len(candidates)==6 and set(candidates)<=set(paths)
         and len(set(candidates.values()))==6
         and len({s.casefold() for s in candidates.values()})==6
         and all(portable(s) for s in candidates.values()), "source_keys")
    need(Counter(groups[k] for k in candidates)==Counter({0:5,1:1}), "source_subset")
    need(len(set(paths.values()))==9, "identity")
    original = layout_index(files)
    projected = dict(files)
    occupied = {p.casefold() for p in set(files)|dirs}
    replacements = {}
    for k, rel in paths.items():
        src = PurePosixPath("Assets") / rel
        need(not PurePosixPath(rel).is_absolute() and ".." not in src.parts
             and src.suffix==".asset" and src.as_posix() in files
             and src.as_posix()+".meta" in files, "asset_pair")
        if groups[k]!=0:
            continue
        dst = src.with_suffix(".compute")
        for a,b in ((src.as_posix(),dst.as_posix()),(src.as_posix()+".meta",dst.as_posix()+".meta")):
            need(b.casefold() not in occupied, "collision")
            occupied.add(b.casefold())
            projected[b]=projected.pop(a)
        replacements[rel]=dst.relative_to("Assets").as_posix()
        need(resource_keys(rel)==resource_keys(replacements[rel]), "resource_key_changed")
    after = layout_index(projected)
    # A projection may only change the file extension, not a key, its case, or
    # the ambiguity of another resource. Compare complete index multisets.
    normalized = {key:Counter((replacements.get(rel,rel), spelling, ambiguous)
                              for rel,spelling,ambiguous in rows)
                  for key,rows in original.items()}
    need(normalized=={key:Counter(rows) for key,rows in after.items()}, "index_projection")
    rows=[]
    for k, key in sorted(candidates.items()):
        rel=paths[k]
        hits=original.get(key.casefold(), [])
        need(len(hits)==1, "source_key_collision")
        p,spelling,ambiguous=hits[0]
        need(p==rel and not ambiguous and portable(spelling)
             and spelling.casefold()==key.casefold() and spelling!=key, "source_key_join")
        target=replacements.get(rel,rel)
        need(after[key.casefold()]==[(target,spelling,False)], "projected_key_join")
        if groups[k]==0:
            need(not any(part.casefold()=="resources" for part in spelling.split("/")), "nested_resources")
            rows.append(dict(key=key,exported_key=spelling,source_path=rel,projected_path=target))
    need(len(rows)==5 and len({r["key"].casefold() for r in rows})==5, "joined_subset")
    unjoined=[k for k in groups if groups[k]==0 and k not in candidates]
    # They can have an export path, but must not be presented as having an
    # authenticated original ResourceManager key.
    need(len(unjoined)==2, "unjoined_subset")
    return rows, dict(admitted_objects=7,unique_original_key_joins=5,
                      excluded_conflict_key_joins=1,admitted_without_unique_original_key=2,
                      projected_index_exact=True,source_key_runtime_verified=False,
                      unity=False,production=False,device=False,XAPK=False)

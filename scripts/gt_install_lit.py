"""Source replay of Android Vulkan runs 50477800488 and 50477800153."""
import json
import sys
import tempfile
from pathlib import Path
from scripts import gt_install_water_sky as prior
from scripts import gt_surface41 as surface
from scripts import gt_surface_mixed as mixed

need=prior.need
PINS={
    106: "e9002525b2dce77caa8426dea3908052399c1a3290eea4c8f19f0804dac008b4",
    231: "3b1d3cef09d913836c57d2e1ff7c4469579f5d493636d42faedcadc4e969b734",
    721: "6224ae1f199369582c6822f426cd329865b1aea093c3fed79f6853f46ad52a1e",
    879: "529cdca236bc760dbe3211b4c3e0d8b30b0d1c09a2ef24ee5960b05400812a0c",
    938: "283d8d5c44dc428075f61c222882f6e566804db20a0064acdf3675f56445a4af",
    2406: "0fdde8d62e89a52874c105f1b293cf3eb794400e1e336fd4d363bc3ff44dd81d",
    2409: "9fa3218b5ebe9119a5cf2fc2a1a035f3e2684b27199bdc92f7e4e49ce51a13d6",
    2410: "e2c01fbab76b747971c49d0407179528d98e21fbf0c3d1525f87d33d878c0d67",
    2412: "c4ea5e84af77ee96e5551bbe29183e1cc26cf788b006eda8d5162f550796326f",
    2415: "dc26a33ff4b7308e2d327e1eaaa73404286d77a837ec9c2143e38e3ad3fb98af",
    2421: "2dfcc580ceac293b6fead4b343f1311204759f83c1cf8b9a09b35e913e70ac43",
    2427: "3202e70b7d2461179a79ea6da2d6b84102e1e9e011d285da5d82a082e7e516b3",
    2438: "11e4f8a1b0f5abc9d93af034be4e050d3911692f9cadb1b011ab5aabedc9d65e",
    2441: "cbdb2f9cce917e75d76f155bd4c7bb109bccfc937543a9c5f4eb35dcbabff6c9",
    2443: "501144103ef5d7b650c23ec8c49cfedc86291de1cf4953bc11ce712f01bed91b",
}
WEIGHTS={106:5, 231:5, 721:3, 879:1, 938:1, 2406:4, 2409:2, 2410:1, 2412:1, 2415:2, 2421:3, 2427:3, 2438:5, 2441:4, 2443:2}


def _lit_owner(data,number):
    digest=PINS[number]
    targets=surface.TARGETS if number in surface.TARGETS else mixed.TARGETS
    file,_,_,_,counts=surface.spec(number,targets)
    owner="sharedassets%d.assets"%file
    with tempfile.TemporaryDirectory(prefix="verified-lit-") as tmp:
        code,name,keys=surface.recover(data,number,Path(tmp),{},targets)
        raw=code.encode()
        need(tuple(map(len,keys))==counts and prior.sha(raw)==digest and
             len(raw)<=prior.MAX_SHADER and prior.exported_shader_identity(code)==name and
             code.count("#pragma use_dxc vulkan")==1 and b"DummyShaderTextExporter" not in raw,
             "lit_candidate_drift")
        return (owner,number),(name,raw)


def replay(data,*,workers=1):
    result={}
    need(PINS.keys()==WEIGHTS.keys()==(surface.TARGETS.keys() | mixed.TARGETS.keys())-{722},
         "lit_pin_set")
    need(workers in (1,2),"lit_worker_limit")
    if workers==1:
        result.update(_lit_owner(data,n) for n in PINS)
    else:
        from concurrent.futures import ProcessPoolExecutor
        from itertools import repeat
        with ProcessPoolExecutor(max_workers=workers) as pool:
            result.update(pool.map(_lit_owner,repeat(data),PINS))
    need(len(result)==len(PINS),"lit_owner_count")
    print("LIT_SOURCE_REPLAY",len(result),"material_weight",sum(WEIGHTS.values()))
    return result


def verify(project, wanted, protected):
    result = prior.audit(project, rank_dummy_targets=True)
    counts = result["counts"]
    need(result["dummy_shader_material_counts_by_name_digest"] == wanted, "lit_identity_delta")
    weight = sum(WEIGHTS.values())
    need([counts[k] for k in ("material_documents", "material_docs_using_Unity_builtin_Shader",
          "material_docs_using_local_custom_Shader", "material_docs_with_unknown_or_broken_Shader",
          "material_docs_using_dummy_Shader", "material_docs_using_non_dummy_Shader",
          "distinct_dummy_Shader_targets_referenced")] ==
          [1536,750,786,0,49-weight,737+weight,20-len(PINS)], "lit_counts")
    prior.verify_protected(project, protected)
    return result


def install(root):
    root = prior.check_safe_ancestors(root)
    project = root/"project/ExportedProject"
    trace = json.loads(prior.read_bounded(root/"private-export-lineage.json",40_000_000))
    protected = json.loads(prior.read_bounded(root/"gt-full-smoke-private-unchanged-material-meta.json",80_000_000))
    before = json.loads(prior.read_bounded(root/"gt-surfaces-postrestore-safe.json",65536))
    need(before == prior.audit(project,rank_dummy_targets=True), "post40_drift")
    wanted = dict(before["dummy_shader_material_counts_by_name_digest"])
    plan = []
    from scripts.gt_install_original_particle108 import shader_meta_index
    batch_index = shader_meta_index(project/"Assets")
    for key,(name,raw) in replay(root/"gt-native-remaining-original/Raft_Data",workers=2).items():
        target,_ = prior.traced_shader(project/"Assets",trace,key, batch_index=batch_index)
        old = prior.read_bounded(target,prior.MAX_SHADER)
        need(b"DummyShaderTextExporter" in old and
             prior.exported_shader_identity(old.decode("utf-8-sig")) == name and
             wanted.pop(prior.sha(name.encode()),None) == WEIGHTS[key[1]], "lit_identity")
        plan.append((target,old,raw))
    need(len({row[0] for row in plan}) == len(PINS), "lit_alias")
    result = prior.commit(plan,lambda: verify(project,wanted,protected))
    (root/"gt-lit-postrestore-safe.json").write_text(json.dumps(result,sort_keys=True))
    print("LIT_SAME_EXPORT_INSTALLED",json.dumps(result["counts"],sort_keys=True))


if __name__=="__main__":
    mode,path=sys.argv[1:]
    if mode=="replay": replay(Path(path))
    elif mode=="install": install(Path(path))
    else: raise SystemExit(2)

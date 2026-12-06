"""Apply only a separately authenticated original-IL candidate to a private staging copy.
No original mutation; idempotent exact pins, source/meta lineage, atomic replacement.
"""
import os,re,stat,tempfile
from pathlib import Path,PurePosixPath
from scripts.gt_zip2_payloads import safe,fingerprint
from scripts.gt_original_script_editor_projection import need

def check_pin(pin):
    need(type(pin) in (list,tuple) and len(pin)==2 and type(pin[0]) is int and
         0<pin[0]<=8*1024*1024 and type(pin[1]) is str and
         re.fullmatch(r"[0-9a-f]{64}",pin[1]) is not None,"initializer_pin")
    return tuple(pin)

def install_candidate(*,original_root,stage_root,candidate,relative,original_pin,candidate_pin,meta_pin):
    for p in (original_root,stage_root,candidate):safe(p)
    op,cp,mp=map(check_pin,(original_pin,candidate_pin,meta_pin))
    need(op!=cp,"initializer_unchanged_candidate")
    need(type(relative) is str and 0<len(relative)<=1024,"initializer_path")
    rel=PurePosixPath(relative)
    need(not rel.is_absolute() and ".." not in rel.parts and rel.as_posix()==relative and
         relative.startswith("Assets/") and relative.endswith(".cs"),"initializer_path")
    original_root=original_root.resolve();stage_root=stage_root.resolve()
    need(original_root.is_dir() and stage_root.is_dir() and original_root!=stage_root and
         not stage_root.is_relative_to(original_root) and not original_root.is_relative_to(stage_root),"initializer_root_scope")
    original=original_root/relative;target=stage_root/relative
    original_meta=original_root/(relative+".meta");target_meta=stage_root/(relative+".meta")
    for p in (original,target,original_meta,target_meta,candidate):
        safe(p);need(p.is_file(),"initializer_missing")
    need(candidate.resolve()!=target.resolve() and candidate.resolve()!=original.resolve() and
         not candidate.resolve().is_relative_to(original_root) and not candidate.resolve().is_relative_to(stage_root),"initializer_candidate_scope")
    need(fingerprint(original)==op and fingerprint(candidate)==cp and
         fingerprint(original_meta)==fingerprint(target_meta)==mp,"initializer_input_drift")
    current=fingerprint(target)
    need(current in (op,cp),"initializer_stage_drift")
    if current==cp:return "already_applied"
    fd,tmp=tempfile.mkstemp(prefix=".gt-init-",dir=target.parent)
    temp=Path(tmp)
    try:
        with os.fdopen(fd,"wb") as out:
            with candidate.open("rb") as src:
                payload=src.read(8*1024*1024+1)
            need(len(payload)==cp[0],"initializer_candidate_size")
            out.write(payload);out.flush();os.fsync(out.fileno())
        os.chmod(temp,stat.S_IMODE(target.stat().st_mode))
        need(fingerprint(temp)==cp and fingerprint(target)==op and
             fingerprint(original)==op and fingerprint(candidate)==cp and
             fingerprint(original_meta)==fingerprint(target_meta)==mp,"initializer_precommit_drift")
        os.replace(temp,target)
        need(fingerprint(target)==cp and fingerprint(original)==op and
             fingerprint(original_meta)==fingerprint(target_meta)==mp,"initializer_postcommit_drift")
    finally:
        if temp.exists():temp.unlink()
    return "applied"

def selftest():
    import shutil
    from unittest import TestCase
    t=TestCase()
    with tempfile.TemporaryDirectory() as root:
        root=Path(root);origin=root/"original";stage=root/"stage";private=root/"private"
        rel="Assets/Synthetic.cs"
        for p in (origin,stage): (p/"Assets").mkdir(parents=True)
        private.mkdir()
        old=b"class C { C(int a):base(0){} }\n";new=b"class C { C(int a):base(a){} }\n";meta=b"synthetic meta\n"
        for p in (origin,stage):
            (p/rel).write_bytes(old);(p/(rel+".meta")).write_bytes(meta)
        cand=private/"candidate.cs";cand.write_bytes(new)
        args=dict(original_root=origin,stage_root=stage,candidate=cand,relative=rel,
                  original_pin=fingerprint(origin/rel),candidate_pin=fingerprint(cand),meta_pin=fingerprint(origin/(rel+".meta")))
        def call(**changes):return install_candidate(**{**args,**changes})
        def rejected(**changes):
            with t.assertRaises(Exception):call(**changes)
        t.assertEqual(call(),"applied")
        t.assertEqual(call(),"already_applied")
        t.assertEqual((origin/rel).read_bytes(),old);t.assertEqual((stage/rel).read_bytes(),new)
        t.assertEqual((stage/(rel+".meta")).read_bytes(),meta)
        rejected(stage_root=origin)
        rejected(relative="../Synthetic.cs")
        rejected(candidate=stage/rel)
        rejected(candidate_pin=args["original_pin"])
        (stage/rel).write_bytes(b"drift");rejected();(stage/rel).write_bytes(old)
        (stage/(rel+".meta")).write_bytes(b"drift");rejected();(stage/(rel+".meta")).write_bytes(meta)
        cand.write_bytes(b"drift");rejected();cand.write_bytes(new)
        (origin/rel).write_bytes(b"drift");rejected();(origin/rel).write_bytes(old)
        (stage/rel).unlink();(stage/rel).symlink_to(origin/rel);rejected();(stage/rel).unlink();(stage/rel).write_bytes(old)
        cand.unlink();os.link(origin/rel,cand);rejected();cand.unlink();cand.write_bytes(new)
        t.assertEqual(call(),"applied")
        t.assertFalse(any((stage/"Assets").glob(".gt-init-*")))
    print("GT_INITIALIZER_INSTALL_CONTROLS_PASS=15")
if __name__=="__main__":selftest()

#!/usr/bin/env python3
"""Source-only authored differential controls for the optional B46 counters.
Run: python <this script> --repo <checkout containing the original audit and patch>.
No module imports from the game repository: execute only pinned function ASTs.
No source files, export, payload acquisition, or real BC decoder are opened.
"""
import argparse
import ast
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest

AUDIT = Path("tools/gt_rank2_b46_provenance/audit.py")
PATCH = Path("clients/GT/sessions/20261129-top-material-engine-context/b46-first-failure-observation.patch")
OLD = "e5123e3b215498fa7acd07b5d87445bafdd15620"
NEW = "9c07905e3de6b8bbbe12fb72a09ee13c569166df"
PATCH_BLOB = "cda0cc76bcaa3e156a36fe86470170543d56fac5"
FIELD = "candidate_rejection_first_failure_counts"
CATEGORIES = (
    "source_owner_or_object_lookup", "texture_typetree_read", "inline_or_stream_descriptor",
    "candidate_shape", "codec_or_mip_descriptor", "declared_layout_length",
    "stream_manifest_record", "stream_local_availability", "stream_provider_cap",
    "stream_storage_or_extent", "inline_length", "other_pre_admission_exception",
)
CAP = 256 * 1024**2
MAX = 32 * 1024**2
PRIVATE = "AUTHORED_PRIVATE_SENTINEL"
OWNER = "/private/" + PRIVATE + "/authored.assets"
STREAM = PRIVATE + ".resS"
IDENTIFIER = "12345678987654321"
SECRET_TEXT = PRIVATE + " " + OWNER + " " + IDENTIFIER


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def need(ok, code):
    if not ok:
        raise AssertionError(code)


def prepare(repo):
    original = (repo / AUDIT).read_bytes()
    patch = (repo / PATCH).read_bytes()
    need(blob(original) == OLD, "original full blob drift")
    need(blob(patch) == PATCH_BLOB, "patch full blob drift")
    with tempfile.TemporaryDirectory(prefix="b46-authored-only-") as td:
        root = Path(td)
        dest = root / AUDIT
        dest.parent.mkdir(parents=True)
        dest.write_bytes(original)
        patchfile = root / "observer.patch"
        patchfile.write_bytes(patch)
        subprocess.run(["git", "apply", "--check", str(patchfile)], cwd=root, check=True, capture_output=True)
        subprocess.run(["git", "apply", str(patchfile)], cwd=root, check=True, capture_output=True)
        modified = dest.read_bytes()
        need(blob(modified) == NEW, "candidate full blob drift")
        compile(original, "original-audit.py", "exec")
        compile(modified, "candidate-audit.py", "exec")
        subprocess.run(["git", "apply", "--reverse", "--check", str(patchfile)], cwd=root, check=True, capture_output=True)
        subprocess.run(["git", "apply", "--reverse", str(patchfile)], cwd=root, check=True, capture_output=True)
        need(dest.read_bytes() == original, "reverse patch mismatch")
    return original.decode(), modified.decode()


def selected(text, names):
    tree = ast.parse(text)
    nodes = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            nodes.append(node)
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in node.targets):
            nodes.append(node)
    return nodes


def fn(text, name):
    return next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name)


class RemovePhaseMarkers(ast.NodeTransformer):
    """Strip only constant truthy diagnostic markers; preserve every predicate."""
    def visit_BoolOp(self, node):
        self.generic_visit(node)
        if isinstance(node.op, ast.And):
            node.values = [v for v in node.values if not (
                isinstance(v, ast.NamedExpr) and isinstance(v.target, ast.Name) and v.target.id == "failure"
                and isinstance(v.value, ast.Constant) and v.value.value in CATEGORIES)]
        return node


def call_ast(n):
    return ast.dump(n, include_attributes=False)


class HiddenException(Exception):
    # Exception formatting itself is forbidden in the observation.
    formatted = 0
    def __str__(self):
        type(self).formatted += 1
        return SECRET_TEXT
    def __repr__(self):
        type(self).formatted += 1
        return SECRET_TEXT


def secret_fail():
    raise HiddenException(SECRET_TEXT)


class Fields:
    def __init__(self, events, prefix, values):
        self.events, self.prefix, self.values = events, prefix, values
    def __getattr__(self, name):
        self.events.append((self.prefix, name))
        if name not in self.values:
            secret_fail()
        return self.values[name]


class Fixture:
    def __init__(self, ident, **kw):
        self.key = (OWNER, int(IDENTIFIER) + ident)
        self.count = ident + 3  # Deliberately not one: count targets, not consumer slots.
        self.opt = dict(n=16, dimension=2, image_count=1, stripped=0, width=4, height=4,
                        mips=1, fmt=12, layout_size=16, stream=False, inline_len=16,
                        record=True, record_size=128, file=True, symlink=False,
                        stream_size=16, offset=0, fault=None, payload_fault=False)
        self.opt.update(kw)


class Scenario:
    """Mocks every downstream boundary, including the decoder (never real decode)."""
    def __init__(self, fixtures):
        self.events = []
        self.fixtures = {f.key: f for f in fixtures}
        self.active = None
        self.a = SimpleNamespace(original=self)
        self.records = self
        self.payload_calls = 0
        self.mock_observation_calls = 0
        self.candidates = [("exportable_texture2d", f.key, f.count) for f in fixtures]
    @property
    def opt(self):
        return self.active.opt
    def event(self, *args):
        self.events.append(args)
    def obj(self, key, cls):
        self.active = self.fixtures[key]
        self.event("obj", key, cls)
        if self.opt["fault"] == "obj": secret_fail()
        return self
    def read_typetree(self, *, check_read):
        self.event("read_typetree", check_read)
        if self.opt["fault"] == "read": secret_fail()
        return self
    def source_adapter(self, tree, obj):
        self.event("adapter")
        if self.opt["fault"] == "adapter": secret_fail()
        f = self.opt
        tex = Fields(self.events, "tex", dict(
            m_TextureDimension=f["dimension"], m_ImageCount=f["image_count"],
            m_Width=f["width"], m_Height=f["height"], m_MipCount=f["mips"],
            m_TextureFormat=f["fmt"], image_data=bytes(f["inline_len"]),
            m_StreamData=Fields(self.events, "stream", dict(size=f["stream_size"], offset=f["offset"])) ))
        return tex, STREAM if f["stream"] else None
    def layout(self, w, h, m, fmt):
        self.event("layout", w, h, m, fmt)
        if self.opt["fault"] == "layout" or fmt not in (10, 12) or not 0 < w <= 16384 or not 0 < h <= 16384 or not 0 < m <= max(w,h).bit_length():
            secret_fail()
        return [(w, h, 0, self.opt["layout_size"])]
    def get(self, key, default=None):
        self.event("get", key)
        if key == "m_CompleteImageSize": return self.opt["n"]
        if key == "m_MipsStripped": return self.opt["stripped"]
        if key == "Raft_Data/" + STREAM:
            if self.opt["fault"] == "manifest": secret_fail()
            return self if self.opt["record"] else None
        return default
    def exact_rel(self, name):
        self.event("exact_rel", name)
        return "Raft_Data/" + name
    def __truediv__(self, name):
        self.event("path", name)
        if self.opt["fault"] == "path": secret_fail()
        return self
    def is_file(self):
        self.event("is_file")
        if self.opt["fault"] == "stat": secret_fail()
        return self.opt["file"]
    def is_symlink(self):
        self.event("is_symlink")
        return self.opt["symlink"]
    def __getitem__(self, key):
        self.event("record_index", key)
        if key != 1: secret_fail()
        return self.opt["record_size"]
    def payload(self, a, src, key, *, acquire):
        # Only tiny authored bytes. The real payload helper is never imported.
        self.event("mock_payload", key, acquire)
        self.payload_calls += 1
        if acquire: raise AssertionError("acquisition forbidden")
        self.active = self.fixtures[key]
        if self.opt["payload_fault"]: secret_fail()
        n = self.opt["n"]
        if not 0 < n <= 64: secret_fail()
        return self, None, bytes(n), "authored_stub"
    def source_mip_observation(self, tree, raw):
        self.event("mock_mip_observation", len(raw))
        self.mock_observation_calls += 1
        return {"status": "OBSERVED_BC_CHAIN"}  # Stub only, no decoder.


def execute(text, fixtures, enabled=None):
    env = {"hashlib": hashlib}
    sc = Scenario(fixtures)
    env.update(closure=sc, mip=sc, prestage=sc)
    nodes = selected(text, {"need", "MAX_PAYLOAD", "MAX_PROVIDER", "CANDIDATE_REJECTION_CATEGORIES", "candidate_probe"})
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "pinned-excerpts", "exec"), env)
    out, err = io.StringIO(), io.StringIO()
    HiddenException.formatted = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        result = env["candidate_probe"](sc.a, sc, sc.candidates, **({} if enabled is None else {"observe_rejections": enabled}))
    need(HiddenException.formatted == 0, "exception formatted")
    need(not out.getvalue() and not err.getvalue(), "unexpected output")
    safe = json.dumps(result, sort_keys=True)
    for forbidden in (PRIVATE, OWNER, STREAM, IDENTIFIER, "HiddenException", SECRET_TEXT):
        need(forbidden not in safe, "private field leaked")
    return result, sc.events, sc.payload_calls, sc.mock_observation_calls


class Controls(unittest.TestCase):
    original = None
    modified = None
    cases = 0
    def compare(self, fixtures, expected):
        old = execute(self.original, fixtures)
        disabled = execute(self.modified, fixtures, False)
        default = execute(self.modified, fixtures)
        new = execute(self.modified, fixtures, True)
        self.assertEqual(old, disabled)
        self.assertEqual(old, default)
        result = dict(new[0]);counts = result.pop(FIELD)
        self.assertEqual((result, *new[1:]), old)
        self.assertEqual(set(counts), set(CATEGORIES))
        self.assertTrue(all(type(v) is int and v >= 0 for v in counts.values()))
        self.assertEqual(counts, {k: expected.get(k,0) for k in CATEGORIES})
        self.assertEqual(sum(counts.values()), result["unavailable_or_unsupported_candidates"])
        self.assertEqual(result["unavailable_or_unsupported_candidates"] + result["eligible_bounded_source_payload_candidates"],len(fixtures))
        type(self).cases += 1
        return new
    def test_original_predicates_and_selection_unchanged(self):
        a,b=fn(self.original,"candidate_probe"),fn(self.modified,"candidate_probe")
        calls=lambda f:[n for n in ast.walk(f) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="need"]
        ac=[call_ast(n) for n in calls(a)]
        bc=[call_ast(RemovePhaseMarkers().visit(copy.deepcopy(n))) for n in calls(b) if not (
            len(n.args)>1 and isinstance(n.args[1],ast.Constant) and n.args[1].value=="candidate_rejection_count_drift")]
        self.assertCountEqual(ac,bc)
        # Preserve the entire original admission/selection tail byte for byte.
        start="    if not choices:return result\n"
        self.assertEqual(self.original.split(start,1)[1].split("\ndef run(",1)[0],self.modified.split(start,1)[1].split("\ndef run(",1)[0])
        prefix=self.original.split("def candidate_probe(",1)[0]
        self.assertEqual(self.modified.split("CANDIDATE_REJECTION_CATEGORIES=",1)[0],prefix)
        # The only changes outside candidate_probe are a default-off flag and call wiring.
        tail_a=self.original.split("\ndef run(",1)[1]
        tail_b=self.modified.split("\ndef run(",1)[1]
        tail_b=tail_b.replace('candidate_probe(a,src,candidates,observe_rejections=getattr(a,"observe_candidate_rejections",False))','candidate_probe(a,src,candidates)')
        tail_b=tail_b.replace('    p.add_argument("--observe-candidate-rejections",action="store_true",\n                   help="Emit only aggregate pre-admission first-failure counts (default off).")\n','')
        self.assertEqual(tail_a,tail_b)
    def test_all_twelve_fixed_categories(self):
        stream=dict(stream=True,inline_len=0)
        cases=[("source_owner_or_object_lookup",dict(fault="obj")),
            ("texture_typetree_read",dict(fault="read")),
            ("inline_or_stream_descriptor",dict(fault="adapter")),
            ("candidate_shape",dict(n=0)),
            ("codec_or_mip_descriptor",dict(fmt=999)),
            ("declared_layout_length",dict(layout_size=8)),
            ("stream_manifest_record",dict(stream,record=False)),
            ("stream_local_availability",dict(stream,file=False)),
            ("stream_provider_cap",dict(stream,record_size=CAP+1)),
            ("stream_storage_or_extent",dict(stream,stream_size=15)),
            ("inline_length",dict(inline_len=15)),
            ("other_pre_admission_exception",dict(stream,fault="path"))]
        for i,(label,kwargs) in enumerate(cases):
            with self.subTest(category=label):
                new=self.compare([Fixture(i,**kwargs)],{label:1})
                self.assertEqual(new[2:],(0,0))
        self.compare([Fixture(i,**kwargs) for i,(_,kwargs) in enumerate(cases)],{k:1 for k in CATEGORIES})
    def test_multi_failure_counts_first_once_and_short_circuits(self):
        stream=dict(stream=True,inline_len=0)
        rows=[Fixture(0,n=0,fmt=999,stream=True,record=False,file=False),
              Fixture(1,**dict(stream,record=False,file=False,record_size=CAP+1,stream_size=0)),
              Fixture(2,**dict(stream,file=False,symlink=True,record_size=CAP+1,stream_size=0)),
              Fixture(3,**dict(stream,record_size=CAP+1,stream_size=0,offset=CAP+1))]
        result,events,pc,dc=self.compare(rows,{"candidate_shape":1,"stream_manifest_record":1,"stream_local_availability":1,"stream_provider_cap":1})
        self.assertEqual((pc,dc),(0,0))
        self.assertEqual(result["unavailable_or_unsupported_candidates"],4)
        self.assertNotIn(("stream","size"),events)
        self.assertNotIn(("stream","offset"),events)
        self.assertEqual(sum(e[0]=="is_file" for e in events),2)
        self.assertEqual(sum(e[0]=="is_symlink" for e in events),1)
    def test_stream_subchecks_and_private_exceptions(self):
        stream=dict(stream=True,inline_len=0)
        cases=[("stream_manifest_record",dict(stream,fault="manifest")),
               ("stream_local_availability",dict(stream,symlink=True)),
               ("stream_local_availability",dict(stream,fault="stat")),
               ("stream_storage_or_extent",dict(stream,inline_len=1)),
               ("stream_storage_or_extent",dict(stream,record_size=31,offset=16)),
               ("codec_or_mip_descriptor",dict(fault="layout"))]
        for i,(cat,kwargs) in enumerate(cases):
            with self.subTest(category=cat,case=i):self.compare([Fixture(i,**kwargs)],{cat:1})
    def test_shape_and_codec_edges(self):
        for i,kwargs in enumerate([dict(n=True),dict(n=MAX+1),dict(dimension=3),dict(image_count=2),dict(stripped=1)]):
            self.compare([Fixture(i,**kwargs)],{"candidate_shape":1})
        for i,kwargs in enumerate([dict(width=0),dict(height=16385),dict(mips=4),dict(fmt=99)]):
            self.compare([Fixture(i,**kwargs)],{"codec_or_mip_descriptor":1})
    def test_exact_caps_not_rejected_by_diagnostic(self):
        # At the provider cap, a valid tiny stream remains eligible.
        r,_,pc,dc=self.compare([Fixture(0,stream=True,inline_len=0,record_size=CAP,offset=CAP-16)],{})
        self.assertEqual((r["eligible_bounded_source_payload_candidates"],pc,dc),(1,1,1))
        # At the payload cap, stop before allocating any payload in the stub.
        r,_,pc,dc=self.compare([Fixture(1,n=MAX,layout_size=MAX,stream=True,inline_len=0,record_size=CAP,stream_size=MAX,payload_fault=True)],{})
        self.assertEqual((r["eligible_bounded_source_payload_candidates"],pc,dc),(1,1,0))
        self.assertTrue(r["candidate_payload_inconclusive"])
    def test_min_choice_unchanged_and_post_admission_failure_not_counted(self):
        # Inline precedes streamed provider, then n, then key. Only one payload attempt.
        fixtures=[Fixture(0,stream=True,inline_len=0),Fixture(1,n=8,layout_size=8,inline_len=8),Fixture(2,n=8,layout_size=8,inline_len=8),Fixture(3,n=0)]
        r,events,pc,dc=self.compare(fixtures,{"candidate_shape":1})
        self.assertEqual((r["authenticated_candidate_payloads"],r["candidate_consumer_slots"],pc,dc),(1,fixtures[1].count,1,1))
        self.assertIn(("mock_payload",fixtures[1].key,False),events)
        fixtures[1].opt["payload_fault"]=True
        r,events,pc,dc=self.compare(fixtures,{"candidate_shape":1})
        self.assertTrue(r["candidate_payload_inconclusive"])
        self.assertEqual((pc,dc),(1,0))
    def test_empty_and_no_rejection_aggregate(self):
        self.compare([], {})
        self.compare([Fixture(0)], {})


if __name__ == "__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);args=p.parse_args()
    Controls.original,Controls.modified=prepare(args.repo.resolve())
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Controls)
    run=unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps(dict(status="PASS" if run.wasSuccessful() else "FAIL", tests=run.testsRun,
        failures=len(run.failures), errors=len(run.errors), differential_cases=Controls.cases,
        full_original_and_candidate_git_blobs_verified=True, git_apply_check_and_reverse_exact=True,
        syntax_compilation=True, original_module_imported=False, authored_only=True,
        real_payload_acquisition=False, real_bc_decode=False, original_b46_executed=False,
        measured_original_283=False, production=False, unity_executed=False, XAPK=False),sort_keys=True))
    raise SystemExit(0 if run.wasSuccessful() else 1)

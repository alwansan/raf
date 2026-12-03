"""Source-free Vulkan validation canaries. Never reads original assets."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

STAGES = ("vs", "fs")
CATEGORIES = ("pass", "invalid_store_type", "invalid_binary", "unknown_rejection",
              "tool_missing", "timeout", "tool_error", "cli_option_rejected")


def category(result):
    if result.returncode == 0:
        return "pass"
    if result.returncode < 0:
        return "tool_error"
    # Classify only known fixed patterns. Never emit the diagnostic itself.
    raw = result.stderr
    if not isinstance(raw, bytes) or len(raw) > 16384:
        return "unknown_rejection"
    msg = raw.lower()
    matches = []
    if b"opstore" in msg and b"type" in msg and (
            b"does not match" in msg or b"must match" in msg):
        matches.append("invalid_store_type")
    if b"invalid" in msg and (b"magic number" in msg or b"spir-v header" in msg):
        matches.append("invalid_binary")
    return matches[0] if len(matches) == 1 else "unknown_rejection"


def validate(path, runner=subprocess.run):
    try:
        result = runner(["spirv-val", "--target-env", "vulkan1.1", str(path)],
                        capture_output=True, check=False, timeout=20)
        return category(result)
    except FileNotFoundError:
        return "tool_missing"
    except subprocess.TimeoutExpired:
        return "timeout"
    except Exception:
        return "tool_error"


def legacy_cli_canary(path, runner=subprocess.run):
    # Historical invocation, only on a known synthetic valid fixture.
    try:
        result = runner(["spirv-val", "--target-env=vulkan1.1", str(path)],
                        capture_output=True, check=False, timeout=20)
        if result.returncode == 0:
            return "pass"
        if result.returncode < 0:
            return "tool_error"
        stdout, stderr = result.stdout, result.stderr
        if not isinstance(stdout, bytes) or not isinstance(stderr, bytes):
            return "unknown_rejection"
        if len(stdout) + len(stderr) > 65536:
            return "unknown_rejection"
        msg = (stdout + b"\n" + stderr).lower()
        if ((b"usage:" in msg and b"--target-env" in msg) or
                (b"unrecognized option" in msg and b"--target-env" in msg)):
            return "cli_option_rejected"
        return "unknown_rejection"
    except FileNotFoundError:
        return "tool_missing"
    except subprocess.TimeoutExpired:
        return "timeout"
    except Exception:
        return "tool_error"


def pair(candidate, untouched, affected, runner=subprocess.run):
    if affected not in STAGES:
        raise ValueError("stage_outside_contract")
    other = STAGES[1 - STAGES.index(affected)]
    # Both checks execute even when the first fails. Fixed roles, no raw data.
    rows = {affected: {"role": "candidate", "category": validate(candidate, runner)},
            other: {"role": "untouched", "category": validate(untouched, runner)}}
    return {"stages": rows, "both_valid": all(v["category"] == "pass" for v in rows.values())}


def fixture(stage, bad_store=False):
    if stage not in STAGES:
        raise ValueError("stage_outside_contract")
    entry = 'OpEntryPoint Vertex %main "main" %out' if stage == "vs" else (
        'OpEntryPoint Fragment %main "main" %out\nOpExecutionMode %main OriginUpperLeft')
    decoration = "BuiltIn Position" if stage == "vs" else "Location 0"
    return "\n".join(("OpCapability Shader", "OpMemoryModel Logical GLSL450", entry,
        "OpDecorate %out " + decoration, "%void = OpTypeVoid",
        "%fn = OpTypeFunction %void", "%float = OpTypeFloat 32",
        "%v4 = OpTypeVector %float 4", "%ptr = OpTypePointer Output %v4",
        "%out = OpVariable %ptr Output", "%zero = OpConstant %float 0",
        "%one = OpConstant %float 1", "%vec = OpConstantComposite %v4 %zero %zero %zero %one",
        "%main = OpFunction %void None %fn", "%label = OpLabel",
        "OpStore %out " + ("%zero" if bad_store else "%vec"),
        "OpReturn", "OpFunctionEnd", ""))


def assemble(folder, stage, bad=False):
    label = stage + ("-bad" if bad else "-good")
    src, dst = folder / (label + ".spvasm"), folder / (label + ".spv")
    src.write_text(fixture(stage, bad), encoding="utf-8")
    try:
        result = subprocess.run(["spirv-as", "--target-env", "vulkan1.1", str(src), "-o", str(dst)],
                                capture_output=True, check=False, timeout=20)
        if result.returncode != 0 or not dst.is_file():
            raise ValueError("fixture_assembly_failed")
    except Exception:
        raise ValueError("fixture_assembly_failed") from None
    return dst


class Controls(unittest.TestCase):
    def test_categories(self):
        for code, raw, expected in (
            (0,b"","pass"), (1,b"OpStore type does not match object","invalid_store_type"),
            (1,b"Invalid SPIR-V magic number","invalid_binary"),
            (1,b"private-path secret ID","unknown_rejection"),
            (1,b"OpStore type must match; Invalid SPIR-V header","unknown_rejection"),
            (1,b"x"*16385,"unknown_rejection"), (-9,b"","tool_error")):
            self.assertEqual(category(SimpleNamespace(returncode=code, stderr=raw)),expected)

    def test_both_roles_and_no_short_circuit(self):
        for stage in STAGES:
            calls = []
            def runner(cmd, **kwargs):
                calls.append(cmd[-1])
                self.assertEqual(cmd[:3],["spirv-val","--target-env","vulkan1.1"])
                return SimpleNamespace(returncode=int(cmd[-1]=="private-candidate"),stderr=b"unknown")
            report = pair("private-candidate","private-other",stage,runner)
            self.assertEqual(calls,["private-candidate","private-other"])
            self.assertFalse(report["both_valid"])
            self.assertEqual(report["stages"][stage],{"role":"candidate","category":"unknown_rejection"})
            self.assertNotIn("private",json.dumps(report))

    def test_untouched_failure(self):
        def runner(cmd, **kwargs):
            return SimpleNamespace(returncode=int(cmd[-1]=="other"),stderr=b"OpStore type must match")
        report = pair("candidate","other","fs",runner)
        self.assertEqual(report["stages"]["fs"]["category"],"pass")
        self.assertEqual(report["stages"]["vs"]["category"],"invalid_store_type")
        self.assertFalse(report["both_valid"])

    def test_pass_and_double_failure(self):
        for code in (0,1):
            report = pair("a","b","vs",lambda *a,**k:SimpleNamespace(returncode=code,stderr=b"unknown"))
            self.assertEqual(report["both_valid"],code==0)
            self.assertEqual(len(report["stages"]),2)

    def test_exceptions(self):
        for error,expected in ((FileNotFoundError("private"),"tool_missing"),
             (subprocess.TimeoutExpired("private",20,stderr=b"secret"),"timeout"),
             (RuntimeError("secret"),"tool_error")):
            def runner(*a,**k):
                raise error
            self.assertEqual(validate("private",runner),expected)

    def test_invalid_stage(self):
        with self.assertRaisesRegex(ValueError,"stage_outside_contract"):
            pair("a","b","unknown")

    def test_legacy_cli_canary(self):
        for code,out,err,expected in (
            (1,b"Usage: spirv-val --target-env",b"","cli_option_rejected"),
            (1,b"",b"Unrecognized option: --target-env=vulkan1.1","cli_option_rejected"),
            (1,b"",b"private path secret ID","unknown_rejection"),
            (0,b"",b"","pass"), (-9,b"",b"","tool_error"),
            (1,b"x"*65537,b"","unknown_rejection")):
            def runner(cmd, **kwargs):
                self.assertEqual(cmd,["spirv-val","--target-env=vulkan1.1","synthetic"])
                return SimpleNamespace(returncode=code,stdout=out,stderr=err)
            self.assertEqual(legacy_cli_canary("synthetic",runner),expected)

    def test_fixture_shapes(self):
        for stage in STAGES:
            self.assertIn("OpStore %out %vec",fixture(stage))
            self.assertIn("OpStore %out %zero",fixture(stage,True))


def real_canaries():
    observations = {}
    cli_comparison = {}
    with tempfile.TemporaryDirectory(prefix="gt-source-free-validator-") as tmp:
        root = Path(tmp)
        good = {s:assemble(root,s) for s in STAGES}
        bad = {s:assemble(root,s,True) for s in STAGES}
        for stage in STAGES:
            current = validate(good[stage])
            legacy = legacy_cli_canary(good[stage])
            cli_comparison[stage] = {"split":current,"equals":legacy}
        print("GT_SOURCE_FREE_VALIDATOR_CLI " + json.dumps(cli_comparison,sort_keys=True))
        if any(row != {"split":"pass","equals":"cli_option_rejected"} for row in cli_comparison.values()):
            raise ValueError("cli_comparison_contract")
        for stage in STAGES:
            other = STAGES[1-STAGES.index(stage)]
            for label,a,b,expected in (
                 ("both_valid",good[stage],good[other],("pass","pass")),
                 ("candidate_invalid",bad[stage],good[other],("invalid_store_type","pass")),
                 ("untouched_invalid",good[stage],bad[other],("pass","invalid_store_type")),
                 ("both_invalid",bad[stage],bad[other],("invalid_store_type","invalid_store_type"))):
                report = pair(a,b,stage)
                observed = (report["stages"][stage]["category"],report["stages"][other]["category"])
                if observed != expected or report["both_valid"] != (expected==("pass","pass")):
                    print("GT_SOURCE_FREE_VALIDATOR_MISMATCH " + json.dumps(
                        {"stage":stage,"case":label,"expected":expected,"observed":observed,
                         "both_valid":report["both_valid"]},sort_keys=True))
                    raise ValueError("real_canary_contract")
                observations[stage+"_"+label] = report
    if Path(tmp).exists():
        raise ValueError("scratch_cleanup_failed")
    return {"status":"PASS_SOURCE_FREE_VULKAN_VALIDATOR_CANARIES",
            "real_canaries":len(observations),"observations":observations,
            "cli_comparison":cli_comparison,"cli_comparison_calls":4,"real_validation_calls":20,
            "source_read":False,"scratch_removed":True,"original_failure_cause_proven":False,
            "strict_acceptance_changed":False,"production_integration":False,
            "unity":False,"device":False,"XAPK":False}


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Controls)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(2)
    import sys
    if sys.argv[1:] == ["--real"]:
        try:
            print("GT_SOURCE_FREE_VALIDATOR " + json.dumps(real_canaries(),sort_keys=True))
        except Exception as exc:
            fixed = ("fixture_assembly_failed","cli_comparison_contract","real_canary_contract","scratch_cleanup_failed")
            phase = exc.args[0] if type(exc) is ValueError and len(exc.args)==1 and exc.args[0] in fixed else "unknown"
            print("GT_SOURCE_FREE_VALIDATOR_INCONCLUSIVE " + json.dumps({"phase":phase}))
            raise SystemExit(3) from None
    elif sys.argv[1:]:
        raise SystemExit(2)

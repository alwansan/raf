#!/usr/bin/env python3
"""Audit archived FFT strict numeric summaries; no new GPU measurements."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile
from audit_compute_archives import ROOT, MODES, need, sha, git_blob, get_json, get_api, zip_members, selftest

RUN = 47111380706
COMMIT = "c6b8dc6f44ff259f2ac385104e25f3897e130baa"
RECEIPT = "fft512_lut_strict_47111380706.json"
RECEIPT_BLOB = "d2df094be6c850f981d9b95431bd13bc0908d077"
PRIOR = "fft512_twiddle_census_47108424039.json"
PRIOR_BLOB = "c218cea6d7b0e32cb146edff626746fe8004c514"
FORMATS = ("rg16f", "rg32f", "rgba16f", "rgba32f")
CASES = (
    ("frame0", 0, 0, 0, 512),
    ("stale_frame0", 0, 0, 262130, 0),
    ("frame1", 1, 0, 0, 512),
    ("wrong_direction", 1, 1, 261752, 512),
    ("restored_frame1", 1, 0, 0, 512),
)
FIELDS = ("format","name","pixels","frame","negative","row_bad","final_bad","separated","detected","guard_bad","max_micro","row_groups","column_groups")
EXPECTED_PASS = "FFTP_PASS formats=4 cases=20 size=512x512 pixels=5242880 paired_samples=10485760 nonquarter=true reused_images=true"

def pinned(name, blob):
    raw = (ROOT/"qa"/"evidence"/name).read_bytes()
    need(git_blob(raw) == blob, "receipt blob mismatch")
    return json.loads(raw)

def read_digest_lines(data):
    out = {}
    for line in data.decode("utf-8").splitlines():
        m = re.fullmatch(r"([a-f0-9]{64})  (\S+)", line)
        need(m is not None, "invalid FFT digest line")
        key = m[2] if m[2].startswith("qa/") else Path(m[2]).name
        need(key not in out, "duplicate FFT digest name")
        out[key] = m[1]
    return out

def parse_cases(lines):
    out = []
    for line in lines:
        if not line.startswith("FFTP_CASE "):
            continue
        parts = line.split()[1:]
        need(len(parts) == len(FIELDS), "FFT case field census")
        pairs = [x.split("=",1) for x in parts]
        need(all(len(x)==2 for x in pairs) and tuple(x[0] for x in pairs)==FIELDS, "FFT case field identity")
        need(all(re.fullmatch(r"[0-9]+", x[1]) for x in pairs[2:]), "FFT noninteger")
        out.append({k: v if k in FIELDS[:2] else int(v) for k,v in pairs})
    need(len(out)==20, "FFT case census")
    return out

def compare_cases(lines, record, prior):
    need(lines.count("FFTP_BACKEND "+record["marker"])==1, "FFT backend identity")
    need(sum(x.startswith("FFTP_BACKEND ") for x in lines)==1, "FFT backend census")
    observed = parse_cases(lines)
    need(observed == record["cases"], "FFT archived/retained case mismatch")
    need(lines.count(EXPECTED_PASS)==1, "FFT completion marker")
    comparison = {}
    totals = {"half":0,"full":0}
    for i, fmt in enumerate(FORMATS):
        need(lines.count(f"FFTP_CAP format={fmt} query=0 admitted=1")==1, "FFT format capability")
        need(lines.count(f"FFTP_FORMAT_PASS format={fmt} cases=5 pixels=1310720 paired_samples=2621440 reused_images=2")==1, "FFT format completion")
        precision = "half" if "16f" in fmt else "full"
        limit = 25000 if precision == "half" else 200
        comparison[fmt] = {}
        for j, (name,frame,negative,sep,groups) in enumerate(CASES):
            x = observed[i*5+j]
            required = {"format":fmt,"name":name,"pixels":262144,"frame":frame,"negative":negative,
                        "row_bad":0,"final_bad":0,"separated":sep,"detected":sep,"guard_bad":0,
                        "row_groups":groups,"column_groups":groups}
            need(all(x[k]==v for k,v in required.items()), "FFT fixed case contract")
            need(0<=x["max_micro"]<=limit, "FFT strict precision limit")
            old = prior["stats"]["lut"][fmt][name]
            need(old["numeric_pass"] is True and old["limit_micro"]==limit and
                 all(old[k]==required[k] for k in ("row_bad","final_bad","separated","detected","guard_bad","row_groups","column_groups")),
                 "FFT prior census contract")
            comparison[fmt][name] = {"swiftshader_census_max_micro":old["max_micro"],
                                    "strict_max_micro":x["max_micro"],"limit_micro":limit}
            totals[precision] = max(totals[precision],x["max_micro"])
    need(sum(x.startswith("FFTP_CAP ") for x in lines)==4, "FFT capability census")
    need(sum(x.startswith("FFTP_FORMAT_PASS ") for x in lines)==4, "FFT completion census")
    need(totals==record["max_micro"], "FFT error maximum")
    need(record["positions"]==sum(x["pixels"] for x in observed)==5242880 and
         record["paired_samples"]==10485760, "FFT sample aggregate")
    return comparison,totals

def fixture_controls(record, prior):
    # These are authored log fixtures, not GPU observations.
    lines = ["FFTP_BACKEND "+record["marker"], EXPECTED_PASS]
    for fmt in FORMATS:
        lines += [f"FFTP_CAP format={fmt} query=0 admitted=1",
                  f"FFTP_FORMAT_PASS format={fmt} cases=5 pixels=1310720 paired_samples=2621440 reused_images=2"]
    lines += ["FFTP_CASE "+" ".join(f"{k}={x[k]}" for k in FIELDS) for x in record["cases"]]
    compare_cases(lines,record,prior)
    def reject(mutant):
        try:
            compare_cases(mutant,record,prior)
        except ValueError:
            return
        raise ValueError("mutant accepted")
    idx = next(i for i,x in enumerate(lines) if x.startswith("FFTP_CASE "))
    reject(lines[:idx]+lines[idx+1:])
    reject(lines+[lines[idx]])
    changed = lines.copy()
    changed[idx] = changed[idx].replace("row_bad=0","row_bad=1")
    reject(changed)
    changed = lines.copy()
    changed[idx] = re.sub(r"max_micro=\d+","max_micro=25001",changed[idx])
    reject(changed)
    reject([x for x in lines if x != EXPECTED_PASS])
    print("FFT_ARCHIVE_CONTROLS_PASS controls=6",flush=True)

def audit():
    need(os.environ.get("GITHUB_REPOSITORY")=="alwansan/raf" and
         os.environ.get("GITHUB_REF")=="refs/heads/qa/android-emulator","branch scope")
    rec = pinned(RECEIPT,RECEIPT_BLOB)
    prior = pinned(PRIOR,PRIOR_BLOB)
    need(rec["run"]==RUN and rec["commit"]==COMMIT and rec["conclusion"]=="success" and
         rec["production_admission"] is False and rec["limits_micro"]=={"half":25000,"full":200},
         "FFT retained identity")
    need(prior["run"]==47108424039 and prior["conclusion"]=="success" and prior["admission"] is False,
         "FFT census identity")
    fixture_controls(rec["backends"]["swiftshader"],prior)
    token = os.environ["GITHUB_TOKEN"]
    need(bool(token),"missing read token")
    run = get_json("/actions/runs/%d"%RUN,token)
    need(run["id"]==RUN and run["head_sha"]==COMMIT and run["head_branch"]=="qa/android-emulator" and
         run["status"]=="completed" and run["conclusion"]=="success","FFT API run identity")
    source = ROOT/"qa"/"fft512_phase_probe.comp"
    need(sha(source.read_bytes())=="1e02ab08360bca2a8db9eb12c9f80981e0e624576a9e50c2a85eee2e1f6f03b1","FFT base source")
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/"lut.comp"
        p=subprocess.run([sys.executable,"-B",str(ROOT/"qa"/"fft512_twiddle_lut.py"),str(source),str(target)],
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
        need(p.returncode==0 and b"FFTD_LUT_SOURCE_PASS entries=256 span_indices=511 source_changes=2" in p.stdout,"FFT source regeneration")
        regenerated=target.read_bytes()
    results={}
    for mode in MODES:
        record=rec["backends"][mode]; art=record["artifact"]; aid=art["id"]
        m=get_json("/actions/artifacts/%d"%aid,token)
        need(m["id"]==aid and m["expired"] is False and m["workflow_run"]["id"]==RUN and
             m["digest"]==art["digest"] and m["size_in_bytes"]==art["bytes"],"FFT artifact metadata")
        raw=get_api("/actions/artifacts/%d/zip"%aid,token,archive=True)
        files=zip_members(raw,art["bytes"],art["digest"])
        hashes=read_digest_lines(files["fftp-shaders.txt"])
        hashes.update(read_digest_lines(files["fftp-host-sha256.txt"]))
        need(hashes==record["hashes"] and len(hashes)==10,"FFT recorded hash census")
        need(files["fftl-lut.comp"]==regenerated and sha(regenerated)==hashes["lut.comp"],"FFT archived LUT identity")
        for name in ("qa/fft512_sample.comp","qa/fft512_phase_probe.c"):
            need(sha((ROOT/name).read_bytes())==hashes[name],"FFT checked-in source hash")
        need(files["fftp-executable-sha256.txt"].decode().splitlines()==["host="+hashes["fftp"],"guest="+hashes["fftp"]]
             and hashes["fftp"]==record["host_guest_elf"],"FFT ELF receipt")
        text=files["fftp-runtime.txt"].decode("utf-8")
        comparison,maxima=compare_cases(text.splitlines(),record,prior)
        need(json.loads(files["fftp-backend-comparison.json"])==comparison,"FFT archived comparison JSON")
        if mode=="swiftshader":
            need(all(x["strict_max_micro"]==x["swiftshader_census_max_micro"] for fmt in comparison.values() for x in fmt.values()),"FFT SwiftShader prior maxima")
        results[mode]={"artifact":aid,"zip_sha256":sha(raw),"zip_bytes":len(raw),"members":len(files),
                       "runtime_sha256":sha(files["fftp-runtime.txt"]),"comparison_sha256":sha(files["fftp-backend-comparison.json"]),
                       "lut_sha256":sha(regenerated),"max_micro":maxima,"cases":20,"reported_positions":5242880,
                       "reported_paired_samples":10485760,"logged_hashes":hashes}
        print(f"FFT_ARCHIVE_PASS backend={mode} artifact={aid} cases=20 reported_positions=5242880 half_max_micro={maxima['half']} full_max_micro={maxima['full']}",flush=True)
    need(results[MODES[0]]["logged_hashes"]==results[MODES[1]]["logged_hashes"],"FFT cross-backend hashes")
    for x,y in zip(rec["backends"][MODES[0]]["cases"],rec["backends"][MODES[1]]["cases"]):
        need({k:v for k,v in x.items() if k!="max_micro"}=={k:v for k,v in y.items() if k!="max_micro"},"FFT cross-backend aggregate contract")
    report={"schema":1,"status":"PASS","source_run":RUN,"source_commit":COMMIT,
            "archives":2,"summary_cases":40,"reported_positions":10485760,"reported_paired_samples":20971520,
            "raw_samples_independently_recomputed":False,"raw_pixel_parity_claimed":False,
            "zip_digest_crc_checked":True,"lut_source_regenerated":True,"logged_hashes_match":10,
            "production_admission":False,"game":False,"native_arm64":False,"backends":results}
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/fft-archive-audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print("FFT_ARCHIVE_AUDIT_PASS archives=2 summary_cases=40 reported_positions=10485760 raw_pixel_parity=false admission=false",flush=True)

if __name__=="__main__":
    try:
        selftest()
        audit()
    except (ValueError, KeyError, OSError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        print("FFT_ARCHIVE_AUDIT_FAIL type="+type(exc).__name__,file=sys.stderr,flush=True)
        if isinstance(exc,ValueError) and not isinstance(exc,json.JSONDecodeError):
            print("FFT_ARCHIVE_AUDIT_CATEGORY "+str(exc),file=sys.stderr,flush=True)
        sys.exit(1)

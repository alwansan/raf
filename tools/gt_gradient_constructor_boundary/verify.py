#!/usr/bin/env python3
"""Verify the authored editor probe; retain only aggregate data."""
import copy
import json
import os
import sys
from pathlib import Path
from itertools import product

FLAGS = ("guard", "distinctInstances", "initialFields", "gradientEndpoints", "curveLinear",
         "mutationIsolated", "persistenceKeys", "persistenceSamples", "persistenceIdentity",
         "wrongValuesRejected", "missingAssetRejected", "assetDeleted", "completed")
LIMITS = ("originalBindingVerified", "originalCodeExecuted", "originalNativeExecutionVerified",
          "callbackSafetyVerified", "production", "device", "XAPK")

def fit(rows):
    # One candidate per owner, preserving joint return/arity buckets.
    # The original published aggregate did not pair individual owners with shapes.
    return sum(rows[0][a]*rows[1][b]*rows[2][c]
               for a,b,c in product(range(4),repeat=3)
               if sum(x<2 for x in (a,b,c))==2 and sum(x%2 for x in (a,b,c))==2)

def check(q, run):
    assert set(q)=={"runId","unityVersion","rows",*FLAGS,*LIMITS}
    assert q["runId"]==run and q["unityVersion"]=="2021.3.45f2"
    assert all(q[k] is True for k in FLAGS) and all(q[k] is False for k in LIMITS)
    rows=q["rows"]; assert len(rows)==3
    for i,r in enumerate(rows):
        assert set(r)=={"owner","members","matchingFamily","unresolvedCalls","candidates","direct"}
        assert type(r["owner"]) is int and r["owner"]==i
        for k in ("members","matchingFamily","unresolvedCalls"):
            assert type(r[k]) is int and 0<=r[k]<=4096
        for k in ("candidates","direct"):
            assert len(r[k])==5 and all(type(x) is int and 0<=x<=4096 for x in r[k])
        assert sum(r["candidates"])==r["matchingFamily"]<=r["members"]
        assert all(a<=b for a,b in zip(r["direct"],r["candidates"]))
    return {"scope":"authored_editor_public_constructor_and_installed_metadata_shape_diagnostic",
            "source_free":True,"rows":rows,"controls":len(FLAGS),
            "aggregate_candidate_combinations":fit([r["candidates"] for r in rows]),
            "direct_constructor_candidate_combinations":fit([r["direct"] for r in rows]),
            "all_public_controls_pass":True,"original_binding_verified":False,
            "original_code_executed":False,"original_native_execution_verified":False,
            "callback_safety_verified":False,"production":False,"device":False,"XAPK":False}

def selftest():
    row=lambda i,n:dict(owner=i,members=1,matchingFamily=1,unresolvedCalls=0,candidates=n,direct=n[:])
    q=dict(runId="fixture",unityVersion="2021.3.45f2",rows=[row(0,[1,0,0,0,0]),row(1,[0,1,0,0,0]),row(2,[0,0,0,1,0])])
    q.update({k:True for k in FLAGS});q.update({k:False for k in LIMITS})
    assert check(q,"fixture")["aggregate_candidate_combinations"]==1
    bads=[]
    for key in ("completed","mutationIsolated","persistenceKeys","guard"):
        z=copy.deepcopy(q);z[key]=False;bads.append(z)
    z=copy.deepcopy(q);z["originalBindingVerified"]=True;bads.append(z)
    z=copy.deepcopy(q);z["rows"][1]["direct"][0]=1;bads.append(z)
    z=copy.deepcopy(q);z["runId"]="stale";bads.append(z)
    for z in bads:
        try: check(z,"fixture")
        except AssertionError: continue
        raise AssertionError("accepted negative fixture")
    assert fit([[0,0,0,0,1]]*3)==0
    print("GT_CONSTRUCTOR_BOUNDARY_VERIFIER_CONTROLS_PASS=9")

if __name__=="__main__":
    if sys.argv[1:]==["selftest"]: selftest()
    else:
        private=Path(sys.argv[1]); output=Path(sys.argv[2]); run=os.environ["GT_MIP_RUN_ID"]
        assert os.environ["UNITY_OUTCOME"]=="success"
        assert (private/"editor-output-private").read_text().strip()==run
        p=private/"result.json"; assert p.is_file() and 0<p.stat().st_size<=65536
        q=check(json.loads(p.read_text()),run)
        with output.open("x") as f: json.dump(q,f,sort_keys=True)
        print("GT_CONSTRUCTOR_BOUNDARY_EDITOR_CENSUS "+json.dumps(q,sort_keys=True))
        print("GT_CONSTRUCTOR_BOUNDARY_EDITOR_INDEPENDENT_AGGREGATE_PASS")

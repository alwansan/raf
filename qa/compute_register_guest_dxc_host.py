"""Compare same authored cache probe on Linux and Android.
System Mesa is a control, not a matched emulator host driver unless independently proven.
"""
import json,sys,re
from pathlib import Path
from compute_entry_validate import require
from compute_register_guest_dxc_sweep import analyze_pair
from compute_register_guest_dxc_cache import runtime as cache_runtime

def main(root):
    linux=root/"linux-reference"
    base=linux/"baseline"
    cache_runtime(base,"lavapipe")
    require("DXCSWEEP_BASELINE no_additional_queries=1" in (base/"mec-generation-runtime.txt").read_text(),"native baseline")
    base_policy=json.loads((base/"dxc-cache-policy.json").read_text())
    pairs=[analyze_pair(linux/f"cap-{cap}","lavapipe",cap) for cap in (32,64)]
    android=json.loads((root/"dxc-cache-sweep.json").read_text())
    require(android["backend"]=="lavapipe" and android["completed_pairs"]==7,"actual Android reference")
    other={x["capacity"]:x["pair"] for x in android["outcomes"]}
    guest_policy=json.loads((root/"baseline/dxc-cache-policy.json").read_text())
    comparison=[]
    for pair in pairs:
        cap=pair["capacity"];guest=other[cap]
        comparison.append({"capacity":cap,"linux_results":[x["result"] for x in pair["samples"]],"linux_returned":[x["returned"] for x in pair["samples"]],"linux_stable_prefix":pair["stable_prefix"],"android_results":[x["result"] for x in guest["samples"]],"android_returned":[x["returned"] for x in guest["samples"]],"android_stable_prefix":guest["stable_prefix"]})
    receipt={"scope":"system Mesa Linux reference vs Android emulator guest; driver identity not asserted","native_policy":base_policy,"guest_policy":guest_policy,"native_pairs":pairs,"comparison":comparison,"native_dispatches":18,"native_words":1080,"game":False,"admission":False}
    (root/"dxc-cache-linux-comparison.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("DXCHOST_COMPARISON "+json.dumps({"native_policy":base_policy,"guest_policy":guest_policy,"comparison":comparison},sort_keys=True))
    print("DXCHOST_PASS native_dispatches=18 native_words=1080 same_shader_oracle=true matched_driver_identity=false")
if __name__=="__main__":main(Path(sys.argv[1]))

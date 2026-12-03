#!/usr/bin/env python3
"""Require all three actual runtime paths to equal prior exact raw evidence."""
import json
import sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_axis_validate import verify

def main(mode,root,reference):
    old=json.loads(reference.read_text())
    require(old["run"]==47161460923 and old["conclusion"]=="success","historical identity")
    expect=old["audit"]["raw_rows"]
    require(len(expect)==18,"historical census")
    baseline=None
    for variant in ("named","stripped","renamed"):
        text=(root/f"msf-{variant}-runtime.txt").read_text()
        verify(mode,text)
        lines=text.splitlines()
        rows=[x for x in lines if x.startswith("MEC_ROW ")]
        markers=[x for x in lines if x.startswith(("MSE_SHAPE ","MSE_OBSERVED ","MEC_CASE ","MSE_GUEST_PASS "))]
        require(rows==expect and len(markers)==19,"historical raw parity")
        if baseline is None:baseline=markers
        else:require(markers==baseline,"runtime marker parity")
        print(f"MSF_VARIANT_PASS variant={variant} exact_historical_words=360 markers=19")
    print("MSF_PASS variants=3 dispatches=18 raw_words=1080 historical_parity=1080 metadata_variants=2 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==4,"arguments")
    main(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))

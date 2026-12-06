"""GPU admission of the exact weighted-exhaustive authored ASTC candidate.
Reuses the previously admitted real encoder guest and independent sampling oracle."""
import contextlib, io, json, sys
from pathlib import Path
import astc_encoder_quality as q
import astc_encoder_search as search

EXPECTED_HASHES=json.loads('{"0-0-0":["ee6b2fc182a64b7e01ccea27869376b0dcc7eaa4b722c47681a906fa72150b1c","0e342d8fd11bdfd22773f11235779d949192421b7f6f0c619abe332b7530a953","fce544bc1b8c62f2abe13d68e45cd732c0747997ca0a56127cd6c3f57e606fe8"],"0-0-1":["d119c3cc6f58f7f2a2bd5f398c995c366fecc2d539d477407f6bc7bda6986313","36d4c0029be8fbafd0ffa8abdd12df5d1e9480e5044a5cc8a9b99bee51847de4","534e528460260b79c199bdb0e92699857313c03f9bd04dedb61d69842975ed7e"],"0-0-2":["8cbc63b72a67d27997960567f0c05bf2bb983d2443873a73a55f3396452586db","cabfd58f6189d8b9cc4633006a09bfa9068fe7ea54b22245dbb03eb6f720e74e","e91f7778b03aa1daf737bca40a406877dae96dd3ea7569c739f82d55b6e5fbed"],"0-1-0":["67b562b3fceeb60b6e30b6c431d3207023be5fd85daefdacb1f8a6c7616bb90c","a12344765569a13b7026a6763c264a170554cadfcb2c88ccda7688fab4d84570","f5a94fe9f36f88dd4b574a099be72e69610be2ad2acf5a95bb691167ca3747e6"],"0-1-1":["aaf9792b2b68db57518b6420d47749eb1e93a48280ef511fd1b7d7fd5d7a7bca","9f3940a6ed8baae54852e4edd19e5c0f80915141b58a06c2b4cee9519fb777b7","66c6aa802865b3f2b7065dad1296b1c5c030c048620549f52cfd89c2b77a9400"],"0-1-2":["06cd6c83fba8861c9d7219cf0e6438a15e9787ec4b57e044d653f63b951a3c10","238ae65649dc2bee16a79b3eeedd3c2dfd627d44f6d2a5c921546c17f2938aaf","edd7d56114bee58ff674d2b22045817ea104bd62245bbe59c1d93a532e8a10b3"],"1-0-0":["3a170f530073cacd30f3e631a23667d06726814b5bf9cc9937fe47769f542a26","0ed68372053582f5b403faae4a262ebe014c50e419db9ce1ad232db6aa5ae887","29c689072ee94f6abc43ebacbab1cf4de0cf0958d41069f77ee5ab96624176ce"],"1-0-1":["3556d359b34c73cc6c81f0dccbfbff26ab65b58f341595dd4ef5bec985ec07db","db4ec10d8642f9d58811a729e649ca0d910fa3bc4b290b06780bce407a313957","938fa09889afa6471c09870550fb2520e90129604ddf6369fbc1d9aac8da98e5"],"1-0-2":["3acf1660c70d8560d6290a9dfd1c67917684951879680776f262e3d3950c95a7","9a51e8db164d5dd2e3bdf381dec268cbfc55457b9edfdb5ad72a3eac747c6c84","3eb139e22658d50b756e9b45e3aef7debac292081faa8e657c5ca6b886eaf858"],"1-1-0":["9c7e94404762675ae8e5c6164f643885efe144813aa9a9cf0bef7bb107ca47b4","bd58960dfc2184ab398f83c45c1983f8ae60843b3e61ad599ecdeda79e613169","945fb38c2ef6bb43b11902d9e12ef5d87dff38bc6d16988f3bf04b2aa4386d97"],"1-1-1":["43a04f5d4b12870c4c795aaf8c9ec0419a2951aa23241d1b30aa1eee1cd3a9b7","bd48105a0a3b5988195128b884c0de05c2f2cd9054460ca205fff22c5574b11e","275671191b2a2b49ac3575d09076a5a801a63946208ffd5a8680bbdb7714efb5"],"1-1-2":["f77cb69b05f99e9fd3e90afe6b2157300d72b97b6844930754e2e6899b9f21d3","530960113bdb2e74355ef8125946f5aebcd9e20193bae45a485c7e1db060438f","b5890d162ebf5d9a5f5e04e5178689d2a49364c71af9cc65ed62bb9f51fbd060"]}')
EXPECTED_SAMPLE_METRICS=json.loads('{"alpha_byte":{"max":16,"nonzero":509,"p95":7,"sum":1249},"count":640,"green_byte":{"max":17,"nonzero":525,"p95":8,"sum":1635},"product_numerator":{"max":5360,"nonzero":607,"p95":1812,"sum":316863},"rgba_byte":{"max":22,"nonzero":636,"p95":13,"sum":3609}}')

def prepare(out,encoder):
    q.calibrate()
    result=search.candidate(out,encoder,"weighted_exhaustive",search.OPTIONS["weighted_exhaustive"])
    assert result["all_samples"]==EXPECTED_SAMPLE_METRICS
    assert {row["key"]:row["hashes"] for row in result["rows"]}==EXPECTED_HASHES
    source,compressed,decoded={}, {}, {}
    manifest=[]
    for row in result["rows"]:
        s,l,m=map(int,row["key"].split("-"))
        k=s,l,m; w,h=q.size(m); base=out/row["key"]
        a=q.source(l,m,s); b=q.payload(base.with_suffix(".astc").read_bytes(),w,h); c=q.decode(b,w,h)
        assert [q.sha(a),q.sha(b),q.sha(c)]==EXPECTED_HASHES[row["key"]]
        source[k],compressed[k],decoded[k]=a,b,c
        base.with_suffix(".rgba").write_bytes(c)
        manifest.append(dict(swap=s,layer=l,mip=m,w=w,h=h,source_sha256=q.sha(a),astc_payload_sha256=q.sha(b),decoded_sha256=q.sha(c),
                             bytes=len(b),non_void_blocks=row["nonvoid"],quality=row["quality"]))
    header="#include <stdint.h>\n"+q.arrays("authored_pixels",source,660)+q.arrays("decoded_pixels",decoded,660)+q.arrays("astc_blocks",compressed,192)
    (out/"astc_quality_data.h").write_text(header)
    (out/"manifest.json").write_text(json.dumps(dict(rows=manifest,non_void_blocks=sum(row["nonvoid"] for row in result["rows"]),decoder_calibrated=True,source_free=True,
        original_compression_verified=False,game=False,phone=False),sort_keys=True,indent=2)+"\n")
    print("AEQ_WEIGHTED_PINNED "+json.dumps(dict(prior_run=47606084158,exact_rows=12,total_bytes=1088,all_sample_metrics_exact=True),sort_keys=True))

def audit(out,log):
    report=json.loads((out/"manifest.json").read_text())
    assert len(report["rows"])==12
    assert {f'{row["swap"]}-{row["layer"]}-{row["mip"]}':[row["source_sha256"],row["astc_payload_sha256"],row["decoded_sha256"]] for row in report["rows"]}==EXPECTED_HASHES
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf):
        q.audit(out,log)
    lines=buf.getvalue().splitlines()
    marks=[line for line in lines if line.startswith("AEQ_AUDIT ")]
    assert len(marks)==1
    actual=json.loads(marks[0][10:])
    assert actual["decoded_vs_source"]==EXPECTED_SAMPLE_METRICS
    assert actual["samples"]==1280 and actual["rollback"]==256
    print(buf.getvalue(),end="")
    print("AEQ_WEIGHTED_ADMISSION "+json.dumps(dict(status="OBSERVED_AUTHORED_WEIGHTED_ASTC_GPU_SAMPLING",prior_run=47606084158,
        exact_candidate_rows=12,decoded_metrics_exact=True,samples=1280,rollback=256,
        actual_gpu_vs_source=actual["gpu_vs_source"],original_compression_verified=False,production=False,game=False,phone=False),sort_keys=True))

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:
        q.selftest()
        search.selftest()
        assert len(EXPECTED_HASHES)==12 and EXPECTED_SAMPLE_METRICS["count"]==640
        print("AEQ_WEIGHTED_CONTROLS_PASS")
    elif len(sys.argv)==4 and sys.argv[1]=="prepare":prepare(Path(sys.argv[2]),sys.argv[3])
    elif len(sys.argv)==4 and sys.argv[1]=="audit":audit(Path(sys.argv[2]),Path(sys.argv[3]))
    else:raise SystemExit("expected --self-test, prepare OUT ENCODER, or audit OUT LOG")

"""Host-only real ASTC compression search. Same authored fixture, same independent decoder.
No actual original normal texture, no GPU or production quality admission."""
import json, sys, subprocess
from pathlib import Path
import astc_encoder_quality as q

BASELINE_PINS=json.loads('{"0-0-0":["ee6b2fc182a64b7e01ccea27869376b0dcc7eaa4b722c47681a906fa72150b1c","b0e8675bfbf1789585ce2c4b12c2006b3da26ccba5df911e754ab5ea30b54108","b44157ced270fe5469ea01267a5b197375be677da34c7f0b22ac3ae4ac09fc8b"],"0-0-1":["d119c3cc6f58f7f2a2bd5f398c995c366fecc2d539d477407f6bc7bda6986313","75ae19a63f365fc9d80876c2937bc8cb8cc5877453eb6f639282118719cfdc59","a218fe635d4e7c594b2073a2ebc6ebea9a26fab1d2b964fba06dd7198c8981a9"],"0-0-2":["8cbc63b72a67d27997960567f0c05bf2bb983d2443873a73a55f3396452586db","cabfd58f6189d8b9cc4633006a09bfa9068fe7ea54b22245dbb03eb6f720e74e","e91f7778b03aa1daf737bca40a406877dae96dd3ea7569c739f82d55b6e5fbed"],"0-1-0":["67b562b3fceeb60b6e30b6c431d3207023be5fd85daefdacb1f8a6c7616bb90c","fa9ba9268027c8073e3e89193f8518070c1f5dc31baa7949d297e7ea754aae03","0ee103e96714bb9652a412519bf8f3801dc3b8b81ef214212142c27d92c8d4d2"],"0-1-1":["aaf9792b2b68db57518b6420d47749eb1e93a48280ef511fd1b7d7fd5d7a7bca","7798f21499600ecb803081dfc59206c0e68f3e2daa0d87293d141ca8cf79ed1b","00d7aeed9f1c78464b48a2fd577768055e888be90244e77ac0a426b51c6fd915"],"0-1-2":["06cd6c83fba8861c9d7219cf0e6438a15e9787ec4b57e044d653f63b951a3c10","238ae65649dc2bee16a79b3eeedd3c2dfd627d44f6d2a5c921546c17f2938aaf","edd7d56114bee58ff674d2b22045817ea104bd62245bbe59c1d93a532e8a10b3"],"1-0-0":["3a170f530073cacd30f3e631a23667d06726814b5bf9cc9937fe47769f542a26","d35e4fb935e1b48cae7087fed9b38fb178dc9a21d10aae2158f93ffce50636c3","313b171f0e8f115d7b8cb2a90ca01e64b686156beedd6bd2ff58e79596e1fadf"],"1-0-1":["3556d359b34c73cc6c81f0dccbfbff26ab65b58f341595dd4ef5bec985ec07db","45c1a0d45fea2420ade15e3506c6d0135e6588809811a7b6c2f88cbdca307364","47ada2e478a140ef5621025dbdae2e86d43134877eebc6154620ac40768b81a9"],"1-0-2":["3acf1660c70d8560d6290a9dfd1c67917684951879680776f262e3d3950c95a7","e5b7c3086a656d42af05d229bbd950a416d14d6fb7ea5be81918cb0b14673298","f36d491641e81f83c70dbecb9d8b53f60283fed795722092f2521b9fea100e27"],"1-1-0":["9c7e94404762675ae8e5c6164f643885efe144813aa9a9cf0bef7bb107ca47b4","12eea4765bbdfd01f5260daea3948f8391c694b7773b8ebf30f5ba60adacd1fa","bffffed050028089d8756d42c962562383b8880dc4d67f7cbcc0e99841aeaee6"],"1-1-1":["43a04f5d4b12870c4c795aaf8c9ec0419a2951aa23241d1b30aa1eee1cd3a9b7","48910877c32857630d55e0fd721462c0da24bad4c5985569f4346c97154b8aab","18bd58d4f04c5c300c18090bae284fa238bad8c4df35d3521b03426ab939b50f"],"1-1-2":["f77cb69b05f99e9fd3e90afe6b2157300d72b97b6844930754e2e6899b9f21d3","cc48cfe7e349de24f07bcc9f93b24a9ccd5faf06ff3ce7a39c91cf696a609789","aef1b73d16a8bbcfe61e6a770a4e23593e9946b660b2f68910718be430eadec1"]}')
BASELINE_SAMPLES=json.loads('{"alpha_byte":{"max":67,"nonzero":555,"p95":11,"sum":2090},"count":640,"green_byte":{"max":57,"nonzero":560,"p95":11,"sum":2470},"product_numerator":{"max":13856,"nonzero":629,"p95":2885,"sum":558876},"rgba_byte":{"max":67,"nonzero":640,"p95":16,"sum":3792}}')
OPTIONS={
    "thorough":("-thorough",),
    "exhaustive":("-exhaustive",),
    "weighted_thorough":("-thorough","-cw","4","4","1","4"),
    "weighted_exhaustive":("-exhaustive","-cw","4","4","1","4"),
}
def candidate(out,encoder,name,args):
    out.mkdir(parents=True,exist_ok=True)
    source,decoded={},{}
    rows=[]
    for s in range(2):
        for l in range(2):
            for m in range(3):
                key=s,l,m
                w,h=q.size(m)
                stem=f"{s}-{l}-{m}"
                base=out/stem
                a=q.source(l,m,s)
                inp=base.with_suffix(".tga");enc=base.with_suffix(".astc")
                inp.write_bytes(q.tga(w,h,a))
                subprocess.run([encoder,"-cl",str(inp),str(enc),"4x4",*args,"-j","1"],check=True,timeout=180,stdout=subprocess.DEVNULL)
                b=q.payload(enc.read_bytes(),w,h)
                c=q.decode(b,w,h)
                p=[q.sha(a),q.sha(b),q.sha(c)]
                assert p[0]==BASELINE_PINS[stem][0]
                if name=="thorough":
                    assert p==BASELINE_PINS[stem],("prior baseline replay mismatch",stem,p)
                source[key],decoded[key]=a,c
                nonvoid=sum(not (b[i]==0xfc and b[i+1]&1) for i in range(0,len(b),16))
                rows.append(dict(key=stem,dimensions=[w,h],hashes=p,bytes=len(b),nonvoid=nonvoid,quality=q.metrics(zip(q.pixels(a),q.pixels(c)))))
    assert len(rows)==12 and sum(r["bytes"] for r in rows)==1088
    assert sum(r["nonvoid"] for r in rows)>0
    raw_pairs=[p for k in source for p in zip(q.pixels(source[k]),q.pixels(decoded[k]))]
    samples=[];normal=[];swaps=[]
    for l,lod,n,sl,mode in q.fixtures():
        for i in range(16):
            pair=[]
            for s in range(2):
                a=q.sampled(source,sl,lod,i,mode,s);b=q.sampled(decoded,sl,lod,i,mode,s)
                samples.append((b,a));pair.append(b)
                if n=="normal":normal.append((b,a))
            a,b=pair
            swaps.append((a,(b[3],b[1],255-b[2],b[0])))
    assert len(raw_pairs)==824 and len(samples)==640 and len(normal)==128 and len(swaps)==320
    result=dict(name=name,options=list(args),rows=rows,total_bytes=1088,raw=q.metrics(raw_pairs),
                all_samples=q.metrics(samples),normal_samples=q.metrics(normal),swap=q.metrics(swaps))
    if name=="thorough":
        assert result["all_samples"]==BASELINE_SAMPLES
    print("AEQ_SEARCH_CANDIDATE "+json.dumps(result,sort_keys=True),flush=True)
    return result
def vector(r):
    # Do not optimize only mean error and hide worse tails.
    return tuple(r[domain][metric][stat] for domain in ("raw","normal_samples","swap")
                 for metric in ("product_numerator","green_byte","alpha_byte") for stat in ("max","p95","sum"))
def dominates(a,b):
    return all(x<=y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))
def selftest():
    q.calibrate()
    assert len(BASELINE_PINS)==12 and len(OPTIONS)==4
    assert dominates((1,2),(2,2)) and not dominates((1,3),(2,2)) and not dominates((1,2),(1,2))
    assert BASELINE_SAMPLES["count"]==640
    print("AEQ_SEARCH_CONTROLS_PASS")
if __name__=="__main__":
    selftest()
    if sys.argv[1:]==["--self-test"]:sys.exit(0)
    assert len(sys.argv)==3
    out=Path(sys.argv[1]);encoder=sys.argv[2]
    results=[candidate(out/name,encoder,name,args) for name,args in OPTIONS.items()]
    vectors={r["name"]:vector(r) for r in results}
    base=vectors["thorough"]
    summary=dict(status="OBSERVED_AUTHORED_ASTC_SETTING_COMPARISON",same_prior_baseline=True,
      candidate_count=len(results),objective_count=len(base),
      dominates_baseline=[n for n,v in vectors.items() if n!="thorough" and dominates(v,base)],
      pareto_front=[n for n,v in vectors.items() if not any(dominates(w,v) for k,w in vectors.items() if n!=k)],
      candidate_payloads_changed={r["name"]:sum(row["hashes"][1]!=BASELINE_PINS[row["key"]][1] for row in r["rows"]) for r in results},
      gpu_verified=False,original_compression_verified=False,production=False,phone=False,game=False)
    (out/"comparison.json").write_text(json.dumps(dict(summary=summary,candidates=results),sort_keys=True,indent=2)+"\n")
    print("AEQ_SEARCH "+json.dumps(summary,sort_keys=True))

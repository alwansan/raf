"""Validate BC3 lookup on independent authored contexts, then original samples.

A derives a fixed per-channel lookup; B permutes block positions, selectors
and endpoint context independently. Never adapt lookup or thresholds using B
or original data. No source identifiers, coordinates, values, or lookup rows
are exported. Existing Pillow gate remains independently reported.
"""
import argparse,array,contextlib,hashlib,json,math,os,struct,sys,unittest
from pathlib import Path
from scripts import gt_compare_original_bc3_to_flipbook_pixels as layout
from tools.gt_full_b46_native_arrays import bc3_decode_calibration as base
from tools.gt_full_b46_native_arrays import original_array_gpu_readback_audit as prior
N=65536
S=N*8
LIMIT=1e-5
STRICT=.0005
PILLOW=.006
COUNTS=(4096,16384,4096,524288)
def need(ok):
    if not ok:raise ValueError("bc3_context_contract")
def block(a,b,c):
    if c==0:return base.block(a,b)
    x,y=base.endpoints((197*a+31)%256,(181*b+113)%256)
    word=lambda q:(q[0]<<11)|(q[1]<<5)|q[2]
    ai=sum(((j+3)%8)<<(3*j) for j in range(16))
    ci=sum(((j+1)%4)<<(2*j) for j in range(16))
    return bytes((a,b))+ai.to_bytes(6,"little")+struct.pack("<HHI",word(x),word(y),ci)
def fixture(c):
    need(c in (0,1))
    return b"".join(block(*divmod(n if c==0 else (40503*n+31719)%N,256),c) for n in range(N))
def keyparts(block):
    need(len(block)==16)
    a,b=block[:2];ai=int.from_bytes(block[2:8],"little");x,y,ci=struct.unpack("<HHI",block[8:])
    ex=((x>>11)&31,(x>>5)&63,x&31);ey=((y>>11)&31,(y>>5)&63,y&31)
    return a,b,ai,ex,ey,ci
def keys(parts,j):
    a,b,ai,x,y,ci=parts;rgb=(ci>>(2*j))&3;alpha=(ai>>(3*j))&7
    return ((x[0]*32+y[0])*4+rgb,(x[1]*64+y[1])*4+rgb,(x[2]*32+y[2])*4+rgb,(a*256+b)*8+alpha)
def floats(path,count):
    need(path.stat().st_size==count*4)
    v=array.array("f");need(v.itemsize==4)
    with path.open("rb") as f:v.fromfile(f,count)
    if sys.byteorder!="little":v.byteswap()
    need(all(math.isfinite(x) and -.00001<=x<=1.00001 for x in v))
    return v
def prepare(p):
    for c in (0,1):
        raw=fixture(c);need(len(raw)==1048576)
        (p/("context-%d.raw"%c)).write_bytes(raw)
        (p/("context-%d.sha"%c)).write_text(hashlib.sha256(raw).hexdigest()+"\n")
def raw_context(p,c):
    q=(p/("context-%d.raw"%c)).read_bytes()
    need(q==fixture(c) and hashlib.sha256(q).hexdigest()==(p/("context-%d.sha"%c)).read_text().strip())
    return q
def blank():return [array.array("f",[float("nan")])*n for n in COUNTS]
def lane_stats():
    return [dict(observations=0,matches=0,max_error=0.,missing=0,first_keys=0) for _ in COUNTS]
def observe_context(raw,values,tables,train):
    stats=lane_stats()
    for n in range(N):
        parts=keyparts(raw[n*16:(n+1)*16])
        for j in range(8):
            for c,k in enumerate(keys(parts,j)):
                v=values[(n*8+j)*4+c];old=tables[c][k];q=stats[c];q["observations"]+=1
                if math.isnan(old):
                    if train:tables[c][k]=v;q["first_keys"]+=1;q["matches"]+=1
                    else:q["missing"]+=1
                else:
                    err=abs(old-v);q["max_error"]=max(q["max_error"],err);q["matches"]+=err<=LIMIT
    return stats
def calibrated(q):return all(x["observations"]==x["matches"] and not x["missing"] for x in q)
def classify(p,s,r,run):
    old=prior.classify(s,r,run)
    need(old["environment_verified"] and old["all_source_bytes_exact"] and r["contextCalibrationComplete"] is True)
    need(old["samples"]==20124 and old["planned_samples"]==20124)
    a,b=raw_context(p,0),raw_context(p,1)
    tables={};contexts=[]
    for fmt in (101,100):
        lookup=blank();train=observe_context(a,floats(p/("context-0-%d.bin"%fmt),S*4),lookup,True)
        need(tuple(x["first_keys"] for x in train)==COUNTS)
        val=observe_context(b,floats(p/("context-1-%d.bin"%fmt),S*4),lookup,False)
        passed=calibrated(train) and calibrated(val)
        tables[fmt]=(lookup,passed)
        contexts.append(dict(format=fmt,training=train,independent_validation=val,all_keys_covered=True,context_independent_at_1e_5=passed))
    plan=json.loads((p/"array-gpu-plan.json").read_text())
    need(plan["schema"]==1 and len(plan["arrays"])==9)
    results=[]
    for i,item in enumerate(plan["arrays"]):
        need(item["index"]==i and item["format"]==old["rows"][i]["format"])
        raw=(p/("array-%02d.raw"%i)).read_bytes();need(len(raw)==item["rawBytes"] and hashlib.sha256(raw).hexdigest()==item["rawSha"])
        samples=item["samples"];need(len(samples)==old["rows"][i]["samples"])
        v=floats(p/("original-%02d.bin"%i),len(samples)*4)
        lookup,valid=tables[item["format"]]
        q=dict(index=i,format=item["format"],samples=len(samples),channels=len(samples)*4,pillow_residuals=0,pillow_rgb_residuals=0,pillow_alpha_residuals=0,lookup_matches=0,lookup_missing=0,residuals_explained=0,lookup_max_error=0.,residual_lookup_max_error=0.,context_valid=valid)
        for j,point in enumerate(samples):
            w,h=max(1,item["width"]>>point["mip"]),max(1,item["height"]>>point["mip"])
            x,y=point["x"],point["y"];need(0<=x<w and 0<=y<h)
            off,n=layout.mip_range(item["width"],item["height"],item["depth"],item["mips"],point["layer"],point["mip"],"slice_major")
            index=off+((y//4)*((w+3)//4)+x//4)*16
            need(off<=index and index+16<=off+n<=len(raw))
            ks=keys(keyparts(raw[index:index+16]),(y%4)*4+x%4)
            for c,k in enumerate(ks):
                value=v[j*4+c];err=abs(value-point["expected"][c])
                residual=err>PILLOW
                if residual:q["pillow_residuals"]+=1;q["pillow_alpha_residuals" if c==3 else "pillow_rgb_residuals"]+=1
                expected=lookup[c][k]
                if math.isnan(expected):q["lookup_missing"]+=1;continue
                diff=abs(value-expected);q["lookup_max_error"]=max(q["lookup_max_error"],diff)
                q["lookup_matches"]+=diff<=STRICT
                if residual:
                    q["residual_lookup_max_error"]=max(q["residual_lookup_max_error"],diff)
                    q["residuals_explained"]+=valid and diff<=STRICT
        # JSON oracle was read into float32 in the editor. A difference near
        # the fixed threshold must remain explicit, not silently normalized.
        q["pillow_counter_reproduced"]=q["pillow_rgb_residuals"]==old["rows"][i]["rgbMismatches"] and q["pillow_alpha_residuals"]==old["rows"][i]["alphaMismatches"]
        results.append(q)
    count=lambda k:sum(q[k] for q in results)
    repeated=all(q["pillow_counter_reproduced"] for q in results) and count("pillow_rgb_residuals")==8 and count("pillow_alpha_residuals")==3
    context_pass=all(q["context_independent_at_1e_5"] for q in contexts)
    matched=context_pass and count("lookup_missing")==0 and count("lookup_matches")==80496
    return dict(status="OBSERVED_ORIGINAL_BC3_CONTEXT_CALIBRATED_READBACK",environment_verified=True,contexts=contexts,original=old,rows=results,original_pillow_residuals_reproduced=repeated,original_pillow_gate_unchanged=not old["all_sampled_gpu_pixels_match"],all_contexts_validated=context_pass,all_original_channels_match_calibrated_lookup=matched,lookup_matched_channels=count("lookup_matches"),lookup_missing_channels=count("lookup_missing"),original_residuals_explained=count("residuals_explained"),all_eleven_residuals_explained=matched and repeated and count("residuals_explained")==11,original_payload_exported=False,original_shader_math_drawn=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_context_selectors(self):
        for c in (0,1):
            parts=keyparts(block(19,201,c));self.assertEqual(len({keys(parts,j)[3] for j in range(8)}),8);self.assertEqual(len({keys(parts,j)[0] for j in range(8)}),4)
    def test_key(self):
        self.assertEqual(keys(keyparts(base.block(0,255)),0),(31*4,63*4,31*4,255*8))
    def test_context_permutation(self):
        self.assertEqual(len({(40503*n+31719)%N for n in range(N)}),N)
    def test_lookup_immutable(self):
        self.assertFalse(calibrated([dict(observations=2,matches=1,missing=0)]));self.assertFalse(calibrated([dict(observations=1,matches=1,missing=1)]))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","audit"));p.add_argument("--private",type=Path,required=True);p.add_argument("--staging",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.mode=="prepare":prepare(a.private);return 0
    with (a.private/"context-audit-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        try:o=classify(a.private,json.loads(a.staging.read_text()),json.loads((a.private/"gpu-result.json").read_text()),os.environ["GT_MIP_RUN_ID"])
        except Exception:o=dict(status="INCONCLUSIVE_ORIGINAL_BC3_CONTEXT_CALIBRATED_READBACK",environment_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n");print("GT_ORIGINAL_BC3_CONTEXT_CALIBRATED_READBACK "+json.dumps(o,sort_keys=True))
    return 0 if o["environment_verified"] else 2
if __name__=="__main__":raise SystemExit(main())

"""Verify BC6H source reflection payload without inventing face order.

Use pinned public bcdec, independently of UnityPy's image conversion.
The two decoder entrypoints share an implementation: internal consistency
only, not two independent decoder or GPU results. Decode both signed and
unsigned interpretations, explicitly leave source sampling semantics open.
No source values, pixel buffers, block bytes or hashes are published.
"""
import argparse,contextlib,ctypes,json,math,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_original_cubemap_payload as prior

need=prior.need
EXPECTED=Path("clients/WHITE_MESH/actual-47602643978.json")
BLOCK_BYTES=16
MODES={0,1,2,6,10,14,18,22,26,30,3,7,11,15}
RESERVED={19,23,27,31}
def history():
    prior.history()
    r=prior.base.tx.load(EXPECTED);q=r["observation"]
    need(r["run_id"]==47602643978 and r["job_id"]==145934127805 and r["head_sha"]=="7eebd315f5dddc363e22aff6ad6a01c047c10b2f" and r["conclusion"]=="success" and r["authored_controls"]==5)
    need(q["status"]=="OBSERVED_ORIGINAL_CUBEMAP_PAYLOAD_CONTRACT" and q["payload_status"]=="authenticated_stream_extent" and q["provider_authenticated_and_rehashed"] is q["source_owners_rehashed"] is True)
    d=q["descriptor"];need((d["width"],d["height"],d["mips"],d["image_count"],d["format"],d["payload_bytes"],d["raw_color_space"])==(128,128,8,6,24,131232,0))
    need(d["complete_image_size_relation"]=="one_face_payload" and d["six_face_chain_extent_state"]=="unsupported_format")
    need(q["payload"]["authenticated_payload_bytes"]==131232 and q["payload"]["raw_payload_authenticated"] is True and q["payload"]["payload_all_zero"] is False)
    return q

def mode(block):
    need(type(block) is bytes and len(block)==16)
    x=block[0]&3
    return x if x<2 else block[0]&31

def extent(w,n):
    need(type(w) is int and 0<w<=4096 and type(n) is int and 1<=n<=w.bit_length())
    return [((max(1,w>>i)+3)//4)**2*16 for i in range(n)]

class Decoder:
    def __init__(self,path):
        need(path.is_file() and 0<path.stat().st_size<=8*1024**2)
        dll=ctypes.CDLL(str(path.resolve()));self.half=dll.bcdec_bc6h_half;self.floats=dll.bcdec_bc6h_float
        for f in (self.half,self.floats):
            f.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int];f.restype=None
    def decode(self,block,signed):
        need(len(block)==16 and type(signed) is bool)
        src=(ctypes.c_uint64*2).from_buffer_copy(block)
        half=(ctypes.c_uint16*48)();fl=(ctypes.c_float*48)()
        self.half(src,half,12,int(signed));self.floats(src,fl,12,int(signed))
        vals=tuple(float(x) for x in fl)
        converted=tuple(struct.unpack("<e",struct.pack("<H",x))[0] for x in half)
        exact=all(struct.pack("<f",a)==struct.pack("<f",b) for a,b in zip(vals,converted))
        return vals,exact

def census(raw,decode):
    need(type(raw) is bytes and 0<len(raw)<=prior.MAX_PAYLOAD and len(raw)%16==0)
    modes=Counter();totals={}
    for signed in (False,True):
        totals["signed" if signed else "unsigned"]=dict(components=0,finite_components=0,
            nonfinite_components=0,negative_components=0,above_one_components=0,nonzero_components=0,
            half_float_exact_blocks=0)
    for i in range(0,len(raw),16):
        b=raw[i:i+16];m=mode(b);need(m in MODES|RESERVED);modes[str(m)]+=1
        for signed in (False,True):
            v,exact=decode(b,signed);need(len(v)==48 and type(exact) is bool)
            row=totals["signed" if signed else "unsigned"]
            row["components"]+=48;row["half_float_exact_blocks"]+=exact
            for x in v:
                finite=math.isfinite(x);row["finite_components"]+=finite;row["nonfinite_components"]+=not finite
                if finite:
                    row["negative_components"]+=x<0;row["above_one_components"]+=x>1;row["nonzero_components"]+=x!=0
    return dict(blocks=len(raw)//16,mode_counts=dict(modes),reserved_mode_blocks=sum(modes[str(x)] for x in RESERVED),
        padded_block_components_counted=True,interpretations=totals,
        independent_of_unity_image_conversion=True,two_independent_decoders=False,
        source_signedness_verified=False,face_order_verified=False,mip_order_verified=False,
        orientation_verified=False,runtime_sampling_verified=False)

def run(a,o):
    prev=history();decoder=Decoder(a.decoder)
    # Authored all-zero valid mode and reserved-mode checks on actual pinned library.
    for b in (bytes(16),bytes([19])+bytes(15)):
        for signed in (False,True):
            v,exact=decoder.decode(b,signed);need(exact and all(x==0 for x in v))
    o["decoder_calibration_pass"]=True
    original=prior.observe_payload;original_layout=prior.BLOCK_BYTES.copy()
    def observe(public,raw,levels):
        old=dict(public,six_face_chain_extent_state="unsupported_format")
        need(old==prev["descriptor"])
        need(public["six_face_chain_extent_state"]=="six_full_face_chains_extent_exact" and levels==extent(128,8))
        need(len(raw)==131232 and 6*sum(levels)==len(raw))
        q=original(public,raw,levels);need(all(q[k]==v for k,v in prev["payload"].items()))
        o["phase"]="decode_all_blocks"
        o["bc6h"]=census(raw,decoder.decode)
        need(o["bc6h"]["blocks"]==8202)
        return q
    prior.BLOCK_BYTES[24]=16;prior.observe_payload=observe
    source={}
    try:prior.run(a,source)
    finally:
        prior.observe_payload=original;prior.BLOCK_BYTES.clear();prior.BLOCK_BYTES.update(original_layout)
    need(source["status"]=="OBSERVED_ORIGINAL_CUBEMAP_PAYLOAD_CONTRACT" and source["payload_status"]==prev["payload_status"] and source["source_owners_rehashed"] is True and source["provider_authenticated_and_rehashed"] is True)
    for k in ("unique_render_settings_cubemap_edge","historical_context_exact","source_extent_inside_manifest"):need(source[k] is True)
    need("bc6h" in o)
    o.update(status="OBSERVED_ORIGINAL_BC6H_BLOCK_CENSUS",phase="complete",source_descriptor=source["descriptor"],
        historical_payload_contract_exact=True,source_owners_rehashed=True,provider_authenticated_and_rehashed=True,
        six_face_mip_extent_count=48,bytes_per_face=21872,face_order_verified=False,original_shader_hdr_decode_verified=False,
        decoder_commit="80859ed3b7afb1c527a2a99d70c61457bea72d0c")

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","decoder"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_payload_exported=False,original_lighting_reproduced=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.pop("bc6h",None);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ORIGINAL_BC6H_CENSUS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_extent(self):
        self.assertEqual(extent(128,8),[16384,4096,1024,256,64,16,16,16])
        self.assertEqual(6*sum(extent(128,8)),131232)
        with self.assertRaises(ValueError):extent(128,9)
    def test_modes(self):
        self.assertEqual({mode(bytes([i])+bytes(15)) for i in range(32)},MODES|RESERVED)
        self.assertEqual(mode(bytes([16])+bytes(15)),0)
        self.assertEqual(mode(bytes([31])+bytes(15)),31)
    def test_census(self):
        def fake(b,signed):return ((-2. if signed else 2.,)*48,True)
        q=census(bytes(16)+bytes([19])+bytes(15),fake)
        self.assertEqual(q["blocks"],2);self.assertEqual(q["reserved_mode_blocks"],1)
        self.assertEqual(q["interpretations"]["unsigned"]["above_one_components"],96)
        self.assertEqual(q["interpretations"]["signed"]["negative_components"],96)
        self.assertFalse(q["face_order_verified"])
        with self.assertRaises(ValueError):census(bytes(15),fake)
if __name__=="__main__":raise SystemExit(main())

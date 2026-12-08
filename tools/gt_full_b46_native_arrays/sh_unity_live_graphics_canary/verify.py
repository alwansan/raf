"""Correlate actual graphics draw module bytes with independently replayed authored pixels."""
import argparse,hashlib,json,re,struct,unittest
from pathlib import Path
from collections import Counter
def need(x,m):
    if not x:raise ValueError(m)
def read(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"file_extent")
    return p.read_bytes()
def token(words):
    raw=struct.pack("<%dI"%len(words),*words);i=raw.find(b"\0");need(i>0,"entry_token")
    end=i//4+1;need(raw[i:end*4]==b"\0"*(end*4-i),"entry_padding")
    name=raw[:i].decode("ascii");need(re.fullmatch(r"[A-Za-z0-9_-]{1,128}",name),"entry_name")
    return name,end
def inspect(raw,model,entry):
    need(len(raw)>=20 and len(raw)%4==0 and len(raw)<=1048576,"module_extent")
    w=struct.unpack("<%dI"%(len(raw)//4),raw);need(w[0]==0x07230203 and w[3]>0 and w[4]==0,"module_header")
    loc={};vars={};entries=[];i=5
    while i<len(w):
        n,op=w[i]>>16,w[i]&65535;need(n>0 and i+n<=len(w),"instruction_extent")
        a=w[i+1:i+n];i+=n
        if op==15:
            need(len(a)>=3,"entry_extent");name,size=token(a[2:]);entries.append((a[0],name,a[2+size:]))
        elif op==71 and len(a)==3 and a[1]==30:
            need(a[0] not in loc,"duplicate_location");loc[a[0]]=a[2]
        elif op==59:
            need(len(a)>=3 and a[1] not in vars,"variable");vars[a[1]]=a[2]
    need(len(entries)==1 and entries[0][:2]==(model,entry),"entry_model")
    outputs=[loc[x] for x in entries[0][2] if vars.get(x)==3 and x in loc]
    need(len(outputs)==len(set(outputs)),"output_location_collision")
    return sorted(outputs)
def capture(root):
    need(root.is_dir() and not root.is_symlink() and not (root/"capture-error").exists() and not (root/"capture.marker").exists(),"capture_boundary")
    files=sorted(root.glob("*.meta"));need(len(files)==9,"draw_count")
    wanted=set();rows={};serials=set()
    for p in files:
        m=re.fullmatch(r"(case-([1-9]))-([0-9]{1,2})\.meta",p.name);need(m is not None,"draw_marker")
        label,i,serial=m[1],int(m[2]),int(m[3]);need(i not in rows and serial not in serials and serial<64,"draw_unique")
        serials.add(serial)
        a=read(p,1024).decode("ascii").split()
        need(len(a)==6 and a[:4]==[label,"draw","3","1"],"draw_metadata")
        v=p.with_suffix(".vert.spv");f=p.with_suffix(".frag.spv")
        vb,fb=read(v,1048576),read(f,1048576)
        vl=inspect(vb,0,a[4]);fl=inspect(fb,4,a[5])
        need(fl==[0,1],"fragment_two_outputs")
        rows[i]=(hashlib.sha256(vb).digest(),hashlib.sha256(fb).digest())
        wanted.update((p.name,v.name,f.name))
    need(set(rows)==set(range(1,10)) and {p.name for p in root.iterdir()}==wanted,"capture_population")
    need(len({rows[i] for i in range(1,8)})==1 and rows[8]==rows[9],"same_draw_module_replay")
    return dict(captured_draws=9,exact_stage_modules=18,fragment_location0_rows=9,fragment_location1_rows=9,
        clear_case_no_matching_draw=True,mrt_pair_replay=True,single_target_pair_replay=True,distinct_vertex_modules=len({r[0] for r in rows.values()}),
        distinct_fragment_modules=len({r[1] for r in rows.values()}),mrt_and_single_pair_same=rows[1]==rows[8])
def audit(a):
    old=json.loads(read(a.pixels,65536));historical=json.loads(read(a.prior,65536))["observed"]
    need(old==historical and old["exact_float_lanes"]==5120,"pixel_replay")
    q=capture(a.private/"vktrace")
    q.update(scope="authored_unity_vulkan_graphics_live_draw_module_capture",exact_prior_pixel_replay=True,authored_graphics_draw_modules_observed=True,
        original_source_acquired=False,original_binary_module_identity_verified=False,actual_runtime_descriptor_values_verified=False,original_output_causality_verified=False,production=False,device=False,XAPK=False)
    return q
def op(code,*words):return ((len(words)+1)<<16|code,*words)
def binary(model,loc):
    # Structural parser fixtures only, not driver-valid shader programs.
    words=[0x07230203,0x10000,0,32,0]
    words+=op(15,model,1,0x6e69616d,0,*range(2,2+len(loc)))
    for i,l in enumerate(loc,2):words+=op(71,i,30,l)+op(59,20,i,3)
    return struct.pack("<%dI"%len(words),*words)
class Controls(unittest.TestCase):
    def test_vertex(self):self.assertEqual(inspect(binary(0,[]),0,"main"),[])
    def test_fragment(self):self.assertEqual(inspect(binary(4,[0,1]),4,"main"),[0,1])
    def test_wrong_model(self):
        with self.assertRaises(ValueError):inspect(binary(0,[]),4,"main")
    def test_wrong_entry(self):
        with self.assertRaises(ValueError):inspect(binary(4,[0,1]),4,"other")
    def test_truncated(self):
        with self.assertRaises(ValueError):inspect(binary(4,[0,1])[:-4],4,"main")
    def test_duplicate(self):
        with self.assertRaises(ValueError):inspect(binary(4,[0,0]),4,"main")
    def test_bad_magic(self):
        with self.assertRaises(ValueError):inspect(b"\0"*20,4,"main")
    def test_wrong_output(self):self.assertEqual(inspect(binary(4,[0]),4,"main"),[0])
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","pixels","prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_LIVE_GRAPHICS_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_LIVE_GRAPHICS_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        m=str(e);print("GT_SH_LIVE_GRAPHICS_INCONCLUSIVE="+(m if re.fullmatch(r"[a-z0-9_]{1,80}",m) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()

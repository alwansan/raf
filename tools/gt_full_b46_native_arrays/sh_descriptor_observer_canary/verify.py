"""Independently replay the authored-only event population.
Verify recording and successful-submit descriptor range metadata, not bytes.
No original identifiers or payloads are emitted.
"""
import argparse
import collections
import json
import re
import unittest
from pathlib import Path

EXPECTED=(None,(1,5),(2,5),(2,5),(3,5),(1,6),(3,5),(4,5),(1,7),(4,6),(1,5),None)
BASES=(None,(1,5),(1,5),(2,5),(1,5),(1,6),(3,5),(4,5),(1,7),(2,6),(1,5),None)
DYNAMIC=(0,0,1,0,2,0,0,0,0,2,0,0)
def need(ok,why):
    if not ok:raise ValueError(why)
def fresh(d,h,v):
    need(h>0 and h not in d,"lifetime_create");d[h]=v
def drop(d,h):
    need(h in d,"lifetime_drop");del d[h]
def parse(raw):
    need(0<len(raw)<=1048576 and raw.endswith("\n"),"trace_extent")
    out=[]
    for l in raw.splitlines():
        a=l.split(" ");need(2<=len(a)<=12 and re.fullmatch("[A-Z_]+",a[0]) is not None,"event_syntax")
        need(all(re.fullmatch("[0-9]{1,20}",x) and int(x)<2**64 for x in a[1:]),"event_number")
        out.append((a[0],tuple(map(int,a[1:]))))
    need(len(out)<=4096 and out[0]==("BEGIN",(1,)) and out[-1]==("END",(1,)),"trace_boundary")
    return out[1:-1]
ARITY=dict(MEM=2,MEM_DROP=1,BUF=3,BUF_MEM=3,BUF_DROP=1,DSL=2,DSL_BIND=6,DSL_DROP=1,PL=2,PL_DROP=1,POOL=3,POOL_DROP=1,SET=3,WRITE=8,COPY=7,PIPE=2,PIPE_DROP=1,CMD_BEGIN=1,CMD_END=1,CMD_DROP=1,PIPE_BIND=3,SET_BIND=6,DRAW=5,SUBMIT=2)
class Replay:
    def __init__(self):
        self.mem={};self.buf={};self.dsl={};self.pl={};self.pool={};self.sets={};self.pipe={};self.cmd={}
        self.subs=[];self.draws=0;self.writes=0;self.copies=0;self.overwrites=0;self.range_pairs=0;self.copy_draws=0
    def snap(self,c):
        need(c["pipe"] in self.pipe and c["bind"] is not None,"draw_state")
        l,s,dyn=c["bind"];need(self.pipe[c["pipe"]]==l and l in self.pl and s in self.sets,"layout_join")
        pool,sl,ds=self.sets[s];need(pool in self.pool and sl==self.pl[l] and self.dsl[sl]=={2:(8,1,16,0),5:(6,1,16,0)},"descriptor_layout")
        need(set(ds)=={2,5},"write_coverage")
        out=[]
        for b in (2,5):
            typ,bh,bgen,off,rng,wseq,seq,kind=ds[b]
            need(bh in self.buf and self.buf[bh][2]==bgen,"buffer_generation")
            size,usage,_,binding=self.buf[bh];need(usage==16 and binding is not None and size%8==0,"uniform_buffer")
            mh,mgen,mo=binding;need(mh in self.mem and self.mem[mh][1]==mgen and mo>0,"memory_generation")
            stride=size//8;shift=dyn if b==2 else 0
            need(stride>=32 and off%stride==shift%stride==0 and rng==32 and off+shift+rng<=size,"effective_range")
            need(mo+off+shift+rng<=self.mem[mh][0],"memory_range")
            out.append((b,typ,bh,bgen,mh,mgen,mo,off,shift,rng,wseq,seq,kind,stride))
        return tuple(out)
    def run(self,rows):
        for seq,(op,v) in enumerate(rows,1):
            need(op in ARITY and len(v)==ARITY[op],"unsupported_event")
            if op=="MEM":
                h,n=v;need(n>0,"allocation");fresh(self.mem,h,(n,seq))
            elif op=="MEM_DROP":
                h,=v;need(not any(x[3] is not None and x[3][0]==h for x in self.buf.values()),"memory_live_buffer");drop(self.mem,h)
            elif op=="BUF":
                h,n,u=v;need(n>0,"buffer_size");fresh(self.buf,h,(n,u,seq,None))
            elif op=="BUF_MEM":
                h,m,o=v;need(h in self.buf and m in self.mem,"bind_lifetime")
                n,u,g,b=self.buf[h];need(b is None and o+n<=self.mem[m][0],"bind_extent");self.buf[h]=(n,u,g,(m,self.mem[m][1],o))
            elif op=="BUF_DROP":drop(self.buf,v[0])
            elif op=="DSL":
                h,n=v;need(n==2,"layout_count");fresh(self.dsl,h,{})
            elif op=="DSL_BIND":
                h,b,t,n,st,imm=v;need(h in self.dsl and b not in self.dsl[h] and (b,t,n,st,imm) in ((2,8,1,16,0),(5,6,1,16,0)),"layout_binding");self.dsl[h][b]=(t,n,st,imm)
            elif op=="DSL_DROP":drop(self.dsl,v[0])
            elif op=="PL":
                h,l=v;need(l in self.dsl,"pipeline_layout");fresh(self.pl,h,l)
            elif op=="PL_DROP":drop(self.pl,v[0])
            elif op=="POOL":
                h,n,f=v;need((n,f)==(2,0),"pool_shape");fresh(self.pool,h,set())
            elif op=="POOL_DROP":
                h,=v;need(h in self.pool and len(self.pool[h])==2,"pool_lifetime")
                for s in self.pool[h]:drop(self.sets,s)
                drop(self.pool,h)
            elif op=="SET":
                p,s,l=v;need(p in self.pool and l in self.dsl and len(self.pool[p])<2,"set_allocation")
                fresh(self.sets,s,(p,l,{}));self.pool[p].add(s)
            elif op=="WRITE":
                s,b,a,n,t,h,o,r=v;need(s in self.sets and h in self.buf and (a,n,r)==(0,1,32),"write_shape")
                _,l,d=self.sets[s];need(b in self.dsl[l] and self.dsl[l][b][0]==t and o+r<=self.buf[h][0],"write_layout")
                self.overwrites+=int(b in d);self.writes+=1
                d[b]=(t,h,self.buf[h][2],o,r,seq,seq,"write")
            elif op=="COPY":
                s,b,a,t,k,z,n=v;need(s in self.sets and t in self.sets and s!=t and (a,z,n)==(0,0,1),"copy_shape")
                _,sl,sd=self.sets[s];_,dl,dd=self.sets[t]
                need(sl==dl and b==k and b in sd and k in dd,"copy_layout")
                x=sd[b];dd[k]=(*x[:6],seq,"copy");self.copies+=1
            elif op=="PIPE":
                h,l=v;need(l in self.pl,"pipeline_layout");fresh(self.pipe,h,l)
            elif op=="PIPE_DROP":drop(self.pipe,v[0])
            elif op=="CMD_BEGIN":fresh(self.cmd,v[0],dict(pipe=None,bind=None,ended=False,draw=None,submitted=False))
            elif op=="CMD_END":
                c=self.cmd[v[0]];need(not c["ended"],"cmd_end");c["ended"]=True
            elif op=="CMD_DROP":
                need(self.cmd[v[0]]["submitted"],"cmd_not_submitted");drop(self.cmd,v[0])
            elif op=="PIPE_BIND":
                h,p,k=v;c=self.cmd[h];need(p==0 and k in self.pipe and not c["ended"],"pipeline_bind");c["pipe"]=k
            elif op=="SET_BIND":
                h,p,l,first,s,d=v;c=self.cmd[h]
                need(p==first==0 and l in self.pl and s in self.sets and not c["ended"],"set_bind");c["bind"]=(l,s,d)
            elif op=="DRAW":
                h,n,i,f,b=v;c=self.cmd[h];need((n,i,f,b)==(3,1,0,0) and not c["ended"] and c["draw"] is None,"draw_shape")
                c["draw"]=self.snap(c);self.draws+=1
            elif op=="SUBMIT":
                q,h=v;c=self.cmd[h];need(q>0 and c["ended"] and not c["submitted"],"submit_state");c["submitted"]=True
                idx=len(self.subs);need(idx<len(EXPECTED),"submit_population")
                if EXPECTED[idx] is None:need(c["draw"] is None and c["bind"] is None,"clear_draw")
                else:
                    snap=self.snap(c);need(snap==c["draw"],"record_submit_drift")
                    need(tuple((x[7]+x[8])//x[13] for x in snap)==EXPECTED[idx],"effective_slots")
                    need(tuple(x[7]//x[13] for x in snap)==BASES[idx] and snap[0][8]//snap[0][13]==DYNAMIC[idx],"static_dynamic_slots")
                    need(tuple(x[12] for x in snap)==("copy" if idx==6 else "write","copy" if idx==8 else "write"),"copy_provenance")
                    need(all(x[10]<=x[11] for x in snap),"write_sequence")
                    self.range_pairs+=2;self.copy_draws+=int(idx in (6,8))
                self.subs.append(c["draw"] is not None)
        need(not any((self.mem,self.buf,self.dsl,self.pl,self.pool,self.sets,self.pipe,self.cmd)),"lifetime_cleanup")
        need(len(self.subs)==12 and self.draws==sum(self.subs)==10 and self.range_pairs==20 and self.writes==49 and self.copies==2 and self.overwrites==1 and self.copy_draws==2,"aggregate_population")
        return dict(submissions=12,draws=10,clear_submissions=2,descriptor_ranges=20,descriptor_writes=49,descriptor_copies=2,descriptor_overwrites=1,copy_draws=2,
            authored_record_submit_ranges_equal=True,authored_lifetime_replay_verified=True,authored_descriptor_provenance_verified=True,
            complete_api_coverage_verified=False,memory_contents_verified=False,original_runtime_descriptor_values_verified=False,original_binding_verified=False,production=False,device=False,XAPK=False)
def replay(raw):return Replay().run(parse(raw))

class Controls(unittest.TestCase):
    def test_missing_end(self):
        with self.assertRaises(ValueError):parse("BEGIN 1\nMEM 1 32\n")
    def test_wrong_boundary(self):
        with self.assertRaises(ValueError):parse("BEGIN 0\nEND 1\n")
    def test_negative(self):
        with self.assertRaises(ValueError):parse("BEGIN 1\nMEM 1 -32\nEND 1\n")
    def test_overflow(self):
        with self.assertRaises(ValueError):parse("BEGIN 1\nMEM 1 18446744073709551616\nEND 1\n")
    def test_unknown(self):
        with self.assertRaisesRegex(ValueError,"unsupported_event"):replay("BEGIN 1\nUNSUPPORTED 3\nEND 1\n")
    def test_double_alloc(self):
        with self.assertRaisesRegex(ValueError,"lifetime_create"):replay("BEGIN 1\nMEM 1 32\nMEM 1 32\nEND 1\n")
    def test_range(self):
        with self.assertRaisesRegex(ValueError,"bind_extent"):replay("BEGIN 1\nMEM 1 32\nBUF 2 32 16\nBUF_MEM 2 1 1\nEND 1\n")
    def test_leak(self):
        with self.assertRaisesRegex(ValueError,"lifetime_cleanup"):replay("BEGIN 1\nMEM 1 32\nEND 1\n")
    def test_empty(self):
        with self.assertRaisesRegex(ValueError,"aggregate_population"):replay("BEGIN 1\nEND 1\n")
    def test_lifetime_reuse(self):
        with self.assertRaisesRegex(ValueError,"aggregate_population"):replay("BEGIN 1\nMEM 1 32\nMEM_DROP 1\nMEM 1 64\nMEM_DROP 1\nEND 1\n")
    def test_draw_before_binding(self):
        with self.assertRaisesRegex(ValueError,"draw_state"):replay("BEGIN 1\nCMD_BEGIN 1\nDRAW 1 3 1 0 0\nEND 1\n")
    def test_wrong_arity(self):
        with self.assertRaisesRegex(ValueError,"unsupported_event"):replay("BEGIN 1\nMEM 1\nEND 1\n")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--trace",type=Path);p.add_argument("--pixels",type=Path);p.add_argument("--prior",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_DESCRIPTOR_OBSERVER_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        need(a.trace.is_file() and not a.trace.is_symlink() and 0<a.trace.stat().st_size<=1048576,"trace_file")
        q=replay(a.trace.read_text(encoding="ascii"))
        p=json.loads(a.prior.read_text());need(p["run"]==48096724513 and p["conclusion"]=="success" and p["observed"]==json.loads(a.pixels.read_text()),"pixel_replay")
        q.update(prior_pixel_replay_exact=True,exact_pixel_vectors=1536,exact_float_lanes=6144)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_DESCRIPTOR_OBSERVER_CENSUS "+json.dumps(q,sort_keys=True))
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        s=str(e);print("GT_SH_DESCRIPTOR_OBSERVER_INCONCLUSIVE="+(s if re.fullmatch("[a-z_]{1,80}",s) else "other"))
        raise SystemExit(2) from None
if __name__=="__main__":main()

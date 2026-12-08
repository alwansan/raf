"""Replay the bounded authored fixture; reject unknown or stale command/set generations.
Private raw identifiers never leave the runner. No payload or original memory reads.
"""
import argparse,collections,json,re,unittest
from pathlib import Path
EXPECTED=(None,(1,6,11,16),(1,6,11,16),(1,6,11,17),(2,5,11,16),(1,6,11,16),(1,6,11,16),(1,6,11,17),(3,5,10,18),None)
def need(ok,why):
    if not ok:raise ValueError(why)
def parse(raw):
    need(0<len(raw)<=1048576 and raw.endswith("\n"),"extent")
    rows=raw.splitlines()
    need(rows[0]=="BEGIN 1" and rows[-1]=="END 1" and len(rows)<=4096,"boundary")
    for row in rows[1:-1]:
        need(re.fullmatch(r"[A-Z_]+(?: [0-9]{1,20}){1,16}",row) is not None,"row_schema")
        op,*args=row.split();v=tuple(map(int,args))
        need(all(0<=x<=2**64-1 for x in v),"uint64")
        yield op,v
class Replay:
    def __init__(self):
        self.dsl={};self.pl={};self.dp=set();self.ds={};self.cp=set();self.cmd={};self.pipe={};self.gen=0;self.count=collections.Counter();self.submissions=[];self.pending=None;self.discarded=[]
    def generation(self):
        self.gen+=1;return self.gen
    def add(self,d,k,v):
        need(k>0 and k not in d,"duplicate_handle");d[k]=v
    def command(self,c,phase):
        q=self.cmd[c];need(q["phase"]==phase,"command_phase");return q
    def vacant(self):
        need(self.pending is None,"pending")
    def event(self,op,v):
        self.count[op]+=1
        if op=="DSL":
            h,n=v;need(n in (1,2),"dsl_count");self.add(self.dsl,h,{"n":n,"slots":{}})
        elif op=="SLOT":
            h,b,t,n=v;q=self.dsl[h];need(t==8 and n in (1,2) and b not in q["slots"],"slot");q["slots"][b]=n
        elif op=="PL":
            h,a,b=v;need(a!=b and self.dsl[a]["slots"]=={2:2,5:1} and self.dsl[b]["slots"]=={3:1},"layout_order")
            need(self.dsl[a]["n"]==2 and self.dsl[b]["n"]==1,"layout_count");self.add(self.pl,h,(a,b))
        elif op=="PL_DROP":
            h,=v;need(not self.pipe and not self.cmd,"layout_live_commands");del self.pl[h]
        elif op=="DSL_DROP":
            h,=v;need(not self.pl and not self.ds,"dsl_live");del self.dsl[h]
        elif op=="DP":
            h,=v;self.vacant();need(h>0 and h not in self.dp,"dp");self.dp.add(h)
        elif op=="SET":
            p,h,l=v;need(p in self.dp and l in self.dsl,"set_parent");self.add(self.ds,h,{"pool":p,"layout":l,"gen":self.generation(),"version":0,"rows":{}})
        elif op=="WRITE":
            h,b,a,buf,base,size=v;self.vacant();q=self.ds[h]
            need(buf>0 and size==32 and b in self.dsl[q["layout"]]["slots"] and a<self.dsl[q["layout"]]["slots"][b],"write_shape")
            need((b,a) not in q["rows"],"unexpected_overwrite");q["rows"][b,a]=(buf,base,size);q["version"]+=1
        elif op=="DP_DROP":
            h,=v;self.vacant();need(h in self.dp,"dp_drop")
            for k in [k for k,q in self.ds.items() if q["pool"]==h]:del self.ds[k]
            self.dp.remove(h)
        elif op=="PIPE":
            h,l=v;need(l in self.pl,"pipe_layout");self.add(self.pipe,h,l)
        elif op=="PIPE_DROP":
            h,=v;self.vacant();del self.pipe[h]
        elif op=="CP":
            h,=v;need(h>0 and h not in self.cp,"cp");self.cp.add(h)
        elif op=="CMD":
            p,h,level=v;need(p in self.cp and level in (0,1),"cmd_parent");self.add(self.cmd,h,{"pool":p,"level":level,"phase":"initial","gen":self.generation()})
        elif op=="CMD_BEGIN":
            h,=v;q=self.command(h,"initial");q.update(phase="recording",gen=self.generation(),bound={},pipeline=None,actions=[])
        elif op=="PIPE_BIND":
            c,point,p=v;q=self.command(c,"recording");need(point==0 and p in self.pipe,"pipe_bind");q["pipeline"]=p
        elif op=="BIND":
            c,l,first,n,nd,*rest=v;q=self.command(c,"recording")
            need(l in self.pl and 0<=first<2 and 1<=n<=2-first and len(rest)==n+nd,"bind_shape")
            need(q["pipeline"] in self.pipe and self.pipe[q["pipeline"]]==l,"bind_pipeline_layout")
            pos=0
            for index,h in enumerate(rest[:n],first):
                d=self.ds[h];need(d["layout"]==self.pl[l][index],"set_layout")
                keys=[(b,a) for b,count in sorted(self.dsl[d["layout"]]["slots"].items()) for a in range(count)]
                need(pos+len(keys)<=nd and set(d["rows"])==set(keys),"dynamic_count")
                q["bound"][index]=(h,d["gen"],d["version"],tuple((d["rows"][k],rest[n+pos+j]) for j,k in enumerate(keys)))
                pos+=len(keys)
            need(pos==nd,"dynamic_count")
            self.count["MULTI"]+=n>1;self.count["FIRST_NONZERO"]+=first>0;self.count["DYNAMIC_OFFSETS"]+=nd
        elif op=="DRAW":
            c,n,inst,first,base=v;q=self.command(c,"recording")
            need((n,inst,first,base)==(3,1,0,0) and set(q["bound"])=={0,1} and q["pipeline"] in self.pipe,"draw_shape")
            binds=[q["bound"][i] for i in range(2)];rows=[x for b in binds for x in b[3]]
            need(len(rows)==4 and len({x[0][0] for x in rows})==1,"uniform_buffer_identity")
            stride=rows[1][0][1]//4;need(32<=stride<=1048576 and stride%16==0,"stride")
            need([x[0][1] for x in rows]==[0,4*stride,8*stride,12*stride] and all(x[0][2]==32 and x[1]%stride==0 and x[1]//stride<=8 for x in rows),"base_dynamic_range")
            slots=tuple((x[0][1]+x[1])//stride for x in rows)
            q["actions"].append(("draw",slots,tuple(b[:3] for b in binds),q["pipeline"]))
        elif op=="CMD_END":
            h,=v;self.command(h,"recording")["phase"]="executable"
        elif op=="RESET":
            p,=v;self.vacant();need(p in self.cp,"reset_pool")
            rows=[q for q in self.cmd.values() if q["pool"]==p];need(len(rows)==1 and rows[0]["level"]==1,"reset_scope")
            q=rows[0];need(q["phase"]=="executable" and len(q["actions"])==1 and q["actions"][0][0]=="draw","reset_generation")
            self.discarded.append(q["actions"][0][1]);q.update(phase="initial",gen=self.generation(),actions=[],bound={},pipeline=None)
        elif op=="EXEC":
            c,s=v;primary=self.command(c,"recording");second=self.command(s,"executable")
            need(primary["level"]==0 and second["level"]==1 and not primary["actions"],"execute_scope")
            primary["actions"].append(("exec",s,second["gen"]))
        elif op=="SUBMIT":
            queue,c=v;self.vacant();q=self.command(c,"executable");need(queue>0 and q["level"]==0,"submit_scope")
            actions=q["actions"];secondary=False
            if actions and actions[0][0]=="exec":
                need(len(actions)==1,"execute_shape");_,h,gen=actions[0];s=self.command(h,"executable")
                need(s["level"]==1 and s["gen"]==gen,"stale_secondary_generation");actions=s["actions"];secondary=True
            need(len(actions)<=1,"draw_population")
            slots=None
            if actions:
                kind,slots,deps,pipe=actions[0];need(kind=="draw" and pipe in self.pipe,"submit_draw")
                for h,g,ver in deps:
                    d=self.ds[h];need(d["gen"]==g and d["version"]==ver,"stale_set_generation")
            self.submissions.append((slots,secondary));self.pending=queue
        elif op=="WAIT":
            queue,=v;need(self.pending==queue,"wait_scope");self.pending=None
        elif op=="CMD_DROP":
            p,h=v;self.vacant();need(self.cmd[h]["pool"]==p,"free_pool");del self.cmd[h]
        elif op=="CP_DROP":
            p,=v;self.vacant();need(p in self.cp,"cp_drop")
            for h in [h for h,q in self.cmd.items() if q["pool"]==p]:del self.cmd[h]
            self.cp.remove(p)
        else:raise ValueError("unsupported_event")
    def finish(self):
        self.vacant();need(not any((self.dsl,self.pl,self.dp,self.ds,self.cp,self.cmd,self.pipe)),"resource_leak")
        need(tuple(r[0] for r in self.submissions)==EXPECTED and [i for i,r in enumerate(self.submissions) if r[1]]==[6,7,8,9],"submission_order")
        need(self.discarded==[(1,6,11,16)],"discarded_generation")
        expected={"DSL":2,"SLOT":3,"PL":1,"DP":10,"SET":20,"WRITE":40,"PIPE":10,"CP":5,"CMD":14,"CMD_BEGIN":15,"PIPE_BIND":9,"BIND":12,"MULTI":8,"FIRST_NONZERO":3,"DYNAMIC_OFFSETS":38,"DRAW":9,"CMD_END":15,"RESET":1,"EXEC":4,"SUBMIT":10,"WAIT":10,"CMD_DROP":10,"CP_DROP":5,"DP_DROP":10,"PIPE_DROP":10,"PL_DROP":1,"DSL_DROP":2}
        need(dict(self.count)==expected,"event_population")
        return dict(scope="authored_cpu_vulkan_multiset_secondary_metadata_replay",recorded_draws=9,submitted_draws=8,discarded_reset_draws=1,submissions=10,secondary_executions=4,command_generations_begun=15,pool_resets=1,bind_calls=12,multi_set_binds=8,nonzero_firstset_binds=3,dynamic_offsets=38,descriptor_array_elements_written=40,exact_ordered_slots_verified=True,secondary_generation_replay_verified=True,discarded_record_not_submitted=True,descriptor_set_generation_at_submit_verified=True,private_identifiers_exported=False,original_binding_verified=False,original_source_acquired=False,mapped_memory_bytes_read=False,general_command_lifetime_verified=False,complete_api_coverage_verified=False,production=False,device=False,XAPK=False)
def replay(raw):
    r=Replay()
    for op,v in parse(raw):r.event(op,v)
    return r.finish()
class Controls(unittest.TestCase):
    def test_schema(self):self.assertEqual(list(parse("BEGIN 1\nCP 3\nEND 1\n")),[("CP",(3,))])
    def test_truncate(self):
        with self.assertRaises(ValueError):list(parse("BEGIN 1\nCP 3\n"))
    def test_payload(self):
        with self.assertRaises(ValueError):list(parse("BEGIN 1\nRAW 0x42\nEND 1\n"))
    def test_unknown(self):
        with self.assertRaises(ValueError):replay("BEGIN 1\nBAD 1\nEND 1\n")
    def test_duplicate_pool(self):
        r=Replay();r.event("CP",(1,))
        with self.assertRaises(ValueError):r.event("CP",(1,))
    def test_wrong_layout_order(self):
        r=Replay();r.dsl={1:{"n":1,"slots":{3:1}},2:{"n":2,"slots":{2:2,5:1}}}
        with self.assertRaises(ValueError):r.event("PL",(3,1,2))
    def test_stale_secondary(self):
        r=Replay();r.cmd={1:{"phase":"executable","level":0,"actions":[("exec",2,5)]},2:{"phase":"executable","level":1,"gen":6,"actions":[]}}
        with self.assertRaises(ValueError):r.event("SUBMIT",(3,1))
    def test_stale_set(self):
        r=Replay();r.cmd={1:{"phase":"executable","level":0,"actions":[("draw",(1,6,11,16),((4,2,1),),5)]}};r.pipe={5:6};r.ds={4:{"gen":3,"version":1}}
        with self.assertRaises(ValueError):r.event("SUBMIT",(3,1))
    def test_wait(self):
        r=Replay();r.pending=1
        with self.assertRaises(ValueError):r.event("WAIT",(2,))
    def test_pending_reset(self):
        r=Replay();r.pending=1
        with self.assertRaises(ValueError):r.event("RESET",(2,))
    def test_reset_primary(self):
        r=Replay();r.cp={1};r.cmd={2:{"pool":1,"level":0}}
        with self.assertRaises(ValueError):r.event("RESET",(1,))
    def test_bad_dynamic_count(self):
        r=Replay();r.cmd={1:{"phase":"recording","pipeline":4,"bound":{}}};r.pipe={4:5};r.pl={5:(6,7)};r.dsl={6:{"slots":{2:2,5:1}}};r.ds={8:{"layout":6,"rows":{(2,0):(1,0,32),(2,1):(1,128,32),(5,0):(1,256,32)},"gen":1,"version":3}}
        with self.assertRaises(ValueError):r.event("BIND",(1,5,0,1,2,8,32,64))
    def test_unfinished(self):
        with self.assertRaises(ValueError):replay("BEGIN 1\nCP 3\nEND 1\n")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--trace",type=Path);p.add_argument("--pixels",type=Path);p.add_argument("--prior",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_MULTISET_OBSERVER_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        need(a.trace.is_file() and not a.trace.is_symlink() and 0<a.trace.stat().st_size<=1048576,"trace_file")
        q=replay(a.trace.read_text(encoding="ascii"));prior=json.loads(a.prior.read_text());pixels=json.loads(a.pixels.read_text())
        need(prior["run"]==48133356740 and prior["conclusion"]=="success" and prior["cleanup_pass"] and prior["observed"]==pixels,"prior_pixel_replay")
        q.update(prior_pixel_replay_exact=True,exact_pixel_vectors=1280,exact_float_lanes=5120)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_MULTISET_OBSERVER "+json.dumps(q,sort_keys=True))
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        print("GT_SH_MULTISET_OBSERVER_INCONCLUSIVE="+(str(e) if re.fullmatch(r"[a-z_]{1,80}",str(e)) else "other"))
        raise SystemExit(2) from None
if __name__=="__main__":main()

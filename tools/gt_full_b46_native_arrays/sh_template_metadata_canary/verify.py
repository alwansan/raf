"""Independent replay of authored template object generations, without payload access."""
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
def need(x,m):
    if not x:raise ValueError(m)
EXPECTED={"DSL":2,"SLOT":4,"PL":2,"POOL":5,"SET":5,"T":7,"E":14,"UPDATE":4,"PUSH_T":3,"PUSH":2,"DROP":7,"POOL_DROP":5,"PL_DROP":2,"DSL_DROP":2}
def replay(raw):
    need(len(raw)<=1048576 and raw.endswith("\n"),"extent")
    ls=raw.splitlines();need(ls[0]=="BEGIN 1" and ls[-1]=="END 1","boundary")
    ds,pl,pools,sets,ts={}, {},set(),{},{}
    counts=Counter();generation=0;paths=[];entries=0;elements=0
    for line in ls[1:-1]:
        need(re.fullmatch(r"[A-Z_]+( [0-9]{1,20})+",line) is not None,"schema")
        op,*v=line.split();v=list(map(int,v));counts[op]+=1
        if op=="DSL":
            h,flag=v;need(h and h not in ds and flag in (0,1),"dsl");ds[h]=(flag,{})
        elif op=="SLOT":
            h,b,t,n,stage=v;need(h in ds and b not in ds[h][1] and (b,t,n,stage) in ((5,6,1,16),(2,6,2,16)),"slot");ds[h][1][b]=(t,n)
        elif op=="PL":
            h,d=v;need(h and h not in pl and d in ds and len(ds[d][1])==2,"pl");pl[h]=d
        elif op=="POOL":
            h,=v;need(h and h not in pools,"pool");pools.add(h)
        elif op=="SET":
            p,h,d=v;need(p in pools and h and h not in sets and d in ds and ds[d][0]==0,"set");sets[h]=(p,d)
        elif op=="T":
            a,h,push,owner,point,setno=v;need(h and h not in ts and a in (0,1) and push in (0,1) and point==0 and setno==0,"template")
            d=pl.get(owner) if push else owner
            need(d in ds and ds[d][0]==push and len(ds[d][1])==2,"template_layout")
            generation+=1;ts[h]=[a,push,owner,d,generation,[],0]
        elif op=="E":
            h,b,first,n,t,offset,stride=v;need(h in ts,"entry_template");z=ts[h];need(z[6]==0,"late_entry")
            need((b,first,n,t,offset,stride)==((5,0,1,6,112,48) if not z[5] else (2,0,2,6,16,48)) and len(z[5])<2,"entry_abi")
            need(ds[z[3]][1][b]==(t,n),"entry_layout");z[5].append(b);entries+=1;elements+=n
        elif op=="UPDATE":
            alias,s,h=v;need(h in ts and s in sets,"update_identity");z=ts[h]
            need(z[1]==0 and alias==z[0]+2 and sets[s][1]==z[3] and z[5]==[5,2] and z[6]==0,"update_layout_generation");z[6]+=1;paths.append(("update",alias,z[4]))
        elif op=="PUSH_T":
            h,l,setno=v;need(h in ts and l in pl,"push_identity");z=ts[h]
            need(z[1]==1 and l==z[2] and setno==0 and z[5]==[5,2] and z[6]==0,"push_layout_generation");z[6]+=1;paths.append(("push",7,z[4]))
        elif op=="PUSH":
            l,p,setno,n=v;need(l in pl and ds[pl[l]][0]==1 and (p,setno,n)==(0,0,2),"direct_push")
        elif op=="DROP":
            alias,h=v;need(h in ts and alias==ts[h][0]+4 and ts[h][6]==1,"drop_generation");del ts[h]
        elif op=="POOL_DROP":
            p,=v;need(p in pools and sum(x[0]==p for x in sets.values())==1,"pool_drop");pools.remove(p);sets={h:x for h,x in sets.items() if x[0]!=p}
        elif op=="PL_DROP":
            h,=v;need(h in pl and not any(t[1] and t[2]==h for t in ts.values()),"pl_drop");del pl[h]
        elif op=="DSL_DROP":
            h,=v;need(h in ds and h not in pl.values() and not any(x[1]==h for x in sets.values()) and not any(t[3]==h for t in ts.values()),"dsl_drop");del ds[h]
        else:raise ValueError("unknown_op")
    need(counts==EXPECTED and not any((ds,pl,pools,sets,ts)),"population_cleanup")
    need(generation==7 and entries==14 and elements==21,"template_population")
    need(paths==[("update",2,1),("update",3,2),("push",7,3),("update",2,4),("update",3,5),("push",7,6),("push",7,7)],"generation_route_order")
    return dict(scope="authored_cpu_vulkan_template_metadata_generation_replay",created_templates=generation,template_entry_rows=entries,template_descriptor_elements=elements,regular_template_updates=4,core_template_updates=2,khr_template_updates=2,template_pushes=3,direct_pushes=2,destroyed_templates=7,allocated_descriptor_sets=5,template_generation_layout_compatibility_verified=True,ordered_nonzero_offset_padded_stride_verified=True,all_tracked_objects_retired=True,private_handles_exported=False,descriptor_payload_read=False,original_source_acquired=False,original_binding_verified=False,complete_api_coverage_verified=False,production=False,device=False,XAPK=False)
def fixture():
    rows=["BEGIN 1","DSL 10 0","SLOT 10 5 6 1 16","SLOT 10 2 6 2 16","DSL 20 1","SLOT 20 5 6 1 16","SLOT 20 2 6 2 16","PL 30 10","PL 40 20"]
    rows+=["POOL 50","SET 50 60 10","POOL_DROP 50"]
    for a,p in [(0,0),(1,0),(0,1),(0,0),(1,0),(0,1),(0,1)]:
        if not p:rows+=["POOL 50","SET 50 60 10"]
        rows += [f"T {a} 70 {p} {40 if p else 10} 0 0","E 70 5 0 1 6 112 48","E 70 2 0 2 6 16 48",f"PUSH_T 70 40 0" if p else f"UPDATE {a+2} 60 70",f"DROP {a+4} 70"]
        if not p:rows+=["POOL_DROP 50"]
    rows+=["PUSH 40 0 0 2","PUSH 40 0 0 2","PL_DROP 30","PL_DROP 40","DSL_DROP 10","DSL_DROP 20","END 1"]
    return "\n".join(rows)+"\n"
class Controls(unittest.TestCase):
    def test_valid(self):self.assertEqual(replay(fixture())["created_templates"],7)
    def bad(self,a,b):
        with self.assertRaises(ValueError):replay(fixture().replace(a,b,1))
    def test_offset(self):self.bad("112 48","0 48")
    def test_stride(self):self.bad("16 48","16 24")
    def test_type(self):self.bad("E 70 2 0 2 6","E 70 2 0 2 7")
    def test_array(self):self.bad("E 70 2 0 2","E 70 2 1 2")
    def test_update_alias(self):self.bad("UPDATE 2 60 70","UPDATE 3 60 70")
    def test_update_handle(self):self.bad("UPDATE 2 60 70","UPDATE 2 60 71")
    def test_push_layout(self):self.bad("PUSH_T 70 40 0","PUSH_T 70 30 0")
    def test_destroy(self):self.bad("DROP 4 70","DROP 5 70")
    def test_generation(self):self.bad("DROP 4 70\n","")
    def test_pool(self):self.bad("POOL_DROP 50","POOL_DROP 51")
    def test_extra(self):self.bad("END 1","RAW 1\nEND 1")
    def test_truncation(self):self.bad("END 1\n","END 1")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--trace",type=Path);p.add_argument("--pixel",type=Path);p.add_argument("--prior",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_TEMPLATE_META_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    need(a.trace.is_file() and not a.trace.is_symlink() and 0<a.trace.stat().st_size<=1048576,"trace_file")
    q=replay(a.trace.read_text(encoding="ascii"));p=json.loads(a.pixel.read_text());old=json.loads(a.prior.read_text())
    need(old["run"]==48141038437 and old["conclusion"]=="success" and p==old["observed"],"prior_pixels")
    q.update(exact_prior_pixel_replay=True,exact_pixel_vectors=p["exact_pixel_vectors"],exact_float_lanes=p["exact_float_lanes"])
    with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SH_TEMPLATE_META "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()

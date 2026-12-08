"""Independently verify mapped coherent host bytes, actual range joins and exact pixels.
Only authored fixture; pre-submit snapshot is not general GPU memory inspection.
"""
import argparse
import importlib.util
import json
import re
import struct
import unittest
from pathlib import Path

def load_base(path):
    spec=importlib.util.spec_from_file_location("descriptor_replay",path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def need(ok,why):
    if not ok:raise ValueError(why)
def words(*v):return struct.unpack("<4I",struct.pack("<4f",*v))
def value(slot):return (slot+1.,slot+1.25,slot+1.5,slot+1.75)
def expected_words(case,phase,slot,part):
    if part==0:return words(-32.-slot,-33.,-34.,-35.)
    v=list(value(slot))
    if phase==1 and (case,slot) in ((2,2),(8,7)):v[0]+=32.
    return words(*v)
def valid_extent(n,flags,offset,size):
    need(flags&6==6 and offset>=0 and size>0 and offset<=n and size<=n-offset,"coherent_map_extent")
def validate_samples(rows,case,phase):
    need(set(rows)=={(i,j) for i in range(8) for j in (0,1)},"snapshot_population")
    need(all(rows[k]==expected_words(case,phase,*k) for k in rows),"snapshot_value")
def make_replay(base):
    class Replay(base.Replay):
        def __init__(self):
            super().__init__()
            self.types={};self.maps={};self.pending=None;self.snapshot=None;self.recorded=None
            self.map_count=0;self.unmap_count=0;self.waits=0;self.snapshots=0;self.samples=0
            self.record_ranges=0;self.submit_ranges=0;self.changed_ranges=0;self.changed_lanes=0
        def consume(self,phase,cmd):
            s=self.snapshot;need(s is not None and s["phase"]==phase and s["cmd"]==cmd,"snapshot_missing")
            need(s["mem"] in self.maps and self.maps[s["mem"]]==s["map"],"snapshot_map_generation")
            case=len(self.subs);validate_samples(s["rows"],case,phase)
            self.snapshot=None;self.snapshots+=1;self.samples+=len(s["rows"])
            c=self.cmd[cmd]
            if phase==2 and c["draw"] is None:
                need(base.EXPECTED[case] is None and self.recorded is None,"clear_snapshot")
                return
            joined=self.snap(c);selected=[]
            for r in joined:
                b,typ,bh,bgen,mh,mgen,mo,off,dyn,rng,_,_,_,stride=r
                need((bh,mh,mo,stride,rng)==(s["buffer"],s["mem"],s["offset"],s["stride"],32),"selected_range_join")
                need((bgen,mgen)==(s["bgen"],s["mgen"]),"selected_generation")
                slot=(off+dyn)//stride;need(0<=slot<8,"selected_slot")
                selected.append(s["rows"][slot,0]+s["rows"][slot,1])
            need(len(selected)==2 and tuple((r[7]+r[8])//r[13] for r in joined)==base.EXPECTED[case],"selected_population")
            if phase==1:
                need(self.recorded is None,"record_duplicate");self.recorded=(cmd,selected);self.record_ranges+=2
            else:
                need(self.recorded is not None and self.recorded[0]==cmd,"record_missing")
                prior=self.recorded[1];self.recorded=None;self.submit_ranges+=2
                delta=[sum(a!=b for a,b in zip(x,y,strict=True)) for x,y in zip(prior,selected,strict=True)]
                need(delta==([1,0] if case==2 else [0,1] if case==8 else [0,0]),"late_write_partition")
                self.changed_ranges+=sum(x!=0 for x in delta);self.changed_lanes+=sum(delta)
                for row,slot in zip(selected,base.EXPECTED[case],strict=True):
                    need(row[4:]==words(*value(slot)),"selected_submit_coefficients")
        def memory_event(self,seq,op,v):
            if self.snapshot is not None:
                need(op in ("SAMPLE","DRAW","SUBMIT"),"snapshot_interleaving")
            if op=="MEM_TYPE":
                need(len(v)==2 and v[0] in self.mem and v[0] not in self.types,"memory_type")
                self.types[v[0]]=(self.mem[v[0]][1],v[1]);return True
            if op=="MAP":
                need(len(v)==4,"map_arity");h,o,n,f=v
                need(h in self.mem and h in self.types and h not in self.maps and self.pending is None and f==0,"map_lifetime")
                extent,gen=self.mem[h];g,flags=self.types[h];need(g==gen,"map_generation");valid_extent(extent,flags,o,n)
                self.maps[h]=(gen,seq,o,n);self.map_count+=1;return True
            if op=="UNMAP":
                need(len(v)==1 and v[0] in self.maps and self.pending is None,"unmap_lifetime")
                del self.maps[v[0]];self.unmap_count+=1;return True
            if op=="SNAP":
                need(len(v)==6 and self.snapshot is None and self.pending is None,"snapshot_arity")
                ph,cmd,b,m,off,stride=v
                need(ph in (1,2) and cmd in self.cmd and b in self.buf and m in self.maps and m in self.types,"snapshot_lifetime")
                size,usage,bgen,binding=self.buf[b];mgen,_,mo,mn=self.maps[m]
                need(usage==16 and binding==(m,mgen,off) and size==8*stride and 32<=stride<=4096 and off>0,"snapshot_binding")
                need(mgen==self.mem[m][1]==self.types[m][0] and self.types[m][1]&6==6 and mo<=off and off+size<=mo+mn,"snapshot_extent")
                need((ph==1 and not self.cmd[cmd]["ended"]) or (ph==2 and self.cmd[cmd]["ended"]),"snapshot_phase")
                self.snapshot=dict(phase=ph,cmd=cmd,buffer=b,mem=m,offset=off,stride=stride,bgen=bgen,mgen=mgen,map=self.maps[m],rows={});return True
            if op=="SAMPLE":
                need(len(v)==8 and self.snapshot is not None,"sample_arity")
                ph,cmd,slot,part,*ws=v;s=self.snapshot
                need((ph,cmd)==(s["phase"],s["cmd"]) and 0<=slot<8 and part in (0,1) and (slot,part) not in s["rows"] and all(x<2**32 for x in ws),"sample_population")
                s["rows"][slot,part]=tuple(ws);return True
            if op=="WAIT":
                need(len(v)==1 and self.pending==v[0],"wait_provenance")
                self.pending=None;self.waits+=1;return True
            if op=="DRAW":
                need(len(v)==5,"draw_arity");self.consume(1,v[0])
            elif op=="SUBMIT":
                need(len(v)==2 and self.pending is None,"submit_overlap")
                self.consume(2,v[1]);self.pending=v[0]
            elif op=="MEM_DROP":
                need(len(v)==1 and v[0] in self.types and v[0] not in self.maps and self.pending is None,"free_mapping")
                del self.types[v[0]]
            elif op=="CMD_DROP":
                need(self.pending is None,"free_before_wait")
            return False
        def run(self,rows):
            q=super().run(rows)
            need(not self.types and not self.maps and self.pending is None and self.snapshot is None and self.recorded is None,"memory_cleanup")
            need((self.map_count,self.unmap_count,self.waits)==(36,36,12),"mapping_population")
            need((self.snapshots,self.samples,self.record_ranges,self.submit_ranges,self.changed_ranges,self.changed_lanes)==(22,352,20,20,2,2),"memory_aggregate")
            return q,dict(scope="authored_coherent_mapped_uniform_memory_at_record_and_pre_submit",
                mapped_allocations=36,unmapped_allocations=36,successful_queue_waits=12,snapshots=22,exact_sample_vectors=352,
                record_descriptor_ranges=20,submit_descriptor_ranges=20,changed_descriptor_ranges=2,changed_float_lanes=2,
                authored_coherent_host_bytes_verified=True,authored_record_vs_submit_late_write_verified=True,
                complete_api_coverage_verified=False,device_local_memory_contents_verified=False,
                original_binding_verified=False,original_runtime_descriptor_values_verified=False,production=False,device=False,XAPK=False)
    return Replay
class Controls(unittest.TestCase):
    def rows(self,case=2,phase=1):return {(i,j):expected_words(case,phase,i,j) for i in range(8) for j in (0,1)}
    def test_exact(self):validate_samples(self.rows(),2,1)
    def test_stale_record(self):
        with self.assertRaises(ValueError):validate_samples(self.rows(2,2),2,1)
    def test_stale_submit(self):
        with self.assertRaises(ValueError):validate_samples(self.rows(),2,2)
    def test_wrong_slot(self):
        r=self.rows();r[2,1]=r[1,1]
        with self.assertRaises(ValueError):validate_samples(r,2,1)
    def test_wrong_member(self):
        r=self.rows();r[2,1]=r[2,0]
        with self.assertRaises(ValueError):validate_samples(r,2,1)
    def test_missing(self):
        r=self.rows();del r[2,1]
        with self.assertRaises(ValueError):validate_samples(r,2,1)
    def test_noncoherent(self):
        with self.assertRaises(ValueError):valid_extent(64,2,0,32)
    def test_not_visible(self):
        with self.assertRaises(ValueError):valid_extent(64,4,0,32)
    def test_range_overflow(self):
        with self.assertRaises(ValueError):valid_extent(64,6,48,32)
    def test_empty_map(self):
        with self.assertRaises(ValueError):valid_extent(64,6,0,0)
    def test_exact_extent(self):valid_extent(64,6,32,32)
    def test_second_late(self):
        validate_samples(self.rows(8,1),8,1)
        with self.assertRaises(ValueError):validate_samples(self.rows(8,1),8,2)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("base","trace","pixels","pixel-prior","observer-prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_COHERENT_MEMORY_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        base=load_base(a.base);need(a.trace.is_file() and not a.trace.is_symlink() and 0<a.trace.stat().st_size<=1048576,"trace_file")
        r,q=make_replay(base)().run(base.parse(a.trace.read_text(encoding="ascii")))
        p=json.loads(a.observer_prior.read_text());v=json.loads(a.pixel_prior.read_text())
        need(p["run"]==48103032967 and p["conclusion"]=="success" and p["cleanup_pass"] and p["independent_aggregate_pass"],"prior_observer")
        need(v["run"]==48096724513 and v["conclusion"]=="success" and v["observed"]==json.loads(a.pixels.read_text()),"prior_pixels")
        r.update(prior_pixel_replay_exact=True,exact_pixel_vectors=1536,exact_float_lanes=6144)
        need(r==p["observed"],"prior_observer_replay")
        q.update(prior_observer_replay_exact=True,prior_pixel_replay_exact=True,exact_pixel_vectors=1536,exact_float_lanes=6144)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_COHERENT_MEMORY_CENSUS "+json.dumps(q,sort_keys=True))
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        s=str(e);print("GT_SH_COHERENT_MEMORY_INCONCLUSIVE="+(s if re.fullmatch("[a-z_]{1,80}",s) else "other"))
        raise SystemExit(2) from None
if __name__=="__main__":main()

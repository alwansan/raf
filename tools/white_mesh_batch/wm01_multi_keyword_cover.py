"""Exact, bounded keyword-declaration planner for the original seven-pass shader.

Compute the smallest Cartesian superset expressible as disjoint same-flag
one-hot groups, with fixed axes handled separately. Every original paired key
must remain present; extras are classified but NEVER assigned shader bodies.
This is a source-only planning measurement, not a Unity declaration or
variant stripping admission. No private names or keys leave the runner.
"""
import argparse,contextlib,itertools,json,tempfile,unittest
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as prior
need=prior.need
COUNTS=[80,156,32,80,40,120,16]
MODES=["ForwardBase","ForwardAdd","ShadowCaster","Deferred","ForwardBase","ForwardAdd","ShadowCaster"]
def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47465916331.json").read_text());o=a["observation"]
    need(a["run"]==47465916331 and a["job"]==145502554189 and a["head"]=="12811e1d898304499797ffc061bfa24003aef0af" and a["conclusion"]=="success" and a["artifact"]["id"]==15909851692)
    need(o["source_owners_rehashed"] is True and o["multi_keyword_full_pairs"]==524 and o["multi_keyword_domain_measurement_complete"] is True)
    rows=o["multi_keyword_domains"]
    need([r["paired_domain"]["observed_sets"] for r in rows]==COUNTS and [r["light_mode"] for r in rows]==MODES and [r["paired_domain"]["cartesian_cardinality"] for r in rows]==[96,182,32,96,48,140,16])
    need([r["paired_domain"]["one_hot_declaration_shape_possible"] for r in rows]==[False,False,True,False,False,False,True])
    return rows
def plan(keys,flags):
    keys=set(map(frozenset,keys));need(bool(keys) and len(keys)<=1024)
    used=set().union(*keys);fixed=set.intersection(*(set(k) for k in keys))
    need(all(type(i) is int and 0<=i<len(flags) and flags[i] in (0,1) for i in used))
    axes=sorted(used-fixed);n=len(axes);need(n<=14)
    ordered=sorted(keys,key=lambda k:tuple(sorted(k)));allrows=(1<<len(ordered))-1
    support=[sum(1<<j for j,k in enumerate(ordered) if axis in k) for axis in axes]
    # Each valid group consists of mutually exclusive axes with identical raw
    # flags. A blank choice is permitted iff a source key omits the group.
    valid={0:(0,None,False,1)};by_anchor=[[] for _ in axes]
    for mask in range(1,1<<n):
        lo=mask&-mask;i=lo.bit_length()-1;rest=mask^lo
        if rest not in valid:continue
        seen,flag,_,_=valid[rest];b=flags[axes[i]]
        if seen&support[i] or (flag is not None and b!=flag):continue
        seen|=support[i];empty=seen!=allrows;cost=mask.bit_count()+int(empty)
        need(cost>=2)
        valid[mask]=(seen,b,empty,cost);by_anchor[i].append(mask)
    # Enumerate every legal partition exactly once by assigning the least
    # uncovered axis. Minimize product; then group count; then bitmask tuple.
    @lru_cache(None)
    def solve(mask):
        if not mask:return (1,0,())
        i=(mask&-mask).bit_length()-1;best=None
        for g in by_anchor[i]:
            if g&mask!=g:continue
            c,nr,tail=solve(mask^g);candidate=(valid[g][3]*c,nr+1,(g,*tail))
            if best is None or candidate<best:best=candidate
        need(best is not None)
        return best
    count,_,partition=solve((1<<n)-1)
    groups=[];choices=[]
    for g in partition:
        _,flag,empty,cost=valid[g];members=[a for i,a in enumerate(axes) if (g>>i)&1]
        groups.append((members,empty,flag));choices.append(([()] if empty else [])+[(a,) for a in members])
        need(len(choices[-1])==cost)
    need(count<=1<<n)
    superset={frozenset(fixed)|frozenset(a for part in combo for a in part) for combo in itertools.product(*choices)}
    need(len(superset)==count and keys<=superset)
    return groups,frozenset(fixed),superset
def compare(keys,vs,fs,flags):
    groups,fixed,superset=plan(keys,flags);keys=set(keys);vs=set(vs);fs=set(fs)
    need(keys==vs&fs)
    extra=superset-keys;only_v=extra&vs;only_f=extra&fs;neither=extra-(vs|fs)
    need(not (only_v&only_f) and len(extra)==len(only_v)+len(only_f)+len(neither))
    return dict(paired=len(keys),variable_axes=sum(len(g) for g,_,_ in groups),fixed_axes=len(fixed),group_shape=[dict(axes=len(g),blank=blank,raw_flag=flag,choices=len(g)+int(blank)) for g,blank,flag in groups],
        minimum_cartesian_superset=len(superset),missing_paired=0,extra_keys=len(extra),extra_vertex_only=len(only_v),extra_fragment_only=len(only_f),extra_neither_stage=len(neither),vertex_only_total=len(vs-keys),fragment_only_total=len(fs-keys),exact_without_strip=not extra)
def hook(names,flags,wanted,routes,measurements,out):
    reference=history();rows=[]
    for pi,(v,f,p,ov,of) in enumerate(routes):
        conv=lambda k:{frozenset(prior.route.keyword_key(x,len(names))) for x in k}
        pk,vk,fk=conv(p),conv(v),conv(f)
        need(len(pk)==COUNTS[pi] and measurements[pi]["light_mode"]==MODES[pi])
        need(measurements[pi]["paired_domain"]==reference[pi]["paired_domain"])
        row=compare(pk,vk,fk,flags)
        need(row["minimum_cartesian_superset"]>=reference[pi]["paired_domain"]["cartesian_cardinality"])
        need(row["exact_without_strip"] is (pi in (2,6)))
        rows.append(dict(pass_ordinal=pi,light_mode=MODES[pi],**row))
    need(len(rows)==7 and sum(r["paired"] for r in rows)==524 and sum(r["vertex_only_total"] for r in rows)==184 and sum(r["fragment_only_total"] for r in rows)==203)
    out.update(keyword_cover_rows=rows,keyword_cover_paired_total=524,keyword_cover_superset_total=sum(r["minimum_cartesian_superset"] for r in rows),keyword_cover_extra_total=sum(r["extra_keys"] for r in rows),keyword_cover_source_only=True,keyword_cover_unity_admitted=False,keyword_cover_compiler_strip_verified=False,keyword_cover_orphans_paired=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();history()
    a=SimpleNamespace(**vars(a),multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            prior.direct.run(a,o,multi_geometry_hook=lambda *args:prior.observe(*args,shadow_hook=hook))
            need(o["source_owners_rehashed"] is True and o["keyword_cover_paired_total"]==524)
            o.update(status="OBSERVED_MINIMUM_KEYWORD_DECLARATION_COVER",phase="complete")
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_KEYWORD_COVER "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_MINIMUM_KEYWORD_DECLARATION_COVER" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_one_hot(self):
        keys={frozenset(),frozenset({0}),frozenset({1})};g,f,s=plan(keys,[1,1]);self.assertEqual(s,keys);self.assertEqual(g,[([0,1],True,1)])
    def test_mixed_flags_not_grouped(self):
        keys={frozenset(),frozenset({0}),frozenset({1})};g,f,s=plan(keys,[0,1]);self.assertEqual(len(s),4);self.assertEqual(len(g),2)
    def test_higher_order_missing(self):
        keys={frozenset(k) for r in range(3) for k in itertools.combinations(range(3),r)};g,f,s=plan(keys,[1]*3);self.assertEqual(s-keys,{frozenset({0,1,2})})
    def test_fixed(self):
        keys={frozenset({3}),frozenset({0,3}),frozenset({1,3})};g,f,s=plan(keys,[0,0,1,1]);self.assertEqual(f,{3});self.assertEqual(s,keys)
    def test_orphan_partition(self):
        k={frozenset(),frozenset({0}),frozenset({1}),frozenset({2}),frozenset({0,1}),frozenset({0,2}),frozenset({1,2})}
        extra=frozenset({0,1,2});q=compare(k,k|{extra},k,[0]*3)
        self.assertEqual((q["extra_vertex_only"],q["extra_fragment_only"],q["extra_neither_stage"]),(1,0,0))
    def test_minimum_independent_exhaustive(self):
        # Independent small oracle enumerates set partitions, then rejects
        # incompatible blocks without using the support bitset algorithm.
        def partitions(a):
            if not a:yield [];return
            for tail in partitions(a[1:]):
                yield [[a[0]],*[list(g) for g in tail]]
                for i in range(len(tail)):yield [([a[0],*g] if i==j else list(g)) for j,g in enumerate(tail)]
        import random
        rng=random.Random(7126)
        universe=[frozenset(k) for r in range(5) for k in itertools.combinations(range(4),r)]
        for _ in range(32):
            keys=set(rng.sample(universe,rng.randrange(1,len(universe)+1)));flags=[rng.randrange(2) for _ in range(4)]
            fixed=set.intersection(*(set(k) for k in keys));axes=sorted(set().union(*keys)-fixed)
            cost=[]
            for partition in partitions(axes):
                product=1
                for g in partition:
                    p={frozenset(set(k)&set(g)) for k in keys}
                    if len({flags[i] for i in g})!=1 or any(len(x)>1 for x in p):break
                    product*=len(p)
                else:cost.append(product)
            self.assertEqual(len(plan(keys,flags)[2]),min(cost))
if __name__=="__main__":raise SystemExit(main())

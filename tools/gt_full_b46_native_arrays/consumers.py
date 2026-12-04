"""Conservative full-export incoming reference inventory before native array replacement.
All files are read and matched against the authenticated handoff SHA inventory.
ASCII GUID mentions are partitioned, not silently discarded. Binary GUID forms
are candidate-only evidence; absence does not prove no binary/runtime reference.
No replacement, pointer rewrite, production admission or original data publication.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest,uuid
from collections import Counter
from pathlib import Path
import yaml
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_shader_fanout import audit as fanout
from tools.gt_distinct_rank_extra_texture_refs import audit as extra
from tools.gt_rank2_b46_array_editor import stage as stage
from tools.gt_full_b46_source_correction import audit as full
from tools.gt_rank2_b46_provider_export import audit as prior
old=prior.old;need=old.need
CHUNK=2*1024**2
TEXT_CAP=32*1024**2
MAX_TOTAL=24*1024**3
MAX_YAML_CONTAINERS=1000000

def patterns(guids):
    need(len(guids)==len(set(guids)) and 0<len(guids)<=64 and all(re.fullmatch("[0-9a-f]{32}",g) for g in guids),"guid_population")
    ascii={g.encode():g for g in guids};binary={}
    for g in guids:
        v=bytes.fromhex(g)
        # Common serialized byte orders only. Do not claim an exhaustive binary parser.
        for b in {v,uuid.UUID(hex=g).bytes_le,b"".join(v[i:i+4][::-1] for i in range(0,16,4))}:
            need(b not in binary or binary[b]==g,"ambiguous_binary_pattern")
            binary[b]=g
    return ascii,binary

def count_window(data,limit,patterns):
    result=Counter()
    for pat,g in patterns.items():
        off=0
        while True:
            pos=data.find(pat,off)
            if pos<0 or pos>=limit:break
            result[g]+=1;off=pos+1
    return result

def read_matches(path,expected,ascii,binary):
    # Keep 31 trailing bytes between chunks. Count each start position once.
    ac=Counter();bc=Counter();digest=hashlib.sha256();carry=b"";pieces=[];total=0
    stream,size=pixels.regular_open(path)
    need(size==expected[0],"file_size_drift")
    with stream:
        while True:
            chunk=stream.read(CHUNK)
            if not chunk:break
            total+=len(chunk);digest.update(chunk)
            if size<=TEXT_CAP:pieces.append(chunk)
            data=carry+chunk;limit=max(0,len(data)-31)
            ac.update(count_window(data.lower(),limit,ascii))
            bc.update(count_window(data,limit,binary))
            carry=data[limit:]
    ac.update(count_window(carry.lower(),len(carry),ascii));bc.update(count_window(carry,len(carry),binary))
    need(total==size and digest.hexdigest()==expected[1],"file_digest_drift")
    return ac,bc,b"".join(pieces) if ac and size<=TEXT_CAP else None

def parse_nodes(node,guids,material_slots,root=False):
    """Return (GUID, category) for exact keys only; unknown/malformed mentions remain residual."""
    stack=[(node,root)];seen=set()
    while stack:
        x,isroot=stack.pop()
        if type(x) in (list,dict):
            need(id(x) not in seen and len(seen)<MAX_YAML_CONTAINERS,"yaml_alias_or_budget")
            seen.add(id(x))
        if type(x) is list:stack.extend((v,False) for v in x)
        elif type(x) is dict:
            value=x.get("guid")
            g=value.lower() if type(value) is str else None
            if g in guids:
                if isroot:yield g,"root_meta_identity"
                elif set(x)=={"fileID","guid","type"}:
                    try:
                        fid=fanout.integer(x["fileID"]);kind=fanout.integer(x["type"])
                        if fid==18700000 and kind in (2,3):
                            yield g,"material_texenv" if id(x) in material_slots else "other_typed_array_pointer"
                        else:yield g,"different_typed_pointer"
                    except Exception:yield g,"malformed_pointer"
            stack.extend((v,False) for v in x.values())

def classify_detail(raw,is_meta,guids,ascii_counts):
    counts=Counter();by_guid=Counter();pairs=Counter()
    if raw is not None:
        try:
            text=raw.decode("utf-8-sig").replace("\r\n","\n")
            if "\x00" in text:raise ValueError("binary_text")
            rows=[]
            if is_meta:
                obj=yaml.load(text,Loader=fanout.UniqueLoader)
                rows=list(parse_nodes(obj,guids,{},root=True))
            else:
                headers=list(re.finditer(r"(?m)^---[^\n]*$",text))
                if not headers:raise ValueError("not_serialized_yaml")
                for i,h in enumerate(headers):
                    body=text[h.end():headers[i+1].start() if i+1<len(headers) else len(text)]
                    if not any(g in body.lower() for g in guids):continue
                    m=fanout.HEAD.fullmatch(h.group())
                    need(m is not None,"serialized_header")
                    obj=yaml.load(body,Loader=fanout.UniqueLoader)
                    slots=extra.slot_nodes(obj) if int(m[1])==21 and type(obj) is dict else {}
                    rows.extend(parse_nodes(obj,guids,slots))
            by_guid.update(g for g,_ in rows)
            need(all(by_guid[g]<=n for g,n in ascii_counts.items()) and set(by_guid)<=set(ascii_counts),"mention_partition")
            counts.update(k for _,k in rows);pairs.update(rows)
        except Exception:
            counts.clear();by_guid.clear();pairs.clear()
    for g,n in ascii_counts.items():
        residual=n-by_guid[g]
        need(residual>=0,"mention_partition")
        if residual:
            counts["unclassified_ascii_mention"]+=residual
            pairs[(g,"unclassified_ascii_mention")]+=residual
    return counts,pairs

def classify(raw,is_meta,guids,ascii_counts):
    return classify_detail(raw,is_meta,guids,ascii_counts)[0]

def expected_consumers(project,guids):
    meta,refs,bad,_,counts=full.complete.scan(project)
    need(not bad,"strict_material_census")
    owners={};slots=Counter()
    for g in guids:
        need(g in meta,"expected_owner_absent")
        path,metadata,folder=meta[g]
        need(not folder and path.suffix.lower()==".png" and old.reg.is_texture(path,metadata,18700000),"expected_owner_type")
        owners[g]=path.with_name(path.name+".meta").relative_to(project).as_posix()
    need(len(set(owners.values()))==len(guids),"expected_owner_alias")
    for (fid,g,kind),rows in refs.items():
        if g in owners:
            need(fid==18700000 and kind in (2,3),"expected_material_pointer")
            slots[g]+=len(rows)
    need(set(slots)==set(guids) and all(n>0 for n in slots.values()) and sum(slots.values())==28,"expected_material_population")
    return owners,slots

def check_expected(guids,pairs,actual_roots,owners,slots):
    # The actual root path and per-GUID Material counts must agree, not just totals.
    need(set(owners)==set(slots)==set(guids),"expected_consumer_scope")
    need(actual_roots==Counter({(g,owners[g]):1 for g in guids}),"exact_root_owner")
    need(all(pairs[(g,"root_meta_identity")]==1 for g in guids),"exact_root_population")
    need(all(pairs[(g,"material_texenv")]==slots[g] for g in guids),"exact_material_population")
    return dict(exact_root_owners_verified=len(guids),exact_per_guid_material_counts_verified=len(guids))

def scan(root,files,guids,owners=None,slots=None):
    ap,bp=patterns(guids);targets=set(guids)
    need(len(files)<=old.reg.MAX_EXPORT_ENTRIES and sum(x[0] for x in files.values())<=MAX_TOTAL,"scan_budget")
    counts=Counter();binary=Counter();metrics=Counter();pairs=Counter();roots=Counter()
    for rel,expected in sorted(files.items()):
        p=root/rel
        need(p.resolve().is_relative_to(root.resolve()),"path_escape")
        ac,bc,raw=read_matches(p,expected,ap,bp)
        metrics["files_rehashed"]+=1;metrics["bytes_rehashed"]+=expected[0]
        if ac:
            metrics["files_with_ascii_mentions"]+=1
            metrics["ascii_mentions"]+=sum(ac.values())
            categories,detail=classify_detail(raw,p.name.endswith(".meta"),targets,ac)
            counts.update(categories);pairs.update(detail)
            for (g,k),n in detail.items():
                if k=="root_meta_identity":roots[(g,rel)]+=n
        if bc:
            metrics["files_with_binary_candidates"]+=1;binary.update(bc)
    need(sum(counts.values())==metrics["ascii_mentions"],"global_partition")
    verified=check_expected(guids,pairs,roots,owners,slots) if owners is not None and slots is not None else {}
    return dict(metrics=dict(metrics),ascii_categories=dict(counts),binary_candidate_mentions=sum(binary.values()),
        all_ascii_mentions_classified=counts["unclassified_ascii_mention"]==0,
        same_fileid_typed_consumers=counts["material_texenv"]+counts["other_typed_array_pointer"],
        runtime_string_paths_verified=False,binary_semantic_references_verified=False,**verified)

def scope_guids(a):
    from tools.gt_full_b46_native_arrays import stage as native_stage
    if a.scope is not None:
        need(a.w1 is not None and a.b02 is not None and a.config is None,"scope_inputs")
        w,b=old.load(a.w1),old.load(a.b02)
        old.trace_indexes(w,b)
        _,refs,bad,_,_=full.complete.scan(a.project)
        need(not bad,"strict_material_census")
        return [p[1] for p in native_stage.selected_scope(a,w,refs)]
    need(a.config is not None and a.w1 is None and a.b02 is None,"config_inputs")
    cfg=old.load(a.config)
    need(cfg["runId"]==a.run and len(cfg["arrays"])==9,"config_run")
    need(all(r["fileId"]==18700000 for r in cfg["arrays"]),"typed_scope")
    return [r["guid"] for r in cfg["arrays"]]

def run(a,out):
    state=old.load(a.handoff)
    need(state["run"]==a.source_run,"current_run")
    need(state["changed_metas"]==9 and len(state["assets"])==41158,"full_scope")
    need(full.inventory(a.project)==(state["assets"],state["dirs"]),"handoff_before")
    out["phase"]="repair_scope"
    guids=scope_guids(a)
    need(len(guids)==len(set(guids))==9,"scope_population")
    guard,res=full.grid.guard(a.project)
    need(guard=="PASS" and res==state["result"],"B46")
    out["phase"]="complete_consumer_census"
    owners,slots=expected_consumers(a.project,guids)
    observed=scan(a.project,state["assets"],guids,owners,slots)
    need(observed["ascii_categories"].get("root_meta_identity")==9
         and observed["ascii_categories"].get("material_texenv")==28,"known_source_population")
    need(full.inventory(a.project)==(state["assets"],state["dirs"]),"handoff_after")
    out.update(status="OBSERVED_FULL_ARRAY_CONSUMER_CENSUS",phase="complete",**observed,
        export_unchanged=True,transfer_admitted=False)

class Controls(unittest.TestCase):
    G="0123456789abcdef0123456789abcdef"
    def classify(self,text,meta=False):
        b=text.encode();return classify(b,meta,{self.G},Counter({self.G:b.lower().count(self.G.encode())}))
    def test_meta(self):
        self.assertEqual(self.classify("fileFormatVersion: 2\nguid: "+self.G+"\nTextureImporter: {}\n",True),{"root_meta_identity":1})
    def test_material(self):
        t="--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n    - _Array:\n        m_Texture: {fileID: 18700000, guid: "+self.G+", type: 3}\n"
        self.assertEqual(self.classify(t),{"material_texenv":1})
    def test_other_field(self):
        t="--- !u!114 &1\nMonoBehaviour:\n  array:\n    fileID: 18700000\n    guid: "+self.G.upper()+"\n    type: 2\n"
        self.assertEqual(self.classify(t),{"other_typed_array_pointer":1})
    def test_wrong_file_id(self):
        self.assertEqual(self.classify("--- !u!114 &1\nMonoBehaviour:\n  array: {fileID: 2800000, guid: "+self.G+", type: 3}\n"),{"different_typed_pointer":1})
    def test_duplicate(self):
        self.assertEqual(self.classify("guid: "+self.G+"\nguid: "+self.G+"\n",True),{"unclassified_ascii_mention":2})
    def test_comment(self):
        self.assertEqual(self.classify("guid: "+self.G+"\n# "+self.G+"\n",True),{"root_meta_identity":1,"unclassified_ascii_mention":1})
    def test_stream_boundary(self):
        import unittest.mock as mock
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"b";v=b"x"*11+self.G.upper().encode()+b"abc"+bytes.fromhex(self.G)+b"z"
            p.write_bytes(v);ap,bp=patterns([self.G])
            with mock.patch(__name__+".CHUNK",17):
                ac,bc,_=read_matches(p,(len(v),hashlib.sha256(v).hexdigest()),ap,bp)
            self.assertEqual(ac,{self.G:1});self.assertEqual(bc,{self.G:1})
    def test_digest_drift(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"b";p.write_bytes(b"a");ap,bp=patterns([self.G])
            with self.assertRaises(ValueError):read_matches(p,(1,"0"*64),ap,bp)
    def test_unparsed(self):
        self.assertEqual(self.classify("not unity yaml "+self.G),{"unclassified_ascii_mention":1})
    def test_recursive_alias_is_residual(self):
        self.assertEqual(self.classify("guid: "+self.G+"\ncycle: &x [*x]\n",True),{"unclassified_ascii_mention":1})
    def test_repeated_alias_is_residual(self):
        t="--- !u!114 &1\nMonoBehaviour:\n  a: &x {fileID: 18700000, guid: "+self.G+", type: 3}\n  b: *x\n"
        self.assertEqual(self.classify(t),{"unclassified_ascii_mention":1})
    def expected_fixture(self):
        g,h=self.G,"a"*32
        owners={g:"Assets/a.png.meta",h:"Assets/b.png.meta"}
        slots={g:3,h:1}
        pairs=Counter({(g,"root_meta_identity"):1,(h,"root_meta_identity"):1,(g,"material_texenv"):3,(h,"material_texenv"):1})
        roots=Counter({(g,owners[g]):1,(h,owners[h]):1})
        return [g,h],pairs,roots,owners,slots
    def test_exact_expected(self):
        self.assertEqual(check_expected(*self.expected_fixture()),{"exact_root_owners_verified":2,"exact_per_guid_material_counts_verified":2})
    def test_swapped_owner_same_total(self):
        gs,pairs,roots,owners,slots=self.expected_fixture()
        roots=Counter({(gs[0],owners[gs[1]]):1,(gs[1],owners[gs[0]]):1})
        with self.assertRaisesRegex(ValueError,"exact_root_owner"):check_expected(gs,pairs,roots,owners,slots)
    def test_swapped_material_counts_same_total(self):
        gs,pairs,roots,owners,slots=self.expected_fixture()
        pairs[(gs[0],"material_texenv")]=1;pairs[(gs[1],"material_texenv")]=3
        with self.assertRaisesRegex(ValueError,"exact_material_population"):check_expected(gs,pairs,roots,owners,slots)
    def test_scope_uses_current_capture(self):
        import unittest.mock as mock
        from types import SimpleNamespace
        from tools.gt_full_b46_native_arrays import stage as native_stage
        guids=[format(i,"032x") for i in range(1,10)]
        a=SimpleNamespace(scope=Path("scope"),w1=Path("w1"),b02=Path("b02"),config=None,project=Path("."),source_run="r")
        with mock.patch.object(old,"load",side_effect=[{},{}]),mock.patch.object(old,"trace_indexes"),mock.patch.object(full.complete,"scan",return_value=({}, {}, {}, {}, {})),mock.patch.object(native_stage,"selected_scope",return_value=[(18700000,g,3) for g in guids]) as selected:
            self.assertEqual(scope_guids(a),guids)
            selected.assert_called_once_with(a,{}, {})
    def test_scope_rejects_mixed_inputs(self):
        from types import SimpleNamespace
        a=SimpleNamespace(scope=Path("scope"),w1=Path("w1"),b02=Path("b02"),config=Path("cfg"))
        with self.assertRaisesRegex(ValueError,"scope_inputs"):scope_guids(a)
    def test_per_guid_residual(self):
        h="a"*32
        raw=("guid: "+self.G+"\n# "+h+"\n").encode()
        totals,detail=classify_detail(raw,True,{self.G,h},Counter({self.G:1,h:1}))
        self.assertEqual(totals,{"root_meta_identity":1,"unclassified_ascii_mention":1})
        self.assertEqual(detail,{(self.G,"root_meta_identity"):1,(h,"unclassified_ascii_mention"):1})

def main():
    p=argparse.ArgumentParser()
    for n in ("project","handoff","out"):p.add_argument("--"+n,type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--scope",type=Path)
    mode.add_argument("--config",type=Path)
    p.add_argument("--w1",type=Path);p.add_argument("--b02",type=Path)
    p.add_argument("--run",required=True);p.add_argument("--source-run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_FULL_ARRAY_CONSUMER_CENSUS",phase="start",production=False,unity=False,device=False,XAPK=False,
        original_identifiers_exported=False,transfer_admitted=False,binary_semantic_references_verified=False,runtime_string_paths_verified=False)
    try:
        with (a.out.parent/"gt-full-array-consumers-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception:pass
    stage.write(a.out,(json.dumps(out,sort_keys=True,indent=2)+"\n").encode())
    print("GT_FULL_ARRAY_CONSUMERS "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"]=="OBSERVED_FULL_ARRAY_CONSUMER_CENSUS" else 2
if __name__=="__main__":raise SystemExit(main())

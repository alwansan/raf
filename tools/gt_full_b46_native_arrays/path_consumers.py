"""Private, bounded literal-path candidate census; not semantic runtime closure.

Scan a committed disposable Assets inventory, not original source or a Player.
Do not publish any paths, names, contents, GUIDs, or per-file data.
Candidate counts can overlap (full path and basename, multiple encodings).
"""
import hashlib,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_full_b46_native_arrays import transfer_plan as plan
from tools.gt_full_b46_source_correction import audit as full

CHUNK=2*1024**2
MAX_PATTERN=4096
MAX_TOTAL=24*1024**3
ENCODINGS=("utf-8","utf-16-le","utf-16-be")

def patterns(owners):
    """Index exact original full/relative paths, basenames and Resources keys."""
    plan.need(len(owners)==plan.N,"path_owner_count")
    rows=defaultdict(set)
    seen=set()
    for g,meta in sorted(owners.items()):
        p=plan.path(meta)
        plan.need(p.name.endswith(".png.meta") and meta not in seen,"path_owner")
        seen.add(meta)
        rel=meta[:-5]
        q=PurePosixPath(rel)
        variants={("full_path",rel),("relative_path","/".join(q.parts[1:])),("basename",q.name)}
        for i,part in enumerate(q.parts[:-1]):
            if part=="Resources":
                key="/".join(q.parts[i+1:])
                variants.add(("resources_key",key[:-4]))
        for category,s in variants:
            plan.need(bool(s) and "\x00" not in s,"empty_path_pattern")
            for sep in ("/","\\"):
                value=s.replace("/",sep)
                for encoding in ENCODINGS:
                    b=value.encode(encoding)
                    plan.need(0<len(b)<=MAX_PATTERN,"path_pattern_bound")
                    # Exact case-sensitive Unicode; additionally ASCII-only case fold.
                    rows[(b.lower(),encoding,category)].add(rel)
    plan.need(0<len(rows)<=plan.N*4*2*3,"path_pattern_population")
    return rows

def scan_file(p,pin,compiled,owners,chunk=CHUNK):
    plan.need(type(chunk) is int and chunk>0,"chunk")
    width=max(len(k[0]) for k in compiled)
    carry=b"";digest=hashlib.sha256();total=0
    counts=Counter();targets=set()
    stream,size=pixels.regular_open(p)
    plan.need(size==pin[0],"path_scan_size")
    def consume(data,limit):
        # bytes.lower folds ASCII only. Non-ASCII case variants are not covered.
        data=data.lower()
        for (needle,encoding,category),rels in compiled.items():
            cursor=0
            while True:
                i=data.find(needle,cursor)
                if i<0 or i>=limit:break
                # An ambiguous basename/key is not evidence of which owner was used.
                kind="self_only" if rels<=owners else "other_or_ambiguous"
                counts[(category,encoding,kind)]+=1
                targets.update(rels-owners)
                cursor=i+1
    with stream:
        while True:
            b=stream.read(chunk)
            if not b:break
            total+=len(b);digest.update(b)
            data=carry+b;limit=max(0,len(data)-width+1)
            consume(data,limit);carry=data[limit:]
    consume(carry,len(carry))
    plan.need(total==pin[0] and digest.hexdigest()==pin[1],"path_scan_digest")
    return counts,targets

def scan(project,inventory,owners):
    """All rows rehashed; exact literal candidates only, not inferred references."""
    compiled=patterns(owners)
    files,dirs=inventory
    plan.need(len(files)<=250000 and sum(p[0] for p in files.values())<=MAX_TOTAL,"path_scan_budget")
    plan.need(full.inventory(project)==inventory,"path_scan_before")
    old_paths={p[:-5] for p in owners.values()}
    plan.need(all(p in files and p+".meta" in files for p in old_paths),"path_owner_missing")
    totals=Counter();matched_files=0;outside_files=0;affected=set();bytes_read=0
    for rel,pin in sorted(files.items()):
        p=project/plan.path(rel)
        own={x for x in old_paths if rel in (x,x+".meta")}
        counts,targets=scan_file(p,pin,compiled,own)
        bytes_read+=pin[0]
        if counts:matched_files+=1
        if targets:outside_files+=1;affected.update(targets)
        totals.update(counts)
    plan.need(full.inventory(project)==inventory,"path_scan_after")
    return dict(files_rehashed=len(files),bytes_rehashed=bytes_read,files_with_literal_candidates=matched_files,
        files_with_other_or_ambiguous_candidates=outside_files,possible_affected_owners=len(affected),
        candidate_counts={":".join(k):v for k,v in sorted(totals.items())},
        ambiguous_pattern_count=sum(len(v)>1 for v in compiled.values()),
        literal_candidate_scan_only=True,overlapping_counts=True,runtime_string_paths_verified=False,
        binary_semantic_references_verified=False,export_unchanged=True)

class Controls(unittest.TestCase):
    def owners(self):
        return {f"{i:032x}":f"Assets/Tex/Array{i}.png.meta" for i in range(1,10)}
    def read(self,content,compiled,own=set(),chunk=7):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"file";p.write_bytes(content)
            return scan_file(p,[len(content),hashlib.sha256(content).hexdigest()],compiled,own,chunk)
    def test_full_and_relative_path(self):
        c,t=self.read(b"xAssets/Tex/Array1.png",patterns(self.owners()))
        self.assertEqual(c[("full_path","utf-8","other_or_ambiguous")],1)
        self.assertEqual(c[("relative_path","utf-8","other_or_ambiguous")],1)
        self.assertEqual(len(t),1)
    def test_ascii_case_and_separator(self):
        c,t=self.read(b"ASSETS\\TEX\\ARRAY1.PNG",patterns(self.owners()))
        self.assertEqual(c[("full_path","utf-8","other_or_ambiguous")],1)
    def test_utf16_encodings(self):
        for e in ("utf-16-le","utf-16-be"):
            c,t=self.read(("Assets/Tex/Array1.png").encode(e),patterns(self.owners()),chunk=3)
            self.assertEqual(c[("full_path",e,"other_or_ambiguous")],1)
    def test_repeated_boundary_matches(self):
        c,t=self.read(b"Array1.pngArray1.png",patterns(self.owners()),chunk=1)
        self.assertEqual(c[("basename","utf-8","other_or_ambiguous")],2)
    def test_self_owner(self):
        c,t=self.read(b"Array1.png",patterns(self.owners()),{"Assets/Tex/Array1.png"})
        self.assertEqual(c[("basename","utf-8","self_only")],1);self.assertFalse(t)
    def test_ambiguous_basename(self):
        o=self.owners();o[f"{2:032x}"]="Assets/Other/Array1.png.meta"
        c,t=self.read(b"Array1.png",patterns(o),{"Assets/Tex/Array1.png"})
        self.assertEqual(c[("basename","utf-8","other_or_ambiguous")],1)
        self.assertEqual(t,{"Assets/Other/Array1.png"})
    def test_resources_key(self):
        o=self.owners();o[f"{1:032x}"]="Assets/Resources/A/Array1.png.meta"
        c,t=self.read(b"A/Array1",patterns(o))
        self.assertEqual(c[("resources_key","utf-8","other_or_ambiguous")],1)
    def test_no_guess_stem_outside_resources(self):
        c,t=self.read(b"Array1",patterns(self.owners()))
        self.assertFalse(c);self.assertFalse(t)
    def test_duplicate_owner_rejected(self):
        o=self.owners();o[f"{2:032x}"]=o[f"{1:032x}"]
        with self.assertRaisesRegex(ValueError,"path_owner"):patterns(o)
    def test_digest_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"f";p.write_bytes(b"x")
            with self.assertRaisesRegex(ValueError,"path_scan_digest"):
                scan_file(p,[1,"0"*64],patterns(self.owners()),set())

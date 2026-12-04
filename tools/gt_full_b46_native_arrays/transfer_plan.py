"""Private nine-array transfer *planning* only; no filesystem edits or admission.

The known exact consumer census covers 28 Material slots and 9 PNG root owners.
Binary/runtime/path-string closure is still separate. This pure planning gate
never chooses an unobserved PPtr kind or claims that binary assets pass B46.
"""
from collections import Counter,defaultdict
from pathlib import PurePosixPath
import re
import unicodedata
import unittest

N=9
SLOTS=28
FID=18700000
HEX=re.compile(r"[0-9a-f]{64}\Z")
GUID=re.compile(r"[0-9a-f]{32}\Z")

def need(ok,code):
    if not ok:raise ValueError(code)

def path(value):
    need(type(value) is str and value.startswith("Assets/") and "\\" not in value
         and "\x00" not in value and all(p not in ("",".","..") for p in value.split("/")),"transfer_path")
    return PurePosixPath(value)

def folded(value):
    return unicodedata.normalize("NFC",value).casefold()

def pin(value,limit=None):
    need(type(value) in (list,tuple) and len(value)==2 and type(value[0]) is int
         and value[0]>0 and (limit is None or value[0]<=limit)
         and type(value[1]) is str and HEX.fullmatch(value[1]) is not None,"transfer_pin")
    return list(value)

def plan_paths(owners,files,dirs):
    """Require one exact PNG/meta pair per GUID and a vacant sibling native path."""
    need(type(owners) is dict and len(owners)==N and all(type(g) is str and GUID.fullmatch(g) for g in owners),"transfer_guids")
    need(type(files) is dict and type(dirs) in (list,tuple,set),"transfer_inventory")
    need(not set(files)&set(dirs),"transfer_inventory_overlap")
    index=defaultdict(set)
    for name in set(files)|set(dirs):
        path(name);index[folded(name)].add(name)
    rows=[];source=set();destination=set();destination_folded=set()
    for g,owner in sorted(owners.items()):
        p=path(owner)
        need(p.name.lower().endswith(".png.meta") and p.name.endswith(".meta"),"transfer_png_owner")
        image=str(p.with_name(p.name[:-5]))
        meta=str(p)
        native=str(PurePosixPath(image).with_suffix(".asset"))
        newmeta=native+".meta"
        need(image in files and meta in files,"transfer_source_absent")
        need(index[folded(image)]=={image} and index[folded(meta)]=={meta},"transfer_source_alias")
        need(not {image,meta}&source,"transfer_source_alias")
        source.update((image,meta))
        for parent in PurePosixPath(image).parents:
            n=str(parent)
            if n in ("Assets","."):continue
            need(n in dirs and index[folded(n)]=={n},"transfer_parent_alias")
        for target in (native,newmeta):
            k=folded(target)
            need(not index[k] and k not in destination_folded,"transfer_destination_collision")
            destination.add(target);destination_folded.add(k)
        rows.append(dict(guid=g,old_asset=image,old_meta=meta,new_asset=native,new_meta=newmeta,
                         old_asset_pin=pin(files[image]),old_meta_pin=pin(files[meta],1024*1024)))
    need(len(source)==len(destination)==2*N,"transfer_path_population")
    return rows

def selected_slots(refs,guids):
    """Retain exact original serialized pointer kinds, not only GUID counts."""
    need(len(guids)==N and len(set(guids))==N and all(type(g) is str and GUID.fullmatch(g) for g in guids),"transfer_guids")
    targets=set(guids);seen=set();by_guid=Counter();by_kind=Counter();rows=[]
    for ptr,locations in refs.items():
        need(type(ptr) is tuple and len(ptr)==3,"transfer_pointer_shape")
        fid,g,kind=ptr
        if g not in targets:continue
        need(type(fid) is int and fid==FID and type(kind) is int and kind in (2,3),"transfer_pointer_type")
        need(type(locations) in (list,tuple) and len(locations)>0,"transfer_pointer_locations")
        for location in locations:
            need(type(location) in (tuple,list) and len(location)==3,"transfer_slot_shape")
            rel,doc,slot=location
            need(path(rel).suffix.lower()==".mat" and type(doc) is int and doc>=0
                 and type(slot) is int and slot>=0,"transfer_slot_identity")
            key=(rel,doc,slot)
            need(key not in seen,"transfer_slot_duplicate");seen.add(key)
            rows.append((rel,doc,slot,fid,g,kind));by_guid[g]+=1;by_kind[kind]+=1
    need(len(rows)==SLOTS and set(by_guid)==targets and all(n>0 for n in by_guid.values()),"transfer_slot_population")
    return sorted(rows),dict(by_kind)

def expected_inventory(files,dirs,plan,saved_pins):
    """Exact 18-for-18 predicted path delta, with no other edits authorized.

    saved_pins must be obtained only from a future independently verified
    same-run native binary and meta, not a published aggregate receipt.
    """
    owners={r["guid"]:r["old_meta"] for r in plan}
    need(len(plan)==N and plan_paths(owners,files,dirs)==plan,"transfer_plan_drift")
    need(type(saved_pins) is dict and set(saved_pins)==set(owners),"transfer_saved_scope")
    expected=dict(files)
    for r in plan:
        pins=saved_pins[r["guid"]]
        need(type(pins) is dict and set(pins)=={"asset","meta"},"transfer_saved_pin_shape")
        expected.pop(r["old_asset"]);expected.pop(r["old_meta"])
        expected[r["new_asset"]]=pin(pins["asset"],128*1024*1024)
        expected[r["new_meta"]]=pin(pins["meta"],1024*1024)
    need(len(expected)==len(files) and len(set(files)-set(expected))==2*N
         and len(set(expected)-set(files))==2*N,"transfer_inventory_delta")
    return expected

class Controls(unittest.TestCase):
    def setUp(self):
        self.guids=[format(i,"032x") for i in range(1,10)]
        self.owners={g:f"Assets/Tex/a{i}.png.meta" for i,g in enumerate(self.guids)}
        self.files={"Assets/Tex.meta":[32,"a"*64],"Assets/keep.mat":[12,"b"*64]}
        for owner in self.owners.values():
            self.files[owner]=[20,"c"*64];self.files[owner[:-5]]=[100,"d"*64]
        self.dirs=["Assets/Tex"]
        self.saved={g:{"asset":[512,"e"*64],"meta":[80,"f"*64]} for g in self.guids}
        self.refs={(FID,g,3 if i%2 else 2):[("Assets/keep.mat",i,j) for j in range(4 if i==0 else 3)]
                   for i,g in enumerate(self.guids)}
    def paths(self):return plan_paths(self.owners,self.files,self.dirs)
    def test_exact_inventory_delta(self):
        plan=self.paths();after=expected_inventory(self.files,self.dirs,plan,self.saved)
        self.assertEqual(len(after),len(self.files))
        self.assertEqual(after["Assets/keep.mat"],self.files["Assets/keep.mat"])
        self.assertEqual(len(set(self.files)-set(after)),18)
        self.assertEqual(len(set(after)-set(self.files)),18)
        self.assertEqual(after["Assets/Tex/a0.asset"],[512,"e"*64])
    def test_destination_file_collision(self):
        self.files["Assets/Tex/a0.asset"]=[12,"a"*64]
        with self.assertRaisesRegex(ValueError,"transfer_destination_collision"):self.paths()
    def test_destination_casefold_meta_collision(self):
        self.files["Assets/Tex/A0.ASSET.META"]=[12,"a"*64]
        with self.assertRaisesRegex(ValueError,"transfer_destination_collision"):self.paths()
    def test_destination_directory_collision(self):
        self.dirs.append("Assets/Tex/a0.asset")
        with self.assertRaisesRegex(ValueError,"transfer_destination_collision"):self.paths()
    def test_source_missing(self):
        del self.files["Assets/Tex/a0.png"]
        with self.assertRaisesRegex(ValueError,"transfer_source_absent"):self.paths()
    def test_source_alias(self):
        self.files["Assets/Tex/A0.PNG"]=[12,"a"*64]
        with self.assertRaisesRegex(ValueError,"transfer_source_alias"):self.paths()
    def test_parent_alias(self):
        self.dirs.append("Assets/TEX")
        with self.assertRaisesRegex(ValueError,"transfer_parent_alias"):self.paths()
    def test_traversal(self):
        self.owners[self.guids[0]]="Assets/../outside.png.meta"
        with self.assertRaisesRegex(ValueError,"transfer_path"):self.paths()
    def test_plan_drift(self):
        plan=self.paths();self.files["Assets/Tex/a0.png"]=[101,"d"*64]
        with self.assertRaisesRegex(ValueError,"transfer_plan_drift"):
            expected_inventory(self.files,self.dirs,plan,self.saved)
    def test_saved_scope_drift(self):
        plan=self.paths();del self.saved[self.guids[0]]
        with self.assertRaisesRegex(ValueError,"transfer_saved_scope"):
            expected_inventory(self.files,self.dirs,plan,self.saved)
    def test_saved_binary_bound(self):
        plan=self.paths();self.saved[self.guids[0]]["asset"]=[128*1024*1024+1,"e"*64]
        with self.assertRaisesRegex(ValueError,"transfer_pin"):
            expected_inventory(self.files,self.dirs,plan,self.saved)
    def test_exact_pointer_kinds(self):
        rows,kinds=selected_slots(self.refs,self.guids)
        self.assertEqual(len(rows),28)
        self.assertEqual(kinds,{2:16,3:12})
    def test_wrong_pointer_type(self):
        self.refs[(2800000,self.guids[0],3)]=[("Assets/keep.mat",99,0)]
        with self.assertRaisesRegex(ValueError,"transfer_pointer_type"):selected_slots(self.refs,self.guids)
    def test_duplicate_slot(self):
        self.refs[(FID,self.guids[1],3)][0]=("Assets/keep.mat",0,0)
        with self.assertRaisesRegex(ValueError,"transfer_slot_duplicate"):selected_slots(self.refs,self.guids)
    def test_missing_slot(self):
        self.refs[(FID,self.guids[0],2)].pop()
        with self.assertRaisesRegex(ValueError,"transfer_slot_population"):selected_slots(self.refs,self.guids)

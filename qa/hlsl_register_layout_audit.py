"""Bounded private HLSL cbuffer register-lane census for recovered ShaderLab.
No compiler emulation, shader edits, original identifiers or offsets in output.
Recognize explicit packoffset and ordinary 32-bit scalar/vector/matrix/struct
packing. Classify payload vs reserved footprints separately, retain unknowns.
The diagnostic is not a substitute for Unity/DXC error attribution or validation.
"""
import collections
import json
from pathlib import Path
import re
import sys
import unittest

IDENT=r"[A-Za-z_]\w*"
COMMENT=re.compile(r"//[^\n]*|/\*[\s\S]*?\*/")
BLOCK=re.compile(r"\b(?P<kind>cbuffer|struct)\s+(?P<name>"+IDENT+r")\s*(?P<binding>:\s*register\s*\(\s*b\d+(?:\s*,\s*space\d+)?\s*\))?\s*\{(?P<body>[^{}]*)\}\s*;")
FIELD=re.compile(r"\s*(?:(?P<major>row_major|column_major)\s+)?(?P<type>"+IDENT+r")\s+(?P<name>"+IDENT+r")\s*(?:\[\s*(?P<count>\d+)\s*\])?\s*(?::\s*packoffset\s*\(\s*c(?P<reg>\d+)(?:\s*\.\s*(?P<component>[xyzw]))?\s*\))?\s*")
NUMERIC=re.compile(r"(?:float|int|uint|bool)([1-4])?(?:x([1-4]))?")
PADDING=re.compile(r"(?:raft921_cb\d+|gt_(?:vs_|fs_)?[A-Za-z_]\w*|gt_struct)_pad\d+")
REGISTER=re.compile(r"\bregister\s*\(\s*([bstu])(\d+)(?:\s*,\s*space(\d+))?\s*\)")
MAX_LANES=16384
MAX_FIELDS=1024
MAX_BLOCKS=128

def need(ok,code):
    if not ok:raise ValueError(code)
def align(n):return (n+3)//4*4
def parse(body):
    parts=body.split(";")
    need(not parts[-1].strip() and len(parts)<=MAX_FIELDS+1,"unbounded_or_unterminated")
    return [FIELD.fullmatch(x) for x in parts[:-1] if x.strip()]
def primitive(row,structs):
    """Return (occupied payload lanes, conservative full reserved span, kind)."""
    typ=row["type"];major=row["major"];num=NUMERIC.fullmatch(typ)
    if num:
        a=int(num[1] or 1);b=int(num[2] or 0)
        if b:
            vectors,components=(a,b) if major=="row_major" else (b,a)
            live={4*i+j for i in range(vectors) for j in range(components)}
            span=vectors*4;kind="matrix"
        else:
            if major:return None
            live=set(range(a));span=a;kind="scalar_vector"
    elif typ in structs and not major:
        live,span=structs[typ];kind="struct"
    else:return None
    if row["count"] is not None:
        n=int(row["count"])
        if not 1<=n<=1024 or align(span)*n>MAX_LANES:return None
        stride=align(span);live={i*stride+j for i in range(n) for j in live};span=stride*n
        kind="array_"+kind
    return live,span,kind
def struct_layout(body,known):
    try:rows=parse(body)
    except ValueError:return None
    if not rows or any(x is None or x["reg"] is not None for x in rows):return None
    offset=0;live=set();names=set()
    for row in rows:
        if row["name"] in names:return None
        names.add(row["name"])
        p=primitive(row,known)
        if p is None:return None
        active,size,kind=p
        if kind!="scalar_vector" or offset%4+size>4:offset=align(offset)
        if offset+size>MAX_LANES:return None
        live.update(offset+x for x in active);offset+=size
    return live,align(offset)
def audit(source):
    need(type(source) is str and 0<len(source.encode())<=4*1024*1024,"input_size")
    source=COMMENT.sub(lambda m:" "+"\n"*m[0].count("\n"),source)
    # This is a single unpreprocessed composer body; if conditionals exist,
    # do not conflate mutually exclusive declarations.
    conditional=bool(re.search(r"(?m)^\s*#\s*(?:if|ifdef|ifndef|elif|else|endif)\b",source))
    blocks=list(BLOCK.finditer(source));need(len(blocks)<=MAX_BLOCKS,"block_count")
    structs={};all_structs=[b for b in blocks if b["kind"]=="struct"]
    pending={b["name"]:b["body"] for b in all_structs}
    duplicate_structs=len(all_structs)-len(pending)
    for _ in range(len(pending)+1):
        before=len(pending)
        for k,v in list(pending.items()):
            p=struct_layout(v,structs)
            if p is not None:structs[k]=p;del pending[k]
        if len(pending)==before:break
    cb=[b for b in blocks if b["kind"]=="cbuffer"]
    r=collections.Counter(cbuffers=len(cb),cbuffer_headers=len(re.findall(r"\bcbuffer\s+"+IDENT,source)),
        structs=len(all_structs),unresolved_structs=len(pending),duplicate_struct_names=duplicate_structs,
        explicit_members=0,implicit_members=0,unknown_members=0,malformed_buffers=0,duplicate_member_names=0,
        synthetic_padding_members=0,synthetic_padding_body_references=0,
        known_footprints=0,misaligned_members=0,overlapping_pairs=0,payload_overlap_pairs=0,reserved_only_overlap_pairs=0,
        padding_involved_pairs=0,source_source_pairs=0,duplicate_start_pairs=0,overlap_lane_occurrences=0,
        cross_buffer_member_name_collisions=0,explicit_register_collisions=0,cbuffers_with_overlap=0)
    by_type=collections.Counter();pair_types=collections.Counter();members=collections.defaultdict(set);total_lanes=0
    # Strip declaration regions to count lexical references separately.
    body=BLOCK.sub("",source)
    for ordinal,b in enumerate(cb):
        try:rows=parse(b["body"])
        except ValueError:r["malformed_buffers"]+=1;continue
        footprints=[];names=set();bad=False
        for row in rows:
            if row is None:r["unknown_members"]+=1;continue
            name=row["name"];members[name].add(ordinal)
            if name in names:r["duplicate_member_names"]+=1
            names.add(name);pad=bool(PADDING.fullmatch(name))
            if pad:
                r["synthetic_padding_members"]+=1
                r["synthetic_padding_body_references"]+=len(re.findall(r"\b"+re.escape(name)+r"\b",body))
            if row["reg"] is None:r["implicit_members"]+=1;continue
            r["explicit_members"]+=1;p=primitive(row,structs)
            if p is None:r["unknown_members"]+=1;continue
            active,size,kind=p;start=4*int(row["reg"])+"xyzw".index(row["component"] or "x")
            if (kind=="scalar_vector" and start%4+size>4) or (kind!="scalar_vector" and start%4):r["misaligned_members"]+=1
            if not 0<=start<start+size<=MAX_LANES:r["unknown_members"]+=1;continue
            total_lanes+=size;need(total_lanes<=262144,"bounded_footprint_population")
            r["known_footprints"]+=1;by_type[kind]+=1
            occupied=set(range(start,start+size));payload={start+x for x in active}
            for prev_start,prev_occ,prev_payload,prev_pad,prev_kind in footprints:
                overlap=occupied&prev_occ
                if not overlap:continue
                bad=True;r["overlapping_pairs"]+=1;r["overlap_lane_occurrences"]+=len(overlap)
                r["duplicate_start_pairs"]+=start==prev_start
                r["padding_involved_pairs"]+=pad or prev_pad;r["source_source_pairs"]+=not(pad or prev_pad)
                r["payload_overlap_pairs"]+=bool(payload&prev_payload)
                r["reserved_only_overlap_pairs"]+=not(payload&prev_payload)
                pair_types["+".join(sorted((kind,prev_kind)))]+=1
            footprints.append((start,occupied,payload,pad,kind))
        r["cbuffers_with_overlap"]+=bad
    r["cross_buffer_member_name_collisions"]=sum(len(v)-1 for v in members.values() if len(v)>1)
    # HLSL namespaces are separate per register class and space. This lexical
    # census does not claim compiler aliasing across descriptor classes.
    regs=collections.Counter((k,int(n),int(s or 0)) for k,n,s in REGISTER.findall(source))
    r["explicit_register_collisions"]=sum(v*(v-1)//2 for v in regs.values())
    complete=(not conditional and r["cbuffer_headers"]==r["cbuffers"] and not any(r[k] for k in (
        "unresolved_structs","duplicate_struct_names","implicit_members","unknown_members","malformed_buffers")))
    return dict(schema="RAFT_HLSL_REGISTER_LAYOUT_CENSUS_V1",counts=dict(r),known_footprint_kinds=dict(by_type),
        overlap_pair_kinds=dict(pair_types),conditional_declarations_possible=conditional,explicit_layout_census_complete=complete,
        compiler_error_attribution_verified=False,synthetic_padding_safe_to_remove=False,stage_runtime_binding_verified=False,
        shader_modified=False,production=False,game=False)

class Controls(unittest.TestCase):
    def test_disjoint(self):
        q=audit("cbuffer A {float3 a : packoffset(c0.x); float b : packoffset(c0.w); float4 c : packoffset(c1);};")
        self.assertTrue(q["explicit_layout_census_complete"]);self.assertEqual(q["counts"]["overlapping_pairs"],0)
    def test_padding_reserved(self):
        q=audit("cbuffer A {float2 a[2] : packoffset(c0);float raft921_cb0_pad2 : packoffset(c0.z);}; float f(){return raft921_cb0_pad2;}")
        c=q["counts"];self.assertEqual((c["overlapping_pairs"],c["payload_overlap_pairs"],c["reserved_only_overlap_pairs"],c["padding_involved_pairs"],c["synthetic_padding_body_references"]),(1,0,1,1,1))
        self.assertFalse(q["synthetic_padding_safe_to_remove"])
    def test_payload(self):
        c=audit("cbuffer A {float4 a:packoffset(c0);float2 b:packoffset(c0.z);};")["counts"]
        self.assertEqual((c["payload_overlap_pairs"],c["source_source_pairs"],c["overlap_lane_occurrences"]),(1,1,2))
    def test_struct_matrix(self):
        q=audit("struct S {float3 p;float x;float2 a[2];};cbuffer A {S s:packoffset(c0);column_major float4x4 M:packoffset(c3);float x:packoffset(c6.w);};")
        self.assertTrue(q["explicit_layout_census_complete"]);self.assertEqual(q["counts"]["payload_overlap_pairs"],1)
        self.assertEqual(q["known_footprint_kinds"],{"struct":1,"matrix":1,"scalar_vector":1})
    def test_unknown(self):
        q=audit("cbuffer A {half x:packoffset(c0);float y;};")
        self.assertFalse(q["explicit_layout_census_complete"]);self.assertEqual(q["counts"]["unknown_members"],1)
        q=audit("#if A\ncbuffer A {float a:packoffset(c0);};\n#endif")
        self.assertFalse(q["explicit_layout_census_complete"])
    def test_register_classes(self):
        q=audit("Texture2D a:register(t0);SamplerState b:register(s0);Texture2D c:register(t0,space1);Texture2D d:register(t0);")
        self.assertEqual(q["counts"]["explicit_register_collisions"],1)
    def test_comments_no_leak(self):
        text="/* cbuffer PRIVATE {float a:packoffset(c0);}; */ cbuffer SECRET {float4 a:packoffset(c0);float4 b:packoffset(c0);};"
        q=audit(text);self.assertEqual(q["counts"]["cbuffers"],1);self.assertEqual(q["counts"]["duplicate_start_pairs"],1)
        self.assertNotIn("SECRET",json.dumps(q));self.assertNotIn("PRIVATE",json.dumps(q))
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==2:
        try:
            p=Path(sys.argv[1]);need(p.is_file() and 0<p.stat().st_size<=4*1024*1024,"file")
            print("HLSL_REGISTER_LAYOUT_CENSUS "+json.dumps(audit(p.read_text()),sort_keys=True))
        except (ValueError,TypeError,OverflowError,OSError,UnicodeError):
            print("HLSL_REGISTER_LAYOUT_REJECTED");sys.exit(1)
    else:raise SystemExit("expected --self-test or private combined HLSL path")

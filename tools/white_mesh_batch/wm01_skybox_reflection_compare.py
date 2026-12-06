"""Source-free oracle for a future same-run default-vs-serialized cube comparison.

This module consumes private float32 capture buffers, never original assets.
Coordinates are fixed (+X,-X,+Y,-Y,+Z,-Z), then explicit integer LOD 0..7.
No orientation search, best permutation, signedness inference or payload claim.
Caller must independently admit guest, source, exact mode readbacks, sampler,
direct reference capture and transport. This module does not perform those steps.
"""
import math
import struct
import unittest

MIPS=8
FACES=6
N=FACES*MIPS
FIELDS=("raw0","raw1","hdr0","hdr1","decoded0","decoded1")
LABELS=("custom_reference","authored_sky_a","authored_sky_b","source_sky","authored_sky_a_rollback","custom_reference_rollback")

def need(ok):
    if not ok:raise ValueError("skybox_reflection_comparison_contract")

def values(raw):
    need(type(raw) is bytes and len(raw)==N*16)
    return tuple(struct.iter_unpack("<4f",raw))

def finite(v):
    return all(math.isfinite(x) for x in v)

def close(a,b):
    return finite(a) and finite(b) and all(abs(x-y)<=max(1e-6,abs(y)*1e-5) for x,y in zip(a,b,strict=True))

def equal(a,b):
    return finite(a) and finite(b) and a==b

def counts(a,b):
    """Only same-coordinate comparisons; exclude nonfinite samples."""
    av,bv=values(a),values(b)
    exact=[equal(x,y) for x,y in zip(av,bv,strict=True)]
    tolerance=[close(x,y) for x,y in zip(av,bv,strict=True)]
    bit_exact=[exact[i] and a[i*16:(i+1)*16]==b[i*16:(i+1)*16] for i in range(N)]
    return dict(samples=N,finite_left=sum(map(finite,av)),finite_right=sum(map(finite,bv)),
        exact=sum(exact),bit_exact=sum(bit_exact),within_tolerance=sum(tolerance),
        exact_by_face=[sum(exact[f*MIPS:(f+1)*MIPS]) for f in range(FACES)],
        exact_by_lod=[sum(exact[f*MIPS+m] for f in range(FACES)) for m in range(MIPS)],
        finite_changed=sum(finite(x) and finite(y) and x!=y for x,y in zip(av,bv,strict=True)),
        left_distinct_finite=len({x for x in av if finite(x)}),
        right_distinct_finite=len({x for x in bv if finite(x)}))

def authored_control():
    # Exactly representable, coordinate-distinct raster labels.
    return b"".join(struct.pack("<4f",1+i/64,.5,2,1) for i in range(N))

def capture_pair(pair):
    need(type(pair) in (tuple,list) and len(pair)==2)
    for raw in pair:values(raw)
    return pair[0],pair[0]==pair[1]

def observe(contexts,direct_reference):
    """Each field contains two independently captured private buffers.

    The direct reference samples the authenticated candidate Cubemap in the
    same guest with the same coordinate/sampler/LOD policy as the engine slots.
    Its provenance is checked by the caller, not inferred from matching pixels.
    A/B authored response and rollback discriminate stale generated reflection.
    """
    need(tuple(contexts)==LABELS)
    ref,ref_repeat=capture_pair(direct_reference)
    out={};repeats={}
    for label in LABELS:
        row=contexts[label]
        need(set(row)==set(FIELDS)|{"control"})
        ctrl,ctrl_repeat=capture_pair(row["control"])
        need(ctrl_repeat and ctrl==authored_control())
        out[label]={};repeats[label]={}
        for field in FIELDS:
            out[label][field],repeats[label][field]=capture_pair(row[field])
    a=out["custom_reference"];a2=out["custom_reference_rollback"]
    sa=out["authored_sky_a"];sb=out["authored_sky_b"];sa2=out["authored_sky_a_rollback"]
    s=out["source_sky"]
    custom_direct={k:counts(a[k],ref) for k in ("raw0","raw1")}
    custom_rollback={k:counts(a2[k],a[k]) for k in FIELDS}
    authored_contrast={k:counts(sb[k],sa[k]) for k in FIELDS}
    authored_rollback={k:counts(sa2[k],sa[k]) for k in FIELDS}
    source_reference={k:counts(s[k],a[k]) for k in FIELDS}
    finite_all=all(all(finite(v) for v in values(b)) for row in out.values() for b in row.values()) and all(finite(v) for v in values(ref))
    repeats_all=ref_repeat and all(all(row.values()) for row in repeats.values())
    direct_exact=all(x["bit_exact"]==N for x in custom_direct.values())
    custom_rollback_exact=all(x["bit_exact"]==N for x in custom_rollback.values())
    authored_rollback_exact=all(x["bit_exact"]==N for x in authored_rollback.values())
    slots_respond={k:authored_contrast[k]["finite_changed"]==N for k in ("raw0","raw1","decoded0","decoded1")}
    # A matching uniform/unchanged result does not establish generated
    # reflection responsiveness. No generic pass from matching black cubes.
    responsive=all(slots_respond.values()) and authored_rollback_exact
    reference_distinct=len({v for v in values(ref) if finite(v)})
    admissible=finite_all and repeats_all and direct_exact and custom_rollback_exact and responsive and reference_distinct>1
    return dict(samples_per_field=N,authored_raster_control_exact=True,finite_all=finite_all,repeats_all=repeats_all,
        reference_distinct_finite=reference_distinct,custom_direct_exact=direct_exact,custom_rollback_exact=custom_rollback_exact,
        authored_generated_slots_respond=slots_respond,authored_generated_rollback_exact=authored_rollback_exact,
        same_run_comparison_controls_admitted=admissible,
        custom_direct=custom_direct,custom_rollback=custom_rollback,authored_contrast=authored_contrast,
        authored_rollback=authored_rollback,source_reference=source_reference,
        raw_samples_bit_exact=admissible and all(source_reference[k]["bit_exact"]==N for k in ("raw0","raw1")),
        decoded_samples_bit_exact=admissible and all(source_reference[k]["bit_exact"]==N for k in ("decoded0","decoded1")),
        all_texels_equivalence_verified=False,original_face_order_verified=False,original_signedness_verified=False,
        original_skybox_render_equivalence_verified=False,original_generated_reflection_equivalence_verified=False,
        game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self):
        ref=authored_control()
        a=struct.pack("<4f",.25,.5,.125,1)*N
        b=struct.pack("<4f",.75,.125,.5,1)*N
        hdr=struct.pack("<4f",1,1,0,0)*N
        rows={}
        for label in LABELS:
            sample=a if label in ("authored_sky_a","authored_sky_a_rollback") else b if label=="authored_sky_b" else ref
            row={k:(sample,sample) if not k.startswith("hdr") else (hdr,hdr) for k in FIELDS}
            row["control"]=(ref,ref);rows[label]=row
        return rows,(ref,ref)
    def test_admitted_exact_same_coordinates(self):
        r,d=self.fixture();q=observe(r,d)
        self.assertTrue(q["same_run_comparison_controls_admitted"])
        self.assertTrue(q["raw_samples_bit_exact"] and q["decoded_samples_bit_exact"])
        self.assertFalse(q["original_generated_reflection_equivalence_verified"])
    def test_stale_generated_control_rejected(self):
        r,d=self.fixture();r["authored_sky_b"]=dict(r["authored_sky_a"])
        q=observe(r,d);self.assertFalse(q["same_run_comparison_controls_admitted"])
        self.assertFalse(q["raw_samples_bit_exact"])
    def test_face_swap_not_equal(self):
        r,d=self.fixture();v=d[0];stride=MIPS*16;swapped=v[stride:2*stride]+v[:stride]+v[2*stride:]
        r["source_sky"]["raw0"]=(swapped,swapped)
        q=observe(r,d);self.assertTrue(q["same_run_comparison_controls_admitted"])
        self.assertFalse(q["raw_samples_bit_exact"])
        self.assertEqual(q["source_reference"]["raw0"]["exact_by_face"],[0,0,8,8,8,8])
    def test_nonfinite_or_unstable_not_admitted(self):
        r,d=self.fixture();v=struct.pack("<4f",math.nan,1,1,1)*N
        r["source_sky"]["raw0"]=(v,v);q=observe(r,d)
        self.assertFalse(q["finite_all"]);self.assertFalse(q["raw_samples_bit_exact"])
        r,d=self.fixture();r["source_sky"]["raw0"]=(d[0],bytes(N*16))
        self.assertFalse(observe(r,d)["repeats_all"])
    def test_invalid_size_and_raster(self):
        r,d=self.fixture();r["source_sky"]["control"]=(bytes(N*16),bytes(N*16))
        with self.assertRaises(ValueError):observe(r,d)
        with self.assertRaises(ValueError):counts(b"",d[0])

if __name__=="__main__":unittest.main()

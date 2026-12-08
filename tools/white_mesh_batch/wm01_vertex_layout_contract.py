"""WM01 bounded, source-free-testable vertex layout discriminator.

Static equivalence is NOT original serialization equality or Vulkan evidence.
Do not call it from the existing exact scene admission gate. Only a future
same-run observation of the actual Unity Mesh can corroborate this projection.
Raw vertex bytes, descriptor tables and hashes stay in private runner memory.
"""
import hashlib
import unittest

# Unity 2019+ VertexAttributeFormat ordinals, same widths used by the
# independent source position decoder. Unsupported layout is fail closed.
WIDTHS=(4,2,1,1,2,2,1,1,2,2,4,4)
MAX_BYTES=128*1024**2
MAX_VERTICES=4*1024**2
MAX_CHANNELS=14
MAX_STREAMS=4

def need(ok):
    if not ok:raise ValueError("unproved_vertex_layout")

def integer(v,lo,hi):
    return type(v) is int and lo<=v<=hi

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def projection(count,channels,raw):
    """Restrict to unambiguous, tightly packed, modern Unity vertex streams.

    Do not mask upper dimension bits or infer padding within streams.
    Empty descriptors are ignored only for this separate static projection,
    never for original serialized geometry equality.
    """
    need(integer(count,1,MAX_VERTICES))
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES)
    need(type(channels) is tuple and 1<=len(channels)<=MAX_CHANNELS)
    active=[];by_stream={}
    for semantic,row in enumerate(channels):
        need(type(row) is tuple and len(row)==4 and all(integer(x,0,255) for x in row))
        stream,offset,fmt,dim=row
        if dim==0:continue
        need(integer(stream,0,MAX_STREAMS-1) and integer(fmt,0,len(WIDTHS)-1) and integer(dim,1,4))
        width=WIDTHS[fmt]*dim
        active.append((semantic,stream,offset,fmt,dim))
        by_stream.setdefault(stream,[]).append((offset,width))
    need(active and active[0][0]==0 and active[0][3] in (0,1) and active[0][4]==3)
    need(set(by_stream)==set(range(len(by_stream))))
    streams=[];start=0
    for stream in range(len(by_stream)):
        stride=0
        for offset,width in sorted(by_stream[stream]):
            need(offset==stride)  # no overlapping, missing or inferred bytes
            stride+=width
        need(0<stride<=255)
        end=start+count*stride
        need(end<=len(raw))
        streams.append((stream,stride,end-start,digest(raw[start:end])))
        start=(end+15)&~15
    # Last stream may be stored with or without final alignment bytes.
    need(len(raw) in (end,start))
    return dict(vertex_count=count,channels=tuple(active),streams=tuple(streams))

def static_pair(count,expected,actual,expected_raw,actual_raw):
    """Prove the restricted layout, not the original descriptor table."""
    need(type(expected) is tuple and type(actual) is tuple and len(expected)==len(actual))
    need(type(expected_raw) is bytes and type(actual_raw) is bytes and expected_raw==actual_raw)
    a=projection(count,expected,expected_raw);b=projection(count,actual,actual_raw)
    need(a==b)
    return a,dict(static_active_layout_exact=True,raw_buffer_exact=True,
                  descriptor_tables_exact=expected==actual,
                  active_channels=len(a["channels"]),streams=len(a["streams"]),
                  active_stream_bytes=sum(x[2] for x in a["streams"]),
                  runtime_layout_verified=False,original_geometry_admitted=False)

def corroborate(private_projection,observation):
    """Compare an independent same-mesh API observation, not fabricated data.

    The caller must separately authenticate the actual Mesh pointer, source
    packet, scene/arm, Unity version and observation provenance. This helper
    only checks the reported channel offsets, formats, strides and stream
    lengths/digests; even success cannot claim Vulkan draws or admission.
    """
    need(type(private_projection) is dict and set(private_projection)=={"vertex_count","channels","streams"})
    need(type(observation) is dict and set(observation)==set(private_projection))
    need(integer(observation["vertex_count"],1,MAX_VERTICES))
    for field,width in (("channels",5),("streams",4)):
        rows=observation[field]
        need(type(rows) in (tuple,list) and len(rows)==len(private_projection[field]))
        need(all(type(x) in (tuple,list) and len(x)==width for x in rows))
        for row in rows:
            need(all(type(x) is int for x in row[:width if field=="channels" else width-1]))
            if field=="streams":
                need(type(row[-1]) is str and len(row[-1])==64 and all(x in "0123456789abcdef" for x in row[-1]))
        need(tuple(tuple(x) for x in rows)==private_projection[field])
    need(observation["vertex_count"]==private_projection["vertex_count"])
    return dict(reported_mesh_layout_exact=True,reported_active_channels=len(private_projection["channels"]),
                reported_streams=len(private_projection["streams"]),
                runtime_provenance_authenticated=False,vulkan_draw_verified=False,original_geometry_admitted=False)

class Controls(unittest.TestCase):
    def fixture(self):
        # 2 vertices, stream0 position+normal (24B), stream1 UV (8B).
        # The first stream ends on a 16B boundary.
        a=((0,0,0,3),(0,12,0,3),(1,99,255,0),(0,17,44,0),(1,0,0,2))
        b=(a[0],a[1],(0,0,0,0),a[3],a[4])
        return a,b,bytes(range(64))
    def test_inactive_descriptor_only(self):
        a,b,raw=self.fixture();p,q=static_pair(2,a,b,raw,raw)
        self.assertTrue(q["static_active_layout_exact"]);self.assertFalse(q["descriptor_tables_exact"])
        self.assertFalse(q["runtime_layout_verified"]);self.assertFalse(q["original_geometry_admitted"])
        self.assertEqual((q["active_channels"],q["streams"],q["active_stream_bytes"]),(3,2,64))
        self.assertEqual(p["streams"][1][3],digest(raw[48:64]))
    def test_active_descriptor_change_rejected(self):
        a,b,raw=self.fixture()
        for bad in (b[:-1]+((1,0,4,2),),b[:-1]+((1,0,0,1),),b[:2]+((0,24,0,1),)+b[3:]):
            with self.assertRaises(ValueError):static_pair(2,a,bad,raw,raw)
    def test_equal_byte_payload_required(self):
        a,b,raw=self.fixture()
        with self.assertRaises(ValueError):static_pair(2,a,b,raw,raw[:-1]+b"\x00")
    def test_no_flag_mask_length_coercion_or_sparse_streams(self):
        a,b,raw=self.fixture()
        for bad in (b[:-1],b[:-1]+((1,0,0,18),),b[:-1]+((3,0,0,2),),b[:-1]+((1,0,0,True),)):
            with self.assertRaises(ValueError):static_pair(2,a,bad,raw,raw)
    def test_no_overlap_or_guessed_internal_padding(self):
        a,b,raw=self.fixture()
        for bad in (b[:1]+((0,8,0,3),)+b[2:],b[:1]+((0,16,0,3),)+b[2:]):
            with self.assertRaises(ValueError):projection(2,bad,raw)
    def test_stream_alignment_and_final_padding(self):
        channels=((0,0,0,3),(1,0,1,3))
        raw=bytes(range(22)) # 12 bytes, 4 alignment bytes, 6 bytes.
        p=projection(1,channels,raw)
        self.assertEqual(p["streams"][1],(1,6,6,digest(raw[16:])))
        self.assertEqual(p,projection(1,channels,raw+bytes(10)))
        for bad in (raw[:-1],raw+b"\x00"):
            with self.assertRaises(ValueError):projection(1,channels,bad)
    def test_runtime_report_requires_exact_layout_and_stream_bytes(self):
        a,b,raw=self.fixture();p,_=static_pair(2,a,b,raw,raw)
        r=dict(vertex_count=2,channels=[list(x) for x in p["channels"]],streams=[list(x) for x in p["streams"]])
        q=corroborate(p,r);self.assertTrue(q["reported_mesh_layout_exact"]);self.assertFalse(q["runtime_provenance_authenticated"])
        r["streams"][0][-1]="0"*64
        with self.assertRaises(ValueError):corroborate(p,r)
        r["streams"][0]=list(p["streams"][0]);r["channels"][0][2]+=1
        with self.assertRaises(ValueError):corroborate(p,r)
    def test_report_rejects_extra_keys_and_boolean_alias(self):
        a,b,raw=self.fixture();p,_=static_pair(2,a,b,raw,raw)
        with self.assertRaises(ValueError):corroborate(p,dict(p,actual_gpu=True))
        r=dict(p,channels=[list(x) for x in p["channels"]]);r["channels"][0][0]=False
        with self.assertRaises(ValueError):corroborate(p,r)

if __name__=="__main__":unittest.main()

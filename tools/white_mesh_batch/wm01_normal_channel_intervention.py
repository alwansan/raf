"""Source-free controls for an eventual one-channel normal-map intervention.

Only an authenticated native RGBA32 linear full chain may be used in an
actual experiment. These helpers cannot authorize any source acquisition,
texture promotion, original shader modification or full-game claim.
"""
import unittest

CHANNELS=("R","G","B","A")
MAX_BYTES=64*1024*1024
MAX_PIXELS=1024*1024

def need(ok):
    if not ok:raise ValueError("normal_channel_intervention_contract")

def layout(width,height,mips):
    need(all(type(x) is int for x in (width,height,mips)) and 1<=width<=4096 and 1<=height<=4096)
    need(1<=mips<=max(width,height).bit_length())
    rows=[];offset=0
    for i in range(mips):
        w=max(1,width>>i);h=max(1,height>>i);size=4*w*h
        rows.append((offset,size,w,h));offset+=size
    need(offset<=MAX_BYTES)
    return rows

def audit(base,variant,width,height,mips,channel):
    """Prove exact inversion of the named storage channel at EVERY mip."""
    need(channel in CHANNELS)
    rows=layout(width,height,mips);total=sum(s for _,s,_,_ in rows)
    need(type(base) is bytes and type(variant) is bytes and len(base)==len(variant)==total)
    k=CHANNELS.index(channel);table=bytes(255-i for i in range(256));counts=[]
    for i,(off,size,w,h) in enumerate(rows):
        a=base[off:off+size];b=variant[off:off+size]
        need(all(a[c::4]==b[c::4] for c in range(4) if c!=k))
        need(b[k::4]==a[k::4].translate(table))
        # 8-bit inversion has no fixed point, including 127/128.
        n=sum(x!=y for x,y in zip(a[k::4],b[k::4]));need(n==w*h)
        counts.append(dict(mip=i,width=w,height=h,changed_target_texels=n,unchanged_other_channel_bytes=3*n))
    return dict(channel=channel,levels=len(rows),bytes=total,
        changed_target_texels=sum(x["changed_target_texels"] for x in counts),
        unchanged_other_channel_bytes=sum(x["unchanged_other_channel_bytes"] for x in counts),
        exact_single_channel_inversion=True,rows=counts)

def intervene(base,width,height,mips,channel):
    need(channel in CHANNELS);rows=layout(width,height,mips)
    need(type(base) is bytes and len(base)==sum(x[1] for x in rows))
    k=CHANNELS.index(channel)
    variant=bytearray(base);variant[k::4]=base[k::4].translate(bytes(255-i for i in range(256)))
    variant=bytes(variant)
    return variant,audit(base,variant,width,height,mips,channel)

def measure_pair(width,height,baseline,variant,rollback):
    """Measure a black/white-clear contrast with independently repeated draws.

    Each arm maps black/white to exactly (empty, draw, repeat, empty) RGBA.
    No alpha-only change is mistaken for RGB color, and coverage movement is
    separately reported. Equal output cannot prove a channel is unused.
    """
    need(type(width) is int and type(height) is int and width>0 and height>0 and width*height<=MAX_PIXELS)
    n=width*height;clears={"black":bytes((0,0,0,255))*n,"white":bytes((255,255,255,255))*n}
    def checked(arm):
        need(set(arm)==set(clears))
        out={}
        for bg,clear in clears.items():
            x=arm[bg];need(isinstance(x,(tuple,list)) and len(x)==4 and all(type(p) is bytes and len(p)==4*n for p in x))
            need(x[0]==x[3]==clear and x[1]==x[2]);out[bg]=x[1]
        return out
    a=checked(baseline);b=checked(variant);r=checked(rollback)
    need(a==r)
    out=dict(pixels=n,baseline_union=0,variant_union=0,intersection=0,
        lost=0,gained=0,changed_rgb_black=0,changed_rgb_white=0,
        changed_alpha_black=0,changed_alpha_white=0,max_rgb_error_sum_black=0,
        max_rgb_error_sum_white=0,max_rgb_error_gt32_black=0,max_rgb_error_gt32_white=0,
        exact_rollback=True,repeat_exact=True,shader_channel_consumption_proven=False,
        original_lighting_verified=False,game_runtime=False)
    for i in range(0,4*n,4):
        visible=[any(x[bg][i:i+3]!=clears[bg][i:i+3] for bg in clears) for x in (a,b)]
        out["baseline_union"]+=visible[0];out["variant_union"]+=visible[1]
        out["intersection"]+=all(visible);out["lost"]+=visible[0] and not visible[1];out["gained"]+=visible[1] and not visible[0]
        for bg in clears:
            z=max(abs(x-y) for x,y in zip(a[bg][i:i+3],b[bg][i:i+3]))
            out["changed_rgb_"+bg]+=z>0;out["max_rgb_error_sum_"+bg]+=z;out["max_rgb_error_gt32_"+bg]+=z>32
            out["changed_alpha_"+bg]+=a[bg][i+3]!=b[bg][i+3]
    need(out["baseline_union"]==out["intersection"]+out["lost"] and out["variant_union"]==out["intersection"]+out["gained"])
    out["dual_background_rgb_union_mask_equal"]=out["lost"]==out["gained"]==0
    return out


ARMS=("ETC","NATIVE_BASE","CHANNEL_INVERTED","NATIVE_ROLLBACK")
LABELS=tuple(bg+"_"+suffix for bg in ("black","white") for suffix in ("empty0","draw","repeat","empty1"))

def measure_receipt(arms,raw,width=128,height=128):
    """Private frame join for a complete one-channel guest receipt.

    Validates every per-frame digest, order, length, clear, repeat, and native
    rollback. Does not assert GPU module identity, sampler or asset provenance;
    the actual workflow must independently require those gates.
    """
    import hashlib
    need(type(width) is int and type(height) is int and width>0 and height>0 and width*height<=MAX_PIXELS)
    frame=4*width*height
    need(type(arms) is list and len(arms)==4 and [x["name"] for x in arms]==list(ARMS))
    need(type(raw) is bytes and len(raw)==64*frame)
    frames={};off=0
    for arm in arms:
        need(type(arm["views"]) is list and len(arm["views"])==2 and [x["view"] for x in arm["views"]]==[0,1])
        for v in arm["views"]:
            f=v["frames"];need(type(f) is list and len(f)==8 and [x["label"] for x in f]==list(LABELS))
            seq=[]
            for x in f:
                b=raw[off:off+frame];off+=frame
                need(type(x["bytes"]) is int and x["bytes"]==len(b)==frame and x["sha256"]==hashlib.sha256(b).hexdigest())
                seq.append(b)
            frames[arm["name"],v["view"]]={"black":tuple(seq[:4]),"white":tuple(seq[4:])}
    need(off==len(raw))
    rows=[]
    for v in (0,1):
        etc,base,variant,rollback=(frames[n,v] for n in ARMS)
        # An independent self-pair verifies ETC clears/repeats even though
        # its storage and encoding differ from the native control.
        etc_checked=measure_pair(width,height,etc,etc,etc)
        effect=measure_pair(width,height,base,variant,rollback)
        # ETC-vs-native is a context-only comparison, not the causal contrast.
        native_context=measure_pair(width,height,etc,base,etc)
        rows.append(dict(view=v,etc_observable_positions=etc_checked["baseline_union"],native_context=native_context,isolated_channel_effect=effect))
    return dict(private_frames=64,views=rows,frame_digests_exact=True,repeat_exact=True,native_rollback_exact=True,
        shader_channel_consumption_proven=False,actual_module_identity_verified=False,game_runtime=False)


class Controls(unittest.TestCase):
    def test_full_chain_isolated(self):
        rows=layout(5,3,3);self.assertEqual(rows,[(0,60,5,3),(60,8,2,1),(68,4,1,1)])
        raw=bytes((i*17)%256 for i in range(72))
        for c in CHANNELS:
            b,q=intervene(raw,5,3,3,c)
            self.assertEqual(q["changed_target_texels"],18);self.assertEqual(q["unchanged_other_channel_bytes"],54)
            self.assertEqual(intervene(b,5,3,3,c)[0],raw)
    def test_case2_chain_shape(self):
        self.assertEqual(sum(x[1] for x in layout(1024,1024,11)),5592404)
    def test_malformed_or_nonisolated(self):
        raw=bytes(20);b,_=intervene(raw,2,2,2,"A")
        v=bytearray(b);v[-4]=1
        with self.assertRaises(ValueError):audit(raw,bytes(v),2,2,2,"A")
        v=bytearray(b);v[-1]=254
        with self.assertRaises(ValueError):audit(raw,bytes(v),2,2,2,"A")
        with self.assertRaises(ValueError):intervene(raw[:-1],2,2,2,"A")
        with self.assertRaises(ValueError):intervene(raw,2,2,3,"A")
    def arm(self,black,white):
        return {bg:(clear,draw,draw,clear) for bg,clear,draw in (
            ("black",bytes((0,0,0,255))*2,black),("white",bytes((255,255,255,255))*2,white))}
    def test_measure_exact_and_alpha_only(self):
        a=self.arm(bytes((10,20,30,255,0,0,0,255)),bytes((10,20,30,255,255,255,255,255)))
        b=self.arm(bytes((20,20,30,255,0,0,0,0)),bytes((20,20,30,255,255,255,255,0)))
        q=measure_pair(2,1,a,b,a)
        self.assertEqual((q["baseline_union"],q["variant_union"],q["intersection"]),(1,1,1))
        self.assertEqual((q["changed_rgb_black"],q["changed_rgb_white"],q["changed_alpha_black"]),(1,1,1))
        self.assertTrue(q["dual_background_rgb_union_mask_equal"])
        self.assertFalse(q["shader_channel_consumption_proven"])
    def test_mask_movement_and_rollback(self):
        a=self.arm(bytes((7,8,9,255,0,0,0,255)),bytes((7,8,9,255,255,255,255,255)))
        b=self.arm(bytes((0,0,0,255,1,2,3,255)),bytes((255,255,255,255,1,2,3,255)))
        q=measure_pair(2,1,a,b,a);self.assertEqual((q["lost"],q["gained"]),(1,1))
        self.assertFalse(q["dual_background_rgb_union_mask_equal"])
        with self.assertRaises(ValueError):measure_pair(2,1,a,b,b)
        b["black"]=(b["black"][0],b["black"][1],b["black"][0],b["black"][3])
        with self.assertRaises(ValueError):measure_pair(2,1,a,b,a)


    def test_receipt_order_hash_and_native_rollback(self):
        import hashlib
        arms=[];raw=bytearray()
        for n in ARMS:
            views=[]
            for v in (0,1):
                r=70 if n=="CHANNEL_INVERTED" else 10
                arm=self.arm(bytes((r,20,30,255,0,0,0,255)),bytes((r,20,30,255,255,255,255,255)))
                fs=[]
                for label,b in zip(LABELS,arm["black"]+arm["white"]):
                    fs.append(dict(label=label,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()));raw.extend(b)
                views.append(dict(view=v,frames=fs))
            arms.append(dict(name=n,views=views))
        raw=bytes(raw);q=measure_receipt(arms,raw,2,1)
        self.assertEqual(q["private_frames"],64)
        self.assertTrue(all(v["isolated_channel_effect"]["changed_rgb_black"]==1 and v["isolated_channel_effect"]["max_rgb_error_gt32_black"]==1 for v in q["views"]))
        self.assertFalse(q["actual_module_identity_verified"])
        with self.assertRaises(ValueError):measure_receipt(arms,raw[:-1]+bytes([raw[-1]^1]),2,1)
        arms[0]["views"][0]["frames"][0]["label"]="black_draw"
        with self.assertRaises(ValueError):measure_receipt(arms,raw,2,1)
        arms[0]["views"][0]["frames"][0]["label"]=LABELS[0]
        arms[1],arms[2]=arms[2],arms[1]
        with self.assertRaises(ValueError):measure_receipt(arms,raw,2,1)

if __name__=="__main__":unittest.main()

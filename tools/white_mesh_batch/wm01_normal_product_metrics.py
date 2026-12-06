"""Exact texel-domain R*A and G cross-codec metrics.

The historically observed fragment has an explicit R*A instruction; this
does not establish complete shader semantics or filtering equivalence.
Integer products are exact normalized byte-product numerators (denom
65025). G uses the same denominator via G*255. No GPU claim.
"""
import unittest

def need(ok):
    if not ok:raise ValueError("normal_product_metric_contract")

def measure(a,b):
    need(type(a) is bytes and type(b) is bytes and len(a)==len(b) and 0<len(a)<=64*1024*1024 and len(a)%4==0)
    n=len(a)//4;out=dict(texels=n,product_exact=0,green_exact=0,product_green_exact=0,
        product_abs_error_sum=0,green_abs_error_sum=0,product_green_max_abs_error_sum=0,
        product_max_abs_error=0,green_max_abs_error=0,product_green_max_abs_error=0,
        product_green_max_gt_3_over_255=0,product_green_max_gt_12_over_255=0,product_green_max_gt_32_over_255=0,
        reference_alpha_255=0,candidate_alpha_255=0)
    for i in range(0,len(a),4):
        ar,ag,_,aa=a[i:i+4];br,bg,_,ba=b[i:i+4]
        x=abs(ar*aa-br*ba);y=abs(ag-bg)*255;z=max(x,y)
        out["product_exact"]+=x==0;out["green_exact"]+=y==0;out["product_green_exact"]+=z==0
        out["product_abs_error_sum"]+=x;out["green_abs_error_sum"]+=y;out["product_green_max_abs_error_sum"]+=z
        out["product_max_abs_error"]=max(out["product_max_abs_error"],x)
        out["green_max_abs_error"]=max(out["green_max_abs_error"],y)
        out["product_green_max_abs_error"]=max(out["product_green_max_abs_error"],z)
        for k in (3,12,32):out["product_green_max_gt_"+str(k)+"_over_255"]+=z>255*k
        out["reference_alpha_255"]+=aa==255;out["candidate_alpha_255"]+=ba==255
    return out

def merge(rows):
    need(type(rows) is list and bool(rows));q={}
    maxima={"product_max_abs_error","green_max_abs_error","product_green_max_abs_error"}
    for r in rows:
        need(type(r) is dict and set(r)==set(rows[0]) and all(type(v) is int and v>=0 for v in r.values()))
        for k,v in r.items():q[k]=max(q.get(k,0),v) if k in maxima else q.get(k,0)+v
    return q

def compare_mips(a,b,width,height,mips):
    """Compare two exact RGBA mip chains, without resampling or generation."""
    need(type(width) is int and type(height) is int and 0<width<=4096 and 0<height<=4096 and type(mips) is int and 1<=mips<=max(width,height).bit_length())
    need(type(a) is bytes and type(b) is bytes)
    off=0;rows=[]
    for i in range(mips):
        w,h=max(1,width>>i),max(1,height>>i);size=w*h*4
        need(off+size<=len(a) and off+size<=len(b))
        rows.append(dict(level=i,width=w,height=h,metrics=measure(a[off:off+size],b[off:off+size])))
        off+=size
    need(off==len(a)==len(b))
    return dict(denominator=65025,levels=mips,rows=rows,total=merge([r["metrics"] for r in rows]),
        texel_domain_only=True,filtered_sample_equivalence_verified=False,
        full_shader_decode_verified=False,original_game_runtime_verified=False)

class Controls(unittest.TestCase):
    def test_swap_and_blue_replacement(self):
        a=bytes((64,127,13,200,255,128,23,150))
        b=bytes((200,127,222,64,150,128,231,255))
        q=measure(a,b)
        self.assertEqual(q["product_green_exact"],2)
        self.assertEqual(q["product_green_max_abs_error"],0)
    def test_opaque_alpha_and_red_loss(self):
        a=bytes((64,127,13,200))
        b=bytes((200,127,0,255))
        q=measure(a,b)
        self.assertEqual(q["product_abs_error_sum"],38200)
        self.assertEqual(q["product_green_max_gt_32_over_255"],1)
        self.assertEqual(q["green_exact"],1)
    def test_threshold_and_green(self):
        a=bytes((255,5,0,10,255,5,0,10))
        b=bytes((255,8,0,13,255,18,0,10))
        q=measure(a,b)
        self.assertEqual(q["product_green_max_gt_3_over_255"],1)
        self.assertEqual(q["product_green_max_gt_12_over_255"],1)
        self.assertEqual(q["product_green_max_gt_32_over_255"],0)
        self.assertEqual(q["green_max_abs_error"],13*255)
    def test_all_levels_and_extent(self):
        a=bytes((255,10,0,10))*5;b=bytes((255,10,0,11))*4+bytes((255,14,0,10))
        q=compare_mips(a,b,2,2,2)
        self.assertEqual(q["total"]["texels"],5)
        self.assertEqual(q["total"]["product_green_max_abs_error"],1020)
        self.assertFalse(q["filtered_sample_equivalence_verified"])
        with self.assertRaises(ValueError):compare_mips(a,b[:-1],2,2,2)
        with self.assertRaises(ValueError):compare_mips(a+b,b,2,2,2)
    def test_product_equality_not_filter_equality(self):
        # Swapping R and A preserves texel products. Replacing R,A by
        # product,1 does not preserve an interpolated component product.
        a=bytes((0,128,0,255,255,128,0,0))
        b=bytes((0,128,0,255,0,128,0,255))
        self.assertEqual(measure(a,b)["product_green_exact"],2)
        self.assertNotEqual((a[0]+a[4])*(a[3]+a[7]),(b[0]+b[4])*(b[3]+b[7]))

if __name__=="__main__":unittest.main()

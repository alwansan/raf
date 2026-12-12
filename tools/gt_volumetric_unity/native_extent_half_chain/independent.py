"""Independent Fraction spatial oracle for source-free contiguous extent captures."""
import argparse,json,math,struct
from fractions import Fraction as Q
from pathlib import Path

def main(work,out):
    r=json.loads(out.read_text())
    assert r["status"]=="AUTHORED_CONTIGUOUS_HALF_TO_FULL_EXTENT_PASS"
    assert r["prior_runs"]==[49018726201,49016662510,49012604074,49010387818]
    assert r["case_count"]==3 and r["runs"]==24 and r["validated_authored_modules"]==9
    assert r["guard_regions_verified"]==120 and r["raw_repeat_arms"]==12 and r["validation_errors"]==r["validation_warnings"]==0
    for k in ("contiguous_identity_copy","same_device_per_run","single_submission_per_run","synchronization_validation_enabled","software_vulkan_cpu_device"):assert r[k] is True
    for k in ("synthetic_gather","host_payload_reupload","original_read","actual_original_modules_executed","actual_unity_compiled_candidate","original_pass_chain_executed","original_spatial_layout_verified","runtime_texture_binding_verified","runtime_pass_order_verified","original_resource_contents_verified","physical_android_gpu_executed","raw_capture_exported","production","game","device","XAPK"):assert r[k] is False
    total_half=total_full=0
    assert [x["camera_extent"] for x in r["cases"]]==[[16,16],[16,12],[17,13]]
    for row in r["cases"]:
        fw,fh=row["camera_extent"];w,h=fw//2,fh//2;n=w*h;m=fw*fh
        assert row["producer_extent"]==[w,h] and row["identity_copy_regions"]==1 and row["reverse_copy_regions"]==h
        assert row["runs"]==8 and row["raw_repeat_arms"]==4 and row["guard_regions"]==40 and row["perturbation_detected"]
        assert row["exact_half_components"]==64*n and row["within_bound_full_components"]==64*m
        total_half+=64*n;total_full+=64*m
        d=work/f"{fw}x{fh}";planes={}
        assert len(list(d.glob("capture-*.bin")))==8
        assert len(row["metrics"])==4
        for state in (0,1):
            for order in ("identity","reverse"):
                a,b=[(d/f"capture-{state}-{order}-{i}.bin").read_bytes() for i in (0,1)]
                assert a==b and len(a)==16*n+32*m+160
                off=32;z=[]
                for count,fmt in ((4*n,"e"),(4*n,"e"),(4*m,"f"),(4*m,"f")):
                    assert a[off-32:off]==bytes([165])*32
                    z.append(struct.unpack_from("<"+fmt*count,a,off));off+=struct.calcsize(fmt)*count+32
                assert a[-32:]==bytes([165])*32
                src,copy,normal,flip=z
                for i in range(4*n):
                    p,c=divmod(i,4);y,x=divmod(p,w)
                    assert src[i]==Q(1+x+w*y+n*c+4*n*state,512)
                    j=(h-1-y)*w+x if order=="reverse" else p
                    assert copy[i]==src[4*j+c]
                for data,flipped in ((normal,False),(flip,True)):
                    bound=Q(2,10**6) if (fw,fh)==(2*w,2*h) else Q(w+1,8192)+Q(2,10**6)
                    for p in range(m):
                        y,x=divmod(p,fw)
                        ax=Q((2*(fw-1-x if flipped else x)+1)*w,2*fw)-Q(1,2)
                        ay=Q((2*y+1)*h,2*fh)-Q(1,2)
                        ix,iy=ax.numerator//ax.denominator,ay.numerator//ay.denominator
                        dx,dy=ax-ix,ay-iy
                        for c in range(4):
                            value=Q(0)
                            for yy,wy in ((iy,1-dy),(iy+1,dy)):
                                for xx,wx in ((ix,1-dx),(ix+1,dx)):
                                    j=min(h-1,max(0,yy))*w+min(w-1,max(0,xx))
                                    value+=Q(copy[j*4+c])*wx*wy
                            actual=data[4*p+c];assert math.isfinite(actual) and abs(Q(actual)-value)<=bound
                planes[state,order]=z
        a,b,c=planes[0,"identity"],planes[1,"identity"],planes[0,"reverse"]
        assert a[0]==c[0] and a[1]!=c[1] and a[2]!=b[2] and a[2]!=c[2] and a[2]!=a[3]
    assert r["exact_half_components"]==total_half and r["within_bound_full_components"]==total_full
    print("GT_AUTHORED_CONTIGUOUS_HALF_TO_FULL_INDEPENDENT_PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--work",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();main(a.work,a.output)

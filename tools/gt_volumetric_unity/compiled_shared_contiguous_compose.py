"""Contiguous half attachment transfer; no gather or host slot0 upload in resident arm."""
from tools.gt_volumetric_unity import compiled_shared_resident_compose as old
from tools.gt_volumetric_unity.audit import need
PW,PH=128,112
CW,CH=256,224
BYTES=PW*PH*8
SIZE=BYTES+64

def rep(s,a,b):
    need(s.count(a)==1,"contiguous_compose_anchor")
    return s.replace(a,b)

# Bind only the three complete operations inserted by old.transform.
# Numeric values in the generated private layout are not replacement anchors.
CAPTURE_ANCHORS=(
    ("Buffer gathered(dev,phys,576,VK_BUFFER_USAGE_TRANSFER_DST_BIT);",
     "Buffer gathered(dev,phys,"+str(SIZE)+",VK_BUFFER_USAGE_TRANSFER_DST_BIT);"),
    ("std::memset(gathered.map,0xa5,576);",
     "std::memset(gathered.map,0xa5,"+str(SIZE)+");"),
    ("gc.write(static_cast<const char*>(gathered.map),576)",
     "gc.write(static_cast<const char*>(gathered.map),"+str(SIZE)+")"),
)

def resize_capture(text):
    for a,b in CAPTURE_ANCHORS:
        text=rep(text,a,b)
    return text

def selftest():
    # Fixture includes unrelated layout constants and identifiers containing 576.
    unrelated="constexpr uint32_t unrelated=576; constexpr uint32_t offset1576=1576;"
    fixture=unrelated+"\n"+"\n".join(a for a,_ in CAPTURE_ANCHORS)
    expected=unrelated+"\n"+"\n".join(b for _,b in CAPTURE_ANCHORS)
    need(resize_capture(fixture)==expected,"contiguous_resize_exact")
    count=1
    for a,_ in CAPTURE_ANCHORS:
        for bad in (fixture.replace(a,""),fixture+"\n"+a):
            try:resize_capture(bad)
            except ValueError as exc:need(str(exc)=="contiguous_compose_anchor","contiguous_resize_rejection")
            else:raise ValueError("contiguous_resize_bad_fixture_accepted")
            count+=1
    need(count==7 and SIZE==128*112*8+64,"contiguous_resize_control_count")
    print("GT_CONTIGUOUS_CAPTURE_ANCHOR_CONTROLS_PASS=7")

def producer_text(s):
    return rep(s,"for(float& v:clear.color.float32)v=-32768.f;","for(float& v:clear.color.float32)v=0.f;")

def consumer_text(s):
    return rep(s,"TILE=16,W=128,H=112;","TILE=32,W=256,H=224;")

def host_consumer_text(s):
    s=consumer_text(s)
    s=rep(s,"const auto pixels=read(root+\"/texture\"+std::to_string(t)+\".bin\",64*texelBytes);","const uint32_t tw=t==0?128:8,th=t==0?112:8;const auto pixels=read(root+\"/texture\"+std::to_string(t)+\".bin\",tw*th*texelBytes);")
    s=rep(s,"im.extent={8,8,1};","im.extent={tw,th,1};")
    s=rep(s,"sl.rowPitch>=8*texelBytes&&sl.offset+7*sl.rowPitch+8*texelBytes<=mr.size","sl.rowPitch>=tw*texelBytes&&sl.offset+(th-1)*sl.rowPitch+tw*texelBytes<=mr.size")
    s=rep(s,"for(uint32_t y=0;y<8;y++)\n            std::memcpy(static_cast<uint8_t*>(p)+sl.offset+y*sl.rowPitch,pixels.data()+y*8*texelBytes,8*texelBytes);","for(uint32_t y=0;y<th;y++)\n            std::memcpy(static_cast<uint8_t*>(p)+sl.offset+y*sl.rowPitch,pixels.data()+y*tw*texelBytes,tw*texelBytes);")
    return s

def compose(producer,consumer,out):
    p,pt=old.transform(producer_text((producer/"runner.cpp").read_text()),(producer/"layout.hpp").read_text(),True)
    c,ct=old.transform(consumer_text((consumer/"runner.cpp").read_text()),(consumer/"layout.hpp").read_text(),False)
    pt=resize_capture(pt)
    bridge=old.BRIDGE
    bridge=rep(bridge,"    std::array<uint32_t,64> coordinates{};\n","")
    bridge=rep(bridge,"ci.extent={8,8,1};","ci.extent={128,112,1};")
    a=bridge.index("        std::array<VkImageCopy,64> regions{};");b=bridge.index("        transition(cmd,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL",a)
    bridge=bridge[:a]+"""        VkImageCopy region{};region.srcSubresource=region.dstSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};region.extent={128,112,1};
        vkCmdCopyImage(cmd,from,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&region);
"""+bridge[b:]
    bridge=rep(bridge,"r.imageExtent={8,8,1};","r.imageExtent={128,112,1};")
    main=r'''
int main(int argc,char** argv){
    try{
        if(argc!=5)throw std::runtime_error("contiguous_args");
        {
            ResidentBridge bridge;
            char* pa[]={argv[0],argv[1],argv[2]};char* ca[]={argv[0],argv[3],argv[4]};
            if(producer_stage::stage(3,pa,bridge)!=0)throw std::runtime_error("contiguous_producer_stage");
            if(consumer_stage::stage(3,ca,bridge)!=0)throw std::runtime_error("contiguous_consumer_stage");
        }
        if(producer_stage::errors.load()||producer_stage::warnings.load()||consumer_stage::errors.load()||consumer_stage::warnings.load())throw std::runtime_error("contiguous_validation");
        return 0;
    }catch(const std::exception& e){std::cerr<<"GT_CONTIGUOUS_BRIDGE_FAILED "<<e.what()<<"\n";return 2;}
}
'''
    out.write_text("\n".join(dict.fromkeys(p+c))+"\n"+bridge+pt+ct+main)

if __name__=="__main__":
    import sys
    need(sys.argv[1:]==["--selftest"],"contiguous_compose_args")
    selftest()

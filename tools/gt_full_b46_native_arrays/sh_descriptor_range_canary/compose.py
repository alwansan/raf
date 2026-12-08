"""Derive a disposable authored descriptor-range graphics canary from pinned attachment harness."""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
def replace(a,b):
    global s
    if s.count(a)!=1:raise ValueError("base_harness_anchor")
    s=s.replace(a,b)
replace("VkCommandPool pool{};VkPipelineLayout layout{};VkShaderModule vs{},fs{};",
        "VkCommandPool pool{};VkPipelineLayout layout{};VkDescriptorSetLayout setlayout{};VkShaderModule vs{},fs{};")
replace("""        VkPushConstantRange range{VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(Color)};
        VkPipelineLayoutCreateInfo lc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};lc.pushConstantRangeCount=1;lc.pPushConstantRanges=&range;""",
        """        VkDescriptorSetLayoutBinding bindings[]={{2,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr},
            {5,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr}};
        VkDescriptorSetLayoutCreateInfo sl{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};sl.bindingCount=2;sl.pBindings=bindings;
        ck(vkCreateDescriptorSetLayout(dev,&sl,nullptr,&setlayout),"descriptor_layout");
        VkPipelineLayoutCreateInfo lc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};lc.setLayoutCount=1;lc.pSetLayouts=&setlayout;""")
replace("if(layout)vkDestroyPipelineLayout(dev,layout,nullptr);if(pool)",
        "if(layout)vkDestroyPipelineLayout(dev,layout,nullptr);if(setlayout)vkDestroyDescriptorSetLayout(dev,setlayout,nullptr);if(pool)")
replace('std::cout<<"GT_SH_ATTACHMENT_CPU_VULKAN=true\\n";','std::cout<<"GT_SH_DESCRIPTOR_CPU_VULKAN=true\\n";')
replace("void run(Context& c,int id,const std::string& dir,uint32_t slot0,uint32_t slot1,Color input,bool draw){",
        """struct Case {uint32_t first,shift,second,operation;bool draw;};
const Case Cases[]={
    {1,0,5,0,false}, {1,0,5,0,true}, {1,1,5,0,true},
    {2,0,5,0,true}, {1,2,5,0,true}, {1,0,6,0,true},
    {1,0,5,1,true}, {1,0,5,2,true}, {1,0,5,3,true},
    {2,2,6,0,true}, {1,0,5,0,true}, {1,0,5,0,false}
};
struct Uniforms {
    Context& c;VkBuffer buf{};VkDeviceMemory mem{};VkDescriptorPool pool{};VkDescriptorSet sets[2]{};
    VkDeviceSize stride{},bindOffset{},total{};
    uint32_t dynamic{};
    explicit Uniforms(Context& x,const Case& z):c(x) {
        VkPhysicalDeviceProperties p{};vkGetPhysicalDeviceProperties(c.gpu,&p);
        VkDeviceSize align=p.limits.minUniformBufferOffsetAlignment;
        need(align>0&&align<=1048576&&p.limits.maxUniformBufferRange>=32,"uniform_limits");
        stride=((32+align-1)/align)*align;total=8*stride;
        need(total<=8*1048576&&z.first+z.shift<8&&z.second<8,"uniform_extent");
        VkBufferCreateInfo b{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};b.size=total;b.usage=VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT;b.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
        ck(vkCreateBuffer(c.dev,&b,nullptr,&buf),"uniform_buffer");
        VkMemoryRequirements mr{};vkGetBufferMemoryRequirements(c.dev,buf,&mr);
        bindOffset=mr.alignment;need(bindOffset>0&&mr.size>=total&&mr.size<=16*1048576,"uniform_memory_extent");
        mr.size+=bindOffset;mem=c.alloc(mr,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
        ck(vkBindBufferMemory(c.dev,buf,mem,bindOffset),"uniform_bind_memory");
        void* ptr=nullptr;ck(vkMapMemory(c.dev,mem,0,mr.size,0,&ptr),"uniform_map");
        std::memset(ptr,0,size_t(mr.size));
        for(uint32_t i=0;i<8;i++){
            Color prefix={-32.0f-float(i),-33,-34,-35};
            float n=float(i+1);Color value={n,n+0.25f,n+0.5f,n+0.75f};
            auto dst=static_cast<char*>(ptr)+bindOffset+i*stride;
            std::memcpy(dst,prefix.data(),sizeof(Color));std::memcpy(dst+16,value.data(),sizeof(Color));
        }
        vkUnmapMemory(c.dev,mem);
        VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,2},{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,2}};
        VkDescriptorPoolCreateInfo pc{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};pc.maxSets=2;pc.poolSizeCount=2;pc.pPoolSizes=sizes;
        ck(vkCreateDescriptorPool(c.dev,&pc,nullptr,&pool),"uniform_pool");
        VkDescriptorSetLayout ls[]={c.setlayout,c.setlayout};
        VkDescriptorSetAllocateInfo ai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};ai.descriptorPool=pool;ai.descriptorSetCount=2;ai.pSetLayouts=ls;
        ck(vkAllocateDescriptorSets(c.dev,&ai,sets),"uniform_sets");
        write(0,2,z.first);write(0,5,z.second);write(1,2,3);write(1,5,7);
        if(z.operation==1)copy(2);
        if(z.operation==2)write(0,2,4);
        if(z.operation==3)copy(5);
        dynamic=uint32_t(z.shift*stride);
    }
    void write(uint32_t set,uint32_t binding,uint32_t slot){
        VkDescriptorBufferInfo bi{buf,slot*stride,32};
        VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};w.dstSet=sets[set];w.dstBinding=binding;w.descriptorCount=1;
        w.descriptorType=binding==2?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC:VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER;w.pBufferInfo=&bi;
        vkUpdateDescriptorSets(c.dev,1,&w,0,nullptr);
    }
    void copy(uint32_t binding){
        VkCopyDescriptorSet cp{VK_STRUCTURE_TYPE_COPY_DESCRIPTOR_SET};cp.srcSet=sets[1];cp.srcBinding=binding;cp.dstSet=sets[0];cp.dstBinding=binding;cp.descriptorCount=1;
        vkUpdateDescriptorSets(c.dev,0,nullptr,1,&cp);
    }
    ~Uniforms(){vkDestroyDescriptorPool(c.dev,pool,nullptr);vkDestroyBuffer(c.dev,buf,nullptr);vkFreeMemory(c.dev,mem,nullptr);}
};
void run(Context& c,int id,const std::string& dir){
    const auto& z=Cases[id];Uniforms u(c,z);
    uint32_t slot0=0,slot1=1;bool draw=z.draw;""")
replace("vkCmdPushConstants(cmd,c.layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(Color),input.data());",
        "vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,c.layout,0,1,u.sets,1,&u.dynamic);")
replace("""        run(c,0,d,0,1,Base,false);run(c,1,d,0,1,Base,true);
        for(int lane=0;lane<4;lane++){Color v=Base;v[lane]+=0.0625f;run(c,2+lane,d,0,1,v,true);}
        run(c,6,d,0,1,Base,true);run(c,7,d,1,0,Base,true);
        run(c,8,d,VK_ATTACHMENT_UNUSED,1,Base,true);run(c,9,d,0,VK_ATTACHMENT_UNUSED,Base,true);
        std::cout<<"GT_SH_ATTACHMENT_CASES_COMPLETED=10\\n";return 0;""",
        """        for(int id=0;id<12;id++)run(c,id,d);
        std::cout<<"GT_SH_DESCRIPTOR_CASES_COMPLETED=12\\n";return 0;""")
Path(sys.argv[2]).write_text(s)

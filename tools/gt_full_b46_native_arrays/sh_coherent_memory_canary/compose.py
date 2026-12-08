"""Compose authored-only coherent mapped memory diagnostic; immutable prior harnesses."""
import sys
from pathlib import Path
def patch(s,a,b):
    if s.count(a)!=1:raise ValueError("memory_patch_anchor")
    return s.replace(a,b)
mode,src,dest=sys.argv[1:4]
s=Path(src).read_text()
def edit(a,b):
    global s
    s=patch(s,a,b)
if mode=="fixture":
    edit("uint32_t dynamic{};\n    explicit Uniforms(Context& x,const Case& z):c(x) {",
         "uint32_t dynamic{};void* mapped=nullptr;int late_slot;\n    explicit Uniforms(Context& x,const Case& z,int id):c(x),late_slot(id==2?2:id==8?7:-1) {")
    edit('std::memset(ptr,0,size_t(mr.size));','mapped=ptr;std::memset(ptr,0,size_t(mr.size));')
    edit("float n=float(i+1);Color value={n,n+0.25f,n+0.5f,n+0.75f};",
         "float n=float(i+1);Color value={n,n+0.25f,n+0.5f,n+0.75f};if(int(i)==late_slot)value[0]+=32.0f;")
    edit("        vkUnmapMemory(c.dev,mem);\n        VkDescriptorPoolSize", "        VkDescriptorPoolSize")
    edit("    ~Uniforms(){vkDestroyDescriptorPool", """    void prepareSubmit(){
        if(late_slot>=0){float n=float(late_slot+1);std::memcpy(static_cast<char*>(mapped)+bindOffset+VkDeviceSize(late_slot)*stride+16,&n,sizeof(n));}
    }
    ~Uniforms(){vkUnmapMemory(c.dev,mem);vkDestroyDescriptorPool""")
    edit("Uniforms u(c,z);","Uniforms u(c,z,id);")
    edit('ck(vkQueueSubmit(c.queue,1,&si,VK_NULL_HANDLE),"submit");','u.prepareSubmit();ck(vkQueueSubmit(c.queue,1,&si,VK_NULL_HANDLE),"submit");')
elif mode=="layer":
    edit('/gt-sh-descriptor-observer/trace.tsv','/gt-sh-coherent-memory/trace.tsv')
    edit('const char* p=std::getenv("GT_SH_DESCRIPTOR_TRACE_FILE");if(!p)return;',
         'const char* gate=std::getenv("GT_SH_AUTHORED_MEMORY_FIXTURE");if(!gate||std::strcmp(gate,"coherent-memory-v1")!=0)return;\n    const char* p=std::getenv("GT_SH_DESCRIPTOR_TRACE_FILE");if(!p)return;')
    edit('#define D(h,api) auto d=dev(h);auto f=downstream<PFN_##api>(d,#api)',
         Path(sys.argv[4]).read_text()+'\n#define D(h,api) auto d=dev(h);auto f=downstream<PFN_##api>(d,#api)')
    edit('if(r==VK_SUCCESS)trace("MEM",hid(*out),i->allocationSize);return r;',
         'if(r==VK_SUCCESS){trace("MEM",hid(*out),i->allocationSize);memory_add(*out,i);}return r;')
    edit('D(h,vkFreeMemory);f(h,m,a);if(m)trace("MEM_DROP",hid(m));',
         'D(h,vkFreeMemory);if(m)memory_remove(m);f(h,m,a);if(m)trace("MEM_DROP",hid(m));')
    edit('if(r==VK_SUCCESS)trace("BUF",hid(*out),i->size,uint32_t(i->usage));return r;',
         'if(r==VK_SUCCESS){trace("BUF",hid(*out),i->size,uint32_t(i->usage));uniform_add(*out,i);}return r;')
    edit('D(h,vkDestroyBuffer);f(h,b,a);if(b)trace("BUF_DROP",hid(b));',
         'D(h,vkDestroyBuffer);if(b)uniform_remove(b);f(h,b,a);if(b)trace("BUF_DROP",hid(b));')
    edit('if(r==VK_SUCCESS)trace("BUF_MEM",hid(b),hid(m),off);return r;',
         'if(r==VK_SUCCESS){trace("BUF_MEM",hid(b),hid(m),off);uniform_bind(b,m,off);}return r;')
    edit('D(q,vkQueueSubmit);auto r=f(q,n,i,fence);',
         'D(q,vkQueueSubmit);if(n==1&&i&&i[0].commandBufferCount==1&&i[0].pCommandBuffers)memory_snapshot(2,i[0].pCommandBuffers[0]);else trace("UNSUPPORTED",21);auto r=f(q,n,i,fence);')
    edit('devices[key(*out)]=d;obs_start();','devices[key(*out)]=d;obs_start();memory_init(i,gpu);')
    edit('obs_finish();if(next)next(h,a);','memory_finish();obs_finish();if(next)next(h,a);')
    edit('downstream<PFN_vkCmdDraw>(d,"vkCmdDraw")(c,n,inst,first,base);trace("DRAW",hid(c),n,inst,first,base);',
         'memory_snapshot(1,c);downstream<PFN_vkCmdDraw>(d,"vkCmdDraw")(c,n,inst,first,base);trace("DRAW",hid(c),n,inst,first,base);')
    edit('"vkCmdExecuteCommands"};', '"vkCmdExecuteCommands","vkMapMemory","vkUnmapMemory","vkQueueWaitIdle"};')
    edit('    HOOK("vkCmdExecuteCommands",obs_execute);',
         '    HOOK("vkCmdExecuteCommands",obs_execute);\n    HOOK("vkMapMemory",mem_map);\n    HOOK("vkUnmapMemory",mem_unmap);\n    HOOK("vkQueueWaitIdle",mem_wait);')
elif mode=="replay":
    edit("        for seq,(op,v) in enumerate(rows,1):\n            need(op in ARITY",
         "        for seq,(op,v) in enumerate(rows,1):\n            if hasattr(self,'memory_event') and self.memory_event(seq,op,v):continue\n            need(op in ARITY")
else:
    raise ValueError("unknown_mode")
Path(dest).write_text(s)

/* Private translation with explicit public vkd3d-shader 1.2 interface mappings.
 * Output is binary SPIR-V to a private pipe; never log it.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <vkd3d_shader.h>
#define LIMIT (8u*1024u*1024u)
static unsigned int cls(const struct vkd3d_shader_descriptor_info *d)
{
    switch(d->type) {
    case VKD3D_SHADER_DESCRIPTOR_TYPE_CBV: return 0;
    case VKD3D_SHADER_DESCRIPTOR_TYPE_SRV:
        if(d->resource_type==VKD3D_SHADER_RESOURCE_NONE) return 5;
        return d->resource_type==VKD3D_SHADER_RESOURCE_BUFFER?1:2;
    case VKD3D_SHADER_DESCRIPTOR_TYPE_UAV: return 3;
    case VKD3D_SHADER_DESCRIPTOR_TYPE_SAMPLER: return 4;
    default: return 5;
    }
}
static int order(const void *a,const void *b)
{
    const struct vkd3d_shader_descriptor_info *x=a,*y=b;
    if(cls(x)!=cls(y))return cls(x)<cls(y)?-1:1;
    if(x->register_space!=y->register_space)return x->register_space<y->register_space?-1:1;
    if(x->register_index!=y->register_index)return x->register_index<y->register_index?-1:1;
    return 0;
}
int main(int argc,char **argv)
{
    if(argc!=2 || (strcmp(argv[1],"A") && strcmp(argv[1],"B")))return 2;
    unsigned char *data=malloc(LIMIT+1u);
    if(!data)return 2;
    size_t n=fread(data,1,LIMIT+1u,stdin);
    if(ferror(stdin)||n<36||n>LIMIT){free(data);return 2;}
    struct vkd3d_shader_scan_descriptor_info scan={0};
    struct vkd3d_shader_compile_info info={0};
    struct vkd3d_shader_interface_info iface={0};
    struct vkd3d_shader_resource_binding bindings[128]={0};
    struct vkd3d_shader_code output={0};
    scan.type=VKD3D_SHADER_STRUCTURE_TYPE_SCAN_DESCRIPTOR_INFO;
    info.type=VKD3D_SHADER_STRUCTURE_TYPE_COMPILE_INFO;
    info.next=&scan;info.source.code=data;info.source.size=n;
    info.source_type=VKD3D_SHADER_SOURCE_DXBC_TPF;
    info.target_type=VKD3D_SHADER_TARGET_SPIRV_BINARY;
    info.log_level=VKD3D_SHADER_LOG_NONE;
    if(vkd3d_shader_scan(&info,NULL)!=0){free(data);return 2;}
    int status=2;
    unsigned int count=scan.descriptor_count;
    if(count>128 || (count && !scan.descriptors))goto done;
    if(count)qsort(scan.descriptors,count,sizeof(*scan.descriptors),order);
    for(unsigned int i=0;i<count;++i){
        const struct vkd3d_shader_descriptor_info *d=&scan.descriptors[i];
        if(cls(d)==5||d->register_space!=0||d->count!=1||d->register_index>65535||
           (d->type==VKD3D_SHADER_DESCRIPTOR_TYPE_UAV &&
            (d->flags&VKD3D_SHADER_DESCRIPTOR_INFO_FLAG_UAV_COUNTER))||
           (i && !order(d,&scan.descriptors[i-1])))goto done;
        bindings[i].type=d->type;
        bindings[i].register_space=d->register_space;
        bindings[i].register_index=d->register_index;
        bindings[i].shader_visibility=VKD3D_SHADER_VISIBILITY_COMPUTE;
        /* Permit the declared resource representation; no descriptor aliases. */
        bindings[i].flags=VKD3D_SHADER_BINDING_FLAG_BUFFER|VKD3D_SHADER_BINDING_FLAG_IMAGE;
        bindings[i].binding.set=0;
        bindings[i].binding.binding=!strcmp(argv[1],"A")?i:128u+count-1u-i;
        bindings[i].binding.count=1;
    }
    iface.type=VKD3D_SHADER_STRUCTURE_TYPE_INTERFACE_INFO;
    iface.bindings=bindings;iface.binding_count=count;
    info.next=&iface;
    if(vkd3d_shader_compile(&info,&output,NULL)!=0)goto done;
    if(output.code && output.size>=20 && output.size<=LIMIT &&
       fwrite(output.code,1,output.size,stdout)==output.size && !fflush(stdout))status=0;
    vkd3d_shader_free_shader_code(&output);
done:
    vkd3d_shader_free_scan_descriptor_info(&scan);free(data);
    return status;
}

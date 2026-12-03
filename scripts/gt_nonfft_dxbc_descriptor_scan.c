/* Authored private DXBC descriptor witness using the public vkd3d 1.2 API.
 * stdout is captured privately by the Python caller; never print to CI logs.
 */
#include <stdio.h>
#include <stdlib.h>
#include <vkd3d_shader.h>
#define LIMIT (8u*1024u*1024u)

int main(void)
{
    unsigned char *data = malloc(LIMIT+1u);
    if (!data) return 2;
    size_t n = fread(data,1,LIMIT+1u,stdin);
    if (ferror(stdin) || n<36 || n>LIMIT) { free(data); return 2; }
    struct vkd3d_shader_scan_descriptor_info scan = {0};
    struct vkd3d_shader_compile_info info = {0};
    scan.type=VKD3D_SHADER_STRUCTURE_TYPE_SCAN_DESCRIPTOR_INFO;
    info.type=VKD3D_SHADER_STRUCTURE_TYPE_COMPILE_INFO;
    info.next=&scan;
    info.source.code=data;
    info.source.size=n;
    info.source_type=VKD3D_SHADER_SOURCE_DXBC_TPF;
    info.target_type=VKD3D_SHADER_TARGET_SPIRV_BINARY;
    info.log_level=VKD3D_SHADER_LOG_NONE;
    int result=vkd3d_shader_scan(&info,NULL);
    if (result != 0) { free(data); return 2; }
    int status=0;
    if (scan.descriptor_count>128 || (scan.descriptor_count && !scan.descriptors)) status=2;
    for (unsigned int i=0; !status && i<scan.descriptor_count; ++i) {
        const struct vkd3d_shader_descriptor_info *d=&scan.descriptors[i];
        unsigned int cls;
        switch(d->type) {
        case VKD3D_SHADER_DESCRIPTOR_TYPE_CBV: cls=0; break;
        case VKD3D_SHADER_DESCRIPTOR_TYPE_SRV:
            cls=(d->resource_type==VKD3D_SHADER_RESOURCE_BUFFER)?1:
                (d->resource_type==VKD3D_SHADER_RESOURCE_NONE)?5:2;
            break;
        case VKD3D_SHADER_DESCRIPTOR_TYPE_UAV: cls=3; break;
        case VKD3D_SHADER_DESCRIPTOR_TYPE_SAMPLER: cls=4; break;
        default: cls=5; break;
        }
        if (printf("%u %u %u %u\n",cls,d->register_space,d->register_index,d->count)<0) status=2;
    }
    vkd3d_shader_free_scan_descriptor_info(&scan);
    free(data);
    return status;
}

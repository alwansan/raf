#version 450
layout(location=0) flat in uint layer;
layout(location=0) out uvec4 color;
layout(push_constant) uniform Params {uint mask;uint mode;} p;
void main(){
    uint m=p.mask;
    if(p.mode==5u)m&=0xffffu;
    if(p.mode==6u)m=((m&0xffu)<<24)|((m&0xff00u)<<8)|((m>>8)&0xff00u)|(m>>24);
    uint b=m & (1u << (p.mode==8u?((layer+1u)&31u):layer));
    bool keep=p.mode==7u?int(b)>0:b!=0u;
    if(p.mode==9u)keep=!keep;
    if(!keep)discard;
    color=uvec4(layer+32u,3u*layer+7u,255u-layer,255u);
}

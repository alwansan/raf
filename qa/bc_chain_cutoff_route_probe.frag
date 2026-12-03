#version 450
layout(set=0,binding=0) uniform sampler2D src;
layout(push_constant) uniform Params {uint mode;uint swap_ra;uint cutoff;uint strict_gt;} p;
layout(location=0) out vec4 color;
void main(){
    ivec2 xy=ivec2(gl_FragCoord.xy);
    vec4 v=p.mode==0u?texelFetch(src,xy,0):textureLod(src,(vec2(xy)+vec2(1.0))/4.0,0.0);
    if(p.swap_ra!=0u)v=v.agbr;
    uint alpha_code=uint(floor(clamp(v.a,0.0,1.0)*255.0+0.5));
    if(p.strict_gt!=0u?alpha_code<=p.cutoff:alpha_code<p.cutoff)discard;
    color=vec4(17.0,231.0,91.0,255.0)/255.0;
}

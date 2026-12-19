"""DXC ForwardAdd only. Keep original cube comparison and LOD operations."""
import re
import subprocess


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


# Same balanced coordinate rewrite as gt_p05_cube_coordinate_cast, independent
# of historical receipt imports absent from minimal Android checkouts.
def cast_coordinate(source):
    names=re.findall(r"(?m)^[ \t]*TextureCube(?:[ \t]*<[^>\n]+>)?[ \t]+([A-Za-z_]\w*)[ \t]*;",source)
    need(bool(names) and len(names)==len(set(names)),"cube_declaration")
    calls=list(re.finditer(r"\b(?:"+"|".join(re.escape(n) for n in names)+r")\s*\.\s*Sample\s*\(",source))
    need(len(calls)==1,"regular_sample_population")
    # The private generated HLSL has no string or comment in this expression.
    # Identify precisely the second argument, including balanced nested calls.
    start=calls[0].end();stack=[];commas=[];end=None
    for i in range(start,len(source)):
        ch=source[i]
        if ch in "([":stack.append(ch)
        elif ch in ")]":
            if not stack:
                need(ch==")","sample_balance");end=i;break
            need(stack.pop()==("(" if ch==")" else "["),"sample_balance")
        elif ch=="," and not stack:commas.append(i)
        elif ch in "\"'{};":raise ValueError("sample_expression_scope")
    need(end is not None and not stack and len(commas)==1,"sample_arity")
    left=commas[0]+1;right=end
    while left<right and source[left].isspace():left+=1
    while right>left and source[right-1].isspace():right-=1
    value=source[left:right]
    need(bool(value) and len(value)<=4096 and "//" not in value and "/*" not in value,"sample_expression_scope")
    edited=source[:left]+"float3("+value+")"+source[right:]
    need(edited[:left]+edited[left+7:right+7]+edited[right+8:]==source,"reverse_identity")
    return edited


def canonical(source, folder, stage):
    src=folder/"cube-control.hlsl"
    out=folder/"cube-control.spv"
    final=folder/"cube-canonical.spv"
    src.write_text(source)
    suffix,macro,entry=(("vert","VERTEX","gt_vs_main"),("frag","FRAGMENT","gt_fs_main"))[stage]
    for args in (
        ["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,
         "-e",entry,"-DSHADER_STAGE_"+macro+"=1","-o",out,src],
        ["spirv-val","--target-env","vulkan1.1",out],
        ["spirv-opt","--strip-debug","--compact-ids",out,"-o",final]):
        subprocess.run(args,capture_output=True,check=True,timeout=45)
    return final.read_bytes()


def forward_add(body, keys, folder):
    if "POINT_COOKIE" not in keys:
        return body
    # A stripped cookie can leave no regular cube sample. Never touch
    # comparison samplers, explicit LOD, 2D samplers or the shadow reference.
    cubes=re.findall(r"(?m)^[ \t]*TextureCube(?:[ \t]*<[^>\n]+>)?[ \t]+([A-Za-z_]\w*)[ \t]*;",body)
    if not any(re.search(r"\b"+name+r"\s*\.\s*Sample\s*\(",body) for name in cubes):
        return body
    edited=cast_coordinate(body)
    for stage in (0,1):
        need(canonical(body,folder,stage)==canonical(edited,folder,stage),"cube_canonical_drift")
    return edited

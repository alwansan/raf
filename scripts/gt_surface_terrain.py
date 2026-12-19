"""Separate projects prevent collisions between identically named terrain shaders."""
import os
import sys
from pathlib import Path
from scripts import gt_surface41 as surface

OWNERS={
    718:(1,"86aa675ee88d6e0fc7c8aca6f1faf5375e507038f55667c4c0458cec4c2a89e3",15),
    724:(1,"98ddaf675f7ac91923922c1a3b0794ba06086887482813badbcb28557ba976ae",14),
    576:(29,"35d424199f71fbb0863101b4ef98577c0dc4d71a13110cbd5e9d91e03ab92bca",14),
    939:(35,"3a81f6d9422120a48a0c04eed0be2c5070c6c82626e0f64cf3c35af07890eacd",15),
}
TARGETS={i:(*row,(4,92,16,136),(32,52,16,8)) for i,row in OWNERS.items()}


from scripts import gt_resource_register_contract as contract
from scripts.gt_resource_register_contract import texture_sampler_bindings as texture_bindings
from scripts.gt_sampler_controls import FILTERS


def terrain_bindings(source,common,names,resources):
    # Unity Android calibration 50477471333: point clamp=84, linear clamp=85.
    # Inline records have no texture owner. sN is the source DXBC slot, not
    # necessarily the same number as the translated descriptor annotation.
    inline={}
    def admit(slot,packed):
        if type(slot)!=int or not 0<=slot<16 or packed not in FILTERS or slot in inline:
            raise ValueError("terrain_inline_layout")
        inline[slot]=packed
    for row in common["m_Samplers"]:
        admit(row["bindPoint"],row["sampler"])
    for row in resources:
        if row["kind"]==4:
            admit(row["index"],row["extra_value"])
    textures={row["m_Index"]:row["m_SamplerIndex"] for row in common["m_TextureParams"]}
    textures.update({row["index"]:row["extra_value"] for row in resources if row["kind"]==0})
    if set(inline).intersection(textures.values()):
        raise ValueError("terrain_inline_slot_collision")
    extra=[]
    remaining=source
    for match in reversed(contract.registered_resources(source)):
        if match[3]!="s" or not match[2][1:].isdecimal(): continue
        slot=int(match[2][1:])
        if slot not in inline: continue
        if match[1]!="SamplerState" or match[2]!="s%d"%slot:
            raise ValueError("terrain_inline_symbol")
        packed=inline[slot]
        extra.append(dict(kind="s",slot=slot,source_texture_name="_"+FILTERS[packed]+"_Clamp",
                          inline_sampler_code=packed))
        remaining=remaining[:match.start()]+remaining[match.end():]
    # The original rebinder validates every slot and normalized SPIR-V.
    return texture_bindings(remaining,common,names,resources)+extra[::-1]


def stage(data,project,selected):
    original=contract.texture_sampler_bindings
    try:
        contract.texture_sampler_bindings=terrain_bindings
        surface.stage(data,project,selected)
    finally:
        contract.texture_sampler_bindings=original


if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    number=int(os.environ["TERRAIN_ID"])
    selected={number:TARGETS[number]}
    if cmd=="stage": stage(Path(a),Path(b),selected)
    elif cmd=="verify": surface.verify(Path(a),Path(b),selected)
    else: raise SystemExit(2)

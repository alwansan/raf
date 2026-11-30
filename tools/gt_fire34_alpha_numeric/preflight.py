"""Source-free end-to-end preflight for Fire34 controlled fragment specialization.
Use only authored GLSL and synthetic values. Fail before private source checkout.
"""
import argparse,json
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_alpha_numeric import audit as a

STATUS="OBSERVED_FIRE34_ALPHA_NUMERIC_SOURCEFREE_PREFLIGHT"
FS="""#version 450
layout(location=0) in vec4 v0;
layout(location=1) in vec2 v1;
layout(set=0,binding=0) uniform sampler2D tex;
layout(set=0,binding=1) uniform Authored { float factor; } u;
layout(location=0) out vec4 outputColor;
void main(){
    vec4 s=texture(tex,v1);
    outputColor=vec4(s.rgb*v0.rgb,s.a*v0.a*u.factor);
}
"""
EXPECTED={0:dict(category="COLOR",width=4),1:dict(category="TEXCOORD",width=2)}

def run(runner,out):
    with TemporaryDirectory(prefix="gt-fire34-private-alpha-numeric-preflight-",dir=out.parent) as tmp:
        root=Path(tmp)
        vs=a.compile_glsl(a.VS,"vert",root,"authored-vertex")
        coverage=a.canary(runner,root,vs)
        src=a.compile_glsl(FS,"frag",root,"authored-fragment")
        text=a.command(["spirv-dis","--raw-id",src],"preflight_disassemble").decode()
        variants={};counts=None
        for key,alpha,uniform in (("half",.5,1.),("zero",0.,1.),("uniform_zero",.5,0.)):
            spv,q=a.specialize_binary(text,EXPECTED,alpha,uniform,root,key)
            if counts is None:counts=q
            else:a.need(counts==q,"preflight_specialization_counts")
            variants[key]=spv
        a.need(counts==dict(sample_replacements=1,input_load_replacements=2,uniform_load_replacements=1),
               "preflight_specialization_counts")
        equal=a.raster(runner,vs,variants["half"],variants["half"])
        alpha=a.raster(runner,vs,variants["half"],variants["zero"])
        uniform=a.raster(runner,vs,variants["half"],variants["uniform_zero"])
        zeros=a.raster(runner,vs,variants["zero"],variants["uniform_zero"])
        for q in (equal,alpha,uniform,zeros):
            a.need(q["coverage"]==coverage,"preflight_coverage")
        a.need(equal["rgba_within_tolerance"] is True and equal["alpha_different_pixels"]==0
               and equal["direct_positive_alpha"]==equal["comparison_positive_alpha"]==coverage,
               "preflight_equal")
        for q in (alpha,uniform):
            a.need(q["rgba_within_tolerance"] is False and q["direct_positive_alpha"]==coverage
                   and q["comparison_positive_alpha"]==0 and q["alpha_different_pixels"]==coverage,
                   "preflight_mutation")
        a.need(zeros["rgba_within_tolerance"] is True and zeros["direct_positive_alpha"]==0
               and zeros["comparison_positive_alpha"]==0 and zeros["alpha_different_pixels"]==0,
               "preflight_zero")
        return dict(status=STATUS,phase="complete",sourcefree=True,coverage=coverage,
                    authored_canaries=2,authored_specialized_variants=3,specialized_raster_comparisons=4,
                    substitution_counts=counts,alpha_mutation_detected=True,uniform_mutation_detected=True,
                    zero_parity=True,residual_external_resources_absent=True,**a.FALSE)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--runner",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    opt=p.parse_args()
    a.need(not opt.out.exists() and not any(x.is_symlink() for x in (opt.out,*opt.out.parents)),"unsafe_report")
    try:report=run(opt.runner,opt.out)
    except Exception as e:
        reasons={"preflight_disassemble","preflight_specialization_counts","preflight_coverage","preflight_equal",
                 "preflight_mutation","preflight_zero","specialization_assemble","specialization_validate",
                 "specialization_optimize","residual_external_resource","residual_output_shape","raster_receipt",
                 "raster_canary","software_vulkan_execution","authored_shader_compile","fragment_input_name",
                 "fragment_input_join","fragment_input_population","fragment_input_type","unexpected_fragment_input",
                 "specialization_type","specialization_pointer","sample_instruction_population","specialization_population"}
        report=dict(status="INCONCLUSIVE",phase="sourcefree_preflight",sourcefree=True,
                    failure_reason=str(e) if str(e) in reasons else "private_failure_"+type(e).__name__,**a.FALSE)
    opt.out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True))
    return 0 if report["status"]==STATUS else 2

if __name__=="__main__":raise SystemExit(main())

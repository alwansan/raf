"""Recover vertex semantics in private scratch only. No player, no exported material edits."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import UnityPy
from scripts.w1_recover_graphics_programs import decoded_platforms, records, translate
from scripts.w1_recover_depth_passes import linked_program, stage_variants
from scripts.gt_particle108_unity_bindings import bind_stage_parameters, variant_parameter_layout
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.t3_spirv_interface_name_drift import read_reflection
from tools.gt_fire34_vertex_abi.audit import input_signature, fields
from tools.gt_fire34_vertex_repair.audit import patch_vertex


def check_route(program, table, indices, variant, folder):
    bucket,ordinal,metadata = variant
    dx,_ = linked_program(metadata,table,1)
    stats = translate(dx,1,folder)
    assert stats['vulkan11_valid'] and stats['roundtrip_vulkan11_valid']
    raw = (folder/'private.hlsl').read_text()
    layout = variant_parameter_layout(program,table,bucket,ordinal)
    bound,_,_,_ = bind_stage_parameters(raw,dx,1,program,indices,original_name_registry(indices),
                                         layout,folder/'named')
    before = fields(raw)
    assert fields(bound)==before
    rows = input_signature(dx)
    expected = {'v'+str(r['register']):(r['semantic'],r['index']) for r in rows if r['used']}
    assert set(expected) == set(before)
    drift = sum(before[k][1:]!=v for k,v in expected.items())
    print('RAFT_PARTICLE_INPUT rows',len(rows),'drift',drift,flush=True)
    if not drift:
        return 0
    fixed = patch_vertex(rows,read_reflection(folder/'original.spv'),bound,before)
    assert {k:v[1:] for k,v in fields(fixed).items()}==expected
    src,out = folder/'fixed.hlsl',folder/'fixed.spv'
    src.write_text(fixed)
    for cmd in (['glslangValidator','-V','-D','-S','vert','-e','main','-o',str(out),str(src)],
                ['spirv-val','--target-env','vulkan1.1',str(out)]):
        subprocess.run(cmd,check=True,capture_output=True,timeout=45)
    return drift


with Path(sys.argv[1]).open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()=='0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3'
owner = UnityPy.load(sys.argv[1]).file
errors = routes = edits = 0
for key in (2440,2442,2417):
    tree = owner.objects[key].read_typetree()
    table, = [records(s) for p,s in decoded_platforms(tree) if p==4]
    sub, = tree['m_ParsedForm']['m_SubShaders']
    shader_pass, = sub['m_Passes']
    program = shader_pass['progVertex']
    variants = stage_variants(program)
    assert variants
    for n,variant in enumerate(variants):
        print('RAFT_PARTICLE_ROUTE',key,n,flush=True)
        with tempfile.TemporaryDirectory() as scratch:
            try:
                edits += check_route(program,table,shader_pass['m_NameIndices'],variant,Path(scratch))
                routes += 1
            except Exception as exc:
                import traceback
                last = traceback.extract_tb(exc.__traceback__)[-1]
                print('RAFT_PARTICLE_ERROR',key,n,type(exc).__name__,Path(last.filename).name,last.lineno,flush=True)
                errors += 1
print('RAFT_PARTICLE_RESULT compiled_routes',routes,'semantic_edits',edits,'errors',errors,'android_rendered=false')
assert not errors and routes>=3

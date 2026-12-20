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
    user = [r for r in rows if not r['system']]
    system = [r for r in rows if r['system']]
    expected = {'v'+str(r['register']):(r['semantic'],r['index']) for r in user}
    reflection = read_reflection(folder/'original.spv')
    if system:
        assert len(system)==1 and len(user)==3
        sv = system[0]
        assert (sv['semantic'],sv['index'],sv['system'],sv['register'],sv['mask'],sv['used']) == (
            'SV_INSTANCEID',0,8,3,1,1)
        builtin, = set(before)-set(expected)
        assert before[builtin]==('uint','SV_INSTANCEID',0), 'instance_binding'
        assert {v['name'] for v in reflection['inputs']}==set(expected)
        # Validate the standard vertex inputs with the existing strict three-field
        # checker, using a temporary view without the system field. Splice only
        # semantic tokens into the original; keep the system declaration intact.
        import re
        from tools.gt_fire34_vertex_abi.audit import FIELD
        body, = re.finditer(r'\bstruct\s+SPIRV_Cross_Input\s*\{([^{}]*)\}\s*;',bound,re.S)
        members = list(FIELD.finditer(body.group(1)))
        special, = [m for m in members if m.group(2)==builtin]
        base = body.start(1)
        ordinary = bound[:base+special.start()]+bound[base+special.end():]
        validated = patch_vertex(user,reflection,ordinary,{k:before[k] for k in expected})
        assert {k:v[1:] for k,v in fields(validated).items()}==expected
        fixed = bound
        for m in reversed(members):
            if m.group(2)==builtin:
                continue
            stem,index = expected[m.group(2)]
            token = stem+('0' if stem=='TEXCOORD' else '')
            fixed = fixed[:base+m.start(3)]+token+fixed[base+m.end(3):]
        expected[builtin]=before[builtin][1:]
    else:
        fixed = patch_vertex(rows,reflection,bound,before)
    assert {k:v[1:] for k,v in fields(fixed).items()}==expected
    drift = sum(before[k][1:]!=v for k,v in expected.items())
    assert drift==3
    print('RAFT_PARTICLE_INPUT rows',len(rows),'drift',drift,'instance',len(system),flush=True)
    from scripts.gt_particle_vertex_inputs import restore_vertex_inputs
    production = restore_vertex_inputs(bound,dx)
    assert production == fixed, 'production_must_match_independent_signature_repair'
    assert restore_vertex_inputs(bound,dx+b'x') == bound
    for invalid in (bound.replace('SPIRV_Cross_Input','bad_input'),bound+bound):
        try:
            restore_vertex_inputs(invalid,dx)
        except ValueError:
            continue
        raise AssertionError('ambiguous_input_accepted')
    print('RAFT_PRODUCTION_VERTEX_MATCH exact=true controls=3',flush=True)
    src,out = folder/'fixed.hlsl',folder/'fixed.spv'
    src.write_text(fixed)
    for cmd in (['glslangValidator','-V','-D','-S','vert','-e','main','-o',str(out),str(src)],
                ['spirv-val','--target-env','vulkan1.1',str(out)]):
        subprocess.run(cmd,check=True,capture_output=True,timeout=45)
    for spv in (folder/'original.spv',out):
        asm = subprocess.run(['spirv-dis',str(spv)],capture_output=True,text=True,
                             check=True,timeout=30).stdout
        assert ('BuiltIn InstanceIndex' in asm)==bool(system)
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
assert not errors and routes==8 and edits==24

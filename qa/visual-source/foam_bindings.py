"""Private comparison of Foam's structural wrapper and source-bound variant."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import traceback
import UnityPy
from scripts import b20_private_foam_packet as packet
from scripts import t2_foam_private_shaderlab_candidate as wrapper
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.gt_original_921_semantics import restore_vertex_inputs
from scripts.gt_particle108_unity_bindings import variant_parameter_layout, bind_stage_parameters
from scripts.w1_recover_graphics_programs import decoded_platforms, records
from scripts.w1_recover_depth_passes import linked_program, stage_variants

source=Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    folder=base/'packet'
    manifest=base/'packet.json'
    packet.stage(source,Path.cwd(),folder,manifest)
    original=base/'original.shader'
    wrapper.authenticate_and_stage(source,folder,manifest,original)
    text=original.read_text()
    tree=UnityPy.load(str(source/'Raft_Data/sharedassets0.assets')).file.objects[2420].read_typetree()
    table,=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    parsed=tree['m_ParsedForm']
    passes=parsed['m_SubShaders'][0]['m_Passes']
    stages={}
    errors=0
    for pi,p in enumerate(passes):
        names=original_name_registry(p['m_NameIndices'])
        for stage,field in [(1,'progVertex'),(0,'progFragment')]:
            step='link'
            try:
                program=p[field]
                (bucket,index,meta),=stage_variants(program)
                dx,_=linked_program(meta,table,stage)
                assert hashlib.sha256(dx).hexdigest()==packet.ORIGINAL_STAGE_SHA[pi,stage]
                raw=(folder/f'pass{pi}-stage{stage}'/'private.hlsl').read_text()
                assert raw in text
                fixed=raw
                if stage:
                    fixed,n=restore_vertex_inputs(raw,dx)
                    assert n==2 and re.search(r'v0\s*:\s*POSITION0\b',fixed) and re.search(r'v1\s*:\s*TEXCOORD0\b',fixed)
                    print('RAFT_FOAM_VERTEX',pi,'semantic_changes',n,'changed',fixed!=raw,flush=True)
                step='layout'
                layout=variant_parameter_layout(program,table,bucket,index)
                step='bind'
                bound,offsets,buffers,stats=bind_stage_parameters(fixed,dx,stage,program,p['m_NameIndices'],
                    names,layout,base/f'bind-{pi}-{stage}')
                step='compile'
                src=base/f'{pi}-{stage}.hlsl'
                out=src.with_suffix('.spv')
                src.write_text(bound)
                for cmd in (['glslangValidator','-V','-D','-S','vert' if stage else 'frag','-e','main','-o',str(out),str(src)],
                            ['spirv-val','--target-env','vulkan1.1',str(out)]):
                    subprocess.run(cmd,capture_output=True,check=True,timeout=45)
                stages[pi,stage]=bound
                print('RAFT_FOAM_BOUND',pi,stage,'buffers',buffers,'offsets',offsets,'samples',stats['original_DXBC_sample_operand_pairs_verified'],flush=True)
            except Exception as exc:
                last=traceback.extract_tb(exc.__traceback__)[-1]
                reason=str(exc) if re.fullmatch('[A-Z0-9_]{1,100}',str(exc)) else type(exc).__name__
                print('RAFT_FOAM_ERROR',pi,stage,step,reason,Path(last.filename).name,last.lineno,flush=True)
                errors+=1
    assert not errors and len(stages)==4
    states=[(folder/f'foam-pass-{pi:02d}-state.txt').read_text() for pi in range(2)]
    candidate,_=wrapper.assemble(parsed,stages,states,wrapper.source_derived_pass_targets(source))
    for name in ('_MainTex','_FoamParameters','_FoamIntensity','_DisplacementMap0','_DisplacementMap1','_DisplacementMap2','_DisplacementMap3'):
        assert re.search(r'\b'+name+r'\b',candidate)
    print('RAFT_FOAM_PASS passes=2 stages=4 production_modified=false android_rendered=false')

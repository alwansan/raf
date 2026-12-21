"""Recover pinned original water details privately, with independent per-route compilation."""
import sys
import UnityPy
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil

from scripts.gt_original_921_all_variants import enumerate_all, stage_parameter_records
from scripts.gt_original_921_keyword_routes import keyword_routes, shaderlab_layout
from scripts.gt_original_921_shaderlab import (
    combine_stages, paired_uniform_layouts, unity_resource_bindings,
    unity_varying_semantics, verify_entrypoints,
)
from scripts.gt_original_921_cb_hlsl import rebind_constant_buffers
from scripts.gt_original_921_semantics import pin_varying_locations, restore_vertex_inputs
from scripts.w1_recover_depth_passes import linked_program, stage_variants, variant_key
from scripts.w1_recover_graphics_programs import decoded_platforms, records, translate
from scripts.w1_stage_zip2_owners import PINS, fingerprint

import copy

TARGETS = {
    859: ('UltimateWater/Utility/Noise','639434eb95a9f3d3252536cdde4c15b799e99f117a403ad5f894fda816fbb2db',(4,4,0,5)),
    872: ('UltimateWater/Volumes/Front','28395ec186fdc7ff7d4f96c3492a5b3fb6fd006f5ed0a949d98ce7a6009823bb',(2,2,0,4)),
    869: ('UltimateWater/Underwater/Base IME','8d1cd0c5a51afca401bd29d26d2c0090328f8abd8516dadc6d6553e93f1d90f0',(8,14,0,6)),
}


# Pinned owner + original PathID + exact lookup + topology.
EXTRA={
    857: ('Volumes/Front Simple', (1,1,0,2)),
    860: ('Dynamic/Translate', (1,1,0,2)),
    881: ('IME/Water Drops Mask', (1,1,0,2)),
    882: ('IME/Water Drops Normal', (1,1,0,2)),
    892: ('Underwater/Compose Underwater Mask', (1,1,0,2)),
    897: ('Dynamic/Depth', (1,1,0,2)),
    898: ('Volumes/Back', (1,1,0,2)),
    2413: ('Utility/MergeDisplacements', (2,2,0,3)),
    2418: ('Utility/Map Local Displacements', (3,18,0,3)),
    2423: ('Foam/Local', (1,1,0,2)),
    2425: ('Utilities/Blur (Underwater)', (1,1,0,2)),
    2431: ('Deferred/GBuffer0Mix', (1,1,0,2)),
    2435: ('Deferred/GBuffer123Mix', (1,1,0,2)),
    2437: ('Utility/ShorelineMaskRender', (3,3,0,6)),
    2446: ('Deferred/FinalColorMix', (2,2,0,2)),
    2449: ('Utility/ShadowEnforcer', (1,1,0,2)),
    2450: ('Utilities/PlanarReflection - Utilities', (1,1,0,2)),
}

def compose(private, pairs, stage_records, layout, routes, parsed):
    if len(stage_records)!=2*len(pairs):
        raise ValueError('incomplete stage metadata')
    programs = []
    for index, pair in enumerate(pairs):
        layouts = paired_uniform_layouts(stage_records[index*2:index*2+2])
        sources = []
        for offset, stage in enumerate(('vs', 'fs')):
            source = rebind_constant_buffers(
                (private / ('bound-stage-%03d' % (index*2+offset)) / 'resource-bound.hlsl').read_text(),
                layouts[offset])
            if stage == 'vs':
                source, _ = restore_vertex_inputs(source,
                    (private / pair[stage]['program_ref'] / 'source.dxbc').read_bytes())
            source = unity_varying_semantics(pin_varying_locations(source, 1-offset))
            source, amount = re.subn(r'\bmain(?=\s*\()', 'gt_'+stage+'_main', source)
            if amount != 1:
                raise ValueError('water_detail_entrypoint_ambiguous')
            sources.append(unity_resource_bindings(source, stage))
        programs.append(combine_stages(*sources))
    pieces=layout.split('// Original stage programs attach here')
    assert len(pieces)==len(routes)+1
    text=pieces[0]
    macros=[]
    for row,tail in zip(routes,pieces[1:]):
        keys=[v['name'] for v in row['keyword_universe']]
        assert set(keys)<={'_WAVES_FFT','_WAVES_GERSTNER','_WAVES_ALIGN','_BOUNDED_WATER'}
        assert not row['unmatched_vertex_keywords'] and len(row['routes'])==2**len(keys)
        lines=['HLSLPROGRAM','#pragma target 5.0','#pragma vertex gt_vs_main','#pragma fragment gt_fs_main']
        lines.extend('#pragma multi_compile __ '+k for k in keys)
        enabled=[]
        for v in row['routes']:
            names=v['enabled']
            enabled.append(names)
            index,=[i for i,p in enumerate(pairs) if p['subshader']==row['subshader'] and p['pass']==row['pass']
                    and sorted(parsed['m_KeywordNames'][k] for k in p['vs']['original_variant_metadata']['m_KeywordIndices'])==sorted(names)]
            cond=' && '.join(('' if k in names else '!')+'defined('+k+')' for k in keys) or '1'
            lines.extend(['#if '+cond,programs[index],'#endif'])
        macros.append(enabled)
        text+='\n'.join(lines+['ENDHLSL'])+tail
    verify_entrypoints(text,private,routes=macros)
    return text


def recover(owner,private,ident):
    target=ident
    if target in EXTRA:
        tail,topology=EXTRA[target]
        name,digest='UltimateWater/'+tail,None
    else:
        name,digest,topology=TARGETS[target]
    expected='resources.assets' if target<2000 else 'sharedassets0.assets'
    assert owner.name==expected and fingerprint(owner)==PINS['Raft_Data/'+expected]
    obj=UnityPy.load(str(owner)).file.objects[ident]
    assert obj.type.name=="Shader"
    if digest is not None:assert sha256(obj.get_raw_data()).hexdigest()==digest
    tree=obj.read_typetree()
    parsed=tree['m_ParsedForm']
    assert parsed['m_Name']==name
    table,=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    pairs,orphans,passes,distinct=enumerate_all(parsed,table,variants=stage_variants,
        permutation=variant_key,linker=linked_program,topology=topology)
    routes,_=keyword_routes(parsed,pairs,orphans,passes)
    # Serialized passes repeat the SubShader LOD. Emit it once, at its owner.
    states=copy.deepcopy(passes)
    for row in states:
        state=row['original_state']
        if state['m_LOD']!=parsed['m_SubShaders'][row['subshader']]['m_LOD']:
            raise ValueError('non-inherited pass LOD')
        state['m_LOD']=0
    if ident in (857,872,898):
        # W1 emits literal references only. Preserve the exact two property references.
        refs=['_WaterStencilIdInv','_WaterStencilId'] if ident==872 else ['_WaterStencilId']
        for row,ref in zip(states,refs):
            field=row['original_state']['stencilRef']
            assert field=={'val':0.0,'name':ref}
            field['name']='<noninit>'
    layout,_=shaderlab_layout(parsed,states,expected_property_count=len(parsed['m_PropInfo']['m_Props']))
    if ident in (857,872,898):
        assert layout.count('\nRef 0\n')==len(refs)
        for ref in refs:
            layout=layout.replace('\nRef 0\n','\nRef ['+ref+']\n',1)
    private.mkdir(mode=0o700)
    folders = {}
    for index, (ident, record) in enumerate(distinct.items()):
        folder = private / ('program-%03d' % index)
        folder.mkdir(mode=0o700)
        folders[ident] = folder.name
        result = translate(record['source_code'], record['stage'], folder)
        if not all(result.get(key) is True for key in (
                'vulkan11_valid', 'hlsl_recovered', 'roundtrip_vulkan11_valid')):
            raise ValueError('water_detail_stage_translation_failed')
    stage_parameter_records(pairs, orphans, passes, table, private, folders)
    named = json.loads((private/'original-private-parameter-records.json').read_text())['stage_records']
    materialized = [dict(pair, **{stage: dict(pair[stage], program_ref=folders[pair[stage]['program_ref']])
                    for stage in ('vs','fs')}) for pair in pairs]
    shader=compose(private,materialized,named,layout,routes,parsed)
    (private/'Detail.shader').write_text(shader)
    print('RAFT_DETAIL_SOURCE',target,'passes',len(passes),'pairs',len(pairs),'digest',sha256(shader.encode()).hexdigest())


if __name__=='__main__':
    recover(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))

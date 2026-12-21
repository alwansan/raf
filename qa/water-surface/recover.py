"""Private recovery check for original water surfaces. No asset installation."""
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

TARGETS={
    2408: ('4f00b96eaaf78fd210395840a8a11d21a164b0ee1b3ec4d54e09386b0a7ca01f',(5,28,24,80),['_RefractionTex','_RefractionTex',None]),
    2428: ('3b82b3b3f837c2b8c41b2dffd90917cab10796467ae3eab98705db0cc5631d59',(5,14,2,26),['_RefractionTex2']),
}


def programs_for(private,pairs,stage_records):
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
    return programs


def keys(parsed,record):
    return frozenset(parsed['m_KeywordNames'][i] for i in record['original_variant_metadata']['m_KeywordIndices'])


def assemble(parsed,passes,pairs,programs,grabs,private):
    """Reinsert named GrabPasses; derive the exact Cartesian product per pass."""
    from itertools import product
    states=copy.deepcopy(passes)
    for row in states:
        # Unity serialized the inherited SubShader LOD again on each ordinary pass.
        # Emit the exact parent value once; reject any independent override.
        lod=parsed['m_SubShaders'][row['subshader']]['m_LOD']
        assert lod in (50,300) and row['original_state']['m_LOD']==lod
        row['original_state']['m_LOD']=0
    layout,_=shaderlab_layout(parsed,states,expected_property_count=len(parsed['m_PropInfo']['m_Props']),
                              allow_out_of_range_defaults=True)
    subs=layout.split('SubShader {')
    assert len(subs)==len(grabs)+1
    for i,grab in enumerate(grabs,1):
        if grab:
            assert '\nPass {' in subs[i]
            subs[i]=subs[i].replace('\nPass {','\nGrabPass { "'+grab+'" }\nPass {',1)
    pieces='SubShader {'.join(subs).split('// Original stage programs attach here')
    assert len(pieces)==len(passes)+1
    text=pieces[0]
    routes=[]
    for row,tail in zip(passes,pieces[1:]):
        items={}
        for pair,body in zip(pairs,programs,strict=True):
            if (pair['subshader'],pair['pass'])!=(row['subshader'],row['pass']):
                continue
            enabled=keys(parsed,pair['vs'])
            assert enabled not in items
            items[enabled]=body
        fixed=set.intersection(*(set(x) for x in items))
        varying=set.union(*(set(x) for x in items))-fixed
        axes=[]
        for axis in [('_PROJECTION_GRID_OFF','_PROJECTION_GRID'),('_WATER_FRONT','_WATER_BACK'),
                     ('DIRECTIONAL','DIRECTIONAL_COOKIE','POINT','POINT_COOKIE','SPOT'),
                     ('SHADOWS_DEPTH','SHADOWS_CUBE')]:
            if varying.intersection(axis):
                assert set(axis)<=varying
                varying.difference_update(axis)
                axes.append(axis)
        assert varying<={'VERTEXLIGHT_ON','LIGHTPROBE_SH','UNITY_HDR_ON'}
        axes.extend(('__',k) for k in sorted(varying))
        expected={frozenset(fixed.union(values)-{'__'}) for values in product(*axes)}
        assert expected==set(items)
        lines=['HLSLPROGRAM','#pragma target 5.0','#pragma vertex gt_vs_main','#pragma fragment gt_fs_main']
        lines.extend('#pragma multi_compile '+' '.join(axis) for axis in axes)
        switches=sorted(set.union(*(set(x) for x in items))-fixed)
        routes.append([])
        for enabled,body in items.items():
            routes[-1].append(sorted(enabled-fixed))
            cond=' && '.join(('' if k in enabled else '!')+'defined('+k+')' for k in switches) or '1'
            lines.extend(['#if '+cond,body,'#endif'])
        text+='\n'.join(lines+['ENDHLSL'])+tail
    assert text.count('GrabPass {')==sum(bool(g) for g in grabs)
    verify_entrypoints(text,private,routes=routes)
    (private/'Surface.shader').write_text(text)
    print('RAFT_SURFACE_LAYOUT',len(passes),sum(map(len,routes)),sha256(text.encode()).hexdigest())


def recover(owner,private,target):
    digest,topology,grabs=TARGETS[target]
    assert fingerprint(owner)==PINS['Raft_Data/sharedassets0.assets']
    obj=UnityPy.load(str(owner)).file.objects[target]
    assert sha256(obj.get_raw_data()).hexdigest()==digest
    tree=obj.read_typetree()
    parsed=copy.deepcopy(tree['m_ParsedForm'])
    assert len(parsed['m_SubShaders'])==len(grabs)
    for sub,grab in zip(parsed['m_SubShaders'],grabs):
        if grab:
            first=sub['m_Passes'].pop(0)
            assert first['m_Type']==2 and first['m_TextureName']==grab
        assert all(row['m_Type']==0 for row in sub['m_Passes'])
    table,=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    pairs,orphans,passes,distinct=enumerate_all(parsed,table,variants=stage_variants,
        permutation=variant_key,linker=linked_program,topology=topology)
    # VERTEXLIGHT_ON is vertex-only here. Require one fragment in exactly the
    # same pass, player bucket and remaining keyword set, then verify both ABIs.
    for orphan in orphans:
        vs=orphan['variant']
        names=keys(parsed,vs)
        assert orphan['stage']==1 and 'VERTEXLIGHT_ON' in names
        index=orphan['subshader'],orphan['pass']
        fs,=[p['fs'] for p in pairs[:topology[1]] if (p['subshader'],p['pass'])==index
             and p['fs']['player_bucket']==vs['player_bucket']
             and keys(parsed,p['fs'])==names-{'VERTEXLIGHT_ON'}]
        pairs.append(dict(subshader=index[0],**{'pass':index[1]},vs=vs,fs=fs))
    print('RAFT_SURFACE_LINKS',target,len(pairs),len(distinct),flush=True)
    private.mkdir(mode=0o700)
    folders = {}
    for index, (ident, record) in enumerate(distinct.items()):
        folder = private / ('program-%03d' % index)
        folder.mkdir(mode=0o700)
        folders[ident] = folder.name
        result = translate(record['source_code'], record['stage'], folder)
        if not all(result.get(key) is True for key in (
                'vulkan11_valid', 'hlsl_recovered', 'roundtrip_vulkan11_valid')):
            raise ValueError('surface_stage_translation_failed')
    stage_parameter_records(pairs, [], passes, table, private, folders)
    named = json.loads((private/'original-private-parameter-records.json').read_text())['stage_records']
    materialized = [dict(pair, **{stage: dict(pair[stage], program_ref=folders[pair[stage]['program_ref']])
                    for stage in ('vs','fs')}) for pair in pairs]
    programs=programs_for(private,materialized,named)
    blocks=['\n'.join(['HLSLPROGRAM','#pragma target 5.0','#pragma vertex gt_vs_main',
                        '#pragma fragment gt_fs_main',program,'ENDHLSL']) for program in programs]
    verify_entrypoints('\n'.join(blocks)+'\n',private,routes=[[[]] for _ in programs])
    print('RAFT_SURFACE_PROGRAMS_VERIFIED',target,len(programs),len(named))
    assemble(parsed,passes,pairs,programs,grabs,private)


if __name__=='__main__':
    recover(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))

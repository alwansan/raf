"""Recover Raft's own alternate FFT algorithm. Only input signature, names and linkage are restored."""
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

def compose(private, pairs, stage_records, layout):
    if len(stage_records) != 12 or len(pairs) != 6:
        raise ValueError('fft_utilities_incomplete_named_stage_records')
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
                raise ValueError('fft_utilities_original_entrypoint_ambiguous')
            sources.append(unity_resource_bindings(source, stage))
        programs.append(combine_stages(*sources))
    pieces=layout.split('// Original stage programs attach here')
    if len(pieces)!=7 or len(programs)!=6:
        raise ValueError('base_fft_pass_layout')
    text=pieces[0]
    for program,tail in zip(programs,pieces[1:]):
        text+='\n'.join(['HLSLPROGRAM','#pragma target 5.0','#pragma vertex gt_vs_main',
                         '#pragma fragment gt_fs_main',program,'ENDHLSL'])+tail
    return text


def recover(original,private):
    owner=original/'sharedassets0.assets'
    assert fingerprint(owner)==PINS['Raft_Data/sharedassets0.assets']
    obj=UnityPy.load(str(owner)).file.objects[2419]
    assert sha256(obj.get_raw_data()).hexdigest()=='d09657a91d0a6a10c737a43ba6d959e7997470b92a2fe8383197b95ffb85c056'
    tree=obj.read_typetree()
    parsed=tree['m_ParsedForm']
    assert parsed['m_Name']=='UltimateWater/Base/FFT'
    tables = [records(parts) for platform, parts in decoded_platforms(tree) if platform == 4]
    if len(tables) != 1:
        raise ValueError('fft_utilities_original_D3D11_table_ambiguous')
    table = tables[0]
    pairs, orphans, passes, distinct = enumerate_all(parsed, table,
        variants=stage_variants, permutation=variant_key, linker=linked_program,
        topology=(6, 6, 0, 6))
    routes, _ = keyword_routes(parsed, pairs, orphans, passes)
    assert len(routes)==6 and all(len(r['routes'])==1 and not r['routes'][0]['enabled'] and not r['keyword_universe'] for r in routes)
    if (len(parsed["m_SubShaders"]) != 1
            or len(parsed["m_SubShaders"][0]["m_Passes"]) != 6
            or any(type(p.get("m_Type")) is not int or p["m_Type"] != 0
                   for p in parsed["m_SubShaders"][0]["m_Passes"])):
        raise ValueError("fft_utilities_original_normal_passes_required")
    layout, counts = shaderlab_layout(parsed, passes,
        expected_property_count=len(parsed['m_PropInfo']['m_Props']))
    private.mkdir(mode=0o700)
    folders = {}
    for index, (ident, record) in enumerate(distinct.items()):
        folder = private / ('program-%03d' % index)
        folder.mkdir(mode=0o700)
        folders[ident] = folder.name
        result = translate(record['source_code'], record['stage'], folder)
        if not all(result.get(key) is True for key in (
                'vulkan11_valid', 'hlsl_recovered', 'roundtrip_vulkan11_valid')):
            raise ValueError('fft_utilities_authentic_stage_translation_failed')
    stage_parameter_records(pairs, orphans, passes, table, private, folders)
    named = json.loads((private/'original-private-parameter-records.json').read_text())['stage_records']
    materialized = [dict(pair, **{stage: dict(pair[stage], program_ref=folders[pair[stage]['program_ref']])
                    for stage in ('vs','fs')}) for pair in pairs]
    shader=compose(private,materialized,named,layout)
    verify_entrypoints(shader,private,routes=[[[]] for _ in range(6)])
    assert all(n in shader for n in ('_ButterflyPass','_ButterflyTex','_MainTex'))
    (private/'BaseFFT.shader').write_text(shader)
    print('RAFT_PIXELFFT_SOURCE passes=6 stages=12 sha256='+sha256(shader.encode()).hexdigest())


if __name__=='__main__':
    recover(Path(sys.argv[1]),Path(sys.argv[2]))
